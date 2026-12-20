"""v4.7 · Miniaturas: frases cortas y naturales + 3 variantes listas (1080x1920) con contraste automático.

La «IA» está en dos cosas: (1) elegir el mejor cuadro del clip y (2) escribir las frases (si hay clave de IA en Ajustes).
Las imágenes se COMPONEN con Pillow a partir de un cuadro real del clip: no son imágenes generadas desde cero.
"""
import colorsys
import re

W, H = 1080, 1920

# frases que suenan a anuncio: se descartan aunque la IA las proponga
BANNED = re.compile(r"no (lo )?(puedo|puedes|podr[aá]s?) creer|impresionante|incre[ií]ble|[eé]pico|locura|brutal|insano|"
                    r"nadie esperaba|mira lo que pas[oó]|ver[aá]s lo que|te dejar[aá]|[!¡]{2,}", re.I)

STOP = set("""a al algo ante con contra de del desde el ella ellos en entre era eres es esa ese eso esta este esto fue ha han hay la las le les lo
los me mi muy no nos o para pero por que se si sin su sus te tu un una uno y ya yo mas más como cuando donde porque pues ese esa son ser
vamos va ve vi voy hace hizo""".split())

LOCAL = {
    "fail": ["Así no era", "Se le fue todo", "Y ahora qué", "Eso dolió", "Lo vio tarde"],
    "risas": ["Se rió solo", "No paraba de reír", "Eso no estaba en el guion", "Qué fue eso", "Se le escapó"],
    "epico": ["Lo logró", "Justo a tiempo", "Una sola bala", "Sin fallar", "Lo tenía todo en contra"],
    "susto": ["Ni lo vio venir", "Se quedó helado", "Qué susto", "Lo escuchó atrás", "Casi no la cuenta"],
    "debate": ["¿Quién tiene razón?", "Se armó la discusión", "Nadie cedió", "Dijo lo que pensaba", "Sin filtro"],
    "raro": ["Eso es raro", "¿Viste eso?", "No tiene explicación", "Qué pasó ahí", "Algo no cuadra"],
    "polemica": ["Dijo lo que pensaba", "Sin filtro", "Se armó la discusión", "No se calló", "Y respondió"],
}
GENERIC = ["¿Viste eso?", "Mira esto", "Pasó otra vez", "Y ahora qué", "Esperen"]


def clean_phrases(items, n=6):
    out, seen = [], set()
    for t in items or []:
        t = re.sub(r"\s+", " ", str(t or "")).strip().strip("\"'«»“”")
        t = re.sub(r"[!¡]+", "", t).strip()
        words = t.split()
        if not (1 <= len(words) <= 6) or len(t) > 38 or BANNED.search(t):
            continue
        k = t.lower()
        if k in seen:
            continue
        seen.add(k)
        out.append(t)
        if len(out) >= n:
            break
    return out


def phrases_local(title, cat, n=6):
    """Sin IA: mezcla frases del tipo de clip con un recorte del propio título (siempre sobre lo que pasa en ese clip)."""
    out = []
    words = [w for w in re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9']+", title or "")]
    cut = [w for w in words if w.lower() not in STOP]
    if len(cut) >= 2:
        out.append(" ".join(cut[:4]))
    if len(words) >= 3:
        out.append(" ".join(words[:4]) + "…")
    out += LOCAL.get((cat or "").lower(), []) + GENERIC
    return clean_phrases(out, n)


def ai_prompt():
    return ("Eres editor de miniaturas de clips de streams para TikTok y YouTube Shorts, en español latino. Escribe 6 frases MUY cortas "
            "(2 a 5 palabras) para poner sobre la miniatura. Deben sonar como las diría una persona normal, nada de tono de anuncio ni de "
            "clickbait exagerado. Prohibido: «no puedes creer», «impresionante», «increíble», «épico», «locura», «brutal», varios "
            "signos de exclamación. Basa cada frase en lo que PASA en el clip (usa lo que se dice, el juego o la jugada concreta). "
            "Varía el tipo: una pregunta, una reacción, un dato concreto, algo con una cifra, el nombre de la jugada. "
            "Responde SOLO un array JSON de 6 strings.")


# ------------------------------------------------------------------ imagen
def _font(path, size):
    from PIL import ImageFont
    try:
        if path:
            return ImageFont.truetype(path, size)
    except Exception:
        pass
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


def accent_from(img):
    """Color de acento que CONTRASTA con el cuadro: se calcula el tono dominante y se elige, de una paleta brillante
    (amarillo, naranja, lima, cian, rosa), el más lejano a ese tono. Así la palabra clave nunca se confunde con el fondo."""
    import math
    dom = None
    try:
        sm = img.convert("RGB").resize((96, 170))
        sx = sy = 0.0
        n = 0
        for r, g, b in sm.getdata():
            h, s_, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s_ > 0.35 and v > 0.25:
                sx += math.cos(h * 6.2832) * s_
                sy += math.sin(h * 6.2832) * s_
                n += 1
        if n > 300:
            dom = (math.atan2(sy, sx) / 6.2832) % 1.0
    except Exception:
        dom = None
    pal = [(0.14, (255, 214, 0)), (0.07, (255, 120, 20)), (0.30, (150, 255, 40)), (0.50, (0, 230, 255)), (0.90, (255, 60, 160))]
    if dom is None:
        return pal[0][1]
    dist = lambda a_, b_: min(abs(a_ - b_), 1 - abs(a_ - b_))
    if dist(pal[0][0], dom) >= 0.18:          # el amarillo es lo más legible: se usa siempre que no se parezca al fondo
        return pal[0][1]
    return max(pal, key=lambda c: dist(c[0], dom))[1]


def luminance(img, box):
    from PIL import ImageStat
    x0, y0, x1, y1 = [int(v) for v in box]
    c = img.convert("L").crop((max(0, x0), max(0, y0), min(img.width, x1), min(img.height, y1)))
    return ImageStat.Stat(c).mean[0] if c.width and c.height else 128.0


def _cover(img, w=W, h=H):
    r = max(w / img.width, h / img.height)
    im = img.resize((max(w, int(img.width * r + .5)), max(h, int(img.height * r + .5))))
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def _key_index(words):
    cand = [(len(re.sub(r"\W", "", w)), -i, i) for i, w in enumerate(words) if len(re.sub(r"\W", "", w)) >= 4 and w.lower().strip("¿?¡!.,") not in STOP]
    return max(cand)[2] if cand else (len(words) - 1 if words else -1)


def _wrap(text, font, maxw, draw, stroke=0):
    words, lines, cur = text.split(), [], []
    for w in words:
        t = " ".join(cur + [w])
        if draw.textlength(t, font=font) + stroke * 2 <= maxw or not cur:
            cur.append(w)
        else:
            lines.append(cur)
            cur = [w]
    if cur:
        lines.append(cur)
    return lines


def _fit(text, fpath, draw, maxw, start, maxlines=3, stroke_k=0.0):
    size = start
    while size > 40:
        f = _font(fpath, size)
        lines = _wrap(text, f, maxw, draw, int(size * stroke_k))
        if len(lines) <= maxlines and all(draw.textlength(" ".join(l), font=f) <= maxw for l in lines):
            return f, lines, size
        size -= 6
    f = _font(fpath, 40)
    return f, _wrap(text, f, maxw, draw), 40


def _scrim(img, y0, y1, alpha_max, bottom_heavy=False):
    from PIL import Image
    ov = Image.new("L", (img.width, img.height), 0)
    px = ov.load()
    span = max(1, y1 - y0)
    for y in range(max(0, y0), min(img.height, y1)):
        t = (y - y0) / span
        a = (t if bottom_heavy else (1 - abs(t - .5) * 2)) * alpha_max
        for x in range(0, img.width, 1):
            px[x, y] = int(255 * max(0, min(1, a)))
    black = Image.new("RGB", img.size, (0, 0, 0))
    return Image.composite(black, img, ov)


def _draw_words(draw, x, y, words, font, key, fill, key_fill, stroke, stroke_fill):
    sp = draw.textlength(" ", font=font)
    for i, w in enumerate(words):
        draw.text((x, y), w, font=font, fill=(key_fill if i == key else fill), stroke_width=stroke, stroke_fill=stroke_fill)
        x += draw.textlength(w, font=font) + sp


def _line_w(draw, words, font):
    return sum(draw.textlength(w, font=font) for w in words) + draw.textlength(" ", font=font) * max(0, len(words) - 1)


def variant_a(base, text, fpath, accent):
    """«Grande»: texto blanco con contorno grueso, palabra clave en color, tercio inferior. Se oscurece lo justo para que se lea."""
    from PIL import ImageDraw, ImageEnhance
    img = ImageEnhance.Contrast(ImageEnhance.Color(base).enhance(1.15)).enhance(1.06)
    d = ImageDraw.Draw(img)
    text = text.upper()
    f, lines, size = _fit(text, fpath, d, int(W * .88), 190, 3, 0.1)
    lh = int(size * 1.08)
    top = int(H * .64)
    block = (W * .04, top - 30, W * .96, top + lh * len(lines) + 30)
    lum = luminance(img, block)
    if lum > 95:        # fondo claro bajo el texto: se oscurece más para asegurar contraste
        img = _scrim(img, top - 160, top + lh * len(lines) + 160, min(.62, .22 + (lum - 95) / 260))
        d = ImageDraw.Draw(img)
    words_all = " ".join(" ".join(l) for l in lines).split()
    key_global = _key_index(words_all)
    cnt = 0
    stroke = max(6, int(size * .09))
    for li, ws in enumerate(lines):
        lw = _line_w(d, ws, f)
        key = key_global - cnt if 0 <= key_global - cnt < len(ws) else -1
        _draw_words(d, (W - lw) / 2, top + li * lh, ws, f, key, (255, 255, 255), accent, stroke, (0, 0, 0))
        cnt += len(ws)
    return img


def variant_b(base, text, fpath, accent):
    """«Caja»: el mismo estilo de los títulos del clip (caja blanca, texto negro, palabra clave en rojo), arriba."""
    from PIL import ImageDraw, ImageEnhance
    img = ImageEnhance.Color(base).enhance(1.1)
    d = ImageDraw.Draw(img)
    f, lines, size = _fit(text.upper(), fpath, d, int(W * .80), 120, 3)
    lh = int(size * 1.32)
    y = int(H * .13)
    words_all = " ".join(" ".join(l) for l in lines).split()
    key_global, cnt = _key_index(words_all), 0
    for ws in lines:
        lw = _line_w(d, ws, f)
        pad = int(size * .28)
        x0 = (W - lw) / 2
        d.rounded_rectangle((x0 - pad, y - int(size * .08), x0 + lw + pad, y + int(size * 1.12)), radius=int(size * .28), fill=(255, 255, 255))
        key = key_global - cnt if 0 <= key_global - cnt < len(ws) else -1
        _draw_words(d, x0, y, ws, f, key, (15, 15, 15), (225, 25, 25), 0, None)
        cnt += len(ws)
        y += lh
    return img


def variant_c(base, text, fpath, accent):
    """«Cine»: degradado inferior, viñeta, texto alineado a la izquierda con una barra de acento."""
    from PIL import ImageDraw, ImageEnhance, ImageFilter, Image
    img = ImageEnhance.Contrast(base).enhance(1.12)
    vg = Image.new("L", img.size, 0)
    ImageDraw.Draw(vg).ellipse((-W * .25, -H * .12, W * 1.25, H * 1.12), fill=255)
    vg = vg.filter(ImageFilter.GaussianBlur(220))
    img = Image.composite(img, Image.new("RGB", img.size, (0, 0, 0)), vg.point(lambda v: int(120 + v * .53)))
    img = _scrim(img, int(H * .50), H, .90, bottom_heavy=True)
    d = ImageDraw.Draw(img)
    f, lines, size = _fit(text, fpath, d, int(W * .80), 150, 3)
    lh = int(size * 1.1)
    y = int(H * .90) - lh * len(lines)
    d.rectangle((int(W * .07), y + 6, int(W * .07) + 14, y + lh * len(lines) - 6), fill=accent)
    words_all = " ".join(" ".join(l) for l in lines).split()
    key_global, cnt = _key_index(words_all), 0
    for ws in lines:
        key = key_global - cnt if 0 <= key_global - cnt < len(ws) else -1
        _draw_words(d, int(W * .07) + 40, y, ws, f, key, (255, 255, 255), accent, 0, None)
        cnt += len(ws)
        y += lh
    return img


STYLES = (("grande", variant_a), ("caja", variant_b), ("cine", variant_c))


def render_variants(frames, text, out_dir, stem, fpath=None):
    """frames: lista de rutas (mejor primero). Devuelve [{style, file}] — una variante por estilo, cada una con un cuadro distinto."""
    from PIL import Image
    out = []
    for k, (name, fn) in enumerate(STYLES):
        src = frames[k % len(frames)]
        base = _cover(Image.open(src).convert("RGB"))
        img = fn(base, text, fpath, accent_from(base))
        fn_name = f"{stem}_{name}.jpg"
        img.save(str(out_dir / fn_name), quality=92, optimize=True)
        out.append({"style": name, "file": fn_name})
    return out


def register(api):
    return None
