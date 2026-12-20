# -*- coding: utf-8 -*-
"""
pc_backend.py · Extras de la app de PC (SmClips para Windows)

  · Licencia: la PC pide la key una sola vez; el servidor (app del celular) dice si la cuenta está activa o suspendida.
  · Aceleración por GPU (NVENC / QuickSync / AMF) en todos los renders de FFmpeg, con vuelta automática a CPU si falla.
  · Favoritos y etiquetas, estilos de un clic, "Clips de hoy" para YouTube / Twitch / Kick, copia de seguridad automática,
    actualización automática, preferencias (tema, cuadrícula).

Se engancha con una sola línea al final de clip.py:  pc_backend.init(app, sys.modules[__name__])
"""
import hashlib
import io
import json
import os
import platform
import re
import shutil
import subprocess as _real_sp
import hmac
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
import zipfile
from pathlib import Path

from flask import Response, jsonify, redirect, request

VERSION = "6.7"
SUPPORT_WA = "573107245124"
GRACE_OFFLINE = 90 * 86400         # servidor apagado / sin internet: quien YA activó sigue entrando hasta 90 días desde la última comprobación buena
BASE = Path(__file__).resolve().parent

S = {"clip": None, "data": None, "lic": {}, "status": {}, "gpu": {"enc": None, "name": "CPU", "tested": False}, "prefs": {}}
_LOCK = threading.Lock()


# ------------------------------------------------------------------ utilidades
def _jload(p, d):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def _jsave(p, obj):
    p = Path(p)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


_MID = []


def machine_id():
    """Identificador estable del equipo: en Windows el MachineGuid del sistema (no cambia al conectar/quitar adaptadores de red)."""
    if _MID:
        return _MID[0]
    raw = ""
    try:
        if os.name == "nt":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
                raw = str(winreg.QueryValueEx(k, "MachineGuid")[0])
        else:
            for f in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
                if os.path.exists(f):
                    raw = open(f).read().strip()
                    break
    except Exception:
        raw = ""
    if not raw:
        # Android/Termux no tiene machine-id y uuid.getnode() puede cambiar en cada arranque (MAC aleatoria):
        # se crea una ID propia una sola vez y se guarda, para que la key no se «desactive» sola.
        try:
            f = Path.home() / ".smclips_movil_id"
            raw = f.read_text().strip() if f.exists() else ""
            if len(raw) < 16:
                raw = uuid.uuid4().hex
                f.write_text(raw)
        except Exception:
            raw = f"{uuid.getnode()}|{platform.node()}|{platform.machine()}"
    _MID.append(hashlib.sha256(("smclips|" + raw).encode()).hexdigest()[:32])
    return _MID[0]


def _http(url, payload=None, timeout=12):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "SmClips-PC"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


# ------------------------------------------------------------------ licencia
# Seguridad: la app SOLO cree en respuestas firmadas (RSA) por tu servidor. La clave pública y la dirección del servidor
# viajan compiladas dentro del .exe (lic_pub.py), así que cambiar licencia.json o apuntar a un servidor falso no sirve.
import base64 as _b64

try:
    import lic_pub as _pub
except Exception:           # sin clave pública no hay forma de validar: nunca queda activa
    _pub = None
_DI = bytes.fromhex("3031300d060960864801650304020105000420")
SKEW = 600                  # tolerancia de reloj en una respuesta en vivo (10 min)


_PTR = {"t": 0.0, "url": ""}


def _pointer_url():
    """Modo túnel gratis: la dirección cambia en cada arranque; el celular la publica en un archivo fijo (POINTER)
    y aquí se lee. Es seguro porque toda respuesta del servidor se valida con la firma RSA."""
    ptr = str(getattr(_pub, "POINTER", "") or "").strip()
    if not ptr:
        return ""
    now = time.time()
    if _PTR["url"] and now - _PTR["t"] < 120:
        return _PTR["url"]
    try:
        import urllib.request as _ur
        rq = _ur.Request(ptr + ("&" if "?" in ptr else "?") + "t=%d" % now, headers={"User-Agent": "SmClips", "Cache-Control": "no-cache"})
        txt = _ur.urlopen(rq, timeout=8).read().decode("utf-8", "ignore").strip().splitlines()[0].strip().rstrip("/")
        if re.match(r"^https://[A-Za-z0-9.-]+$", txt):
            _PTR.update(t=now, url=txt)
            try:
                _jsave(S["data"] / "pc_lastsrv.json", {"url": txt})
            except Exception:
                pass
            return txt
    except Exception:
        pass
    if not _PTR["url"]:
        try:
            _PTR["url"] = str(_jload(S["data"] / "pc_lastsrv.json", {}).get("url") or "")
        except Exception:
            pass
    _PTR["t"] = now - 100                               # reintenta pronto
    return _PTR["url"]


def _server():
    fixed = str(getattr(_pub, "SERVER", "") or "").strip().rstrip("/") or _pointer_url()
    if fixed:
        return fixed                                   # fijada al compilar: nada del disco la cambia
    s = (S["lic"].get("server") or "").strip().rstrip("/")
    if s:
        return s
    return str(_jload(BASE / "licencia.json", {}).get("server") or "").strip().rstrip("/")


def _save_lic():
    _jsave(S["data"] / "pc_license.json", S["lic"])


def _verify(resp):
    """Devuelve el contenido firmado (dict) o None si la firma no es de tu servidor."""
    try:
        if not _pub or not isinstance(resp, dict) or "p" not in resp or "sig" not in resp:
            return None
        n, e = _pub.N, _pub.E
        kl = (n.bit_length() + 7) // 8
        sig = _b64.b64decode(resp["sig"])
        if len(sig) != kl:
            return None
        em = pow(int.from_bytes(sig, "big"), e, n).to_bytes(kl, "big")
        t = _DI + hashlib.sha256(str(resp["p"]).encode("utf-8")).digest()
        exp = b"\x00\x01" + b"\xff" * (kl - len(t) - 3) + b"\x00" + t
        if not hmac.compare_digest(em, exp):
            return None
        return json.loads(resp["p"])
    except Exception:
        return None


def _call(path, payload):
    """Llama al servidor con un nonce propio y exige que la respuesta venga firmada, sea para ESTE equipo y esté fresca."""
    srv = _server()
    nonce = uuid.uuid4().hex
    body = dict(payload, machine=machine_id(), nonce=nonce)
    r = _http(srv + path, body)
    p = _verify(r)
    if not p:
        raise ValueError("firma")
    if p.get("nonce") != nonce or p.get("machine") != machine_id() or abs(int(p.get("ts") or 0) - time.time()) > SKEW:
        raise ValueError("respuesta vieja o ajena")
    return r, p


def _status_from(p, offline=False):
    st = dict(p)
    st["last_ok"] = int(p.get("ts") or 0)
    st["offline"] = offline
    exp = p.get("expires")
    if st.get("status") == "activa" and exp and time.time() > float(exp):
        st["status"] = "vencida"
    return st


def licensed():
    if os.environ.get("SMCLIPS_SIN_KEY") == "1":
        return True                                    # SmClips Móvil: modo «sin key» por ahora (smclipsm lo activa; quítalo del script para volver a pedir key)
    if os.environ.get("SMCLIPS_DEV") == "1" and not getattr(_pub, "SERVER", "") and not getattr(_pub, "POINTER", ""):
        return True                                    # solo al probar desde el código fuente; el .exe lleva SERVER fijo
    st = S["status"]
    if st.get("status") != "activa":
        return False
    exp = st.get("expires")
    if exp and time.time() > float(exp):
        return False
    return True


def _offline_proof():
    """Servidor apagado o sin internet: vale la última respuesta FIRMADA si es de este equipo y no pasó el tiempo de gracia (el reloj no puede ir hacia atrás)."""
    lic = S["lic"]
    pr = lic.get("proof")
    p = _verify(pr) if pr else None
    if not p or p.get("machine") != machine_id() or p.get("status") != "activa":
        return None
    ts = int(p.get("ts") or 0)
    now = time.time()
    if now < float(lic.get("seen", 0)) - 3600 or now < ts - SKEW:       # reloj retrasado a propósito
        return None
    if now - ts > GRACE_OFFLINE:
        return None
    return p


def _check_once():
    lic = S["lic"]
    if not lic.get("token"):
        S["status"] = {"status": "sin_key"}
        return
    if not _server():
        S["status"] = {"status": "sin_key", "error": "Falta la dirección del servidor"}
        return
    try:
        r, p = _call("/lic/check", {"token": lic["token"]})
        S["status"] = _status_from(p)
        if p.get("status") == "activa":
            lic["proof"] = r                              # la prueba firmada se guarda para el modo sin internet
        lic["name"] = p.get("name") or lic.get("name", "")
        lic["plan"] = p.get("plan", "")
        lic["seen"] = max(float(lic.get("seen", 0)), time.time())
        _save_lic()
    except (urllib.error.URLError, OSError, TimeoutError):
        p = _offline_proof()
        if p:
            S["status"] = _status_from(p, offline=True)
        else:
            S["status"] = {"status": "sin_conexion", "error": "No pude conectar con el servidor de licencias.", "last_ok": int(lic.get("seen", 0))}
    except Exception:
        # Respuesta rara (página de error del túnel, servidor a medias…): NO cuenta como «suspendida». Solo una respuesta firmada puede
        # bloquear a alguien; si no hay una válida se trata como servidor apagado y vale la última prueba firmada.
        p = _offline_proof()
        if p:
            S["status"] = _status_from(p, offline=True)
        else:
            S["status"] = {"status": "sin_conexion", "error": "El servidor de licencias no respondió bien.", "last_ok": int(lic.get("seen", 0))}


def _check_loop():
    while True:
        try:
            _check_once()
        except Exception:
            pass
        time.sleep(120)


def _parse_key_block(text):
    """Acepta «SM-XXXX-XXXX-XXXX» o el bloque «Servidor: https://...  Key: SM-...» que copias desde el celular."""
    text = str(text or "")
    m = re.search(r"(SM-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4})", text.upper())
    u = re.search(r"(https?://[^\s]+)", text)
    return (m.group(1) if m else ""), (u.group(1).rstrip("/") if u else "")


# ------------------------------------------------------------------ GPU
def _ff():
    return shutil.which("ffmpeg") or "ffmpeg"


def _rewrite(args):
    enc = S["gpu"].get("enc")
    if not enc or not S["prefs"].get("gpu", True) or os.environ.get("SMCLIPS_GPU") == "off":
        return None
    if not isinstance(args, (list, tuple)) or not args or "libx264" not in args:
        return None
    if not str(args[0]).lower().replace("\\", "/").split("/")[-1].startswith("ffmpeg"):
        return None
    if any(str(a) in ("yuv444p", "yuv422p", "yuv420p10le") for a in args):
        return None
    name, preset = enc
    out, i, has_bv = [], 0, ("-b:v" in args or "-b" in args)
    args = [str(a) for a in args]
    while i < len(args):
        a = args[i]
        nxt = args[i + 1] if i + 1 < len(args) else None
        if a == "libx264":
            out.append(name)
        elif a == "-crf" and nxt is not None:
            q = str(max(10, min(40, int(float(nxt)))))
            if name == "h264_nvenc":
                out += ["-rc", "vbr", "-cq", q] + ([] if has_bv else ["-b:v", "0"])
            elif name == "h264_qsv":
                out += ["-global_quality", q]
            else:
                out += ["-rc", "cqp", "-qp_i", q, "-qp_p", q]
            i += 1
        elif a == "-preset" and nxt is not None:
            if name == "h264_amf":
                out += ["-quality", preset]
            else:
                out += ["-preset", preset]
            i += 1
        elif a in ("-tune", "-x264-params", "-x264opts") and nxt is not None:
            i += 1
        else:
            out.append(a)
        i += 1
    return out


def _make_proxy(real):
    class _Popen(real.Popen):
        def __init__(self, args, *a, **k):
            new = None
            try:
                new = _rewrite(args)
            except Exception:
                new = None
            super().__init__(new or args, *a, **k)

    class _Proxy:
        Popen = _Popen

        def __getattr__(self, n):
            return getattr(real, n)

        def run(self, args, *a, **k):
            new = None
            try:
                new = _rewrite(args)
            except Exception:
                new = None
            if new:
                try:
                    r = real.run(new, *a, **k)
                    if r.returncode == 0:
                        return r
                    S["gpu"]["fails"] = S["gpu"].get("fails", 0) + 1
                    if S["gpu"]["fails"] >= 3:                  # la GPU falla seguido: se apaga solo y vuelve a CPU
                        S["gpu"]["enc"] = None
                        S["gpu"]["name"] = "CPU (la GPU dio errores)"
                except OSError:
                    pass
            return real.run(args, *a, **k)
    return _Proxy()


def _detect_gpu():
    ff = _ff()
    try:
        r = _real_sp.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=20)
        have = r.stdout or ""
    except Exception:
        S["gpu"]["tested"] = True
        return
    cands = [("h264_nvenc", "p4", "NVIDIA (NVENC)"), ("h264_nvenc", "fast", "NVIDIA (NVENC)"),
             ("h264_qsv", "veryfast", "Intel (QuickSync)"), ("h264_amf", "speed", "AMD (AMF)")]
    for name, preset, label in cands:
        if name not in have:
            continue
        S["gpu"]["enc"] = (name, preset)
        test = _rewrite([ff, "-y", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:r=30", "-t", "0.6", "-pix_fmt", "yuv420p",
                         "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-f", "null", "-"])
        S["gpu"]["enc"] = None
        if not test:
            continue
        try:
            t = _real_sp.run([ff, "-hide_banner", "-loglevel", "error"] + test[1:], capture_output=True, timeout=25)
            if t.returncode == 0:
                S["gpu"]["enc"], S["gpu"]["name"] = (name, preset), label
                break
        except Exception:
            continue
    S["gpu"]["tested"] = True
    clip = S["clip"]
    try:                                                            # con GPU se pueden exportar varios clips a la vez
        n = 3 if S["gpu"]["enc"] else max(1, min(2, (os.cpu_count() or 4) // 4))
        clip.RENDER_SEM = threading.Semaphore(n)
    except Exception:
        pass
    try:                                                            # v5.5: todos los clips se preparan y renderizan A LA VEZ (nadie espera en fila)
        par = max(1, min(12, int(os.environ.get("SMCLIPS_PARALLEL", "6"))))
        clip.RENDER_SEM = threading.Semaphore(par)
        clip.EDIT_SEM = threading.Semaphore(par)
        clip.UPLOAD_SEM = threading.Semaphore(par)
    except Exception:
        pass


# ------------------------------------------------------------------ copias de seguridad
def _backup_dir():
    d = S["data"].parent / "backups"
    d.mkdir(parents=True, exist_ok=True)
    return d


def make_backup():
    data = S["data"]
    path = _backup_dir() / f"SmClips-{time.strftime('%Y%m%d-%H%M')}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in data.rglob("*"):
            if not f.is_file():
                continue
            rel = f.relative_to(data)
            try:
                small = f.stat().st_size < 25 * 1024 * 1024
            except OSError:
                continue
            if rel.parts[0] == "jobs" and f.suffix.lower() != ".json":
                continue                                  # solo los datos de cada trabajo, no los videos
            if not small or rel.parts[0] in ("backups", "tcache"):
                continue
            try:
                z.write(f, str(rel))
            except Exception:
                pass
    old = sorted(_backup_dir().glob("SmClips-*.zip"))
    for f in old[:-6]:
        try:
            f.unlink()
        except Exception:
            pass
    return path


def _backup_loop():
    time.sleep(90)
    while True:
        try:
            make_backup()
        except Exception:
            pass
        time.sleep(600)



# ------------------------------------------------------------------ recordatorios de clips sin revisar (v4.23)
REMIND_EVERY = 600      # segundos entre recordatorios
REMIND_MAX = 3          # cuántas veces como máximo (después deja de insistir)
_SHUT = {"on": False, "since": 0.0, "armed": False}


def _shutdown_loop(clip):
    """«Apagar el PC al terminar»: cuando ya no queda nada exportando (y se terminó al menos un clip después de activarlo)."""
    while True:
        time.sleep(10)
        try:
            if not _SHUT["on"]:
                continue
            with clip.JOBS_LOCK:
                es = [e for j in clip.JOBS.values() for e in (j.get("exports") or [])]
            busy = [e for e in es if e.get("status") in ("running", "queued", "waiting")]
            if busy:
                _SHUT["armed"] = True
                continue
            if _SHUT["armed"] and os.name == "nt":
                _SHUT.update(on=False, armed=False)
                clip.notify("El PC se apagará en 90 segundos", "Terminaron todas las exportaciones. Para cancelar, abre SmClips y pulsa «No apagar».",
                            key="smclips-shutdown", force=True, url="/#/clips")
                _real_sp.run(["shutdown", "/s", "/t", "90", "/c", "SmClips terminó de exportar."], capture_output=True)
        except Exception:
            pass


_RM = {}                # jid -> {"last": ts, "n": 0, "t0": ts, "seen": False}


def _remind_loop(clip):
    time.sleep(20)
    # lo que ya estaba listo al abrir la app no se recuerda: solo lo que termina mientras SmClips está abierto
    try:
        with clip.JOBS_LOCK:
            known = {jid: j.get("status") for jid, j in clip.JOBS.items()}
    except Exception:
        known = {}
    while True:
        try:
            t = time.time()
            with clip.JOBS_LOCK:
                snap = {jid: (j.get("status"), j.get("label") or "", len(j.get("clips") or [])) for jid, j in clip.JOBS.items()}
            for jid, (st, label, ncl) in snap.items():
                if st == "ready" and known.get(jid) not in (None, "ready") and jid not in _RM:
                    _RM[jid] = {"last": t, "n": 0, "t0": t, "seen": False}
                known[jid] = st
            for jid, r in list(_RM.items()):
                st, label, ncl = snap.get(jid, ("", "", 0))
                if st != "ready" or r["seen"] or r["n"] >= REMIND_MAX:
                    if st != "ready" or r["seen"]:
                        _RM.pop(jid, None)
                    continue
                if t - r["last"] >= REMIND_EVERY:
                    r["last"], r["n"] = t, r["n"] + 1
                    nm = (label or "tu directo")[:40]
                    clip.notify("Te quedan clips por revisar",
                                f"Tienes {ncl} clips de «{nm}» esperando. Revísalos antes de que se acumulen." if ncl else f"«{nm}» tiene clips esperando.",
                                key=f"smclips-r-{jid[:6]}", url="/#job=" + jid)
        except Exception:
            pass
        time.sleep(15)

# ------------------------------------------------------------------ actualización
def _apply_update(zbytes):
    z = zipfile.ZipFile(io.BytesIO(zbytes))
    names = [n for n in z.namelist() if not n.endswith("/")]
    pref = ""
    for n in names:
        if n.endswith("clip.py"):
            pref = n[: -len("clip.py")]
            break
    else:
        raise ValueError("El zip no trae clip.py")
    root = BASE.resolve()
    n_ok = 0
    for n in names:
        if not n.startswith(pref):
            continue
        rel = Path(n[len(pref):])
        if not rel.parts or ".." in rel.parts or rel.is_absolute() or rel.parts[0] in ("data", "__pycache__"):
            continue
        if rel.name in ("licencia.json", "lic_pub.py"):
            continue
        if getattr(_pub, "SERVER", "") and rel.suffix.lower() in (".py", ".pyd", ".dll", ".exe", ".bat", ".ps1", ".cmd"):
            continue                                   # el exe protegido solo recibe interfaz/datos; el código se cambia instalando el Setup nuevo
        dest = (BASE / rel).resolve()
        if root not in dest.parents:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(z.read(n))
        n_ok += 1
    return n_ok


# ------------------------------------------------------------------ estilos de un clic
ESTILOS = {
    "gamer": {"nombre": "Gamer", "settings": {"caption_style": "karaoke", "zoom_peak": True, "captions": True, "titles": True, "normalize": True}},
    "humor": {"nombre": "Humor", "settings": {"caption_style": "karaoke", "zoom_peak": True, "captions": True, "titles": True, "normalize": True, "sfx": "none"}},
    "epico": {"nombre": "Épico", "settings": {"caption_style": "simple", "zoom_peak": True, "captions": True, "titles": True, "normalize": True, "enhance_speech": True}},
}


# ------------------------------------------------------------------ clave de acceso compartida (simple, para cuando el servidor está en internet)
#   No tiene nada que ver con la licencia de arriba (esa es para vender SmClips; esta es solo para que no
#   entre cualquiera a TU servidor). Se activa poniendo la variable de entorno SMCLIPS_ACCESS_KEY al arrancar;
#   si no está puesta, no pide nada (igual que siempre). Pensada para 1-2 personas compartiendo una sola clave.
ACCESS_OPEN = ("/static/", "/ping", "/favicon", "/smclips-logo", "/manifest", "/icon", "/sw.js", "/offline", "/entrar", "/api/access/",
               "/llaves", "/api/admin/", "/api/notice", "/download/")
_ACCESS_COOKIE = "sm_ak"
_ACCESS_FAILS = {}
_ACCESS_FAILS_LOCK = threading.Lock()


def _access_secret():
    p = S["data"] / "access_secret.json"
    d = _jload(p, {})
    if not d.get("s"):
        d = {"s": uuid.uuid4().hex + uuid.uuid4().hex}
        _jsave(p, d)
    return d["s"].encode()


def _admin_file():
    return S["data"] / "admin_keys.json"


def _admin_data():
    return _jload(_admin_file(), {"keys": {}, "message": None, "apk": None})


def _admin_save(d):
    _jsave(_admin_file(), d)


def _gen_key():
    import secrets
    al = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"            # sin O/0/I/1 para que no se confundan al escribirla
    g = lambda: "".join(secrets.choice(al) for _ in range(4))
    return f"SM-{g()}-{g()}-{g()}"


def _access_key_required():
    """¿Hay que pedir clave para entrar? Sí si hay una SMCLIPS_ACCESS_KEY puesta, o si ya se creó alguna key desde el panel."""
    if (os.environ.get("SMCLIPS_ACCESS_KEY") or "").strip():
        return True
    return bool(_admin_data().get("keys"))


def _match_key(key):
    """Si la clave que escribieron es válida, devuelve con qué «identidad» quedó logueado (para poder revocarla luego); si no, None."""
    key = (key or "").strip()
    if not key:
        return None
    adm = (os.environ.get("SMCLIPS_ADMIN_PASS") or "").strip()
    if adm and hmac.compare_digest(key, adm):
        return "__admin__"                       # el dueño entra con su contraseña de admin y nunca se queda afuera
    good = (os.environ.get("SMCLIPS_ACCESS_KEY") or "").strip()
    if good and hmac.compare_digest(key, good):
        return "__static__"
    now = time.time()
    for kid, row in _admin_data().get("keys", {}).items():
        if row.get("revoked"):
            continue
        if row.get("expires") and now > float(row["expires"]):
            continue
        if hmac.compare_digest(str(row.get("key", "")), key):
            return kid
    return None


def _keyid_active(keyid):
    if keyid == "__admin__":
        return bool((os.environ.get("SMCLIPS_ADMIN_PASS") or "").strip())
    if keyid == "__static__":
        return bool((os.environ.get("SMCLIPS_ACCESS_KEY") or "").strip())
    row = _admin_data().get("keys", {}).get(keyid)
    if not row or row.get("revoked"):
        return False
    if row.get("expires") and time.time() > float(row["expires"]):
        return False
    return True


def _access_make_token(keyid, days=14):
    val = f"{keyid}.{int(time.time()) + days * 86400}"
    sig = hmac.new(_access_secret(), val.encode(), hashlib.sha256).hexdigest()
    return f"{val}.{sig}"


def _access_token_keyid(tok):
    try:
        keyid, exp, sig = (tok or "").split(".", 2)
        val = f"{keyid}.{exp}"
        if not hmac.compare_digest(sig, hmac.new(_access_secret(), val.encode(), hashlib.sha256).hexdigest()):
            return None
        if int(exp) <= int(time.time()):
            return None
        return keyid
    except Exception:
        return None


def _access_ok():
    if not _access_key_required():
        return True
    keyid = _access_token_keyid(request.cookies.get(_ACCESS_COOKIE, ""))
    return bool(keyid) and _keyid_active(keyid)


def _simple_token(tag, days=1):
    val = f"{tag}.{int(time.time()) + days * 86400}"
    sig = hmac.new(_access_secret(), val.encode(), hashlib.sha256).hexdigest()
    return f"{val}.{sig}"


def _simple_token_ok(tok, tag):
    try:
        t, exp, sig = (tok or "").split(".", 2)
        if t != tag:
            return False
        val = f"{t}.{exp}"
        if not hmac.compare_digest(sig, hmac.new(_access_secret(), val.encode(), hashlib.sha256).hexdigest()):
            return False
        return int(exp) > int(time.time())
    except Exception:
        return False


_ADMIN_COOKIE = "sm_admin"


def _admin_pass():
    return (os.environ.get("SMCLIPS_ADMIN_PASS") or "").strip()


def _admin_ok():
    p = _admin_pass()
    return bool(p) and _simple_token_ok(request.cookies.get(_ADMIN_COOKIE, ""), "admin")


def _req_ip():
    # Detrás de Cloudflare Tunnel (SMCLIPS_PROXY=1) la IP real viene en CF-Connecting-IP; si no, esa cabecera la podría inventar cualquiera.
    if os.environ.get("SMCLIPS_PROXY") == "1":
        return (request.headers.get("CF-Connecting-IP", "") or request.remote_addr or "?").strip()
    return request.remote_addr or "?"


# ------------------------------------------------------------------ presencia y actividad de los usuarios (para el panel Admin)
_PRES = {}                      # keyid -> {"last": ts, "view": "clips", "area": str, "area_t": ts, "ip": str}
_PRES_LOCK = threading.Lock()
_ADMIN_LOCK = threading.Lock()
_ONLINE_SECS = 75
_VIEWS = {"home": "Inicio", "nuevo": "Nuevo stream", "hoy": "Clips de hoy", "progreso": "Esperando un análisis", "clips": "Viendo sus clips",
          "editor": "Editando un clip", "proclip": "Editando un clip", "editorpro": "Editando un clip", "directo": "En Directo en vivo", "live": "En Directo en vivo",
          "maraton": "Revisando clips (Maratón)", "edvid": "Editando su video", "calendario": "En el Calendario", "redes": "En Redes sociales",
          "analiticas": "En Analíticas", "agente": "Con el Agente IA", "ajustes": "En Ajustes", "estilo": "Cambiando su estilo", "perfiles": "En Perfiles",
          "cola": "Viendo la cola", "misstreams": "En Mis streams", "feed": "Viendo la vista feed", "compartir": "Compartiendo clips",
          "ranking": "En el Ranking", "buscar": "Buscando una palabra", "streamer": "En Modo Streamer", "cuenta": "En Mi cuenta"}
_AREAS = (("/api/pc/live", "En Directo en vivo"), ("/api/swipe", "Revisando clips (Maratón)"), ("/api/review_queue", "Revisando clips (Maratón)"),
          ("/previewfile", "Viendo / editando un clip"), ("/clipfile", "Viendo un clip"), ("/api/preview_real", "Editando un clip"))


def _key_label(kid):
    if kid == "__admin__":
        return "Admin (tú)"
    if kid == "__static__":
        return "Clave compartida"
    row = _admin_data().get("keys", {}).get(kid)
    return (row or {}).get("name") or "(key borrada)"


def _key_bump(kid, **inc):
    """Suma contadores (clips, análisis) a la key y guarda cuándo la vimos por última vez."""
    if not kid or kid in ("__admin__", "__static__"):
        return
    with _ADMIN_LOCK:
        d = _admin_data()
        row = d.get("keys", {}).get(kid)
        if not row:
            return
        for k, v in inc.items():
            if k == "last_seen":
                row[k] = v
            else:
                row[k] = int(row.get(k, 0)) + int(v)
        _admin_save(d)


def _presence_touch(kid, view=None, area=None):
    now = time.time()
    with _PRES_LOCK:
        p = _PRES.setdefault(kid, {"last": 0, "view": "", "area": "", "area_t": 0, "ip": "", "saved": 0})
        p["last"] = now
        p["ip"] = _req_ip()
        if view is not None:
            p["view"] = view
        if area:
            p["area"], p["area_t"] = area, now
        save = now - p.get("saved", 0) > 60
        if save:
            p["saved"] = now
    if save:
        _key_bump(kid, last_seen=now)


def _doing(kid):
    """Lo que ese usuario tiene en marcha ahora mismo: análisis y clips en proceso (cada trabajo guarda quién lo creó)."""
    out = []
    clip = S.get("clip")
    if not clip:
        return out
    try:
        with clip.JOBS_LOCK:
            jobs = list(clip.JOBS.values())
        for j in jobs:
            if j.get("owner") != kid or j.get("trashed"):
                continue
            nm = (j.get("label") or "un stream")[:40]
            if j.get("status") in ("queued", "running"):
                out.append({"t": "analisis", "text": f"Analizando «{nm}»", "pct": int(j.get("progress") or 0), "stage": j.get("stage") or ""})
            run = [e for e in (j.get("exports") or []) if e.get("status") in ("running", "queued", "waiting")]
            if run:
                pct = int(sum(float(e.get("progress") or 0) for e in run) / len(run))
                out.append({"t": "clips", "text": f"Creando {len(run)} clip(s) de «{nm}»", "pct": pct, "stage": run[0].get("stage") or ""})
    except Exception:
        pass
    return out


def _access_throttled(ip):
    now = time.time()
    with _ACCESS_FAILS_LOCK:
        hits = [t for t in _ACCESS_FAILS.get(ip, []) if now - t < 300]
        _ACCESS_FAILS[ip] = hits
        return len(hits) >= 8


def _access_fail(ip):
    with _ACCESS_FAILS_LOCK:
        _ACCESS_FAILS.setdefault(ip, []).append(time.time())


_LOGIN_HTML = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>SmClips · Entrar</title>
<style>
:root{color-scheme:dark;--bg:#070b14;--card:#0e1420;--tx:#eef2f8;--tx2:#9fb0c7;--ac:#5ab2ff;--bad:#ff6b6b}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:var(--bg);color:var(--tx);
  font-family:-apple-system,system-ui,Segoe UI,Roboto,sans-serif;padding:24px}
.card{width:min(360px,100%);background:var(--card);border:1px solid #1c2636;border-radius:18px;padding:30px 26px;text-align:center}
h1{font-size:21px;margin:0 0 6px}
.sub{color:var(--tx2);font-size:14px;margin-bottom:20px;line-height:1.4}
input{width:100%;background:#00000055;border:1px solid #2a3344;border-radius:12px;color:var(--tx);padding:15px;
  font-size:16px;text-align:center;letter-spacing:2px;outline:none}
input:focus{border-color:var(--ac)}
button{width:100%;margin-top:14px;background:var(--ac);color:#04101f;border:0;border-radius:12px;padding:15px;
  font-size:16px;font-weight:700;cursor:pointer}
button:disabled{opacity:.6}
.err{color:var(--bad);font-size:13px;margin-top:12px;min-height:16px}
</style></head><body>
<form class="card" id="f">
  <h1>🔒 SmClips</h1>
  <div class="sub">Este servidor es privado. Escribe la clave de acceso para entrar.</div>
  <input type="password" id="k" placeholder="Clave de acceso" autofocus autocomplete="off" inputmode="text">
  <button type="submit" id="go">Entrar</button>
  <div class="err" id="e"></div>
</form>
<script>
const f=document.getElementById("f"),k=document.getElementById("k"),e=document.getElementById("e"),go=document.getElementById("go");
f.onsubmit=async ev=>{
  ev.preventDefault(); e.textContent=""; go.disabled=true; go.textContent="Entrando…";
  try{
    const r=await fetch("/api/access/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({key:k.value})});
    const d=await r.json();
    if(d.ok){location.href="/"}else{e.textContent=d.error||"Clave incorrecta";go.disabled=false;go.textContent="Entrar"}
  }catch(x){e.textContent="No se pudo conectar";go.disabled=false;go.textContent="Entrar"}
};
</script></body></html>"""


# ------------------------------------------------------------------ rutas
_OPEN = ("/static/", "/api/lic", "/api/pc/info", "/ping", "/favicon", "/smclips-logo", "/manifest", "/icon", "/sw.js", "/offline")


def init(app, clip):
    S["clip"] = clip
    data = Path(clip.DATA)
    data.mkdir(parents=True, exist_ok=True)
    S["data"] = data
    S["lic"] = _jload(data / "pc_license.json", {})
    S["prefs"] = _jload(data / "pc_prefs.json", {"gpu": True, "theme": "dark", "grid": 3, "bak": True})

    # --- GPU: se cambia `subprocess` dentro de clip.py, motor.py y los módulos por uno que reescribe libx264 -> encoder de GPU
    proxy = _make_proxy(_real_sp)
    mods = [clip] + [m for n, m in list(sys.modules.items()) if m and (n == "motor" or n.startswith("modulos.")) and hasattr(m, "subprocess")]
    for m in mods:
        try:
            if getattr(m, "subprocess", None) is _real_sp:
                m.subprocess = proxy
        except Exception:
            pass
    threading.Thread(target=_detect_gpu, daemon=True).start()
    threading.Thread(target=_check_loop, daemon=True).start()
    threading.Thread(target=_backup_loop, daemon=True).start()
    threading.Thread(target=_remind_loop, args=(clip,), daemon=True).start()
    threading.Thread(target=_shutdown_loop, args=(clip,), daemon=True).start()

    @app.before_request
    def access_gate():
        if not _access_key_required():
            return None
        path = request.path
        if any(path == p or path.startswith(p) for p in ACCESS_OPEN):
            return None
        if _access_ok():
            return None
        if path.startswith("/api/") or path.startswith("/vod") or path.startswith("/clipfile"):
            return jsonify({"error": "Falta iniciar sesión", "need_key": True}), 401
        return redirect("/entrar")

    @app.before_request
    def presence_hook():
        """Anota quién está conectado y qué área usa (solo para el panel Admin). Nunca estorba a la app."""
        try:
            p = request.path
            if p.startswith(("/static/", "/api/admin/", "/api/notice", "/download/", "/ping", "/sw.js", "/manifest", "/icon", "/favicon", "/entrar", "/api/access/", "/llaves")):
                return None
            kid = _access_token_keyid(request.cookies.get(_ACCESS_COOKIE, ""))
            if not kid or not _keyid_active(kid):
                return None
            area = next((a for pre, a in _AREAS if p.startswith(pre)), None)
            _presence_touch(kid, area=area)
        except Exception:
            pass
        return None

    @app.after_request
    def owner_hook(resp):
        """Apunta de quién es cada stream/clip nuevo para poder mostrar «qué está haciendo» cada usuario."""
        try:
            if request.method != "POST" or resp.status_code >= 300:
                return resp
            p = request.path
            clip = S.get("clip")
            kid = _access_token_keyid(request.cookies.get(_ACCESS_COOKIE, ""))
            if not kid or not clip:
                return resp
            if p == "/api/analyze":
                jid = (json.loads(resp.get_data(as_text=True) or "{}")).get("id")
                if jid and jid in clip.JOBS:
                    clip.JOBS[jid]["owner"] = kid
                    _key_bump(kid, analyses=1)
            elif p.startswith("/api/export/") and p.count("/") == 3:
                jid = p.split("/")[3]
                j = clip.JOBS.get(jid)
                if j is not None:
                    j.setdefault("owner", kid)
                    if (request.get_json(silent=True) or {}).get("lane") != "preview":
                        n = len((json.loads(resp.get_data(as_text=True) or "{}")).get("started") or [])
                        if n:
                            _key_bump(kid, clips=n)
        except Exception:
            pass
        return resp

    @app.post("/api/presence")
    def presence_beat():
        """La app avisa cada ~20 s en qué pantalla está (para saber quién está conectado)."""
        kid = _access_token_keyid(request.cookies.get(_ACCESS_COOKIE, ""))
        if kid and _keyid_active(kid):
            v = str((request.get_json(silent=True) or {}).get("view") or "")[:40]
            _presence_touch(kid, view=v)
        return jsonify({"ok": True})

    @app.get("/entrar")
    def access_login_page():
        return Response(_LOGIN_HTML, mimetype="text/html", headers={"Cache-Control": "no-store"})

    @app.post("/api/access/login")
    def access_login():
        ip = _req_ip()
        if _access_throttled(ip):
            return jsonify({"ok": False, "error": "Demasiados intentos. Espera unos minutos."}), 429
        key = str((request.get_json(silent=True) or {}).get("key") or "")
        keyid = _match_key(key)
        if not keyid:
            _access_fail(ip)
            return jsonify({"ok": False, "error": "Clave incorrecta"}), 401
        resp = jsonify({"ok": True})
        secure = request.is_secure or request.headers.get("X-Forwarded-Proto", "") == "https"
        resp.set_cookie(_ACCESS_COOKIE, _access_make_token(keyid), max_age=14 * 86400, httponly=True, samesite="Lax", secure=secure)
        return resp

    @app.post("/api/access/logout")
    def access_logout():
        resp = jsonify({"ok": True})
        resp.delete_cookie(_ACCESS_COOKIE)
        return resp

    # --- panel Admin (botón «Admin» dentro de Ajustes). /llaves queda solo como atajo que lleva a Ajustes.
    @app.get("/llaves")
    def admin_page():
        return redirect("/#/ajustes")

    @app.get("/api/admin/ping")
    def admin_ping():
        if not _admin_ok():
            return jsonify({"ok": False, "configured": bool(_admin_pass())}), 401
        return jsonify({"ok": True})

    @app.post("/api/admin/login")
    def admin_login():
        ip = _req_ip()
        if _access_throttled("admin:" + ip):
            return jsonify({"ok": False, "error": "Demasiados intentos. Espera unos minutos."}), 429
        if not _admin_pass():
            return jsonify({"ok": False, "error": "Falta la contraseña de admin. En Termux escribe: smclipsm admin  y luego apaga y vuelve a encender con: smclipsm publicar"}), 400
        p = str((request.get_json(silent=True) or {}).get("pass") or "")
        if not hmac.compare_digest(p, _admin_pass()):
            _access_fail("admin:" + ip)
            return jsonify({"ok": False, "error": "Contraseña incorrecta"}), 401
        resp = jsonify({"ok": True})
        secure = request.is_secure or request.headers.get("X-Forwarded-Proto", "") == "https"
        resp.set_cookie(_ADMIN_COOKIE, _simple_token("admin", 7), max_age=7 * 86400, httponly=True, samesite="Lax", secure=secure)
        resp.set_cookie(_ACCESS_COOKIE, _access_make_token("__admin__"), max_age=14 * 86400, httponly=True, samesite="Lax", secure=secure)
        return resp

    @app.post("/api/admin/logout")
    def admin_logout():
        resp = jsonify({"ok": True})
        resp.delete_cookie(_ADMIN_COOKIE)
        return resp

    @app.get("/api/admin/users")
    def admin_users():
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        now = time.time()
        d = _admin_data()
        rows, seen = [], set()
        with _PRES_LOCK:
            pres = {k: dict(v) for k, v in _PRES.items()}
        for kid, row in d.get("keys", {}).items():
            seen.add(kid)
            rows.append((kid, _key_label(kid), row))
        for kid in pres:
            if kid not in seen and kid != "__admin__":
                rows.append((kid, _key_label(kid), {}))
        out = []
        for kid, name, row in rows:
            p = pres.get(kid) or {}
            last = max(p.get("last", 0), float(row.get("last_seen") or 0))
            online = bool(p) and now - p.get("last", 0) < _ONLINE_SECS
            area = p.get("area") if now - p.get("area_t", 0) < 180 else ""
            view = _VIEWS.get((p.get("view") or "").lstrip("#/").split("/")[0], "") if online else ""
            doing = _doing(kid)
            expired = bool(row.get("expires")) and now > float(row["expires"])
            out.append({"id": kid, "name": name, "online": online, "last_seen": last or None, "screen": (view or area) if online else "",
                        "doing": doing, "clips": int(row.get("clips", 0)), "analyses": int(row.get("analyses", 0)), "ip": p.get("ip", ""),
                        "revoked": bool(row.get("revoked")), "expired": expired, "kind": "key" if kid in d.get("keys", {}) else "otro"})
        out.sort(key=lambda r: (not r["online"], not r["doing"], -(r["last_seen"] or 0)))
        return jsonify({"users": out, "online": sum(1 for r in out if r["online"]), "required": _access_key_required(), "now": now})

    @app.get("/api/admin/tunnel")
    def admin_tunnel():
        """Dirección pública actual (la escribe «smclipsm publicar»)."""
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        try:
            u = (S["data"] / "tunnel_url.txt").read_text(encoding="utf-8").strip()
        except Exception:
            u = ""
        return jsonify({"url": u})

    @app.get("/api/admin/keys")
    def admin_keys_list():
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        return jsonify({"keys": _admin_data().get("keys", {})})

    @app.post("/api/admin/keys")
    def admin_keys_create():
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        d = request.get_json(silent=True) or {}
        name = str(d.get("name") or "").strip()[:60]
        if not name:
            return jsonify({"ok": False, "error": "Falta el nombre."}), 400
        try:
            days = float(d.get("days") or 0)
        except Exception:
            days = 0
        with _ADMIN_LOCK:
            data = _admin_data()
            kid = uuid.uuid4().hex[:10]
            key = _gen_key()
            data.setdefault("keys", {})[kid] = {
                "key": key, "name": name, "created": time.time(),
                "expires": (time.time() + days * 86400) if days > 0 else None, "revoked": False, "clips": 0, "analyses": 0,
            }
            _admin_save(data)
        return jsonify({"ok": True, "id": kid, "key": key})

    @app.post("/api/admin/keys/<kid>")
    def admin_keys_patch(kid):
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        d = request.get_json(silent=True) or {}
        with _ADMIN_LOCK:
            data = _admin_data()
            row = data.get("keys", {}).get(kid)
            if not row:
                return jsonify({"ok": False, "error": "No existe"}), 404
            if "revoked" in d:
                row["revoked"] = bool(d["revoked"])
            if "name" in d and str(d["name"]).strip():
                row["name"] = str(d["name"]).strip()[:60]
            if "days" in d:                         # días desde hoy (0 = sin vencimiento)
                try:
                    dd = float(d["days"])
                except Exception:
                    dd = 0
                row["expires"] = (time.time() + dd * 86400) if dd > 0 else None
            _admin_save(data)
        return jsonify({"ok": True})

    @app.delete("/api/admin/keys/<kid>")
    def admin_keys_delete(kid):
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        data = _admin_data()
        data.get("keys", {}).pop(kid, None)
        _admin_save(data)
        return jsonify({"ok": True})

    @app.post("/api/admin/message")
    def admin_message_set():
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        text = str((request.get_json(silent=True) or {}).get("text") or "").strip()
        if not text:
            return jsonify({"ok": False, "error": "Falta el texto."}), 400
        data = _admin_data()
        data["message"] = {"id": uuid.uuid4().hex[:10], "text": text, "created": time.time()}
        _admin_save(data)
        return jsonify({"ok": True})

    @app.delete("/api/admin/message")
    def admin_message_clear():
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        data = _admin_data()
        data["message"] = None
        _admin_save(data)
        return jsonify({"ok": True})

    @app.get("/api/notice")
    def public_notice():
        msg = _admin_data().get("message")
        if not msg:
            return jsonify({})
        return jsonify(msg)

    @app.get("/api/admin/apk")
    def admin_apk_info():
        if not _admin_ok():
            return jsonify({"error": "no admin"}), 401
        return jsonify({"apk": _admin_data().get("apk")})

    @app.post("/api/admin/apk")
    def admin_apk_upload():
        if not _admin_ok():
            return jsonify({"ok": False, "error": "no admin"}), 401
        f = request.files.get("file")
        if not f or not f.filename.lower().endswith(".apk"):
            return jsonify({"ok": False, "error": "Sube un archivo .apk"}), 400
        updir = S["data"] / "updates"
        updir.mkdir(parents=True, exist_ok=True)
        dest = updir / "app-latest.apk"
        f.save(str(dest))
        data = _admin_data()
        data["apk"] = {"name": f.filename, "uploaded": time.time()}
        _admin_save(data)
        return jsonify({"ok": True})

    @app.get("/download/app-latest.apk")
    def public_apk_download():
        p = S["data"] / "updates" / "app-latest.apk"
        if not p.exists():
            return jsonify({"error": "Todavía no hay una APK subida."}), 404
        info = _admin_data().get("apk") or {}
        return Response(p.read_bytes(), mimetype="application/vnd.android.package-archive",
                         headers={"Content-Disposition": f'attachment; filename="{info.get("name","SmClips.apk")}"'})

    @app.before_request
    def pc_seen_job():           # si abres el trabajo, ya no se te recuerda
        try:
            p = request.path
            if request.method == "GET" and p.startswith("/api/job/"):
                r = _RM.get(p.split("/")[3])
                if r and time.time() - r["t0"] > 3:
                    r["seen"] = True
        except Exception:
            pass
        return None

    # --- portada: la interfaz nueva
    @app.get("/")
    def pc_index():
        p = BASE / "static" / "pc.html"
        return Response(p.read_text(encoding="utf-8"), mimetype="text/html", headers={"Cache-Control": "no-cache"})

    app.view_functions["index"] = pc_index          # la portada de siempre ("/") pasa a ser la interfaz nueva

    @app.get("/legacy")
    def pc_legacy():
        html = (BASE / "static" / "index.html").read_text(encoding="utf-8")
        inj = '<link rel="stylesheet" href="/static/live_ui.css"><script src="/static/live_ui.js" defer></script><script src="/static/noemoji.js"></script>'
        if request.args.get("embed"):            # dentro de la app de PC: sin la barra lateral ni la barra superior del celular
            inj += ('<style>.side,#side,.top,#bnav,#menubtn{display:none!important}'
                    'body,main,.main,#app,.wrap,.page{margin-left:0!important;max-width:none!important}body{padding:18px 26px!important}'
                    '.main,main{width:100%!important}</style>')
        html = html.replace("</body>", inj + "</body>", 1) if "</body>" in html else html + inj
        return Response(html, mimetype="text/html", headers={"Cache-Control": "no-cache"})

    @app.before_request
    def pc_gate():
        path = request.path
        if path == "/" or any(path.startswith(p) for p in _OPEN):
            return None
        if not licensed():
            if path.startswith("/api/") or path.startswith("/vod") or path.startswith("/clipfile"):
                return jsonify({"error": "Activa SmClips con tu key", "license": False}), 402
            return redirect("/")
        return None

    # --- licencia
    @app.get("/api/lic/status")
    def lic_status():
        st = dict(S["status"])
        st["licensed"] = licensed()
        st["server"] = _server()
        st["machine"] = machine_id()[:8]
        st["name"] = st.get("name") or S["lic"].get("name", "")
        st["version"] = VERSION
        if st.get("update", {}).get("version"):
            st["update"]["newer"] = _vkey(st["update"]["version"]) > _vkey(VERSION)
        return jsonify(st)

    @app.post("/api/lic/activate")
    def lic_activate():
        d = request.get_json(silent=True) or {}
        key, srv = _parse_key_block(d.get("key"))
        srv = srv or str(d.get("server") or "").strip().rstrip("/") or _server()
        if not key:
            return jsonify({"ok": False, "error": "Escribe tu key (SM-XXXX-XXXX-XXXX)."}), 400
        if not srv or not re.match(r"^https?://", srv):
            return jsonify({"ok": False, "error": "Falta la dirección del servidor. Pega el bloque completo que te mandó Neymar (Servidor + Key)."}), 400
        fixed = str(getattr(_pub, "SERVER", "") or "").strip().rstrip("/") or _pointer_url()
        if fixed:
            srv = fixed
        prev_lic = S["lic"]
        S["lic"] = {"server": srv}                      # solo para _call; si falla se restaura lo anterior
        try:
            r, p = _call("/lic/activate", {"key": key})
        except urllib.error.HTTPError as e:
            S["lic"] = prev_lic
            try:
                msg = json.loads(e.read().decode()).get("error")
            except Exception:
                msg = None
            return jsonify({"ok": False, "error": msg or f"El servidor respondió {e.code}."}), 400
        except ValueError:
            S["lic"] = prev_lic
            return jsonify({"ok": False, "error": "Ese servidor no es el de SmClips (respuesta sin firma válida)."}), 400
        except Exception:
            S["lic"] = prev_lic
            return jsonify({"ok": False, "error": "No pude conectar con el servidor. Revisa tu internet o la dirección."}), 502
        if not p.get("ok") or not p.get("token"):
            S["lic"] = prev_lic
            return jsonify({"ok": False, "error": p.get("error") or "Key no válida."}), 400
        S["lic"] = {"token": p["token"], "server": "" if fixed else srv, "name": p.get("name", ""), "plan": p.get("plan", ""),
                    "proof": r, "seen": time.time()}
        _save_lic()
        _check_once()
        return jsonify({"ok": True, "name": p.get("name", "")})

    @app.post("/api/lic/refresh")
    def lic_refresh():
        _check_once()
        return lic_status()

    @app.post("/api/pc/update/apply")
    def pc_update_apply():
        lic = S["lic"]
        srv = _server()
        try:
            url = f"{srv}/lic/update.zip?token={lic.get('token','')}&machine={machine_id()}"
            req = urllib.request.Request(url, headers={"User-Agent": "SmClips-PC"})
            with urllib.request.urlopen(req, timeout=120) as r:
                zb = r.read()
            n = _apply_update(zb)
        except Exception as e:
            return jsonify({"error": f"No pude actualizar: {str(e)[:160]}"}), 500
        return jsonify({"ok": True, "files": n, "restart": True})

    # --- info general (abierta: la pantalla de activación la usa)
    @app.get("/api/pc/info")
    def pc_info():
        return jsonify({"version": VERSION, "wa": SUPPORT_WA, "licensed": licensed(), "gpu": S["gpu"]["name"], "gpu_tested": S["gpu"]["tested"],
                        "prefs": S["prefs"], "server": _server()})

    @app.post("/api/pc/prefs")
    def pc_prefs():
        d = request.get_json(silent=True) or {}
        p = S["prefs"]
        if "gpu" in d:
            p["gpu"] = bool(d["gpu"])
        if d.get("theme") in ("dark", "light"):
            p["theme"] = d["theme"]
        if d.get("grid") in (3, 4):
            p["grid"] = d["grid"]
        if "bak" in d:
            p["bak"] = bool(d["bak"])
        if d.get("solo_style") in ("blur", "negro"):
            p["solo_style"] = d["solo_style"]
        if isinstance(d.get("live_hotkey"), str):
            import pc_live as _pl
            hk = _pl.parse_hotkey(d["live_hotkey"])
            if not hk:
                return jsonify({"error": "Atajo no válido. Usa por ejemplo Ctrl+Alt+F9."}), 400
            p["live_hotkey"] = hk[2]
        try:
            if d.get("live_secs") is not None:
                p["live_secs"] = max(10, min(600, int(d["live_secs"])))
        except Exception:
            pass
        _jsave(S["data"] / "pc_prefs.json", p)
        return jsonify(p)

    @app.get("/api/pc/shutdown")
    def shutdown_state():
        return jsonify({"ok": True, "on": bool(_SHUT["on"]), "supported": os.name == "nt"})

    @app.post("/api/pc/shutdown")
    def shutdown_set():
        b = request.get_json(silent=True) or {}
        if os.name != "nt":
            return jsonify({"error": "Apagar el PC solo funciona en Windows."}), 400
        on = bool(b.get("on"))
        _SHUT.update(on=on, armed=False, since=time.time())
        if not on:                                   # «No apagar»: también cancela un apagado ya anunciado
            try:
                _real_sp.run(["shutdown", "/a"], capture_output=True)
            except Exception:
                pass
        return jsonify({"ok": True, "on": on})

    @app.post("/api/pc/clips/keep/<jid>")
    def pc_clips_keep(jid):
        """Deja SOLO los clips marcados y borra los demás (y sus archivos)."""
        clip = S["clip"]
        d = request.get_json(silent=True) or {}
        keep = d.get("keep")
        if not isinstance(keep, list) or not keep:
            return jsonify({"error": "Marca al menos un clip para conservar."}), 400
        j = clip.get_job(jid)
        keep = {int(x) for x in keep if str(x).lstrip("-").isdigit()}
        removed = clip.purge_unselected(j, keep)
        clip.save_job(j)
        return jsonify({"removed": removed, "kept": len(j.get("clips", []))})

    @app.get("/api/pc/gpu")
    def pc_gpu():
        return jsonify({"name": S["gpu"]["name"], "enc": (S["gpu"]["enc"] or [None])[0], "tested": S["gpu"]["tested"], "on": bool(S["prefs"].get("gpu", True))})

    # --- favoritos y etiquetas
    @app.get("/api/pc/meta")
    def pc_meta_get():
        return jsonify(_jload(S["data"] / "pc_meta.json", {}))

    @app.post("/api/pc/meta")
    def pc_meta_set():
        d = request.get_json(silent=True) or {}
        key = f"{str(d.get('jid') or '')[:40]}:{int(d.get('i') or 0)}"
        with _LOCK:
            m = _jload(S["data"] / "pc_meta.json", {})
            cur = m.get(key, {})
            if "fav" in d:
                cur["fav"] = bool(d["fav"])
            if "tags" in d and isinstance(d["tags"], list):
                cur["tags"] = [re.sub(r"\s+", " ", str(t)).strip()[:24] for t in d["tags"] if str(t).strip()][:8]
            m[key] = cur
            _jsave(S["data"] / "pc_meta.json", m)
        return jsonify({"ok": True, "meta": cur})

    @app.get("/api/pc/estilos")
    def pc_estilos():
        return jsonify([{"id": k, "nombre": v["nombre"]} for k, v in ESTILOS.items()])

    @app.get("/api/pc/estilo/<eid>")
    def pc_estilo(eid):
        e = ESTILOS.get(eid)
        return jsonify(e["settings"] if e else {})

    # --- copias de seguridad
    @app.post("/api/pc/backup/now")
    def pc_bak_now():
        try:
            p = make_backup()
            return jsonify({"ok": True, "name": p.name})
        except Exception as e:
            return jsonify({"error": str(e)[:160]}), 500

    @app.get("/api/pc/backup/list")
    def pc_bak_list():
        fs = sorted(_backup_dir().glob("SmClips-*.zip"), reverse=True)
        return jsonify([{"name": f.name, "mb": round(f.stat().st_size / 1e6, 2), "t": int(f.stat().st_mtime)} for f in fs])

    @app.post("/api/pc/backup/restore")
    def pc_bak_restore():
        name = str((request.get_json(silent=True) or {}).get("name") or "")
        p = _backup_dir() / Path(name).name
        if not re.fullmatch(r"SmClips-[0-9-]+\.zip", p.name) or not p.is_file():
            return jsonify({"error": "No encuentro esa copia"}), 404
        root = S["data"].resolve()
        n = 0
        with zipfile.ZipFile(p) as z:
            for nm in z.namelist():
                parts = Path(nm).parts
                if nm.endswith("/") or not parts or ".." in parts or Path(nm).is_absolute():
                    continue
                dest = (S["data"] / nm).resolve()
                if root not in dest.parents:
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(nm))
                n += 1
        return jsonify({"restored": n, "restart": True})

    # --- Clips de hoy: último directo de un streamer en YouTube / Twitch / Kick
    @app.post("/api/pc/today")
    def pc_today():
        d = request.get_json(silent=True) or {}
        plat = str(d.get("platform") or "").lower()
        name = re.sub(r"[^A-Za-z0-9_.@-]", "", str(d.get("name") or "")).lstrip("@")[:50]
        if not name:
            return jsonify({"error": "Escribe el nombre del streamer."}), 400
        if plat == "tiktok":
            return jsonify({"live": True, "url": f"https://www.tiktok.com/@{name}/live", "title": f"Live de @{name}"})
        if plat == "kick":
            try:
                import v62
                r = v62.kick_today(name)
            except Exception as e:
                return jsonify({"error": f"No pude consultar Kick: {str(e)[:120]}"}), 500
            if r.get("url"):
                return jsonify(r)
            return jsonify({"error": r.get("error") or "No encontré un directo reciente de ese canal en Kick.", "skipped": r.get("skipped", [])}), 404
        src = {"twitch": f"https://www.twitch.tv/{name}/videos?filter=archives&sort=time",
               "youtube": f"https://www.youtube.com/@{name}/streams"}.get(plat)
        if not src:
            return jsonify({"error": "Plataforma no válida."}), 400
        try:
            cmd = list(clip.ytdlp_cmd()) + ["--flat-playlist", "-J", "--playlist-end", "1", "--no-warnings", src]
            r = _real_sp.run(cmd, capture_output=True, text=True, timeout=60)
            j = json.loads(r.stdout or "{}")
            e = (j.get("entries") or [None])[0]
            if not e:
                raise ValueError("sin resultados")
            url = e.get("url") or e.get("webpage_url") or ""
            if url and not url.startswith("http"):
                url = ("https://www.youtube.com/watch?v=" + url) if plat == "youtube" else url
            return jsonify({"url": url, "title": e.get("title", ""), "duration": e.get("duration") or ""})
        except Exception:
            return jsonify({"error": f"No encontré un directo reciente de ese canal en {plat.capitalize()}. Pega el enlace del directo a mano."}), 404

    try:                                    # Editor profesional (PRO VIDEO EDITOR): ver proeditor.py y static/pe.*
        import proeditor
        proeditor.init(app, clip)
    except Exception as e:
        print("[SmClips] proeditor no pudo arrancar:", e, file=sys.stderr)
    try:                                    # v4.26: plantillas, texto por red, multired, opciones por clip
        import pc_extras
        pc_extras.init(app, clip, data)
    except Exception as e:
        print("[SmClips] pc_extras no pudo arrancar:", e, file=sys.stderr)
    try:                                    # v6.0: perfiles, portada, limpieza, salud, novedades, cola
        import mobile_extras
        mobile_extras.init(app, clip, data)
    except Exception as e:
        print("[SmClips] mobile_extras no pudo arrancar:", e, file=sys.stderr)
    try:                                    # v6.1: velocidad, maratón, estilos, final de marca, compartir, ranking, avisos
        import v61
        v61.init(app, clip, data)
    except Exception as e:
        print("[SmClips] v61 no pudo arrancar:", e, file=sys.stderr)
    try:                                    # v6.2: Clips de hoy robusto, filtro de voz/música, escaneo de pantalla
        import v62
        v62.init(app, clip, data)
    except Exception as e:
        print("[SmClips] v62 no pudo arrancar:", e, file=sys.stderr)
    try:                                    # v6.4: miniaturas, reacción, reanudar exportaciones, limpieza, cola, streamers
        import v64
        v64.init(app, clip, data)
    except Exception as e:
        print("[SmClips] v64 no pudo arrancar:", e, file=sys.stderr)
    try:
        import v65
        v65.init(app, clip, data)
    except Exception as e:
        print("[SmClips] v65 no pudo arrancar:", e, file=sys.stderr)
    try:
        import v66
        v66.init(app, clip)
    except Exception as e:
        print("[SmClips] v66 no pudo arrancar:", e, file=sys.stderr)
    try:                                    # v4.26: Redes Sociales (OAuth oficial, cola, programación)
        import social
        social.init(app, clip, data)
    except Exception as e:
        print("[SmClips] social no pudo arrancar:", e, file=sys.stderr)
    try:                                    # «Directo + botón» (Stream Deck): ver pc_live.py
        import pc_live
        pc_live.init(app, clip, S["prefs"], data)
    except Exception as e:
        print("[SmClips] pc_live no pudo arrancar:", e, file=sys.stderr)


def _vkey(v):
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.\-]", str(v)))
