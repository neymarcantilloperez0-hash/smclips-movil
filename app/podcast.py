# -*- coding: utf-8 -*-
"""
podcast.py · Detectar personas y saber quién habla (para el Editor Pro)

  POST /api/pe/people    {media, t0, t1}                 -> personas (caras) detectadas + miniatura
  POST /api/pe/speakers  {media, t0, t1, people:[...]}   -> tramos [{s,e,p}] de quién habla (tiempos relativos a t0)
  GET  /api/pe/people/thumb/<mid>/<k>                    -> miniatura de la persona k

Cómo funciona (sin servicios externos, todo local):
  - Caras: OpenCV (cascadas Haar) sobre ~14 fotogramas repartidos. Las personas de un podcast casi no se mueven,
    así que se agrupan por posición y se queda con las que aparecen en varios fotogramas.
  - Quién habla: movimiento de la BOCA de cada persona (zona baja de la cara, restando el movimiento de la parte alta
    para no confundir un movimiento de cabeza) SOLO mientras hay voz en el audio. Cambia de persona cuando otra se mueve
    claramente más que la actual durante ~0,6 s y han pasado al menos ~1,5 s del último cambio. En las pausas se queda
    con quien hablaba, y espera a que termine antes de cambiar.
  Es una estimación: con el audio mezclado no se puede saber la voz de cada uno, así que es lo que se ve en pantalla.
  Si falta OpenCV el editor lo dice y sigue funcionando todo lo demás.
"""
import subprocess as _sp
import statistics
from pathlib import Path

import numpy as np
from flask import abort, jsonify, request, send_file

try:
    import cv2
except Exception:                      # el .exe puede ir sin OpenCV
    cv2 = None

_C = {}


def _even(n):
    return max(2, int(round(n / 2.0)) * 2)


def _raw_gray(src, t0, dur, fps, w, h):
    r = _sp.run([_C["ff"](), "-v", "error", "-nostdin", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", src, "-an",
                 "-vf", f"fps={fps:.4f},scale={w}:{h}", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                capture_output=True, timeout=600)
    buf = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(buf) // (w * h)
    return buf[: n * w * h].reshape(n, h, w) if n else np.zeros((0, h, w), np.uint8)


def _audio_rms(src, t0, dur, step):
    """Energía de la voz cada `step` segundos (mono, 8 kHz)."""
    r = _sp.run([_C["ff"](), "-v", "error", "-nostdin", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", src, "-vn", "-ac", "1",
                 "-ar", "8000", "-f", "s16le", "-"], capture_output=True, timeout=600)
    a = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32)
    if a.size < 800:
        return None
    k = max(1, int(8000 * step))
    n = a.size // k
    return np.sqrt((a[: n * k].reshape(n, k) ** 2).mean(axis=1))


def _cascades():
    """Haar de OpenCV si el paquete los trae; si no, el LBP que va incluido en static/ (OpenCV, licencia BSD)."""
    out = []
    try:
        base = cv2.data.haarcascades
        for n in ("haarcascade_frontalface_alt2.xml", "haarcascade_frontalface_default.xml"):
            c = cv2.CascadeClassifier(base + n)
            if not c.empty():
                out.append(c)
    except Exception:
        pass
    here = Path(__file__).resolve().parent
    for f in (here / "static" / "lbpcascade_frontalface.xml", here / "lbpcascade_frontalface.xml"):
        if f.exists():
            c = cv2.CascadeClassifier(str(f))
            if not c.empty():
                out.append(c)
                break
    return out


def _sk_detector():
    """Plan B: detector de scikit-image (mismo modelo LBP de OpenCV), por si el OpenCV instalado no trae modelos."""
    try:
        from skimage.feature import Cascade
        from skimage import data
        return Cascade(data.lbp_frontal_face_cascade_filename())
    except Exception:
        return None


def _faces_in(gray, ms, cas, sk):
    """-> lista de (x, y, w, h) en píxeles de `gray`."""
    if cas:
        g = cv2.equalizeHist(gray)
        for c in cas:
            fs = c.detectMultiScale(g, scaleFactor=1.08, minNeighbors=6, minSize=(ms, ms))
            if len(fs):
                return [tuple(map(int, f)) for f in fs]
        return []
    if sk is not None:
        h, w = gray.shape
        r = sk.detect_multi_scale(gray, scale_factor=1.25, step_ratio=1, min_size=(ms, ms), max_size=(w // 2, h // 2))
        return [(int(d["c"]), int(d["r"]), int(d["width"]), int(d["height"])) for d in r]
    raise RuntimeError("No hay detector de caras: instala opencv-python-headless (versión 4) o scikit-image.")


def detect_people(src, vw, vh, t0, t1, n=14):
    """-> (personas, nfotogramas). Cada persona: {x,y,w,h (0-1, esquina sup-izq), n, t (seg. del mejor fotograma)}."""
    W = 800
    H = _even(W * vh / max(1, vw))
    dur = max(0.5, t1 - t0)
    fr = _raw_gray(src, t0, dur, n / dur, W, H)
    if not len(fr):
        raise RuntimeError("No pude leer fotogramas del vídeo.")
    cas = _cascades() if cv2 is not None else []
    sk = None if cas else _sk_detector()
    ms = max(24, int(W * 0.035))
    dets = []
    for fi, g in enumerate(fr):
        for (x, y, w, h) in _faces_in(g, ms, cas, sk):
            dets.append((fi, (x + w / 2) / W, (y + h / 2) / H, w / W, h / H))
    clus = []
    for fi, cx, cy, w, h in dets:
        for c in clus:
            if abs(c["cx"] - cx) < 0.6 * max(w, c["w"]) and abs(c["cy"] - cy) < 0.9 * max(h, c["h"]) and fi not in c["fr"]:
                c["m"].append((fi, cx, cy, w, h)); c["fr"].add(fi)
                c["cx"] = statistics.median(m[1] for m in c["m"]); c["cy"] = statistics.median(m[2] for m in c["m"])
                c["w"] = statistics.median(m[3] for m in c["m"]); c["h"] = statistics.median(m[4] for m in c["m"])
                break
        else:
            clus.append({"cx": cx, "cy": cy, "w": w, "h": h, "m": [(fi, cx, cy, w, h)], "fr": {fi}})
    need = max(2, int(0.25 * len(fr)))
    keep = sorted([c for c in clus if len(c["m"]) >= need], key=lambda c: c["cx"])
    out = []
    for c in keep:
        best = max(c["m"], key=lambda m: m[3])
        out.append({"x": round(c["cx"] - c["w"] / 2, 4), "y": round(c["cy"] - c["h"] / 2, 4), "w": round(c["w"], 4), "h": round(c["h"], 4),
                    "n": len(c["m"]), "t": round(t0 + best[0] * dur / len(fr), 2)})
    return out, len(fr)


def _regions(p, W, H):
    x, y, w, h = p["x"] * W, p["y"] * H, p["w"] * W, p["h"] * H
    clip = lambda a, lo, hi: int(max(lo, min(hi, a)))
    mouth = (clip(y + .58 * h, 0, H - 2), clip(y + 1.04 * h, 1, H), clip(x + .18 * w, 0, W - 2), clip(x + .82 * w, 1, W))
    upper = (clip(y + .05 * h, 0, H - 2), clip(y + .5 * h, 1, H), clip(x + .1 * w, 0, W - 2), clip(x + .9 * w, 1, W))
    return mouth, upper


def speaker_segments(scores, speech, fps, hold=1.5, confirm=0.6):
    """scores: lista (una por persona) de arrays; speech: bool por fotograma. -> [(i0, i1, persona)] (índices de fotograma)."""
    P = len(scores)
    n = len(speech)
    if P == 0 or n == 0:
        return []
    if P == 1:
        return [(0, n, 0)]
    dt = 1.0 / fps
    cur, cand, cand_t, last = None, None, 0.0, -99.0
    who = [None] * n
    for i in range(n):
        t = i * dt
        if speech[i]:
            sc = [scores[p][i] for p in range(P)]
            b = int(np.argmax(sc))
            if cur is None:
                if sc[b] > 1e-3:
                    cur, last = b, t
            elif b != cur and sc[b] > 1.4 * sc[cur] + 0.15:
                cand_t = cand_t + dt if cand == b else dt
                cand = b
                if cand_t >= confirm and t - last >= hold:
                    cur, last, cand, cand_t = b, t, None, 0.0
            else:
                cand, cand_t = None, 0.0
        who[i] = cur
    first = next((w for w in who if w is not None), None)
    if first is None:
        return [(0, n, 0)]
    who = [first if w is None else w for w in who]
    seg, s = [], 0
    for i in range(1, n + 1):
        if i == n or who[i] != who[s]:
            seg.append((s, i, who[s]))
            s = i
    return seg


def speakers(src, vw, vh, hasaudio, t0, t1, people, fps=8):
    W = 640
    H = _even(W * vh / max(1, vw))
    dur = max(0.5, t1 - t0)
    fr = _raw_gray(src, t0, dur, fps, W, H).astype(np.int16)
    n = len(fr)
    if n < 3:
        raise RuntimeError("No pude leer fotogramas del vídeo.")
    d = np.abs(np.diff(fr, axis=0))
    d = np.concatenate([d[:1], d], axis=0)
    scores = []
    for p in people:
        (my0, my1, mx0, mx1), (uy0, uy1, ux0, ux1) = _regions(p, W, H)
        m = d[:, my0:my1, mx0:mx1].reshape(n, -1).mean(axis=1) if my1 > my0 and mx1 > mx0 else np.zeros(n)
        u = d[:, uy0:uy1, ux0:ux1].reshape(n, -1).mean(axis=1) if uy1 > uy0 and ux1 > ux0 else np.zeros(n)
        s = np.maximum(0.0, m - 0.7 * u)
        s = np.convolve(s, np.ones(5) / 5, mode="same")
        s = np.maximum(0.0, s - float(np.median(s)))
        scores.append(s)
    speech = np.ones(n, dtype=bool)
    if hasaudio:
        rms = _audio_rms(src, t0, dur, 1.0 / fps)
        if rms is not None and len(rms):
            if len(rms) < n:
                rms = np.concatenate([rms, np.zeros(n - len(rms))])
            rms = rms[:n]
            thr = max(25.0, 0.3 * float(np.percentile(rms, 90)))
            speech = np.convolve((rms > thr).astype(np.float32), np.ones(3), mode="same") > 0
    seg = speaker_segments(scores, speech, fps)
    out = [{"s": round(a / fps, 2), "e": round(min(b / fps, dur), 2), "p": int(p)} for a, b, p in seg]
    talk = {}
    for s in out:
        talk[s["p"]] = round(talk.get(s["p"], 0) + s["e"] - s["s"], 1)
    return out, talk


def register(app, db, D, ffbin, num):
    _C["ff"] = ffbin

    @app.post("/api/pe/people")
    def pe_people():
        d = request.get_json(silent=True) or {}
        rec = db().get(d.get("media"))
        if not rec or rec.get("kind") != "video":
            return jsonify({"error": "Selecciona un clip de vídeo."}), 400
        t0 = max(0.0, num(d.get("t0"), 0))
        t1 = min(rec["dur"], max(t0 + 1, num(d.get("t1"), rec["dur"])))
        try:
            people, nf = detect_people(rec["src"], rec["w"], rec["h"], t0, t1)
        except Exception as e:
            return jsonify({"error": str(e)[:200]}), 500
        mid = rec["id"]
        for k, p in enumerate(people):
            pad = 0.5
            cw, ch = p["w"] * (1 + pad * 2), p["h"] * (1 + pad * 2)
            x0, y0 = max(0.0, p["x"] - p["w"] * pad), max(0.0, p["y"] - p["h"] * pad)
            cw, ch = min(cw, 1 - x0), min(ch, 1 - y0)
            f = D("people", f"{mid}_{k}.jpg")
            _sp.run([ffbin(), "-y", "-v", "error", "-nostdin", "-ss", f"{p['t']:.2f}", "-i", rec["src"], "-frames:v", "1",
                     "-vf", f"crop=iw*{cw:.4f}:ih*{ch:.4f}:iw*{x0:.4f}:ih*{y0:.4f},scale=96:96:force_original_aspect_ratio=decrease",
                     "-q:v", "4", str(f)], capture_output=True, timeout=60)
            p["id"] = k
            p["thumb"] = f"/api/pe/people/thumb/{mid}/{k}"
        msg = "" if people else "No vi caras claras. Prueba con un tramo donde se vean de frente, o con más luz."
        return jsonify({"people": people, "frames": nf, "msg": msg})

    @app.get("/api/pe/people/thumb/<mid>/<int:k>")
    def pe_people_thumb(mid, k):
        f = D("people", f"{''.join(c for c in mid if c.isalnum())}_{k}.jpg")
        if not f.exists():
            abort(404)
        return send_file(str(f), mimetype="image/jpeg")

    @app.post("/api/pe/speakers")
    def pe_speakers():
        d = request.get_json(silent=True) or {}
        rec = db().get(d.get("media"))
        if not rec or rec.get("kind") != "video":
            return jsonify({"error": "Selecciona un clip de vídeo."}), 400
        people = [{k: num(p.get(k)) for k in ("x", "y", "w", "h")} for p in (d.get("people") or [])][:8]
        if not people:
            return jsonify({"error": "Primero pulsa «Detectar personas»."}), 400
        t0 = max(0.0, num(d.get("t0"), 0))
        t1 = min(rec["dur"], max(t0 + 1, num(d.get("t1"), rec["dur"])))
        try:
            seg, talk = speakers(rec["src"], rec["w"], rec["h"], bool(rec.get("hasAudio")), t0, t1, people)
        except Exception as e:
            return jsonify({"error": str(e)[:200]}), 500
        return jsonify({"segments": seg, "talk": talk})
