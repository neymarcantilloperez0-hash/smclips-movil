# -*- coding: utf-8 -*-
"""
proeditor.py · PRO VIDEO EDITOR de SmClips (motor).

Un solo módulo para la app de PC (Windows) y la del celular (Termux): importa medios, genera miniaturas / ondas / proxies,
guarda proyectos y EXPORTA con FFmpeg a partir del mismo proyecto JSON que usa la interfaz (static/pe.js).

  GET  /pro                              la interfaz del editor
  GET  /api/pe/catalog                   efectos, transiciones, fuentes, estilos de color (una sola fuente de verdad)
  GET  /api/pe/media                     biblioteca            POST /api/pe/import   (archivo, ruta local, o clip de SmClips)
  GET  /api/pe/media/<id>[?orig=1]       vídeo (proxy si hace falta)   GET /api/pe/thumb/<id>  /api/pe/strip/<id>  /api/pe/wave/<id>
  GET  /api/pe/silence/<id>              silencios (para «eliminar silencios»)
  POST /api/pe/subs                      subtítulos automáticos (Whisper) de un tramo
  GET/POST /api/pe/projects, GET/DELETE /api/pe/project/<id>
  POST /api/pe/textimg                   PNG de un texto (lo dibuja el navegador, igual que en la vista previa)
  POST /api/pe/export, GET /api/pe/export/<id>, POST .../cancel, GET .../file
  POST /api/pe/track                     seguimiento de movimiento (sigue un punto del vídeo y devuelve fotogramas clave)
"""
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess as _sp
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from flask import Response, abort, jsonify, request, send_file

CTX = {"clip": None, "dir": None}
LOCK = threading.RLock()
EXPORTS = {}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".ts", ".flv", ".wmv"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".opus", ".flac"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
WEB_VIDEO = {".mp4", ".webm", ".m4v", ".mov"}
WEB_CODECS = {"h264", "vp8", "vp9", "av1"}


# ------------------------------------------------------------------ utilidades
def _sp_mod():
    """subprocess de clip.py (en PC lleva el reescritor de GPU); si no hay, el normal."""
    c = CTX.get("clip")
    return getattr(c, "subprocess", _sp) if c else _sp


def ffbin():
    return shutil.which("ffmpeg") or "ffmpeg"


def fpbin():
    return shutil.which("ffprobe") or "ffprobe"


def jload(p, d):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def jsave(p, o):
    p = Path(p)
    t = p.with_suffix(p.suffix + ".tmp")
    t.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
    t.replace(p)


def D(*parts):
    p = CTX["dir"].joinpath(*parts)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def num(v, d=0.0):
    try:
        x = float(v)
        return x if math.isfinite(x) else d
    except Exception:
        return d


def fnum(x):
    s = ("%.5f" % x).rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def even(x):
    return max(2, int(round(x / 2.0)) * 2)


def fesc(p):
    """Ruta dentro de un filtro de FFmpeg (Windows: C:\\x -> C\\:/x)."""
    return str(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def probe(path):
    r = _sp.run([fpbin(), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    j = json.loads(r.stdout or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video" and s.get("disposition", {}).get("attached_pic", 0) == 0), None)
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = num((j.get("format") or {}).get("duration"), 0) or num((v or a or {}).get("duration"), 0)
    fps = 0
    if v and v.get("r_frame_rate") and "/" in v["r_frame_rate"]:
        n, d = v["r_frame_rate"].split("/")
        fps = num(n) / max(1.0, num(d, 1))
    rot = 0
    for sd in (v or {}).get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(num(sd["rotation"]))
    w, h = int(num((v or {}).get("width"))), int(num((v or {}).get("height")))
    if abs(rot) in (90, 270):
        w, h = h, w
    return {"dur": dur, "w": w, "h": h, "fps": round(fps, 3), "vcodec": (v or {}).get("codec_name", ""), "hasAudio": bool(a),
            "hasVideo": bool(v), "acodec": (a or {}).get("codec_name", "")}


# ------------------------------------------------------------------ biblioteca de medios
def db():
    return jload(D("media.json"), {})


def db_save(m):
    jsave(D("media.json"), m)


def _kind(ext, info):
    if ext in IMAGE_EXT:
        return "image"
    if ext in AUDIO_EXT or (not info["hasVideo"] and info["hasAudio"]):
        return "audio"
    if ext == ".cube":
        return "cube"
    return "video"


def _poster(rec, src):
    out = D("thumbs", rec["id"] + ".jpg")
    if out.exists():
        return
    ss = min(1.0, rec["dur"] / 2) if rec["kind"] == "video" else 0
    _sp.run([ffbin(), "-y", "-v", "error", "-nostdin", "-ss", fnum(ss), "-i", str(src), "-frames:v", "1",
             "-vf", "scale=-2:360", "-q:v", "4", str(out)], capture_output=True, timeout=120)


def _strip(rec, src):
    from PIL import Image
    out = D("strips", rec["id"] + ".jpg")
    if out.exists():
        return
    dur = max(0.5, rec["dur"])
    step = max(1.0, dur / 60.0)
    n = min(60, int(math.ceil(dur / step)))
    tw, th = 114, 64
    sheet = Image.new("RGB", (tw * n, th), (20, 20, 24))
    tmp = D("strips", "_tmp_" + rec["id"])
    tmp.mkdir(parents=True, exist_ok=True)

    def one(i):
        f = tmp / f"{i}.jpg"
        _sp.run([ffbin(), "-y", "-v", "error", "-nostdin", "-ss", fnum(min(dur - 0.1, i * step + step / 2)), "-i", str(src), "-frames:v", "1",
                 "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}", "-q:v", "6", str(f)],
                capture_output=True, timeout=60)
        return i, f

    with ThreadPoolExecutor(4) as ex:
        for i, f in ex.map(one, range(n)):
            try:
                sheet.paste(Image.open(f), (i * tw, 0))
            except Exception:
                pass
    sheet.save(out, quality=70)
    shutil.rmtree(tmp, ignore_errors=True)
    rec["strip"] = {"step": step, "n": n, "tw": tw, "th": th}


def _proxy(rec, src):
    out = D("proxies", rec["id"] + ".mp4")
    if out.exists():
        rec["proxy"] = "ready"
        return
    rec["proxy"] = "working"
    tmp = out.with_suffix(".tmp.mp4")
    r = _sp.run([ffbin(), "-y", "-v", "error", "-nostdin", "-i", str(src), "-vf", "scale=-2:'min(540,ih)'", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "27", "-g", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)],
                capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0 and tmp.exists():
        tmp.replace(out)
        rec["proxy"] = "ready"
    else:
        rec["proxy"] = "error"
        rec["proxy_err"] = (r.stderr or "")[-300:]


def _bg_process(mid):
    m = db()
    rec = m.get(mid)
    if not rec:
        return
    src = rec["src"]
    try:
        if rec["kind"] == "video":
            _strip(rec, src)
        if rec["kind"] == "video" and rec.get("need_proxy"):
            with LOCK:
                m = db()
                m[mid].update(proxy="working")
                db_save(m)
            _proxy(rec, src)
    except Exception as e:
        rec["bg_err"] = str(e)[:200]
    with LOCK:
        m = db()
        if mid in m:
            m[mid].update({k: rec[k] for k in ("strip", "proxy", "proxy_err", "bg_err") if k in rec})
            m[mid]["ready"] = True
            db_save(m)


def add_media(path, name=None, folder="", copy=False):
    path = Path(path)
    ext = path.suffix.lower()
    if copy:
        dst = D("media", uuid.uuid4().hex[:8] + ext)
        shutil.copy2(path, dst)
        path = dst
    st = path.stat()
    mid = hashlib.sha1(f"{path}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:10]
    with LOCK:
        m = db()
        if mid in m and Path(m[mid]["src"]).exists():
            return m[mid]
    if ext == ".cube":
        rec = {"id": mid, "name": name or path.name, "kind": "cube", "src": str(path), "dur": 0, "w": 0, "h": 0, "fps": 0, "hasAudio": False,
               "folder": folder, "ready": True, "added": time.time()}
    else:
        info = probe(path)
        if not info["hasVideo"] and not info["hasAudio"] and ext not in IMAGE_EXT:
            raise ValueError("Ese archivo no tiene vídeo ni audio que pueda leer.")
        kind = _kind(ext, info)
        rec = {"id": mid, "name": name or path.name, "kind": kind, "src": str(path), "dur": info["dur"] if kind != "image" else 5.0,
               "w": info["w"], "h": info["h"], "fps": info["fps"], "hasAudio": info["hasAudio"] and kind != "image", "vcodec": info["vcodec"],
               "folder": folder, "size": st.st_size, "ready": kind != "video", "added": time.time(),
               "need_proxy": bool(kind == "video" and (ext not in WEB_VIDEO or info["vcodec"] not in WEB_CODECS or info["h"] > 2200))}
        if kind == "video" and rec["need_proxy"]:
            rec["proxy"] = "working"
        if kind in ("video", "image"):
            _poster(rec, path)
    with LOCK:
        m = db()
        m[mid] = rec
        db_save(m)
    if rec["kind"] == "video":
        threading.Thread(target=_bg_process, args=(mid,), daemon=True).start()
    return rec


def media_path(rec, orig=False):
    if not orig and rec.get("proxy") == "ready":
        p = D("proxies", rec["id"] + ".mp4")
        if p.exists():
            return p
    return Path(rec["src"])


# ------------------------------------------------------------------ color: UNA fórmula para vista previa (JS) y exportación (cube)
LOOKS = {
    "bw":         {"sat": 0.0, "con": 1.12},
    "warm":       {"sat": 1.1, "gain": [1.08, 1.0, 0.9], "lift": [0.02, 0.0, 0.0]},
    "cool":       {"sat": 1.05, "gain": [0.92, 1.0, 1.08], "lift": [0.0, 0.0, 0.02]},
    "tealorange": {"sat": 1.15, "con": 1.1, "gain": [1.1, 1.0, 0.85], "lift": [0.0, 0.04, 0.06]},
    "faded":      {"sat": 0.85, "con": 0.85, "lift": [0.06, 0.06, 0.06]},
    "vivid":      {"sat": 1.5, "con": 1.1},
    "sepia":      {"sat": 0.2, "gain": [1.12, 0.95, 0.7]},
    "noir":       {"sat": 0.0, "con": 1.4, "gam": 0.9},
}


def colorfn(P, r, g, b):
    """Mismo cálculo que cfn() en pe.js. P: br con sat gam temp tint sh hi lift[3] gain[3]."""
    c = lambda v: 0.0 if v < 0 else (1.0 if v > 1 else v)
    gain = P.get("gain") or [1, 1, 1]
    lift = P.get("lift") or [0, 0, 0]
    temp, tint = P.get("temp", 0) / 400.0, P.get("tint", 0) / 500.0
    rgb = [r * (1 + temp), g * (1 - tint), b * (1 - temp)]
    out = []
    l0 = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    l0 = c(l0)
    for i, v in enumerate(rgb):
        v = c(v) + P.get("br", 0)
        v = (v - 0.5) * P.get("con", 1) + 0.5
        v = c(v)
        v = v ** (1.0 / max(0.05, P.get("gam", 1)))
        v = v + P.get("sh", 0) / 100.0 * 0.25 * (1 - l0) ** 2 + P.get("hi", 0) / 100.0 * 0.25 * l0 ** 2
        v = v * gain[i] + lift[i] * (1 - v)
        out.append(c(v))
    l = 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
    s = P.get("sat", 1)
    return [c(l + (v - l) * s) for v in out]


def fx_to_P(fx):
    p = fx.get("p") or {}
    if fx["id"] == "color":
        return {"br": num(p.get("brightness"), 0), "con": num(p.get("contrast"), 1), "sat": num(p.get("saturation"), 1), "gam": num(p.get("gamma"), 1),
                "temp": num(p.get("temperature"), 0), "tint": num(p.get("tint"), 0), "sh": num(p.get("shadows"), 0), "hi": num(p.get("highlights"), 0)}
    if fx["id"] == "lut":
        L = dict(LOOKS.get(p.get("look") or "warm", {}))
        L["amount"] = num(p.get("amount"), 1)
        return L
    return {}


def write_cube(P, amount=1.0, n=17):
    key = hashlib.sha1(json.dumps([P, amount, n], sort_keys=True).encode()).hexdigest()[:12]
    out = D("cube", key + ".cube")
    if out.exists():
        return out
    lines = ["TITLE \"smclips\"", f"LUT_3D_SIZE {n}"]
    for bi in range(n):
        for gi in range(n):
            for ri in range(n):
                r, g, b = ri / (n - 1), gi / (n - 1), bi / (n - 1)
                o = colorfn(P, r, g, b)
                if amount < 1:
                    o = [r + (o[0] - r) * amount, g + (o[1] - g) * amount, b + (o[2] - b) * amount]
                lines.append("%.5f %.5f %.5f" % tuple(o))
    out.write_text("\n".join(lines) + "\n", encoding="ascii")
    return out


# ------------------------------------------------------------------ catálogo (efectos, transiciones, animaciones)
def _p(k, l, mn, mx, d, st=0.01):
    return {"k": k, "l": l, "min": mn, "max": mx, "def": d, "step": st}


FX = {
    "color":    {"label": "Corrección de color", "group": "Color", "params": [
        _p("brightness", "Brillo", -0.5, 0.5, 0, 0.01), _p("contrast", "Contraste", 0, 2, 1), _p("saturation", "Saturación", 0, 3, 1),
        _p("temperature", "Temperatura", -100, 100, 0, 1), _p("tint", "Tinte", -100, 100, 0, 1), _p("shadows", "Sombras", -100, 100, 0, 1),
        _p("highlights", "Altas luces", -100, 100, 0, 1), _p("gamma", "Gamma", 0.3, 3, 1)]},
    "lut":      {"label": "LUT / Look", "group": "Color", "params": [_p("amount", "Intensidad", 0, 1, 1)],
                 "choice": {"k": "look", "l": "Look", "opts": [["bw", "Blanco y negro"], ["warm", "Cálido"], ["cool", "Frío"], ["tealorange", "Teal & Orange"],
                                                              ["faded", "Desvaído"], ["vivid", "Vívido"], ["sepia", "Sepia"], ["noir", "Noir"]]}},
    "blur":     {"label": "Desenfoque", "group": "Básicos", "params": [_p("amount", "Intensidad", 0, 50, 8, 1)]},
    "mblur":    {"label": "Desenfoque de movimiento", "group": "Básicos", "params": [_p("frames", "Fotogramas mezclados", 2, 9, 4, 1)], "export": True},
    "glow":     {"label": "Glow", "group": "Estilo", "params": [_p("amount", "Intensidad", 0, 1, 0.6), _p("radius", "Radio", 4, 60, 22, 1)]},
    "glitch":   {"label": "Glitch", "group": "Estilo", "params": [_p("amount", "Intensidad", 1, 30, 12, 1)]},
    "rgbsplit": {"label": "RGB Split", "group": "Estilo", "params": [_p("amount", "Separación", 0, 30, 8, 1)]},
    "shake":    {"label": "Shake", "group": "Movimiento", "params": [_p("amount", "Intensidad", 0, 1, 0.4)]},
    "vhs":      {"label": "VHS", "group": "Estilo", "params": [_p("amount", "Intensidad", 0, 1, 0.6)]},
    "cinematic": {"label": "Cinematic", "group": "Estilo", "params": [_p("amount", "Intensidad", 0, 1, 0.7), _p("bars", "Barras negras", 0, 0.2, 0.0, 0.005)]},
    "grain":    {"label": "Film Grain", "group": "Estilo", "params": [_p("amount", "Cantidad", 0, 60, 18, 1)]},
    "vignette": {"label": "Viñeta", "group": "Estilo", "params": [_p("amount", "Intensidad", 0, 1, 0.6)]},
    "mirror":   {"label": "Espejo", "group": "Básicos", "params": []},
    "sharpen":  {"label": "Nitidez", "group": "Básicos", "params": [_p("amount", "Cantidad", 0, 3, 1)], "export": True},
    "stab":     {"label": "Estabilizar", "group": "Herramientas", "params": [_p("strength", "Fuerza", 1, 10, 5, 1)], "export": True},
}

# transiciones = modificadores sobre el clip que ENTRA (que se solapa con el anterior). Mismas tablas en pe.js.
TR = {
    "fade":      {"label": "Fade"},
    "dissolve":  {"label": "Disolver"},
    "zoom":      {"label": "Zoom"},
    "slide":     {"label": "Deslizar"},
    "slideup":   {"label": "Subir"},
    "wipe":      {"label": "Barrido"},
    "spin":      {"label": "Giro"},
    "blur":      {"label": "Blur"},
    "glitch":    {"label": "Glitch"},
    "flash":     {"label": "Flash"},
    "cine":      {"label": "Cinematográfica"},
}


def catalog():
    return {"fx": [dict(v, id=k) for k, v in FX.items()], "tr": [dict(v, id=k) for k, v in TR.items()],
            "looks": LOOKS, "fonts": list_fonts(), "has_stt": bool(_has_stt())}


_FONTS = {}


def list_fonts():
    if not _FONTS:
        dirs = [os.environ.get("WINDIR", "C:\\Windows") + "\\Fonts", "/usr/share/fonts", "/system/fonts", "/data/data/com.termux/files/usr/share/fonts",
                str(Path(__file__).parent / "static" / "fonts")]
        seen = set()
        for d in dirs:
            if not os.path.isdir(d):
                continue
            for root, _, files in os.walk(d):
                for f in sorted(files):
                    if f.lower().endswith((".ttf", ".otf")):
                        base = re.sub(r"[-_ ]?(Regular|Normal)$", "", Path(f).stem)
                        key = base.lower()
                        if key in seen or len(_FONTS) >= 120:
                            continue
                        seen.add(key)
                        _FONTS[hashlib.md5(os.path.join(root, f).encode()).hexdigest()[:8]] = {"name": base, "path": os.path.join(root, f)}
    return [{"id": k, "name": v["name"]} for k, v in sorted(_FONTS.items(), key=lambda kv: kv[1]["name"].lower())]


def _has_stt():
    try:
        return CTX["clip"].has_stt()
    except Exception:
        return False


# ------------------------------------------------------------------ exportación: proyecto -> filtergraph de FFmpeg
EASE = {"in": lambda p: f"(({p})*({p}))", "out": lambda p: f"(1-(1-({p}))*(1-({p})))", "inout": lambda p: f"(({p})*({p})*(3-2*({p})))",
        "hold": lambda p: "0", "linear": lambda p: f"({p})"}


def kf_expr(kfs, base, tv):
    """Fotogramas clave -> expresión de FFmpeg (misma interpolación que evalKf en pe.js). tv = tiempo relativo al clip."""
    ks = sorted([k for k in (kfs or []) if k.get("t") is not None], key=lambda k: k["t"])
    if len(ks) < 2:                      # con un solo fotograma clave la propiedad vale su valor fijo (igual en pe.js)
        return fnum(base)
    ex = fnum(ks[-1]["v"])
    for i in range(len(ks) - 2, -1, -1):
        a, b = ks[i], ks[i + 1]
        d = max(b["t"] - a["t"], 1e-6)
        p = f"(({tv})-{fnum(a['t'])})/{fnum(d)}"
        seg = f"({fnum(a['v'])}+({fnum(b['v'])}-({fnum(a['v'])}))*{EASE.get(a.get('e') or 'linear', EASE['linear'])(p)})"
        ex = f"if(lt({tv},{fnum(b['t'])}),{seg},{ex})"
    return f"if(lt({tv},{fnum(ks[0]['t'])}),{fnum(ks[0]['v'])},{ex})"


def tr_mods(tr):
    """Devuelve modificadores de la transición: dict con x,y,s,r (listas de (p,v,ease)), fade (fracción), hold, wipe, blur[], rgb, flash."""
    t = tr.get("type")
    M = {"x": None, "y": None, "s": None, "r": None, "fade": 0, "hold": 0, "wipe": False, "blur": None, "rgb": False, "flash": None}
    if t == "fade":
        M["fade"] = 1.0
    elif t == "dissolve":
        M["fade"] = 1.0
        M["s"] = [(0, 1.08, "out"), (1, 1, "linear")]
    elif t == "zoom":
        M["fade"] = 0.4
        M["s"] = [(0, 2.5, "out"), (1, 1, "linear")]
    elif t == "slide":
        M["x"] = [(0, 1.0, "out"), (1, 0, "linear")]
    elif t == "slideup":
        M["y"] = [(0, 1.0, "out"), (1, 0, "linear")]
    elif t == "wipe":
        M["wipe"] = True
    elif t == "spin":
        M["fade"] = 0.5
        M["r"] = [(0, -180, "out"), (1, 0, "linear")]
        M["s"] = [(0, 0.2, "out"), (1, 1, "linear")]
    elif t == "blur":
        M["fade"] = 1.0
        M["blur"] = [18, 9, 3]
    elif t == "glitch":
        M["rgb"] = True
        M["x"] = [(0, 0.04, "hold"), (0.25, -0.03, "hold"), (0.5, 0.02, "hold"), (0.75, -0.01, "hold"), (1, 0, "linear")]
    elif t == "flash":
        M["hold"] = 0.5
        M["flash"] = "white"
    elif t == "cine":
        M["hold"] = 0.5
        M["flash"] = "black"
        M["s"] = [(0, 1.12, "out"), (1, 1, "linear")]
    return M


def _pw(pts, d, tv):
    """modificador (lista (p,v,e)) -> kf_expr con tiempo absoluto del clip."""
    return kf_expr([{"t": p * d, "v": v, "e": e} for p, v, e in pts], 0, tv)


def hex6(c, default="000000"):
    c = (str(c or "")).strip().lstrip("#")
    if len(c) in (3, 4):
        c = "".join(ch * 2 for ch in c[:3])
    c = c[:6]
    try:
        int(c, 16)
        return c.rjust(6, "0") if len(c) == 6 else default
    except ValueError:
        return default


class Graph:
    def __init__(self, P, opts, mdb, textimgs):
        self.P, self.opts, self.mdb, self.tx = P, opts, mdb, textimgs
        short = {"480p": 480, "720p": 720, "1080p": 1080, "1440p": 1440, "4k": 2160, "2160p": 2160}.get(str(opts.get("res") or "1080p").lower(), 1080)
        pw, ph = int(num(P.get("w"), 1080)), int(num(P.get("h"), 1920))
        self.k = short / float(min(pw, ph))
        self.W, self.H = even(pw * self.k), even(ph * self.k)
        self.fps = int(num(opts.get("fps") or P.get("fps"), 30)) or 30
        self.inputs, self.lines = [], []
        self.nid = 0
        self.total = 0.0

    def lab(self, p="n"):
        self.nid += 1
        return f"{p}{self.nid}"

    def add_input(self, args):
        self.inputs.append(args)
        return len(self.inputs) - 1

    # -- efectos de vídeo: cada uno añade filtros a la cadena `fl` (lista) o líneas complejas
    def fx(self, c, fl, cur_in, tag):
        """Devuelve (etiqueta de salida, fl pendiente). Si un efecto necesita split, vacía `fl` en una línea."""
        W, H, k = self.W, self.H, self.k
        sc = H / 1080.0 if H >= W else W / 1080.0
        for fx in c.get("fx") or []:
            if fx.get("on") is False:
                continue
            i, p = fx.get("id"), fx.get("p") or {}
            if i == "blur":
                a = num(p.get("amount"), 8) * sc
                if a > 0:
                    fl.append(f"gblur=sigma={fnum(a)}")
            elif i == "mblur":
                fl.append(f"tmix=frames={int(num(p.get('frames'), 4))}")
            elif i == "mirror":
                fl.append("hflip")
            elif i == "sharpen":
                fl.append(f"unsharp=5:5:{fnum(num(p.get('amount'), 1))}:5:5:0")
            elif i == "stab":
                fl.append("deshake=rx=32:ry=32")
            elif i == "grain":
                fl.append(f"noise=alls={int(num(p.get('amount'), 18))}:allf=t")
            elif i == "vignette":
                a = num(p.get("amount"), 0.6)
                fl.append(f"vignette=angle={fnum(math.pi / 2 - a * (math.pi / 2 - 0.2))}:mode=backward:eval=init")
            elif i == "rgbsplit":
                a = int(num(p.get("amount"), 8) * sc)
                fl.append(f"rgbashift=rh={a}:bh={-a}")
            elif i == "glitch":
                a = int(num(p.get("amount"), 12) * sc)
                en = "lt(mod(t,0.7),0.12)"
                fl.append(f"rgbashift=rh={a}:bh={-a}:gv={a // 2}:enable='{en}'")
                fl.append(f"noise=alls=45:allf=t:enable='{en}'")
            elif i == "vhs":
                a = num(p.get("amount"), 0.6)
                fl.append(f"rgbashift=rh={int(4 * a * sc)}:bh={int(-4 * a * sc)}")
                fl.append(f"noise=alls={int(10 + 25 * a)}:allf=t+u")
                fl.append(f"eq=saturation={fnum(1 + 0.25 * a)}:contrast={fnum(1 + 0.1 * a)}")
                fl.append(f"gblur=sigma={fnum(0.6 + 1.0 * a)}")
            elif i == "cinematic":
                a = num(p.get("amount"), 0.7)
                fl.append(f"colorbalance=rs={fnum(-0.12 * a)}:bs={fnum(0.12 * a)}:rh={fnum(0.12 * a)}:bh={fnum(-0.1 * a)}")
                fl.append(f"eq=contrast={fnum(1 + 0.14 * a)}:saturation={fnum(1 - 0.08 * a)}")
                fl.append(f"vignette=angle={fnum(math.pi / 2 - 0.9 * a * (math.pi / 2 - 0.2))}:mode=backward:eval=init")
                b = num(p.get("bars"), 0)
                if b > 0:
                    fl.append(f"drawbox=x=0:y=0:w=iw:h=ih*{fnum(b)}:color=black@1:t=fill")
                    fl.append(f"drawbox=x=0:y=ih*{fnum(1 - b)}:w=iw:h=ih*{fnum(b)}:color=black@1:t=fill")
            elif i in ("color", "lut"):
                if i == "lut" and p.get("look") == "custom" and p.get("cube") in self.mdb:
                    cube = Path(self.mdb[p["cube"]]["src"])
                    amt = num(p.get("amount"), 1)
                    fl.append(f"lut3d=file='{fesc(cube)}':interp=tetrahedral")
                else:
                    Pp = fx_to_P(fx)
                    amt = Pp.pop("amount", 1.0) if i == "lut" else 1.0
                    cube = write_cube(Pp, amt)
                    fl.append(f"lut3d=file='{fesc(cube)}':interp=tetrahedral")
            elif i == "glow":
                a, r = num(p.get("amount"), 0.6), num(p.get("radius"), 22) * sc
                src = cur_in
                l1, l2, l3, l4 = (self.lab("g") for _ in range(4))
                self.lines.append(f"[{src}]{','.join(fl + ['split'])}[{l1}][{l2}]" if fl else f"[{src}]split[{l1}][{l2}]")
                self.lines.append(f"[{l2}]gblur=sigma={fnum(r)},eq=brightness=0.05[{l3}]")
                self.lines.append(f"[{l1}][{l3}]blend=all_mode=screen:all_opacity={fnum(a)}[{l4}]")
                cur_in, fl = l4, []
        return cur_in, fl

    def build(self):
        P, W, H, fps, k = self.P, self.W, self.H, self.fps, self.k
        vlayers, alayers = [], []
        for ti, t in enumerate(P.get("tracks") or []):
            for c in t.get("clips") or []:
                c["_t"] = t
                self.total = max(self.total, num(c["start"]) + num(c["dur"]))
                if t.get("kind") in ("video", "text") and not t.get("hidden") and c.get("kind") in ("video", "image", "text"):
                    vlayers.append((ti, num(c["start"]), c))
                if c.get("kind") in ("video", "audio") and not c.get("mute") and not t.get("mute"):
                    m = self.mdb.get(c.get("media"))
                    if m and m.get("hasAudio") and not c.get("freeze"):
                        alayers.append(c)
        if self.total <= 0:
            raise ValueError("El proyecto está vacío.")
        vlayers.sort(key=lambda x: (x[0], x[1]))
        bg = hex6(P.get("bg"))
        self.lines.append(f"color=c=0x{bg}:s={W}x{H}:r={fps}:d={fnum(self.total)},format=rgba[base0]")
        base = "base0"
        for ti, st, c in vlayers:
            base = self.layer(c, base)
        self.lines.append(f"[{base}]format=yuv420p[vout]")
        aout = self.audio(alayers)
        return aout

    def layer(self, c, base):
        W, H, fps, k = self.W, self.H, self.fps, self.k
        kind = c["kind"]
        start, dur = num(c["start"]), max(0.04, num(c["dur"]))
        speed = max(0.05, min(100.0, num(c.get("speed"), 1))) if kind == "video" else 1.0
        src_in = max(0.0, num(c.get("in"), 0))
        m = self.mdb.get(c.get("media")) if kind != "text" else None
        if kind == "text":
            png = self.tx.get(c.get("png"))
            if not png:
                return base
            ii = self.add_input(["-loop", "1", "-framerate", str(fps), "-t", fnum(dur + 0.2), "-i", str(png)])
        elif not m:
            return base
        elif kind == "image":
            ii = self.add_input(["-loop", "1", "-framerate", str(fps), "-t", fnum(dur + 0.2), "-i", m["src"]])
        else:
            ii = self.add_input(["-ss", fnum(src_in), "-t", fnum(dur * speed + 1.0), "-i", m["src"]])
        c["_in"] = ii
        fl = []
        if kind == "video" and c.get("freeze"):
            fl += ["trim=end_frame=1", "setpts=PTS-STARTPTS", f"tpad=stop_mode=clone:stop_duration={fnum(dur + 1)}", f"fps={fps}"]
        elif kind == "video":
            fl += [f"setpts=(PTS-STARTPTS)/{fnum(speed)}", f"fps={fps}"]
        else:
            fl += ["setpts=PTS-STARTPTS", f"fps={fps}"]
        fl += [f"trim=duration={fnum(dur)}", "setpts=PTS-STARTPTS"]
        if kind == "text":
            fl.append(f"scale=iw*{fnum(k)}:ih*{fnum(k)}:flags=lanczos")
        else:
            mode = "increase" if c.get("fit") in ("cover", "pan") else "decrease"
            if c.get("fit") == "fill":
                fl.append(f"scale={W}:{H}")
            else:
                fl.append(f"scale={W}:{H}:force_original_aspect_ratio={mode}")
                if mode == "increase" and c.get("fit") == "pan":      # «pan» = panorama: recorta la ventana del lienzo y la mueve con X (igual que la vista previa)
                    xe = kf_expr((c.get("kf") or {}).get("x"), num((c.get("tf") or {}).get("x"), 0), "t")
                    fl.append(f"crop={W}:{H}:x='max(0,min(iw-{W},(iw-{W})/2-({xe})*{W}))':y='(ih-{H})/2'")
                elif mode == "increase":
                    fl.append(f"crop={W}:{H}")
        fl += ["setsar=1", "format=rgba"]
        cur, fl = self.fx(c, fl, f"{ii}:v", "v")
        # chroma key
        key = c.get("key")
        if key and key.get("color"):
            fl.append(f"chromakey=color=0x{hex6(key['color'], '00ff00')}:similarity={fnum(num(key.get('sim'), 0.3))}:blend={fnum(num(key.get('blend'), 0.1))}")
        # máscara
        mk = c.get("mask")
        if mk and mk.get("shape"):
            cx, cy, rx, ry = num(mk.get("x"), 0.5), num(mk.get("y"), 0.5), max(0.01, num(mk.get("w"), 0.5) / 2), max(0.01, num(mk.get("h"), 0.5) / 2)
            f = max(0.002, num(mk.get("feather"), 0.02))
            if mk["shape"] == "ellipse":
                edge = f"sqrt(pow((X/W-{fnum(cx)})/{fnum(rx)},2)+pow((Y/H-{fnum(cy)})/{fnum(ry)},2))"
            else:
                edge = f"max(abs(X/W-{fnum(cx)})/{fnum(rx)},abs(Y/H-{fnum(cy)})/{fnum(ry)})"
            a = f"clip((1-{edge})/{fnum(f)},0,1)"
            if mk.get("invert"):
                a = f"(1-{a})"
            fl.append(f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*{a}'")
        kf = c.get("kf") or {}
        tf = c.get("tf") or {}
        tr = c.get("tr") or None
        M = tr_mods({"type": tr.get("type")}) if tr and tr.get("type") else None
        trd = max(0.05, num(tr.get("dur"), 0.6)) if M else 0
        tl = "t"                                   # tiempo local del clip (dentro de la cadena)
        ta = f"(t-{fnum(start)})"                  # tiempo local visto desde el overlay (t absoluto)
        S_l = kf_expr(kf.get("s"), num(tf.get("s"), 1), tl)
        R_l = kf_expr(kf.get("r"), num(tf.get("r"), 0), tl)
        if M and M["s"]:
            S_l = f"({S_l})*({_tr_mul(M['s'], trd, tl)})"
        if M and M["r"]:
            R_l = f"({R_l})+({_tr_add(M['r'], trd, tl)})"
        shake = next((f for f in (c.get("fx") or []) if f.get("id") == "shake" and f.get("on") is not False), None)
        sh = num((shake or {}).get("p", {}).get("amount"), 0.4) if shake else 0
        if shake:
            S_l = f"({S_l})*{fnum(1 + 0.05 * sh)}"
        s_anim = len(kf.get("s") or []) >= 2 or (M and M["s"]) or shake
        s_static = num(tf.get("s"), 1)
        if s_anim:
            fl.append(f"scale=w='max(2,round(iw*({S_l})))':h='max(2,round(ih*({S_l})))':eval=frame")
        elif abs(s_static - 1) > 1e-4:
            fl.append(f"scale=w='max(2,round(iw*{fnum(s_static)}))':h='max(2,round(ih*{fnum(s_static)}))'")
        r_anim = len(kf.get("r") or []) >= 2 or (M and M["r"])
        if r_anim or abs(num(tf.get("r"), 0)) > 1e-3:
            fl.append(f"rotate=a='({R_l})*PI/180':ow='hypot(iw,ih)':oh='hypot(iw,ih)':c=none")
        if M and M["wipe"]:
            fl.append(f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*if(lt(X/W,clip(T/{fnum(trd)},0,1)),1,0)'")
        if M and M["blur"]:
            n = len(M["blur"])
            for bi, sg in enumerate(M["blur"]):
                fl.append(f"gblur=sigma={fnum(sg * H / 1080.0)}:enable='between(t,{fnum(trd * bi / n)},{fnum(trd * (bi + 1) / n)})'")
        if M and M["rgb"]:
            a = int(14 * H / 1080.0)
            fl.append(f"rgbashift=rh={a}:bh={-a}:enable='lt(t,{fnum(trd)})'")
        # opacidad / fundidos
        fi, fo = num(c.get("fadeIn"), 0), num(c.get("fadeOut"), 0)
        if M and M["fade"]:
            fi = max(fi, trd * M["fade"])
        if fi > 0:
            fl.append(f"fade=t=in:st=0:d={fnum(fi)}:alpha=1")
        if fo > 0:
            fl.append(f"fade=t=out:st={fnum(max(0, dur - fo))}:d={fnum(fo)}:alpha=1")
        okf = kf.get("o") or []
        if len(okf) >= 2:
            fl.append(f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*clip({kf_expr(okf, 1, 'T')},0,1)'")
        elif num(tf.get("o"), 1) < 0.999:
            fl.append(f"colorchannelmixer=aa={fnum(num(tf.get('o'), 1))}")
        hold = (trd * M["hold"]) if M else 0
        fl.append(f"setpts=PTS+{fnum(start)}/TB")
        out = self.lab("v")
        self.lines.append(f"[{cur}]{','.join(fl)}[{out}]")
        # posición
        X = "0" if c.get("fit") == "pan" else kf_expr(kf.get("x"), num(tf.get("x"), 0), ta)
        Y = kf_expr(kf.get("y"), num(tf.get("y"), 0), ta)
        if M and M["x"]:
            X = f"({X})+({_tr_add(M['x'], trd, ta)})"
        if M and M["y"]:
            Y = f"({Y})+({_tr_add(M['y'], trd, ta)})"
        if shake:
            X = f"({X})+{fnum(0.012 * sh)}*sin(41*t)"
            Y = f"({Y})+{fnum(0.012 * sh)}*cos(53*t)"
        en = f"between(t,{fnum(start + hold)},{fnum(start + dur)})"
        nb = self.lab("b")
        self.lines.append(f"[{base}][{out}]overlay=x='(W-w)/2+({X})*W':y='(H-h)/2+({Y})*H':enable='{en}':eof_action=pass:format=auto[{nb}]")
        base = nb
        if M and M["flash"]:
            col = M["flash"]
            fv = self.lab("f")
            half = trd / 2
            self.lines.append(f"color=c={col}:s={W}x{H}:r={fps}:d={fnum(trd)},format=rgba,fade=t=in:st=0:d={fnum(half)}:alpha=1,"
                              f"fade=t=out:st={fnum(half)}:d={fnum(half)}:alpha=1,setpts=PTS+{fnum(start)}/TB[{fv}]")
            nb2 = self.lab("b")
            self.lines.append(f"[{base}][{fv}]overlay=eof_action=pass:format=auto[{nb2}]")
            base = nb2
        return base

    def audio(self, alayers):
        N = 0
        outs = []
        total = self.total
        self.lines.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={fnum(total)}[a_sil]")
        outs.append("[a_sil]")
        for c in alayers:
            m = self.mdb[c["media"]]
            start, dur = num(c["start"]), max(0.04, num(c["dur"]))
            speed = max(0.05, min(100.0, num(c.get("speed"), 1)))
            if c.get("_in") is None:
                c["_in"] = self.add_input(["-ss", fnum(max(0, num(c.get("in"), 0))), "-t", fnum(dur * speed + 1.0), "-i", m["src"]])
            fl = ["asetpts=PTS-STARTPTS", "aresample=48000"]
            sp = speed
            while sp > 100.0:
                fl.append("atempo=100")
                sp /= 100.0
            while sp < 0.5:
                fl.append("atempo=0.5")
                sp /= 0.5
            if abs(sp - 1) > 1e-4:
                fl.append(f"atempo={fnum(sp)}")
            fl.append(f"atrim=duration={fnum(dur)}")
            fl.append("asetpts=PTS-STARTPTS")
            eq = c.get("eq") or {}
            for f0, key in ((100, "lo"), (1000, "mid"), (8000, "hi")):
                g = num(eq.get(key), 0)
                if abs(g) > 0.01:
                    fl.append(f"equalizer=f={f0}:t=o:w=1.5:g={fnum(g)}")
            if c.get("denoise"):
                fl.append("afftdn=nr=18:nf=-40")
            tvol = num((c.get("_t") or {}).get("vol"), 1)
            kv = (c.get("kf") or {}).get("vol") or []
            if len(kv) >= 2:
                fl.append(f"volume='({kf_expr(kv, num(c.get('vol'), 1), 't')})*{fnum(tvol)}':eval=frame")
            else:
                v = num(c.get("vol"), 1) * tvol
                if abs(v - 1) > 1e-4:
                    fl.append(f"volume={fnum(v)}")
            if num(c.get("fadeIn"), 0) > 0:
                fl.append(f"afade=t=in:st=0:d={fnum(num(c['fadeIn']))}")
            if num(c.get("fadeOut"), 0) > 0:
                fl.append(f"afade=t=out:st={fnum(max(0, dur - num(c['fadeOut'])))}:d={fnum(num(c['fadeOut']))}")
            ms = int(round(start * 1000))
            fl.append(f"adelay={ms}|{ms}")
            N += 1
            lb = f"a{N}"
            self.lines.append(f"[{c['_in']}:a]{','.join(fl)}[{lb}]")
            outs.append(f"[{lb}]")
        self.lines.append(f"{''.join(outs)}amix=inputs={len(outs)}:normalize=0:duration=longest:dropout_transition=0,"
                          f"alimiter=limit=0.97,atrim=duration={fnum(total)},asetpts=PTS-STARTPTS[aout]")
        return "aout"


def _tr_mul(pts, d, tv):
    """modificador multiplicativo: vale el valor interpolado en [0,d] y 1 después."""
    return f"if(lt({tv},{fnum(d)}),{_pw(pts, d, tv)},1)"


def _tr_add(pts, d, tv):
    return f"if(lt({tv},{fnum(d)}),{_pw(pts, d, tv)},0)"


# ------------------------------------------------------------------ trabajos de exportación
def run_export(eid, P, opts):
    E = EXPORTS[eid]
    try:
        mdb = db()
        tx = {}
        for t in P.get("tracks") or []:
            for c in t.get("clips") or []:
                if c.get("kind") == "text" and c.get("png"):
                    pp = D("textimg", re.sub(r"[^a-z0-9]", "", str(c["png"]).lower()) + ".png")
                    if pp.exists():
                        tx[c["png"]] = pp
        g = Graph(P, opts, mdb, tx)
        aout = g.build()
        script = D("exports", eid + ".fg.txt")
        script.write_text(";\n".join(g.lines), encoding="utf-8")
        E["total"] = g.total
        out = D("exports", eid + ".mp4")
        codec = (opts.get("codec") or "h264").lower()
        vb = int(num(opts.get("vbitrate"), 0))
        cmd = [ffbin(), "-y", "-v", "error", "-nostdin", "-progress", "pipe:1", "-stats_period", "0.5"]
        for a in g.inputs:
            cmd += a
        cmd += ["-filter_complex_script", str(script), "-map", "[vout]", "-map", f"[{aout}]"]
        if codec in ("h265", "hevc"):
            cmd += ["-c:v", "libx265", "-tag:v", "hvc1", "-preset", "veryfast"] + (["-b:v", f"{vb}k"] if vb else ["-crf", "26"])
        else:
            cmd += ["-c:v", "libx264", "-preset", "veryfast"] + (["-b:v", f"{vb}k", "-maxrate", f"{int(vb * 1.4)}k", "-bufsize", f"{vb * 2}k"] if vb else ["-crf", "19"])
        cmd += ["-pix_fmt", "yuv420p", "-r", str(g.fps), "-c:a", "aac", "-b:a", f"{int(num(opts.get('abitrate'), 192))}k", "-movflags", "+faststart", "-t", fnum(g.total), str(out)]
        E["cmd_len"] = len(cmd)
        rc, err = _run_ffmpeg(E, cmd, g.total)
        if rc != 0 and re.search(r"nvenc|qsv|amf|device|Cannot load|OpenEncodeSession", err or "", re.I) and not E.get("cancel"):
            E["stage"] = "Reintentando con CPU…"
            rc, err = _run_ffmpeg(E, cmd, g.total, real=True)
        if E.get("cancel"):
            E.update(status="cancelled", stage="Cancelado")
            out.unlink(missing_ok=True)
            return
        if rc != 0 or not out.exists():
            raise RuntimeError((err or "FFmpeg falló").strip()[-700:])
        E.update(status="done", progress=1.0, stage="Listo", size=out.stat().st_size, file=str(out))
    except Exception as e:
        E.update(status="error", error=str(e)[:900], stage="Error")


def _run_ffmpeg(E, cmd, total, real=False):
    mod = _sp if real else _sp_mod()
    if real:
        cmd = [("libx264" if a in ("h264_nvenc", "h264_qsv", "h264_amf") else a) for a in cmd]
    p = mod.Popen(cmd, stdout=_sp.PIPE, stderr=_sp.PIPE, text=True, encoding="utf-8", errors="replace")
    E["proc"] = p
    errbuf = []
    threading.Thread(target=lambda: errbuf.append(p.stderr.read()), daemon=True).start()
    t0 = time.time()
    for line in p.stdout:
        if E.get("cancel"):
            p.kill()
            break
        if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
            try:
                sec = int(line.split("=")[1]) / 1e6
            except Exception:
                continue
            pr = max(0.0, min(0.99, sec / max(0.1, total)))
            E["progress"] = pr
            el = time.time() - t0
            E["eta"] = int(el * (1 - pr) / pr) if pr > 0.02 else None
            E["stage"] = "Exportando…"
    p.wait()
    time.sleep(0.1)
    return p.returncode, "".join(errbuf)


# ------------------------------------------------------------------ rutas
def init(app, clip):
    CTX["clip"] = clip
    CTX["dir"] = Path(clip.DATA) / "pe"
    CTX["dir"].mkdir(parents=True, exist_ok=True)
    static = Path(__file__).resolve().parent / "static"

    @app.get("/pro")
    def pe_page():
        return Response((static / "pe.html").read_text(encoding="utf-8"), mimetype="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/api/pe/catalog")
    def pe_catalog():
        return jsonify(catalog())

    def pub(r):
        o = {k: r.get(k) for k in ("id", "name", "kind", "dur", "w", "h", "fps", "hasAudio", "folder", "ready", "proxy", "strip", "size", "need_proxy", "proxy_err")}
        return o

    @app.get("/api/pe/media")
    def pe_media():
        m = db()
        return jsonify({"media": [pub(r) for r in sorted(m.values(), key=lambda r: -r.get("added", 0)) if Path(r["src"]).exists()]})

    @app.get("/api/pe/clips")
    def pe_clips():
        """Clips ya hechos por SmClips, para llevarlos al editor."""
        out = []
        try:
            for jid, j in list(clip.JOBS.items()):
                for e in (j.get("exports") or []):
                    if e.get("file") and e.get("status") == "done":
                        out.append({"jid": jid, "n": e["n"], "title": e.get("title") or f"Clip {e['n']}", "dur": e.get("dur", 0), "created": e.get("created", 0)})
        except Exception:
            pass
        out.sort(key=lambda x: -x["created"])
        return jsonify({"clips": out[:60]})

    @app.post("/api/pe/import")
    def pe_import():
        try:
            folder = (request.form.get("folder") or "").strip()[:40]
            files = request.files.getlist("file")
            res = []
            for f in files:
                ext = Path(f.filename or "").suffix.lower()
                if ext not in VIDEO_EXT | AUDIO_EXT | IMAGE_EXT | {".cube"}:
                    return jsonify({"error": f"Formato no admitido: {ext or 'sin extensión'}"}), 400
                tmp = D("media", uuid.uuid4().hex[:8] + ext)
                f.save(tmp)
                res.append(add_media(tmp, name=f.filename, folder=folder))
            d = request.get_json(silent=True) or {}
            if not files and d.get("path"):
                p = Path(str(d["path"]).strip().strip('"'))
                if not p.is_file():
                    return jsonify({"error": "No encuentro ese archivo en esta computadora."}), 404
                res.append(add_media(p, folder=folder))
            if not files and d.get("jid"):
                j, e = clip.find_export(d["jid"], int(d.get("n")))
                pth = clip.export_path(j, e)
                res.append(add_media(pth, name=(e.get("title") or f"Clip {e['n']}") + ".mp4", folder=folder))
            if not res:
                return jsonify({"error": "No llegó ningún archivo."}), 400
            return jsonify({"media": [pub(r) for r in res]})
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except Exception as e:
            return jsonify({"error": f"No pude importar: {str(e)[:200]}"}), 500

    @app.post("/api/pe/media/<mid>/folder")
    def pe_folder(mid):
        with LOCK:
            m = db()
            if mid in m:
                m[mid]["folder"] = str((request.get_json(silent=True) or {}).get("folder") or "")[:40]
                db_save(m)
        return jsonify({"ok": True})

    @app.delete("/api/pe/media/<mid>")
    def pe_media_del(mid):
        with LOCK:
            m = db()
            m.pop(mid, None)
            db_save(m)
        return jsonify({"ok": True})

    @app.get("/api/pe/media/<mid>")
    def pe_media_file(mid):
        rec = db().get(mid)
        if not rec:
            abort(404)
        p = media_path(rec, orig=request.args.get("orig") == "1")
        mime = {".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4",
                ".ogg": "audio/ogg", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}.get(p.suffix.lower())
        return send_file(p, mimetype=mime, conditional=True, max_age=0)

    @app.get("/api/pe/thumb/<mid>")
    def pe_thumb(mid):
        p = D("thumbs", re.sub(r"[^a-z0-9]", "", mid) + ".jpg")
        if not p.exists():
            abort(404)
        return send_file(p, mimetype="image/jpeg", max_age=3600)

    @app.get("/api/pe/strip/<mid>")
    def pe_strip(mid):
        p = D("strips", re.sub(r"[^a-z0-9]", "", mid) + ".jpg")
        if not p.exists():
            abort(404)
        return send_file(p, mimetype="image/jpeg", max_age=3600)

    @app.get("/api/pe/wave/<mid>")
    def pe_wave(mid):
        rec = db().get(mid)
        if not rec or not rec.get("hasAudio"):
            return jsonify({"peaks": [], "rate": 0})
        cache = D("waves", mid + ".json")
        if cache.exists():
            return send_file(cache, mimetype="application/json")
        dur = max(0.1, rec["dur"])
        rate = max(0.25, min(20.0, 24000.0 / dur))              # picos por segundo (menos si el archivo es larguísimo)
        sr = 2000
        import numpy as np
        p = _sp.Popen([ffbin(), "-v", "error", "-nostdin", "-i", rec["src"], "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                      stdout=_sp.PIPE, stderr=_sp.DEVNULL)
        per = max(1, int(sr / rate))
        peaks, carry = [], np.zeros(0, dtype=np.int16)
        while True:
            b = p.stdout.read(sr * 2 * 20)
            if not b:
                break
            a = np.concatenate([carry, np.frombuffer(b[: len(b) // 2 * 2], dtype=np.int16)])
            n = len(a) // per
            if n:
                blk = np.abs(a[: n * per].reshape(n, per).astype(np.int32)).max(axis=1)
                peaks += [int(x * 100 / 32768) for x in blk]
            carry = a[n * per:]
        p.wait()
        o = {"peaks": peaks, "rate": rate}
        cache.write_text(json.dumps(o), encoding="utf-8")
        return jsonify(o)

    @app.get("/api/pe/silence/<mid>")
    def pe_silence(mid):
        rec = db().get(mid)
        if not rec or not rec.get("hasAudio"):
            return jsonify({"silences": []})
        d, mn = request.args.get("db", "-35"), request.args.get("min", "0.5")
        r = _sp.run([ffbin(), "-v", "info", "-nostdin", "-i", rec["src"], "-vn", "-af", f"silencedetect=noise={d}dB:d={mn}", "-f", "null", "-"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace")
        s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
        e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
        if len(s) > len(e):
            e.append(rec["dur"])
        return jsonify({"silences": [{"s": a, "e": b} for a, b in zip(s, e)]})

    @app.post("/api/pe/subs")
    def pe_subs():
        d = request.get_json(silent=True) or {}
        rec = db().get(d.get("media"))
        if not rec or not rec.get("hasAudio"):
            return jsonify({"error": "Ese medio no tiene audio."}), 400
        if not _has_stt():
            return jsonify({"error": "Falta una clave de voz (OpenAI o Groq). Ponla en Mi cuenta → Inteligencia artificial."}), 400
        a0, adur = max(0.0, num(d.get("in"), 0)), max(1.0, min(1200.0, num(d.get("dur"), 60)))
        tmp = D("tmp", uuid.uuid4().hex[:8] + ".mp3")
        _sp.run([ffbin(), "-y", "-v", "error", "-nostdin", "-ss", fnum(a0), "-t", fnum(adur), "-i", rec["src"], "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(tmp)],
                capture_output=True, timeout=300)
        try:
            wd = clip.whisper(tmp, verbose=True, words=True, language=str(d.get("lang") or ""))
        except Exception as e:
            return jsonify({"error": f"La IA de voz falló: {str(e)[:200]}"}), 502
        finally:
            tmp.unlink(missing_ok=True)
        words = [{"w": str(x.get("word", "")).strip(), "s": num(x.get("start")), "e": num(x.get("end"))} for x in (wd.get("words") or []) if str(x.get("word", "")).strip()]
        cues = []
        if words:
            cur = []
            for w in words:
                if cur and (len(cur) >= 5 or w["e"] - cur[0]["s"] > 2.4 or w["s"] - cur[-1]["e"] > 0.7):
                    cues.append(cur)
                    cur = []
                cur.append(w)
            if cur:
                cues.append(cur)
            out = [{"s": round(c[0]["s"], 2), "e": round(c[-1]["e"] + 0.05, 2), "text": " ".join(w["w"] for w in c)} for c in cues]
        else:
            out = [{"s": num(s.get("start")), "e": num(s.get("end")), "text": str(s.get("text", "")).strip()} for s in (wd.get("segments") or []) if str(s.get("text", "")).strip()]
        return jsonify({"cues": out})

    # ---- proyectos
    @app.get("/api/pe/projects")
    def pe_projects():
        out = []
        for f in D("projects", "x").parent.glob("*.json"):
            j = jload(f, {})
            out.append({"id": f.stem, "name": j.get("name") or "Sin nombre", "updated": f.stat().st_mtime, "w": j.get("w"), "h": j.get("h"),
                        "dur": max([c["start"] + c["dur"] for t in j.get("tracks", []) for c in t.get("clips", [])] or [0])})
        out.sort(key=lambda x: -x["updated"])
        return jsonify({"projects": out})

    @app.post("/api/pe/projects")
    def pe_project_save():
        P = request.get_json(silent=True) or {}
        pid = re.sub(r"[^a-z0-9]", "", str(P.get("id") or "")) or uuid.uuid4().hex[:10]
        P["id"] = pid
        P["saved"] = time.time()
        jsave(D("projects", pid + ".json"), P)
        return jsonify({"id": pid})

    @app.get("/api/pe/project/<pid>")
    def pe_project_get(pid):
        p = D("projects", re.sub(r"[^a-z0-9]", "", pid) + ".json")
        if not p.exists():
            abort(404)
        return send_file(p, mimetype="application/json")

    @app.delete("/api/pe/project/<pid>")
    def pe_project_del(pid):
        D("projects", re.sub(r"[^a-z0-9]", "", pid) + ".json").unlink(missing_ok=True)
        return jsonify({"ok": True})

    # ---- texto (PNG dibujado por el navegador)
    @app.post("/api/pe/textimg")
    def pe_textimg():
        f = request.files.get("file")
        if not f:
            return jsonify({"error": "falta la imagen"}), 400
        tid = uuid.uuid4().hex[:12]
        f.save(D("textimg", tid + ".png"))
        return jsonify({"id": tid})

    @app.get("/api/pe/font/<fid>")
    def pe_font(fid):
        list_fonts()
        f = _FONTS.get(re.sub(r"[^a-f0-9]", "", fid))
        if not f:
            abort(404)
        return send_file(f["path"], max_age=86400)

    # ---- exportar
    @app.post("/api/pe/export")
    def pe_export():
        d = request.get_json(silent=True) or {}
        P = d.get("project") or {}
        if not any((t.get("clips") for t in P.get("tracks", []))):
            return jsonify({"error": "El proyecto está vacío: arrastra algún clip a la línea de tiempo."}), 400
        eid = uuid.uuid4().hex[:10]
        EXPORTS[eid] = {"id": eid, "status": "running", "progress": 0.0, "stage": "Preparando…", "created": time.time(), "name": P.get("name") or "Proyecto"}
        threading.Thread(target=run_export, args=(eid, P, d.get("opts") or {}), daemon=True).start()
        return jsonify({"id": eid})

    def pub_e(E):
        return {k: E.get(k) for k in ("id", "status", "progress", "stage", "error", "eta", "size", "total", "name")}

    @app.get("/api/pe/export/<eid>")
    def pe_export_status(eid):
        E = EXPORTS.get(eid)
        if not E:
            abort(404)
        return jsonify(pub_e(E))

    @app.post("/api/pe/export/<eid>/cancel")
    def pe_export_cancel(eid):
        E = EXPORTS.get(eid)
        if E:
            E["cancel"] = True
            try:
                E["proc"].kill()
            except Exception:
                pass
        return jsonify({"ok": True})

    @app.get("/api/pe/export/<eid>/file")
    def pe_export_file(eid):
        E = EXPORTS.get(eid)
        if not E or E.get("status") != "done":
            abort(404)
        nm = re.sub(r"[^A-Za-z0-9_-]+", "_", E.get("name") or "video")[:40] or "video"
        return send_file(E["file"], mimetype="video/mp4", conditional=True, as_attachment=request.args.get("dl") == "1", download_name=nm + ".mp4")

    # ---- seguimiento de movimiento (bloques de píxeles, numpy)
    @app.post("/api/pe/track")
    def pe_track():
        d = request.get_json(silent=True) or {}
        rec = db().get(d.get("media"))
        if not rec or rec["kind"] != "video":
            return jsonify({"error": "El seguimiento necesita un vídeo."}), 400
        import numpy as np
        t0, dur = max(0.0, num(d.get("in"), 0)), max(0.5, min(120.0, num(d.get("dur"), 5)))
        px, py = min(0.98, max(0.02, num(d.get("x"), 0.5))), min(0.98, max(0.02, num(d.get("y"), 0.5)))
        tr = max(0.0, num(d.get("at"), 0))                      # segundo (dentro del tramo) donde el usuario marcó el punto
        fps, tw = 12, 256
        th = even(tw * rec["h"] / max(1, rec["w"]))
        r = _sp.run([ffbin(), "-v", "error", "-nostdin", "-ss", fnum(t0), "-t", fnum(dur), "-i", rec["src"], "-vf", f"fps={fps},scale={tw}:{th},format=gray",
                     "-f", "rawvideo", "-"], capture_output=True, timeout=300)
        buf = np.frombuffer(r.stdout, dtype=np.uint8)
        n = len(buf) // (tw * th)
        if n < 3:
            return jsonify({"error": "No pude leer fotogramas para seguir el punto."}), 500
        fr = buf[: n * tw * th].reshape(n, th, tw).astype(np.int16)
        i0 = min(n - 1, int(tr * fps))
        cx, cy, hb, rad = int(px * tw), int(py * th), 14, 16
        cx, cy = max(hb + rad, min(tw - hb - rad - 1, cx)), max(hb + rad, min(th - hb - rad - 1, cy))
        pts = {i0: (cx, cy)}

        def follow(order):
            x, y = cx, cy
            tpl = fr[i0][y - hb:y + hb, x - hb:x + hb]
            for i in order:
                best, bx, by = None, x, y
                for dy in range(-rad, rad + 1, 2):
                    for dx in range(-rad, rad + 1, 2):
                        yy, xx = y + dy, x + dx
                        if yy - hb < 0 or xx - hb < 0 or yy + hb > th or xx + hb > tw:
                            continue
                        s = int(np.abs(fr[i][yy - hb:yy + hb, xx - hb:xx + hb] - tpl).sum())
                        if best is None or s < best:
                            best, bx, by = s, xx, yy
                x, y = bx, by
                pts[i] = (x, y)
                tpl = fr[i][y - hb:y + hb, x - hb:x + hb]
        follow(range(i0 + 1, n))
        follow(range(i0 - 1, -1, -1))
        kx = [{"t": round(i / fps, 3), "v": round(pts[i][0] / tw - 0.5, 4), "e": "linear"} for i in sorted(pts)]
        ky = [{"t": round(i / fps, 3), "v": round(pts[i][1] / th - 0.5, 4), "e": "linear"} for i in sorted(pts)]
        return jsonify({"x": kx[::2] if len(kx) > 60 else kx, "y": ky[::2] if len(ky) > 60 else ky, "fps": fps})

    try:                                    # detectar personas / quién habla (necesita OpenCV; si falta, el editor sigue igual)
        import podcast as _podcast
        _podcast.register(app, db, D, ffbin, num)
    except Exception as e:
        print("[SmClips] personas/hablante no disponible:", e)
    print("[SmClips] Pro Video Editor listo en /pro")
