# -*- coding: utf-8 -*-
"""SmClips PC · extras v4.26
  - seguimiento de cara (sin IA de pago): detecta caras cada ~0.5 s y mueve el recorte con suavizado
  - gancho al inicio: antepone 1.6 s del mejor momento del clip
  - efectos de sonido automáticos (whoosh al empezar, golpe en el pico)
  - plantillas de estilo (guardar / aplicar / por categoría)
  - texto para publicar por red (TikTok, Reels, Shorts) y exportar a varias redes a la vez
Todo se registra con init(app, clip_module, data_dir)."""
import json
import re
import subprocess
import threading
from pathlib import Path

C = None
DATA = None
_LOCK = threading.Lock()

# ---------------------------------------------------------------- claves por clip que se guardan
BOOL_KEYS = ("captions", "loop_fade", "follow_face", "hook_first", "sfx_auto", "progress_bar")
CAP_STYLES = ("karaoke", "palabra", "simple")


def clean_pc_keys(c, base=None):
    """-> dict con las claves nuevas ya validadas (solo las presentes en c, o las de base)."""
    out = {}
    for k in BOOL_KEYS:
        if c.get(k) is not None:
            out[k] = bool(c.get(k))
        elif base is not None and base.get(k) is not None:
            out[k] = bool(base.get(k))
    cs = c.get("cap_style")
    if cs in CAP_STYLES:
        out["cap_style"] = cs
    elif base is not None and base.get("cap_style") in CAP_STYLES:
        out["cap_style"] = base["cap_style"]
    return out


def apply_item_overrides(item, s, rel_peak, dur):
    """Devuelve una copia de los ajustes `s` con lo elegido en este clip."""
    s = dict(s)
    if item.get("captions") is not None:
        s["captions"] = bool(item["captions"])
    if item.get("cap_style") in CAP_STYLES:
        s["caption_style"] = item["cap_style"]
    for k in ("loop_fade", "follow_face", "progress_bar"):
        if item.get(k) is not None:
            s[k] = bool(item[k])
    if item.get("sfx_auto"):
        lst = []
        try:
            lst.append({"name": C.sfx_asset("whoosh").name, "t": 0.05, "vol": 0.45})
            if dur > 4:
                lst.append({"name": C.sfx_asset("boom").name, "t": round(max(0.8, rel_peak - 0.1), 2), "vol": 0.40})
        except Exception:
            lst = []
        s["sfx_list"] = lst
    return s


# ---------------------------------------------------------------- seguimiento de cara
def face_track_pts(path, ss, dur, W, H, sw, sh):
    """[(t, x_relativo 0..1)] para mover el recorte «fill», o None si no hay caras fiables."""
    import numpy as np
    import podcast as P
    k = int(min(24, max(4, round(dur / 0.6))))
    FW = 640
    FH = P._even(FW * sh / max(1, sw))
    fr = P._raw_gray(str(path), ss, dur, k / max(0.5, dur), FW, FH)
    if len(fr) < 3:
        return None
    cas = P._cascades() if P.cv2 is not None else []
    sk = None if cas else P._sk_detector()
    ms = max(24, int(FW * 0.035))
    xs, last = [], None
    for g in fr:
        try:
            fs = P._faces_in(g, ms, cas, sk)
        except Exception:
            return None
        if fs:
            if last is None:
                f = max(fs, key=lambda q: q[2] * q[3])
            else:
                f = min(fs, key=lambda q: abs((q[0] + q[2] / 2) / FW - last) - 0.002 * q[2])
            last = (f[0] + f[2] / 2) / FW
            xs.append(last)
        else:
            xs.append(None)
    got = [i for i, v in enumerate(xs) if v is not None]
    if len(got) < max(2, int(0.3 * len(xs))):
        return None
    for i in range(len(xs)):                  # rellenar huecos con el vecino más cercano
        if xs[i] is None:
            j = min(got, key=lambda g: abs(g - i))
            xs[i] = xs[j]
    sm = []
    for i in range(len(xs)):                  # suavizado (ventana de 5) para que no tiemble
        w = xs[max(0, i - 2):i + 3]
        sm.append(sum(w) / len(w))
    # zona muerta: solo se mueve si la cara se aleja del centro actual
    cur, out = sm[0], []
    for v in sm:
        if abs(v - cur) > 0.04:
            cur = v
        out.append(cur)
    stamps = [dur * (i + 0.5) / len(out) for i in range(len(out))]
    cwf = min(1.0, (W / H) * (sh / sw))

    def conv(fx):
        left = min(max(fx - cwf / 2, 0.0), 1.0 - cwf)
        return left / (1.0 - cwf) if cwf < 0.999 else 0.5
    return [(0.0, conv(out[0]))] + [(stamps[i], conv(out[i])) for i in range(len(out))] + [(dur, conv(out[-1]))]


# ---------------------------------------------------------------- gancho al inicio
def hook_first(job, sub, out, rel_peak, n, has_audio=True, hook_len=1.6):
    """Pone al principio 1.6 s del mejor momento (pico) y luego el clip entero. Devuelve el nombre del archivo."""
    jd = job["dir"]
    src = jd / out
    try:
        total = C._audio_dur(src) or sub.get("dur") or 0
        if total < 6:
            return out
        a = max(0.0, min(rel_peak - 0.5, total - hook_len - 0.3))
        b = a + hook_len
        tmp = f"hook_{n}.mp4"
        fc = (f"[0:v]split=2[v1][v2];[v1]trim={a:.2f}:{b:.2f},setpts=PTS-STARTPTS,fade=t=out:st={hook_len - 0.2:.2f}:d=0.2[hv];"
              f"[v2]setpts=PTS-STARTPTS[fv];")
        if has_audio:
            fc += (f"[0:a]asplit=2[a1][a2];[a1]atrim={a:.2f}:{b:.2f},asetpts=PTS-STARTPTS,afade=t=out:st={hook_len - 0.2:.2f}:d=0.2[ha];"
                   f"[a2]asetpts=PTS-STARTPTS[fa];[hv][ha][fv][fa]concat=n=2:v=1:a=1[v][a]")
            maps = ["-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "160k"]
        else:
            fc += "[hv][fv]concat=n=2:v=1:a=0[v]"
            maps = ["-map", "[v]", "-an"]
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(src), "-filter_complex", fc] + maps +
                           ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                            str(jd / tmp)], capture_output=True, text=True, timeout=900)
        if r.returncode == 0 and (jd / tmp).is_file() and (jd / tmp).stat().st_size > 2000:
            (jd / tmp).replace(src)
            sub["log"].append(f"Gancho: el mejor momento ({hook_len:.1f} s) va al inicio.")
        else:
            sub["log"].append("No pude poner el gancho al inicio: " + (r.stderr or "")[-120:])
    except Exception as e:
        sub["log"].append(f"Gancho al inicio falló: {str(e)[:100]}")
    return out


# ---------------------------------------------------------------- plantillas
TPL_FILE = None
TPL_KEYS = ("layout", "title_style", "title_red", "title_on", "title_scale", "title_y", "captions", "cap_style", "loop_fade", "follow_face",
            "hook_first", "sfx_auto", "progress_bar", "dyn_zoom", "cut_silence", "filter", "transition", "lbg", "fl", "zoom")
BUILTIN_TPL = [
    {"id": "b_duo", "name": "Dos personas (podcast)", "builtin": True, "cat": "podcast",
     "v": {"layout": "duo", "title_style": "lines", "title_red": True, "captions": False, "sfx_auto": False, "dyn_zoom": 0}},
    {"id": "b_juego", "name": "Juegos: cámara + gameplay", "builtin": True, "cat": "juego",
     "v": {"layout": "split", "title_style": "card", "captions": True, "cap_style": "karaoke", "dyn_zoom": 2, "sfx_auto": True}},
    {"id": "b_irl", "name": "IRL / Just Chatting", "builtin": True, "cat": "irl",
     "v": {"layout": "smart", "title_style": "lines", "captions": True, "cap_style": "palabra", "follow_face": True, "dyn_zoom": 1}},
    {"id": "b_viral", "name": "Viral rápido", "builtin": True, "cat": "",
     "v": {"layout": "smart", "title_style": "card", "captions": True, "cap_style": "palabra", "hook_first": True, "sfx_auto": True,
           "dyn_zoom": 2, "cut_silence": True, "progress_bar": True}},
]


def _tpl_load():
    try:
        d = json.loads(TPL_FILE.read_text("utf-8"))
        if isinstance(d, dict):
            d.setdefault("items", [])
            d.setdefault("by_cat", {})
            return d
    except Exception:
        pass
    return {"items": [], "by_cat": {}}


def _tpl_save(d):
    with _LOCK:
        TPL_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")


def clean_tpl_values(v):
    out = {}
    if not isinstance(v, dict):
        return out
    for k in TPL_KEYS:
        if k not in v or v[k] is None:
            continue
        x = v[k]
        if k == "layout":
            if x in C.LAYOUTS:
                out[k] = x
        elif k == "title_style":
            if x in C.TITLE_STYLES:
                out[k] = x
        elif k == "cap_style":
            if x in CAP_STYLES:
                out[k] = x
        elif k == "filter":
            if x in ("none", "cinematic", "vivid", "mono", "warm", "cool", "vintage", "dramatic"):
                out[k] = x
        elif k == "transition":
            if x in ("none", "fade", "flash"):
                out[k] = x
        elif k == "dyn_zoom":
            out[k] = int(max(0, min(3, float(x))))
        elif k in ("title_scale", "zoom", "title_y"):
            try:
                out[k] = float(x)
            except Exception:
                pass
        elif k == "lbg":
            out[k] = C.sanitize_lbg(x)
        elif k == "fl":
            out[k] = C.sanitize_fl(x)
        else:
            out[k] = bool(x)
    return out



# ---------------------------------------------------------------- títulos (3) + palabras clave en color
_STOP = set("para pero como porque cuando donde entonces tambien también todo todos esto esta este estos estas eso esos esas hacer hace hizo tiene tienen sobre desde hasta entre cada otra otro otros muy mas más menos aqui aquí ahora siempre nunca algo alguien nada ellos ella ellas ustedes nosotros that with this from have what when they them".split())


def keywords_for(title, c=None, k=2):
    """Palabras que valen la pena resaltar en rojo (nombres propios y palabras raras primero)."""
    words = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+", str(title or ""))
    scored = []
    for i, w in enumerate(words):
        lw = w.lower()
        if len(lw) < 4 or lw in _STOP:
            continue
        sc = len(lw) + (4 if (w[:1].isupper() and i > 0) else 0) + (2 if w.isupper() and len(w) > 2 else 0) + (1 if w.isdigit() else 0)
        scored.append((sc, i, lw))
    scored.sort(key=lambda x: (-x[0], x[1]))
    out = []
    for _, _, w in scored:
        if w not in out:
            out.append(w)
        if len(out) >= k:
            break
    return out


def titles3(job, c, query=""):
    import cazador
    opts = cazador.title_options(job, c, query=query, n=6)
    # 3 estilos distintos: primero los de IA, luego locales
    pick, seen = [], set()
    for o in sorted(opts, key=lambda o: 0 if o.get("ai") else 1):
        if o["title"].lower() not in seen:
            pick.append(dict(o))
            seen.add(o["title"].lower())
        if len(pick) == 3:
            break
    ai_hl = None
    if C.has_llm() and pick:
        try:
            ask = ("Para cada título elige 1 o 2 palabras CLAVE (las que más enganchan: nombre, tema o acción) para resaltarlas en rojo. "
                   'Responde SOLO un JSON: [["palabra","palabra"],["palabra"],["palabra"]] en el mismo orden. Las palabras deben aparecer tal cual en el título.')
            raw = C.call_ai(ask, [{"type": "text", "text": json.dumps([o["title"] for o in pick], ensure_ascii=False)}], 300, 40)
            ai_hl = C.extract_json(raw, "[")
        except Exception:
            ai_hl = None
    for i, o in enumerate(pick):
        hl = None
        if isinstance(ai_hl, list) and i < len(ai_hl) and isinstance(ai_hl[i], list):
            hl = C.sanitize_hl([w for w in ai_hl[i] if str(w).lower() in o["title"].lower()])
        o["hl"] = hl or keywords_for(o["title"], c)
    return pick

# ---------------------------------------------------------------- texto para publicar
NETS = {
    "tiktok": {"name": "TikTok", "max": 60, "tags": 5, "desc": 150},
    "reels": {"name": "Instagram Reels", "max": 90, "tags": 8, "desc": 200},
    "shorts": {"name": "YouTube Shorts", "max": 60, "tags": 3, "desc": 100},
}


def _words_of(c):
    return re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]{4,}", str(c.get("transcript") or c.get("title") or ""))


def post_text(job, c):
    """Descripción y hashtags por red. Con IA se adapta al contenido; sin IA, versión local."""
    p = job.get("params") or {}
    streamer = re.sub(r"\W", "", str(p.get("streamer_name") or p.get("streamer_slug") or "")).lower()
    title = str(c.get("title") or "").strip()
    base_tags = [t for t in (c.get("hashtags") or []) if isinstance(t, str)]
    try:
        import mobile_extras as _mx
        prof_tags = [re.sub(r"[^\w]", "", t).lower() for t in (_mx.profile_for(job).get("hashtags") or [])]
    except Exception:
        prof_tags = []
    res = {}
    ai = None
    if C.has_llm():
        try:
            info = {"titulo": title, "texto": str(c.get("transcript") or "")[:900], "streamer": p.get("streamer_name") or "",
                    "categoria": c.get("cat") or ""}
            ask = ("Escribe el texto para publicar este clip en 3 redes. Responde SOLO un JSON: "
                   '{"tiktok":{"desc":"…","tags":["…"]},"reels":{"desc":"…","tags":["…"]},"shorts":{"desc":"…","tags":["…"]}}. '
                   "Español natural, con gancho, sin inventar datos que no estén en el texto. tiktok: desc ≤150 caracteres y 5 tags; "
                   "reels: ≤200 y 8 tags; shorts: ≤100 y 3 tags. Tags en minúsculas, sin #.")
            raw = C.call_ai(ask, [{"type": "text", "text": json.dumps(info, ensure_ascii=False)}], 700, 60)
            ai = C.extract_json(raw, "{")
        except Exception as e:
            job["log"].append(f"Texto para publicar con IA falló: {str(e)[:90]}")
    for k, cfg in NETS.items():
        d, tags = "", []
        if isinstance(ai, dict) and isinstance(ai.get(k), dict):
            d = str(ai[k].get("desc") or "")[:cfg["desc"]]
            tags = [re.sub(r"[^\w]", "", str(t)).lower() for t in (ai[k].get("tags") or [])]
        if not d:
            d = (title or "Mira este momento")[:cfg["desc"]]
        if len([t for t in tags if t]) < 2:
            tags = list(base_tags)
        tags = [t for t in tags if t]
        extra = [streamer, "kick", "streamer", "clips", "fyp"] if k != "shorts" else [streamer, "shorts", "kick"]
        for t in prof_tags + extra:
            if t and t not in tags:
                tags.append(t)
        tags = ([t for t in prof_tags if t] + [t for t in tags if t not in prof_tags])[:cfg["tags"]]
        res[k] = {"name": cfg["name"], "desc": d, "tags": tags, "text": (d + "\n\n" + " ".join("#" + t for t in tags)).strip()}
    return res


# ---------------------------------------------------------------- varias redes de un clip ya exportado
def multired(src_path, dst_dir, base, nets, dur):
    """Crea una copia por red, recortada si pasa el límite de duración. -> [{net, file, trimmed, note}]"""
    limits = {"tiktok": 600, "reels": 90, "shorts": 60}
    out = []
    for k in nets:
        if k not in NETS:
            continue
        lim = limits[k]
        fn = f"{base}_{k}.mp4"
        args = ["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(src_path)]
        trimmed = dur > lim
        if trimmed:
            args += ["-t", str(lim), "-af", f"afade=t=out:st={lim - 0.4}:d=0.4", "-vf", f"fade=t=out:st={lim - 0.4}:d=0.4"]
        args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                 "-movflags", "+faststart", str(Path(dst_dir) / fn)]
        if not trimmed:
            args = ["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(src_path), "-c", "copy", "-movflags", "+faststart",
                    str(Path(dst_dir) / fn)]
        r = subprocess.run(args, capture_output=True, text=True, timeout=900)
        ok = r.returncode == 0 and (Path(dst_dir) / fn).is_file()
        out.append({"net": k, "name": NETS[k]["name"], "file": fn if ok else None, "trimmed": trimmed,
                    "note": ("Recortado a %d s (límite de %s)." % (lim, NETS[k]["name"])) if trimmed else ("" if ok else (r.stderr or "")[-100:])})
    return out


def init(app, clip_module, data_dir):
    global C, DATA, TPL_FILE
    from flask import jsonify, request
    C = clip_module
    DATA = Path(data_dir)
    TPL_FILE = DATA / "pc_templates.json"

    def J(jid):
        j = C.JOBS.get(jid) if hasattr(C, "JOBS") else None
        if j is None:
            raise KeyError(jid)
        return j

    @app.get("/api/pc/templates")
    def tpl_list():
        d = _tpl_load()
        return jsonify({"ok": True, "items": BUILTIN_TPL + d["items"], "by_cat": d["by_cat"]})

    @app.post("/api/pc/templates")
    def tpl_save():
        b = request.get_json(silent=True) or {}
        name = re.sub(r"\s+", " ", str(b.get("name") or "")).strip()[:40]
        v = clean_tpl_values(b.get("v"))
        if not name or not v:
            return jsonify({"error": "Ponle un nombre al estilo."}), 400
        d = _tpl_load()
        d["items"] = [x for x in d["items"] if x["name"].lower() != name.lower()]
        tid = "u_" + re.sub(r"\W", "", name.lower())[:20] + str(len(d["items"]))
        d["items"].append({"id": tid, "name": name, "builtin": False, "cat": "", "v": v})
        d["items"] = d["items"][-30:]
        _tpl_save(d)
        return jsonify({"ok": True, "id": tid, "items": BUILTIN_TPL + d["items"], "by_cat": d["by_cat"]})

    @app.delete("/api/pc/templates/<tid>")
    def tpl_del(tid):
        d = _tpl_load()
        d["items"] = [x for x in d["items"] if x["id"] != tid]
        d["by_cat"] = {k: v for k, v in d["by_cat"].items() if v != tid}
        _tpl_save(d)
        return jsonify({"ok": True, "items": BUILTIN_TPL + d["items"], "by_cat": d["by_cat"]})

    @app.post("/api/pc/templates/bycat")
    def tpl_bycat():
        b = request.get_json(silent=True) or {}
        cat, tid = str(b.get("cat") or "")[:20], str(b.get("id") or "")
        d = _tpl_load()
        if tid and tid in {x["id"] for x in BUILTIN_TPL + d["items"]}:
            d["by_cat"][cat] = tid
        else:
            d["by_cat"].pop(cat, None)
        _tpl_save(d)
        return jsonify({"ok": True, "by_cat": d["by_cat"]})

    @app.post("/api/pc/templates/apply/<jid>")
    def tpl_apply(jid):
        """Aplica un estilo a varios clips (lote). body: {id, ids:[i,...]} · si no hay ids, a todos."""
        try:
            j = J(jid)
        except KeyError:
            return jsonify({"error": "Directo no encontrado"}), 404
        b = request.get_json(silent=True) or {}
        d = _tpl_load()
        t = next((x for x in BUILTIN_TPL + d["items"] if x["id"] == b.get("id")), None)
        if not t:
            return jsonify({"error": "Ese estilo no existe."}), 404
        v = clean_tpl_values(t["v"])
        ids = set(int(x) for x in (b.get("ids") or []) if str(x).lstrip("-").isdigit())
        n = 0
        for c in j.get("clips") or []:
            if ids and c.get("i") not in ids:
                continue
            c.update(v)
            n += 1
        C.save_job(j)
        return jsonify({"ok": True, "applied": n, "v": v})

    @app.post("/api/pc/titles3/<jid>/<int:n>")
    def titles3_api(jid, n):
        try:
            j = J(jid)
        except KeyError:
            return jsonify({"error": "Directo no encontrado"}), 404
        c = C.clip_by_i(j, n)
        if not c:
            return jsonify({"error": "Clip no encontrado"}), 404
        q = str((request.get_json(silent=True) or {}).get("q") or "")
        return jsonify({"ok": True, "ai": bool(C.has_llm()), "titles": titles3(j, c, q)})

    @app.post("/api/pc/templates/applycat/<jid>")
    def tpl_applycat(jid):
        """Aplica a cada clip el estilo guardado para SU categoría."""
        try:
            j = J(jid)
        except KeyError:
            return jsonify({"error": "Directo no encontrado"}), 404
        d = _tpl_load()
        allt = {x["id"]: x for x in BUILTIN_TPL + d["items"]}
        n = 0
        for c in j.get("clips") or []:
            t = allt.get(d["by_cat"].get(str(c.get("cat") or "")))
            if t:
                c.update(clean_tpl_values(t["v"]))
                n += 1
        C.save_job(j)
        return jsonify({"ok": True, "applied": n})

    @app.post("/api/pc/post/<jid>/<int:n>")
    def post_api(jid, n):
        try:
            j = J(jid)
        except KeyError:
            return jsonify({"error": "Directo no encontrado"}), 404
        c = C.clip_by_i(j, n)
        if not c:
            return jsonify({"error": "Clip no encontrado"}), 404
        return jsonify({"ok": True, "ai": bool(C.has_llm()), "nets": post_text(j, c)})

    @app.post("/api/pc/multired/<jid>/<int:n>")
    def multired_api(jid, n):
        """Copias por red de un clip ya exportado (n = número de export)."""
        try:
            j = J(jid)
        except KeyError:
            return jsonify({"error": "Directo no encontrado"}), 404
        e = next((x for x in j.get("exports") or [] if x.get("n") == n), None)
        if not e or not e.get("file"):
            return jsonify({"error": "Ese clip todavía no está exportado."}), 404
        f = C.export_path(j, e)
        if not f.is_file():
            return jsonify({"error": "No encuentro el archivo exportado."}), 404
        nets = [x for x in (request.get_json(silent=True) or {}).get("nets", ["tiktok", "reels", "shorts"]) if x in NETS]
        outd = f.parent / "multired"
        outd.mkdir(exist_ok=True)
        dur = C._audio_dur(f) or 0
        res = multired(f, outd, Path(e["file"]).stem, nets, dur)
        for r in res:
            if r["file"]:
                r["url"] = f"/api/pc/multired_file/{jid}/{r['file']}"
        return jsonify({"ok": True, "files": res})

    @app.get("/api/pc/multired_file/<jid>/<name>")
    def multired_file(jid, name):
        from flask import send_file
        if not re.match(r"^[A-Za-z0-9_.-]{1,120}$", name):
            return jsonify({"error": "Nombre no válido"}), 400
        try:
            j = J(jid)
        except KeyError:
            return jsonify({"error": "Directo no encontrado"}), 404
        p = j["dir"] / "multired" / name
        if not p.is_file():
            for e in j.get("exports") or []:
                try:
                    q = C.export_path(j, e).parent / "multired" / name
                    if q.is_file():
                        p = q
                        break
                except Exception:
                    pass
        if not p.is_file():
            return jsonify({"error": "No existe"}), 404
        return send_file(str(p), as_attachment=True, download_name=name)
