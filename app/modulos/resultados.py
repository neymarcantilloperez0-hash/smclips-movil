"""v4.6 · Resultados reales: nota de «probable viral», ranking por streamer y recordatorio de vistas.

Todo sale de lo que TÚ anotas en el botón «📤 Publicado» (clip["published"][red]["views"]).
La nota de probable viral es una ESTIMACIÓN: al principio solo usa la nota de detección con sus penalizaciones
(confianza «inicial») y, a medida que anotas vistas, la ajusta con el rendimiento real de tu streamer, categoría y duración.
"""
import math
import time

LOW_CHANCE = 35          # por debajo de esto se marca «poca chance»
MIN_HIST = 5             # clips con vistas anotadas para empezar a ajustar con historial
_CACHE = {"t": 0.0, "key": None, "val": None}


def _num(v, d=0.0):
    try:
        return float(v)
    except Exception:
        return d


def dur_bucket(d):
    d = _num(d)
    if d <= 20:
        return "≤20 s"
    if d <= 40:
        return "20–40 s"
    if d <= 60:
        return "40–60 s"
    return ">60 s"


def records(jobs, slug_of):
    """Un registro por (clip, red) que ya tenga vistas anotadas."""
    out = []
    for j in jobs:
        if j.get("trashed"):
            continue
        try:
            slug = slug_of(j) or ""
        except Exception:
            slug = ""
        for c in j.get("clips", []):
            for plat, p in (c.get("published") or {}).items():
                if not isinstance(p, dict) or p.get("views") is None:
                    continue
                out.append({"views": max(0, int(_num(p.get("views")))), "plat": plat, "streamer": slug,
                            "cat": c.get("cat") or "otro", "bucket": dur_bucket(_num(c.get("end")) - _num(c.get("start"))),
                            "score": _num(c.get("intensity")) * 10, "job": j.get("id"), "i": c.get("i"),
                            "title": c.get("title") or ""})
    return out


def _stats(recs):
    """Medias en escala log (para que un clip viral no distorsione todo) por streamer, categoría y duración."""
    lg = [math.log1p(r["views"]) for r in recs]
    n = len(lg)
    if not n:
        return {"n": 0, "mean": 0.0, "std": 1.0, "by": {}}
    mean = sum(lg) / n
    var = sum((x - mean) ** 2 for x in lg) / n
    std = max(0.5, math.sqrt(var))
    by = {"streamer": {}, "cat": {}, "bucket": {}}
    for r, x in zip(recs, lg):
        for dim in by:
            k = r[dim]
            if not k:
                continue
            a = by[dim].setdefault(k, [0, 0.0, 0])
            a[0] += 1
            a[1] += x
            a[2] += r["views"]
    out = {"n": n, "mean": mean, "std": std, "by": {}}
    for dim, d in by.items():
        out["by"][dim] = {k: {"n": a[0], "mlog": a[1] / a[0], "avg": a[2] / a[0]} for k, a in d.items()}
    return out


def history(jobs, slug_of, ttl=15):
    key = (len(jobs), sum(len(j.get("clips", [])) for j in jobs))
    t = time.time()
    if _CACHE["val"] is not None and _CACHE["key"] == key and t - _CACHE["t"] < ttl:
        return _CACHE["val"]
    recs = records(jobs, slug_of)
    val = {"recs": recs, "stats": _stats(recs)}
    _CACHE.update({"t": t, "key": key, "val": val})
    return val


def invalidate():
    _CACHE["val"] = None


def viral_for(clip, streamer, hist):
    """Devuelve {viral:0-99, viral_conf:'inicial'|'media'|'alta', viral_why:str, low_chance:bool}."""
    base = max(0.0, min(100.0, _num(clip.get("intensity")) * 10))
    notes = []
    adj = 0.0
    if clip.get("noise"):
        adj -= 15
        notes.append("ruido de fondo −15")
    if clip.get("empty"):
        adj -= 20
        notes.append("poco contenido −20")
    if clip.get("needs_ctx"):
        adj -= 8
        notes.append("le falta contexto −8")
    if clip.get("top_pick"):
        adj += 5
        notes.append("top del stream +5")
    st = (hist or {}).get("stats") or {"n": 0}
    n = st.get("n", 0)
    lift_txt = ""
    if n >= MIN_HIST:
        deltas, wsum = 0.0, 0.0
        for dim, key in (("streamer", streamer), ("cat", clip.get("cat") or "otro"),
                         ("bucket", dur_bucket(_num(clip.get("end")) - _num(clip.get("start"))))):
            g = (st["by"].get(dim) or {}).get(key)
            if g and g["n"] >= 2:
                w = min(g["n"], 6) / 6.0
                deltas += w * (g["mlog"] - st["mean"]) / st["std"]
                wsum += w
        if wsum:
            h = max(-30.0, min(30.0, 18.0 * deltas / wsum))
            adj += h
            lift_txt = ("según tus vistas: " + ("+" if h >= 0 else "") + str(int(round(h))))
            notes.append(lift_txt)
    score = int(round(max(1.0, min(99.0, base + adj))))
    conf = "inicial" if n < MIN_HIST else ("media" if n < 20 else "alta")
    why = "Nota de detección %d" % int(round(base))
    if notes:
        why += " · " + " · ".join(notes)
    if conf == "inicial":
        why += " · estimación inicial (anota vistas para afinarla)"
    return {"viral": score, "viral_conf": conf, "viral_why": why, "low_chance": score < LOW_CHANCE}


def views_due(jobs, now=None):
    """Clips publicados a los que les toca anotar vistas: a los 2 días si no hay dato, y a los 7 para actualizar."""
    now = now or time.time()
    out = []
    for j in jobs:
        if j.get("trashed"):
            continue
        for c in j.get("clips", []):
            for plat, p in (c.get("published") or {}).items():
                if not isinstance(p, dict):
                    continue
                at = _num(p.get("at"), now)
                age = (now - at) / 86400.0
                v, vat = p.get("views"), _num(p.get("views_at"), 0)
                kind = None
                if v is None and age >= 2:
                    kind = "2d" if age < 7 else "7d"
                elif v is not None and age >= 7 and (vat - at) < 5 * 86400:
                    kind = "7d"
                if kind:
                    out.append({"job": j.get("id"), "i": c.get("i"), "title": (c.get("title") or "")[:70], "plat": plat,
                                "age": round(age, 1), "views": v, "kind": kind})
    out.sort(key=lambda x: -x["age"])
    return out


def ranking(jobs, slug_of, name_of=None):
    recs = records(jobs, slug_of)
    st = _stats(recs)

    def top_key(dim, key_filter=None):
        best = None
        for k, g in (st["by"].get(dim) or {}).items():
            if g["n"] < 2 or (key_filter and not key_filter(k)):
                continue
            if best is None or g["mlog"] > best[1]["mlog"]:
                best = (k, g)
        return best

    streamers = []
    for k, g in sorted((st["by"].get("streamer") or {}).items(), key=lambda kv: -kv[1]["avg"]):
        mine = [r for r in recs if r["streamer"] == k]
        cats, durs = {}, {}
        for r in mine:
            cats.setdefault(r["cat"], []).append(math.log1p(r["views"]))
            durs.setdefault(r["bucket"], []).append(math.log1p(r["views"]))

        def best_of(d):
            c = [(kk, sum(v) / len(v), len(v)) for kk, v in d.items() if len(v) >= 2]
            return max(c, key=lambda x: x[1])[0] if c else None
        streamers.append({"slug": k, "name": (name_of(k) if name_of else k) or k, "clips": g["n"], "avg_views": int(round(g["avg"])),
                          "best_cat": best_of(cats), "best_dur": best_of(durs),
                          "best": max(mine, key=lambda r: r["views"])["views"] if mine else 0})
    cats = [{"cat": k, "clips": g["n"], "avg_views": int(round(g["avg"]))}
            for k, g in sorted((st["by"].get("cat") or {}).items(), key=lambda kv: -kv[1]["avg"])]
    durs = [{"bucket": k, "clips": g["n"], "avg_views": int(round(g["avg"]))}
            for k, g in sorted((st["by"].get("bucket") or {}).items(), key=lambda kv: -kv[1]["avg"])]
    top = sorted(recs, key=lambda r: -r["views"])[:5]
    return {"total": st["n"], "streamers": streamers, "cats": cats, "durs": durs,
            "top": [{"title": r["title"][:60], "views": r["views"], "plat": r["plat"], "streamer": r["streamer"]} for r in top],
            "ready": st["n"] >= MIN_HIST}


def register(api):
    return None
