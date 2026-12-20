# -*- coding: utf-8 -*-
"""SmClips Móvil v6.0 · extras
  - títulos por tema («NOMBRE habla sobre X») + control anti-copia
  - perfiles por streamer (nombre, tono, hashtags, groserías propias)
  - portada con título, limpieza automática, salud del sistema, novedades, cola de trabajo, registro para soporte
Se registra con init(app, clip, data_dir) desde pc_backend."""
import io
import json
import re
import shutil
import subprocess
import threading
import time
import unicodedata
from pathlib import Path

C = None
DATA = None
_LOCK = threading.Lock()
HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ títulos por tema
_STOP = set("""el la los las un una unos unas de del al a y o u e en con por para sin sobre entre hacia desde hasta que como cuando donde
quien cual cuyo es son era eran fue fueron ser estar esta este esto estos estas esa ese eso esos esas aqui alli ahi ya muy mas menos pero
porque pues si no ni se me te le lo les nos mi tu su mis tus sus yo vos usted ustedes nosotros ellos ellas hay haber tiene tienen tener
hace hacen hacer dice dicen decir voy vas va vamos van tambien solo todo toda todos todas algo nada bien mal aca asi entonces bueno
ahora siempre nunca mucho muchos poco cosa cosas gente parce bro hermano oye mira vea dale eh ey uh jaja jajaja""".split())
_VERBS = {"polemica": "discute sobre", "pelea": "discute sobre", "epico": "reacciona a", "hype": "reacciona a",
          "risas": "habla entre risas de", "risa": "habla entre risas de", "fail": "se equivoca con", "fracaso": "se equivoca con",
          "terror": "se asusta con", "susto": "se asusta con"}


def _norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


def _toks(t):
    return re.findall(r"[a-z0-9ñ]+", _norm(t))


def topic_title(name, transcript, cat=""):
    """Titular de tema sin IA a partir de la transcripción. Devuelve '' si no hay un tema claro."""
    name = str(name or "").strip()
    tr = re.sub(r"\s+", " ", str(transcript or "")).strip()
    if not name or len(tr.split()) < 12:
        return ""
    nname = set(_toks(name))
    # 1) nombres propios (palabras con mayúscula que no abren frase)
    props = {}
    for sent in re.split(r"(?<=[.!?¡¿])\s+", tr):
        ws = re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ][\wÁÉÍÓÚÑáéíóúñ]+", sent)
        for w in ws[1:]:
            if w[0].isupper() and _norm(w) not in _STOP and _norm(w) not in nname and len(w) >= 3:
                props[w] = props.get(w, 0) + 1
    topic = ""
    if props:
        best = sorted(props.items(), key=lambda kv: (-kv[1], -len(kv[0])))[0]
        topic = best[0]
    # 2) palabras de contenido repetidas
    if not topic:
        cnt = {}
        for w in _toks(tr):
            if len(w) >= 5 and w not in _STOP and w not in nname:
                cnt[w] = cnt.get(w, 0) + 1
        top = [w for w, n in sorted(cnt.items(), key=lambda kv: (-kv[1], -len(kv[0]))) if n >= 2][:2]
        if not top:
            return ""
        topic = " y ".join(top)
    verb = _VERBS.get(_norm(cat), "habla sobre")
    t = f"{name} {verb} {topic}"
    return t[:70]


def copies_speech(title, speech):
    """True si el título repite tramos seguidos de lo que se dijo (en vez de resumir el tema)."""
    tt = _toks(title)
    sp = _toks(speech)
    if len(tt) < 4 or not sp:
        return False
    joined = " " + " ".join(sp) + " "
    for i in range(len(tt) - 3):
        if " " + " ".join(tt[i:i + 4]) + " " in joined:
            return True
    spset = set(sp)
    content = [w for w in tt if len(w) >= 4 and w not in _STOP]
    if len(content) >= 5 and sum(1 for w in content if w in spset) / len(content) >= 0.85:
        return True
    return False


# ------------------------------------------------------------------ utilidades de archivo
def _jload(p, d):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def _jsave(p, v):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


# ------------------------------------------------------------------ perfiles por streamer
def _slug(s):
    return re.sub(r"[^a-z0-9_]+", "", _norm(s).replace(" ", "_"))[:40]


def profiles():
    return _jload(DATA / "streamer_profiles.json", {})


def profile_for(job):
    """Perfil del streamer de un trabajo (o {})."""
    p = job.get("params") or {}
    ps = profiles()
    for k in (p.get("streamer_slug"), p.get("streamer"), p.get("streamer_name")):
        if k and _slug(k) in ps:
            return ps[_slug(k)]
    return {}


def apply_streamer_censor(job):
    """Suma las groserías propias del streamer a las globales (se llama antes de renderizar)."""
    try:
        pf = profile_for(job)
        cen = getattr(C, "CEN", None)
        if not cen or not hasattr(cen, "set_custom"):
            return
        g = C.censor_dic_load()
        cen.set_custom(list(g["words"]) + list(pf.get("censor") or []), list(g["allowed"]) + list(pf.get("allowed") or []))
    except Exception:
        pass


# ------------------------------------------------------------------ limpieza automática
def clean_cfg():
    d = _jload(DATA / "limpieza.json", {})
    return {"days": int(d.get("days", 0) or 0), "keep_fav": bool(d.get("keep_fav", True))}


def clean_run(days=None, dry=False):
    """Borra trabajos más viejos que `days` días. Se salva lo que tenga clips publicados o marcados, y lo que esté en proceso."""
    cfg = clean_cfg()
    days = cfg["days"] if days is None else int(days)
    if days <= 0:
        return {"deleted": 0, "freed_mb": 0, "items": []}
    cutoff = C.now() - days * 86400
    items, freed = [], 0
    for jid, j in list(C.JOBS.items()):
        try:
            if j.get("created", 0) >= cutoff or j.get("status") == "running":
                continue
            if any(e.get("status") in ("running", "pending", "queued") for e in j.get("exports") or []):
                continue
            if cfg["keep_fav"] and (j.get("keep") or j.get("fav") or any(c.get("published") or c.get("pipeline") == "published" for c in j.get("clips") or [])):
                continue
            size = 0
            try:
                size = sum(f.stat().st_size for f in Path(j["dir"]).rglob("*") if f.is_file())
            except Exception:
                pass
            items.append({"id": jid, "label": j.get("label", ""), "mb": round(size / 1e6)})
            freed += size
            if not dry:
                C.delete_job(jid)
        except Exception:
            continue
    return {"deleted": 0 if dry else len(items), "freed_mb": round(freed / 1e6), "items": items}


def start_cleanup_loop():
    def loop():
        time.sleep(90)
        while True:
            try:
                if clean_cfg()["days"] > 0:
                    r = clean_run()
                    if r["deleted"]:
                        C.logx("info", "limpieza", f"Limpieza automática: {r['deleted']} trabajos, {r['freed_mb']} MB")
            except Exception as e:
                try:
                    C.logx("error", "limpieza", str(e)[:120])
                except Exception:
                    pass
            time.sleep(6 * 3600)
    threading.Thread(target=loop, daemon=True).start()


# ------------------------------------------------------------------ portada con título
def make_cover(job, c, text, t=None, style="barra"):
    """Imagen vertical 1080x1920 con un fotograma del clip y el título encima. Devuelve el nombre del archivo."""
    from PIL import Image, ImageDraw, ImageFont
    a, b = float(c.get("start") or 0), float(c.get("end") or 0)
    t = float(t) if t is not None else float(c.get("cover_t") or (a + (b - a) * 0.4))
    src = job["dir"] / (job.get("orig") or "")
    if not (job.get("orig") and src.is_file() and not job.get("base_offset")):
        src = job["dir"] / job["low"]
    raw = job["dir"] / f"_pf_{c['i']}.jpg"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1", "-q:v", "2",
                        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", str(raw)], capture_output=True, timeout=60)
    if r.returncode or not raw.is_file():
        raise RuntimeError("No pude sacar el fotograma")
    im = Image.open(raw).convert("RGB")
    W, H = im.size
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(int(H * 0.52), H):                       # degradado oscuro abajo para que se lea
        d.line([(0, y), (W, y)], fill=(0, 0, 0, int(215 * (y - H * 0.52) / (H * 0.48))))
    im = Image.alpha_composite(im.convert("RGBA"), ov)
    d = ImageDraw.Draw(im)
    font = None
    for fp in [getattr(C, "TITLE_FONT", None), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/system/fonts/Roboto-Black.ttf", "/system/fonts/Roboto-Bold.ttf", "/system/fonts/DroidSans-Bold.ttf"]:
        try:
            if fp and Path(str(fp)).is_file():
                font = str(fp)
                break
        except Exception:
            pass
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    text = re.sub(EMOJI_STRIP, "", text).strip() or "Momento del directo"
    size = 92
    while size >= 46:
        f = ImageFont.truetype(font, size) if font else ImageFont.load_default()
        lines, cur = [], ""
        for w in text.split():
            test = (cur + " " + w).strip()
            if d.textlength(test, font=f) <= W - 140:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        if len(lines) <= 4:
            break
        size -= 8
    lh = int(size * 1.18)
    y0 = int(H * 0.80) - lh * len(lines) // 2
    for k, ln in enumerate(lines):
        x = (W - d.textlength(ln, font=f)) // 2
        y = y0 + k * lh
        d.text((x, y), ln, font=f, fill=(255, 255, 255, 255), stroke_width=max(4, size // 14), stroke_fill=(0, 0, 0, 255))
    name = f"portada_{c['i']}.jpg"
    im.convert("RGB").save(job["dir"] / name, "JPEG", quality=92)
    raw.unlink(missing_ok=True)
    return name


EMOJI_STRIP = r"[\U00010000-\U0010ffff☀-➿️]"


# ------------------------------------------------------------------ salud / soporte
def health():
    out = {"version": None, "checks": []}
    try:
        import pc_backend
        out["version"] = pc_backend.VERSION
    except Exception:
        pass
    ok = bool(shutil.which("ffmpeg"))
    out["checks"].append({"id": "ffmpeg", "ok": ok, "label": "Editor de video (ffmpeg)", "fix": "" if ok else "En Termux: pkg install ffmpeg"})
    try:
        du = shutil.disk_usage(str(DATA))
        gb = du.free / 1e9
        out["free_gb"] = round(gb, 1)
        out["checks"].append({"id": "disk", "ok": gb >= 2, "label": f"Espacio libre: {gb:.1f} GB",
                              "fix": "" if gb >= 2 else "Libera espacio o activa la limpieza automática"})
    except Exception:
        pass
    llm = stt = False
    try:
        llm, stt = bool(C.has_llm()), bool(C.has_stt())
    except Exception:
        pass
    out["checks"].append({"id": "llm", "ok": llm, "label": "IA para títulos (Gemini)", "fix": "" if llm else "Pon tu clave en Claves de IA"})
    out["checks"].append({"id": "stt", "ok": stt, "label": "IA para pasar voz a texto (Groq)", "fix": "" if stt else "Pon tu clave en Claves de IA"})
    out["ok"] = all(x["ok"] for x in out["checks"])
    return out


def errlog(n=60):
    p = DATA / "server.log"
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
    except Exception:
        lines = []
    txt = "\n".join(lines)
    txt = re.sub(r"(AIza[\w-]{20,}|gsk_[\w]{20,}|sk-[\w-]{20,}|Bearer\s+[\w.-]{20,})", "[clave oculta]", txt)
    return txt


def queue_state():
    """Todo lo que se está haciendo ahora: descargas/análisis y exportaciones, con progreso."""
    items = []
    for jid, j in list(C.JOBS.items()):
        if j.get("trashed"):
            continue
        if j.get("status") not in ("done", "error", "cancelled", "ready", "idle", None):
            items.append({"kind": "job", "job": jid, "label": j.get("label") or "Stream", "status": j.get("status"),
                          "progress": round(float(j.get("progress") or 0)), "msg": str(j.get("message") or j.get("stage") or "")[:80]})
        for e in j.get("exports") or []:
            if e.get("status") in ("pending", "queued", "running", "rendering"):
                items.append({"kind": "export", "job": jid, "n": e.get("n"), "label": (e.get("title") or j.get("label") or "Clip")[:60],
                              "status": e.get("status"), "progress": round(float(e.get("progress") or 0)), "eta": e.get("eta")})
    return items


# ------------------------------------------------------------------ rutas
def init(app, clip, data):
    global C, DATA
    from flask import jsonify, request, send_file
    C = clip
    DATA = Path(data)

    @app.get("/api/pc/health")
    def mx_health():
        return jsonify(health())

    @app.get("/api/pc/errlog")
    def mx_errlog():
        return jsonify({"text": errlog(int(request.args.get("n", 60) or 60))})

    @app.get("/api/pc/novedades")
    def mx_news():
        return jsonify(_jload(HERE / "novedades.json", {"version": "", "items": []}))

    @app.get("/api/pc/cola")
    def mx_queue():
        return jsonify({"items": queue_state()})

    @app.get("/api/pc/perfiles")
    def mx_prof_get():
        return jsonify({"profiles": profiles()})

    @app.post("/api/pc/perfiles")
    def mx_prof_set():
        d = request.get_json(silent=True) or {}
        name = str(d.get("name") or "").strip()[:60]
        sl = _slug(d.get("slug") or name)
        if not name or not sl:
            return jsonify({"error": "Pon el nombre del streamer."}), 400

        def lst(v, n=60):
            if isinstance(v, str):
                v = re.split(r"[,\n]", v)
            out = []
            for x in v or []:
                x = str(x).strip().lstrip("#")[:40]
                if x and x.lower() not in [y.lower() for y in out]:
                    out.append(x)
            return out[:n]
        with _LOCK:
            ps = profiles()
            ps[sl] = {"name": name, "tone": str(d.get("tone") or "")[:200], "hashtags": lst(d.get("hashtags"), 12),
                      "censor": lst(d.get("censor"), 200), "allowed": lst(d.get("allowed"), 200)}
            _jsave(DATA / "streamer_profiles.json", ps)
        return jsonify({"ok": True, "profiles": ps})

    @app.delete("/api/pc/perfiles/<slug>")
    def mx_prof_del(slug):
        with _LOCK:
            ps = profiles()
            ps.pop(_slug(slug), None)
            _jsave(DATA / "streamer_profiles.json", ps)
        return jsonify({"ok": True, "profiles": ps})

    @app.get("/api/pc/limpieza")
    def mx_clean_get():
        cfg = clean_cfg()
        cfg["preview"] = clean_run(dry=True) if cfg["days"] else {"deleted": 0, "freed_mb": 0, "items": []}
        return jsonify(cfg)

    @app.post("/api/pc/limpieza")
    def mx_clean_set():
        d = request.get_json(silent=True) or {}
        cfg = {"days": max(0, min(365, int(d.get("days", 0) or 0))), "keep_fav": bool(d.get("keep_fav", True))}
        _jsave(DATA / "limpieza.json", cfg)
        if d.get("run"):
            return jsonify({"ok": True, "result": clean_run(cfg["days"] or None)})
        return jsonify({"ok": True})

    @app.post("/api/pc/portada/<jid>/<int:i>")
    def mx_cover(jid, i):
        j = C.get_job(jid)
        c = C.clip_by_i(j, i)
        if not c:
            return jsonify({"error": "Clip no encontrado"}), 404
        d = request.get_json(silent=True) or {}
        try:
            name = make_cover(j, c, d.get("text") or c.get("title") or "", d.get("t"))
        except Exception as e:
            return jsonify({"error": str(e)[:160]}), 500
        return jsonify({"ok": True, "url": f"/api/pc/portada_file/{jid}/{name}?v={int(time.time())}", "name": name})

    @app.get("/api/pc/portada_file/<jid>/<name>")
    def mx_cover_file(jid, name):
        if not re.fullmatch(r"portada_\d+\.jpg", name):
            return jsonify({"error": "no"}), 404
        j = C.get_job(jid)
        p = j["dir"] / name
        if not p.is_file():
            return jsonify({"error": "no"}), 404
        return send_file(str(p), mimetype="image/jpeg", max_age=0, as_attachment=bool(request.args.get("dl")), download_name=name)
