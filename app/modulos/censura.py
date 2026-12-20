"""v4.11 · Censura de groserías mejorada.

Antes fallaba de dos formas:
  · NO detectaba: alargadas («puuuuta», «mierdaaa»), partidas por la transcripción («hi jue puta»), variantes («hijoeputa», «putamadre»)
    y frases («hijo de la gran puta»).
  · detectaba lo que NO es grosería: «hp» (vida del juego), «dick» (nombre), «perra»/«zorra» (animales; además «perra» y «pera» se vuelven iguales al colapsar la rr), «cono» (la figura),
    porque al quitar acentos la «ñ» de «coño» se volvía «n».
Aquí se normaliza sin perder la ñ, se colapsan letras repetidas, se prueban uniones de 2-3 palabras y frases, y las palabras
dudosas solo se tapan en modo estricto.
"""
import re
import unicodedata


_LEET = str.maketrans({"@": "a", "$": "s", "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "!": "i", "+": "t", "¡": "i"})


def _norm(w):
    w = str(w).lower()
    if sum(ch.isalpha() for ch in w) >= 2:          # «f4ck», «sh1t», «put@» (solo si hay letras: los números sueltos no se tocan)
        w = w.translate(_LEET)
    w = w.replace("ñ", "\x01")
    w = unicodedata.normalize("NFKD", w)
    w = "".join(ch for ch in w if not unicodedata.combining(ch))
    w = w.replace("\x01", "ñ")
    w = re.sub(r"[^a-zñ0-9]", "", w)
    return re.sub(r"(.)\1+", r"\1", w)          # «puuuta» -> «puta», «mierdaaa» -> «mierda»


# Todo está ya con letras repetidas colapsadas (gilipollas -> gilipolas).
_STRONG = re.compile(r"^(" + "|".join([
    r"hij?[oua]?[eo]?put[ao]s?", r"j[uo]?e?put[ao]s?", r"hijuep\w*", r"hpta", r"hdp",
    r"put[ao]s?", r"putit[ao]s?", r"putamadres?", r"putear\w*", r"puteada?s?", r"putaz[oa]s?",
    r"gonore[ao]s?", r"malparid[oa]s?", r"malnacid[oa]s?",
    r"maric[ao]s?", r"maricon(es)?",
    r"mierd(a|as|ero|era|eros|oso|osa)",
    r"caraj[oa]s?", r"coño", r"coños",
    r"jod(er|ido|ida|idos|idas|e|iendo|ete)",
    r"verg(a|as|azo|azos)", r"pendej[oa]s?", r"pendejad[ao]s?", r"cabron(es|a|as)?",
    r"ching(ad[oa]s?|ar|a|an|as|ue|ues|o|on|ona|ones)", r"culer[oa]s?", r"culiad[oa]s?", r"culiao",
    r"mamaguev[oa]s?", r"guevon(es|a|as)?", r"huevon(es|a|as)?", r"hueon(es|a|as)?", r"weon(es|a|as)?",
    r"cojud[oa]s?", r"cag(ar|ada|ado|adas|ados|ue|o|on|ones|aste|astes|a)", r"culos?",
    r"pu[ñn]et[ao]s?", r"gilipolas", r"pelotud[oa]s?", r"concha(tumadre|etumadre|tumare)",
    r"fuck\w*", r"shit(s|ty|head|heads|face|bag|hole|show|storm|ter|ting)?", r"bitch\w*", r"asshole", r"cunt", r"motherfucker\w*", r"nigg\w+",
]) + r")$")

# Dudosas: solo se tapan en modo estricto
_STRICT = re.compile(r"^(idiot[ao]s?|imbecil(es)?|estupid[oa]s?|pinche|marran[oa]|tarad[oa]s?|mamon(es|a)?|baboso|baboa)$")

# Palabras que la transcripción suele partir en trozos: solo estas se pegan para revisarlas
_JOINABLE = re.compile(r"^(hij?[oua]?[eo]?put[ao]s?|j[uo]?e?put[ao]s?|putamadres?|malparid[oa]s?|gonore[ao]s?|mamaguev[oa]s?|conchatumadre)$")


# v4.14 · diccionario propio: palabras que SIEMPRE se tapan y palabras que NUNCA se tapan (se guarda en data/censura_dic.json)
_CUSTOM, _ALLOWED = set(), set()


def _load_base():
    """v4.19 · base grande de groserías (español e inglés) en modulos/groserias.txt. Solo las muy claras; las dudosas siguen en modo estricto."""
    import os
    try:
        ws = []
        for fn in ("groserias.txt", "groserias_mundo.txt"):          # v4.24: la segunda trae otros idiomas y variantes de internet
            try:
                with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn), encoding="utf-8") as f:
                    ws += [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
            except Exception:
                pass
    except Exception:
        return set()
    dudosas = {"hell", "damn", "dammit", "damnit", "goddamn", "goddamnit", "goddamned", "crap", "craps", "crappy", "jerk", "jerks", "creep", "stupid", "dumb",
               "idiot", "idiots", "moron", "morons", "fart", "farts", "sack", "nuts", "balls", "sob", "mf", "wtf", "stfu", "hoe", "hoes", "tramp", "git", "sod",
               "naco", "nacos", "nacas", "gringo", "negro", "simp", "incel", "cracker", "honky", "pene", "vagina", "tetas", "teta", "boobs", "boob", "tit", "tits",
               "pito", "pitos", "huevos", "concha", "coger", "cogida", "cogido", "cogiendo", "cojer", "chupar", "paja", "pajas", "ass", "asses", "arse", "knob",
               "pinche", "pinches", "perra", "perras", "zorro", "zorra", "zorras", "cerdo", "cerda", "retrasado", "retrasada", "tarado", "tarada", "forro", "forra",
               "jota", "dick", "dicks", "coon", "coons", "xxx", "porn", "porno", "tranny", "trannies", "numpty", "plonker", "berk", "scum", "scumbag", "cum", "cums", "anal", "anus",
               "nipple", "nipples", "milf", "hentai", "rape", "raped", "raping", "rapist", "violar", "violacion", "violación", "violador", "violada", "masturbar",
               "masturbarse", "masturbacion", "orgasmo", "eyacular", "corrida", "correrse", "pornografia", "gonorrea"}
    out = set()
    for w in ws:
        n = _norm(w)
        if n and n not in dudosas and _norm(w) not in {_norm(d) for d in dudosas}:
            out.add(n)
    return out


_BASE = _load_base()
_CUSTOM = set(_BASE)          # activa la base desde el arranque (set_custom la une con tus palabras)
_RAW = {re.sub(r"[^a-zñ]", "", unicodedata.normalize("NFKD", b.lower()).replace("̃", "")) for b in _BASE}


def set_custom(words=None, allowed=None):
    global _CUSTOM, _ALLOWED
    _CUSTOM = _BASE | {x for x in (_norm(w) for w in (words or [])) if x}
    _ALLOWED = {x for x in (_norm(w) for w in (allowed or [])) if x}
    _index()


def check(text, strict=False):
    """Caja de prueba: devuelve [(palabra, tapada?)] para una frase."""
    return [(w, is_profane(w, strict)) for w in str(text).split()]


_BYLEN = {}
# palabras normales que quedan a una letra de una grosería: nunca se tapan por parecido
_SAFE = {"cojin", "cojines", "cabrito", "cabritos", "cabrita", "cabritas", "pajaro", "pajaros", "huevera", "pelotera", "pelotero", "pendiente", "pendientes",
         "culebra", "culebras", "cuello", "cuellos", "marinero", "mariposa", "mariposas", "computadora", "diputado", "diputados"}


def _index():
    global _BYLEN
    _BYLEN = {}
    for b in _CUSTOM:
        if len(b) >= 7:
            _BYLEN.setdefault(len(b), []).append(b)


def _lev1(a, b):
    """¿están a una sola letra de diferencia (cambiada, puesta o quitada)?"""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(x != y for x, y in zip(a, b)) == 1
    if la > lb:
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def _starred(w):
    """«f***», «p*ta», «m1erda»: se compara letra por letra con la lista, cada * vale una letra."""
    t = str(w).lower().strip(".,;:!?¡¿\"'()[]")
    if "*" not in t or len(t) < 3 or sum(ch.isalpha() for ch in t) < 1:
        return False
    pat = re.compile("^" + "".join("[a-zñáéíóúü]" if ch == "*" else re.escape(ch) for ch in t) + "$")
    for b in _RAW:
        if len(b) == len(t) and pat.match(b):
            return True
    return False


def is_profane(w, strict=False):
    n = _norm(w)
    if not n:
        return False
    if n in _ALLOWED:
        return False
    if n in _CUSTOM:
        return True
    if _STRONG.match(n) or (strict and _STRICT.match(n)):
        return True
    if "*" in str(w) and _starred(w):
        return True
    if len(n) >= 7 and n not in _SAFE:     # una letra mal escrita o mal oída por la transcripción («cabrón» -> «cabron», «pendeho»)
        for b in _BYLEN.get(len(n), []) + _BYLEN.get(len(n) - 1, []) + _BYLEN.get(len(n) + 1, []):
            if b[0] == n[0] and _lev1(n, b):
                return True
    return False


_index()


def ranges(words, dur, strict=False, pad_a=0.08, pad_b=0.18):
    """Rangos (inicio, fin) en segundos de lo que hay que tapar. Une los que quedan pegados."""
    toks = []
    for w in words or []:
        try:
            toks.append((float(w["start"]), float(w["end"]), _norm(w.get("word", "")), str(w.get("word", ""))))
        except Exception:
            continue
    out, k, n = [], 0, len(toks)
    while k < n:
        hit = 0
        a, b, c, raw = toks[k]
        # «hijo de (la gran) puta»
        if c in ("hijo", "hija", "hijos", "hijas") and k + 2 < n + 0 and toks[k + 1][2] == "de":
            for j in range(k + 2, min(k + 5, n)):
                if toks[j][2].startswith("put") or _STRONG.match(toks[j][2] or "-"):
                    hit = j - k + 1
                    break
        # palabra partida en 2 o 3 trozos: «hi jue puta», «puta madre»
        if not hit:
            for m in (3, 2):
                if k + m <= n:
                    joined = "".join(t[2] for t in toks[k:k + m])
                    if joined and len(joined) <= 16 and _JOINABLE.match(joined):
                        hit = m
                        break
        if not hit and c in _ALLOWED:
            k += 1
            continue
        if not hit and is_profane(raw, strict):
            hit = 1
        if hit:
            x, y = max(0.0, toks[k][0] - pad_a), min(float(dur), toks[k + hit - 1][1] + pad_b)
            if y > x:
                if out and x <= out[-1][1] + 0.12:      # pegadas: un solo tapón
                    out[-1] = (out[-1][0], max(out[-1][1], y))
                else:
                    out.append((x, y))
            k += hit
        else:
            k += 1
    return out[:120]


def censor_text(t, strict=False):
    return " ".join((x[0] + "*" * max(2, len(x) - 1)) if is_profane(x, strict) else x for x in str(t).split())


TITULO = "Censura mejorada"


def register(api):      # el motor exige register(api); este módulo solo aporta funciones (clip.py las importa)
    return None
