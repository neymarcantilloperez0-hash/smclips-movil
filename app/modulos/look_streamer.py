# -*- coding: utf-8 -*-
"""
SmClips v4.5 · Look visual y logos por streamer.
Funciones puras que devuelven trozos de filtros de FFmpeg (se prueban solas).

  streamer_overlays(st)    varios logos por streamer (movibles) → lista de overlays tipo imagen
  vf(item, s, dur, W, H, rel_peak, cat)   look por tipo de clip + viñeta + nitidez + zoom/flash/temblor en el pico
  dominant_color(png)      color dominante del logo (para marcos y fondos)
  SAFE                     zona segura de TikTok (fracciones del cuadro vertical)
"""
import colorsys

# Zona segura de TikTok/Reels (fracciones): lo que cae fuera la tapan los botones y el texto de la app.
SAFE = {"top": 0.10, "bottom": 0.22, "left": 0.05, "right": 0.14}

LOOKS = {
    # tipo de clip → cadena de color (todo con filtros estándar de FFmpeg: eq, colorbalance)
    "risas":    "eq=saturation=1.3:contrast=1.08:brightness=0.02,colorbalance=rs=0.06:rm=0.10:rh=0.06:bs=-0.06:bm=-0.10:bh=-0.06",
    "terror":   "eq=saturation=0.82:contrast=1.16:brightness=-0.035,colorbalance=bs=0.08:bm=0.16:bh=0.08:rm=-0.10:rs=-0.06",
    "epico":    "eq=saturation=1.22:contrast=1.2",
    "fail":     "eq=saturation=1.1:contrast=1.04",
    "polemica": "eq=saturation=0.95:contrast=1.12",
}
LOOK_ALIAS = {"funny": "risas", "gracioso": "risas", "horror": "terror", "epic": "epico"}


def _num(v, lo, hi, d):
    try:
        return max(lo, min(hi, float(v)))
    except Exception:
        return d


def clean_look(d):
    """Limpia item["look"] / perfil["look"]."""
    d = d if isinstance(d, dict) else {}
    f = str(d.get("filter") or "off").lower()
    f = LOOK_ALIAS.get(f, f)
    if f not in ("off", "auto", *LOOKS.keys()):
        f = "off"
    return {"filter": f, "vignette": bool(d.get("vignette")), "sharpen": bool(d.get("sharpen")),
            "peak_zoom": bool(d.get("peak_zoom")), "zoom": round(_num(d.get("zoom"), 1.03, 1.4, 1.12), 2),
            "flash": bool(d.get("flash")), "shake": bool(d.get("shake")),
            "freeze": bool(d.get("freeze"))}


def streamer_overlays(st):
    """Logos extra del streamer (perfil `logos`): [{asset,x,y,size,opacity,anim,t0,t1}] → overlays tipo imagen.
    Cada uno es movible: en el editor se arrastra como cualquier imagen y «Aplicar a todos sus clips» copia la posición."""
    out = []
    for lg in ((st or {}).get("logos") or [])[:4]:
        if not isinstance(lg, dict) or not lg.get("asset"):
            continue
        out.append({"type": "image", "asset": str(lg["asset"]), "x": _num(lg.get("x"), 0, 1, 0.12),
                    "y": _num(lg.get("y"), 0, 1, 0.07), "size": _num(lg.get("size"), 0.04, 0.6, 0.16),
                    "opacity": _num(lg.get("opacity"), 0.1, 1.0, 1.0), "anim": str(lg.get("anim") or "none"),
                    "t0": 0, "t1": -1, "streamer_logo": True})
    return out


def in_safe_zone(x, y, size, W=1080, H=1920):
    """True si un logo centrado en (x,y) (fracciones) con ancho `size` cae dentro de la zona segura."""
    half = size / 2
    hh = half * W / H
    return (x - half >= SAFE["left"] and x + half <= 1 - SAFE["right"] and y - hh >= SAFE["top"] and y + hh <= 1 - SAFE["bottom"])


def logo_filters(ov, ow, dur):
    """Filtros extra para la imagen del logo: opacidad y animación de entrada (fade / pop / pulso).
    Devuelve (cadena para el logo ya escalado, None). La posición la pone el overlay normal."""
    ch = []
    op = float(ov.get("opacity", 1.0))
    if op < 0.999:
        ch.append(f"colorchannelmixer=aa={op:.2f}")
    anim = ov.get("anim", "none")
    t0 = float(ov.get("t0", 0))
    if anim in ("fade", "pop", "pulse"):
        ch.append(f"fade=t=in:st={t0:.2f}:d=0.45:alpha=1")
    return ch


def _bump(tp, w):
    """Campana triangular alrededor del pico (0..1) como expresión de FFmpeg, con comas escapadas."""
    return f"max(0\\,1-abs(t-{tp:.2f})/{w:.2f})"


def vf(item, s, dur, W, H, rel_peak, cat=""):
    """Cadena de video para el final del render: color por tipo, viñeta, nitidez y efectos del pico.
    Sin `look` activo devuelve []. W,H = salida; rel_peak = segundo del pico dentro del clip."""
    lk = clean_look((item or {}).get("look") or (s or {}).get("look"))
    out = []
    f = lk["filter"]
    if f == "auto":
        f = LOOK_ALIAS.get(str(cat), str(cat))
    if f in LOOKS:
        out.append(LOOKS[f])
    if lk["vignette"]:
        out.append("vignette=angle=PI/5")
    if lk["sharpen"]:
        out.append("unsharp=5:5:0.7:5:5:0.0")
    tp = max(0.5, min(float(rel_peak or dur * 0.6), max(0.5, dur - 0.5)))
    if lk["peak_zoom"] or lk["shake"]:
        z = lk["zoom"] if lk["peak_zoom"] else 1.04
        zexp = f"(1+{z - 1:.3f}*{_bump(tp, 0.9)})"
        # escala por cuadro y recorta al tamaño de salida (centro); el temblor mueve el recorte unos píxeles en el pico
        sh = ""
        if lk["shake"]:
            amp = max(4, int(W * 0.008))
            sh = (f":x='(iw-{W})/2+{amp}*sin(t*55)*{_bump(tp, 0.35)}'"
                  f":y='(ih-{H})/2+{amp}*cos(t*47)*{_bump(tp, 0.35)}'")
        out.append(f"scale=w='trunc({W}*{zexp}/2)*2':h='trunc({H}*{zexp}/2)*2':eval=frame")
        out.append(f"crop={W}:{H}{sh}")
    if lk["flash"]:
        out.append(f"eq=brightness=0.32:enable='between(t,{max(0.0, tp - 0.04):.2f},{tp + 0.09:.2f})'")
    return out


def dominant_color(path):
    """Color dominante (hex sin #) de una imagen con Pillow: ignora transparentes, grises y casi negros/blancos."""
    try:
        from PIL import Image
        im = Image.open(path).convert("RGBA")
        im.thumbnail((64, 64))
        best, score = None, -1.0
        bins = {}
        for r, g, b, a in im.getdata():
            if a < 128:
                continue
            h, sat, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if sat < 0.25 or v < 0.2:
                continue
            k = (int(h * 12) % 12)
            e = bins.setdefault(k, [0.0, 0, 0, 0])
            w = sat * v
            e[0] += w; e[1] += r * w; e[2] += g * w; e[3] += b * w
        for k, (w, r, g, b) in bins.items():
            if w > score:
                score, best = w, (int(r / w), int(g / w), int(b / w))
        if best is None:
            return "19d3c5"
        return "%02x%02x%02x" % best
    except Exception:
        return "19d3c5"


def register(api):
    """motor.py carga todos los módulos; este solo aporta funciones a clip.py (no registra efectos)."""
    return None
