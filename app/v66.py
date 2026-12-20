# -*- coding: utf-8 -*-
"""SmClips Móvil v6.6 · datos para el panel de cristal: resumen de clips, lista de aprobados/listos/publicados,
campanita de novedades. Solo LEE lo que la app ya guarda; no cambia ningún render."""
import json
import time
from pathlib import Path

from flask import jsonify, request

C = None
BASE = Path(__file__).resolve().parent


def _name_of(j):
    try:
        import v61
        return v61._name_of(j)
    except Exception:
        return str(j.get("label") or j.get("streamer") or "Stream")[:40]


def _live():
    return [j for j in list(C.JOBS.values()) if not j.get("trashed")]


def _since(rng):
    now = time.time()
    if rng == "today":
        lt = time.localtime(now)
        return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
    return now - (7 if rng == "week" else 30) * 86400


def _state(c, j):
    """detected | approved | ready (aprobado y ya renderizado) | published | discarded"""
    st = C.default_pipeline_status(c, j)
    if st == "published":
        return "published"
    if st == "discarded":
        return "discarded"
    done = any(e.get("i") == c.get("i") and e.get("status") == "done" for e in (j.get("exports") or []))
    if st in ("approved", "exported"):
        return "ready" if (done or st == "exported") else "approved"
    return "detected"


def _dur(c):
    try:
        return max(0.0, float(c["end"]) - float(c["start"]))
    except Exception:
        return 0.0


def init(app, clip):
    global C
    C = clip

    @app.get("/api/pc/v66/stats")
    def v66_stats():
        rng = request.args.get("r", "today")
        t0 = _since(rng)
        tot = {"detected": 0, "approved": 0, "ready": 0, "published": 0, "discarded": 0, "pending": 0, "secs": 0.0, "streams": 0}
        per, days = {}, {}
        pending_all = 0
        for j in _live():
            cr = float(j.get("created") or 0)
            sts = [(c, _state(c, j)) for c in j.get("clips", [])]
            pending_all += sum(1 for _c, s in sts if s == "detected")
            if cr < t0:
                continue
            tot["streams"] += 1
            nm = _name_of(j)
            p = per.setdefault(nm, {"name": nm, "clips": 0, "ok": 0, "streams": 0})
            p["streams"] += 1
            day = time.strftime("%Y-%m-%d", time.localtime(cr))
            for c, s in sts:
                tot["detected"] += 1
                p["clips"] += 1
                days[day] = days.get(day, 0) + 1
                if s in ("approved", "ready", "published"):
                    tot["approved"] += 1
                    p["ok"] += 1
                    tot["secs"] += _dur(c)
                if s in ("ready", "published"):
                    tot["ready"] += 1
                if s == "published":
                    tot["published"] += 1
                if s == "discarded":
                    tot["discarded"] += 1
                if s == "detected":
                    tot["pending"] += 1
        tot["secs"] = round(tot["secs"])
        week = []
        for k in range(6, -1, -1):
            d = time.strftime("%Y-%m-%d", time.localtime(time.time() - k * 86400))
            week.append({"d": d, "n": days.get(d, 0)})
        return jsonify({"range": rng, "tot": tot, "pending_all": pending_all,
                        "streamers": sorted(per.values(), key=lambda x: -x["clips"])[:12], "week": week})

    @app.get("/api/pc/v66/clips")
    def v66_clips():
        f = request.args.get("f", "all")
        out = []
        for j in sorted(_live(), key=lambda x: -float(x.get("created") or 0)):
            nm = _name_of(j)
            for c in j.get("clips", []):
                s = _state(c, j)
                if s in ("detected", "discarded"):
                    continue
                if f == "approved" and s not in ("approved", "ready", "published"):
                    continue
                if f == "ready" and s != "ready":
                    continue
                if f == "published" and s != "published":
                    continue
                out.append({"job": j["id"], "i": c.get("i"), "title": c.get("title") or "Clip", "streamer": nm,
                            "dur": round(_dur(c)), "state": s, "created": j.get("created")})
        return jsonify({"items": out[:200], "n": len(out)})

    @app.get("/api/pc/v66/news")
    def v66_news():
        try:
            d = json.loads((BASE / "novedades.json").read_text(encoding="utf-8"))
        except Exception:
            d = {"version": "", "title": "", "items": []}
        pend = 0
        try:
            pend = sum(1 for j in _live() for c in j.get("clips", []) if _state(c, j) == "detected")
        except Exception:
            pass
        return jsonify({"version": d.get("version"), "title": d.get("title"), "items": d.get("items", []), "pending": pend})
