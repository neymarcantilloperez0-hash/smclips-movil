# -*- coding: utf-8 -*-
"""SmClips PC · Redes Sociales (v4.26)

Publica clips ya exportados en YouTube, TikTok, Facebook (Páginas) e Instagram (Reels) con las APIs OFICIALES.
  - OAuth 2.0 con redirección a este mismo programa (http://localhost:<puerto>/api/social/cb/<red>), PKCE donde existe.
  - Cada persona que instala SmClips conecta SUS cuentas; los datos viven en SU carpeta de usuario (nunca en un servidor nuestro).
  - Tokens cifrados con DPAPI de Windows (ligado al usuario de Windows). Sin DPAPI (pruebas en otro sistema) se usa
    Fernet con una llave local; nunca se escriben tokens en el registro.
  - Cola persistente (social/queue.json): programar, aprobar, cancelar, reintentar (máx. 3, con espera), evitar duplicados.
  - Estadísticas: solo lo que devuelve cada API (YouTube: vistas/likes/comentarios; Instagram: likes/comentarios).
    Nada se inventa; las recomendaciones de horario salen solo si hay datos suficientes (≥ 8 publicaciones medidas).

LO QUE CADA RED EXIGE (resumen; detalle en docs/REDES_SOCIALES.md):
  - Hace falta registrar una app de desarrollador por red (client_id / secret) y pegarla en Redes → Ajustes.
  - Mientras la app no esté aprobada/auditada por la red, solo publica en las cuentas autorizadas como probadoras:
    TikTok (sin auditoría = solo «privado»), Instagram/Facebook (app en modo desarrollo = solo cuentas con rol en la app),
    YouTube (app sin verificar = hasta 100 usuarios de prueba y vídeos bloqueados como privados hasta verificar).
"""
import base64
import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

C = None
DIR = None
_LOCK = threading.RLock()
_PENDING = {}          # state -> {platform, verifier, redirect, t}
GRAPH = "https://graph.facebook.com/v21.0"

PLATFORMS = {
    "youtube": {"name": "YouTube", "color": "#FF0000", "scopes": ["https://www.googleapis.com/auth/youtube.upload",
                                                                    "https://www.googleapis.com/auth/youtube.readonly"],
                "doc": "https://console.cloud.google.com/apis/credentials (tipo «Aplicación de escritorio» + YouTube Data API v3)",
                "max_title": 100, "max_desc": 5000},
    "tiktok": {"name": "TikTok", "color": "#000000", "scopes": ["user.info.basic", "video.publish", "video.upload"],
               "doc": "https://developers.tiktok.com/apps (producto «Content Posting API»)", "max_title": 150, "max_desc": 2200},
    "facebook": {"name": "Facebook", "color": "#1877F2",
                 "scopes": ["pages_show_list", "pages_manage_posts", "pages_read_engagement", "business_management"],
                 "doc": "https://developers.facebook.com/apps (tipo «Empresa»)", "max_title": 255, "max_desc": 5000},
    "instagram": {"name": "Instagram", "color": "#E4405F",
                  "scopes": ["instagram_basic", "instagram_content_publish", "pages_show_list", "pages_read_engagement",
                             "business_management"],
                  "doc": "https://developers.facebook.com/apps (misma app de Meta; cuenta de Instagram profesional vinculada a una Página)",
                  "max_title": 150, "max_desc": 2200},
}


# ---------------------------------------------------------------- cifrado
def _dpapi(data, protect=True):
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    inb = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out = BLOB()
    f = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not (f(ctypes.byref(inb), None, None, None, None, 0, ctypes.byref(out)) if protect else
            f(ctypes.byref(inb), None, None, None, None, 0, ctypes.byref(out))):
        raise OSError("DPAPI falló")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def _fernet():
    from cryptography.fernet import Fernet
    kf = DIR / "local.key"
    if not kf.exists():
        kf.write_bytes(Fernet.generate_key())
        try:
            os.chmod(kf, 0o600)
        except Exception:
            pass
    return Fernet(kf.read_bytes())


def _lkey():
    kf = DIR / "local.key"
    if not kf.exists():
        kf.write_bytes(base64.urlsafe_b64encode(os.urandom(32)))
        try:
            os.chmod(kf, 0o600)
        except Exception:
            pass
    return base64.urlsafe_b64decode(kf.read_bytes().strip())[:32]


def _stream(key, nonce, n):
    import hashlib
    import hmac
    out, i = b"", 0
    while len(out) < n:
        out += hmac.new(key, nonce + i.to_bytes(8, "big"), hashlib.sha256).digest()
        i += 1
    return out[:n]


def _seal_py(raw):
    """v6.0: cifrado con la librería estándar (sin «cryptography», que en Termux suele no estar): flujo HMAC-SHA256 + firma."""
    import hashlib
    import hmac
    key = _lkey()
    nonce = os.urandom(16)
    ct = bytes(x ^ y for x, y in zip(raw, _stream(key, nonce, len(raw))))
    tag = hmac.new(key, b"tag" + nonce + ct, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + ct + tag).decode()


def _unseal_py(txt):
    import hashlib
    import hmac
    key = _lkey()
    d = base64.urlsafe_b64decode(txt.encode())
    nonce, ct, tag = d[:16], d[16:-32], d[-32:]
    if not hmac.compare_digest(tag, hmac.new(key, b"tag" + nonce + ct, hashlib.sha256).digest()):
        raise ValueError("firma inválida")
    return bytes(x ^ y for x, y in zip(ct, _stream(key, nonce, len(ct))))


def seal(obj):
    raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    if os.name == "nt":
        return "d1:" + base64.b64encode(_dpapi(raw, True)).decode()
    try:
        return "f1:" + _fernet().encrypt(raw).decode()
    except ImportError:
        return "s1:" + _seal_py(raw)


def unseal(txt):
    try:
        if txt.startswith("d1:"):
            return json.loads(_dpapi(base64.b64decode(txt[3:]), False).decode("utf-8"))
        if txt.startswith("f1:"):
            return json.loads(_fernet().decrypt(txt[3:].encode()).decode("utf-8"))
        if txt.startswith("s1:"):
            return json.loads(_unseal_py(txt[3:]).decode("utf-8"))
    except Exception:
        pass
    return None


def _redact(s):
    s = str(s)
    s = re.sub(r"(access_token|refresh_token|client_secret|code|Authorization|code_verifier)([\"'=: ]+)[^&\"'\s,}]{6,}", r"\1\2***", s)
    return s[:300]


# ---------------------------------------------------------------- almacenamiento
def _read(name, default):
    try:
        return json.loads((DIR / name).read_text("utf-8"))
    except Exception:
        return default


def _write(name, data):
    with _LOCK:
        tmp = DIR / (name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
        tmp.replace(DIR / name)


def _cfg_all():
    v = _read("apps.json", {})
    out = {}
    for k, val in v.items():
        d = unseal(val) if isinstance(val, str) else None
        if d:
            out[k] = d
    return out


def _cfg_set(platform, client_id, client_secret):
    v = _read("apps.json", {})
    v[platform] = seal({"id": client_id.strip(), "secret": client_secret.strip()})
    _write("apps.json", v)


def _accounts():
    d = _read("accounts.json", {})
    out = []
    for aid, val in d.items():
        a = unseal(val) if isinstance(val, str) else None
        if a:
            a["id"] = aid
            out.append(a)
    return out


def _acc_put(a):
    d = _read("accounts.json", {})
    aid = a["id"]
    d[aid] = seal({k: v for k, v in a.items() if k != "id"})
    _write("accounts.json", d)


def _public_acc(a):
    return {"id": a["id"], "platform": a["platform"], "name": a.get("name", ""), "avatar": a.get("avatar", ""),
            "handle": a.get("handle", ""), "expires": a.get("expires"), "ok": not a.get("error"), "error": a.get("error", ""),
            "can_refresh": bool(a.get("refresh_token") or a["platform"] in ("facebook", "instagram"))}


# ---------------------------------------------------------------- HTTP
class ApiError(Exception):
    pass


def http(method, url, headers=None, data=None, form=None, jsn=None, timeout=60, raw=False):
    h = dict(headers or {})
    body = data
    if form is not None:
        body = urllib.parse.urlencode(form).encode()
        h.setdefault("Content-Type", "application/x-www-form-urlencoded")
    if jsn is not None:
        body = json.dumps(jsn).encode()
        h.setdefault("Content-Type", "application/json; charset=UTF-8")
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read()
            if raw:
                return r.status, dict(r.headers), txt
            try:
                return r.status, json.loads(txt.decode("utf-8") or "{}")
            except Exception:
                return r.status, {"_raw": txt.decode("utf-8", "replace")[:300]}
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(txt)
        except Exception:
            j = {"_raw": txt[:300]}
        if raw:
            return e.code, dict(e.headers), txt.encode()
        return e.code, j
    except Exception as e:
        raise ApiError("No pude conectar: " + str(e)[:120])


def _err_text(j):
    if isinstance(j, dict):
        e = j.get("error")
        if isinstance(e, dict):
            return str(e.get("message") or e.get("code") or e)[:200]
        if e:
            return (str(e) + " " + str(j.get("error_description") or j.get("message") or ""))[:200]
        if j.get("message"):
            return str(j["message"])[:200]
        if j.get("_raw"):
            return j["_raw"][:200]
    return str(j)[:200]


# ---------------------------------------------------------------- OAuth
def _pkce():
    v = secrets.token_urlsafe(64)[:96]
    return v


def auth_url(platform, redirect):
    cfg = _cfg_all().get(platform if platform in ("youtube", "tiktok") else "meta")
    if not cfg or not cfg.get("id"):
        raise ApiError("Primero pega el ID de la app de " + PLATFORMS[platform]["name"] + " en Ajustes de Redes.")
    state = secrets.token_urlsafe(24)
    ver = _pkce()
    _PENDING[state] = {"platform": platform, "verifier": ver, "redirect": redirect, "t": time.time()}
    for k in [k for k, v in _PENDING.items() if time.time() - v["t"] > 900]:
        _PENDING.pop(k, None)
    if platform == "youtube":
        ch = base64.urlsafe_b64encode(hashlib.sha256(ver.encode()).digest()).decode().rstrip("=")
        q = {"client_id": cfg["id"], "redirect_uri": redirect, "response_type": "code", "scope": " ".join(PLATFORMS[platform]["scopes"]),
             "access_type": "offline", "prompt": "consent", "state": state, "code_challenge": ch, "code_challenge_method": "S256"}
        return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)
    if platform == "tiktok":
        ch = hashlib.sha256(ver.encode()).hexdigest()           # TikTok pide el hash en hexadecimal
        q = {"client_key": cfg["id"], "scope": ",".join(PLATFORMS[platform]["scopes"]), "response_type": "code",
             "redirect_uri": redirect, "state": state, "code_challenge": ch, "code_challenge_method": "S256"}
        return "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(q)
    q = {"client_id": cfg["id"], "redirect_uri": redirect, "state": state, "response_type": "code",
         "scope": ",".join(PLATFORMS[platform]["scopes"])}
    return "https://www.facebook.com/v21.0/dialog/oauth?" + urllib.parse.urlencode(q)


def finish_oauth(state, code):
    """Cambia el código por tokens y guarda las cuentas. -> lista de cuentas nuevas (públicas)."""
    p = _PENDING.pop(state, None)
    if not p:
        raise ApiError("La conexión caducó o no es válida. Vuelve a intentarlo desde SmClips.")
    pf, redirect = p["platform"], p["redirect"]
    cfgs = _cfg_all()
    out = []
    if pf == "youtube":
        cfg = cfgs["youtube"]
        st, j = http("POST", "https://oauth2.googleapis.com/token", form={
            "client_id": cfg["id"], "client_secret": cfg.get("secret", ""), "code": code, "code_verifier": p["verifier"],
            "grant_type": "authorization_code", "redirect_uri": redirect})
        if st != 200 or not j.get("access_token"):
            raise ApiError("Google rechazó la conexión: " + _err_text(j))
        st, me = http("GET", "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
                      {"Authorization": "Bearer " + j["access_token"]})
        items = me.get("items") or []
        if st != 200 or not items:
            raise ApiError("Esa cuenta de Google no tiene un canal de YouTube (o falta permiso): " + _err_text(me))
        for it in items[:3]:
            sn = it.get("snippet") or {}
            a = {"id": "yt_" + it["id"], "platform": "youtube", "name": sn.get("title", "YouTube"), "handle": sn.get("customUrl", ""),
                 "avatar": ((sn.get("thumbnails") or {}).get("default") or {}).get("url", ""), "channel": it["id"],
                 "access_token": j["access_token"], "refresh_token": j.get("refresh_token") or "",
                 "expires": int(time.time()) + int(j.get("expires_in") or 3000)}
            old = next((x for x in _accounts() if x["id"] == a["id"]), None)
            if old and not a["refresh_token"]:
                a["refresh_token"] = old.get("refresh_token", "")
            _acc_put(a)
            out.append(_public_acc(a))
    elif pf == "tiktok":
        cfg = cfgs["tiktok"]
        st, j = http("POST", "https://open.tiktokapis.com/v2/oauth/token/", form={
            "client_key": cfg["id"], "client_secret": cfg.get("secret", ""), "code": code, "grant_type": "authorization_code",
            "redirect_uri": redirect, "code_verifier": p["verifier"]})
        if st != 200 or not j.get("access_token"):
            raise ApiError("TikTok rechazó la conexión: " + _err_text(j))
        st, me = http("GET", "https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name,avatar_url",
                      {"Authorization": "Bearer " + j["access_token"]})
        u = ((me.get("data") or {}).get("user")) or {}
        a = {"id": "tt_" + (j.get("open_id") or u.get("open_id") or secrets.token_hex(4)), "platform": "tiktok",
             "name": u.get("display_name") or "TikTok", "avatar": u.get("avatar_url", ""), "handle": "",
             "access_token": j["access_token"], "refresh_token": j.get("refresh_token", ""),
             "expires": int(time.time()) + int(j.get("expires_in") or 80000),
             "refresh_expires": int(time.time()) + int(j.get("refresh_expires_in") or 0)}
        _acc_put(a)
        out.append(_public_acc(a))
    else:
        cfg = cfgs["meta"]
        st, j = http("GET", GRAPH + "/oauth/access_token?" + urllib.parse.urlencode({
            "client_id": cfg["id"], "client_secret": cfg.get("secret", ""), "redirect_uri": redirect, "code": code}))
        if st != 200 or not j.get("access_token"):
            raise ApiError("Meta rechazó la conexión: " + _err_text(j))
        st, j2 = http("GET", GRAPH + "/oauth/access_token?" + urllib.parse.urlencode({
            "grant_type": "fb_exchange_token", "client_id": cfg["id"], "client_secret": cfg.get("secret", ""),
            "fb_exchange_token": j["access_token"]}))
        ut = j2.get("access_token") or j["access_token"]
        st, pg = http("GET", GRAPH + "/me/accounts?" + urllib.parse.urlencode({
            "fields": "id,name,access_token,picture{url},instagram_business_account{id,username,profile_picture_url}",
            "limit": 25, "access_token": ut}))
        if st != 200:
            raise ApiError("No pude leer tus Páginas: " + _err_text(pg))
        for p_ in pg.get("data") or []:
            if pf == "facebook":
                a = {"id": "fb_" + p_["id"], "platform": "facebook", "name": p_.get("name", "Página"), "handle": "Página",
                     "avatar": (((p_.get("picture") or {}).get("data")) or {}).get("url", ""), "page_id": p_["id"],
                     "access_token": p_["access_token"], "expires": None}
                _acc_put(a)
                out.append(_public_acc(a))
            ig = p_.get("instagram_business_account")
            if pf == "instagram" and ig:
                a = {"id": "ig_" + ig["id"], "platform": "instagram", "name": ig.get("username", "Instagram"), "handle": "@" + ig.get("username", ""),
                     "avatar": ig.get("profile_picture_url", ""), "ig_id": ig["id"], "page_id": p_["id"],
                     "access_token": p_["access_token"], "expires": None}
                _acc_put(a)
                out.append(_public_acc(a))
        if not out:
            raise ApiError("No encontré " + ("Páginas de Facebook" if pf == "facebook" else "cuentas de Instagram profesional vinculadas a una Página")
                           + " en esa cuenta. Revisa que seas administrador y vuelve a intentarlo.")
    return out


def fresh_token(a):
    """Renueva el token si va a caducar. Devuelve el access_token vigente o lanza ApiError."""
    pf = a["platform"]
    if pf in ("facebook", "instagram"):
        return a["access_token"]            # token de Página: no caduca mientras la autorización siga vigente
    if a.get("expires") and a["expires"] - time.time() > 120:
        return a["access_token"]
    cfg = _cfg_all().get(pf)
    if not cfg or not a.get("refresh_token"):
        a["error"] = "Hay que volver a conectar esta cuenta."
        _acc_put(a)
        raise ApiError(a["error"])
    if pf == "youtube":
        st, j = http("POST", "https://oauth2.googleapis.com/token", form={
            "client_id": cfg["id"], "client_secret": cfg.get("secret", ""), "refresh_token": a["refresh_token"], "grant_type": "refresh_token"})
    else:
        st, j = http("POST", "https://open.tiktokapis.com/v2/oauth/token/", form={
            "client_key": cfg["id"], "client_secret": cfg.get("secret", ""), "grant_type": "refresh_token", "refresh_token": a["refresh_token"]})
    if st != 200 or not j.get("access_token"):
        a["error"] = "Hay que volver a conectar esta cuenta (" + _err_text(j)[:80] + ")."
        _acc_put(a)
        raise ApiError(a["error"])
    a["access_token"] = j["access_token"]
    a["refresh_token"] = j.get("refresh_token") or a["refresh_token"]
    a["expires"] = int(time.time()) + int(j.get("expires_in") or 3000)
    a.pop("error", None)
    _acc_put(a)
    return a["access_token"]


# ---------------------------------------------------------------- publicadores
def _put_file(url, headers, path, start=0, end=None):
    size = os.path.getsize(path)
    end = size if end is None else end
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(end - start)
    h = dict(headers)
    h["Content-Length"] = str(len(data))
    return http("PUT", url, h, data=data, timeout=600, raw=True)


def pub_youtube(a, path, meta, progress):
    tok = fresh_token(a)
    title = (meta.get("title") or "Clip")[:100]
    desc = (meta.get("desc") or "")
    tags = [t for t in meta.get("tags") or []][:15]
    if "#shorts" not in desc.lower():
        desc = (desc + "\n\n#Shorts").strip()
    st_ = {"privacyStatus": {"public": "public", "unlisted": "unlisted", "private": "private"}.get(meta.get("privacy"), "private"),
           "selfDeclaredMadeForKids": False}
    if meta.get("when") and meta.get("privacy") == "scheduled_native":
        pass
    body = {"snippet": {"title": title, "description": desc[:5000], "tags": tags, "categoryId": "22"}, "status": st_}
    size = os.path.getsize(path)
    st, h, txt = http("POST", "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      {"Authorization": "Bearer " + tok, "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4",
                       "Content-Type": "application/json; charset=UTF-8"}, data=json.dumps(body).encode(), raw=True)
    if st != 200:
        raise ApiError("YouTube no aceptó el vídeo: " + _redact(txt.decode("utf-8", "replace")))
    loc = h.get("Location") or h.get("location")
    chunk = 8 * 1024 * 1024
    pos = 0
    while pos < size:
        e = min(size, pos + chunk)
        st, h2, txt = _put_file(loc, {"Content-Range": f"bytes {pos}-{e - 1}/{size}", "Content-Type": "video/mp4"}, path, pos, e)
        if st in (200, 201):
            j = json.loads(txt.decode("utf-8") or "{}")
            vid = j.get("id")
            if vid and meta.get("thumb") and os.path.isfile(meta["thumb"]):
                try:
                    with open(meta["thumb"], "rb") as f:
                        http("POST", f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                             {"Authorization": "Bearer " + tok, "Content-Type": "image/jpeg"}, data=f.read())
                except Exception:
                    pass
            return {"id": vid, "url": f"https://youtube.com/shorts/{vid}"}
        if st == 308:
            pos = e
            progress(int(100 * pos / size))
            continue
        raise ApiError("YouTube cortó la subida: " + _redact(txt.decode("utf-8", "replace")))
    raise ApiError("YouTube no confirmó la subida.")


def pub_tiktok(a, path, meta, progress):
    tok = fresh_token(a)
    H = {"Authorization": "Bearer " + tok, "Content-Type": "application/json; charset=UTF-8"}
    st, ci = http("POST", "https://open.tiktokapis.com/v2/post/publish/creator_info/query/", H, jsn={})
    if st != 200 or (ci.get("error") or {}).get("code") not in (None, "ok"):
        raise ApiError("TikTok no dejó consultar la cuenta: " + _err_text((ci.get("error") or ci)))
    opts = ((ci.get("data") or {}).get("privacy_level_options")) or ["SELF_ONLY"]
    want = {"public": "PUBLIC_TO_EVERYONE", "friends": "MUTUAL_FOLLOW_FRIENDS", "private": "SELF_ONLY", "unlisted": "SELF_ONLY"}.get(meta.get("privacy"), "SELF_ONLY")
    priv = want if want in opts else ("SELF_ONLY" if "SELF_ONLY" in opts else opts[0])
    size = os.path.getsize(path)
    chunk = size if size <= 64 * 1024 * 1024 else 32 * 1024 * 1024
    n = max(1, size // chunk)
    title = ((meta.get("title") or "") + (("\n" + meta["desc"]) if meta.get("desc") else "")).strip()
    tags = " ".join("#" + t for t in (meta.get("tags") or [])[:5])
    title = (title + " " + tags).strip()[:2200]
    st, j = http("POST", "https://open.tiktokapis.com/v2/post/publish/video/init/", H, jsn={
        "post_info": {"title": title, "privacy_level": priv, "disable_duet": False, "disable_comment": False, "disable_stitch": False},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": n}})
    if st != 200 or (j.get("error") or {}).get("code") not in (None, "ok"):
        raise ApiError("TikTok no aceptó el vídeo: " + _err_text(j.get("error") or j))
    up, pid = j["data"]["upload_url"], j["data"]["publish_id"]
    pos = 0
    for i in range(n):
        e = size if i == n - 1 else pos + chunk
        st, h2, txt = _put_file(up, {"Content-Type": "video/mp4", "Content-Range": f"bytes {pos}-{e - 1}/{size}"}, path, pos, e)
        if st not in (200, 201, 206):
            raise ApiError("TikTok cortó la subida: " + _redact(txt.decode("utf-8", "replace")))
        pos = e
        progress(int(100 * pos / size))
    for _ in range(30):                           # esperar el resultado (hasta ~2.5 min)
        time.sleep(5)
        st, s = http("POST", "https://open.tiktokapis.com/v2/post/publish/status/fetch/", H, jsn={"publish_id": pid})
        d = s.get("data") or {}
        stt = d.get("status")
        if stt == "PUBLISH_COMPLETE":
            ids = d.get("publicaly_available_post_id") or d.get("publicly_available_post_id") or []
            return {"id": pid, "url": "", "note": "Publicado" + (" (en privado: la app de TikTok aún no está auditada)" if priv == "SELF_ONLY" else ""),
                    "post_id": ids[0] if ids else ""}
        if stt == "FAILED":
            raise ApiError("TikTok falló: " + str(d.get("fail_reason") or "sin detalle"))
    return {"id": pid, "url": "", "note": "TikTok sigue procesando; revisa en su app."}


def _rupload(url, tok, path):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        data = f.read()
    st, h, txt = http("POST", url, {"Authorization": "OAuth " + tok, "offset": "0", "file_size": str(size),
                                    "Content-Type": "application/octet-stream", "Content-Length": str(size)}, data=data, timeout=900, raw=True)
    if st not in (200, 201):
        raise ApiError("Meta cortó la subida: " + _redact(txt.decode("utf-8", "replace")))


def pub_facebook(a, path, meta, progress):
    tok, pid = a["access_token"], a["page_id"]
    st, j = http("POST", f"{GRAPH}/{pid}/video_reels", form={"upload_phase": "start", "access_token": tok})
    if st != 200 or not j.get("video_id"):
        raise ApiError("Facebook no aceptó el Reel: " + _err_text(j))
    vid = j["video_id"]
    _rupload(j.get("upload_url") or f"https://rupload.facebook.com/video-upload/v21.0/{vid}", tok, path)
    progress(80)
    desc = ((meta.get("title") or "") + ("\n\n" + meta["desc"] if meta.get("desc") else "") + "\n" + " ".join("#" + t for t in meta.get("tags") or [])).strip()
    f = {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED" if meta.get("privacy") != "private" else "DRAFT",
         "description": desc[:5000], "access_token": tok}
    st, j = http("POST", f"{GRAPH}/{pid}/video_reels", form=f)
    if st != 200 or j.get("success") is False:
        raise ApiError("Facebook no terminó de publicar: " + _err_text(j))
    return {"id": vid, "url": f"https://www.facebook.com/reel/{vid}"}


def pub_instagram(a, path, meta, progress):
    tok, ig = a["access_token"], a["ig_id"]
    cap = ((meta.get("title") or "") + ("\n\n" + meta["desc"] if meta.get("desc") else "") + "\n" + " ".join("#" + t for t in meta.get("tags") or [])).strip()
    st, j = http("POST", f"{GRAPH}/{ig}/media", form={"media_type": "REELS", "upload_type": "resumable", "caption": cap[:2200], "access_token": tok})
    if st != 200 or not j.get("id"):
        raise ApiError("Instagram no aceptó el Reel: " + _err_text(j))
    cid = j["id"]
    _rupload(j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v21.0/{cid}", tok, path)
    progress(70)
    for _ in range(40):
        time.sleep(5)
        st, s = http("GET", f"{GRAPH}/{cid}?" + urllib.parse.urlencode({"fields": "status_code,status", "access_token": tok}))
        sc = s.get("status_code")
        if sc == "FINISHED":
            break
        if sc == "ERROR":
            raise ApiError("Instagram no pudo procesar el vídeo: " + str(s.get("status"))[:150])
    else:
        raise ApiError("Instagram tardó demasiado en procesar el vídeo.")
    st, j = http("POST", f"{GRAPH}/{ig}/media_publish", form={"creation_id": cid, "access_token": tok})
    if st != 200 or not j.get("id"):
        raise ApiError("Instagram no publicó: " + _err_text(j))
    st, pm = http("GET", f"{GRAPH}/{j['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": tok}))
    return {"id": j["id"], "url": pm.get("permalink", "")}


PUBLISH = {"youtube": pub_youtube, "tiktok": pub_tiktok, "facebook": pub_facebook, "instagram": pub_instagram}


# ---------------------------------------------------------------- cola
STATES = ("needs_approval", "scheduled", "running", "done", "failed", "canceled")


def _queue():
    return _read("queue.json", {"items": [], "seen": []})


def _qsave(q):
    q["items"] = q["items"][-500:]
    q["seen"] = q["seen"][-2000:]
    _write("queue.json", q)


def _fingerprint(path, acc_id):
    try:
        st = os.stat(path)
        return hashlib.sha1(f"{path}|{st.st_size}|{int(st.st_mtime)}|{acc_id}".encode()).hexdigest()[:20]
    except Exception:
        return hashlib.sha1(f"{path}|{acc_id}".encode()).hexdigest()[:20]


def enqueue(path, jid, clip_n, targets, when, approved=True):
    """targets: [{account_id,title,desc,tags,privacy}] → lista de items creados o errores de duplicado."""
    if not os.path.isfile(path):
        raise ApiError("El archivo del clip ya no existe.")
    if os.path.getsize(path) < 2000:
        raise ApiError("El archivo del clip parece vacío o dañado.")
    q = _queue()
    accs = {x["id"]: x for x in _accounts()}
    made, skipped = [], []
    for t in targets:
        a = accs.get(t.get("account_id"))
        if not a:
            skipped.append({"account_id": t.get("account_id"), "why": "La cuenta ya no está conectada."})
            continue
        fp = _fingerprint(path, a["id"])
        dup = next((x for x in q["items"] if x["fp"] == fp and x["state"] in ("needs_approval", "scheduled", "running", "done")), None)
        if dup:
            skipped.append({"account_id": a["id"], "why": "Ese clip ya está " + ("publicado" if dup["state"] == "done" else "en la cola") + " para " + a.get("name", "")})
            continue
        lim = PLATFORMS[a["platform"]]
        it = {"id": secrets.token_hex(6), "fp": fp, "file": str(path), "jid": jid, "n": clip_n, "account_id": a["id"], "platform": a["platform"],
              "account_name": a.get("name", ""), "title": str(t.get("title") or "")[:lim["max_title"]],
              "desc": str(t.get("desc") or "")[:lim["max_desc"]],
              "tags": [re.sub(r"[^\w]", "", str(x)).lower() for x in (t.get("tags") or []) if str(x).strip()][:15],
              "privacy": t.get("privacy") if t.get("privacy") in ("public", "unlisted", "private", "friends") else "private",
              "when": float(when) if when else None, "state": "scheduled" if approved else "needs_approval", "tries": 0, "error": "",
              "progress": 0, "created": time.time(), "result": None, "log": []}
        q["items"].append(it)
        made.append(it["id"])
    _qsave(q)
    return made, skipped


def _notify(title, text, key):
    """Aviso en la esquina (el mismo sistema de avisos de SmClips). Nunca rompe la publicación."""
    try:
        C.notify(title, text, key="smclips-soc-" + str(key)[:8], url="/#/redes")
    except Exception:
        pass


def _log(it, msg):
    it["log"] = (it.get("log") or [])[-12:] + [time.strftime("%H:%M:%S") + " " + _redact(msg)]


def _run_item(item_id):
    q = _queue()
    it = next((x for x in q["items"] if x["id"] == item_id), None)
    if not it or it["state"] not in ("scheduled",):
        return
    it["state"], it["progress"], it["started"] = "running", 1, time.time()
    _qsave(q)
    a = next((x for x in _accounts() if x["id"] == it["account_id"]), None)

    def upd(**kw):
        qq = _queue()
        x = next((y for y in qq["items"] if y["id"] == item_id), None)
        if x:
            x.update(kw)
            _qsave(qq)
    try:
        if not a:
            raise ApiError("La cuenta ya no está conectada.")
        if not os.path.isfile(it["file"]):
            raise ApiError("El archivo del clip ya no existe.")
        meta = {k: it.get(k) for k in ("title", "desc", "tags", "privacy")}
        res = PUBLISH[a["platform"]](a, it["file"], meta, lambda p: upd(progress=int(p)))
        upd(state="done", progress=100, result=res, error="", finished=time.time())
        _notify("Publicado en " + PLATFORMS[a["platform"]]["name"], f"«{(it.get('title') or 'Tu clip')[:50]}» ya salió en {a.get('name', '')}.", it["id"])
    except Exception as e:
        msg = _redact(e)
        qq = _queue()
        x = next((y for y in qq["items"] if y["id"] == item_id), None)
        if x:
            x["tries"] = x.get("tries", 0) + 1
            _log(x, msg)
            if x["tries"] < 3 and not isinstance(e, (KeyError,)) and "conectada" not in msg and "no existe" not in msg:
                x["state"], x["when"], x["error"] = "scheduled", time.time() + 120 * x["tries"], "Reintentando: " + msg
            else:
                x["state"], x["error"] = "failed", msg
                _notify("No se pudo publicar", f"«{(x.get('title') or 'Tu clip')[:40]}» en {x.get('account_name', '')}: {msg[:90]}", x["id"])
            _qsave(qq)


_RUNNING = set()


def _scheduler():
    while True:
        try:
            now = time.time()
            q = _queue()
            for it in q["items"]:
                if it["state"] == "running" and now - it.get("started", it["created"]) > 7200:
                    it["state"] = "failed"
                    it["error"] = "Se interrumpió (cierre del programa)."
                if it["state"] == "scheduled" and (it.get("when") is None or it["when"] <= now) and it["id"] not in _RUNNING:
                    _RUNNING.add(it["id"])

                    def go(i=it["id"]):
                        try:
                            _run_item(i)
                        finally:
                            _RUNNING.discard(i)
                    threading.Thread(target=go, daemon=True).start()
            _qsave(q)
            _auto_prepare()
        except Exception:
            pass
        time.sleep(20)


def _recover():
    q = _queue()
    ch = False
    for it in q["items"]:
        if it["state"] == "running":      # el programa se cerró en medio de una subida: se reintenta sola
            it["state"], it["error"] = "scheduled", "Se reanudó tras reabrir SmClips."
            ch = True
    if ch:
        _qsave(q)


# ---------------------------------------------------------------- publicación automática (con aprobación)
def _auto_prepare():
    """Si está activado, cada clip exportado nuevo se deja en la cola «por aprobar» con título/descripción de la IA."""
    cfg = _read("auto.json", {})
    if not cfg.get("on") or not cfg.get("accounts"):
        return
    q = _queue()
    seen = set(q["seen"])
    accs = {x["id"]: x for x in _accounts()}
    changed = False
    for jid, j in list(getattr(C, "JOBS", {}).items()):
        for e in j.get("exports") or []:
            if e.get("status") != "done" or not e.get("file"):
                continue
            key = f"{jid}:{e['n']}"
            if key in seen:
                continue
            seen.add(key)
            changed = True
            try:
                path = C.export_path(j, e)
                c = C.clip_by_i(j, e.get("i")) or {}
                import pc_extras
                txt = pc_extras.post_text(j, c)
                tg = []
                for aid in cfg["accounts"]:
                    a = accs.get(aid)
                    if not a:
                        continue
                    k = {"youtube": "shorts", "tiktok": "tiktok", "instagram": "reels", "facebook": "reels"}[a["platform"]]
                    tg.append({"account_id": aid, "title": e.get("title") or c.get("title", ""), "desc": txt[k]["desc"], "tags": txt[k]["tags"],
                               "privacy": cfg.get("privacy", "private")})
                when = time.time() + float(cfg.get("delay_h", 2)) * 3600
                made, _sk = enqueue(str(path), jid, e["n"], tg, when, approved=False)
                if made:
                    _notify("Tienes clips por aprobar", f"«{(e.get('title') or c.get('title') or 'Un clip')[:50]}» está listo para publicar. Revísalo en Redes sociales.", made[0])
                q = _queue()
            except Exception:
                pass
    if changed:
        q = _queue()
        q["seen"] = list(seen)
        _qsave(q)


# ---------------------------------------------------------------- estadísticas (solo lo que dan las APIs)
def stats():
    q = _queue()
    accs = {x["id"]: x for x in _accounts()}
    rows = []
    for it in q["items"]:
        if it["state"] != "done" or not it.get("result"):
            continue
        a = accs.get(it["account_id"])
        r = {"id": it["id"], "platform": it["platform"], "title": it["title"], "url": it["result"].get("url", ""),
             "at": it.get("finished"), "views": None, "likes": None, "comments": None}
        try:
            if a and it["platform"] == "youtube":
                st, j = http("GET", "https://www.googleapis.com/youtube/v3/videos?part=statistics&id=" + it["result"]["id"],
                             {"Authorization": "Bearer " + fresh_token(a)})
                s = ((j.get("items") or [{}])[0]).get("statistics") or {}
                r.update(views=int(s["viewCount"]) if "viewCount" in s else None, likes=int(s["likeCount"]) if "likeCount" in s else None,
                         comments=int(s["commentCount"]) if "commentCount" in s else None)
            elif a and it["platform"] == "instagram":
                st, j = http("GET", f"{GRAPH}/{it['result']['id']}?" + urllib.parse.urlencode({"fields": "like_count,comments_count", "access_token": a["access_token"]}))
                r.update(likes=j.get("like_count"), comments=j.get("comments_count"))
        except Exception:
            pass
        rows.append(r)
    best = None
    meas = [r for r in rows if r["views"] is not None and r["at"]]
    if len(meas) >= 8:
        byh = {}
        for r in meas:
            byh.setdefault(time.localtime(r["at"]).tm_hour, []).append(r["views"])
        hr = max(byh.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))
        best = {"hour": hr[0], "avg_views": round(sum(hr[1]) / len(hr[1])), "n": len(meas)}
    return rows, best


# ---------------------------------------------------------------- rutas
def init(app, clip_module, data_dir):
    global C, DIR
    from flask import jsonify, request, Response
    C = clip_module
    DIR = Path(data_dir) / "social"
    DIR.mkdir(parents=True, exist_ok=True)
    _recover()
    threading.Thread(target=_scheduler, daemon=True).start()

    def redirect_for(pf):
        return f"{request.host_url.rstrip('/').replace('127.0.0.1', 'localhost')}/api/social/cb/{pf}"

    @app.get("/api/social/state")
    def s_state():
        cf = _cfg_all()
        plats = []
        for k, v in PLATFORMS.items():
            ck = k if k in ("youtube", "tiktok") else "meta"
            plats.append({"id": k, "name": v["name"], "color": v["color"], "configured": bool((cf.get(ck) or {}).get("id")),
                          "doc": v["doc"], "redirect": redirect_for(k), "brand": (Path(app.static_folder or ".") / "brands" / f"{k}.svg").is_file()})
        q = _queue()
        auto = _read("auto.json", {})
        return jsonify({"ok": True, "platforms": plats, "accounts": [_public_acc(a) for a in _accounts()],
                        "queue": sorted(q["items"], key=lambda x: (x.get("when") or x["created"]))[-120:],
                        "auto": {"on": bool(auto.get("on")), "accounts": auto.get("accounts", []), "delay_h": auto.get("delay_h", 2),
                                 "privacy": auto.get("privacy", "private")},
                        "crypto": "DPAPI de Windows" if os.name == "nt" else "cifrado local"})

    @app.post("/api/social/config")
    def s_config():
        b = request.get_json(silent=True) or {}
        pf = b.get("platform")
        if pf not in ("youtube", "tiktok", "meta"):
            return jsonify({"error": "Red no válida"}), 400
        cid = str(b.get("client_id") or "").strip()
        if not re.match(r"^[\w.\-~]{4,200}$", cid):
            return jsonify({"error": "El ID de la app no parece válido."}), 400
        _cfg_set(pf, cid, str(b.get("client_secret") or ""))
        return jsonify({"ok": True})

    @app.get("/api/social/connect/<pf>")
    def s_connect(pf):
        if pf not in PLATFORMS:
            return jsonify({"error": "Red no válida"}), 404
        try:
            return jsonify({"ok": True, "url": auth_url(pf, redirect_for(pf))})
        except ApiError as e:
            return jsonify({"error": str(e)}), 400

    @app.get("/api/social/cb/<pf>")
    def s_cb(pf):
        code, state, err = request.args.get("code"), request.args.get("state"), request.args.get("error") or request.args.get("error_reason")
        page = lambda t, ok: Response(f"<!doctype html><meta charset=utf-8><title>SmClips</title><body style='font-family:system-ui;background:#0b1020;color:#fff;"
                                      f"display:flex;align-items:center;justify-content:center;height:100vh;margin:0'><div style='text-align:center;max-width:420px'>"
                                      f"<h2>{'✅' if ok else '⚠️'} {t}</h2><p>Ya puedes cerrar esta ventana y volver a SmClips.</p></div>", mimetype="text/html")
        if err or not code or not state:
            return page("No se conectó la cuenta: " + str(err or "falta el código"), False)
        try:
            accs = finish_oauth(state, code)
            return page(f"Conectado: {', '.join(a['name'] for a in accs)}", True)
        except ApiError as e:
            return page(_redact(e), False)
        except Exception as e:
            return page("Error inesperado: " + _redact(e), False)

    @app.delete("/api/social/account/<aid>")
    def s_unlink(aid):
        d = _read("accounts.json", {})
        d.pop(aid, None)
        _write("accounts.json", d)
        q = _queue()
        for it in q["items"]:
            if it["account_id"] == aid and it["state"] in ("scheduled", "needs_approval"):
                it["state"], it["error"] = "canceled", "Cuenta desconectada."
        _qsave(q)
        return jsonify({"ok": True})

    @app.post("/api/social/enqueue")
    def s_enqueue():
        b = request.get_json(silent=True) or {}
        jid, n = b.get("jid"), b.get("n")
        j = C.JOBS.get(jid)
        e = next((x for x in (j or {}).get("exports") or [] if x.get("n") == n), None)
        if not e or e.get("status") != "done":
            return jsonify({"error": "Primero exporta el clip y espera a que termine."}), 400
        try:
            when = b.get("when")
            if when and float(when) < time.time() - 60:
                return jsonify({"error": "Esa hora ya pasó."}), 400
            made, skipped = enqueue(str(C.export_path(j, e)), jid, n, b.get("targets") or [], when, approved=b.get("approved", True))
        except ApiError as er:
            return jsonify({"error": str(er)}), 400
        return jsonify({"ok": True, "queued": len(made), "skipped": skipped})

    def _mut(iid, fn):
        q = _queue()
        it = next((x for x in q["items"] if x["id"] == iid), None)
        if not it:
            return jsonify({"error": "No existe"}), 404
        r = fn(it)
        if r:
            return jsonify({"error": r}), 400
        _qsave(q)
        return jsonify({"ok": True})

    @app.post("/api/social/item/<iid>/<act>")
    def s_item(iid, act):
        b = request.get_json(silent=True) or {}

        def f(it):
            if act == "cancel":
                if it["state"] not in ("scheduled", "needs_approval", "failed"):
                    return "Solo se cancelan los pendientes."
                it["state"] = "canceled"
            elif act == "approve":
                if it["state"] != "needs_approval":
                    return "Ya estaba aprobado."
                it["state"] = "scheduled"
            elif act == "retry":
                if it["state"] not in ("failed", "canceled"):
                    return "Solo se reintentan los que fallaron."
                it.update(state="scheduled", tries=0, error="", when=None)
            elif act == "now":
                if it["state"] not in ("scheduled", "needs_approval"):
                    return "No se puede publicar ahora."
                it.update(state="scheduled", when=None)
            elif act == "edit":
                lim = PLATFORMS[it["platform"]]
                if it["state"] not in ("scheduled", "needs_approval", "failed"):
                    return "Ya no se puede editar."
                if "title" in b:
                    it["title"] = str(b["title"])[:lim["max_title"]]
                if "desc" in b:
                    it["desc"] = str(b["desc"])[:lim["max_desc"]]
                if "tags" in b:
                    it["tags"] = [re.sub(r"[^\w]", "", str(x)).lower() for x in b["tags"] if str(x).strip()][:15]
                if b.get("privacy") in ("public", "unlisted", "private", "friends"):
                    it["privacy"] = b["privacy"]
                if "when" in b:
                    it["when"] = float(b["when"]) if b["when"] else None
            else:
                return "Acción no válida"
        return _mut(iid, f)

    @app.post("/api/social/auto")
    def s_auto():
        b = request.get_json(silent=True) or {}
        q = _queue()
        if b.get("on"):                      # lo ya exportado antes de activar no se encola solo
            seen = set(q["seen"])
            for jid, j in list(C.JOBS.items()):
                for e in j.get("exports") or []:
                    seen.add(f"{jid}:{e.get('n')}")
            q["seen"] = list(seen)
            _qsave(q)
        _write("auto.json", {"on": bool(b.get("on")), "accounts": [str(x) for x in (b.get("accounts") or [])][:12],
                             "delay_h": max(0.0, min(72.0, float(b.get("delay_h") or 2))),
                             "privacy": b.get("privacy") if b.get("privacy") in ("public", "unlisted", "private", "friends") else "private",
                             "since": time.time()})
        return jsonify({"ok": True})

    @app.get("/api/social/stats")
    def s_stats():
        rows, best = stats()
        return jsonify({"ok": True, "rows": rows, "best": best,
                        "note": "Solo se muestran números que entregan las APIs de cada red (YouTube e Instagram). TikTok y Facebook no se consultan todavía."})
