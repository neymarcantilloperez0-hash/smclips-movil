# -*- coding: utf-8 -*-
"""
SmClips v4.5 · Fase 1 «Clips con sentido».
Funciones puras (sin Flask ni red) para que se puedan probar solas.

  fuse_peaks      66  une picos vecinos (<20 s) en un solo clip
  remate          59  el clip termina 1-2 s después del pico (sin cortar la frase)
  noise_flags     60  ruido falso: sin voz clara, alertas, donaciones, lectura de TTS
  min_content     61  rechaza clips vacíos (salvo chat explotando)
  story_score     62  planteamiento / tensión / desenlace a partir de la curva de volumen
  needs_context   58  el clip abre con «eso», «mira», «¿viste?»…
  doubtful        57  solo los clips dudosos pasan por la revisión de IA (gasta menos cuota)
  vote_bias       63  aprende de ✓ y 🚫 (por categoría, streamer y características)
  snap_word       68  ajuste fino: llevar inicio/final a una palabra de la transcripción
  reasons_text    64  razón corta de por qué se eligió (se suma a why_text)
"""
import math
import re
import statistics

# ------------------------------------------------------------------ textos
ALERT_KEYS = (
    "ha seguido", "te ha seguido", "nuevo seguidor", "new follower", "just followed", "acaba de seguir",
    "suscribió", "suscribio", "se suscribió", "subscribed", "resubscribed", "gifted", "regaló", "regalo una sub",
    "ha donado", "donó", "dono ", "donation", "tip of", "cheered", "bits", "raid", "está haciendo raid", "host",
    "alerta", "alert", "tts", "text to speech", "elevenlabs", "puntos del canal", "channel points", "redeemed",
)
OPENERS = ("eso", "esto", "mira", "mirá", "miren", "viste", "¿viste", "¿ves", "ves", "oye", "oigan", "ahí", "ahi",
           "aquí", "aqui", "allá", "ese", "esa", "esos", "esas", "lo vieron", "¿lo viste", "ya viste", "y entonces",
           "entonces", "pero", "porque", "por eso", "o sea", "tipo", "como te decía", "como decía")


def _norm(t):
    return re.sub(r"\s+", " ", str(t or "").lower()).strip()


def needs_context(text):
    """58: True si el clip abre con una palabra que depende de lo anterior."""
    t = _norm(text)
    if not t:
        return False
    t = t.lstrip("¿¡«\"'… ")
    first = t.split(" ")[0].strip(",.!?:;")
    if first in {o.strip("¿¡") for o in OPENERS}:
        return True
    return any(t.startswith(o.lstrip("¿¡")) for o in ("como te decía", "por eso", "o sea", "y entonces", "lo vieron"))


# ------------------------------------------------------------------ 60 + 61
def noise_flags(c, voice_floor=-46.0):
    """60: devuelve lista de motivos por los que el clip parece ruido falso (vacía = limpio)."""
    out = []
    tr = _norm(c.get("transcript"))
    words = c.get("words")
    has_tr = words is not None or bool(tr)
    if words is None:
        words = len(re.findall(r"\w+", tr))
    vdb = c.get("voice_db")
    # sin transcripción solo juzgo por el nivel de voz (más estricto); con transcripción también cuento palabras
    if vdb is not None and ((has_tr and vdb < voice_floor and words < 8) or (not has_tr and vdb < voice_floor - 6)):
        out.append("sin voz clara (solo ruido del juego)")
    hits = sum(1 for k in ALERT_KEYS if k in tr)
    if hits >= 2 or (hits >= 1 and len(tr) < 140):
        out.append("alerta o donación leída por el bot")
    if re.search(r"(\b\w+\b)(?:\s+\1\b){4,}", tr):
        out.append("texto repetido (posible alucinación de la transcripción)")
    return out


def min_content(c, min_words=6, chat_ok=7.0):
    """61: True si el clip tiene contenido suficiente. Un clip casi mudo solo vale si el chat está explotando."""
    words = c.get("words")
    if words is None:
        words = len(re.findall(r"\w+", str(c.get("transcript") or "")))
    if words >= min_words:
        return True
    return float(c.get("chat") or 0.0) >= chat_ok


# ------------------------------------------------------------------ 66
def fuse_peaks(clips, gap=20.0, max_len=150.0):
    """66: une candidatos cuyos picos están a menos de `gap` s. Devuelve (lista nueva, cuántos se unieron)."""
    cs = sorted((dict(c) for c in clips), key=lambda c: c.get("t_peak", c.get("start", 0)))
    out, fused = [], 0
    for c in cs:
        if out:
            p = out[-1]
            close = (c["t_peak"] - p["t_peak"]) < gap or c["start"] <= p["end"]
            span = max(p["end"], c["end"]) - min(p["start"], c["start"])
            if close and span <= max_len:
                best = c if c.get("intensity", 0) > p.get("intensity", 0) else p
                p["start"] = round(min(p["start"], c["start"]), 1)
                p["end"] = round(max(p["end"], c["end"]), 1)
                for k in ("intensity", "audio", "voice", "chat", "visual", "kw"):
                    if k in p or k in c:
                        p[k] = max(p.get(k) or 0, c.get(k) or 0)
                p["t_peak"], p["cat"] = best["t_peak"], best.get("cat", p.get("cat"))
                if c.get("transcript") and c["transcript"] not in (p.get("transcript") or ""):
                    p["transcript"] = ((p.get("transcript") or "") + " " + c["transcript"]).strip()[:1500]
                    p["words"] = (p.get("words") or 0) + (c.get("words") or 0)
                p["fused"] = p.get("fused", 1) + c.get("fused", 1)
                fused += 1
                continue
        out.append(c)
    return out, fused


# ------------------------------------------------------------------ 59
def remate(c, total, lo=1.0, hi=2.0, segs=None):
    """59: el final queda entre `lo` y `hi` s después del pico; si una frase termina justo después, cierra en ella.
    `segs` = [(ini, fin)] en tiempo absoluto. Cambia c["end"] y devuelve el nuevo final."""
    pk = c.get("t_peak")
    if pk is None:
        return c.get("end")
    end = float(c["end"])
    target_lo, target_hi = pk + lo, pk + hi
    phrase_end = None
    for a, b in (segs or []):
        if a <= pk + 0.4 and b >= pk - 0.4:       # frase donde cae el pico
            phrase_end = b
            break
    if phrase_end is not None and phrase_end <= target_hi + 1.5:
        new_end = max(target_lo, phrase_end + 0.35)
    else:
        new_end = target_hi
    new_end = min(float(total), max(new_end, c["start"] + 5.0))
    if new_end < end - 0.2:           # solo recorta (nunca alarga un clip que ya termina pronto)
        c["end"] = round(new_end, 1)
        c["remate"] = True
    return c["end"]


# ------------------------------------------------------------------ 62
def story_score(series, a0, step, start, end, t_peak):
    """62: 0-10 según 3 partes: planteamiento (calma/charla antes), tensión (sube antes del pico) y desenlace (baja después).
    `series` = dB cada `step` s desde a0."""
    if not series:
        return {"setup": 0.0, "tension": 0.0, "payoff": 0.0, "story": 0.0}
    def at(t):
        i = int(round((t - a0) / step))
        return series[max(0, min(len(series) - 1, i))]
    def avg(t0, t1):
        i0, i1 = int((t0 - a0) / step), int((t1 - a0) / step)
        seg = series[max(0, i0):max(1, min(len(series), i1 + 1))]
        return statistics.fmean(seg) if seg else at(t0)
    pre_long = avg(max(start, t_peak - 12), max(start, t_peak - 5))     # planteamiento
    pre_short = avg(max(start, t_peak - 4), t_peak - 0.5)               # tensión
    peak = max(at(t_peak + d * step) for d in range(-3, 4))
    post = avg(t_peak + 1.5, min(end, t_peak + 6))                      # desenlace
    clip = lambda v: max(0.0, min(10.0, v))
    has_setup = (t_peak - start) >= 4
    setup = clip(10 - abs(pre_long - peak + 14) / 2.0) if has_setup else 2.0   # calma moderada antes
    tension = clip((pre_short - pre_long) * 1.2 + 4)
    payoff = clip((peak - pre_long) * 0.6)
    resol = clip((peak - post) * 0.8 + 2) if (end - t_peak) >= 2 else 3.0
    story = round(0.2 * setup + 0.3 * tension + 0.3 * payoff + 0.2 * resol, 1)
    return {"setup": round(setup, 1), "tension": round(tension, 1), "payoff": round(payoff, 1),
            "resolution": round(resol, 1), "story": story}


# ------------------------------------------------------------------ 57
def doubtful(c, lo=4.0, hi=7.5):
    """57: solo los clips dudosos van a la revisión de IA: nota media, o abre sin contexto, o sin transcripción clara."""
    if c.get("deep_score") is not None and c["deep_score"] >= hi and (c.get("standalone") or 0) >= 7:
        return False
    if c.get("deep_score") is not None and c["deep_score"] < lo:
        return False            # descartado de antemano: no gastar cuota
    if needs_context(c.get("transcript")):
        return True
    sa = c.get("standalone")
    if sa is not None and 3.0 <= sa <= 6.5:
        return True
    sc = c.get("intensity", c.get("audio", 5))
    return lo <= sc <= hi


# ------------------------------------------------------------------ 63
def _feat(c):
    return {
        "cat": c.get("cat") or "otro",
        "streamer": str(c.get("streamer") or "").lower(),
        "voice": float(c.get("voice") or 0), "chat": float(c.get("chat") or 0),
        "words": min(60, int(c.get("words") or 0)), "dur": float((c.get("end") or 0) - (c.get("start") or 0)),
        "story": float(c.get("story") or 0),
    }


def vote_bias(c, votes, k=0.9):
    """63: ajuste de nota (-k..+k) según tus ✓ y 🚫 pasados, ponderando por parecido (categoría, streamer, voz, chat, palabras)."""
    if not votes:
        return 0.0
    f = _feat(c)
    num = den = 0.0
    for v in votes[-400:]:
        g = v.get("f") or {}
        sim = 0.0
        sim += 1.0 if g.get("cat") == f["cat"] else 0.0
        sim += 1.0 if (g.get("streamer") and g.get("streamer") == f["streamer"]) else 0.0
        sim += max(0.0, 1 - abs(g.get("voice", 0) - f["voice"]) / 6)
        sim += max(0.0, 1 - abs(g.get("chat", 0) - f["chat"]) / 6)
        sim += max(0.0, 1 - abs(g.get("words", 0) - f["words"]) / 30)
        sim += max(0.0, 1 - abs(g.get("story", 0) - f["story"]) / 6) * 0.5
        sim /= 5.5
        w = sim ** 2
        num += w * (1.0 if v.get("good") else -1.0)
        den += w
    return round(k * num / (den + 3.0), 2)


def make_vote(c, good, reason="", streamer=""):
    d = dict(c)
    d.setdefault("streamer", streamer)
    return {"good": bool(good), "reason": str(reason or "")[:60], "f": _feat(d)}


BAD_REASONS = ("sin_contexto", "cortado", "ruido", "aburrido", "donacion", "mala_calidad", "repetido", "otro")


# ------------------------------------------------------------------ 68
def snap_word(words, t, edge="start"):
    """68: `words` = [{'w','s','e'}] relativos al clip; lleva el tiempo t al inicio (edge start) o final (edge end) de la palabra tocada."""
    if not words:
        return t
    best = min(words, key=lambda w: abs(((w["s"] + w["e"]) / 2) - t))
    return round(best["s"] - 0.08, 2) if edge == "start" else round(best["e"] + 0.15, 2)


# ------------------------------------------------------------------ 64
def reasons_text(c):
    r = []
    st = c.get("story_parts") or {}
    if st.get("story", 0) >= 6:
        r.append("tiene planteamiento, tensión y desenlace")
    if c.get("fused", 1) > 1:
        r.append(f"junté {c['fused']} picos seguidos en un solo clip")
    if c.get("remate"):
        r.append("termina justo después del remate")
    if c.get("ctx_added"):
        r.append("le añadí contexto porque empezaba con «eso/mira»")
    if c.get("bias"):
        r.append("sube por lo que marcaste ✓" if c["bias"] > 0 else "baja por lo que marcaste 🚫")
    return ". ".join(x[0].upper() + x[1:] for x in r)


# ------------------------------------------------------------------ pasada completa
def apply_all(clips, total, series=None, a0=0.0, step=0.5, votes=None, streamer="", fuse=True, do_remate=True,
              gap=20.0, log=None):
    """Aplica 66, 60, 61, 62, 63, 59 sobre la lista de candidatos (ya con intensity). Devuelve la lista final."""
    say = log or (lambda m: None)
    if fuse:
        clips, n = fuse_peaks(clips, gap=gap)
        if n:
            say(f"Junté {n} picos vecinos (<{int(gap)} s) en clips únicos.")
    drop_noise = drop_empty = 0
    for c in clips:
        c["streamer"] = streamer
        fl = noise_flags(c)
        if fl:
            c["noise"] = fl
            c["intensity"] = round(max(0.0, c.get("intensity", 0) - 2.5), 2)
            drop_noise += 1
        if (c.get("words") is not None or c.get("transcript")) and not min_content(c):     # sin transcripción no se puede juzgar
            c["empty"] = True
            c["intensity"] = round(max(0.0, c.get("intensity", 0) - 3.0), 2)
            drop_empty += 1
        if series:
            c["story_parts"] = story_score(series, a0, step, c["start"], c["end"], c.get("t_peak", c["start"]))
            c["story"] = c["story_parts"]["story"]
            c["intensity"] = round(max(0.0, min(10.0, c.get("intensity", 0) + (c["story"] - 5.0) * 0.12)), 2)
        if votes:
            c["bias"] = vote_bias(c, votes)
            c["intensity"] = round(max(0.0, min(10.0, c.get("intensity", 0) + c["bias"])), 2)
        if needs_context(c.get("transcript")):
            c["needs_ctx"] = True
        if do_remate:
            remate(c, total, segs=[(c["start"] + a, c["start"] + b) for a, b in (c.get("segs") or [])])
    if drop_noise or drop_empty:
        say(f"Filtro de ruido: {drop_noise} con ruido falso y {drop_empty} casi vacíos bajaron de nota.")
    return clips


def register(api):
    """motor.py carga todos los módulos; este solo aporta funciones a clip.py (no registra efectos)."""
    return None
