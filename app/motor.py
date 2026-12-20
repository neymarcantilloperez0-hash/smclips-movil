# -*- coding: utf-8 -*-
"""
motor.py - Motor de módulos de SmClips
======================================
Carga automáticamente todos los archivos de `modulos/*.py` y deja que cada uno agregue
efectos de edición SIN tocar clip.py.

Cómo se enchufa a clip.py (solo 5 puntos, ver CHANGELOG.md):
  1. render_clip -> build():   motor.video_filters(...)  agrega filtros de video a la cadena final (sin re-codificar)
  2. render_clip -> build():   motor.audio_filters(...)  agrega filtros de audio a la cadena de audio
  3. render_clip (al final):   motor.post_pass(...)      efectos que necesitan otra pasada (velocidad, congelar, zonas...)
  4. make_ass():               motor.caption_ass(...)    estilos nuevos de subtítulos
  5. Flask:                    motor.init(clip_module)   rutas /api/mods/* y /mods/ui.js|css

Un módulo es un archivo .py con una función `register(api)`:

    def register(api):
        api.group("color", "Color y look", "🎨", order=10)
        api.effect("sepia", "color", "Sepia", "🟤", "Tono antiguo",
                   vf=lambda p, t0, t1, ctx: ["colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131"],
                   timed=False)

Si un módulo falla al cargar, se salta y la app sigue funcionando (queda anotado en /api/mods/status).
"""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import threading
import time
import traceback
import uuid
from pathlib import Path

BASE = Path(__file__).resolve().parent
MODS_DIR = BASE / "modulos"
STATIC_DIR = BASE / "static"

GROUPS = {}      # id -> {id,label,icon,order}
REG = {}         # id -> definición del efecto
CAPS = {}        # id -> estilo de subtítulos
PRESETS = {}     # id -> paquete de efectos
STATUS = []      # estado de carga de cada módulo
CLIP = None      # el módulo clip.py (se asigna en init)
MAX_FX = 14
_LOCK = threading.Lock()


# ---------------------------------------------------------------- utilidades
def num(v, lo, hi, d):
    try:
        x = float(v)
        if x != x:
            return d
        return max(lo, min(hi, x))
    except Exception:
        return d


def fnum(x, nd=3):
    """Número para filtros de FFmpeg (sin notación científica)."""
    s = f"{float(x):.{nd}f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def clean_text(t, n=40):
    """Texto seguro para drawtext (sin caracteres que rompen la cadena de filtros)."""
    t = re.sub(r"[^0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ¡!¿?@#.\- ]", "", str(t or "")).strip()
    return t[:n]


def hexcol(v, d="ffffff"):
    v = str(v or "").lstrip("#")
    return v.lower() if re.fullmatch(r"[0-9a-fA-F]{6}", v) else d


def en(t0, t1, ctx, prefix=":"):
    """Ventana de tiempo `enable=` (vacía si el efecto cubre todo el clip)."""
    dur = ctx.get("dur", 0)
    if ctx.get("preview") or (t0 <= 0.01 and t1 >= dur - 0.05):
        return ""
    return f"{prefix}enable='between(t,{fnum(t0, 2)},{fnum(t1, 2)})'"


def gate(t0, t1, ctx):
    """Expresión 0/1 según si estamos dentro del rango (para usar dentro de expresiones)."""
    if ctx.get("preview"):
        return "1"
    return f"between(t,{fnum(t0, 2)},{fnum(t1, 2)})"


# v4.3: efectos quitados a pedido del usuario (el código sigue en modulos/, solo no se registran).
# Para recuperar uno, bórralo de esta lista.
# v4.3.4: SIN EFECTOS. No se registra ningún efecto Pro (queda solo TikTok LIVE y el núcleo).
# Para volver a tenerlos, pon SIN_EFECTOS = False.
SIN_EFECTOS = True
QUITADOS = {
    # audio: efectos de voz/sonido
    "bass", "echo", "reverb", "pitch_up", "pitch_down", "robot", "phone", "underwater", "doublevoice", "deess", "pulse_tremolo",
    # movimiento de adorno
    "pulse", "shake", "wobble", "rgbsplit", "glitch", "blur", "flash", "strobe", "invert", "ghost", "pixelate", "fisheye", "trail",
    # marcos, capas y transiciones de adorno
    "bars", "frame", "scanlines", "rec", "timestamp", "tag", "countdown", "whip_in", "glitch_in", "flash_in",
    # velocidad/zonas poco usadas
    "rewind", "bounce", "mirror",
}


# ---------------------------------------------------------------- API que ven los módulos
class ModAPI:
    en = staticmethod(en)
    gate = staticmethod(gate)
    fnum = staticmethod(fnum)
    num = staticmethod(num)
    clean_text = staticmethod(clean_text)
    hexcol = staticmethod(hexcol)

    def __init__(self, modname):
        self.modname = modname

    @property
    def clip(self):
        """El módulo clip.py completo (run_ffmpeg, probe, find_font, app, ...)."""
        return CLIP

    def group(self, id, label, icon="✦", order=50):
        GROUPS[id] = {"id": id, "label": label, "icon": icon, "order": order}

    def effect(self, id, group, label, icon="✦", desc="", params=None, vf=None, af=None, retime=None, graph=None,
               timed=True, layer=30, default_t=None, tags=()):
        """
        vf(p,t0,t1,ctx)    -> [filtros de video]     (se agregan a la cadena del render, sin re-codificar)
        af(p,t0,t1,ctx)    -> [filtros de audio]
        retime(p,t0,t1,ctx)-> {"speed":x} | {"freeze":seg} | {"reverse":True} | {"bounce":True}   (pasada extra)
        graph(p,t0,t1,ctx) -> plantilla filter_complex con {i} (entrada) y {o} (salida)           (pasada extra)
        timed: muestra el rango «desde–hasta» en la interfaz. layer: orden de aplicación (menor = antes).
        """
        if SIN_EFECTOS or id in QUITADOS:
            return
        if id in REG:
            raise ValueError(f"efecto repetido: {id}")
        if group not in GROUPS:
            self.group(group, group.title())
        REG[id] = {"id": id, "group": group, "label": label, "icon": icon, "desc": desc, "params": list(params or []),
                   "vf": vf, "af": af, "retime": retime, "graph": graph, "timed": bool(timed), "layer": layer,
                   "default_t": default_t, "tags": list(tags), "mod": self.modname}

    def caption_style(self, id, label, icon, style):
        return  # v4.3: sin estilos de subtítulos Pro
        CAPS[id] = {"id": id, "label": label, "icon": icon, "style": dict(style), "mod": self.modname}

    def preset(self, id, label, icon, desc, effects, cap=""):
        if SIN_EFECTOS:
            return
        if any(e.get("id") in QUITADOS for e in effects):
            return
        cap = ""
        PRESETS[id] = {"id": id, "label": label, "icon": icon, "desc": desc, "effects": list(effects), "cap": cap,
                       "mod": self.modname}

    def route(self, rule, **opts):
        """Decorador para agregar una ruta Flask propia desde un módulo."""
        def deco(fn):
            CLIP.app.add_url_rule(rule, endpoint=f"mod_{self.modname}_{fn.__name__}", view_func=fn, **opts)
            return fn
        return deco


def load_modules():
    """Importa cada modulos/*.py (menos los que empiezan con _) y ejecuta register(api)."""
    STATUS.clear()
    files = sorted(MODS_DIR.glob("*.py")) if MODS_DIR.is_dir() else []
    todo = [(f.stem, f) for f in files if not f.name.startswith("_")]
    if not todo:                      # versión protegida (compilada): no hay .py sueltos, los módulos van dentro del exe
        try:
            from modulos import _names
            todo = [(n, None) for n in _names.NAMES]
        except Exception as e:
            print("[motor] no encuentro los módulos:", e, file=sys.stderr)
    for name, f in todo:
        before = (len(REG), len(CAPS), len(PRESETS))
        try:
            if f is not None:
                spec = importlib.util.spec_from_file_location(f"smclips_mod_{name}", f)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
            else:
                mod = importlib.import_module("modulos." + name)
            if not hasattr(mod, "register"):
                raise RuntimeError("el módulo no tiene register(api)")
            mod.register(ModAPI(name))
            STATUS.append({"mod": name, "ok": True, "effects": len(REG) - before[0], "captions": len(CAPS) - before[1],
                           "presets": len(PRESETS) - before[2], "title": (getattr(mod, "TITULO", "") or name)})
        except Exception as e:
            # si falló a medias, quita lo que alcanzó a registrar para no dejar efectos rotos
            for k in [k for k, v in REG.items() if v["mod"] == name]:
                REG.pop(k, None)
            for k in [k for k, v in CAPS.items() if v["mod"] == name]:
                CAPS.pop(k, None)
            for k in [k for k, v in PRESETS.items() if v["mod"] == name]:
                PRESETS.pop(k, None)
            STATUS.append({"mod": name, "ok": False, "error": f"{type(e).__name__}: {e}"[:300],
                           "trace": traceback.format_exc()[-600:]})
            print(f"[motor] módulo '{name}' no cargó: {e}", file=sys.stderr)


# ---------------------------------------------------------------- catálogo y validación
def catalog():
    groups = sorted(GROUPS.values(), key=lambda g: (g["order"], g["label"]))
    fx = []
    for e in REG.values():
        kind = "retime" if e["retime"] else ("graph" if e["graph"] else ("audio" if (e["af"] and not e["vf"]) else "video"))
        fx.append({"id": e["id"], "group": e["group"], "label": e["label"], "icon": e["icon"], "desc": e["desc"],
                   "params": e["params"], "timed": e["timed"], "kind": kind, "default_t": e["default_t"], "tags": e["tags"]})
    fx.sort(key=lambda x: (next((g["order"] for g in groups if g["id"] == x["group"]), 99), x["label"]))
    return {"groups": groups, "effects": fx,
            "captions": [{"id": c["id"], "label": c["label"], "icon": c["icon"]} for c in CAPS.values()],
            "presets": [{k: p[k] for k in ("id", "label", "icon", "desc", "effects", "cap")} for p in PRESETS.values()]}


def _default_params(e):
    return {p["k"]: p.get("def") for p in e["params"] if "k" in p}


def _clean_params(e, raw):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for p in e["params"]:
        k = p.get("k")
        if not k:
            continue
        v = raw.get(k, p.get("def"))
        typ = p.get("type", "range")
        if typ == "color":
            out[k] = hexcol(v, hexcol(p.get("def"), "ffffff"))
        elif typ == "text":
            out[k] = clean_text(v, int(p.get("max", 40)))
        elif typ == "select":
            opts = [o["v"] if isinstance(o, dict) else o for o in p.get("options", [])]
            out[k] = v if v in opts else p.get("def")
        else:
            out[k] = round(num(v, p.get("min", 0), p.get("max", 1), p.get("def", 0)), 4)
    return out


def sanitize(mods):
    """Deja solo efectos que existen, con parámetros dentro de rango. Se llama al guardar y al renderizar."""
    mods = mods if isinstance(mods, dict) else {}
    fx = []
    for it in (mods.get("fx") or [])[:MAX_FX]:
        if not isinstance(it, dict):
            continue
        e = REG.get(str(it.get("id")))
        if not e:
            continue
        t0 = num(it.get("t0"), 0, 900, 0)
        t1 = it.get("t1")
        t1 = -1 if t1 in (None, "", -1, "-1") else num(t1, 0, 900, -1)
        if t1 != -1 and t1 <= t0 + 0.05:
            t1 = -1
        fx.append({"id": e["id"], "t0": round(t0, 2), "t1": round(t1, 2) if t1 != -1 else -1,
                   "p": _clean_params(e, it.get("p"))})
    cap = str(mods.get("cap") or "")
    return {"fx": fx, "cap": cap if cap in CAPS else ""}


def _items(item, kinds, dur, extra_ctx=None):
    """Efectos del clip de cierto tipo, con t0/t1 ya resueltos, ordenados por capa."""
    mods = (item or {}).get("mods")
    if not mods:
        return []
    out = []
    for it in sanitize(mods)["fx"]:
        e = REG[it["id"]]
        if not any(e[k] for k in kinds):
            continue
        t0 = min(it["t0"], max(0.0, dur - 0.1))
        t1 = dur if it["t1"] == -1 else min(it["t1"], dur)
        if t1 <= t0:
            t1 = dur
        out.append((e, it["p"], t0, t1))
    out.sort(key=lambda x: x[0]["layer"])
    return out


def _safe(fn, *a):
    try:
        r = fn(*a)
        return [x for x in (r or []) if isinstance(x, str) and x.strip()]
    except Exception as ex:
        print(f"[motor] efecto falló al construirse: {ex}", file=sys.stderr)
        return []


# ---------------------------------------------------------------- enganches para clip.py
def video_filters(item, s, dur, W, H, fps, font="", preview=False):
    ctx = {"dur": float(dur), "W": int(W), "H": int(H), "fps": fps, "font": font, "preview": preview, "item": item, "s": s}
    out = []
    for e, p, t0, t1 in _items(item, ("vf",), dur):
        if e["vf"]:
            out += _safe(e["vf"], p, t0, t1, ctx)
    return out


def audio_filters(item, s, dur):
    ctx = {"dur": float(dur), "item": item, "s": s}
    out = []
    for e, p, t0, t1 in _items(item, ("af",), dur):
        if e["af"]:
            out += _safe(e["af"], p, t0, t1, ctx)
    return out


def has_post(item, dur=60.0):
    return bool(_items(item, ("retime", "graph"), dur))


def _atempo(f):
    f = max(0.25, min(4.0, f))
    parts = []
    while f < 0.5:
        parts.append("atempo=0.5")
        f /= 0.5
    while f > 2.0:
        parts.append("atempo=2.0")
        f /= 2.0
    parts.append(f"atempo={f:.4f}")
    return ",".join(parts)


def build_post_graph(item, dur, W, H, fps):
    """Arma el filter_complex de la pasada extra. Devuelve (grafo, duración_nueva) o None si no hay nada que hacer."""
    ctx = {"dur": float(dur), "W": int(W), "H": int(H), "fps": fps, "item": item}
    parts, cur = [], "v0src"
    parts.append("[0:v]null[v0src]")
    k = 0
    # 1) efectos de «grafo» (zonas, espejo...) sobre la línea de tiempo original
    for e, p, t0, t1 in _items(item, ("graph",), dur):
        tpl = _safe(lambda: [e["graph"](p, t0, t1, ctx)])
        if not tpl:
            continue
        k += 1
        o = f"vg{k}"
        parts.append(tpl[0].replace("{i}", f"[{cur}]").replace("{o}", f"[{o}]").replace("{k}", str(k)))
        cur = o
    # 2) velocidad / congelar / rebobinar (cortan y reordenan el clip)
    rt = []
    for e, p, t0, t1 in _items(item, ("retime",), dur):
        r = _safe(lambda: [json.dumps(e["retime"](p, t0, t1, ctx))])
        if r:
            d = json.loads(r[0])
            if d:
                rt.append((t0, t1, d))
    rt.sort(key=lambda x: x[0])
    new_dur = float(dur)
    if rt:
        segs, pos, last_end = [], 0.0, 0.0
        for t0, t1, d in rt:
            if t0 < last_end - 0.01:      # no se permiten rangos que se pisen
                continue
            if t0 > pos + 0.04:
                segs.append(("play", pos, t0, 1.0))
            if "freeze" in d:
                segs.append(("freeze", t0, t0 + 1.0 / max(fps, 1), num(d["freeze"], 0.2, 4.0, 1.0)))
                pos = t0
                last_end = t0
                continue
            t1 = min(t1, t0 + (8.0 if d.get("reverse") or d.get("bounce") else 600.0), dur)
            if t1 - t0 < 0.15:
                continue
            if d.get("bounce"):
                segs.append(("bounce", t0, t1, 1.0))
            elif d.get("reverse"):
                segs.append(("reverse", t0, t1, 1.0))
            else:
                segs.append(("play", t0, t1, num(d.get("speed"), 0.25, 4.0, 1.0)))
            pos = t1
            last_end = t1
        if pos < dur - 0.04:
            segs.append(("play", pos, dur, 1.0))
        if len(segs) > 24:
            segs = segs[:24]
        vs, as_, labs, new_dur = [], [], [], 0.0
        NS = len(segs)
        # una etiqueta de FFmpeg solo se puede usar una vez: se reparte el video y el audio en NS copias
        vs.append(f"[{cur}]split={NS}" + "".join(f"[vc{j}]" for j in range(NS)))
        as_.append(f"[0:a]asplit={NS}" + "".join(f"[ac{j}]" for j in range(NS)))
        for j, (kind, a, b, x) in enumerate(segs):
            sv, sa = f"sv{j}", f"sa{j}"
            if kind == "play":
                vs.append(f"[vc{j}]trim=start={a:.3f}:end={b:.3f},setpts=(PTS-STARTPTS)/{x:.4f}[{sv}]")
                as_.append(f"[ac{j}]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,{_atempo(x)}[{sa}]")
                new_dur += (b - a) / x
            elif kind == "freeze":
                vs.append(f"[vc{j}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={x:.3f}[{sv}]")
                as_.append(f"[ac{j}]anullsink")
                as_.append(f"anullsrc=r=44100:cl=stereo,atrim=duration={x + (b - a):.3f},asetpts=PTS-STARTPTS[{sa}]")
                new_dur += x + (b - a)
            elif kind == "reverse":
                vs.append(f"[vc{j}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,reverse[{sv}]")
                as_.append(f"[ac{j}]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,areverse[{sa}]")
                new_dur += (b - a)
            else:  # bounce: adelante y de vuelta
                vs.append(f"[vc{j}]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS,split[bf{j}][br{j}];"
                          f"[br{j}]reverse[brr{j}];[bf{j}][brr{j}]concat=n=2:v=1:a=0[{sv}]")
                as_.append(f"[ac{j}]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,asplit[af{j}][ar{j}];"
                           f"[ar{j}]areverse[arr{j}];[af{j}][arr{j}]concat=n=2:v=0:a=1[{sa}]")
                new_dur += 2 * (b - a)
            labs.append(f"[{sv}][{sa}]")
        # el audio no pasó por los efectos de grafo, solo por la velocidad: se une aparte
        parts += vs + as_
        parts.append("".join(labs) + f"concat=n={len(segs)}:v=1:a=1[vfin][afin]")
        cur_v, cur_a = "vfin", "afin"
    else:
        cur_v, cur_a = cur, None
    if k == 0 and not rt:
        return None
    return ";".join(parts), cur_v, cur_a, new_dur


def post_pass(job, sub, out, s, n, item):
    """Pasada extra de FFmpeg para efectos que cambian el tiempo o necesitan varias capas. Devuelve el nombre del archivo."""
    try:
        if not item or not item.get("mods") or not has_post(item, 60.0):
            return out
        c = CLIP
        jd = job["dir"]
        src = jd / out
        meta = c.probe(src)
        dur = float(meta["duration"] or sub.get("dur") or 0) or 10.0
        W, H, fps = meta["width"], meta["height"], meta["fps"] or 30
        built = build_post_graph(item, dur, W, H, fps)
        if not built:
            return out
        graph, cv, ca, new_dur = built
        c.setp(sub, 97, "Aplicando efectos Pro…")
        nm = f"clip_{n}_{uuid.uuid4().hex[:5]}.mp4"
        args = ["-i", out, "-filter_complex", graph, "-map", f"[{cv}]"]
        args += ["-map", f"[{ca}]"] if ca else ["-map", "0:a?"]
        args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(round(fps)),
                 "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", nm]
        c.run_ffmpeg(sub, args, f"mods{n}", total=max(1.0, new_dur))
        (jd / out).unlink(missing_ok=True)
        sub["log"].append("Efectos Pro aplicados (velocidad / zonas).")
        return nm
    except Exception as e:
        if e.__class__.__name__ == "Cancelled":
            raise
        try:
            sub["log"].append("No pude aplicar los efectos Pro de velocidad/zonas: " + str(e)[:140])
        except Exception:
            pass
        return out


# ---------------------------------------------------------------- subtítulos con estilo
def _ass_color(hx):
    hx = hexcol(hx, "ffffff")
    return "&H00" + hx[4:6].upper() + hx[2:4].upper() + hx[0:2].upper()   # RRGGBB -> &H00BBGGRR


def _ass_tag(hx):
    return "{\\c" + _ass_color(hx).replace("&H00", "&H") + "&}"


def caption_ass(style_id, path, cap, W, H, fontname, dur):
    """Genera el .ass de un estilo de subtítulos registrado. Devuelve nº de eventos (0 = no se pudo)."""
    cs = CAPS.get(style_id)
    if not cs:
        return 0
    st = cs["style"]
    cl = CLIP
    ass_clean, ass_ts = cl.ass_clean, cl.ass_ts
    fs = int(min(W, H) * float(st.get("size", 0.085)))
    ol = max(0, int(fs * float(st.get("outline", 0.085))))
    sh = int(st.get("shadow", 2))
    box = bool(st.get("box"))
    yfrac = float(st.get("y", 0.70 if H >= W else 0.84))
    y = int(H * yfrac)
    prim, hi, outc = st.get("color", "ffffff"), st.get("hi", "ffe600"), st.get("outline_color", "000000")
    back = _ass_color(st.get("box_color", "000000")).replace("&H00", "&H3C" if box else "&H64")
    style = (f"Style: Cap,{fontname},{fs},{_ass_color(prim)},{_ass_color(prim)},{_ass_color(outc)},{back},"
             f"{-1 if st.get('bold', True) else 0},0,0,0,100,100,{int(st.get('spacing', 0))},0,{3 if box else 1},"
             f"{max(ol, 6) if box else ol},{sh},5,40,40,0,1")
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
             "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
             "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
             "MarginR, MarginV, Encoding", style, "", "[Events]",
             "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    up = st.get("upper", True)
    per = max(1, int(st.get("words", 3)))
    pos = "\\an5\\pos(%d,%d)" % (W // 2, y)
    glow = ("\\blur%s" % st["blur"]) if st.get("blur") else ""
    anim = st.get("anim", "pop")
    pop = "\\fscx85\\fscy85\\t(0,90,\\fscx100\\fscy100)" if anim == "pop" else (
        "\\fscx60\\fscy60\\t(0,120,\\fscx112\\fscy112)\\t(120,200,\\fscx100\\fscy100)" if anim == "bounce" else "")
    fade = "\\fad(80,40)" if anim == "fade" else ""
    n_ev = 0
    words = [w for w in (cap.get("words") or []) if ass_clean(w.get("word", ""))]
    fx = lambda t: t.upper() if up else t
    if words:
        groups, cur = [], []
        for w in words:
            cur.append({"w": ass_clean(w["word"]), "s": float(w["start"]), "e": float(w["end"])})
            total = sum(len(x["w"]) for x in cur) + len(cur) - 1
            if len(cur) >= per or total >= int(st.get("maxchars", 16)) or re.search(r"[.!?,;:]$", cur[-1]["w"]):
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        for g in groups:
            if st.get("sweep"):      # barrido tipo karaoke: el color se va llenando palabra por palabra
                t0 = g[0]["s"]
                t1 = max(g[-1]["e"] + 0.12, t0 + 0.2)
                if t0 >= dur:
                    continue
                kk = "".join("{\\kf%d}%s " % (max(1, int((x["e"] - x["s"]) * 100)), fx(x["w"])) for x in g).strip()
                text = "{" + pos + glow + pop + fade + "\\1c" + _ass_color(hi).replace("&H00", "&H") + "&\\2c" + _ass_color(prim).replace("&H00", "&H") + "&}" + kk
                lines.append(f"Dialogue: 0,{ass_ts(t0)},{ass_ts(min(t1, dur))},Cap,,0,0,0,,{text}")
                n_ev += 1
                continue
            for j, wd in enumerate(g):
                t0 = wd["s"]
                t1 = g[j + 1]["s"] if j + 1 < len(g) else wd["e"] + 0.12
                t1 = max(t1, t0 + 0.08)
                if t0 >= dur:
                    continue
                if st.get("alone"):  # una sola palabra, grande, en el centro
                    parts = [_ass_tag(hi) + fx(wd["w"])]
                else:
                    parts = [(_ass_tag(hi) if k == j else _ass_tag(prim)) + fx(x["w"]) for k, x in enumerate(g)]
                text = "{" + pos + glow + pop + fade + "}" + " ".join(parts)
                lines.append(f"Dialogue: 0,{ass_ts(t0)},{ass_ts(min(t1, dur))},Cap,,0,0,0,,{text}")
                n_ev += 1
    else:
        for sg in cap.get("segments") or []:
            t = ass_clean(sg.get("text", ""))
            t = fx(t)
            if t and float(sg["start"]) < dur:
                lines.append(f"Dialogue: 0,{ass_ts(float(sg['start']))},{ass_ts(min(float(sg['end']), dur))},Cap,,0,0,0,,"
                             "{" + pos + glow + fade + "}" + t)
                n_ev += 1
    if n_ev:
        Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return n_ev


# ---------------------------------------------------------------- vista previa de un cuadro con los efectos
def preview_frame(job, t, mods, max_w=540):
    """Cuadro del VOD de baja resolución con los filtros de video de `mods` aplicados (para ver el efecto antes de guardar)."""
    c = CLIP
    low = job.get("low")
    if not low:
        return None
    mods = sanitize(mods)
    key = hashlib.md5((json.dumps(mods, sort_keys=True) + f"|{int(t)}").encode()).hexdigest()[:12]
    jd = job["dir"]
    outp = jd / f"mprev_{key}.jpg"
    if outp.exists():
        return outp
    meta = c.probe(jd / low)
    w = min(max_w, meta["width"])
    h = int(round(w * meta["height"] / meta["width"] / 2) * 2)
    item = {"mods": mods}
    chain = [f"scale={w}:{h}"] + video_filters(item, {}, 9999.0, w, h, 30, font=c.find_font() or "", preview=True)
    vf = ",".join(chain)
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", str(int(max(0, t))), "-i", str(jd / low),
                        "-frames:v", "1", "-vf", vf, "-q:v", "4", str(outp)], capture_output=True, text=True, timeout=40)
    if r.returncode or not outp.exists():
        # si un filtro falla, mostramos el cuadro sin efectos en vez de romper el panel
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", str(int(max(0, t))), "-i", str(jd / low),
                            "-frames:v", "1", "-vf", f"scale={w}:{h}", "-q:v", "4", str(outp)], capture_output=True, timeout=40)
        if r.returncode or not outp.exists():
            return None
    old = sorted(jd.glob("mprev_*.jpg"), key=lambda x: x.stat().st_mtime)[:-30]
    for o in old:
        o.unlink(missing_ok=True)
    return outp


# ---------------------------------------------------------------- arranque
def init(clip_module):
    """Se llama una vez desde clip.py: carga los módulos y registra las rutas /api/mods/*."""
    global CLIP
    from flask import Response, abort, jsonify, request, send_file
    CLIP = clip_module
    load_modules()
    app = clip_module.app

    @app.get("/api/mods/catalog")
    def _mods_catalog():
        return jsonify(catalog())

    @app.get("/api/mods/status")
    def _mods_status():
        return jsonify({"modules": STATUS, "effects": len(REG), "captions": len(CAPS), "presets": len(PRESETS)})

    @app.post("/api/mods/reload")
    def _mods_reload():
        for d in (REG, CAPS, PRESETS, GROUPS):
            d.clear()
        load_modules()
        return jsonify({"modules": STATUS, "effects": len(REG)})

    @app.get("/api/mods/preview/<jid>/<int:t>")
    def _mods_preview(jid, t):
        j = clip_module.get_job(jid)
        try:
            mods = json.loads(request.args.get("m", "{}"))
        except Exception:
            mods = {}
        p = preview_frame(j, t, mods)
        if not p:
            abort(404)
        return send_file(p, mimetype="image/jpeg", max_age=3600)

    @app.get("/mods/ui.js")
    def _mods_ui_js():
        p = STATIC_DIR / "mods_ui.js"
        return Response(p.read_text(encoding="utf-8") if p.is_file() else "", mimetype="application/javascript",
                        headers={"Cache-Control": "no-cache"})

    @app.get("/mods/ui.css")
    def _mods_ui_css():
        p = STATIC_DIR / "mods_ui.css"
        return Response(p.read_text(encoding="utf-8") if p.is_file() else "", mimetype="text/css",
                        headers={"Cache-Control": "no-cache"})

    ok = sum(1 for m in STATUS if m["ok"])
    print(f"[motor] {ok}/{len(STATUS)} módulos cargados · {len(REG)} efectos · {len(CAPS)} estilos de subtítulos · {len(PRESETS)} paquetes")
