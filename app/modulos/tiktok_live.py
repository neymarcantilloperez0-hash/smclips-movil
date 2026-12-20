# -*- coding: utf-8 -*-
TITULO = "TikTok LIVE en vivo"
"""
TikTok LIVE (y cualquier directo con enlace m3u8/flv): graba POR PARTES y saca clips MIENTRAS el directo sigue.

Cómo funciona
  1. Resuelve la dirección real del directo con yt-dlp (-g) o usa la que tú pegues si es un .m3u8/.flv directo.
  2. FFmpeg graba copiando el stream (sin recodificar, sin gastar batería) y lo corta en partes de N minutos (.ts).
     Si se corta la conexión, reconecta solo; si la dirección caduca, la vuelve a pedir. Nada se pierde: cada parte ya cerrada queda a salvo.
  3. Cada parte terminada se convierte en un trabajo normal de SmClips (mismo análisis de mejores momentos, IA, títulos, editor y exportación),
     con 20 s de contexto de la parte anterior para no cortar momentos justo en la unión. Los clips salen mientras el directo sigue.
  4. Avisa cuando hay clips nuevos y se detiene solo cuando el directo termina (o con el botón Detener).

Se maneja desde la pantalla «🔴 TikTok LIVE» (/live) o pegando el link del directo en «Crear clips».
"""
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36")
SESSIONS = {}                 # sid -> estado (se guarda en data/live/sessions.json)
LOCK = threading.RLock()
CLIP = None
LIVE_DIR = None
MIN_FREE_GB = 1.0             # si queda menos espacio libre, se detiene la grabación para no llenar el celular
DEFAULTS = {"seg_min": 5, "overlap": 20, "quality": "720", "wait_min": 30}


# ---------------------------------------------------------------- utilidades
def _now():
    return time.time()


def _hms(sec):
    sec = int(max(0, sec))
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def _save_state():
    try:
        with LOCK:
            data = {sid: {k: v for k, v in s.items() if not k.startswith("_")} for sid, s in SESSIONS.items()}
        tmp = LIVE_DIR / "sessions.json.tmp"
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, LIVE_DIR / "sessions.json")
    except Exception:
        pass


def _log(s, msg):
    line = time.strftime("%H:%M:%S ") + msg
    s["log"].append(line)
    del s["log"][:-60]
    try:
        s["_job"]["log"].append(msg)
    except Exception:
        pass


def _stage(s, text, pct=None):
    s["stage"] = text
    j = s.get("_job")
    if j is not None:
        j["stage"] = text
        if pct is not None:
            j["progress"] = pct


def live_target(url):
    """Devuelve (url_normalizada, usuario) si el enlace es un LIVE de TikTok; (url, '') si es un .m3u8/.flv directo; None si no es un LIVE."""
    url = (url or "").strip()
    if re.match(r"^@?[A-Za-z0-9_.]{2,40}$", url) and not url.lower().startswith("http"):
        u = url.lstrip("@")
        return f"https://www.tiktok.com/@{u}/live", u
    if not re.match(r"https?://", url, re.I):
        return None
    pu = urllib.parse.urlparse(url)
    host = (pu.hostname or "").lower()
    path = pu.path or ""
    if re.search(r"\.(m3u8|flv)(\?|$)", url, re.I):
        return url, ""
    if host == "tiktok.com" or host.endswith(".tiktok.com"):
        if not re.search(r"/@[^/]+", path):              # enlace corto (vt.tiktok.com/xxx): se sigue la redirección
            try:
                rq = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
                with urllib.request.urlopen(rq, timeout=12) as r:
                    return live_target(r.geturl()) if r.geturl() != url else None
            except Exception:
                return None
        m = re.search(r"/@([^/?#]+)", path)
        user = m.group(1) if m else ""
        if "/video/" in path or "/photo/" in path:       # un video normal, no un directo
            return None
        if "/live" in path or path.rstrip("/").count("/") <= 1:   # /@usuario/live  o  /@usuario (perfil)
            return f"https://www.tiktok.com/@{user}/live", user
    return None


LAST_RAW = {}          # usuario/url -> último mensaje crudo de yt-dlp (para mostrarlo en pantalla)

_OFFLINE_RE = re.compile(r"not currently live|is offline|currently offline|isn't live|is not live|not live|user is not live|"
                         r"live (has )?ended|stream (has )?ended|broadcast (has )?ended|live is over|room (is )?(closed|not found)|"
                         r"no longer live|finished", re.I)


def _unesc(t):
    return t.replace("\\u002F", "/").replace("\\u0026", "&").replace("\\/", "/").replace("&amp;", "&")


UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"


def _http(url, ua=UA_PC, timeout=20):
    rq = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Language": "es,en;q=0.8", "Referer": "https://www.tiktok.com/"})
    with urllib.request.urlopen(rq, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def _walk(o, key):
    """Busca una clave en un JSON anidado; devuelve todos los valores que encuentra."""
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                out.append(v)
            out.extend(_walk(v, key))
    elif isinstance(o, list):
        for v in o:
            out.extend(_walk(v, key))
    return out


def _pick_from_stream_data(sd, quality):
    """sd = texto JSON de TikTok con calidades (origin/hd/sd/ld) y formatos (hls/flv). Devuelve la mejor dirección."""
    try:
        d = json.loads(sd) if isinstance(sd, str) else sd
        data = d.get("data") or {}
    except Exception:
        return ""
    order = {"480": ["ld", "sd", "hd", "origin"], "720": ["sd", "hd", "ld", "origin"], "best": ["origin", "hd", "sd", "ld"]}.get(str(quality), ["sd", "hd", "ld", "origin"])
    for q in order:
        m = (data.get(q) or {}).get("main") or {}
        for fmt in ("hls", "flv"):
            u = _unesc(str(m.get(fmt) or ""))
            if u.startswith("http"):
                return u
    return ""


def _from_room_json(o, quality):
    """Saca (url, estado) de cualquier JSON de TikTok que traiga liveRoom / stream_data. estado: 'live'|'ended'|''."""
    for sd in _walk(o, "stream_data"):
        u = _pick_from_stream_data(sd, quality)
        if u:
            return u, "live"
    for m in _walk(o, "hls_pull_url_map") + _walk(o, "flv_pull_url"):
        if isinstance(m, dict):
            for k in ("SD2", "SD1", "HD1", "FULL_HD1"):
                u = _unesc(str(m.get(k) or ""))
                if u.startswith("http"):
                    return u, "live"
    for k in ("hls_pull_url", "rtmp_pull_url"):
        for u in _walk(o, k):
            if isinstance(u, str) and u.startswith("http"):
                return _unesc(u), "live"
    st = [x for x in _walk(o, "status") if isinstance(x, int)]
    if 4 in st and 2 not in st:
        return "", "ended"
    return "", ""


def scrape_stream(url, quality="720"):
    """Plan B cuando yt-dlp dice «no está en vivo» o falla: pregunta directo a TikTok (página pública y su API de LIVE).
    Devuelve (url, '') / ('', 'offline') / ('', 'error:texto'). Deja en LAST_RAW lo que respondió cada intento."""
    m = re.search(r"/@([^/?#]+)", url)
    user = m.group(1) if m else ""
    notes, room_id, ended = [], "", False
    tries = []
    if user:
        tries.append(("api-live", f"https://www.tiktok.com/api/live/detail/?aid=1988&uniqueId={urllib.parse.quote(user)}"))
        tries.append(("api-room", f"https://www.tiktok.com/api-live/user/room/?aid=1988&uniqueId={urllib.parse.quote(user)}&sourceType=54"))
    tries.append(("pagina", url))
    for name, u in tries:
        try:
            txt = _http(u)
        except Exception as e:
            notes.append(f"{name}: {str(e)[:60]}")
            continue
        objs = []
        try:
            objs.append(json.loads(txt))
        except Exception:
            for mm in re.finditer(r'<script[^>]*id="(?:__UNIVERSAL_DATA_FOR_REHYDRATION__|SIGI_STATE)"[^>]*>(.*?)</script>', txt, re.S):
                try:
                    objs.append(json.loads(mm.group(1)))
                except Exception:
                    pass
        for o in objs:
            link, stt = _from_room_json(o, quality)
            if link:
                return link, ""
            ended = ended or stt == "ended"
            if not room_id:
                for rid in _walk(o, "roomId") + _walk(o, "room_id"):
                    if str(rid).isdigit() and str(rid) != "0":
                        room_id = str(rid)
                        break
        if not objs:                                         # texto plano: buscar direcciones sueltas
            raw = _unesc(txt)
            c = re.findall(r'https?://[^"\\\s<>]+?\.(?:m3u8|flv)[^"\\\s<>]*', raw)
            c = [x for x in c if "pull" in x or "tiktokcdn" in x or "webcast" in x]
            if c:
                c.sort(key=lambda x: (".m3u8" not in x, len(x)))
                return c[0], ""
        notes.append(f"{name}: sin video")
    if room_id:                                              # plan C: pedir los datos de la sala por su número
        try:
            o = json.loads(_http(f"https://webcast.tiktok.com/webcast/room/info/?aid=1988&room_id={room_id}"))
            link, stt = _from_room_json(o, quality)
            if link:
                return link, ""
            ended = ended or stt == "ended"
            notes.append("sala: sin video")
        except Exception as e:
            notes.append("sala: " + str(e)[:60])
    LAST_RAW[url + "#scrape"] = " | ".join(notes)[:220]
    if ended:
        return "", "offline"
    return "", "error:" + " | ".join(notes)[:160]


def resolve_stream(url, quality):
    """Pide a yt-dlp la dirección real del directo; si falla, lee la página pública (plan B).
    Devuelve (url, '') o ('', 'offline'|'bloqueado'|'no_soportado'|'error:texto'). El mensaje crudo queda en LAST_RAW[url]."""
    cmd = CLIP.ytdlp_cmd()
    if not cmd:
        return "", "error:Falta yt-dlp. En Termux: pip install yt-dlp"
    fmt = {"480": "best[height<=480]/best", "720": "best[height<=720]/best", "best": "best"}.get(str(quality), "best[height<=720]/best")
    args = cmd + ["-g", "--no-playlist", "--no-warnings", "-f", fmt, "--user-agent", UA] + list(CLIP.dl_extra(url)) + [url]
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    except Exception as e:
        LAST_RAW[url] = str(e)[:200]
        return scrape_stream(url) if "tiktok.com" in url else ("", "error:" + str(e)[:150])
    out = [x.strip() for x in (r.stdout or "").splitlines() if x.strip().startswith("http")]
    if r.returncode == 0 and out:
        LAST_RAW.pop(url, None)
        return out[0], ""
    txt = ((r.stderr or "") + (r.stdout or "")).strip()
    LAST_RAW[url] = (txt.splitlines()[-1] if txt else "sin detalle")[:220]
    low = txt.lower()
    yt_off = bool(_OFFLINE_RE.search(low))
    if "tiktok.com" in url:                                   # yt-dlp se equivoca seguido («not currently live» con el directo encendido): se pregunta directo a TikTok
        u2, why2 = scrape_stream(url, quality)
        if u2:
            LAST_RAW.pop(url, None)
            return u2, ""
        extra = LAST_RAW.get(url + "#scrape")
        if extra:
            LAST_RAW[url] = (LAST_RAW[url] + " · plan B: " + extra)[:300]
    if yt_off:
        return "", "offline"
    if any(k in low for k in ("403", "forbidden", "captcha", "login", "sign in", "verify", "private")):
        return "", "bloqueado"
    if "unsupported url" in low or "no suitable extractor" in low:
        return "", "no_soportado"
    return "", "error:" + LAST_RAW[url]


MSG_FIN = {
    "bloqueado": ("TikTok bloqueó el acceso automático al LIVE (pide iniciar sesión, hay restricción regional o anti-bot). "
                  "Prueba: Ajustes → Actualizar yt-dlp; o pega aquí el enlace .m3u8/.flv del directo si lo consigues; o sube una grabación."),
    "no_soportado": ("Tu yt-dlp no reconoce este enlace de LIVE. Actualízalo (Ajustes → Diagnóstico → Actualizar yt-dlp) y vuelve a intentar."),
}


# ---------------------------------------------------------------- grabación
def _start_ffmpeg(s, src, seg_dir, start_no):
    seg_s = int(s["seg_min"] * 60)
    hdr = "Referer: https://www.tiktok.com/\r\nOrigin: https://www.tiktok.com\r\n"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-nostdin", "-user_agent", UA, "-headers", hdr,
           "-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "8",
           "-rw_timeout", "25000000", "-i", src, "-map", "0:v:0?", "-map", "0:a:0?", "-c", "copy",
           "-f", "segment", "-segment_time", str(seg_s), "-segment_format", "mpegts", "-reset_timestamps", "1",
           "-segment_start_number", str(start_no), str(seg_dir / "seg_%05d.ts")]
    if not re.match(r"https?://", src):      # archivo o udp local: sin opciones de http
        i = cmd.index("-user_agent")
        del cmd[i:i + 4]
        for o in ("-reconnect", "-reconnect_streamed"):
            j = cmd.index(o)
            del cmd[j:j + 2]
        j = cmd.index("-reconnect_delay_max")
        del cmd[j:j + 2]
    errf = open(seg_dir / "ffmpeg.log", "a")
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=errf, **(CLIP._prio_kw(True) if hasattr(CLIP, "_prio_kw") else {}))


def _seg_files(seg_dir):
    return sorted(seg_dir.glob("seg_*.ts"))


def _next_no(seg_dir, s):
    fs = _seg_files(seg_dir)
    last = max([int(re.search(r"(\d+)", f.stem).group(1)) for f in fs], default=-1)
    return max(last + 1, s.get("_next_seg", 0))


def recorder(sid):
    s = SESSIONS[sid]
    wj = s["_job"]
    seg_dir = LIVE_DIR / sid
    seg_dir.mkdir(parents=True, exist_ok=True)
    direct = s["direct"]
    url = s["target"]
    t_wait0 = _now()
    offline_checks = 0
    fast_fail = 0
    recorded_any = bool(s.get("rec_seconds"))
    reason = ""
    try:
        while not wj.get("cancel"):
            # 1) dirección real
            if direct:
                src, why = url, ""
            else:
                _stage(s, f"🔎 Buscando el directo de @{s['user']}…")
                src, why = resolve_stream(url, s["quality"])
            if not src:
                if why == "offline":
                    if recorded_any:
                        offline_checks += 1
                        if offline_checks >= 3:
                            reason = "El directo terminó."
                            break
                    elif _now() - t_wait0 > s["wait_min"] * 60:
                        reason = f"@{s['user']} no entró en directo en {s['wait_min']} min."
                        break
                    else:
                        raw = LAST_RAW.get(url, "")
                        _stage(s, f"⏳ No encuentro a @{s['user']} en directo; vuelvo a mirar cada 30 s." + (f" TikTok responde: {raw}" if raw else ""))
                        if raw and s.get("_lastlog") != raw:
                            s["_lastlog"] = raw
                            _log(s, "TikTok / yt-dlp dice: " + raw)
                    for _ in range(30):
                        if wj.get("cancel"):
                            break
                        time.sleep(1)
                    continue
                if why in MSG_FIN:
                    reason = MSG_FIN[why] + ((" Detalle: " + LAST_RAW[url]) if LAST_RAW.get(url) else "")
                    s["error"] = True
                    break
                offline_checks += 1
                _log(s, "No pude abrir el directo (" + why.replace("error:", "")[:120] + "). Reintento…")
                if offline_checks >= 6:
                    reason = "No pude conectar con el directo tras varios intentos. " + why.replace("error:", "")[:160]
                    s["error"] = True
                    break
                time.sleep(10)
                continue
            offline_checks = 0
            # 2) grabar
            n0 = _next_no(seg_dir, s)
            t0 = _now()
            proc = _start_ffmpeg(s, src, seg_dir, n0)
            wj["proc"] = proc
            _log(s, f"🔴 Grabando (parte {n0 + 1} en adelante).")
            recorded_any = True
            s["status"] = "grabando"
            while proc.poll() is None:
                if wj.get("cancel"):
                    proc.terminate()
                    break
                s["rec_seconds"] = s.get("_rec_base", 0) + (_now() - t0)
                free = shutil.disk_usage(str(seg_dir)).free / 1e9
                if free < MIN_FREE_GB:
                    proc.terminate()
                    reason = f"Poco espacio libre ({free:.1f} GB): detuve la grabación para no llenar el celular."
                    s["error"] = True
                    wj["cancel"] = True
                    break
                _stage(s, f"🔴 Grabando @{s['user']} · {_hms(s['rec_seconds'])} · {len(s['parts'])} partes · {s['clips_total']} clips",
                       min(95, 5 + (s["rec_seconds"] / 60) % 90))
                time.sleep(2)
            try:
                proc.wait(timeout=8)
            except Exception:
                proc.kill()
            wj["proc"] = None
            ran = _now() - t0
            s["_rec_base"] = s.get("_rec_base", 0) + ran
            s["_next_seg"] = _next_no(seg_dir, s)
            if wj.get("cancel"):
                break
            if direct and proc.returncode == 0 and ran > 3:
                reason = "El directo terminó."            # un .m3u8/.flv directo que cierra limpio = fin de la transmisión
                break
            fast_fail = fast_fail + 1 if ran < 12 else 0
            if fast_fail >= 5:
                reason = "La grabación se corta a los pocos segundos una y otra vez. " + (MSG_FIN["bloqueado"] if not direct else "")
                s["error"] = True
                break
            _log(s, "La transmisión se cortó; compruebo si el directo sigue…")
            time.sleep(3)
    except Exception as e:
        reason = "Error inesperado en la grabación: " + str(e)[:200]
        s["error"] = True
        CLIP.logx("error", "live", reason)
    finally:
        s["_rec_done"] = True
        s["_reason"] = reason or ("Grabación detenida." if wj.get("cancel") else "El directo terminó.")


# ---------------------------------------------------------------- partes -> trabajos de análisis
def _ffprobe_dur(p):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def _make_part(s, seg, k, seg_dir):
    """Une el final de la parte anterior (contexto) + esta parte en un MP4 listo para analizar. Devuelve (ruta, segundos_de_contexto)."""
    out = seg_dir / f"parte_{k + 1:03d}.mp4"
    tail = seg_dir / "tail_prev.ts"
    ov = 0.0
    lst = seg_dir / f"list_{k}.txt"
    use_tail = tail.exists() and s["overlap"] > 0
    if use_tail:
        ov = _ffprobe_dur(tail)
        lst.write_text(f"file '{tail}'\nfile '{seg}'\n", encoding="utf-8")
        src = ["-f", "concat", "-safe", "0", "-i", str(lst)]
    else:
        src = ["-i", str(seg)]
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin"] + src + ["-c", "copy", "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart", str(out)],
                       capture_output=True, text=True)
    if r.returncode or not out.exists() or out.stat().st_size < 10000:
        # plan B: recodificar rápido (más lento pero más tolerante con cortes raros)
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin"] + src + ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                                                                                   "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)],
                           capture_output=True, text=True)
        if r.returncode or not out.exists():
            raise RuntimeError("no pude preparar la parte: " + (r.stderr or "")[-200:])
    # guarda el final de ESTA parte como contexto de la siguiente
    try:
        nt = seg_dir / "tail_next.ts"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-sseof", f"-{int(s['overlap'])}", "-i", str(seg), "-c", "copy", str(nt)],
                       capture_output=True, timeout=120)
        if nt.exists() and nt.stat().st_size > 5000:
            os.replace(nt, tail)
    except Exception:
        pass
    lst.unlink(missing_ok=True)
    return out, ov


def _submit_part(s, part_path, k, ov):
    """Crea el trabajo de análisis igual que si subieras el archivo: devuelve el id del trabajo."""
    form = dict(s["form"])
    form.update({"path": str(part_path), "url": "", "manual": "0", "mode": form.get("mode", ""),
                 "streamer": s["user"], "streamer_name": s.get("name") or s["user"]})
    per = max(2, int(-(-int(float(form.get("n_clips") or 20) * s["seg_min"]) // 60)))
    form["n_clips"] = str(min(50, per))
    with CLIP.app.test_client() as c:
        r = c.post("/api/analyze", data=form)
        j = r.get_json(silent=True) or {}
    if not j.get("id"):
        raise RuntimeError(j.get("error") or "el análisis no arrancó")
    jid = j["id"]
    try:
        job = CLIP.get_job(jid)
        t_abs = s["parts_started"].get(str(k)) or time.strftime("%H:%M")
        job["label"] = f"🔴 {s['name'] or s['user']} · parte {k + 1} · {t_abs}"
        CLIP.save_job(job)
    except Exception:
        pass
    return jid


def _watch_part(s, jid, k, ov):
    """Espera a que termine el análisis de la parte; quita los clips que solo viven en el contexto repetido y avisa."""
    def run():
        t0 = _now()
        while _now() - t0 < 4 * 3600:
            try:
                job = CLIP.get_job(jid)
            except Exception:
                return
            st = job.get("status")
            if st in ("ready", "error", "cancelled"):
                break
            time.sleep(4)
        else:
            return
        info = {"id": jid, "k": k + 1, "status": st, "clips": 0}
        if st == "ready":
            try:
                if ov > 1:
                    job["clips"] = [c for c in job["clips"] if float(c.get("t_peak", c.get("start", 0)) or 0) >= ov - 1]
                    CLIP.save_job(job)
                info["clips"] = len(job["clips"])
            except Exception:
                pass
            if info["clips"]:
                s["clips_total"] = s.get("clips_total", 0) + info["clips"]
                try:
                    CLIP.notify("🔴 Clips nuevos del LIVE", f"{info['clips']} clips de {s['name'] or s['user']} (parte {k + 1})",
                                key=f"live-{s['id']}-{k}", url="/#job=" + jid)
                except Exception:
                    pass
                _log(s, f"✅ Parte {k + 1}: {info['clips']} clips listos.")
            else:
                _log(s, f"Parte {k + 1}: sin momentos destacados.")
        else:
            _log(s, f"⚠️ Parte {k + 1}: el análisis terminó con estado «{st}».")
        for p in s["parts"]:
            if p["id"] == jid:
                p.update(info)
        _save_state()
    threading.Thread(target=run, daemon=True).start()


def processor(sid):
    """Convierte en trabajos las partes ya cerradas. Corre junto con el grabador y termina cuando este termina."""
    s = SESSIONS[sid]
    seg_dir = LIVE_DIR / sid
    done = set(s.get("_done_segs", []))
    while True:
        fs = _seg_files(seg_dir)
        rec_done = s.get("_rec_done")
        ready = fs if rec_done else fs[:-1]          # la última aún se está escribiendo
        todo = [f for f in ready if f.name not in done]
        for seg in todo:
            k = int(re.search(r"(\d+)", seg.stem).group(1))
            dur = _ffprobe_dur(seg)
            if dur < 25 and not (rec_done and seg == fs[-1] and dur >= 15):
                _log(s, f"Parte {k + 1} muy corta ({dur:.0f} s): la salto.")
                done.add(seg.name)
                seg.unlink(missing_ok=True)
                continue
            try:
                s["parts_started"][str(k)] = time.strftime("%H:%M", time.localtime(_now() - dur))
                part, ov = _make_part(s, seg, k, seg_dir)
                jid = _submit_part(s, part, k, ov)
                s["parts"].append({"id": jid, "k": k + 1, "status": "analizando", "clips": 0, "dur": round(dur)})
                _log(s, f"📦 Parte {k + 1} ({_hms(dur)}) enviada a analizar.")
                _watch_part(s, jid, k, ov)
                done.add(seg.name)
                s["_done_segs"] = sorted(done)
                seg.unlink(missing_ok=True)        # el MP4 de la parte ya tiene todo; no se guarda el original dos veces
                _save_state()
            except Exception as e:
                _log(s, f"⚠️ Parte {k + 1}: {str(e)[:160]}")
                done.add(seg.name)
        if rec_done and not [f for f in _seg_files(seg_dir) if f.name not in done]:
            break
        time.sleep(4)
    finish(sid)


def finish(sid):
    s = SESSIONS[sid]
    wj = s["_job"]
    reason = s.get("_reason", "")
    # espera (sin bloquear mucho) a que terminen los análisis pendientes para dar el resumen
    t0 = _now()
    while _now() - t0 < 900 and any(p.get("status") == "analizando" for p in s["parts"]):
        _stage(s, f"⏳ Terminando de analizar las últimas partes…", 96)
        time.sleep(5)
    n_parts, n_clips = len(s["parts"]), s.get("clips_total", 0)
    s["status"] = "error" if s.get("error") else "terminado"
    s["ended"] = _now()
    s["summary"] = f"{reason} Se grabaron {_hms(s.get('rec_seconds', 0))} en {n_parts} partes y salieron {n_clips} clips."
    _stage(s, s["summary"], 100)
    wj["status"] = "error"          # la pantalla de trabajos muestra el mensaje; los clips viven en los trabajos «🔴 … parte N»
    wj["error"] = ("✅ " if not s.get("error") else "⚠️ ") + s["summary"] + " Búscalos en «Clips»: se llaman «🔴 " + (s["name"] or s["user"]) + " · parte N»."
    wj["progress"] = 100
    try:
        CLIP.notify("🔴 LIVE terminado" if not s.get("error") else "🔴 LIVE con problema", s["summary"][:140], key=f"live-end-{sid}", url="/live")
    except Exception:
        pass
    _save_state()


# ---------------------------------------------------------------- sesiones
def start_session(url, form, opts=None, resume_sid=None):
    tgt = live_target(url)
    if not tgt:
        raise ValueError("Ese enlace no parece un LIVE de TikTok. Usa https://www.tiktok.com/@usuario/live, @usuario, o un enlace .m3u8/.flv.")
    target, user = tgt
    direct = bool(re.search(r"\.(m3u8|flv)(\?|$)", target, re.I))
    if not user:
        user = "directo"
    opts = opts or {}
    sid = resume_sid or uuid.uuid4().hex[:8]
    with LOCK:
        for o in SESSIONS.values():
            if o["target"] == target and o["status"] in ("grabando", "esperando", "iniciando") and o["id"] != sid:
                raise ValueError(f"Ya estoy grabando ese directo (sesión {o['id']}). Ábrelo en «🔴 TikTok LIVE».")
    seg_min = max(2, min(15, float(opts.get("seg_min") or DEFAULTS["seg_min"])))
    if opts.get("seg_sec"):                      # solo para pruebas: partes de pocos segundos
        seg_min = max(20, min(600, float(opts["seg_sec"]))) / 60.0
    s = SESSIONS.get(sid) or {}
    s.update({"id": sid, "target": target, "user": user, "name": (form.get("streamer_name") or "").strip() or user, "direct": direct,
              "seg_min": seg_min, "overlap": max(0, min(60, int(float(opts.get("overlap", DEFAULTS["overlap"]))))),
              "quality": str(opts.get("quality") or DEFAULTS["quality"]), "wait_min": max(1, min(240, int(float(opts.get("wait_min") or DEFAULTS["wait_min"])))),
              "started": s.get("started") or _now(), "status": "iniciando", "stage": "Conectando…", "log": s.get("log", []), "parts": s.get("parts", []),
              "parts_started": s.get("parts_started", {}), "clips_total": s.get("clips_total", 0), "rec_seconds": s.get("rec_seconds", 0),
              "form": {k: form.get(k) for k in ("settings", "n_clips", "clip_len", "min_score", "rigor", "deep", "context", "no_limit", "mode", "streamer_name") if form.get(k) is not None},
              "error": False, "summary": ""})
    # trabajo «envoltorio»: es lo que ves en la pantalla de trabajos mientras dura el directo
    params = {"url": target if not direct else "", "file_name": None, "t_from": None, "t_to": None, "n_clips": 1, "clip_len": 40, "no_limit": True,
              "manual": False, "deep": False, "use_chat": False, "min_score": 0, "context": 0, "rigor": "normal", "marks": [],
              "streamer_name": s["name"], "streamer_slug": user}
    job = CLIP.new_job(params, f"🔴 LIVE · {s['name']}", CLIP.sanitize_settings({}), False)
    job["status"], job["stage"], job["progress"] = "running", "Conectando…", 3
    s["_job"], s["job_id"] = job, job["id"]
    s["_rec_base"] = s.get("rec_seconds", 0)
    s.pop("_rec_done", None)
    s.pop("_reason", None)
    with LOCK:
        SESSIONS[sid] = s
    _log(s, f"Sesión iniciada: {target} · partes de {seg_min:g} min · calidad {s['quality']}.")
    threading.Thread(target=recorder, args=(sid,), daemon=True, name=f"live-rec-{sid}").start()
    threading.Thread(target=processor, args=(sid,), daemon=True, name=f"live-proc-{sid}").start()
    _save_state()
    return s


def public(s):
    keys = ("id", "target", "user", "name", "status", "stage", "seg_min", "quality", "started", "ended", "rec_seconds", "clips_total", "summary", "error", "job_id")
    d = {k: s.get(k) for k in keys}
    d["parts"] = s.get("parts", [])
    d["log"] = s.get("log", [])[-25:]
    d["resumable"] = s.get("status") == "interrumpida"
    return d


# ---------------------------------------------------------------- arranque del módulo
def register(api):
    global CLIP, LIVE_DIR
    CLIP = api.clip
    from flask import jsonify, request, Response
    LIVE_DIR = Path(CLIP.DATA) / "live"
    LIVE_DIR.mkdir(parents=True, exist_ok=True)
    # sesiones de antes: si el servidor se apagó mientras grababan, quedan «interrumpidas» (se pueden reanudar)
    try:
        old = json.loads((LIVE_DIR / "sessions.json").read_text(encoding="utf-8"))
        for sid, s in old.items():
            if s.get("status") in ("grabando", "esperando", "iniciando"):
                s["status"] = "interrumpida"
                s["summary"] = "El servidor se detuvo mientras grababa. Las partes ya cerradas se analizaron; puedes reanudar."
            s.setdefault("log", [])
            s.setdefault("parts", [])
            SESSIONS[sid] = s
    except Exception:
        pass
    # limpieza: carpetas de sesiones viejas (más de 8 días)
    try:
        for d in LIVE_DIR.iterdir():
            if d.is_dir() and time.time() - d.stat().st_mtime > 8 * 86400:
                shutil.rmtree(d, ignore_errors=True)
    except Exception:
        pass

    def hook(url, form):
        """Lo llama /api/analyze: si el link es un LIVE, empieza a grabar y devuelve el trabajo-envoltorio."""
        t = live_target(url)
        if not t or not t[1]:          # solo TikTok (los .m3u8 sueltos siguen el flujo normal de VOD de Kick/Twitch)
            return None
        s = start_session(url, form)
        return jsonify({"id": s["job_id"], "live": s["id"]})
    CLIP.LIVE_HOOK[0] = hook

    @api.route("/api/live/start", methods=["POST"])
    def live_start():
        d = request.get_json(silent=True) or request.form.to_dict() or {}
        url = (d.get("url") or "").strip()
        try:
            s = start_session(url, d, d)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        return jsonify({"ok": True, "sid": s["id"], "id": s["job_id"]})

    @api.route("/api/live", methods=["GET"])
    def live_list():
        with LOCK:
            items = sorted(SESSIONS.values(), key=lambda x: -(x.get("started") or 0))
        return jsonify({"sessions": [public(x) for x in items[:30]]})

    @api.route("/api/live/<sid>", methods=["GET"])
    def live_get(sid):
        s = SESSIONS.get(sid)
        if not s:
            return jsonify({"error": "No existe esa sesión"}), 404
        return jsonify(public(s))

    @api.route("/api/live/<sid>/stop", methods=["POST"])
    def live_stop(sid):
        s = SESSIONS.get(sid)
        if not s or not s.get("_job"):
            return jsonify({"error": "Esa sesión no está activa"}), 404
        wj = s["_job"]
        wj["cancel"] = True
        p = wj.get("proc")
        try:
            if p:
                p.terminate()
        except Exception:
            pass
        _log(s, "Detenido por ti: analizo lo que ya se grabó.")
        return jsonify({"ok": True})

    @api.route("/api/live/<sid>/resume", methods=["POST"])
    def live_resume(sid):
        s = SESSIONS.get(sid)
        if not s or s.get("status") != "interrumpida":
            return jsonify({"error": "Solo se pueden reanudar sesiones interrumpidas"}), 400
        try:
            s2 = start_session(s["target"], s.get("form") or {}, {"seg_min": s["seg_min"], "overlap": s["overlap"], "quality": s["quality"],
                                                                  "wait_min": s["wait_min"]}, resume_sid=sid)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        return jsonify({"ok": True, "id": s2["job_id"]})

    @api.route("/live", methods=["GET"])
    def live_page():
        p = Path(CLIP.BASE) / "static" / "live.html"
        return Response(p.read_text(encoding="utf-8") if p.is_file() else "Falta static/live.html", mimetype="text/html",
                        headers={"Cache-Control": "no-cache"})
