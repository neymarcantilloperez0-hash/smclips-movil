# -*- coding: utf-8 -*-
TITULO = "Velocidad y zonas"
"""Cámara lenta, acelerar, congelar, rebobinar, boomerang, tapar zonas y espejo. Usan una pasada extra de FFmpeg
(solo si eliges alguno), por eso en el celular tardan un poco más que los demás efectos."""


def register(api):
    api.group("speed", "Velocidad y tiempo", "⏱️", order=25)
    api.group("zone", "Zonas y composición", "🧩", order=28)
    N, en = api.fnum, api.en
    R = lambda k, label, lo, hi, d, step=0.05: {"k": k, "label": label, "min": lo, "max": hi, "def": d, "step": step}

    api.effect("slowmo", "speed", "Cámara lenta", "🐌", "Frena el rango elegido (el audio también baja de tono).",
               [R("speed", "Velocidad", 0.25, 0.9, 0.45)], retime=lambda p, a, b, c: {"speed": p["speed"]}, default_t=(0, 2))
    api.effect("fastfwd", "speed", "Acelerar", "⏩", "Acelera el rango (tiempos muertos, trayectos).",
               [R("speed", "Velocidad", 1.25, 4, 2, 0.25)], retime=lambda p, a, b, c: {"speed": p["speed"]}, default_t=(0, 3))
    api.effect("freeze", "speed", "Congelar cuadro", "🧊", "Pausa la imagen en el instante «desde» (el sonido se corta).",
               [R("dur", "Pausa (s)", 0.3, 3, 1, 0.1)], retime=lambda p, a, b, c: {"freeze": p["dur"]}, default_t=(0, 1))
    api.effect("rewind", "speed", "Rebobinar", "⏪", "El rango se reproduce al revés (máx. 8 s).", [],
               retime=lambda p, a, b, c: {"reverse": True}, default_t=(0, 2))
    api.effect("bounce", "speed", "Boomerang", "🔁", "El rango va y vuelve (máx. 8 s).", [],
               retime=lambda p, a, b, c: {"bounce": True}, default_t=(0, 2))

    # ---- tapar una zona (blur / pixelado / negro): datos del streamer, chat, etc.
    def censor(p, a, b, ctx):
        W, H = ctx["W"], ctx["H"]
        x, y = int(p["x"] * W) // 2 * 2, int(p["y"] * H) // 2 * 2
        w, h = max(16, int(p["w"] * W) // 2 * 2), max(16, int(p["h"] * H) // 2 * 2)
        w, h = min(w, W - x) // 2 * 2, min(h, H - y) // 2 * 2
        if w < 8 or h < 8:
            return "{i}null{o}"
        mode = p.get("mode", "blur")
        if mode == "black":
            eff = "drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill"
        elif mode == "pixel":
            eff = f"scale=max(2\\,iw/18):max(2\\,ih/18):flags=neighbor,scale={w}:{h}:flags=neighbor"
        else:
            eff = f"boxblur={max(2, min(max(6, min(w, h) // 8), min(w, h) // 4 - 1))}:2"
        return (f"{{i}}split[ca{{k}}][cb{{k}}];[cb{{k}}]crop={w}:{h}:{x}:{y},{eff}[cc{{k}}];"
                f"[ca{{k}}][cc{{k}}]overlay={x}:{y}{en(a, b, ctx)}{{o}}")
    api.effect("censor", "zone", "Tapar zona", "🙈", "Difumina, pixela o tapa un rectángulo (datos, chat, cara).",
               [R("x", "Izquierda", 0, 0.95, 0.3, 0.01), R("y", "Arriba", 0, 0.95, 0.4, 0.01),
                R("w", "Ancho", 0.05, 1, 0.4, 0.01), R("h", "Alto", 0.03, 1, 0.12, 0.01),
                {"k": "mode", "label": "Cómo", "type": "select", "def": "blur",
                 "options": [{"v": "blur", "l": "Difuminar"}, {"v": "pixel", "l": "Pixelar"}, {"v": "black", "l": "Tapar en negro"}]}],
               graph=censor, layer=30)

    def mirror(p, a, b, ctx):
        side = p.get("side", "left")
        crop_x = "0" if side == "left" else "iw/2"
        return (f"{{i}}split[ma{{k}}][mb{{k}}];[ma{{k}}]crop=iw/2:ih:{crop_x}:0[ml{{k}}];"
                f"[mb{{k}}]crop=iw/2:ih:{crop_x}:0,hflip[mr{{k}}];"
                + (f"[ml{{k}}][mr{{k}}]hstack{{o}}" if side == "left" else f"[mr{{k}}][ml{{k}}]hstack{{o}}"))
    api.effect("mirror", "zone", "Espejo", "🪞", "Refleja una mitad de la imagen (todo el clip).",
               [{"k": "side", "label": "Mitad que se copia", "type": "select", "def": "left",
                 "options": [{"v": "left", "l": "Izquierda"}, {"v": "right", "l": "Derecha"}]}], graph=mirror, timed=False, layer=31)
