# -*- coding: utf-8 -*-
"""SmClips Móvil v6.1 · extras
  - velocidad: modos Ahorro / Equilibrado / Rápido / Calidad, prueba de velocidad del celular (CPU vs codificador del teléfono),
    pausa por calor y batería baja
  - la IA aprende de lo que apruebas y descartas (cambia el puntaje de los candidatos y lo que se le pide a la IA)
  - Maratón de revisión (cola de clips de todos los streams) y estilo aplicado a los aprobados, con reencuadre inteligente
  - final con tu marca (se genera aquí o subes el tuyo) que se pega al final de cada clip
  - compartir directo (lista de clips listos, zip del día), ranking y clip del día
  - marcador inteligente del Directo (avisa «¿Cortar ahora?» cuando sube el audio) y avisos (eventos)
Se registra con init(app, clip, data_dir) desde pc_backend. Si algo falla aquí, el resto de la app sigue igual."""
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import threading
import time
import uuid
import zipfile
from pathlib import Path

C = None
DATA = None
BRAND_DIR = None
BRAND_FILE = None
_LOCK = threading.Lock()
HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ utilidades
def _jload(p, d):
    try:
        return json.loads(Path(p).read_text("utf-8"))
    except Exception:
        return d


def _jsave(p, v):
    try:
        tmp = str(p) + ".tmp"
        Path(tmp).write_text(json.dumps(v, ensure_ascii=False, indent=1), "utf-8")
        os.replace(tmp, p)
    except Exception:
        pass


CFG_DEFAULT = {
    "perf_mode": "auto",            # auto | ahorro | equilibrado | rapido | calidad
    "hw": False, "hw_tested": False, "hw_fail": 0, "bench": {},
    "temp_limit": 43, "temp_pause": 47,
    "style_default": "", "auto_style": True, "reframe": 1,     # reframe: 0 apagado · 1 suave · 2 fuerte
    "brand": {"enabled": False, "mode": "texto", "l1": "", "l2": "", "l3": "", "bg": "#070a14", "accent": "#2f9bff", "secs": 3},
    "marker": True, "marker_db": 9,
}


def cfg():
    d = _jload(DATA / "v61.json", {})
    out = json.loads(json.dumps(CFG_DEFAULT))
    for k, v in d.items():
        if k == "brand" and isinstance(v, dict):
            out["brand"].update(v)
        else:
            out[k] = v
    return out


def cfg_save(**kw):
    with _LOCK:
        d = cfg()
        for k, v in kw.items():
            if k == "brand":
                d["brand"].update(v)
            else:
                d[k] = v
        _jsave(DATA / "v61.json", d)
        return d


# ------------------------------------------------------------------ batería y temperatura (si el celular lo deja leer)
_TC = {"t": 0, "v": (None, None, None)}


def sensors():
    """(temperatura °C, batería %, cargando) · None si el celular no deja leerlo desde Termux."""
    if time.time() - _TC["t"] < 20:
        return _TC["v"]
    temp = cap = chg = None
    base = Path("/sys/class/power_supply/battery")
    try:
        temp = float((base / "temp").read_text().strip()) / 10.0
    except Exception:
        pass
    try:
        cap = int((base / "capacity").read_text().strip())
    except Exception:
        pass
    try:
        chg = (base / "status").read_text().strip().lower() in ("charging", "full")
    except Exception:
        pass
    if (temp is None or cap is None) and shutil.which("termux-battery-status"):
        try:
            r = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=4)
            j = json.loads(r.stdout or "{}")
            temp = float(j["temperature"]) if temp is None and j.get("temperature") is not None else temp
            cap = int(j["percentage"]) if cap is None and j.get("percentage") is not None else cap
            if chg is None and j.get("status"):
                chg = str(j["status"]).lower() in ("charging", "full")
        except Exception:
            pass
    _TC.update(t=time.time(), v=(temp, cap, chg))
    return _TC["v"]


def cores():
    return max(1, os.cpu_count() or 4)


_SOC = {}


def soc_info():
    """Nombre del procesador (por ejemplo «MediaTek mt6893») si Android lo deja leer desde Termux."""
    if _SOC:
        return _SOC
    name, mtk = "", False
    for prop in ("ro.soc.model", "ro.board.platform", "ro.hardware", "ro.soc.manufacturer"):
        try:
            v = subprocess.run(["getprop", prop], capture_output=True, text=True, timeout=3).stdout.strip()
        except Exception:
            v = ""
        if v:
            name = name or v
            if re.match(r"(?i)^(mt\d|mediatek|dimensity)", v) or "mediatek" in v.lower() or "dimensity" in v.lower():
                mtk = True
    _SOC.update(name=name, mediatek=mtk)
    return _SOC


MODES = {
    # threads, preset de destino (None = no tocar), crf extra, renders a la vez
    "ahorro": {"thr": 2, "pre": "ultrafast", "crf": 4, "par": 1},
    "equilibrado": {"thr": 0, "pre": None, "crf": 0, "par": 1},
    "rapido": {"thr": 0, "pre": "superfast", "crf": 2, "par": 2},
    "calidad": {"thr": 0, "pre": None, "crf": 0, "par": 1, "keep": True},
}
MODE_NAMES = {"ahorro": "Ahorro", "equilibrado": "Equilibrado", "rapido": "Rápido", "calidad": "Calidad"}


def effective_mode():
    m = cfg()["perf_mode"]
    if m in MODES:
        return m
    c = cfg()
    temp, cap, chg = sensors()
    if (temp is not None and temp >= c["temp_limit"]) or (cap is not None and cap <= 15 and chg is False):
        return "ahorro"
    if cores() >= 6 and (temp is None or temp < c["temp_limit"] - 2):      # celulares de 6+ núcleos (Dimensity, Snapdragon…): rápido salvo calor o batería baja
        return "rapido"
    return "equilibrado"


def apply_perf():
    """Cuántos renders a la vez según el modo y los núcleos del celular."""
    try:
        par = MODES[effective_mode()]["par"]
        if par >= 2 and cores() < 6:
            par = 1
        C.RENDER_SEM = threading.Semaphore(par)
    except Exception:
        pass


def _strip_opt(a, name, nargs=1):
    while name in a:
        i = a.index(name)
        del a[i:i + 1 + nargs]


def rewrite(args, force_cpu=False):
    """Cambia SOLO cómo se codifica: preset/CRF/hilos o el codificador de hardware. Devuelve (args, usa_hw)."""
    if "libx264" not in args:
        return args, False
    a = list(args)
    try:
        i = a.index("libx264")
    except ValueError:
        return args, False
    if i == 0 or a[i - 1] != "-c:v":
        return args, False
    c = cfg()
    mode = effective_mode()
    prm = MODES[mode]
    pre = a[a.index("-preset") + 1] if "-preset" in a and a.index("-preset") + 1 < len(a) else ""
    crf = None
    if "-crf" in a and a.index("-crf") + 1 < len(a):
        try:
            crf = float(a[a.index("-crf") + 1])
        except Exception:
            crf = None
    draft = (pre == "ultrafast" and crf is not None and crf >= 28)       # borradores y vistas previas: ya van lo más rápido posible
    if (not force_cpu) and c["hw"] and c["hw_tested"] and mode != "calidad" and not draft and crf is not None:
        kbps = int(max(1500, min(12000, 9000 - (crf - 16) * 520)))
        a[i] = "h264_mediacodec"
        _strip_opt(a, "-preset")
        _strip_opt(a, "-crf")
        _strip_opt(a, "-profile:v")
        _strip_opt(a, "-level")
        i = a.index("h264_mediacodec")
        a[i + 1:i + 1] = ["-b:v", f"{kbps}k"]
        return a, True
    if draft or prm.get("keep"):
        return a, False
    if prm["pre"] and "-preset" in a:
        order = ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow"]
        j = a.index("-preset") + 1
        cur = a[j]
        if cur in order and order.index(prm["pre"]) < order.index(cur):
            a[j] = prm["pre"]
            if crf is not None and "-crf" in a:
                k = a.index("-crf") + 1
                a[k] = str(int(crf + prm["crf"]))
    thr = prm["thr"] or (6 if cores() >= 8 else min(cores(), 8))     # 6 hilos = los núcleos grandes; los pequeños frenan
    a[i - 1:i - 1] = ["-threads", str(thr)]
    return a, False


def _thermal_wait(job):
    c = cfg()
    waited = 0
    while waited < 120:
        temp = sensors()[0]
        if temp is None or temp < c["temp_pause"] or (isinstance(job, dict) and job.get("cancel")):
            return
        try:
            if isinstance(job, dict):
                job["stage"] = f"El celular está muy caliente ({temp:.0f} °C): espero a que se enfríe…"
        except Exception:
            pass
        _TC["t"] = 0
        time.sleep(8)
        waited += 8


def _wrap_run_ffmpeg():
    orig = C.run_ffmpeg
    if getattr(orig, "_v61", False):
        return

    def run_ffmpeg(job, args, label, total=None, p0=0, p1=100):
        if "libx264" not in args:
            return orig(job, args, label, total, p0, p1)
        try:
            _thermal_wait(job)
        except Exception:
            pass
        try:
            a2, hw = rewrite(args)
        except Exception:
            a2, hw = args, False
        if not hw:
            return orig(job, a2, label, total, p0, p1)
        try:
            return orig(job, a2, label, total, p0, p1)
        except C.Cancelled:
            raise
        except RuntimeError:
            f = cfg()["hw_fail"] + 1
            cfg_save(hw_fail=f, **({"hw": False} if f >= 2 else {}))   # dos fallos seguidos: se apaga solo y vuelve a CPU
            a3, _ = rewrite(args, force_cpu=True)
            return orig(job, a3, label, total, p0, p1)
    run_ffmpeg._v61 = True
    C.run_ffmpeg = run_ffmpeg


# ------------------------------------------------------------------ prueba de velocidad
BENCH = {"state": "idle", "msg": "", "res": {}}


def _time_encode(extra, out):
    t0 = time.time()
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-f", "lavfi", "-i", "testsrc2=size=720x1280:rate=30", "-t", "6"] + extra
                       + ["-pix_fmt", "yuv420p", str(out)], capture_output=True, timeout=180)
    dt = time.time() - t0
    ok = r.returncode == 0 and Path(out).is_file() and Path(out).stat().st_size > 2000
    return ok, dt, (r.stderr or b"").decode("utf-8", "replace")[-160:]


def _bench_run():
    BENCH.update(state="run", msg="Probando con el procesador…", res={})
    tmp = DATA / "v61_bench"
    tmp.mkdir(exist_ok=True)
    try:
        ok1, t_cpu, e1 = _time_encode(["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"], tmp / "cpu.mp4")
        BENCH["msg"] = "Probando con el codificador del celular…"
        ok2, t_hw, e2 = _time_encode(["-c:v", "h264_mediacodec", "-b:v", "6000k"], tmp / "hw.mp4")
        hw_ok = bool(ok1 and ok2 and t_hw < t_cpu * 0.85)
        mode = "rapido" if cores() >= 6 else "equilibrado"
        res = {"soc": soc_info().get("name", ""), "cpu_s": round(t_cpu, 1) if ok1 else None, "hw_s": round(t_hw, 1) if ok2 else None, "hw_ok": ok2, "hw_better": hw_ok,
               "cores": cores(), "recommended": mode, "hw_err": "" if ok2 else e2.strip()[-120:]}
        cfg_save(hw=hw_ok, hw_tested=True, hw_fail=0, bench=res, perf_mode=cfg()["perf_mode"] if cfg()["perf_mode"] != "auto" else "auto")
        BENCH.update(state="done", msg="Listo", res=res)
        apply_perf()
    except Exception as e:
        BENCH.update(state="error", msg=str(e)[:160])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ la IA aprende de lo que apruebas y descartas
def affinity_factor(c, slug):
    try:
        pf = C._prefs()
        if pf["n"] < 8:
            return 1.0
        return round(0.75 + 0.5 * C._aff(c, slug, pf), 3)      # 0.75 (casi siempre lo descartas) … 1.25 (casi siempre lo apruebas)
    except Exception:
        return 1.0


def prefs_hint(slug=""):
    """Texto corto que se agrega a lo que se le pide a la IA: qué tipo de momento sueles aprobar o descartar."""
    try:
        pf = C._prefs()
        if pf["n"] < 8:
            return ""
        likes, dislikes = [], []
        for k, (ok, no) in (pf.get("cat") or {}).items():
            if ok + no >= 4:
                r = ok / float(ok + no)
                (likes if r >= 0.65 else dislikes if r <= 0.35 else []).append(f"{k} ({int(round(r * 100))}% aprobados)")
        bk = {k: v for k, v in (pf.get("bucket") or {}).items() if sum(v) >= 4}
        best_b = max(bk.items(), key=lambda kv: kv[1][0] / float(sum(kv[1])), default=None)
        if not likes and not dislikes and not best_b:
            return ""
        s = "\n\nGUSTOS DEL USUARIO (aprendidos de lo que aprueba y descarta; úsalos solo para desempatar, nunca inventes momentos):"
        if likes:
            s += "\n- Suele aprobar: " + ", ".join(likes[:4]) + "."
        if dislikes:
            s += "\n- Suele descartar: " + ", ".join(dislikes[:4]) + "."
        if best_b:
            s += f"\n- Duración que más aprueba: {best_b[0]}."
        return s
    except Exception:
        return ""


# ------------------------------------------------------------------ estilos aplicados a los aprobados
def _tpl_for(c):
    try:
        import pc_extras as PX
        d = PX._tpl_load()
        allt = {x["id"]: x for x in PX.BUILTIN_TPL + d["items"]}
        tid = d["by_cat"].get(str(c.get("cat") or "")) or cfg()["style_default"]
        t = allt.get(tid)
        return PX.clean_tpl_values(t["v"]) if t else {}
    except Exception:
        return {}


def apply_style(c):
    """Pone el estilo elegido en el clip SIN pisar lo que ya editaste tú. Devuelve True si cambió algo."""
    if c.get("styled"):
        return False
    v = dict(_tpl_for(c))
    lvl = int(cfg().get("reframe") or 0)
    if lvl >= 1:
        v["follow_face"] = True
        v["dyn_zoom"] = max(int(v.get("dyn_zoom") or 0), lvl)
    n = 0
    for k, x in v.items():
        if c.get(k) in (None, ""):
            c[k] = x
            n += 1
    c["styled"] = True
    return n > 0


# ------------------------------------------------------------------ final con tu marca
def _font():
    try:
        f = C.find_font()
        return str(f) if f else ""
    except Exception:
        return ""


def _hex(c, d):
    c = str(c or "").strip().lstrip("#")
    return c if re.fullmatch(r"[0-9a-fA-F]{6}", c) else d


def brand_status():
    b = cfg()["brand"]
    return {**b, "exists": BRAND_FILE.is_file(), "size_kb": int(BRAND_FILE.stat().st_size / 1024) if BRAND_FILE.is_file() else 0,
            "poster": "/api/pc/v61/brand/file/poster.jpg?t=%d" % (BRAND_FILE.stat().st_mtime if BRAND_FILE.is_file() else 0),
            "video": "/api/pc/v61/brand/file/final.mp4?t=%d" % (BRAND_FILE.stat().st_mtime if BRAND_FILE.is_file() else 0)}


def _poster(d=None):
    d = d or BRAND_DIR
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", "1", "-i", str(d / "final.mp4"), "-frames:v", "1", "-vf", "scale=360:-2",
                        "-q:v", "4", str(d / "poster.jpg")], capture_output=True, timeout=40)
    except Exception:
        pass


def brand_make_text(b, d=None):
    d = d or BRAND_DIR
    secs = max(2, min(5, float(b.get("secs") or 3)))
    bg, ac = _hex(b.get("bg"), "070a14"), _hex(b.get("accent"), "2f9bff")
    files = []
    for k, n in (("l1", 1), ("l2", 2), ("l3", 3)):
        p = d / f"t{n}.txt"
        p.write_text(str(b.get(k) or "").strip()[:60], "utf-8")
        files.append(p)
    logo = d / "logo.png"
    ff = _font()
    fnt = (f":fontfile='{C._ffpath(ff)}'" if ff else "")
    fd = f"{secs - 0.5:.2f}"
    v = "[0:v]"
    chain = []
    inputs = ["-f", "lavfi", "-i", f"color=c=0x{bg}:s=1080x1920:r=30:d={secs}"]
    if logo.is_file():
        inputs += ["-i", str(logo)]
        chain.append(f"[1:v]scale=420:-1[lg];{v}[lg]overlay=(W-w)/2:360[v1]")
        v = "[v1]"
    anull = len([x for x in inputs if x == "-i"])
    chain.append(f"{v}drawtext=textfile='{C._ffpath(files[0])}'{fnt}:fontcolor=white:fontsize=88:x=(w-text_w)/2:y=880[d1]")
    chain.append(f"[d1]drawtext=textfile='{C._ffpath(files[1])}'{fnt}:fontcolor=0x{ac}:fontsize=58:x=(w-text_w)/2:y=1010[d2]")
    chain.append(f"[d2]drawbox=x=(iw-320)/2:y=1110:w=320:h=8:color=0x{ac}:t=fill[d3]")
    chain.append(f"[d3]drawtext=textfile='{C._ffpath(files[2])}'{fnt}:fontcolor=white:fontsize=50:x=(w-text_w)/2:y=1190,"
                 f"fade=t=in:st=0:d=0.5,fade=t=out:st={fd}:d=0.5,format=yuv420p[vout]")
    tmp = d / "new.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-nostdin"] + inputs + ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
           "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", f"{anull}:a", "-t", f"{secs}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, timeout=120)
    if r.returncode != 0 or not tmp.is_file():
        raise RuntimeError("No pude armar el final: " + (r.stderr or b"").decode("utf-8", "replace")[-200:])
    os.replace(tmp, d / "final.mp4")
    _poster(d)


def brand_from_upload(path, kind, secs, bg, d=None):
    d = d or BRAND_DIR
    tmp = d / "new.mp4"
    bg = _hex(bg, "070a14")
    if kind == "image":
        secs = max(2, min(6, float(secs or 3)))
        cmd = ["ffmpeg", "-y", "-v", "error", "-nostdin", "-loop", "1", "-t", f"{secs}", "-i", str(path), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
               "-vf", f"scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=0x{bg},fps=30,"
                      f"fade=t=in:st=0:d=0.4,fade=t=out:st={secs - 0.4:.2f}:d=0.4,format=yuv420p", "-t", f"{secs}", "-shortest",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)]
    else:
        has_a = bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
                                    capture_output=True, text=True, timeout=30).stdout.strip())
        cmd = ["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(path)]
        if has_a:
            cmd += ["-map", "0:v:0", "-map", "0:a:0"]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
        cmd += ["-t", "8", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, timeout=240)
    if r.returncode != 0 or not tmp.is_file():
        raise RuntimeError("No pude usar ese archivo: " + (r.stderr or b"").decode("utf-8", "replace")[-200:])
    os.replace(tmp, d / "final.mp4")
    _poster(d)



# ------------------------------------------------------------------ perfiles de final por streamer (v6.2)
PROF_DIR = None
_TL = threading.local()


def _norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", t)


def profiles():
    return list((cfg().get("profiles") or []))


def _pdir(pid):
    return PROF_DIR / re.sub(r"[^a-z0-9_]", "", str(pid))[:20]


def _pfile(pid):
    return _pdir(pid) / "final.mp4"


def _match(a, b):
    return bool(a and b and (a == b or (len(a) >= 4 and len(b) >= 4 and (a.startswith(b) or b.startswith(a)))))


def job_keys(j):
    p = (j or {}).get("params") or {}
    ks = {_norm(_slug_of(j)), _norm(_name_of(j)), _norm(p.get("streamer_name")), _norm(p.get("streamer")), _norm(p.get("streamer_slug"))}
    return {k for k in ks if k}


def profile_for_job(j):
    """Perfil (con final listo y activado) que corresponde al streamer de ese stream, o None."""
    keys = job_keys(j)
    if not keys:
        return None
    for pr in profiles():
        if not pr.get("enabled", True) or not _pfile(pr.get("id")).is_file():
            continue
        names = [_norm(pr.get("name"))] + [_norm(x) for x in (pr.get("aliases") or [])]
        if any(_match(k, n) for k in keys for n in names if n):
            return pr
    return None


def prof_status(pr):
    f = _pfile(pr["id"])
    t = int(f.stat().st_mtime) if f.is_file() else 0
    return {**pr, "exists": f.is_file(), "poster": "/api/pc/v61/profiles/%s/file/poster.jpg?t=%d" % (pr["id"], t),
            "video": "/api/pc/v61/profiles/%s/file/final.mp4?t=%d" % (pr["id"], t), "has_logo": (_pdir(pr["id"]) / "logo.png").is_file()}


class _OutroProxy:
    """Hace que clip.append_outro use el final del perfil del streamer del clip (sin tocar el código original)."""
    def _f(self):
        f = getattr(_TL, "file", None)
        if f:
            return Path(f)
        return BRAND_FILE if (BRAND_FILE.is_file() and cfg()["brand"].get("enabled")) else Path("/nonexistent-final.mp4")

    def is_file(self):
        return self._f().is_file()

    def __str__(self):
        return str(self._f())

    __fspath__ = __str__


def _wrap_append_outro():
    orig = C.append_outro
    if getattr(orig, "_v62", False):
        return

    def append_outro(job, sub, cur, s, n):
        pr = profile_for_job(job)
        _TL.file = str(_pfile(pr["id"])) if pr else None
        try:
            return orig(job, sub, cur, s, n)
        finally:
            _TL.file = None
    append_outro._v62 = True
    C.append_outro = append_outro
    C.OUTRO_FILE = _OutroProxy()


SKIP_BRAND = {}      # job id -> {i,...}: clips a los que NO se les pega el final (lo pide el editor CapCut)


def _wrap_start_export():
    orig = C.start_export
    if getattr(orig, "_v61", False):
        return

    def start_export(job, items, settings, lane="bulk"):
        s = dict(settings or {})
        try:
            c = cfg()
            _sk = SKIP_BRAND.pop((job or {}).get("id"), set())
            _is = {it.get("i") for it in (items or [])}
            if (profile_for_job(job) or (c["brand"].get("enabled") and BRAND_FILE.is_file())) and not (_is and _is <= _sk):
                s["outro"] = True
            if int(c.get("reframe") or 0) >= 1:
                s["ai_reframe"] = True
                s["follow_face"] = True
        except Exception:
            pass
        return orig(job, items, s, lane)
    start_export._v61 = True
    C.start_export = start_export


# ------------------------------------------------------------------ datos para pantallas
def _jobs_live():
    return [j for j in list(C.JOBS.values()) if not j.get("trashed")]


def _slug_of(j):
    try:
        return C._streamer_of(j) or "-"
    except Exception:
        return "-"


def _name_of(j):
    slug = _slug_of(j)
    try:
        n = (C.load_streamers().get(slug) or {}).get("name")
        if n:
            return str(n)
    except Exception:
        pass
    p = j.get("params") or {}
    return str(p.get("streamer_name") or slug or "Stream")


def _thumb_url(j, c):
    return "/api/pc/v64/thumb/%s/%s" % (j["id"], c["i"])


def marathon():
    items, pf = C._review_items(False)
    groups = {}
    for it in items:
        j = C.JOBS.get(it["job"])
        if not j:
            continue
        it["dur"] = max(1.0, float(it["end"]) - float(it["start"]))
        g = groups.setdefault(it["job"], {"job": it["job"], "name": it.get("name") or _name_of(j), "n": 0, "secs": 0.0, "label": str(j.get("label") or "")[:60]})
        g["n"] += 1
        g["secs"] += it["dur"]
    return {"items": items, "groups": list(groups.values()), "pending": len(items), "learn_n": pf["n"],
            "learned": pf["n"] >= 8, "total_secs": round(sum(i["dur"] for i in items))}


def ranking(days=7):
    t_min = time.time() - days * 86400
    per, best_day, best_week = {}, None, None
    t_day = time.time() - 86400
    for j in _jobs_live():
        cr = float(j.get("created") or 0)
        if cr < t_min:
            continue
        slug = _slug_of(j)
        r = per.setdefault(slug, {"slug": slug, "name": _name_of(j), "clips": 0, "sum": 0.0, "best": None, "ok": 0, "no": 0, "done": 0})
        for c in j.get("clips", []):
            sc = int(round(float(c.get("intensity") or 0) * 10))
            r["clips"] += 1
            r["sum"] += sc
            st = c.get("pipeline")
            if st in ("approved", "exported", "published"):
                r["ok"] += 1
            elif st == "discarded":
                r["no"] += 1
            row = {"job": j["id"], "i": c["i"], "title": c.get("title") or "Clip", "score": sc, "name": r["name"], "slug": slug,
                   "thumb": _thumb_url(j, c), "cat": c.get("cat") or "", "why": str(c.get("why") or c.get("reason") or "")[:140]}
            if r["best"] is None or sc > r["best"]["score"]:
                r["best"] = row
            if best_week is None or sc > best_week["score"]:
                best_week = row
            if cr >= t_day and (best_day is None or sc > best_day["score"]):
                best_day = row
        r["done"] += sum(1 for e in j.get("exports", []) if e.get("status") == "done")
    rows = []
    for r in per.values():
        r["avg"] = int(round(r["sum"] / r["clips"])) if r["clips"] else 0
        r.pop("sum", None)
        rows.append(r)
    rows.sort(key=lambda x: (-(x["best"]["score"] if x["best"] else 0), -x["clips"]))
    return {"days": days, "streamers": rows, "best_day": best_day or best_week, "best_day_is_today": bool(best_day), "best_week": best_week,
            "total": sum(r["clips"] for r in rows)}


def _export_path(j, e):
    for cand in (e.get("gpath"), (str(j["dir"] / e["file"]) if e.get("file") else None)):
        if cand and Path(cand).is_file():
            return Path(cand)
    return None


def _caption(j, c, title):
    tags = []
    try:
        import mobile_extras as MX
        tags = list((MX.profile_for(j) or {}).get("hashtags") or [])
    except Exception:
        pass
    if not tags:
        tags = [str(t).lstrip("#") for t in (c.get("tags") or [])] if isinstance(c.get("tags"), list) else []
    tx = (title or "").strip()
    return (tx + ("\n\n" + " ".join("#" + t.lstrip("#") for t in tags[:8]) if tags else "")).strip()


def shareables(days=14):
    out = []
    t_min = time.time() - days * 86400
    for j in sorted(_jobs_live(), key=lambda x: -float(x.get("created") or 0)):
        for e in j.get("exports", []):
            if e.get("status") != "done":
                continue
            p = _export_path(j, e)
            if not p or float(e.get("created") or j.get("created") or 0) < t_min:
                continue
            c = C.clip_by_i(j, e.get("i")) or {}
            out.append({"job": j["id"], "n": e["n"], "i": e.get("i"), "title": e.get("title") or c.get("title") or "Clip", "name": _name_of(j),
                        "score": int(round(float(c.get("intensity") or 0) * 10)), "mb": round(p.stat().st_size / 1048576, 1), "dur": e.get("dur") or 0,
                        "url": "/clipfile/%s/%s" % (j["id"], e["n"]), "thumb": _thumb_url(j, c), "created": float(e.get("created") or 0),
                        "caption": _caption(j, c, e.get("title") or c.get("title"))})
    out.sort(key=lambda x: -x["created"])
    return out[:60]


# ------------------------------------------------------------------ avisos (eventos) y marcador del Directo
EV = {"list": [], "n": 0, "poll": 0.0}
HINTS = {"list": [], "n": 0, "last": 0.0, "seen": set(), "levels": []}


def _event(kind, title, text, go=""):
    with _LOCK:
        EV["n"] += 1
        EV["list"].append({"id": EV["n"], "t": int(time.time()), "kind": kind, "title": title, "text": text, "go": go})
        EV["list"] = EV["list"][-40:]
    if time.time() - EV["poll"] > 25 and shutil.which("termux-notification"):      # la app está cerrada: aviso por Termux:API si lo tienes
        try:
            subprocess.Popen(["termux-notification", "--id", "smclips", "--title", title, "--content", text, "--priority", "high"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def _watch_loop():
    seen_ready, done_n, first = set(), {}, True
    while True:
        try:
            for j in _jobs_live():
                jid = j["id"]
                if j.get("status") == "ready":
                    if jid not in seen_ready:
                        seen_ready.add(jid)
                        if not first:
                            n = len(j.get("clips") or [])
                            _event("analisis", "Tus clips están listos", f"{n} clips de {_name_of(j)}. ¿Los revisamos ahora?", "#/maraton")
                elif j.get("status") == "error" and ("e_" + jid) not in seen_ready:
                    seen_ready.add("e_" + jid)
                    if not first:
                        _event("error", "No pude analizar un stream", _name_of(j), "#/cola")
                ex = j.get("exports") or []
                done = sum(1 for e in ex if e.get("status") == "done")
                busy = any(e.get("status") in ("queued", "running") for e in ex)
                prev = done_n.get(jid)
                if prev is None:
                    done_n[jid] = done
                elif done > prev and not busy:
                    done_n[jid] = done
                    if not first:
                        _event("render", "Clips renderizados", f"{done - prev} clips de {_name_of(j)} listos para compartir.", "#/compartir")
            first = False
        except Exception:
            first = False
        time.sleep(3)


_VOL = re.compile(r"(mean_volume|max_volume):\s*(-?[\d.]+) dB")


def _seg_level(path):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=40)
    d = {k: float(v) for k, v in _VOL.findall(r.stderr or "")}
    return d.get("mean_volume"), d.get("max_volume")


def _marker_loop():
    try:
        import pc_live as PL
    except Exception:
        return
    cur_dir = None
    while True:
        try:
            time.sleep(4)
            if not PL.ST.get("run") or not cfg().get("marker", True):
                continue
            if PL.ST.get("dir") != cur_dir:                  # nuevo directo: se empieza de cero
                cur_dir = PL.ST.get("dir")
                HINTS["seen"], HINTS["levels"] = set(), []
            fs = PL._files()
            for f in fs[:-1][-3:]:                           # el último trozo todavía se está grabando
                if f.name in HINTS["seen"]:
                    continue
                HINTS["seen"].add(f.name)
                mean, mx = _seg_level(f)
                if mean is None:
                    continue
                lv = HINTS["levels"]
                base = statistics.median(lv[-40:]) if len(lv) >= 6 else None
                lv.append(mean)
                if base is not None and mean >= base + float(cfg().get("marker_db", 9)) and mean > -34 and time.time() - HINTS["last"] > 90:
                    HINTS["last"] = time.time()
                    with _LOCK:
                        HINTS["n"] += 1
                        HINTS["list"].append({"id": HINTS["n"], "t": int(time.time()), "db": round(mean, 1), "up": round(mean - base, 1)})
                        HINTS["list"] = HINTS["list"][-10:]
                    _event("pico", "¿Cortar ahora?", "Subió mucho el audio del directo. Toca para cortar.", "#/directo")
            HINTS["seen"] = {n for n in HINTS["seen"] if any(x.name == n for x in fs)}
        except Exception:
            time.sleep(5)


# ------------------------------------------------------------------ rutas
def init(app, clip, data):
    global C, DATA, BRAND_DIR, BRAND_FILE
    from flask import Response, jsonify, request, send_file
    C = clip
    DATA = Path(data)
    BRAND_DIR = DATA / "brand"
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    BRAND_FILE = BRAND_DIR / "final.mp4"
    global PROF_DIR
    PROF_DIR = BRAND_DIR / "profiles"
    PROF_DIR.mkdir(parents=True, exist_ok=True)
    try:
        C.OUTRO_FILE = BRAND_FILE            # el final de marca vive en data/ (las actualizaciones no lo tocan)
    except Exception:
        pass
    for fn in (_wrap_run_ffmpeg, _wrap_start_export, _wrap_append_outro, apply_perf):
        try:
            fn()
        except Exception as e:
            print("[SmClips v6.1] no pude activar", getattr(fn, "__name__", "?"), e)

    def err(m, code=400):
        return jsonify({"error": m}), code

    @app.post("/api/pc/v61/skipbrand")
    def v61_skipbrand():
        d = request.get_json(silent=True) or {}
        jid = str(d.get("job") or "")
        if jid not in C.JOBS:
            return err("Stream no encontrado.", 404)
        try:
            SKIP_BRAND.setdefault(jid, set()).add(int(d.get("i")))
        except Exception:
            return err("Clip no válido.")
        return jsonify({"ok": True})

    @app.get("/api/pc/v61/perf")
    def v61_perf():
        c = cfg()
        t, cap, chg = sensors()
        return jsonify({"mode": c["perf_mode"], "effective": effective_mode(), "names": MODE_NAMES, "hw": c["hw"], "hw_tested": c["hw_tested"],
                        "bench": c["bench"], "cores": cores(), "temp": t, "battery": cap, "charging": chg, "temp_limit": c["temp_limit"],
                        "par": MODES[effective_mode()]["par"] if cores() >= 6 else 1, "bench_state": BENCH["state"], "bench_msg": BENCH["msg"],
                        "soc": soc_info().get("name", ""), "mediatek": bool(soc_info().get("mediatek"))})

    @app.post("/api/pc/v61/perf")
    def v61_perf_set():
        d = request.get_json(silent=True) or {}
        m = d.get("mode")
        if m not in ("auto", "ahorro", "equilibrado", "rapido", "calidad"):
            return err("Modo no válido.")
        kw = {"perf_mode": m}
        if d.get("hw") is not None and cfg()["hw_tested"]:
            kw["hw"] = bool(d["hw"])
        cfg_save(**kw)
        apply_perf()
        return jsonify({"ok": True})

    @app.post("/api/pc/v61/bench")
    def v61_bench():
        if BENCH["state"] == "run":
            return jsonify({"ok": True, "state": "run"})
        threading.Thread(target=_bench_run, daemon=True).start()
        return jsonify({"ok": True, "state": "run"})

    @app.get("/api/pc/v61/bench")
    def v61_bench_state():
        return jsonify(BENCH)

    @app.get("/api/pc/v61/style")
    def v61_style():
        c = cfg()
        return jsonify({"style_default": c["style_default"], "auto_style": c["auto_style"], "reframe": c["reframe"], "marker": c["marker"],
                        "marker_db": c["marker_db"], "brand": brand_status()})

    @app.post("/api/pc/v61/style")
    def v61_style_set():
        d = request.get_json(silent=True) or {}
        kw = {}
        if "style_default" in d:
            kw["style_default"] = str(d["style_default"] or "")[:40]
        if "auto_style" in d:
            kw["auto_style"] = bool(d["auto_style"])
        if "reframe" in d:
            kw["reframe"] = max(0, min(2, int(d["reframe"])))
        if "marker" in d:
            kw["marker"] = bool(d["marker"])
        if "marker_db" in d:
            kw["marker_db"] = max(5, min(16, float(d["marker_db"])))
        cfg_save(**kw)
        return jsonify({"ok": True})

    @app.get("/api/pc/v61/marathon")
    def v61_marathon():
        return jsonify(marathon())

    @app.post("/api/pc/v61/swipe")
    def v61_swipe():
        """Igual que /api/swipe; si apruebas, además le pone el estilo elegido (sin pisar lo que ya editaste)."""
        d = request.get_json(silent=True) or {}
        r = C.api_swipe()
        try:
            if d.get("action") == "approve" and cfg()["auto_style"]:
                j = C.get_job(str(d.get("job") or ""))
                c = C.clip_by_i(j, int(d.get("i")))
                if c and apply_style(c):
                    C.save_job(j)
        except Exception:
            pass
        return r

    @app.post("/api/pc/v61/render_approved")
    def v61_render():
        try:
            if cfg()["auto_style"]:
                for j in _jobs_live():
                    ch = False
                    for c in j.get("clips", []):
                        if C.default_pipeline_status(c, j) == "approved":
                            ch = apply_style(c) or ch
                    if ch:
                        C.save_job(j)
        except Exception:
            pass
        return C.api_render_approved()

    @app.post("/api/pc/v61/fav")
    def v61_fav():
        d = request.get_json(silent=True) or {}
        j = C.get_job(str(d.get("job") or ""))
        c = C.clip_by_i(j, int(d.get("i")))
        if not c:
            return err("Ese clip ya no existe.", 404)
        c["fav_v61"] = not c.get("fav_v61")
        C.save_job(j)
        return jsonify({"ok": True, "fav": c["fav_v61"]})

    @app.get("/api/pc/v61/ranking")
    def v61_ranking():
        return jsonify(ranking(int(max(1, min(60, float(request.args.get("days") or 7))))))

    @app.get("/api/pc/v61/shareables")
    def v61_share():
        return jsonify({"items": shareables()})

    @app.get("/api/pc/v61/zip")
    def v61_zip():
        days = 1 if request.args.get("d") != "7" else 7
        t_min = time.time() - days * 86400
        buf, n, txt = io.BytesIO(), 0, []
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            for j in _jobs_live():
                for e in j.get("exports", []):
                    if e.get("status") != "done" or float(e.get("created") or 0) < t_min:
                        continue
                    p = _export_path(j, e)
                    if not p:
                        continue
                    c = C.clip_by_i(j, e.get("i")) or {}
                    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(e.get("title") or "clip")).strip("_")[:40] or "clip"
                    nm = f"{n + 1:02d}_{safe}.mp4"
                    z.write(str(p), nm)
                    txt.append(f"{nm}\n{_caption(j, c, e.get('title') or c.get('title'))}\n")
                    n += 1
            z.writestr("publicar.txt", "\n".join(txt) if txt else "Sin clips.")
        if not n:
            return err("Hoy no hay clips renderizados para guardar.", 404)
        buf.seek(0)
        return send_file(buf, mimetype="application/zip", as_attachment=True, download_name="SmClips-clips-%s.zip" % time.strftime("%Y%m%d"))

    # ---- final de marca
    @app.get("/api/pc/v61/brand")
    def v61_brand():
        return jsonify(brand_status())

    @app.post("/api/pc/v61/brand")
    def v61_brand_make():
        d = request.get_json(silent=True) or {}
        b = {k: str(d.get(k) or "")[:60] for k in ("l1", "l2", "l3")}
        b.update(bg=_hex(d.get("bg"), "070a14"), accent=_hex(d.get("accent"), "2f9bff"), secs=max(2, min(5, float(d.get("secs") or 3))), mode="texto")
        cfg_save(brand=b)
        try:
            brand_make_text(cfg()["brand"])
        except Exception as e:
            return err(str(e))
        cfg_save(brand={"enabled": True})
        return jsonify(brand_status())

    @app.post("/api/pc/v61/brand/enable")
    def v61_brand_enable():
        d = request.get_json(silent=True) or {}
        if d.get("on") and not BRAND_FILE.is_file():
            return err("Primero crea o sube tu final.")
        cfg_save(brand={"enabled": bool(d.get("on"))})
        return jsonify(brand_status())

    @app.post("/api/pc/v61/brand/upload")
    def v61_brand_upload():
        f = request.files.get("file")
        kind = request.form.get("kind") or "video"
        if not f:
            return err("No llegó el archivo.")
        ext = (Path(f.filename or "").suffix or ".bin").lower()[:6]
        if kind == "logo":
            if ext not in (".png", ".jpg", ".jpeg", ".webp"):
                return err("El logo debe ser una imagen PNG o JPG.")
            f.save(str(BRAND_DIR / "logo.png"))
            try:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(BRAND_DIR / "logo.png"), "-vf", "scale=600:-1:force_original_aspect_ratio=decrease",
                                str(BRAND_DIR / "logo_s.png")], capture_output=True, timeout=30)
                if (BRAND_DIR / "logo_s.png").is_file():
                    os.replace(BRAND_DIR / "logo_s.png", BRAND_DIR / "logo.png")
            except Exception:
                pass
            return jsonify(brand_status())
        src = BRAND_DIR / ("up" + ext)
        f.save(str(src))
        try:
            if src.stat().st_size > 80 * 1048576:
                raise RuntimeError("El archivo pesa demasiado (máximo 80 MB).")
            brand_from_upload(src, "image" if ext in (".png", ".jpg", ".jpeg", ".webp") else "video", request.form.get("secs") or 3, request.form.get("bg"))
        except Exception as e:
            return err(str(e))
        finally:
            src.unlink(missing_ok=True)
        cfg_save(brand={"enabled": True, "mode": "archivo"})
        return jsonify(brand_status())

    @app.post("/api/pc/v61/brand/logo_clear")
    def v61_brand_logo_clear():
        (BRAND_DIR / "logo.png").unlink(missing_ok=True)
        return jsonify(brand_status())

    @app.delete("/api/pc/v61/brand")
    def v61_brand_del():
        BRAND_FILE.unlink(missing_ok=True)
        (BRAND_DIR / "poster.jpg").unlink(missing_ok=True)
        cfg_save(brand={"enabled": False})
        return jsonify(brand_status())

    @app.get("/api/pc/v61/brand/file/<name>")
    def v61_brand_file(name):
        p = {"final.mp4": BRAND_FILE, "poster.jpg": BRAND_DIR / "poster.jpg"}.get(name)
        if not p or not p.is_file():
            return err("No hay archivo.", 404)
        return send_file(str(p), mimetype="video/mp4" if name.endswith(".mp4") else "image/jpeg", conditional=True)

    # ---- perfiles de final por streamer (v6.2)
    def _pget(pid):
        return next((x for x in profiles() if x.get("id") == pid), None)

    def _psave(lst):
        cfg_save(profiles=lst)

    @app.get("/api/pc/v61/profiles")
    def v61_profiles():
        known = []
        try:
            seen = set()
            for j in _jobs_live():
                nm = _name_of(j)
                if nm and _norm(nm) not in seen and nm != "-":
                    seen.add(_norm(nm)); known.append(nm)
        except Exception:
            pass
        return jsonify({"items": [prof_status(x) for x in profiles()], "known": known[:40]})

    @app.get("/api/pc/v61/profiles/for/<jid>")
    def v61_profile_for(jid):
        j = C.JOBS.get(jid)
        if not j:
            return err("Stream no encontrado.", 404)
        pr = profile_for_job(j)
        return jsonify({"profile": prof_status(pr) if pr else None, "streamer": _name_of(j),
                        "general": bool(cfg()["brand"].get("enabled") and BRAND_FILE.is_file())})

    @app.post("/api/pc/v61/profiles")
    def v61_profile_save():
        d = request.get_json(silent=True) or {}
        name = str(d.get("name") or "").strip()[:50]
        if not name:
            return err("Escribe el nombre del streamer (como sale en tus clips).")
        lst = profiles()
        pr = _pget(str(d.get("id") or ""))
        if not pr:
            if any(_norm(x.get("name")) == _norm(name) for x in lst):
                return err("Ya tienes un perfil para ese streamer.")
            if len(lst) >= 30:
                return err("Máximo 30 perfiles.")
            pr = {"id": "p" + uuid.uuid4().hex[:8], "enabled": True}
            lst.append(pr)
        pr["name"] = name
        pr["aliases"] = [str(x).strip()[:50] for x in (d.get("aliases") or []) if str(x).strip()][:6]
        pr.update({k: str(d.get(k) or pr.get(k) or "")[:60] for k in ("l1", "l2", "l3")})
        pr["bg"] = _hex(d.get("bg") or pr.get("bg"), "070a14")
        pr["accent"] = _hex(d.get("accent") or pr.get("accent"), "2f9bff")
        pr["secs"] = max(2, min(5, float(d.get("secs") or pr.get("secs") or 3)))
        _pdir(pr["id"]).mkdir(parents=True, exist_ok=True)
        if d.get("make"):
            if not (pr.get("l1") or pr.get("l2") or pr.get("l3")):
                return err("Escribe al menos una línea de texto para crear el final.")
            try:
                brand_make_text(pr, _pdir(pr["id"]))
            except Exception as e:
                return err(str(e))
            pr["mode"] = "texto"
            pr["enabled"] = True
        _psave(lst)
        return jsonify(prof_status(pr))

    @app.post("/api/pc/v61/profiles/<pid>/upload")
    def v61_profile_upload(pid):
        pr = _pget(pid)
        if not pr:
            return err("Perfil no encontrado.", 404)
        d = _pdir(pid)
        d.mkdir(parents=True, exist_ok=True)
        f = request.files.get("file")
        kind = request.form.get("kind") or "video"
        if not f:
            return err("No llegó el archivo.")
        ext = (Path(f.filename or "").suffix or ".bin").lower()[:6]
        if kind == "logo":
            if ext not in (".png", ".jpg", ".jpeg", ".webp"):
                return err("El logo debe ser una imagen PNG o JPG.")
            f.save(str(d / "logo.png"))
            return jsonify(prof_status(pr))
        src = d / ("up" + ext)
        f.save(str(src))
        try:
            if src.stat().st_size > 80 * 1048576:
                raise RuntimeError("El archivo pesa demasiado (máximo 80 MB).")
            brand_from_upload(src, "image" if ext in (".png", ".jpg", ".jpeg", ".webp") else "video", request.form.get("secs") or 3, request.form.get("bg") or pr.get("bg"), d)
        except Exception as e:
            return err(str(e))
        finally:
            src.unlink(missing_ok=True)
        lst = profiles()
        for x in lst:
            if x.get("id") == pid:
                x["mode"], x["enabled"] = "archivo", True
        _psave(lst)
        return jsonify(prof_status(_pget(pid)))

    @app.post("/api/pc/v61/profiles/<pid>/enable")
    def v61_profile_enable(pid):
        d = request.get_json(silent=True) or {}
        lst = profiles()
        for x in lst:
            if x.get("id") == pid:
                if d.get("on") and not _pfile(pid).is_file():
                    return err("Primero crea o sube el final de este perfil.")
                x["enabled"] = bool(d.get("on"))
        _psave(lst)
        return jsonify({"ok": True})

    @app.delete("/api/pc/v61/profiles/<pid>")
    def v61_profile_del(pid):
        _psave([x for x in profiles() if x.get("id") != pid])
        try:
            shutil.rmtree(_pdir(pid), ignore_errors=True)
        except Exception:
            pass
        return jsonify({"ok": True})

    @app.get("/api/pc/v61/profiles/<pid>/file/<name>")
    def v61_profile_file(pid, name):
        p = {"final.mp4": _pfile(pid), "poster.jpg": _pdir(pid) / "poster.jpg"}.get(name)
        if not p or not p.is_file():
            return err("No hay archivo.", 404)
        return send_file(str(p), mimetype="video/mp4" if name.endswith(".mp4") else "image/jpeg", conditional=True)

    # ---- avisos y marcador del Directo
    @app.get("/api/pc/v61/events")
    def v61_events():
        EV["poll"] = time.time()
        since = int(request.args.get("since") or 0)
        with _LOCK:
            items = [e for e in EV["list"] if e["id"] > since]
        return jsonify({"items": items, "last": EV["n"]})

    @app.get("/api/pc/v61/live/hint")
    def v61_hint():
        since = int(request.args.get("since") or 0)
        with _LOCK:
            items = [h for h in HINTS["list"] if h["id"] > since]
        return jsonify({"items": items, "last": HINTS["n"], "on": bool(cfg().get("marker", True))})

    @app.get("/api/pc/v61/info")
    def v61_info():
        return jsonify({"ok": True, "version": "6.1"})

    def _auto_bench():
        try:
            if not cfg()["hw_tested"] and BENCH["state"] != "run":
                _bench_run()
        except Exception:
            pass
    if not cfg()["hw_tested"]:
        t = threading.Timer(30, _auto_bench)      # primera vez: mide solo, sin que toques nada; si el hardware gana, queda activado
        t.daemon = True
        t.start()
    threading.Thread(target=_watch_loop, daemon=True).start()
    threading.Thread(target=_marker_loop, daemon=True).start()
