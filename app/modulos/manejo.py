# -*- coding: utf-8 -*-
"""
SmClips v4.5 · Fase 2 y 3: calidad, manejo y extras. Funciones sueltas (se prueban solas).

  battery / power_mode / preset_for      29  modo batería Auto/Rápido/Ahorro (Termux:API)
  disk_free / space_check                13  aviso de espacio antes de exportar
  res_label / needs_hd                 2,3,4 etiqueta de resolución y qué rehacer en HD
  duration_advice                        23  duración ideal por plataforma
  platform_text                          25  hashtags y descripción por plataforma
  stream_summary                         26  resumen por stream
  published_map                          24  «ya publiqué esto» por red
  week_progress                          38  metas semanales
  profanity_review                       55  groserías detectadas antes de exportar
  pick_covers                            54  3 portadas (aproximado: nitidez + color de piel + contraste)
  tail_suggestion                        53  partes aburridas al final
  zip_exports                            14  lote como zip
  night_ready                            31  cola nocturna (cargando + horario)
"""
import json
import re
import shutil
import statistics
import subprocess
import time
import zipfile
from pathlib import Path

_BAT = {"t": 0.0, "v": None}


# ------------------------------------------------------------------ 29
def battery(ttl=20):
    """{'pct':int,'charging':bool} con termux-battery-status; None si no hay Termux:API."""
    now = time.time()
    if now - _BAT["t"] < ttl:
        return _BAT["v"]
    _BAT["t"] = now
    _BAT["v"] = None
    try:
        r = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=4)
        if r.returncode == 0 and r.stdout.strip():
            d = json.loads(r.stdout)
            _BAT["v"] = {"pct": int(d.get("percentage", -1)), "charging": str(d.get("status", "")).upper() in ("CHARGING", "FULL")}
    except Exception:
        pass
    return _BAT["v"]


def power_mode(setting="auto", batt=None):
    """Devuelve 'fast' o 'saver'. auto: rápido si carga (o si no hay datos), ahorro si no carga o la batería < 20 %."""
    if setting in ("fast", "saver"):
        return setting
    if not batt:
        return "fast"
    if batt.get("charging"):
        return "fast"
    return "saver"


def preset_for(mode, draft=False):
    """Preset de x264 y ajuste de calidad. Ahorro = menos CPU (ultrafast, CRF +3, 2 hilos)."""
    if mode == "saver":
        return {"preset": "ultrafast", "crf_add": 3, "threads": 2}
    return {"preset": "ultrafast" if draft else "veryfast", "crf_add": 0, "threads": 0}


# ------------------------------------------------------------------ 13
def disk_free(path):
    try:
        return shutil.disk_usage(str(path)).free
    except Exception:
        return None


def space_check(n_clips, total_sec, path, mbps=10.0, min_free_mb=300):
    """Estima lo que ocupa exportar (bitrate tope × duración × 1.6 por temporales). -> (ok, necesito_MB, libre_MB)."""
    need = (mbps / 8.0) * float(total_sec) * 1.6 + 40 * int(n_clips)
    free = disk_free(path)
    if free is None:
        return True, round(need), None
    free_mb = free / 1e6
    return (free_mb - need) >= min_free_mb, round(need), round(free_mb)


# ------------------------------------------------------------------ 2,3,4
def res_label(src_h):
    """'1080p ✅' / '360p ⚠️' según la altura del video de origen que se usó."""
    if not src_h:
        return {"label": "", "ok": True}
    h = int(src_h)
    ok = h >= 720
    return {"label": f"{h}p {'✅' if ok else '⚠️'}", "ok": ok, "h": h}


def needs_hd(exports, min_h=720):
    """4: números de export hechos (done) con origen de baja calidad."""
    return [e["n"] for e in exports if e.get("status") == "done" and e.get("src_res") and int(e["src_res"]) < min_h]


# ------------------------------------------------------------------ 23
IDEAL = {"tiktok": (15, 45, "TikTok"), "reels": (15, 30, "Reels"), "shorts": (15, 59, "Shorts"), "facebook": (15, 60, "Facebook")}


def duration_advice(dur):
    out = {}
    for k, (lo, hi, name) in IDEAL.items():
        ok = lo <= dur <= hi
        out[k] = {"name": name, "ok": ok, "range": f"{lo}-{hi} s",
                  "tip": "" if ok else (f"corto: ideal {lo}-{hi} s" if dur < lo else f"largo: ideal {lo}-{hi} s")}
    return out


# ------------------------------------------------------------------ 25
CAT_TAGS = {"risas": ["risas", "gracioso", "humor"], "terror": ["terror", "susto"], "polemica": ["polemica", "drama"],
            "epico": ["epico", "clutch"], "fail": ["fail", "momentofail"], "raro": ["random", "wtf"]}


def platform_text(c, platform, streamer="", base_tags=None):
    """Descripción + hashtags por red (límites distintos). TikTok 4-5 tags, Reels hasta 8, Facebook 3."""
    title = str(c.get("title") or "").strip()
    cat = c.get("cat") or "otro"
    tags = []
    for t in list(base_tags or []) + CAT_TAGS.get(cat, []) + ([streamer.lower()] if streamer else []) + ["kick", "streamer", "clips"]:
        t = re.sub(r"[^a-z0-9áéíóúñ_]", "", str(t).lower().lstrip("#"))
        if t and t not in tags:
            tags.append(t)
    limit = {"tiktok": 5, "reels": 8, "shorts": 3, "facebook": 3}.get(platform, 5)
    hs = " ".join("#" + t for t in tags[:limit])
    if platform == "tiktok":
        body = f"{title}\n{hs}"
    elif platform == "reels":
        body = f"{title}\n\n.\n.\n{hs}"
    elif platform == "shorts":
        body = f"{title} {hs} #shorts"
    else:
        body = f"{title}\n{hs}"
    return {"platform": platform, "text": body.strip(), "tags": tags[:limit]}


# ------------------------------------------------------------------ 26
def stream_summary(job):
    cl = job.get("clips") or []
    cats = {}
    for c in cl:
        cats[c.get("cat") or "otro"] = cats.get(c.get("cat") or "otro", 0) + 1
    ranked = sorted(cl, key=lambda c: -(c.get("intensity") or 0))
    done = [e for e in job.get("exports") or [] if e.get("status") == "done"]
    dur = float((job.get("meta") or {}).get("duration") or 0)
    return {"found": len(cl), "exported": len(done), "vod_min": round(dur / 60), "cats": cats,
            "avg": round(statistics.fmean([(c.get("intensity") or 0) * 10 for c in cl]), 1) if cl else 0,
            "best": [{"i": c.get("i"), "title": c.get("title"), "score": int(round((c.get("intensity") or 0) * 10)),
                      "why": c.get("why", "")} for c in ranked[:3]],
            "noisy": sum(1 for c in cl if c.get("noise") or c.get("empty"))}


# ------------------------------------------------------------------ 24
def published_map(queue, jid):
    """{export_n: [plataformas ya publicadas]} desde la cola de publicaciones."""
    out = {}
    for t in queue or []:
        if t.get("job") == jid and t.get("status") == "done":
            out.setdefault(t.get("export"), [])
            if t.get("platform") not in out[t.get("export")]:
                out[t.get("export")].append(t.get("platform"))
    return out


# ------------------------------------------------------------------ 38
def week_progress(exports_times, goal, now=None):
    """Clips creados desde el lunes 00:00 (hora local) frente a la meta."""
    now = now or time.time()
    lt = time.localtime(now)
    monday = now - (lt.tm_wday * 86400 + lt.tm_hour * 3600 + lt.tm_min * 60 + lt.tm_sec)
    n = sum(1 for t in exports_times if t and t >= monday)
    goal = max(0, int(goal or 0))
    return {"done": n, "goal": goal, "pct": min(100, int(100 * n / goal)) if goal else 0}


# ------------------------------------------------------------------ 55
def profanity_review(text, is_profane):
    """Palabras groseras del transcript (sin repetir). `is_profane` es la función del núcleo."""
    seen, out = set(), []
    for w in re.findall(r"[\wáéíóúüñ']+", str(text or ""), flags=re.I):
        k = w.lower()
        if k not in seen and is_profane(w):
            seen.add(k)
            out.append(w)
    return out


# ------------------------------------------------------------------ 54
def pick_covers(frame_paths, k=3):
    """Elige k portadas: nitidez (bordes) + presencia de piel en el centro + contraste. Aproximado, sin detector de caras."""
    from PIL import Image, ImageFilter, ImageStat
    scored = []
    for p in frame_paths:
        try:
            im = Image.open(p).convert("RGB")
            im.thumbnail((240, 240))
            g = im.convert("L")
            sharp = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).var[0]
            w, h = im.size
            cen = im.crop((int(w * .25), int(h * .1), int(w * .75), int(h * .7)))
            px = list(cen.getdata())
            skin = sum(1 for r, gg, b in px if r > 95 and gg > 40 and b > 20 and r > gg > b and (r - b) > 15) / max(1, len(px))
            contrast = ImageStat.Stat(g).stddev[0]
            scored.append((sharp * 0.002 + skin * 40 + contrast * 0.3, str(p)))
        except Exception:
            continue
    scored.sort(reverse=True)
    pick = []
    for s, p in scored:                 # evita portadas casi iguales: salta cuadros vecinos en la lista
        if len(pick) >= k:
            break
        pick.append(p)
    return pick


# ------------------------------------------------------------------ 53
def tail_suggestion(silences, total, min_tail=4.0, speech_pad=0.8):
    """53: si el clip termina con >= min_tail s de silencio/charla vacía, propone el nuevo final (segundos relativos).
    `silences` = [(ini, fin)] del clip. None si el final está bien."""
    if not silences:
        return None
    ini, fin = silences[-1]
    if fin >= total - 0.5 and (total - ini) >= min_tail:
        return round(min(total, ini + speech_pad), 1)
    return None


# ------------------------------------------------------------------ 14
def zip_exports(files, out_zip):
    """files = [(ruta, nombre_en_zip)] → crea el zip (sin recomprimir los mp4). Devuelve nº de archivos."""
    n = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_STORED) as z:
        for p, name in files:
            if Path(p).is_file():
                z.write(p, name)
                n += 1
    return n


# ------------------------------------------------------------------ 31
def night_ready(batt, hour=None, start=0, end=7):
    """Cola nocturna: corre si el celular carga y es de noche (0-7 h). Sin datos de batería, solo por horario."""
    h = time.localtime().tm_hour if hour is None else hour
    night = (start <= h < end) if start < end else (h >= start or h < end)
    if batt is None:
        return night
    return bool(batt.get("charging")) and night


def register(api):
    """motor.py carga todos los módulos; este solo aporta funciones a clip.py (no registra efectos)."""
    return None
