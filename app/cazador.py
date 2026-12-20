# -*- coding: utf-8 -*-
"""Cazador de clips (v4.22).

  * Buscar clips por palabra en un directo ya procesado: «westcol», «silla gamer»… → clips con ese contexto.
  * Puntuación viral 0-100 con la razón (heurística gratis + IA opcional).
  * Títulos con contexto: varias opciones por clip (IA) o locales (sin IA).
  * Zoom dinámico (punch-in en los picos de energía) y quitar silencios por clip: filtros que usa render_clip.
  * ZIP con los clips listos + publicar.txt (título, descripción, hashtags, nota viral).

Todo vive aquí; clip.py solo llama a init(app, clip_module) y a dyn_zoom_vf() desde render_clip.
"""
import difflib
import json
import re
import subprocess
import sys
import threading
import unicodedata
import zipfile
from pathlib import Path

from flask import jsonify, request, send_file

C = None                      # módulo clip (lo pone init)
_TR = {}                      # jid -> estado de «transcribir ahora»


# ---------------------------------------------------------------- texto
def _na(t):
    """minúsculas, sin tildes ni signos."""
    t = unicodedata.normalize("NFD", str(t or "").lower())
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip()


def parse_terms(q):
    """«westcol, silla gamer oh otra» -> [['westcol'], ['silla','gamer'], ['otra']]"""
    parts = re.split(r"[,;\n|]+|\s+(?:o|oh|or|y/o)\s+|\s+/\s+", str(q or ""), flags=re.I)
    out, seen = [], set()
    for p in parts:
        toks = _na(p).split()
        if not toks:
            continue
        key = " ".join(toks)
        if key in seen:
            continue
        seen.add(key)
        out.append(toks)
        if len(out) >= 8:
            break
    return out


def _pat(toks):
    comp = "".join(toks)
    body = r"\s*".join(re.escape(t) for t in toks)
    if len(toks) == 1 and len(comp) < 5:
        return re.compile(r"(?<![a-z0-9])" + body + r"(?![a-z0-9])")
    return re.compile(r"(?<![a-z0-9])" + body)


def _match(toks, pat, nt):
    """True si el término aparece en el texto normalizado (exacto, pegado/separado o parecido por errores de la transcripción)."""
    if pat.search(nt):
        return True
    comp = "".join(toks)
    if len(toks) == 1 and len(comp) >= 5:
        for w in nt.split():
            if abs(len(w) - len(comp)) <= 2 and difflib.SequenceMatcher(None, comp, w).ratio() >= 0.84:
                return True
    elif len(toks) >= 2 and len(comp) >= 7:          # frase: compara contra ventanas de las mismas palabras
        ws = nt.split()
        k = len(toks)
        for i in range(0, max(0, len(ws) - k + 1)):
            cand = "".join(ws[i:i + k])
            if abs(len(cand) - len(comp)) <= 2 and difflib.SequenceMatcher(None, comp, cand).ratio() >= 0.86:
                return True
    return False


def find_hits(segs, terms):
    """segs: [[t0,t1,texto]...] -> lista de {t0,t1,k,text}. También busca entre dos segmentos seguidos."""
    pats = [_pat(t) for t in terms]
    hits = []
    norm = [_na(s[2]) for s in segs]
    for i, s in enumerate(segs):
        nt = norm[i]
        pair = None
        for k, toks in enumerate(terms):
            if _match(toks, pats[k], nt):
                hits.append({"t0": float(s[0]), "t1": float(s[1]), "k": k, "text": str(s[2]).strip()})
                continue
            if i + 1 < len(segs) and len(toks) >= 2:
                if pair is None:
                    pair = nt + " " + norm[i + 1]
                if _match(toks, pats[k], pair) and not _match(toks, pats[k], norm[i + 1]):
                    hits.append({"t0": float(s[0]), "t1": float(segs[i + 1][1]), "k": k,
                                 "text": (str(s[2]) + " " + str(segs[i + 1][2])).strip()})
    return hits


def make_windows(hits, segs, total, min_len=25.0, max_len=90.0, lead=10.0, tail=14.0, gap=35.0):
    """Une los aciertos cercanos en ventanas de clip, ajustadas a los límites de las frases."""
    if not hits:
        return []
    hits = sorted(hits, key=lambda h: h["t0"])
    span_max = max(8.0, max_len - lead - tail)
    groups, cur = [], [hits[0]]
    for h in hits[1:]:
        if h["t0"] - cur[-1]["t1"] <= gap and h["t1"] - cur[0]["t0"] <= span_max:
            cur.append(h)
        else:
            groups.append(cur)
            cur = [h]
    groups.append(cur)
    starts = [float(s[0]) for s in segs]
    ends = [float(s[1]) for s in segs]
    out = []
    for g in groups:
        s0 = max(0.0, g[0]["t0"] - lead)
        e0 = min(total, g[-1]["t1"] + tail)
        if e0 - s0 < min_len:
            need = min_len - (e0 - s0)
            s0 = max(0.0, s0 - need * 0.4)
            e0 = min(total, e0 + need * 0.6)
            if e0 - s0 < min_len:
                s0 = max(0.0, e0 - min_len)
        # ajusta a frases: empieza donde empieza la frase y termina donde termina
        cand = [t for t in starts if s0 - 6 <= t <= s0 + 0.01]
        if cand:
            s0 = max(cand)
        cand = [t for t in ends if e0 - 0.01 <= t <= e0 + 6]
        if cand:
            e0 = min(cand)
        if e0 - s0 > max_len + 6:
            e0 = s0 + max_len
        out.append({"start": round(s0, 2), "end": round(min(e0, total), 2), "hits": g})
    return out


# ---------------------------------------------------------------- energía / transcripción del clip
def _energy(job):
    jd = job["dir"]
    try:
        rms = C.read_series(jd / "rms.txt")
        vrms = C.read_series(jd / "voice.txt")
        return C.energy_series(rms, vrms)
    except Exception:
        return []


def _a0(job):
    try:
        return float(json.loads((job["dir"] / "fulltr.json").read_text(encoding="utf-8")).get("a0") or 0.0)
    except Exception:
        return 0.0


def _text_between(segs, a, b):
    return " ".join(str(s[2]).strip() for s in segs if s[1] > a and s[0] < b).strip()


def _words(text):
    return len([w for w in re.split(r"\s+", str(text or "").strip()) if w])


# ---------------------------------------------------------------- puntuación viral
def viral_heur(job, c, segs, energy, a0, rel=None):
    """0-100 + partes + razón en español, sin IA. `rel` = relevancia 0..1 de una búsqueda."""
    a, b = float(c["start"]), float(c["end"])
    dur = max(1.0, b - a)
    txt = c.get("transcript") or _text_between(segs, a, b)
    P = {}
    peak = C.energy_at(energy, a, b, a0) if energy else float(c.get("intensity") or 0)
    P["energia"] = max(0.0, min(1.0, peak / 8.0))
    first = _text_between(segs, a, a + 3.5)
    wf = _words(first)
    fe = C.energy_at(energy, a, a + 4, a0) if energy else 0.0
    P["gancho"] = max(0.0, min(1.0, 0.65 * min(1.0, wf / 7.0) + 0.35 * min(1.0, fe / 5.0)))
    wps = _words(txt) / dur
    P["ritmo"] = 1.0 if 2.0 <= wps <= 3.8 else max(0.1, min(1.0, wps / 2.0 if wps < 2.0 else 1.0 - (wps - 3.8) / 3.0))
    cat, bonus = C.keyword_scan(txt)
    ex = txt.count("!") + txt.count("¡")
    P["emocion"] = max(0.0, min(1.0, bonus / 1.5 + min(0.3, ex * 0.05)))
    ch = c.get("chat")
    try:
        chv = float(ch if not isinstance(ch, dict) else (ch.get("score") or ch.get("n") or 0))
    except Exception:
        chv = 0.0
    P["chat"] = max(0.0, min(1.0, chv / 3.0)) if chv else 0.0
    if 15 <= dur <= 45:
        P["duracion"] = 1.0
    elif dur < 15:
        P["duracion"] = 0.45
    elif dur <= 60:
        P["duracion"] = 0.8
    elif dur <= 90:
        P["duracion"] = 0.55
    else:
        P["duracion"] = 0.3
    comp = 1.0
    try:
        if first and C.starts_mid_thought(first):
            comp -= 0.3
    except Exception:
        pass
    if c.get("needs_ctx"):
        comp -= 0.2
    if c.get("noise") or c.get("empty"):
        comp -= 0.4
    P["completo"] = max(0.0, comp)
    W = {"energia": .24, "gancho": .18, "ritmo": .10, "emocion": .16, "chat": .08, "duracion": .10, "completo": .14}
    if not P["chat"]:
        W.pop("chat")
    if rel is not None:
        P["relevancia"] = max(0.0, min(1.0, rel))
        W["relevancia"] = .30
    sc = 100.0 * sum(P[k] * w for k, w in W.items()) / sum(W.values())
    base = c.get("intensity")
    if base is not None and rel is None:
        sc = 0.65 * sc + 0.35 * min(10.0, float(base)) * 10.0
    sc = int(round(max(1.0, min(99.0, sc))))
    return {"score": sc, "parts": {k: round(v, 2) for k, v in P.items()}, "reason": _reason(P, dur, peak, rel), "ai": False}


def _reason(P, dur, peak, rel):
    good, weak = [], []
    if rel is not None and rel >= 0.6:
        good.append("habla justo de lo que buscaste")
    if P.get("energia", 0) >= 0.6:
        good.append(f"pico de energía fuerte ({peak:.0f}/10)")
    elif P.get("energia", 0) < 0.3:
        weak.append("poca energía en el audio")
    if P.get("gancho", 0) >= 0.6:
        good.append("arranca hablando desde el primer segundo")
    elif P.get("gancho", 0) < 0.3:
        weak.append("empieza lento (el inicio no engancha)")
    if P.get("emocion", 0) >= 0.5:
        good.append("hay risas/gritos o palabras de emoción")
    if P.get("ritmo", 0) >= 0.8:
        good.append("buen ritmo al hablar")
    if P.get("chat", 0) >= 0.5:
        good.append("el chat reaccionó fuerte")
    if P.get("duracion", 0) >= 0.9:
        good.append(f"dura {dur:.0f} s: duración ideal")
    elif P.get("duracion", 0) <= 0.55:
        weak.append(f"dura {dur:.0f} s: se ve {'largo' if dur > 60 else 'corto'} para Shorts/TikTok")
    if P.get("completo", 1) < 0.8:
        weak.append("puede empezar a mitad de una idea")
    txt = ("Sube por: " + ", ".join(good[:3]) + ".") if good else "Un clip normal, sin un punto fuerte claro."
    if weak:
        txt += " Le baja: " + weak[0] + "."
    return txt


def _llm_ok():
    try:
        return bool(C.has_llm())
    except Exception:
        return False


def ai_viral(job, clips, segs, query=""):
    """La IA lee el texto de cada clip y da nota + razón + gancho. Devuelve {i: {score, reason, hook}}."""
    out = {}
    for k in range(0, len(clips), 10):
        part = clips[k:k + 10]
        info = {"clips": [{"i": c["i"], "duracion_s": round(c["end"] - c["start"], 1),
                           "primeros_segundos": _text_between(segs, c["start"], c["start"] + 4)[:200],
                           "texto": (c.get("transcript") or _text_between(segs, c["start"], c["end"]))[:800],
                           "categoria": c.get("cat", "")} for c in part]}
        if query:
            info["busqueda_del_usuario"] = query
        sysm = ("Eres editor jefe de clips virales de streamers (TikTok, Reels, Shorts). Puntúa cada clip de 0 a 100 por su "
                "potencial viral: gancho en los primeros 3 s, emoción/humor/sorpresa, claridad sin contexto previo, final con remate. "
                "Sé exigente: 80+ solo si de verdad es excelente. Responde SOLO con un JSON: "
                "[{\"i\":int,\"score\":int,\"reason\":\"1 frase en español, concreta, citando QUÉ pasa\",\"hook\":\"gancho de 2-6 palabras\"}]")
        try:
            raw = C.call_ai(sysm, [{"type": "text", "text": json.dumps(info, ensure_ascii=False)}], 1500, 90)
            arr = C.extract_json(raw, "[") or []
            for r in arr:
                try:
                    out[int(r["i"])] = {"score": int(max(0, min(100, float(r["score"])))), "reason": str(r.get("reason", ""))[:220],
                                        "hook": str(r.get("hook", ""))[:60]}
                except Exception:
                    continue
        except Exception as e:
            job["log"].append(f"Puntuación viral con IA falló: {str(e)[:100]}")
            break
    return out


def score_clips(job, ids=None, use_ai=False, query=""):
    segs = C.load_fulltr(job)
    energy = _energy(job)
    a0 = _a0(job)
    clips = [c for c in job["clips"] if ids is None or c.get("i") in ids]
    for c in clips:
        rel = (c.get("search") or {}).get("rel")
        c["vx"] = viral_heur(job, c, segs, energy, a0, rel)
    if use_ai and _llm_ok() and clips:
        res = ai_viral(job, clips, segs, query)
        for c in clips:
            r = res.get(c["i"])
            if r:
                v = c["vx"]
                v["heur"] = v["score"]
                v["score"] = int(round(0.5 * v["score"] + 0.5 * r["score"]))
                if r["reason"]:
                    v["reason"] = r["reason"]
                if r.get("hook"):
                    v["hook"] = r["hook"]
                v["ai"] = True
    return clips


# ---------------------------------------------------------------- títulos
def _ctx(job, c, segs):
    a, b = float(c["start"]), float(c["end"])
    return {"antes": _text_between(segs, a - 45, a)[-450:], "clip": (c.get("transcript") or _text_between(segs, a, b))[:1200]}


def title_options(job, c, query="", n=6):
    """Varias opciones de título. Con IA: estilos distintos usando lo que se dice; sin IA: locales."""
    segs = C.load_fulltr(job)
    p = job.get("params") or {}
    name = p.get("streamer_name") or p.get("streamer_slug") or ""
    emoji = bool((job.get("settings") or {}).get("title_emoji"))
    out = []
    if _llm_ok():
        info = dict(_ctx(job, c, segs))
        info.update({"streamer": name, "categoria": c.get("cat", ""), "que_pasa_segun_el_editor": c.get("reason", "")})
        if query:
            info["tema_buscado_por_el_usuario"] = query
        ask = ("Escribe %d títulos DISTINTOS para este clip, cada uno con un estilo: 1 titular informativo (3ª persona), "
               "2 gancho corto (≤6 palabras), 3 pregunta que intrigue, 4 curiosidad/misterio sin revelar el final, "
               "5 con el nombre o el tema concreto, 6 emocional/exagerado pero honesto. Usa nombres, lugares y temas que SÍ aparecen "
               "en el texto; no inventes. Máximo 62 caracteres cada uno. No copies frases dichas por el streamer. "
               "Responde SOLO con un JSON: [{\"style\":\"…\",\"title\":\"…\"}]" % n)
        try:
            sysm = C.TITLE_SYSTEM + C.name_rules(p.get("streamer_name"), p.get("streamer_slug"))
            raw = C.call_ai(sysm + "\n\n" + ask, [{"type": "text", "text": json.dumps(info, ensure_ascii=False)}], 900, 90)
            for r in (C.extract_json(raw, "[") or []):
                t = C.clean_title_text(str(r.get("title", "")), emoji=emoji)
                if t and t.lower() not in {x["title"].lower() for x in out}:
                    out.append({"title": t, "style": str(r.get("style", ""))[:30], "ai": True})
        except Exception as e:
            job["log"].append(f"Títulos con IA fallaron: {str(e)[:100]}")
    used = {x["title"].lower() for x in out}
    terms = (c.get("search") or {}).get("terms") or []
    tries = 0
    while len(out) < n and tries < 14:
        tries += 1
        try:
            t = C.fallback_title(c, set(used), name=name)
        except Exception:
            t = ""
        if t and t.lower() not in used:
            used.add(t.lower())
            out.append({"title": t, "style": "local", "ai": False})
    if terms:
        t = _title_from_hit(c, terms)
        if t and t.lower() not in used:
            out.insert(0, {"title": t, "style": "tema buscado", "ai": False})
    return out[:n + 1]


def _title_from_hit(c, terms):
    s = c.get("search") or {}
    snip = str(s.get("snippet") or "").strip()
    if not snip:
        return ""
    snip = re.sub(r"\s+", " ", snip)
    if len(snip) > 58:
        cut = snip[:58].rsplit(" ", 1)[0]
        snip = cut.rstrip(",;:") + "…"
    return snip[:1].upper() + snip[1:]


# ---------------------------------------------------------------- zoom dinámico
_DZ_AMP = {1: 0.07, 2: 0.12, 3: 0.18}
_DZ_MAX = {1: 3, 2: 5, 3: 7}


def dz_peaks(job, start, dur, level):
    """Segundos (relativos al clip) donde meter un acercamiento: picos de energía; si faltan, inicios de frase."""
    energy = _energy(job)
    a0 = _a0(job)
    nmax = _DZ_MAX.get(level, 5)
    cand = []
    if energy:
        i0 = max(0, int((start - a0) / C.STEP))
        i1 = min(len(energy), int((start + dur - a0) / C.STEP) + 1)
        seg = energy[i0:i1]
        if seg:
            top = max(seg)
            thr = max(2.5, 0.5 * top)
            for k in range(len(seg)):
                lo, hi = max(0, k - 3), min(len(seg), k + 4)
                if seg[k] >= thr and seg[k] >= max(seg[lo:hi]):
                    cand.append((seg[k], (i0 + k) * C.STEP + a0 - start))
    cand.sort(reverse=True)
    pk = []
    for _e, t in cand:
        if 0.6 <= t <= dur - 0.8 and all(abs(t - x) >= 3.0 for x in pk):
            pk.append(t)
        if len(pk) >= nmax:
            break
    if len(pk) < 2:                                   # sin picos claros: acentúa el inicio de frases
        try:
            for s in C.load_fulltr(job):
                t = float(s[0]) - start
                if 1.0 <= t <= dur - 1.2 and all(abs(t - x) >= 3.5 for x in pk):
                    pk.append(t)
                if len(pk) >= min(nmax, 4):
                    break
        except Exception:
            pass
    return sorted(pk)[:nmax]


def _tri(tp, up=0.22, dn=0.9):
    return f"max(0\\,min((t-{tp - up:.2f})/{up}\\,1-(t-{tp:.2f})/{dn}))"


def dyn_zoom_vf(job, item, start, dur, W, H):
    """Cadena de FFmpeg para el zoom dinámico (nivel 1-3). [] si no aplica."""
    try:
        level = int(item.get("dyn_zoom") or 0)
    except Exception:
        level = 0
    if level <= 0:
        return []
    level = min(3, level)
    pk = dz_peaks(job, start, dur, level)
    if not pk:
        return []
    amp = _DZ_AMP[level]
    e = _tri(pk[-1])
    for tp in reversed(pk[:-1]):
        e = f"max({_tri(tp)}\\,{e})"
    zexp = f"(1+{amp:.3f}*{e})"
    return [f"scale=w='trunc({W}*{zexp}/2)*2':h='trunc({H}*{zexp}/2)*2':eval=frame", f"crop={W}:{H}"]


# ---------------------------------------------------------------- silencios (vista previa)
def silence_report(job, c):
    src = job["dir"] / (job.get("low") or "")
    if not src.is_file():
        return None
    a, b = float(c["start"]), float(c["end"])
    wav = job["dir"] / f"sil_{c['i']}.wav"
    af = ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"] if (job.get("settings") or {}).get("normalize", True) else []   # igual que el render final
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(src),
                        "-vn", "-ac", "1", "-ar", "16000"] + af + [str(wav)], capture_output=True, timeout=180)
    if r.returncode or not wav.is_file():
        return None
    try:
        total = C._audio_dur(wav) or (b - a)
        sil = C.detect_silences(wav)
        keep, removed = C.keep_ranges(sil, total)
        return {"total": round(total, 1), "removed": round(removed, 1), "pauses": len(sil), "after": round(total - removed, 1)}
    finally:
        try:
            wav.unlink()
        except Exception:
            pass


# ---------------------------------------------------------------- búsqueda
def _new_i(job):
    return max([int(c.get("i", -1)) for c in job["clips"]] + [-1]) + 1


def _thumb(job, c):
    low = job["dir"] / (job.get("low") or "")
    if not low.is_file():
        return ""
    name = f"thumb_{c['i']}.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{c['t_peak']:.2f}", "-i", str(low), "-frames:v", "1",
                    "-vf", "scale='min(480,iw)':-2", "-q:v", "5", str(job["dir"] / name)], capture_output=True, timeout=60)
    return name if (job["dir"] / name).is_file() else ""


def search_job(job, q, maxn=8, min_len=25.0, max_len=90.0, use_ai=True, replace=True):
    terms = parse_terms(q)
    if not terms:
        raise ValueError("Escribe una o más palabras para buscar (separadas por coma).")
    segs = C.load_fulltr(job)
    source = "transcripcion"
    if not segs:                                       # sin transcripción completa: solo busca en los clips ya analizados
        segs = [[float(c["start"]), float(c["end"]), c.get("transcript") or ""] for c in job["clips"] if c.get("transcript")]
        source = "clips"
    if not segs:
        raise LookupError("sin_transcripcion")
    total = float((job.get("meta") or {}).get("duration") or 0) or (max(float(s[1]) for s in segs) + 5)
    hits = find_hits(segs, terms)
    if not hits:
        return {"terms": [" ".join(t) for t in terms], "hits": 0, "clips": [], "source": source}
    wins = make_windows(hits, segs, total, min_len, max_len)
    energy = _energy(job)
    a0 = _a0(job)
    ncov = len(terms)
    cands = []
    for w in wins:
        ks = {h["k"] for h in w["hits"]}
        cover = len(ks) / ncov
        dens = min(1.0, len(w["hits"]) / 4.0)
        pk = C.energy_peak(energy, w["start"], w["end"], a0) if energy else (w["start"] + w["end"]) / 2
        en = C.energy_at(energy, w["start"], w["end"], a0) if energy else 0.0
        rel = 0.55 * cover + 0.25 * dens + 0.20 * min(1.0, en / 7.0)
        best = max(w["hits"], key=lambda h: (len(h["text"]) <= 160, len(h["text"])))
        cands.append({"w": w, "rel": rel, "pk": pk, "en": en, "snip": best["text"], "ks": sorted(ks)})
    cands.sort(key=lambda x: -x["rel"])
    cands = cands[:max(maxn * 2, maxn)]
    if replace:                                        # quita búsquedas anteriores con la misma consulta
        job["clips"] = [c for c in job["clips"] if (c.get("search") or {}).get("q") != str(q).strip()]
    made = []
    for x in cands:
        w = x["w"]
        c = {"i": _new_i(job), "start": w["start"], "end": w["end"], "t_peak": round(x["pk"], 2), "intensity": round(min(10.0, x["en"]), 1),
             "cat": "charla", "title": "", "reason": f"Dicen «{', '.join(' '.join(terms[k]) for k in x['ks'])}» ({len(w['hits'])} vez/veces)",
             "layout": "", "transcript": _text_between(segs, w["start"], w["end"])[:1500],
             "search": {"q": str(q).strip(), "terms": [" ".join(t) for t in terms], "hits": len(w["hits"]), "rel": round(x["rel"], 3),
                        "snippet": x["snip"][:220], "source": source}}
        c["title"] = _title_from_hit(c, terms)
        job["clips"].append(c)
        made.append(c)
    score_clips(job, [c["i"] for c in made], use_ai=use_ai and _llm_ok(), query=str(q))
    made.sort(key=lambda c: -c["vx"]["score"])
    made = made[:maxn]
    keep = {c["i"] for c in made}
    job["clips"] = [c for c in job["clips"] if (c.get("search") or {}).get("q") != str(q).strip() or c["i"] in keep]
    if use_ai and _llm_ok():                           # títulos con contexto para los elegidos
        for c in made:
            try:
                opts = title_options(job, c, query=str(q), n=3)
                ai = [o for o in opts if o.get("ai")]
                if ai:
                    c["title"] = ai[0]["title"]
            except Exception:
                pass
    for c in made:
        c["thumb"] = _thumb(job, c)
        c["top_pick"] = c is made[0]
    C.save_job(job)
    return {"terms": [" ".join(t) for t in terms], "hits": len(hits), "source": source,
            "clips": [pub(job, c) for c in made]}


def pub(job, c):
    return {"i": c["i"], "start": c["start"], "end": c["end"], "title": c.get("title", ""), "reason": c.get("reason", ""),
            "viral": c.get("vx"), "search": c.get("search"),
            "thumb": f"/api/file/{job['id']}/{c['thumb']}" if c.get("thumb") else ""}


# ---------------------------------------------------------------- «transcribir ahora»
def _transcribe_thread(job):
    st = _TR[job["id"]]
    try:
        jd = job["dir"]
        meta = job.get("meta") or {}
        a0, adur = 0.0, float(meta.get("duration") or 0)
        vrms = C.read_series(jd / "voice.txt")
        st["state"] = "run"
        segs = C.transcribe_full(job, job["low"], a0, adur, vrms, 0, 100)
        st["state"] = "done" if segs else "error"
        st["msg"] = "" if segs else "No salió texto (¿clave de voz sin saldo?)."
    except Exception as e:
        st["state"], st["msg"] = "error", str(e)[:200]


# ---------------------------------------------------------------- ZIP
def _publish_txt(job, items):
    lines = []
    for n, (c, e) in enumerate(items, 1):
        tags = " ".join("#" + str(h).lstrip("#") for h in (c.get("hashtags") or [])[:6])
        v = c.get("vx") or {}
        lines += [f"=== {n:02d}. {c.get('title') or 'Clip'} ===",
                  f"Archivo: {n:02d}_{_slug(c.get('title') or ('clip' + str(c.get('i'))))}{Path(str(e.get('file'))).suffix or '.mp4'}",
                  f"Descripción: {c.get('caption') or c.get('title') or ''}",
                  f"Hashtags: {tags}" if tags else "Hashtags: #fyp #clips #streamer",
                  (f"Nota viral: {v.get('score')}/100 — {v.get('reason', '')}" if v else "Nota viral: (sin calcular)"), ""]
    return "\n".join(lines)


def _slug(t):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(t))[:40].strip("_") or "clip"


def make_zip(job, ids=None):
    items = []
    for e in job.get("exports") or []:
        if e.get("status") != "done" or not e.get("file"):
            continue
        if ids and e.get("i") not in ids:
            continue
        c = C.clip_by_i(job, e.get("i")) or {"i": e.get("i"), "title": e.get("title")}
        c = dict(c)
        c["title"] = e.get("title") or c.get("title")
        items.append((c, e))
    if not items:
        return None
    out = job["dir"] / "lote_cazador.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for n, (c, e) in enumerate(items, 1):
            ext = Path(str(e.get("file"))).suffix or ".mp4"
            z.write(C.export_path(job, e), f"{n:02d}_{_slug(c.get('title') or ('clip' + str(e.get('n'))))}{ext}")
        z.writestr("publicar.txt", _publish_txt(job, items).encode("utf-8"))
    return out



# ---------------------------------------------------------------- cámara por detección de caras (sin IA)
def face_cam(job, secs=900.0):
    """Ubica la cámara del streamer: la cara que aparece fija en el mismo sitio durante el video. -> rect 0-1 o None."""
    import podcast
    meta = job.get("meta") or {}
    low = job["dir"] / (job.get("low") or "")
    if not low.is_file():
        return None
    vw, vh = int(meta.get("width") or 0), int(meta.get("height") or 0)
    dur = float(meta.get("duration") or 0)
    if vw <= 0 or vh <= 0 or dur <= 0:
        return None
    t0 = dur * 0.08 if dur > secs * 1.4 else 0.0
    t1 = min(dur, t0 + secs)
    ppl, _n = podcast.detect_people(str(low), vw, vh, t0, t1, n=20)
    if not ppl:
        return None
    p = max(ppl, key=lambda q: (q["n"], q["w"]))
    fw, fh = p["w"] * vw, p["h"] * vh
    cwp = fw * 2.7
    chp = max(cwp * 9.0 / 16.0, fh * 2.3)
    cwp = max(cwp, chp * 16.0 / 9.0 * 0.95) if chp > cwp * 9.0 / 16.0 else cwp
    cxp = (p["x"] + p["w"] / 2) * vw
    cyp = (p["y"] + p["h"] / 2) * vh + chp * 0.04
    w, h = min(1.0, cwp / vw), min(1.0, chp / vh)
    x, y = cxp / vw - w / 2, cyp / vh - h / 2
    x, y = max(0.0, min(1.0 - w, x)), max(0.0, min(1.0 - h, y))
    if x < 0.07:                       # pegada a un borde: llega hasta el borde (así no quedan franjas)
        w, x = w + x, 0.0
    if x + w > 0.93:
        w = 1.0 - x
    if y < 0.07:
        h, y = h + y, 0.0
    if y + h > 0.93:
        h = 1.0 - y
    return C.sanitize_rect({"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)})


# ---------------------------------------------------------------- layout inteligente: ¿el clip es de solo cámara o de gameplay con cámara?
_SCENE = {}


def scene_kind(job, start, end):
    """Mira unos fotogramas del clip y decide, SIN IA (solo detección de caras):
    'cam_only' (una persona grande llena el cuadro, IRL / charla / reacción), 'gameplay_cam' (juego con la cámara chica) o 'unknown'."""
    key = (job["id"], round(float(start), 1), round(float(end), 1))
    if key in _SCENE:
        return _SCENE[key]
    kind, face = "unknown", None
    try:
        import podcast
        meta = job.get("meta") or {}
        low = job["dir"] / (job.get("low") or "")
        vw, vh = int(meta.get("width") or 0), int(meta.get("height") or 0)
        dur = float(meta.get("duration") or 0)
        if low.is_file() and vw > 0 and vh > 0:
            t0, t1 = max(0.0, float(start)), min(dur or float(end), float(end))
            if t1 - t0 < 2.0:
                t1 = t0 + 2.0
            ppl, _n = podcast.detect_people(str(low), vw, vh, t0, t1, n=8)
            fc = job.get("facecam") if (job.get("facecam_src") in ("ia", "manual", "cv", "auto", "perfil") and isinstance(job.get("facecam"), dict)) else None
            fc_area = (fc.get("w", 0) * fc.get("h", 0)) if fc else 0.0
            two = sorted([q for q in ppl if q["h"] >= 0.10 or q["w"] >= 0.07], key=lambda q: -q["w"] * q["h"])[:2]
            if len(two) == 2 and two[1]["w"] * two[1]["h"] >= 0.4 * two[0]["w"] * two[0]["h"] and not (fc and fc_area >= 0.42):
                two = sorted(two, key=lambda q: q["x"])          # izquierda = arriba, derecha = abajo
                kind, face = "duo", {k: two[0][k] for k in ("x", "y", "w", "h")}
                _SCENE[key] = {"kind": "duo", "face": face, "people": [{k: q[k] for k in ("x", "y", "w", "h")} for q in two]}
                return _SCENE[key]
            if ppl:
                m = max(ppl, key=lambda q: q["w"] * q["h"])
                face = {k: m[k] for k in ("x", "y", "w", "h")}
                fx, fy = m["x"] + m["w"] / 2, m["y"] + m["h"] / 2
                in_cam = bool(fc) and fc["x"] - 0.02 <= fx <= fc["x"] + fc["w"] + 0.02 and fc["y"] - 0.02 <= fy <= fc["y"] + fc["h"] + 0.02
                big = m["h"] >= 0.17 or m["w"] >= 0.11
                if fc and fc_area >= 0.42:
                    kind = "cam_only"
                elif in_cam:
                    kind = "gameplay_cam"
                elif big:
                    kind = "cam_only"
    except Exception:
        kind = "unknown"
    _SCENE[key] = {"kind": kind, "face": face}
    if len(_SCENE) > 600:
        _SCENE.clear()
    return _SCENE[key]


# ---------------------------------------------------------------- análisis del directo con VIDEO (fotogramas), no solo audio
VTL_PROMPT = ("Te paso varios fotogramas de un directo (stream), numerados en orden. Para CADA uno responde en JSON, solo el arreglo:\n"
              '[{"n": <número>, "tipo": "camara" | "juego_con_camara" | "juego" | "pausa" | "otro", '
              '"desc": "<máx. 14 palabras en español: qué se ve y qué pasa, concreto>", "accion": <0-10: qué tan interesante o intenso se ve>}]\n'
              '"pausa" = pantalla de espera, \"ya vuelvo\", chat solo, menú o pantalla vacía. No inventes: describe solo lo que ves.')


def build_timeline(job, low, adur, setp=None, max_frames=90):
    """Saca fotogramas repartidos por TODO el directo y le pide a la IA con visión una descripción corta de cada uno.
    Se guarda en vtl.json (no repite). Devuelve la lista [{t, tipo, desc, accion}] o [] si no hay IA con visión."""
    jd = job["dir"]
    cache = jd / "vtl.json"
    if cache.is_file():
        try:
            return json.loads(cache.read_text(encoding="utf-8"))
        except Exception:
            pass
    if not C.ai_with_keys("vision") or adur <= 60:
        return []
    step = max(45.0, adur / float(max_frames))
    times = [step * (k + 0.5) for k in range(int(adur // step))][:max_frames]
    low_p = jd / low if not str(low).startswith("/") else Path(low)
    frames = []
    for t in times:
        if job.get("cancel"):
            raise C.Cancelled()
        name = f"vtl_{int(t)}.jpg"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{t:.1f}", "-i", str(low_p), "-frames:v", "1",
                            "-vf", "scale='min(384,iw)':-2", "-q:v", "6", name], cwd=jd, capture_output=True)
        if r.returncode == 0 and (jd / name).is_file():
            frames.append((t, jd / name))
    out = []
    B = 6
    for bi in range(0, len(frames), B):
        if job.get("cancel"):
            raise C.Cancelled()
        part = frames[bi:bi + B]
        if setp:
            setp(79.0 + 1.0 * bi / max(1, len(frames)), f"Mirando el video del directo… {min(len(frames), bi + B)} de {len(frames)} fotogramas")
        content = []
        for k, (t, p) in enumerate(part):
            content.append({"type": "text", "text": f"Fotograma {k + 1} (minuto {int(t // 60)}:{int(t % 60):02d}):"})
            content.append(C.img_block(p))
        content.append({"type": "text", "text": "Devuelve el JSON ahora."})
        try:
            arr = C.extract_json(C.call_ai(VTL_PROMPT, content, 1500, 90), "[")
        except Exception:
            continue
        for o in arr if isinstance(arr, list) else []:
            try:
                k = int(o.get("n")) - 1
                if 0 <= k < len(part):
                    out.append({"t": round(part[k][0], 1), "tipo": str(o.get("tipo") or "otro")[:20], "desc": str(o.get("desc") or "")[:120],
                                "accion": float(o.get("accion") or 0)})
            except Exception:
                pass
    for t, p in frames:
        try:
            p.unlink()
        except Exception:
            pass
    if out:
        try:
            cache.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    return out


def visual_lines(job, b0, b1):
    """Texto con lo que se ve entre b0 y b1 (segundos) para sumarlo a lo que lee la IA al elegir clips."""
    try:
        tl = json.loads((job["dir"] / "vtl.json").read_text(encoding="utf-8"))
    except Exception:
        return ""
    rows = [o for o in tl if b0 - 1 <= o["t"] <= b1 + 1]
    if not rows:
        return ""
    return "\nLO QUE SE VE (fotogramas del video):\n" + "\n".join(
        f"[{int(o['t'] // 60)}:{int(o['t'] % 60):02d}] ({o['tipo']}, acción {o['accion']:.0f}/10) {o['desc']}" for o in rows) + "\n"

# ---------------------------------------------------------------- rutas
def init(app, clipmod):
    global C
    C = clipmod
    C.CAZ = sys.modules[__name__]

    def J(jid):
        return C.get_job(jid)

    @app.get("/api/cazador/scene/<jid>/<int:n>")
    def caz_scene(jid, n):
        j = J(jid)
        c = next((x for x in j["clips"] if x["i"] == n), None)
        if not c:
            return jsonify({"error": "No existe ese clip."}), 404
        return jsonify(scene_kind(j, c["start"], c["end"]))

    @app.get("/api/cazador/info")
    def caz_info():
        return jsonify({"ai": _llm_ok(), "stt": bool(C.has_stt())})

    @app.post("/api/cazador/search/<jid>")
    def caz_search(jid):
        j = J(jid)
        d = request.get_json(silent=True) or {}
        try:
            r = search_job(j, d.get("q", ""), maxn=int(max(1, min(20, float(d.get("max") or 8)))),
                           min_len=float(d.get("min_len") or 25), max_len=float(d.get("max_len") or 90), use_ai=bool(d.get("ai", True)))
        except LookupError:
            return jsonify({"code": "no_transcript", "error": "Este directo no tiene la transcripción completa. Se puede transcribir ahora "
                            "(necesita clave de voz en Ajustes → Claves de IA) o volver a analizarlo con «Análisis completo»."}), 409
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        return jsonify({"ok": True, **r, "ai": _llm_ok()})

    @app.post("/api/cazador/transcribe/<jid>")
    def caz_transcribe(jid):
        j = J(jid)
        if not C.has_stt():
            return jsonify({"error": "Falta una clave de voz (OpenAI o Groq) en Ajustes → Claves de IA."}), 400
        st = _TR.get(jid)
        if st and st.get("state") == "run":
            return jsonify({"ok": True, "state": "run"})
        _TR[jid] = {"state": "queued", "msg": ""}
        threading.Thread(target=_transcribe_thread, args=(j,), daemon=True).start()
        return jsonify({"ok": True, "state": "queued"})

    @app.get("/api/cazador/transcribe/<jid>")
    def caz_transcribe_state(jid):
        j = J(jid)
        st = _TR.get(jid) or {"state": "none", "msg": ""}
        return jsonify({**st, "has": bool(C.load_fulltr(j))})

    @app.post("/api/cazador/viral/<jid>")
    def caz_viral(jid):
        j = J(jid)
        d = request.get_json(silent=True) or {}
        ids = set(int(x) for x in d["ids"]) if d.get("ids") else None
        cl = score_clips(j, ids, use_ai=bool(d.get("ai")))
        C.save_job(j)
        return jsonify({"ok": True, "ai": _llm_ok() and bool(d.get("ai")),
                        "clips": [{"i": c["i"], "viral": c.get("vx")} for c in cl]})

    @app.post("/api/cazador/titles/<jid>/<int:n>")
    def caz_titles(jid, n):
        j = J(jid)
        c = C.clip_by_i(j, n)
        if not c:
            return jsonify({"error": "Clip no encontrado"}), 404
        d = request.get_json(silent=True) or {}
        return jsonify({"ok": True, "ai": _llm_ok(), "titles": title_options(j, c, query=str(d.get("q") or (c.get("search") or {}).get("q") or ""))})

    @app.get("/api/cazador/silences/<jid>/<int:n>")
    def caz_sil(jid, n):
        j = J(jid)
        c = C.clip_by_i(j, n)
        if not c:
            return jsonify({"error": "Clip no encontrado"}), 404
        r = silence_report(j, c)
        if r is None:
            return jsonify({"error": "No pude leer el audio de ese clip."}), 500
        return jsonify({"ok": True, **r})

    @app.get("/api/cazador/zoompeaks/<jid>/<int:n>")
    def caz_zoompeaks(jid, n):
        j = J(jid)
        c = C.clip_by_i(j, n)
        if not c:
            return jsonify({"error": "Clip no encontrado"}), 404
        lv = int(max(1, min(3, float(request.args.get("level") or 2))))
        a, b = float(c["start"]), float(c["end"])
        return jsonify({"ok": True, "level": lv, "amp": _DZ_AMP[lv], "peaks": [round(a + t, 2) for t in dz_peaks(j, a, b - a, lv)]})

    @app.get("/api/cazador/wave/<jid>")
    def caz_wave(jid):
        """Picos de volumen (0-1) del audio entre ?a= y ?b= segundos, para dibujar la onda en la línea de tiempo."""
        j = J(jid)
        try:
            a = max(0.0, float(request.args.get("a") or 0))
            b = float(request.args.get("b") or (a + 60))
            nb = int(max(20, min(600, float(request.args.get("n") or 240))))
        except Exception:
            return jsonify({"error": "Parámetros no válidos"}), 400
        src = j["dir"] / (j.get("low") or "")
        if not src.is_file() or b <= a:
            return jsonify({"ok": True, "peaks": []})
        b = min(b, a + 900)
        r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(src), "-vn", "-ac", "1",
                            "-ar", "4000", "-f", "s16le", "-"], capture_output=True, timeout=120)
        try:
            import numpy as np
            x = np.abs(np.frombuffer(r.stdout, dtype="<i2").astype("float32")) / 32768.0
            if not len(x):
                return jsonify({"ok": True, "peaks": []})
            k = max(1, len(x) // nb)
            pk = [float(x[i:i + k].max()) for i in range(0, k * nb, k)][:nb]
            m = max(pk) or 1.0
            return jsonify({"ok": True, "a": a, "b": b, "peaks": [round(v / m, 3) for v in pk]})
        except Exception as e:
            return jsonify({"error": str(e)[:120]}), 500

    @app.get("/api/cazador/zip/<jid>")
    def caz_zip(jid):
        j = J(jid)
        ids = {int(x) for x in re.findall(r"\d+", request.args.get("ids", ""))} or None
        out = make_zip(j, ids)
        if not out:
            return jsonify({"error": "Todavía no hay clips exportados y listos."}), 404
        return send_file(out, mimetype="application/zip", as_attachment=True, download_name=f"smclips_{jid[:6]}.zip")
