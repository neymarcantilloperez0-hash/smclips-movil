# -*- coding: utf-8 -*-
"""SmClips Móvil v6.5 · COMPILACIÓN de mejores momentos.

Toma los mejores momentos de un stream ya analizado y los pega en UN solo video de 1-2 minutos:
cortes secos (sin transición, sin silencio entre uno y otro), subtítulos palabra por palabra, logos del streamer.
Tú eliges cuáles entran, el orden, dónde empieza y termina cada uno y puedes agregar tus propios cortes.

Reutiliza el render normal de SmClips (layout, subtítulos, logos, perfil del streamer) para cada corte y luego los une.
Los cortes ya renderizados se guardan: si cambias uno solo, solo ese se vuelve a renderizar.

Se registra con init(app, clip_module, data_dir)."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path

from flask import jsonify, request, send_file, abort

C = None
DATA = None
_LOCK = threading.RLock()
COMPS = {}                 # jid -> {cid: registro}
_N = [900000]              # números de render propios (no chocan con los exports normales)
MAX_SEGS = 40
MAX_TOTAL = 600.0
LAYOUTS_OK = ("entero", "solonegro", "solo", "soloblur", "fill", "auto", "smart", "split", "cam", "game", "horizontal")


def _err(msg, code=400):
    return jsonify({"error": msg}), code


# ============================================================== almacenamiento
def _dir(j):
    d = Path(j["dir"]) / "comp"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load(j):
    jid = j["id"]
    with _LOCK:
        if jid in COMPS:
            return COMPS[jid]
        d = {}
        try:
            d = json.loads((Path(j["dir"]) / "compilaciones.json").read_text(encoding="utf-8"))
        except Exception:
            d = {}
        for r in d.values():
            r["cancel"] = False
            if r.get("status") in ("queued", "running"):
                r["status"], r["error"] = "error", "Se cerró la app mientras armaba la compilación. Pulsa «Armar de nuevo»."
        COMPS[jid] = d
        return d


def _save(j):
    try:
        d = _load(j)
        out = {k: {a: b for a, b in v.items() if not a.startswith("_") and a != "cancel"} for k, v in d.items()}
        tmp = Path(j["dir"]) / "compilaciones.json.tmp"
        tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, Path(j["dir"]) / "compilaciones.json")
    except Exception:
        pass


def _pub(r, j=None):
    keys = ("id", "name", "created", "status", "progress", "stage", "error", "dur", "layout", "captions", "segments", "file", "done_parts", "n_parts", "kind", "gallery")
    d = {k: r.get(k) for k in keys}
    d["kind"] = r.get("kind") or "comp"
    d["ready"] = (bool(r.get("file")) or d["kind"] == "cortes") and r.get("status") == "done"
    if d["kind"] == "cortes" and j is not None:
        parts = []
        for k, seg in enumerate(r.get("segments") or []):
            names = r.get("part_files") or []
            nm = names[k] if k < len(names) else None
            ok = bool(nm) and (_dir(j) / nm).is_file()
            parts.append({"k": k, "title": seg.get("title") or "", "start": seg.get("start"), "end": seg.get("end"),
                          "dur": round(float(seg["end"]) - float(seg["start"]), 1), "ok": ok})
        d["parts"] = parts
    return d


# ============================================================== sugerencia automática
def suggest(j, target=90.0, order="time", seg_max=16.0, seg_min=4.0):
    """Elige los mejores momentos hasta llegar a ~target segundos. Devuelve lista de segmentos."""
    total = float((j.get("meta") or {}).get("duration") or 0)
    pool = []
    for c in j.get("clips") or []:
        if not isinstance(c, dict) or c.get("noise") or c.get("empty"):
            continue
        try:
            st, en = float(c["start"]), float(c["end"])
        except Exception:
            continue
        if en - st < 2:
            continue
        pool.append(c)
    pool.sort(key=lambda c: (-(c.get("intensity") or 0), c.get("i") or 0))
    segs, used = [], 0.0
    for c in pool:
        if used >= target:
            break
        st, en = float(c["start"]), float(c["end"])
        dur = en - st
        if dur > seg_max:                                   # clip largo: nos quedamos con la parte donde está el pico
            pk = c.get("t_peak")
            try:
                pk = float(pk)
            except Exception:
                pk = st + dur * 0.55
            a = min(max(st, pk - seg_max * 0.6), en - seg_max)
            st, en = a, a + seg_max
        if total:
            st, en = max(0.0, st), min(total, en)
        if en - st < seg_min:
            continue
        if any(not (en <= s["start"] or st >= s["end"]) for s in segs):     # no repetir el mismo momento
            continue
        segs.append({"i": c.get("i"), "start": round(st, 2), "end": round(en, 2), "title": str(c.get("title") or "")[:80],
                     "intensity": c.get("intensity") or 0, "thumb": f"/api/pc/v64/thumb/{j['id']}/{c.get('i')}"})
        used += en - st
    if order == "score":
        pass
    else:
        segs.sort(key=lambda s: s["start"])
    return segs, round(sum(s["end"] - s["start"] for s in segs), 1)


def _clean_segs(j, raw):
    total = float((j.get("meta") or {}).get("duration") or 86400)
    clips = {c.get("i") for c in (j.get("clips") or []) if isinstance(c, dict)}
    first = next(iter(sorted(x for x in clips if x is not None)), None)
    out, s_tot = [], 0.0
    for r in (raw or [])[:MAX_SEGS]:
        try:
            st, en = float(r.get("start")), float(r.get("end"))
        except Exception:
            continue
        st, en = max(0.0, st), min(total, en)
        if en - st < 1.5:
            continue
        en = min(en, st + 90)
        i = r.get("i") if r.get("i") in clips else first
        if i is None:
            continue
        out.append({"i": i, "start": round(st, 2), "end": round(en, 2), "title": str(r.get("title") or "")[:80]})
        s_tot += en - st
    if s_tot > MAX_TOTAL:
        raise ValueError(f"Son {int(s_tot)} s en total; el máximo es {int(MAX_TOTAL)} s (10 min). Quita algunos cortes.")
    return out


# ============================================================== render
def _part_key(j, seg, layout, caps, s):
    raw = json.dumps(["v2-sin-zoom", seg["i"], round(seg["start"], 2), round(seg["end"], 2), layout, bool(caps), str(s.get("resolution")),
                      bool(s.get("watermark"))], sort_keys=True)
    return hashlib.sha1(raw.encode()).hexdigest()[:14]


def _render_part(j, seg, layout, caps, s, rec):
    """Renderiza UN corte con el render normal y lo deja en comp/part_<clave>.mp4. Reusa si ya existe."""
    key = _part_key(j, seg, layout, caps, s)
    dest = _dir(j) / f"part_{key}.mp4"
    if dest.is_file() and dest.stat().st_size > 1000:
        return dest
    c = C.clip_by_i(j, seg["i"]) or {}
    with _LOCK:
        _N[0] += 1
        n = _N[0]
    sub = {"dir": j["dir"], "n": n, "i": seg["i"], "status": "running", "progress": 0, "stage": "Preparando…", "log": C.JobLog(f"{j['id'][:6]}/k{n}"),
           "file": None, "error": None, "cancel": False, "proc": None, "title": "", "layout": layout, "created": C.now(), "dur": 0,
           "lane": "bulk", "title_on": False}
    rec["_sub"] = sub
    item = {"i": seg["i"], "start": seg["start"], "end": seg["end"], "title": "", "layout": layout, "title_on": False, "n": n,
            "captions": bool(caps), "cap_style": "palabra", "transition": "none", "loop_fade": False, "progress_bar": False,
            "hook_first": False, "sfx_auto": False, "t_peak": c.get("t_peak"), "cat": c.get("cat")}
    fc = j.get("facecam") or C.default_cam()
    try:
        f = C.render_clip(j, sub, item, s, fc)
    finally:
        rec["_sub"] = None
    src = Path(j["dir"]) / f
    if not src.is_file():
        raise RuntimeError("El render no dejó archivo")
    shutil.move(str(src), str(dest))
    return dest


def _concat(parts, out, log):
    lst = out.with_suffix(".txt")
    lst.write_text("".join("file '" + str(p).replace("'", "'\\''") + "'\n" for p in parts), encoding="utf-8")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not out.is_file() or out.stat().st_size < 1000:
        log.append("La unión directa falló; la rehago recodificando: " + (r.stderr or "")[-150:])
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("No pude unir los cortes: " + (r.stderr or "")[-200:])
    try:
        lst.unlink()
    except Exception:
        pass


def _run(j, rec):
    jid = j["id"]
    try:
        s = C.sanitize_settings({"layout": rec["layout"], "titles": False, "captions": bool(rec["captions"]), "outro": False, "loop_fade": False,
                                 "progress_bar": False, "save_gallery": False, "zoom_peak": False, "peak_flash": False,
                                 "follow_action": False}, j.get("settings"))
        s["titles"], s["zoom_peak"], s["peak_flash"], s["follow_action"] = False, False, False, False     # sin zoom ni destellos: corte limpio
        segs = rec["segments"]
        rec["n_parts"], rec["done_parts"] = len(segs), 0
        rec["status"] = "running"
        with C.RENDER_SEM:
            C._LANE.fast = False
            parts = []
            for k, seg in enumerate(segs):
                if rec.get("cancel"):
                    raise C.Cancelled()
                rec["stage"] = f"Corte {k + 1} de {len(segs)}…"
                rec["progress"] = int(5 + 85 * k / max(1, len(segs)))
                parts.append(_render_part(j, seg, rec["layout"], rec["captions"], s, rec))
                rec["done_parts"] = k + 1
        rec["part_files"] = [x.name for x in parts]
        if rec.get("kind") == "cortes":
            rec["dur"] = round(sum(x["end"] - x["start"] for x in segs), 1)
            sf = _safe_name(rec)
            rec["gallery"] = _deliver(j, rec, [(x, f"{sf}_{rec['id']}_corte{k + 1:02d}.mp4") for k, x in enumerate(parts)])
            rec["file"], rec["status"], rec["progress"], rec["stage"] = None, "done", 100, "Listos"
            try:
                C.notify("✅ Cortes sueltos listos", f"{len(segs)} cortes para guardar", key=f"smclips-comp-{rec['id']}", url="/#job=" + jid)
            except Exception:
                pass
            _gc(j)
            _save(j)
            return
        rec["stage"], rec["progress"] = "Uniendo los cortes (sin transiciones)…", 93
        out = _dir(j) / f"compilacion_{rec['id']}.mp4"
        _concat(parts, out, j["log"])
        try:
            rec["dur"] = round(C.probe(out)["duration"], 1)
        except Exception:
            rec["dur"] = round(sum(x["end"] - x["start"] for x in segs), 1)
        rec["gallery"] = _deliver(j, rec, [(out, f"{_safe_name(rec)}_{rec['id']}.mp4")])
        rec["file"], rec["status"], rec["progress"], rec["stage"] = out.name, "done", 100, "Lista"
        try:
            C.notify("✅ Compilación lista", f"{int(rec['dur'])} s con {len(segs)} cortes", key=f"smclips-comp-{rec['id']}", url="/#job=" + jid)
        except Exception:
            pass
        _gc(j)
    except C.Cancelled:
        rec["status"], rec["stage"] = "cancelled", "Cancelada"
    except Exception as e:
        rec["status"], rec["error"] = "error", str(e)[:400]
        j["log"].append("Compilación: " + str(e)[:300])
    _save(j)


def _deliver(j, rec, pairs):
    """Copia a Descargas (sale en la galería) igual que los clips normales: gallery_dir() + media_scan(). No lanza errores."""
    try:
        d = C.gallery_dir()
        if not d:
            return {"ok": False, "msg": "Sin permiso de almacenamiento: en Termux escribe termux-setup-storage, acepta, y pulsa «Guardar en la galería».", "files": []}
        got = []
        for src, nm in pairs:
            dst = Path(d) / nm
            shutil.copyfile(str(src), str(dst))
            if not dst.is_file() or dst.stat().st_size != Path(src).stat().st_size:
                raise RuntimeError("el archivo quedó incompleto")
            got.append(nm)
            try:
                C.media_scan(dst)
            except Exception:
                pass
        return {"ok": True, "msg": "", "files": got}
    except Exception as e:
        return {"ok": False, "msg": "No pude copiar a la galería: " + str(e)[:140], "files": []}


def _safe_name(rec):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", rec.get("name") or "SmClips").strip("_")[:40] or "SmClips"


def _gc(j):
    """Borra cortes guardados que ya no usa ninguna compilación."""
    try:
        keep = set()
        for r in _load(j).values():
            for seg in r.get("segments", []):
                pass
        # (los cortes se identifican por clave; se conservan los de las compilaciones existentes)
        alive = set()
        s = C.sanitize_settings({}, j.get("settings"))
        for r in _load(j).values():
            ss = C.sanitize_settings({"layout": r["layout"], "captions": bool(r["captions"])}, j.get("settings"))
            for seg in r.get("segments", []):
                alive.add(f"part_{_part_key(j, seg, r['layout'], r['captions'], ss)}.mp4")
        for f in _dir(j).glob("part_*.mp4"):
            if f.name not in alive and time.time() - f.stat().st_mtime > 3600:
                f.unlink()
    except Exception:
        pass


# ============================================================== rutas
def init(app, clip_module, data_dir):
    global C, DATA
    C, DATA = clip_module, Path(data_dir)

    def job_or_404(jid):
        if not re.fullmatch(r"[0-9a-f]{12}", jid) or jid not in C.JOBS:
            abort(404)
        return C.JOBS[jid]

    @app.get("/api/pc/v65/compila/<jid>/sugerir")
    def v65_sugerir(jid):
        j = job_or_404(jid)
        if j.get("status") != "ready":
            return _err("El análisis todavía no termina")
        try:
            target = max(20.0, min(MAX_TOTAL, float(request.args.get("target", 90))))
        except Exception:
            target = 90.0
        segs, tot = suggest(j, target, request.args.get("order", "time"))
        return jsonify({"segments": segs, "total": tot, "target": target, "source_dur": (j.get("meta") or {}).get("duration"),
                        "has_clips": bool(j.get("clips"))})

    def _revisar_archivos(j):
        """Si el video de una compilación «lista» ya no está en el celular, se marca para armarla de nuevo (los cortes se conservan)."""
        for r in _load(j).values():
            if r.get("status") == "done" and r.get("kind") == "cortes":
                if not all((_dir(j) / n).is_file() for n in (r.get("part_files") or ["x"])):
                    r["status"], r["error"] = "error", "Algunos cortes ya no están guardados en el celular. Pulsa «Armar de nuevo»."
                continue
            if r.get("status") == "done" and r.get("file") and not (_dir(j) / r["file"]).is_file():
                r["status"], r["file"] = "error", None
                r["error"] = "El video de esta compilación ya no está guardado en el celular. Pulsa «Armar de nuevo»: tus cortes siguen aquí."
                try:
                    j["log"].append("Compilación %s: el archivo no estaba en disco" % r.get("id"))
                except Exception:
                    pass

    @app.get("/api/pc/v65/compila/<jid>")
    def v65_lista(jid):
        j = job_or_404(jid)
        _revisar_archivos(j)
        items = sorted(_load(j).values(), key=lambda r: -r.get("created", 0))
        return jsonify({"items": [_pub(r, j) for r in items]})

    @app.post("/api/pc/v65/compila/<jid>")
    def v65_crear(jid):
        j = job_or_404(jid)
        if j.get("status") != "ready":
            return _err("El análisis todavía no termina")
        d = request.get_json(silent=True) or {}
        try:
            segs = _clean_segs(j, d.get("segments"))
        except ValueError as e:
            return _err(str(e))
        if not segs:
            return _err("Agrega al menos un corte")
        layout = d.get("layout") if d.get("layout") in LAYOUTS_OK else "entero"
        reg = _load(j)
        if any(r.get("status") in ("queued", "running") for r in reg.values()):
            return _err("Ya hay una compilación armándose. Espera a que termine o cancélala.", 409)
        cid = uuid.uuid4().hex[:8]
        rec = {"id": cid, "name": (str(d.get("name") or "").strip() or time.strftime("Cortes %d/%m %H:%M" if d.get("kind") == "cortes" else "Compilación %d/%m %H:%M"))[:60], "created": time.time(),
               "status": "queued", "progress": 0, "stage": "En cola…", "error": None, "dur": 0, "layout": layout,
               "captions": bool(d.get("captions", True)), "segments": segs, "file": None, "kind": "cortes" if d.get("kind") == "cortes" else "comp", "cancel": False, "n_parts": len(segs), "done_parts": 0}
        with _LOCK:
            reg[cid] = rec
        _save(j)
        threading.Thread(target=_run, args=(j, rec), daemon=True, name=f"comp-{cid}").start()
        return jsonify({"ok": True, "id": cid})

    @app.get("/api/pc/v65/compila/<jid>/<cid>")
    def v65_estado(jid, cid):
        j = job_or_404(jid)
        r = _load(j).get(cid)
        if not r:
            return _err("No existe", 404)
        return jsonify(_pub(r, j))

    @app.post("/api/pc/v65/compila/<jid>/<cid>/cancel")
    def v65_cancel(jid, cid):
        j = job_or_404(jid)
        r = _load(j).get(cid)
        if not r:
            return _err("No existe", 404)
        r["cancel"] = True
        sub = r.get("_sub")
        if sub:
            sub["cancel"] = True
            p = sub.get("proc")
            try:
                if p:
                    p.terminate()
            except Exception:
                pass
        return jsonify({"ok": True})

    @app.delete("/api/pc/v65/compila/<jid>/<cid>")
    def v65_borrar(jid, cid):
        j = job_or_404(jid)
        reg = _load(j)
        r = reg.get(cid)
        if not r:
            return _err("No existe", 404)
        if r.get("status") in ("queued", "running"):
            return _err("Cancélala primero")
        if r.get("file"):
            try:
                (_dir(j) / r["file"]).unlink()
            except Exception:
                pass
        with _LOCK:
            reg.pop(cid, None)
        _save(j)
        _gc(j)
        return jsonify({"ok": True})

    @app.get("/api/pc/v65/compila/<jid>/<cid>/file")
    def v65_archivo(jid, cid):
        j = job_or_404(jid)
        r = _load(j).get(cid)
        if not r or not r.get("file"):
            return _err("Esa compilación no existe o todavía no está lista", 404)
        p = _dir(j) / r["file"]
        if not p.is_file():
            _revisar_archivos(j)
            return _err("El video de esa compilación ya no está en el celular. Arma la compilación de nuevo.", 404)
        safe = re.sub(r"[^A-Za-z0-9 ._-]", "", r.get("name") or "compilacion").strip() or "compilacion"
        return send_file(str(p), mimetype="video/mp4", conditional=True, as_attachment=bool(request.args.get("download")),
                         download_name=safe + ".mp4")

    @app.get("/api/pc/v65/compila/<jid>/<cid>/corte/<int:k>")
    def v65_corte(jid, cid, k):
        """Un corte suelto ya renderizado (para guardarlo o llevarlo a otro editor)."""
        j = job_or_404(jid)
        r = _load(j).get(cid)
        names = (r or {}).get("part_files") or []
        if not r or k < 0 or k >= len(names):
            return _err("Ese corte no existe o todavía no está listo", 404)
        p = _dir(j) / names[k]
        if not p.is_file():
            _revisar_archivos(j)
            return _err("Ese corte ya no está en el celular. Pulsa «Armar de nuevo».", 404)
        safe = re.sub(r"[^A-Za-z0-9 ._-]", "", r.get("name") or "cortes").strip() or "cortes"
        return send_file(str(p), mimetype="video/mp4", conditional=True, as_attachment=bool(request.args.get("download")),
                         download_name=f"{safe} corte {k + 1}.mp4")

    @app.post("/api/pc/v65/compila/<jid>/<cid>/guardar")
    def v65_guardar(jid, cid):
        """Copia la compilación o los cortes sueltos a la carpeta Descargas del celular (sale en la galería).
        Lo hace el propio servidor (Termux), sin pasar por la APK ni por el gestor de descargas de Android."""
        j = job_or_404(jid)
        r = _load(j).get(cid)
        if not r:
            return _err("No existe", 404)
        d = request.get_json(silent=True) or {}
        what = d.get("what", "file")
        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", r.get("name") or "SmClips").strip("_")[:40] or "SmClips"
        todo = []                                   # (origen, nombre destino)
        names = r.get("part_files") or []
        if what == "file":
            if not r.get("file") or not (_dir(j) / r["file"]).is_file():
                return _err("El video de esa compilación ya no está en el celular. Arma la compilación de nuevo.", 404)
            todo.append((_dir(j) / r["file"], f"{safe}_{cid}.mp4"))
        elif what == "all":
            for k, n in enumerate(names):
                if (_dir(j) / n).is_file():
                    todo.append((_dir(j) / n, f"{safe}_{cid}_corte{k + 1:02d}.mp4"))
        else:
            try:
                k = int(what)
                if not (0 <= k < len(names)) or not (_dir(j) / names[k]).is_file():
                    raise ValueError
            except Exception:
                return _err("Ese corte ya no está en el celular. Pulsa «Armar de nuevo».", 404)
            todo.append((_dir(j) / names[k], f"{safe}_{cid}_corte{k + 1:02d}.mp4"))
        if not todo:
            return _err("No hay nada para guardar. Pulsa «Armar de nuevo».", 404)
        dest_dir = C.gallery_dir()
        if not dest_dir:
            return _err("El celular no ha dado permiso de almacenamiento a Termux. En Termux escribe: termux-setup-storage (acepta el permiso) y vuelve a intentar.", 409)
        saved = []
        try:
            for src, nm in todo:
                dst = Path(dest_dir) / nm
                shutil.copyfile(str(src), str(dst))
                if not dst.is_file() or dst.stat().st_size != Path(src).stat().st_size:
                    raise RuntimeError("el archivo copiado quedó incompleto (¿falta espacio o permiso?)")
                saved.append(nm)
                try:
                    C.media_scan(dst)
                except Exception:
                    pass
        except Exception as e:
            return _err("No pude copiar a la galería: " + str(e)[:150], 500)
        return jsonify({"ok": True, "saved": saved, "dir": str(dest_dir)})

    @app.get("/api/pc/v65/compila/<jid>/<cid>/editar")
    def v65_editar(jid, cid):
        """Ruta del video ya armado, para abrirlo en el editor (recortar, dividir, etc.) como un video subido."""
        j = job_or_404(jid)
        r = _load(j).get(cid)
        if not r or not r.get("file"):
            return _err("Esa compilación todavía no está lista", 404)
        p = _dir(j) / r["file"]
        if not p.is_file():
            return _err("No encuentro el video de esa compilación", 404)
        return jsonify({"path": str(p), "name": r.get("name") or "Compilación"})

    @app.get("/api/pc/v65/src/<jid>")
    def v65_fuente(jid):
        """El video de análisis (para ver cada corte mientras lo ajustas)."""
        j = job_or_404(jid)
        name = j.get("orig") if j.get("params", {}).get("file_name") else j.get("low")
        if not name:
            abort(404)
        p = Path(j["dir"]) / str(name)
        if not p.is_file():
            abort(404)
        return send_file(str(p), conditional=True)
