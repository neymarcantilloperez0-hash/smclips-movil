# -*- coding: utf-8 -*-
"""SmClips Móvil v6.4
  · miniaturas de los clips siempre con imagen (se crean al pedirlas y quedan en caché)
  · reacción automática: el clip empieza justo donde está la reacción (grito, risa, susto) y no «en frío»
  · reanudar exportaciones si Termux se cerró en medio
  · limpieza automática de errores (logs) y clips viejos, con ajustes
  · cola de exportación visible, y datos del Modo Streamer
Se registra con init(app, clip_module, data_dir)."""
import json
import os
import threading
import time
from pathlib import Path

from flask import jsonify, request, send_file, abort

C = None
DATA = None
_LOCK = threading.RLock()
PEND_FILE = "pending_exports.json"
CFG_FILE = "v64_cfg.json"
CFG_DEF = {"reaction": True, "clean_on": True, "logs_days": 7, "clips_days": 30, "vod_days": 0}


# ============================================================== ajustes
def cfg_get():
    try:
        d = json.loads((DATA / CFG_FILE).read_text(encoding="utf-8"))
    except Exception:
        d = {}
    out = dict(CFG_DEF)
    for k, v in (d or {}).items():
        if k in CFG_DEF:
            out[k] = v
    for k in ("logs_days", "clips_days", "vod_days"):
        try:
            out[k] = max(0, min(365, int(out[k])))
        except Exception:
            out[k] = CFG_DEF[k]
    out["reaction"], out["clean_on"] = bool(out["reaction"]), bool(out["clean_on"])
    return out


def cfg_set(patch):
    d = cfg_get()
    for k, v in (patch or {}).items():
        if k in CFG_DEF:
            d[k] = v
    d = {k: d[k] for k in CFG_DEF}
    (DATA / CFG_FILE).write_text(json.dumps(d), encoding="utf-8")
    return cfg_get()


# ============================================================== miniaturas
def thumb_file(jid, i):
    """Ruta de una miniatura del clip: la que ya existe, o la crea (portada del clip o un cuadro del video)."""
    j = C.JOBS.get(jid)
    if not j or j.get("trashed"):
        return None
    c = C.clip_by_i(j, i)
    if not c:
        return None
    jd = j["dir"]
    p = jd / ("thumb_%s.jpg" % i)
    if p.is_file() and p.stat().st_size > 200:
        return p
    try:
        if C.make_thumb(j, c) and p.is_file():
            try:
                C.save_job(j)
            except Exception:
                pass
            return p
    except Exception:
        pass
    # sin video bajado: usa un cuadro ya guardado del clip si lo hay
    for pat in ("cover_%s_*.jpg" % i, "frame_*.jpg"):
        g = sorted(jd.glob(pat), key=lambda x: -x.stat().st_mtime)
        if g:
            return g[0]
    return None


# ============================================================== reacción automática
def reaction_trim(job, clips, low, log=None):
    """Mueve el inicio de cada clip a ~1,3 s antes de la reacción (subida brusca de volumen) si el clip tarda en arrancar."""
    if not cfg_get()["reaction"] or not clips:
        return clips
    try:
        import v62
    except Exception:
        return clips
    path = job["dir"] / str(low)
    if not path.is_file():
        return clips
    moved = 0
    for c in clips[:90]:
        try:
            if c.get("marked"):
                continue
            a, b = float(c["start"]), float(c["end"])
            if b - a < 12:
                continue
            seg = min(b - a, 40.0)
            pcm = v62._pcm(path, a, seg)
            rms, _z = v62._frames(pcm)
            if len(rms) < 200:
                continue
            k = 5                                   # 100 ms
            lv = [sum(rms[x:x + k]) / k for x in range(0, len(rms) - k, k)]
            peak = max(lv) or 1.0
            if peak < 400:
                continue
            on = None
            for x in range(15, int(len(lv) * 0.7)):
                prev = sum(lv[max(0, x - 15):x]) / 15.0
                if lv[x] > 0.45 * peak and lv[x] > prev * 3.0 and prev < 0.3 * peak:
                    on = x * 0.1
                    break
            if on is None or on < 3.5:
                continue
            ns = a + on - 1.3
            if b - ns < 10:
                continue
            c["start"] = round(ns, 1)
            c["react"] = round(on - 1.3, 1)
            moved += 1
        except Exception:
            continue
    if log and moved:
        try:
            log("Reacción: %d clips ahora empiezan justo donde está la reacción." % moved)
        except Exception:
            pass
    return clips


# ============================================================== exportaciones que sobreviven al cierre
def _pend_load():
    try:
        return json.loads((DATA / PEND_FILE).read_text(encoding="utf-8"))
    except Exception:
        return []


def _pend_save(lst):
    try:
        (DATA / PEND_FILE).write_text(json.dumps(lst), encoding="utf-8")
    except Exception:
        pass


def _wrap_start_export():
    orig = C.start_export
    if getattr(orig, "_v64", False):
        return

    def wrapped(job, items, settings, lane="bulk"):
        ns = orig(job, items, settings, lane)
        try:
            s = C.sanitize_settings(settings, job.get("settings"))
            with _LOCK:
                lst = _pend_load()
                for it in items:
                    for e in job.get("exports", []):
                        if e.get("n") in ns and e.get("i") == it.get("i") and e.get("status") in ("queued", "running"):
                            lst = [x for x in lst if not (x["job"] == job["id"] and x["n"] == e["n"])]
                            lst.append({"job": job["id"], "n": e["n"], "item": json.loads(json.dumps(it, default=str)), "s": json.loads(json.dumps(s, default=str)),
                                        "lane": lane, "t": time.time()})
                _pend_save(lst[-60:])
            C.save_job(job)          # v6.7: queda anotado en disco desde el primer segundo (si Termux se cierra, se retoma)
        except Exception:
            pass
        return ns
    wrapped._v64 = True
    C.start_export = wrapped


def _pend_gc():
    with _LOCK:
        lst, keep = _pend_load(), []
        for x in lst:
            j = C.JOBS.get(x["job"])
            e = next((e for e in (j or {}).get("exports", []) if e.get("n") == x["n"]), None)
            if e and e.get("status") in ("queued", "running") and time.time() - x.get("t", 0) < 3 * 86400:
                keep.append(x)
        if len(keep) != len(lst):
            _pend_save(keep)


def _kill_orphan_ffmpeg():
    """Si Termux se cerró, un FFmpeg huérfano puede seguir gastando CPU sobre un clip que se va a rehacer: lo cierra."""
    import signal
    root = str(C.JOBS_DIR)
    n = 0
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit() or int(pid) == os.getpid():
                continue
            try:
                cmd = open("/proc/%s/cmdline" % pid, "rb").read().split(b"\0")[0].decode("utf-8", "ignore")
                if os.path.basename(cmd) != "ffmpeg":
                    continue
                if os.path.realpath("/proc/%s/cwd" % pid).startswith(root):
                    os.kill(int(pid), signal.SIGTERM)
                    n += 1
            except Exception:
                continue
    except Exception:
        pass
    return n


def _item_from_export(j, e):
    """Si no quedó anotado qué clip era, lo reconstruye con los datos del clip."""
    c = C.clip_by_i(j, e.get("i"))
    if not c or c.get("start") is None or c.get("end") is None:
        return None
    return {"i": e.get("i"), "start": c["start"], "end": c["end"], "title": e.get("title") or c.get("title") or "",
            "layout": e.get("layout") or "", "title_on": e.get("title_on", True)}


def resume_exports():
    """v6.7: después de abrir la app, los clips que ya estaban listos se quedan como están y los que faltaban
    (el que se estaba renderizando y los que esperaban) siguen EN ORDEN, sin volver al principio."""
    _kill_orphan_ffmpeg()
    with _LOCK:
        lst = _pend_load()
    known = {(x["job"], x["n"]) for x in lst}
    todo = []      # (job, n, item, settings, lane)
    for x in lst:
        try:
            j = C.JOBS.get(x["job"])
            if not j or j.get("trashed") or j.get("status") != "ready":
                continue
            e = next((e for e in j.get("exports", []) if e.get("n") == x["n"]), None)
            if not e or e.get("status") == "done":
                continue
            if e.get("status") == "error" and "Se cerró la app" not in str(e.get("error") or ""):
                continue
            todo.append((j, e, dict(x["item"]), x["s"], x.get("lane") or "bulk"))
        except Exception:
            continue
    for j in list(C.JOBS.values()):        # respaldo: clips cortados que no quedaron en la lista de pendientes
        try:
            if j.get("trashed") or j.get("status") != "ready":
                continue
            for e in j.get("exports", []):
                if (j["id"], e.get("n")) in known or e.get("status") != "error" or "Se cerró la app mientras creaba" not in str(e.get("error") or ""):
                    continue
                if e.get("lane") == "preview":
                    continue
                it = _item_from_export(j, e)
                if not it:
                    continue
                try:
                    st = C.sanitize_settings(j.get("settings") or {}, j.get("settings"))
                except Exception:
                    continue
                todo.append((j, e, it, json.loads(json.dumps(st, default=str)), e.get("lane") or "bulk"))
        except Exception:
            continue
    groups, order = {}, []
    for j, e, it, st, lane in sorted(todo, key=lambda t: (t[0]["id"], t[1].get("n", 0))):
        k = (j["id"], lane)
        if k not in groups:
            groups[k] = (j, st, lane, [])
            order.append(k)
        e["status"], e["error"], e["progress"], e["stage"] = "queued", None, 0, "Reanudando… (en su turno, sin volver al inicio)"
        e["cancel"], e["proc"] = False, None
        it["n"] = e["n"]
        c = C.clip_by_i(j, it.get("i"))
        it.setdefault("t_peak", c.get("t_peak") if c else None)
        it.setdefault("cat", c.get("cat") if c else None)
        groups[k][3].append((it, e))
    n = 0
    for k in order:
        j, st, lane, work = groups[k]
        threading.Thread(target=C.export_worker, args=(j, work, st, lane), daemon=True).start()     # un solo hilo por lote: mantiene el orden
        n += len(work)
        try:
            C.save_job(j)
        except Exception:
            pass
    with _LOCK:
        keep = [x for x in lst if any(e.get("n") == x["n"] and e.get("status") in ("queued", "running") for e in (C.JOBS.get(x["job"]) or {}).get("exports", []))]
        _pend_save(keep)
    if n:
        print("[SmClips] v6.7: sigo con %d clips que se cortaron (los ya terminados no se tocan)" % n)
    return n


# ============================================================== limpieza automática
def _dir_size(p):
    t = 0
    try:
        for f in p.rglob("*"):
            try:
                if f.is_file():
                    t += f.stat().st_size
            except Exception:
                pass
    except Exception:
        pass
    return t


def cleanup(dry=False):
    cf = cfg_get()
    now = time.time()
    fav = set()
    try:
        m = json.loads((DATA / "pc_meta.json").read_text(encoding="utf-8"))
        fav = {k for k, v in m.items() if isinstance(v, dict) and v.get("fav")}
    except Exception:
        pass
    freed, n_logs, n_clips, n_vod = 0, 0, 0, 0
    for j in list(C.JOBS.values()):
        jd = j.get("dir")
        if not jd or not Path(jd).is_dir() or j.get("status") in ("queued", "running"):
            continue
        busy = any(e.get("status") in ("queued", "running") for e in j.get("exports", []))
        # 1) errores y archivos de depuración viejos
        if cf["logs_days"]:
            cut = now - cf["logs_days"] * 86400
            for pat in ("err_*.log", "*.err", "ffmpeg_*.log", "frame_*.jpg", "prefetch_*", "thumbsrc_*.jpg", "title_*.png", "title_*.ass"):
                for f in Path(jd).glob(pat):
                    try:
                        if f.is_file() and f.stat().st_mtime < cut and not busy:
                            freed += f.stat().st_size
                            n_logs += 1
                            if not dry:
                                f.unlink()
                    except Exception:
                        pass
        # 2) clips exportados viejos (no favoritos ni publicados)
        if cf["clips_days"] and not busy:
            cut = now - cf["clips_days"] * 86400
            for e in list(j.get("exports", [])):
                try:
                    if e.get("status") != "done" or float(e.get("created") or now) > cut:
                        continue
                    c = C.clip_by_i(j, e.get("i")) or {}
                    if ("%s:%s" % (j["id"], e.get("i"))) in fav or c.get("published") or c.get("fav"):
                        continue
                    for key in (e.get("file"),):
                        if key and (Path(jd) / key).is_file():
                            freed += (Path(jd) / key).stat().st_size
                            if not dry:
                                (Path(jd) / key).unlink()
                    n_clips += 1
                    if not dry:
                        j["exports"].remove(e)
                        j["_v64_dirty"] = True
                except Exception:
                    pass
        # 3) video bajado de streams viejos (opcional): se vuelve a bajar si hace falta
        if cf["vod_days"] and not busy and float(j.get("created") or now) < now - cf["vod_days"] * 86400 and j.get("low"):
            f = Path(jd) / str(j["low"])
            try:
                if f.is_file():
                    freed += f.stat().st_size
                    n_vod += 1
                    if not dry:
                        f.unlink()
            except Exception:
                pass
    if not dry:
        for j in list(C.JOBS.values()):
            if j.pop("_v64_dirty", False):
                try:
                    C.save_job(j)
                except Exception:
                    pass
        # registro general de errores del servidor
        for lg in (DATA / "server.log", DATA / "errors.log"):
            try:
                if cf["logs_days"] and lg.is_file() and lg.stat().st_size > 2_000_000:
                    lg.write_text("", encoding="utf-8")
            except Exception:
                pass
    return {"freed_mb": round(freed / 1048576, 1), "logs": n_logs, "clips": n_clips, "vods": n_vod, "dry": dry}


def _clean_loop():
    time.sleep(90)
    while True:
        try:
            _pend_gc()
            if cfg_get()["clean_on"]:
                cleanup(False)
        except Exception:
            pass
        time.sleep(6 * 3600)


# ============================================================== cola y Modo Streamer
def queue_view():
    rows, run, que, done = [], 0, 0, 0
    now = time.time()
    for j in list(C.JOBS.values()):
        if j.get("trashed"):
            continue
        for e in j.get("exports", []):
            st = e.get("status")
            if st in ("queued", "running"):
                run += st == "running"
                que += st == "queued"
            elif st == "done" and now - float(e.get("created") or 0) < 3600:
                done += 1
            else:
                continue
            c = C.clip_by_i(j, e.get("i")) or {}
            rows.append({"job": j["id"], "n": e.get("n"), "i": e.get("i"), "title": e.get("title") or c.get("title") or "Clip", "status": st,
                         "progress": int(e.get("progress") or 0), "stage": str(e.get("stage") or "")[:60],
                         "thumb": "/api/pc/v64/thumb/%s/%s" % (j["id"], e.get("i")), "t": float(e.get("created") or 0)})
    rows.sort(key=lambda r: ({"running": 0, "queued": 1, "done": 2}.get(r["status"], 3), -r["t"]))
    return {"running": run, "queued": que, "done": done, "items": rows[:20]}


def streamers_view():
    try:
        import v61
        slug_of, name_of = v61._slug_of, v61._name_of
    except Exception:
        return []
    per = {}
    for j in sorted([x for x in C.JOBS.values() if not x.get("trashed")], key=lambda x: -float(x.get("created") or 0)):
        sl = slug_of(j)
        d = per.setdefault(sl, {"slug": sl, "name": name_of(j), "pending": 0, "exported": 0, "streams": 0, "last": float(j.get("created") or 0), "clips": []})
        d["streams"] += 1
        d["exported"] += sum(1 for e in j.get("exports", []) if e.get("status") == "done")
        for c in j.get("clips", []):
            try:
                st = C.default_pipeline_status(c, j)
            except Exception:
                st = ""
            if st in ("detected", "review"):
                d["pending"] += 1
            if st != "discarded" and len(d["clips"]) < 40:
                d["clips"].append({"job": j["id"], "i": c["i"], "title": c.get("title") or "", "score": int(round(float(c.get("intensity") or 0) * 10)),
                                   "thumb": "/api/pc/v64/thumb/%s/%s" % (j["id"], c["i"]), "t": float(j.get("created") or 0)})
    out = []
    for d in per.values():
        d["clips"].sort(key=lambda x: (-x["t"] // 86400, -x["score"]))
        d["clips"] = d["clips"][:6]
        out.append(d)
    out.sort(key=lambda x: -x["last"])
    return out


# ============================================================== registro
def init(app, clip_module, data_dir):
    global C, DATA
    C, DATA = clip_module, Path(data_dir)

    @app.get("/api/pc/v64/thumb/<jid>/<int:i>")
    def v64_thumb(jid, i):
        p = thumb_file(jid, i)
        if not p:
            abort(404)
        return send_file(p, mimetype="image/jpeg", max_age=3600)

    @app.get("/api/pc/v64/queue")
    def v64_queue():
        return jsonify(queue_view())

    @app.get("/api/pc/v64/streamers")
    def v64_streamers():
        return jsonify({"items": streamers_view()})

    @app.get("/api/pc/v64/cfg")
    def v64_cfg():
        return jsonify({"cfg": cfg_get(), "preview": cleanup(True)})

    @app.post("/api/pc/v64/cfg")
    def v64_cfg_set():
        return jsonify({"cfg": cfg_set(request.get_json(silent=True) or {})})

    @app.post("/api/pc/v64/cleanup")
    def v64_cleanup():
        return jsonify(cleanup(False))

    _wrap_start_export()
    threading.Thread(target=lambda: (time.sleep(6), resume_exports()), daemon=True).start()
    threading.Thread(target=_clean_loop, daemon=True).start()
    print("[SmClips] v64 listo: miniaturas, reacción, reanudar exportaciones, limpieza")
