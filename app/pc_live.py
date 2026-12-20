# -*- coding: utf-8 -*-
"""
pc_live.py · «Directo + botón» (Stream Deck en PC · pantalla táctil en el celular)

La app solo VE el directo: graba un buffer en trozos de 10 s (los últimos ~15 min) y no analiza nada.
Cuando el usuario pulsa el botón (tecla del Stream Deck, atajo Ctrl+Alt+F9 o el botón de la app):
  1. toma los últimos N segundos del buffer (por defecto 120),
  2. los convierte en UN clip,
  3. la IA elige el layout, pone título relacionado, subtítulos y el logo del streamer,
  4. lo exporta (con GPU si hay) y avisa.

MODO DIRECTO LIGERO (opcional; desde v5.2 lo normal es editar cada corte al instante): mientras hay directo, el botón SOLO corta y guarda el tramo en una cola (casi no gasta PC).
Los clips guardados se editan y exportan de uno en uno cuando (a) pulsas «Desconectar», (b) pasan 5 min desde que terminó el directo
(sin trozos nuevos) o (c) pulsas «Procesar ahora». Así el juego y la transmisión no se laguean.

El enlace se guarda: al abrir SmClips se vuelve a conectar solo y espera a que empiece el directo.

Rutas (locales):  POST/GET /api/pc/live/clip?s=120   ·  POST /api/pc/live/start {url, name}  ·  POST /api/pc/live/stop  ·  GET /api/pc/live/status
                  POST /api/pc/live/light {on}  ·  POST /api/pc/live/process  ·  GET /api/pc/live/queue
"""
import ctypes
import json
import os
import re
import shutil
import subprocess as sp
import threading
import time
from pathlib import Path

from flask import Response, jsonify, request, send_file

SEG = 10                      # segundos por trozo
KEEP = 15 * 60                # cuánto buffer se guarda
IDLE_END = int(os.environ.get("SMCLIPS_IDLE_END", "300"))     # segundos sin video nuevo = el directo terminó
ST = {"url": "", "name": "", "run": False, "proc": None, "err": "", "dir": None, "stage": "", "msg": "", "jid": "", "busy": False, "cutting": 0, "t": 0,
      "last_data": 0, "pbusy": False, "done": 0, "total": 0}
_L = threading.Lock()
_QL = threading.Lock()
_CNT = threading.Lock()     # contador de cortes en marcha
_CUTL = threading.Lock()    # un FFmpeg de corte a la vez (pero el botón NO espera)
_PROCL = threading.Lock()   # (ya no se usa desde v5.5: los cortes se editan en paralelo)
CTX = {}


def _save_prefs():
    try:
        (Path(CTX["data"]) / "pc_prefs.json").write_text(json.dumps(CTX["prefs"], ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def _light():
    return bool(CTX["prefs"].get("live_light52", False))   # v5.2: por defecto cada corte se edita al instante


def _qfile():
    return CTX["dir"].parent / "clips" / "cola.json"


def _qload():
    try:
        q = json.loads(_qfile().read_text(encoding="utf-8"))
        return [x for x in q if os.path.exists(x.get("file", ""))]
    except Exception:
        return []


def _qsave(q):
    try:
        _qfile().parent.mkdir(parents=True, exist_ok=True)
        _qfile().write_text(json.dumps(q, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _cf():
    return {"creationflags": 0x08000000 | 0x00004000} if os.name == "nt" else {}


def _ff():
    return shutil.which("ffmpeg") or "ffmpeg"


def _resolve(url):
    """Devuelve las direcciones reales del directo (1 con audio y video, o 2 separadas)."""
    if os.path.exists(url) or re.search(r"\.(m3u8|mp4|ts|flv|mkv)(\?|$)", url, re.I):
        return [url]
    cmd = list(CTX["clip"].ytdlp_cmd()) + ["-g", "-f", "best[height<=720]/best", "--no-warnings"]
    if "kick.com" in url.lower():
        cmd += ["--referer", "https://kick.com/"]
    cmd += [url]
    r = sp.run(cmd, capture_output=True, text=True, timeout=75, **_cf())
    urls = [x.strip() for x in (r.stdout or "").splitlines() if x.strip().startswith("http")]
    if not urls:
        msg = (r.stderr or "").strip().splitlines()[-1:] or ["no pude leer ese directo"]
        low = (r.stderr or "").lower()
        if "kick" in url.lower() and ("403" in low or "404" in low or "curl" in low or "impersonat" in low):
            raise RuntimeError("Kick bloqueó la lectura. En Termux corre:  pip install -U yt-dlp \"yt-dlp[default,curl-cffi]\"  y vuelve a conectar.")
        raise RuntimeError("¿Está en vivo ahora? " + msg[0][:140])
    return urls[:2]


def _files():
    d = ST["dir"]
    return sorted(d.glob("b_*.ts")) if d else []


def _prune():
    fs = _files()
    if fs:
        try:
            ST["last_data"] = max(ST["last_data"], fs[-1].stat().st_mtime)
        except Exception:
            pass
    for f in fs[: max(0, len(fs) - KEEP // SEG)]:
        try:
            f.unlink()
        except Exception:
            pass


def _loop():
    while ST["run"]:
        p = None
        try:
            urls = _resolve(ST["url"])
            ST["err"] = ""
            args = [_ff(), "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
            if os.path.exists(ST["url"]):
                args += ["-re"]
            for u in urls:
                args += ["-i", u]
            if len(urls) == 2:
                args += ["-map", "0:v:0", "-map", "1:a:0"]
            args += ["-c", "copy", "-f", "segment", "-segment_time", str(SEG), "-segment_format", "mpegts", "-strftime", "1", str(ST["dir"] / "b_%Y%m%d_%H%M%S.ts")]
            p = sp.Popen(args, stdout=sp.DEVNULL, stderr=sp.PIPE, **_cf())
            ST["proc"] = p
            while ST["run"] and p.poll() is None:
                time.sleep(1)
                _prune()
            if p.poll() is None:
                p.terminate()
            if ST["run"]:
                try:
                    tail = (p.stderr.read() or b"").decode("utf-8", "replace").strip().splitlines()[-1:]
                except Exception:
                    tail = []
                ST["err"] = "Reconectando al directo…" + (f" ({tail[0][:80]})" if tail else "")
                time.sleep(6)
        except Exception as e:
            ST["err"] = str(e)[:200]
            for _ in range(10):
                if not ST["run"]:
                    break
                time.sleep(1)
        finally:
            try:
                if p and p.poll() is None:
                    p.kill()
            except Exception:
                pass
    ST["proc"] = None


def start(url, name=""):
    url = (url or "").strip().strip('"')
    if not url:
        raise ValueError("Pega el enlace del directo en vivo.")
    stop()
    d = CTX["dir"]
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    ST.update(url=url, name=(name or "").strip()[:40], run=True, err="", dir=d, stage="", msg="", t=time.time(), last_data=time.time())
    CTX["prefs"].update(live_url=url, live_name=ST["name"], live_auto=True)
    _save_prefs()
    threading.Thread(target=_loop, daemon=True).start()


def stop(forget=False):
    """forget=True (botón «Desconectar»): ya no se reconecta sola al abrir la app."""
    if forget:
        CTX["prefs"]["live_auto"] = False
        _save_prefs()
    ST["run"] = False
    p = ST.get("proc")
    try:
        if p and p.poll() is None:
            p.terminate()
    except Exception:
        pass


def status():
    fs = _files()
    return {"running": bool(ST["run"]), "url": ST["url"], "name": ST["name"], "buffer_s": len(fs) * SEG if fs else 0, "err": ST["err"],
            "stage": ST["stage"], "msg": ST["msg"], "jid": ST["jid"], "busy": False, "cutting": ST["cutting"], "secs": CTX["prefs"].get("live_secs", 120),
            "light": _light(), "queue": len(_qload()), "processing": ST["pbusy"], "done": ST["done"], "total": ST["total"],
            "saved_url": CTX["prefs"].get("live_url", ""), "auto": bool(CTX["prefs"].get("live_auto")),
            "idle_s": int(max(0, time.time() - ST["last_data"])) if ST["run"] and ST["last_data"] else 0, "idle_end": IDLE_END,
            "hotkey": HK["txt"] if os.name == "nt" else (CTX["prefs"].get("live_hotkey") or "Ctrl+Alt+F9"), "hk_ok": HK["ok"], "hk_err": HK["err"], "win": os.name == "nt", "platform": ("kick" if "kick.com" in ST["url"].lower() else "twitch" if "twitch.tv" in ST["url"].lower() else "youtube" if re.search("youtu", ST["url"], re.I) else ""), "preview": len(_files()) >= 3}


def _say(stage, msg, jid=None):
    ST["stage"], ST["msg"] = stage, msg
    if jid:
        ST["jid"] = jid


def _snapshot(seconds):
    """Foto del directo EN EL MOMENTO del toque: enlaza (o copia) los trozos de los últimos N s a una carpeta propia.
    Así el corte sale justo de ese momento aunque tarde en procesarse y aunque el buffer siga avanzando."""
    fs = _files()
    if not fs:
        raise RuntimeError("Todavía no hay video guardado del directo. Espera unos segundos.")
    n = int(seconds / SEG) + 2
    snap = CTX["dir"].parent / "clips" / ("snap_" + time.strftime("%H%M%S") + "_" + os.urandom(2).hex())
    snap.mkdir(parents=True, exist_ok=True)
    sel = []
    for f in fs[-n:]:
        d = snap / f.name
        try:
            os.link(f, d)
        except Exception:
            try:
                shutil.copy2(f, d)
            except Exception:
                continue
        sel.append(d)
    if not sel:
        shutil.rmtree(snap, ignore_errors=True)
        raise RuntimeError("No pude guardar el momento del directo. Intenta de nuevo.")
    return snap, sel


def _make_clip_file(seconds, sel=None):
    if sel is None:
        fs = _files()
        if not fs:
            raise RuntimeError("Todavía no hay video guardado del directo. Espera unos segundos.")
        n = int(seconds / SEG) + 2
        sel = fs[-n:]
    out_dir = CTX["dir"].parent / "clips"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S") + "_" + os.urandom(2).hex()
    lst = out_dir / f"l_{stamp}.txt"
    lst.write_text("".join(f"file '{f.as_posix()}'\n" for f in sel), encoding="utf-8")
    full, out = out_dir / f"f_{stamp}.mkv", out_dir / f"directo_{stamp}.mkv"
    r = sp.run([_ff(), "-y", "-hide_banner", "-loglevel", "error", "-fflags", "+discardcorrupt+genpts", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(full)],
               capture_output=True, **_cf())
    if r.returncode != 0 or not full.exists():
        raise RuntimeError("No pude juntar los trozos del directo.")
    r = sp.run([_ff(), "-y", "-hide_banner", "-loglevel", "error", "-sseof", f"-{int(seconds)}", "-i", str(full), "-c", "copy", str(out)], capture_output=True, **_cf())
    if r.returncode != 0 or not out.exists() or out.stat().st_size < 10000:
        out = full
    try:
        lst.unlink()
        if out != full:
            full.unlink()
    except Exception:
        pass
    keep = {x["file"] for x in _qload()} | {str(out)}
    for old in sorted(out_dir.glob("directo_*.mkv"))[:-6]:           # solo se guardan los últimos 6 cortes (los de la cola no se tocan)
        if str(old) in keep:
            continue
        try:
            old.unlink()
        except Exception:
            pass
    return out


def _lcfile():
    return CTX["dir"].parent / "clips" / "live_clips.json"


def _lcload():
    try:
        return json.loads(_lcfile().read_text(encoding="utf-8"))
    except Exception:
        return []


def _lcsave(rows):
    try:
        _lcfile().parent.mkdir(parents=True, exist_ok=True)
        _lcfile().write_text(json.dumps(rows[-200:], ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _score_of(jid):
    """Nota viral 0-100 del clip (la calcula el cazador: heurística gratis + IA si hay clave)."""
    clip = CTX["clip"]
    def _get():
        c = (clip.JOBS.get(jid) or {}).get("clips") or [{}]
        v = c[0].get("vx") or {}
        return v.get("score"), v.get("reason", "")
    sc, why = _get()
    if sc is None:
        try:
            CTX["app"].test_client().post(f"/api/cazador/viral/{jid}", json={})
        except Exception:
            pass
        sc, why = _get()
    return sc, why


def _record(jid, secs):
    sc, why = _score_of(jid)
    c = (CTX["clip"].JOBS.get(jid) or {}).get("clips") or [{}]
    rows = [r for r in _lcload() if r.get("jid") != jid]
    rows.append({"jid": jid, "i": c[0].get("i", 0), "title": c[0].get("title") or "directo", "score": sc, "why": why, "secs": secs, "t": time.time(),
                 "dur": round(float(c[0].get("end", 0)) - float(c[0].get("start", 0)), 1) if c else 0})
    _lcsave(rows)


def _process_file(path, secs=0, title=""):
    """Edita y exporta UN corte: la IA elige el layout, escribe el título y pone subtítulos y logo. Devuelve el id del trabajo."""
    clip, app = CTX["clip"], CTX["app"]
    _say("analizando", "Preparando el clip…")
    solo = CTX["prefs"].get("solo_style") or "blur"
    c = app.test_client()
    r = c.post("/api/analyze", data={"path": str(path), "manual": "1", "streamer_name": ST["name"], "streamer": re.sub(r"[^a-z0-9_.-]", "", ST["name"].lower()),
                                      "n_clips": "1", "settings": json.dumps({"layout": "smart", "solo_style": solo})})
    jid = (r.get_json() or {}).get("id")
    if not jid:
        raise RuntimeError((r.get_json() or {}).get("error") or "No pude crear el clip.")
    _say("analizando", "Preparando el clip…", jid)
    for _ in range(600):
        j = clip.JOBS.get(jid) or {}
        if j.get("status") == "ready":
            break
        if j.get("status") in ("error", "cancelled"):
            raise RuntimeError(j.get("error") or "Falló la preparación.")
        time.sleep(1)
    j = clip.JOBS[jid]
    if title:                                           # título puesto por ti antes de cortar: no se cambia
        j["clips"][0]["title"] = title
        j["clips"][0]["title_locked"] = True
        try:
            clip.save_job(j)
        except Exception:
            pass
    else:
        _say("titulo", "Escuchando el clip para ponerle título…")
        try:                                            # transcribe lo que se dijo para que el título lo resuma (titular relacionado, no copia)
            if clip.has_stt():
                jd = j["dir"]
                clip.cut_audio(j, jd / j["low"], it["start"], it["end"] - it["start"], "livetr.mp3")
                wd = clip.whisper(jd / "livetr.mp3", verbose=True)
                it["transcript"] = (wd.get("text") or "").strip()
                it["words"] = len(re.findall(r"\w+", it["transcript"]))
                cat, bonus = clip.keyword_scan(it["transcript"])
                it["kw"] = bonus
                if cat:
                    it["cat"] = cat
            it["live_hint"] = True
        except Exception:
            pass
        _say("titulo", "Escribiendo el título…")
        try:
            c.post(f"/api/retitle/{jid}", json={"ids": [0]})
        except Exception:
            pass
    j = clip.JOBS[jid]
    it = j["clips"][0]
    _say("exportando", "Editando y exportando (layout, título y logo)…")
    r = c.post(f"/api/export/{jid}", json={"clips": [{"i": it["i"], "start": it["start"], "end": it["end"], "title": it.get("title", ""), "layout": ""}], "settings": {"layout": "smart", "solo_style": solo}, "lane": "edit"})
    if r.status_code >= 400:
        raise RuntimeError((r.get_json() or {}).get("error") or "No pude exportar.")
    for _ in range(1800):
        ex = [e for e in clip.JOBS[jid].get("exports", []) if e.get("i") == it["i"]]
        if ex and ex[-1]["status"] == "done":
            break
        if ex and ex[-1]["status"] == "error":
            raise RuntimeError(ex[-1].get("error") or "Falló el render.")
        time.sleep(1)
    title = clip.JOBS[jid]["clips"][0].get("title") or "directo"
    try:
        _record(jid, secs)
    except Exception:
        pass
    _say("listo", "Clip listo: " + title, jid)
    try:
        clip.notify("Clip del directo listo", title, key="smclips-live-" + jid[:6], url="/#/clips/" + jid)
    except Exception:
        pass
    return jid


def _pipeline(seconds, snap=None, sel=None, title=""):
    """Corta los últimos N segundos (ya fotografiados al tocar). Modo ligero: lo deja en la cola. Modo normal: lo edita y exporta en orden."""
    try:
        _say("cortando", f"Cortando los últimos {seconds} s…")
        with _CUTL:
            path = _make_clip_file(seconds, sel)
        if _light():
            with _QL:
                q = _qload()
                q.append({"file": str(path), "secs": seconds, "t": time.time(), "name": ST["name"], "title": title})
                _qsave(q)
            _say("guardado", f"Guardado ({len(q)} en cola). Se edita al terminar el directo.")
        else:
            _process_file(path, seconds, title)            # sin fila: cada corte se edita a la vez que los demás
    except Exception as e:
        _say("error", str(e)[:200])
    finally:
        if snap:
            shutil.rmtree(snap, ignore_errors=True)
        with _CNT:
            ST["cutting"] = max(0, ST["cutting"] - 1)


def process_queue():
    """Edita y exporta los cortes guardados, de UNO en uno (así la PC no se satura). No hace nada si ya está en marcha."""
    if ST["pbusy"]:
        return False
    if not _qload():
        return False
    ST["pbusy"] = True
    threading.Thread(target=_queue_worker, daemon=True).start()
    return True


def _queue_worker():
    try:
        total = len(_qload())
        ST.update(done=0, total=total)
        while True:
            with _QL:
                q = _qload()
                if not q:
                    break
                item = q[0]
            _say("exportando", f"Clip {ST['done'] + 1} de {total}: editando y exportando…")
            try:
                _process_file(item["file"], item.get("secs", 0), item.get("title", ""))
            except Exception as e:
                _say("error", f"Clip {ST['done'] + 1}: {str(e)[:150]}")
            with _QL:
                _qsave([x for x in _qload() if x["file"] != item["file"]])
            try:
                os.unlink(item["file"])
            except Exception:
                pass
            ST["done"] += 1
        if ST["done"]:
            _say("listo", f"{ST['done']} clips del directo listos", ST["jid"])
    finally:
        ST["pbusy"] = False


def _watcher():
    """Si pasaron IDLE_END s sin video nuevo (el directo terminó) y hay cortes guardados, los procesa."""
    while True:
        time.sleep(2)
        try:
            if ST["run"] and not ST["pbusy"] and ST["last_data"] and time.time() - ST["last_data"] >= IDLE_END and _qload():
                process_queue()
        except Exception:
            pass


def clip_now(seconds=None, title=""):
    """Corta YA: toma la foto del directo al instante y sigue en segundo plano. Se puede volver a cortar sin esperar."""
    if not ST["run"]:
        return False, "Primero conecta el directo."
    seconds = int(max(10, min(600, seconds or CTX["prefs"].get("live_secs", 120))))
    try:
        snap, sel = _snapshot(seconds)
    except Exception as e:
        return False, str(e)
    with _CNT:
        ST["cutting"] += 1
    threading.Thread(target=_pipeline, args=(seconds, snap, sel, str(title or "").strip()[:70]), daemon=True).start()
    return True, seconds


_VK = {**{f"f{i}": 0x6F + i for i in range(1, 13)}, **{chr(c): c - 32 for c in range(ord("a"), ord("z") + 1)}, **{str(n): 0x30 + n for n in range(10)}}
HK = {"ok": False, "txt": "Ctrl+Alt+F9", "err": ""}


def parse_hotkey(txt):
    """'Ctrl+Alt+F9' -> (mods, vk, texto bonito) o None. Exige al menos una tecla de control (Ctrl/Alt/Shift) para no robar teclas normales."""
    parts = [x.strip().lower() for x in str(txt or "").replace(" ", "").split("+") if x.strip()]
    if len(parts) < 2:
        return None
    mods, key, shown = 0, None, []
    for x in parts:
        if x in ("ctrl", "control"):
            mods |= 0x0002
            shown.append("Ctrl")
        elif x == "alt":
            mods |= 0x0001
            shown.append("Alt")
        elif x == "shift":
            mods |= 0x0004
            shown.append("Shift")
        elif x in _VK and key is None:
            key = _VK[x]
            shown.append(x.upper())
        else:
            return None
    if not mods or key is None:
        return None
    order = {"Ctrl": 0, "Alt": 1, "Shift": 2}
    shown = sorted(shown[:-1], key=lambda m: order.get(m, 9)) + shown[-1:]
    return mods, key, "+".join(shown)


def _hotkey_loop():
    """Atajo global (por defecto Ctrl+Alt+F9) = cortar ahora (solo Windows). El Stream Deck lo manda con la acción «Hotkey».
    Se puede cambiar desde la app: este bucle vuelve a registrarlo cuando cambia la preferencia."""
    try:
        u = ctypes.windll.user32
        msg = ctypes.wintypes.MSG()
        cur = None
        while True:
            want = parse_hotkey(CTX["prefs"].get("live_hotkey") or "Ctrl+Alt+F9") or parse_hotkey("Ctrl+Alt+F9")
            if want[2] != cur:
                if cur is not None:
                    u.UnregisterHotKey(None, 1)
                ok = bool(u.RegisterHotKey(None, 1, want[0] | 0x4000, want[1]))        # 0x4000 = MOD_NOREPEAT
                HK.update(ok=ok, txt=want[2], err="" if ok else "Otra aplicación ya usa ese atajo. Elige otro.")
                cur = want[2]
            while u.PeekMessageW(ctypes.byref(msg), None, 0x0312, 0x0312, 1):
                clip_now()
            time.sleep(0.15)
    except Exception as e:
        HK.update(ok=False, err=str(e)[:80])


def smart_pick(rows):
    """Elige cuántos conviene subir y cuáles. Regla: nota ≥ 60 y, de esos, solo los que se acercan al mejor
    (≥ 80 % de su nota) con un tope de ~45 % de los clips (mínimo 1) para no saturar la cuenta."""
    ok = [r for r in rows if r.get("score") is not None]
    if not ok:
        return {"keep": set(), "suggest": 0, "total": len(rows), "note": "Todavía no hay notas."}
    top = max(r["score"] for r in ok)
    cand = sorted([r for r in ok if r["score"] >= 60 and r["score"] >= 0.8 * top], key=lambda r: -r["score"])
    cap = max(1, round(len(rows) * 0.45))
    keep = cand[:cap]
    if not keep:
        keep = sorted(ok, key=lambda r: -r["score"])[:1]
    drop = len(rows) - len(keep)
    return {"keep": {r["jid"] for r in keep}, "suggest": len(keep), "total": len(rows),
            "note": f"Sube {len(keep)} de {len(rows)}; los otros {drop} son flojos o repiten momento." if drop else "Todos valen la pena."}


def init(app, clip, prefs, data_dir):
    CTX.update(app=app, clip=clip, prefs=prefs, data=str(data_dir), dir=Path(data_dir) / "live_buffer" / "seg")

    @app.post("/api/pc/live/start")
    def live_start():
        d = request.get_json(silent=True) or {}
        try:
            start(d.get("url"), d.get("name"))
        except Exception as e:
            return jsonify({"error": str(e)}), 400
        return jsonify(status())

    @app.post("/api/pc/live/stop")
    def live_stop():
        stop(forget=True)
        process_queue()                                   # al desconectar se editan los cortes guardados
        return jsonify(status())

    @app.post("/api/pc/live/light")
    def live_light():
        d = request.get_json(silent=True) or {}
        CTX["prefs"]["live_light52"] = bool(d.get("on", False))
        _save_prefs()
        return jsonify(status())

    @app.post("/api/pc/live/process")
    def live_process():
        ok = process_queue()
        return jsonify({"ok": ok, **status()})

    @app.get("/api/pc/live/queue")
    def live_queue():
        return jsonify({"queue": [{"secs": x.get("secs"), "t": x.get("t")} for x in _qload()]})

    @app.get("/api/pc/live/status")
    def live_status():
        return jsonify(status())

    @app.route("/api/pc/live/clip", methods=["GET", "POST"])
    def live_clip():
        s = request.args.get("s") or (request.get_json(silent=True) or {}).get("s")
        try:
            s = int(s) if s else None
        except Exception:
            s = None
        ok, v = clip_now(s, (request.get_json(silent=True) or {}).get("title", "") or request.args.get("title", ""))
        if not ok:
            return jsonify({"ok": False, "error": v}), 409
        return jsonify({"ok": True, "seconds": v})

    @app.get("/api/pc/live/session")
    def live_session():
        """Clips cortados en este directo con su nota y la selección inteligente (cuántos subir y cuáles tirar)."""
        rows = [r for r in _lcload() if (CTX["clip"].JOBS.get(r["jid"]) or {}).get("status") and not (CTX["clip"].JOBS.get(r["jid"]) or {}).get("trashed")]
        meta = {}
        try:
            meta = json.loads((Path(CTX["data"]) / "pc_meta.json").read_text(encoding="utf-8"))
        except Exception:
            pass
        for r in rows:
            r["fav"] = bool((meta.get(f"{r['jid']}:{r.get('i', 0)}") or {}).get("fav"))
        sel = smart_pick(rows)
        for r in rows:
            r["best"] = r["jid"] in sel["keep"]
        rows.sort(key=lambda r: -(r.get("score") if r.get("score") is not None else -1))
        return jsonify({"clips": rows, **{k: v for k, v in sel.items() if k != "keep"}})

    @app.post("/api/pc/live/discard")
    def live_discard():
        """«Tirar» los clips que no sirven: van a la papelera de SmClips (7 días) por si te arrepientes."""
        d = request.get_json(silent=True) or {}
        c, n = CTX["app"].test_client(), 0
        for jid in [str(x) for x in (d.get("jids") or [])][:100]:
            try:
                if c.delete(f"/api/job/{jid}").status_code < 300:
                    n += 1
            except Exception:
                pass
        _lcsave([r for r in _lcload() if r["jid"] not in set(d.get("jids") or [])])
        return jsonify({"ok": True, "removed": n})

    @app.get("/api/pc/live/preview.m3u8")
    def live_preview():
        """Vista previa propia del directo (plan B si el reproductor de la plataforma no carga): lista HLS con los últimos trozos grabados."""
        fs = _files()[-6:]
        if len(fs) < 2:
            return Response("#EXTM3U\n", mimetype="application/vnd.apple.mpegurl", status=404)
        fs = fs[:-1]                                   # el último trozo puede estar a medio escribir
        first = int(fs[0].stat().st_mtime // SEG)
        out = ["#EXTM3U", "#EXT-X-VERSION:3", f"#EXT-X-TARGETDURATION:{SEG + 2}", f"#EXT-X-MEDIA-SEQUENCE:{first}"]
        for i, f in enumerate(fs):
            out += ["#EXT-X-DISCONTINUITY" if i == 0 else "", f"#EXTINF:{SEG}.0,", f"/api/pc/live/seg/{f.name}"]
        return Response("\n".join(x for x in out if x) + "\n", mimetype="application/vnd.apple.mpegurl", headers={"Cache-Control": "no-store"})

    @app.get("/api/pc/live/seg/<name>")
    def live_seg(name):
        if not re.fullmatch(r"b_\d{8}_\d{6}\.ts", name) or not ST["dir"] or not (ST["dir"] / name).exists():
            return Response("", status=404)
        return send_file(str(ST["dir"] / name), mimetype="video/mp2t", max_age=0)

    threading.Thread(target=_watcher, daemon=True).start()
    if prefs.get("live_auto") and prefs.get("live_url"):         # se vuelve a conectar sola con el enlace guardado
        def _auto():
            time.sleep(3)
            try:
                start(prefs.get("live_url"), prefs.get("live_name", ""))
            except Exception:
                pass
        threading.Thread(target=_auto, daemon=True).start()

    if os.name == "nt":
        try:
            import ctypes.wintypes  # noqa: F401
            threading.Thread(target=_hotkey_loop, daemon=True).start()
        except Exception:
            pass
