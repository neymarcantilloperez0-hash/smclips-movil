# -*- coding: utf-8 -*-
"""SmClips Móvil v6.2
  · «Clips de hoy» de Kick: prueba los últimos VODs hasta encontrar uno que SÍ se pueda bajar
  · filtro inteligente de clips: distingue voz del streamer / música / silencio
  · escaneo de pantalla para ubicar la cámara y el gameplay (reencuadre inteligente)
Se registra con init(app, clip_module, data_dir)."""
import json
import math
import os
import shutil
import re
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path

C = None
DATA = None


# ============================================================== CLIPS DE HOY (Kick)
def kick_today(name, tries=6):
    """-> dict {url,title,duration,created,skipped:[...]} o {error:...}. Recorre los VODs más recientes."""
    slug = re.sub(r"[^A-Za-z0-9_.-]", "", str(name or ""))
    if not slug:
        return {"error": "Escribe el nombre del streamer."}
    try:
        from curl_cffi import requests as cr
    except Exception:
        return {"error": 'Falta curl-cffi. En Termux prueba: pip install "yt-dlp[default,curl-cffi]"'}
    hdr = {"Accept": "application/json", "Referer": "https://kick.com/", "User-Agent": "Mozilla/5.0"}
    try:
        r = cr.get(f"https://kick.com/api/v2/channels/{urllib.parse.quote(slug)}/videos", impersonate="chrome", timeout=25, headers=hdr)
    except Exception as e:
        return {"error": f"No pude consultar Kick: {str(e)[:120]}"}
    if r.status_code != 200:
        return {"error": f"Kick respondió HTTP {r.status_code}; no pude ver los VODs de {slug}."}
    try:
        data = r.json()
    except Exception:
        return {"error": "Kick respondió algo que no entiendo."}
    vids = data if isinstance(data, list) else (data.get("data") or data.get("videos") or data.get("livestreams") or [])
    if isinstance(vids, dict):
        vids = vids.get("data") or vids.get("videos") or []
    cands = []
    for v in vids if isinstance(vids, list) else []:
        if not isinstance(v, dict):
            continue
        nested = v.get("video") if isinstance(v.get("video"), dict) else {}
        vid = str(nested.get("uuid") or nested.get("id") or v.get("uuid") or v.get("video_uuid") or v.get("id") or "")
        if vid and re.fullmatch(r"[0-9a-fA-F-]{20,40}", vid):
            cands.append((v, vid))
    if not cands:
        return {"error": f"{slug} no tiene VODs públicos en Kick (o el canal no existe). Revisa el nombre o pega el enlace del VOD."}
    skipped = []
    for v, vid in cands[:max(1, tries)]:
        url = f"https://kick.com/{slug}/videos/{vid}"
        title = str(v.get("session_title") or v.get("title") or v.get("livestream_title") or "VOD")[:120]
        src = ""
        try:
            src = C._find_m3u8(v)
        except Exception:
            src = ""
        why = ""
        if not src:
            try:
                src, why = C.kick_vod_m3u8(url)
            except Exception as e:
                src, why = None, str(e)[:100]
        if src:
            return {"url": url, "title": title, "duration": str(v.get("duration") or v.get("length") or "")[:30],
                    "created": str(v.get("created_at") or v.get("published_at") or v.get("start_time") or "")[:50],
                    "skipped": skipped}
        skipped.append({"title": title, "why": (why or "sin enlace")[:140]})
    n = len(skipped)
    return {"error": f"Probé los últimos {n} VODs de {slug} y Kick no deja bajar ninguno ahora "
                     "(suele pasar si el directo sigue en vivo y su VOD aún no está listo, si ya expiró —Kick guarda 7 días— "
                     "o si es solo para suscriptores). Pega el enlace de un VOD que sí abras en el navegador.",
            "skipped": skipped}



# ============================================================== ESCANEO DE PANTALLA (cámara + gameplay)
SCAN = {}                     # jid -> {"state","msg","result","t"}
_SLOCK = threading.Lock()


def _iou(a, b):
    ax1, ay1, bx1, by1 = a["x"] + a["w"], a["y"] + a["h"], b["x"] + b["w"], b["y"] + b["h"]
    iw = max(0.0, min(ax1, bx1) - max(a["x"], b["x"]))
    ih = max(0.0, min(ay1, by1) - max(a["y"], b["y"]))
    inter = iw * ih
    u = a["w"] * a["h"] + b["w"] * b["h"] - inter
    return inter / u if u > 0 else 0.0


def _rect(r):
    if not isinstance(r, dict):
        return None
    try:
        x, y, w, h = (max(0.0, min(1.0, float(r[k]))) for k in ("x", "y", "w", "h"))
    except Exception:
        return None
    if w < 0.04 or h < 0.04:
        return None
    x, y = min(x, 1 - w), min(y, 1 - h)
    return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}


def _content_area(job, times):
    """Rectángulo del video sin bandas negras (cropdetect) en 0-1, o None si ocupa todo."""
    meta = job.get("meta") or {}
    W, H = int(meta.get("width") or 0), int(meta.get("height") or 0)
    low = job["dir"] / job["low"]
    if W <= 0 or H <= 0:
        return None
    boxes = []
    for t in times[:4]:
        try:
            r = subprocess.run(["ffmpeg", "-v", "info", "-nostdin", "-ss", f"{t:.2f}", "-i", str(low), "-t", "1.2", "-vf", "cropdetect=24:2:0",
                                "-f", "null", "-"], capture_output=True, text=True, timeout=40)
            m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", r.stderr or "")
            if m:
                boxes.append(tuple(int(v) for v in m[-1]))
        except Exception:
            pass
    if not boxes:
        return None
    # el recorte que SE REPITE (mediana): evita que una escena oscura engañe
    cw = sorted(b[0] for b in boxes)[len(boxes) // 2]
    ch = sorted(b[1] for b in boxes)[len(boxes) // 2]
    cx = sorted(b[2] for b in boxes)[len(boxes) // 2]
    cy = sorted(b[3] for b in boxes)[len(boxes) // 2]
    r = _rect({"x": cx / W, "y": cy / H, "w": cw / W, "h": ch / H})
    if not r or r["w"] * r["h"] > 0.97:
        return None
    return r


def _game_for(cam, content):
    """Zona de gameplay: todo el contenido, o lo que queda si la cámara es un panel pegado a un borde."""
    g = dict(content) if content else {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}
    if not cam:
        return g
    eps = 0.025
    touch_l, touch_r = cam["x"] <= g["x"] + eps, cam["x"] + cam["w"] >= g["x"] + g["w"] - eps
    touch_t, touch_b = cam["y"] <= g["y"] + eps, cam["y"] + cam["h"] >= g["y"] + g["h"] - eps
    # panel vertical (ocupa casi todo el alto) pegado a la izquierda o a la derecha
    if cam["h"] >= 0.85 * g["h"] and cam["w"] <= 0.5 * g["w"] and (touch_l ^ touch_r):
        if touch_r:
            g["w"] = max(0.2, cam["x"] - g["x"])
        else:
            nx = cam["x"] + cam["w"]
            g["w"] = max(0.2, g["x"] + g["w"] - nx)
            g["x"] = nx
    # panel horizontal (ocupa casi todo el ancho) arriba o abajo
    elif cam["w"] >= 0.85 * g["w"] and cam["h"] <= 0.5 * g["h"] and (touch_t ^ touch_b):
        if touch_b:
            g["h"] = max(0.2, cam["y"] - g["y"])
        else:
            ny = cam["y"] + cam["h"]
            g["h"] = max(0.2, g["y"] + g["h"] - ny)
            g["y"] = ny
    return {k: round(v, 4) for k, v in g.items()}


def _scan_run(jid, i, use_ai):
    st = SCAN[jid]

    def say(m):
        st["msg"] = m
    try:
        j = C.JOBS[jid]
        meta = j.get("meta") or {}
        dur = float(meta.get("duration") or 0)
        if dur <= 0 or not j.get("low"):
            raise RuntimeError("Este stream no tiene el video listo para escanear.")
        clip = None
        if i is not None:
            clip = next((c for c in j.get("clips", []) if c.get("i") == i), None)
        if clip:
            a0, a1 = float(clip["start"]), float(clip["end"])
            span = max(1.0, a1 - a0)
            times = [a0 + span * (k + 0.5) / 10.0 for k in range(10)]
            far = [dur * (k + 0.5) / 8.0 for k in range(8)]
            times = sorted(set(round(t, 2) for t in times + far if 0 <= t <= dur))[:16]
        else:
            times = [dur * (k + 0.5) / 14.0 for k in range(14)]
        tmid = times[len(times) // 2]
        cands = []

        def add(r, src, conf):
            r = _rect(r)
            if not r or r["w"] > 0.85 or r["h"] > 0.85:
                return
            for c in cands:
                if _iou(c, r) > 0.55:
                    c["agree"] = c.get("agree", 1) + 1
                    c["srcs"].append(src)
                    if conf > c["conf"]:
                        c.update({k: r[k] for k in ("x", "y", "w", "h")})
                        c["conf"] = conf
                    return
            cands.append({**r, "src": src, "srcs": [src], "conf": conf, "agree": 1})

        say("Buscando caras en el directo…")
        try:
            if getattr(C, "CAZ", None):
                add(C.CAZ.face_cam(j), "caras", 0.88)
        except Exception:
            pass
        say("Buscando el marco de la cámara en toda la pantalla…")
        try:
            add(C.detect_facecam_edges(j, times), "bordes", 0.8)
        except Exception:
            pass
        say("Buscando a la persona por color de piel…")
        try:
            add(C.detect_facecam_basic(j, times[:8]), "piel", 0.55)
        except Exception:
            pass
        if use_ai:
            say("Preguntándole a la IA…")
            try:
                if C.has_llm():
                    subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{tmid:.2f}", "-i", str(j["dir"] / j["low"]), "-frames:v", "1",
                                    "-vf", "scale='min(960,iw)':-2", "-q:v", "3", str(j["dir"] / "facecam_frame.jpg")], capture_output=True, timeout=40)
                    add(C.detect_facecam_ai(j), "ia", 0.85)
            except Exception:
                pass
        cur = _rect(j.get("facecam"))
        if cur and j.get("facecam_src") in ("manual", "perfil", "ia", "cv", "auto"):
            add(cur, "actual", 0.6)
        for c in cands:                                                     # varios métodos de acuerdo = más seguro
            c["conf"] = round(min(0.99, c["conf"] + 0.07 * (c["agree"] - 1)), 2)
        cands.sort(key=lambda c: -c["conf"])
        say("Midiendo el área de juego…")
        content = _content_area(j, times)
        best = cands[0] if cands else None
        for c in cands:
            c["game"] = _game_for(c, content)
        full = {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}
        st["result"] = {"cams": cands[:4], "game": (best["game"] if best else (content or full)), "content": content, "t": round(tmid, 1),
                        "aspect": round((int(meta.get("width") or 16)) / max(1, int(meta.get("height") or 9)), 4), "found": bool(best)}
        st["state"] = "done"
        say("Listo." if best else "No vi una cámara clara: márcala tú con los marcos.")
    except Exception as e:
        st["state"] = "error"
        st["msg"] = str(e)[:200]


# ---------------------------------------------------------------------------------------------------------------
#  VIGILANTE: ¿habla el streamer, suena música o hay silencio?  (v6.2)
#  Se mira el audio de cada candidato en ventanas de 2 s con 4 señales baratas que no dependen de la IA:
#    1. modulación silábica: el habla sube y baja de volumen 3-8 veces por segundo; la música casi no.
#    2. pausas: el habla tiene huecos cortos entre palabras; la música es continua.
#    3. variación del volumen (coef. de variación del RMS de 20 ms): alto en voz, bajo en música.
#    4. variación del ZCR: la voz alterna sonidos con y sin vibración; la música es más pareja.
#  Se confirma con la transcripción (palabras por segundo y frases repetidas tipo letra de canción o alucinación de Whisper).
# ---------------------------------------------------------------------------------------------------------------
try:
    import numpy as _np
except Exception:                                   # en Termux puede no estar: hay versión en Python puro
    _np = None
import array as _array

_SR = 8000
_FR = 160                                           # 20 ms
_WIN = 100                                          # 100 tramas = 2 s
CFG_FILE = "v62.json"
CFG_DEF = {"vigilante": "normal"}                   # off | normal | estricto
HALLU = ("subtítulos", "subtitulos", "amara.org", "gracias por ver", "suscríbete", "suscribete", "thanks for watching",
         "música", "♪", "subscribe", "like y suscr", "[música]", "[music]", "visita www")


def cfg_get():
    try:
        d = json.loads((DATA / CFG_FILE).read_text(encoding="utf-8"))
    except Exception:
        d = {}
    out = dict(CFG_DEF)
    out.update({k: v for k, v in d.items() if k in CFG_DEF})
    if out["vigilante"] not in ("off", "normal", "estricto"):
        out["vigilante"] = "normal"
    return out


def cfg_set(patch):
    d = cfg_get()
    d.update({k: v for k, v in (patch or {}).items() if k in CFG_DEF})
    if d["vigilante"] not in ("off", "normal", "estricto"):
        d["vigilante"] = "normal"
    (DATA / CFG_FILE).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


def _pcm(path, t0, dur):
    """Audio mono 8 kHz del tramo, como lista de enteros (array 'h')."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(0.0, t0):.2f}", "-t", f"{dur:.2f}", "-i", str(path), "-vn", "-ac", "1",
                        "-ar", str(_SR), "-f", "s16le", "-"], capture_output=True, timeout=120)
    a = _array.array("h")
    raw = r.stdout or b""
    a.frombytes(raw[:len(raw) // 2 * 2])
    return a


def _frames(pcm):
    """(rms[], zcr[]) por trama de 20 ms."""
    n = len(pcm) // _FR
    if n <= 0:
        return [], []
    if _np is not None:
        x = _np.frombuffer(pcm.tobytes(), dtype=_np.int16)[:n * _FR].astype(_np.float32).reshape(n, _FR)
        rms = _np.sqrt((x * x).mean(axis=1))
        zc = (_np.abs(_np.diff(_np.signbit(x).astype(_np.int8), axis=1)).sum(axis=1)) / float(_FR)
        return rms.tolist(), zc.tolist()
    rms, zc = [], []
    for k in range(n):
        seg = pcm[k * _FR:(k + 1) * _FR]
        ss = 0
        z = 0
        prev = seg[0] < 0
        for v in seg:
            ss += v * v
            cur = v < 0
            if cur != prev:
                z += 1
                prev = cur
        rms.append(math.sqrt(ss / _FR))
        zc.append(z / _FR)
    return rms, zc


def _mean(v):
    return sum(v) / len(v) if v else 0.0


def _std(v):
    if len(v) < 2:
        return 0.0
    m = _mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / len(v))


def _modband(env):
    """Parte de la energía de modulación que cae entre 3 y 8 Hz (envolvente a 50 muestras/s)."""
    n = len(env)
    if n < 40:
        return 0.0
    m = _mean(env)
    x = [e - m for e in env]
    tot = band = 0.0
    for k in range(1, n // 2):                      # frecuencia = k*50/n Hz
        f = k * 50.0 / n
        if f < 0.7 or f > 16:
            continue
        w = 2 * math.pi * k / n
        re = sum(x[i] * math.cos(w * i) for i in range(n))
        im = sum(x[i] * math.sin(w * i) for i in range(n))
        e = re * re + im * im
        tot += e
        if 3.0 <= f <= 8.0:
            band += e
    return band / tot if tot > 0 else 0.0


def classify_window(rms, zc):
    """Una ventana de 2 s -> ('voz'|'musica'|'silencio', puntaje de voz 0-1)."""
    if not rms:
        return "silencio", 0.0
    avg = _mean(rms)
    peak = max(rms)
    if peak < 120 or avg < 45:                      # casi nada de señal
        return "silencio", 0.0
    lin = [r for r in rms]
    cv = _std(lin) / (avg + 1e-9)
    thr = max(60.0, peak * 0.06)
    pause = sum(1 for r in rms if r < thr) / len(rms)
    zcv = _std(zc) / (_mean(zc) + 1e-9) if _mean(zc) > 0 else 0.0
    # la envolvente se suaviza a 20 ms * 2 para que no sea ruido puro
    env = [(lin[i] + lin[min(i + 1, len(lin) - 1)]) / 2 for i in range(len(lin))]
    mb = _modband(env)
    s = 0.0
    s += min(1.0, cv / 0.85) * 0.34
    s += min(1.0, pause / 0.18) * 0.22
    s += min(1.0, mb / 0.42) * 0.26
    s += min(1.0, zcv / 0.55) * 0.18
    return ("voz" if s >= 0.52 else "musica"), round(s, 3)


def analyze_audio(path, t0, dur):
    """Resumen del tramo: ratios y línea de tiempo por ventana de 2 s (para recortar muertos y mirar el pico)."""
    pcm = _pcm(path, t0, dur)
    rms, zc = _frames(pcm)
    wins = []
    for k in range(0, len(rms) - _WIN // 2, _WIN):
        c, s = classify_window(rms[k:k + _WIN], zc[k:k + _WIN])
        wins.append((c, s, round(k * 0.02, 2)))
    n = max(1, len(wins))
    voz = sum(1 for w in wins if w[0] == "voz") / n
    mus = sum(1 for w in wins if w[0] == "musica") / n
    sil = sum(1 for w in wins if w[0] == "silencio") / n
    return {"speech": round(voz, 3), "music": round(mus, 3), "silence": round(sil, 3), "wins": wins, "n": len(wins)}


def _lyric_like(text):
    """Texto repetitivo (letra, «la la la», alucinación de Whisper en música)."""
    t = (text or "").lower()
    if any(h in t for h in HALLU):
        return True
    ws = re.findall(r"\w+", t)
    if len(ws) < 12:
        return False
    grams = [" ".join(ws[i:i + 3]) for i in range(len(ws) - 2)]
    return (len(set(grams)) / max(1, len(grams))) < 0.55


def judge(c, au, mode="normal"):
    """Devuelve (clase, factor de nota, descartar?, razón). c = candidato; au = analyze_audio."""
    dur = max(1.0, float(c["end"]) - float(c["start"]))
    words = int(c.get("words") or 0)
    wps = words / dur if c.get("transcript") is not None or c.get("words") is not None else None
    sp, mu, si = au["speech"], au["music"], au["silence"]
    wins = au["wins"]
    # ¿qué hay JUSTO en el pico? (de ahí sale la nota: si el «grito» es música, no vale)
    tp = c.get("t_peak")
    peak_cls = None
    if tp is not None and wins:
        rel = float(tp) - float(c["start"])
        near = [w for w in wins if rel - 5 <= w[2] <= rel + 3]
        if near:
            peak_cls = "voz" if sum(1 for w in near if w[0] == "voz") >= max(1, len(near) / 2) else ("musica" if sum(1 for w in near if w[0] == "musica") >= len(near) / 2 else "silencio")
    lyr = _lyric_like(c.get("transcript"))
    if wps is not None and wps >= 1.0 and not lyr and sp >= 0.25:          # mucha palabra real: hay charla aunque la música tape
        sp = max(sp, 0.55)
    cls = "voz" if sp >= 0.5 else ("musica" if mu >= max(sp, si) else ("silencio" if si > 0.5 else "mixto"))
    f, drop, why = 1.0, False, ""
    strict = mode == "estricto"
    if cls == "musica" or (cls == "mixto" and sp < 0.3 and mu > 0.4):
        f, why = 0.35, "suena música, no se oye hablar"
        drop = strict or sp < 0.15
    elif cls == "silencio":
        f, why = 0.3, "casi no se oye nada"
        drop = True
    elif sp < 0.35:
        f, why = 0.6, "habla poco"
        drop = strict and sp < 0.25
    if peak_cls == "musica" and sp < 0.7:
        f = min(f, 0.5)
        why = why or "el pico es la música, no la voz"
        drop = drop or (strict and sp < 0.5)
    if lyr and sp < 0.6:
        f = min(f, 0.5)
        why = why or "parece letra de canción"
        drop = drop or strict
    if c.get("kw") and float(c.get("kw") or 0) >= 0.5 and sp >= 0.3:         # dijo algo importante: no lo castigo
        f, drop = max(f, 0.85), False
    return cls, round(f, 2), drop, why


def vigilante(job, clips, low, p=None, log=None):
    """Filtro que se llama desde analyze_job. Marca c['voice'], baja la nota o descarta los clips sin charla. Devuelve la lista final."""
    mode = (p or {}).get("vigilante") or cfg_get()["vigilante"]
    if mode == "off" or not clips:
        return clips
    path = job["dir"] / str(low)
    if not path.is_file():
        return clips
    t_all = time.time()
    lim = clips[:90]
    out = {}

    def one(c):
        try:
            d = max(4.0, min(float(c["end"]) - float(c["start"]), 150.0))
            au = analyze_audio(path, float(c["start"]), d)
            out[id(c)] = au
        except Exception:
            pass

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(one, lim))
    keep, dropped, pen = [], 0, 0
    for c in clips:
        au = out.get(id(c))
        if not au or not au.get("n"):
            keep.append(c)
            continue
        cls, f, drop, why = judge(c, au, mode)
        c["vig"] = {"class": cls, "speech": au["speech"], "music": au["music"], "silence": au["silence"]}
        if why:
            c["vig"]["why"] = why
        if drop and not c.get("marked"):
            dropped += 1
            continue
        if f < 1.0:
            c["intensity"] = round(float(c.get("intensity") or 0) * f, 2)
            pen += 1
            c["why"] = ((c.get("why") or "").rstrip(".") + (". " if c.get("why") else "") + "Ojo: " + why)[:300]
        elif cls == "voz":
            c["vig"]["ok"] = True
        # recorto muertos al inicio: si pasan >8 s sin voz, empiezo 2 s antes de que hable
        try:
            w = au["wins"]
            first = next((x[2] for x in w if x[0] == "voz"), None)
            if first is not None and first > 8 and (float(c["end"]) - float(c["start"]) - first + 2) >= 20 and not c.get("snapped"):
                c["start"] = round(float(c["start"]) + first - 2, 1)
                c["vig"]["trim"] = round(first - 2, 1)
        except Exception:
            pass
        keep.append(c)
    if log:
        try:
            log(f"Vigilante ({mode}): revisé {len(lim)} momentos en {time.time() - t_all:.0f} s · saqué {dropped} sin charla · bajé la nota a {pen}.")
        except Exception:
            pass
    for k, c in enumerate(keep):
        c["i"] = k
    return keep


def init(app, clip_module, data_dir):
    global C, DATA
    from flask import jsonify, request
    C = clip_module
    DATA = Path(data_dir)

    # ---------------- Mis streams: ver todos, reanudar los que se cortaron y borrar de verdad ----------------
    def _dsize(d):
        t = 0
        try:
            for r, _, fs in os.walk(d):
                for f in fs:
                    try:
                        t += os.path.getsize(os.path.join(r, f))
                    except OSError:
                        pass
        except Exception:
            pass
        return t

    def _resumable(j):
        if j.get("trashed") or j.get("status") not in ("error", "cancelled"):
            return False
        pr = j.get("params") or {}
        if pr.get("manual"):
            return False
        d = j["dir"]
        if j.get("low") and (d / str(j["low"])).is_file():
            return True
        return bool(pr.get("url") or (pr.get("file_name") and (d / str(pr["file_name"])).is_file()))

    @app.get("/api/pc/v62/streams")
    def v62_streams():
        out = []
        for j in list(C.JOBS.values()):
            if j.get("trashed"):
                continue
            m = j.get("meta") or {}
            out.append({"id": j["id"], "label": j.get("label") or "", "streamer": (C._streamer_of(j) or ""), "status": j.get("status"),
                        "progress": j.get("progress") or 0, "stage": j.get("stage") or "", "error": j.get("error") or "",
                        "clips": len(j.get("clips") or []), "done": sum(1 for e in j.get("exports", []) if e.get("status") == "done"),
                        "created": j.get("created") or 0, "duration": m.get("duration"), "mb": round(_dsize(j["dir"]) / 1048576),
                        "resumable": _resumable(j), "has_video": bool(j.get("low")),
                        "busy": j.get("status") in ("queued", "running")})
        out.sort(key=lambda x: -x["created"])
        return jsonify(out)

    @app.post("/api/pc/v62/resume/<jid>")
    def v62_resume(jid):
        j = C.JOBS.get(jid)
        if not j or j.get("trashed"):
            return jsonify({"error": "Stream no encontrado."}), 404
        if j.get("status") in ("queued", "running"):
            return jsonify({"error": "Este stream ya se está procesando."}), 409
        if j.get("status") == "ready":
            return jsonify({"error": "Este stream ya está listo."}), 409
        if not _resumable(j):
            return jsonify({"error": "Este stream no se puede reanudar (no tiene enlace ni video guardado). Bórralo y lánzalo de nuevo."}), 400
        d = j["dir"]
        if not (j.get("low") and (d / str(j["low"])).is_file()):
            for n in ("low.mp4", "low_play.mp4", "low.webm", "low.mkv", "low.part", "low.mp4.part"):   # descarga a medias: empezar limpia
                try:
                    (d / n).unlink(missing_ok=True)
                except Exception:
                    pass
            j["low"] = None
        j["cancel"], j["error"], j["status"], j["stage"] = False, None, "queued", "Reanudando…"
        try:
            j["log"].append("Reanudado por ti: sigo desde donde se cortó (sin volver a bajar el VOD si ya estaba).")
        except Exception:
            pass
        C.save_job(j)
        pr = j.get("params") or {}

        def run():
            sem = C.UPLOAD_SEM if (pr.get("file_name") and not pr.get("url")) else C.DOWNLOAD_SEM
            with sem:
                C.analyze_job(j)
        threading.Thread(target=run, daemon=True).start()
        return jsonify({"ok": True})

    def _purge(jid):
        j = C.JOBS.get(jid)
        if not j:
            return False
        try:
            C.stop_job(j)
        except Exception:
            pass
        for _ in range(20):                     # espera a que ffmpeg suelte los archivos
            if not j.get("proc") and not any(e.get("proc") for e in j.get("exports", [])):
                break
            time.sleep(0.2)
        with C.JOBS_LOCK:
            C.JOBS.pop(jid, None)
        try:
            shutil.rmtree(j["dir"], ignore_errors=True)
        except Exception:
            pass
        try:
            lc = DATA.parent / "clips" / "live_clips.json"
            if lc.is_file():
                rows = json.loads(lc.read_text(encoding="utf-8"))
                lc.write_text(json.dumps([r for r in rows if r.get("jid") != jid], ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
        return True

    @app.post("/api/pc/v62/purge")
    def v62_purge():
        ids = [str(x) for x in ((request.get_json(silent=True) or {}).get("ids") or [])][:200]
        n = sum(1 for i in ids if re.fullmatch(r"[0-9a-f]{12}", i) and _purge(i))
        return jsonify({"ok": True, "removed": n})

    @app.get("/api/pc/v62/vigilante")
    def v62_vig_get():
        return jsonify(cfg_get())

    @app.post("/api/pc/v62/vigilante")
    def v62_vig_set():
        return jsonify(cfg_set(request.get_json(silent=True) or {}))

    @app.get("/api/pc/v62/voice/<jid>/<int:n>")
    def v62_voice(jid, n):
        j = C.JOBS.get(jid)
        if not j or not j.get("low"):
            return jsonify({"error": "Stream no encontrado."}), 404
        cl = j.get("clips") or []
        if not (0 <= n < len(cl)):
            return jsonify({"error": "Clip no encontrado."}), 404
        c = cl[n]
        au = analyze_audio(j["dir"] / str(j["low"]), float(c["start"]), min(150.0, float(c["end"]) - float(c["start"])))
        cls, f, drop, why = judge(c, au, "normal")
        return jsonify({"class": cls, "speech": au["speech"], "music": au["music"], "silence": au["silence"], "why": why,
                        "line": [{"c": w[0], "s": w[1], "t": w[2]} for w in au["wins"]]})

    @app.post("/api/pc/v62/scan/<jid>")
    def v62_scan_start(jid):
        if jid not in C.JOBS:
            return jsonify({"error": "Stream no encontrado."}), 404
        d = request.get_json(silent=True) or {}
        with _SLOCK:
            cur = SCAN.get(jid)
            if cur and cur.get("state") == "run" and time.time() - cur.get("t", 0) < 180:
                return jsonify({"state": "run", "msg": cur.get("msg", "")})
            i = d.get("i")
            SCAN[jid] = {"state": "run", "msg": "Empezando…", "result": None, "t": time.time()}
        threading.Thread(target=_scan_run, args=(jid, (int(i) if i is not None else None), bool(d.get("ai"))), daemon=True).start()
        return jsonify({"state": "run"})

    @app.get("/api/pc/v62/scan/<jid>")
    def v62_scan_status(jid):
        st = SCAN.get(jid) or {"state": "idle", "msg": "", "result": None}
        return jsonify({"state": st["state"], "msg": st.get("msg", ""), "result": st.get("result")})
