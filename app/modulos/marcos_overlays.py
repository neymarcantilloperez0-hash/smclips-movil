# -*- coding: utf-8 -*-
TITULO = "Marcos, capas y transiciones"
"""Barras de cine, marcos, indicadores y transiciones de entrada/salida (filtros simples: no frenan el render)."""


def register(api):
    api.group("overlay", "Marcos y capas", "🖼️", order=30)
    api.group("trans", "Transiciones", "🔀", order=35)
    N, en, gate, ct = api.fnum, api.en, api.gate, api.clean_text
    R = lambda k, label, lo, hi, d, step=0.01: {"k": k, "label": label, "min": lo, "max": hi, "def": d, "step": step}
    COL = lambda k, label, d: {"k": k, "label": label, "type": "color", "def": d}

    def font_opt(ctx):
        f = ctx.get("font") or ""
        return f"fontfile='{f}'" if f else ""

    # ---------- marcos y capas
    def bars(p, a, b, ctx):
        h = N(p["amt"])
        return [f"drawbox=x=0:y=0:w=iw:h=ih*{h}:color=black@1:t=fill{en(a,b,ctx)}",
                f"drawbox=x=0:y=ih*(1-{h}):w=iw:h=ih*{h}:color=black@1:t=fill{en(a,b,ctx)}"]
    api.effect("bars", "overlay", "Barras de cine", "🎞️", "Franjas negras arriba y abajo.", [R("amt", "Alto de la franja", 0.03, 0.2, 0.08)],
               vf=bars, layer=40, timed=False)

    def frame(p, a, b, ctx):
        th = max(4, int(ctx["W"] * p["amt"]))
        pulse = "" if ctx.get("preview") else f"*(0.6+0.4*sin(2*PI*2*t))"
        col = p["color"]
        return [f"drawbox=x=0:y=0:w=iw:h=ih:color=0x{col}@0.9:t={th}{en(a,b,ctx)}"]
    api.effect("frame", "overlay", "Marco de color", "🟩", "Borde de color alrededor del video (neón).",
               [R("amt", "Grosor", 0.005, 0.04, 0.015, 0.001), COL("color", "Color", "19d3c5")], vf=frame, layer=42)

    def scan(p, a, b, ctx):
        return [f"drawgrid=w=iw:h={max(3, int(p['amt']))}:t=1:c=black@0.28{en(a,b,ctx)}"]
    api.effect("scanlines", "overlay", "Líneas de TV", "📟", "Rayitas horizontales de monitor viejo.", [R("amt", "Separación (px)", 3, 12, 4, 1)],
               vf=scan, layer=43)

    def rec(p, a, b, ctx):
        f = font_opt(ctx)
        if not f:
            return [f"drawbox=x=iw*0.06:y=ih*0.05:w=iw*0.035:h=iw*0.035:color=red@0.95:t=fill:enable='lt(mod(t,1),0.6)'"]
        fs = max(18, int(ctx["W"] * 0.05))
        return [f"drawbox=x=iw*0.06:y=ih*0.05:w={fs//2}:h={fs//2}:color=red@0.95:t=fill:enable='lt(mod(t,1),0.6)'",
                f"drawtext={f}:text='REC':fontcolor=white:fontsize={fs}:x=w*0.06+{fs}:y=h*0.05-{fs//10}:borderw=3:bordercolor=black"]
    api.effect("rec", "overlay", "Indicador REC", "🔴", "Punto rojo parpadeando como una cámara grabando.", [], vf=rec, timed=False, layer=48)

    def stamp(p, a, b, ctx):
        f = font_opt(ctx)
        if not f:
            return []
        fs = max(18, int(ctx["W"] * 0.045))
        return [f"drawtext={f}:text='PLAY  %{{pts\\:hms}}':fontcolor=white:fontsize={fs}:x=w*0.06:y=h*0.93:borderw=3:bordercolor=black"]
    api.effect("timestamp", "overlay", "Cronómetro VHS", "⏱️", "PLAY + tiempo corriendo abajo (estilo cámara vieja).", [], vf=stamp, timed=False, layer=48)

    def tag(p, a, b, ctx):
        f = font_opt(ctx)
        t = ct(p["text"], 30) or "@usuario"
        if not f:
            return []
        fs = max(20, int(ctx["W"] * p["size"]))
        ypos = {"top": "h*0.04", "mid": "(h-text_h)/2", "bottom": "h*0.90"}.get(p["pos"], "h*0.90")
        return [f"drawtext={f}:text='{t}':fontcolor=0x{p['color']}:fontsize={fs}:x=(w-text_w)/2:y={ypos}:borderw=4:bordercolor=black@0.9{en(a,b,ctx)}"]
    api.effect("tag", "overlay", "Texto rápido", "🏷️", "Una etiqueta (@usuario, aviso, canal) en el rango elegido.",
               [{"k": "text", "label": "Texto", "type": "text", "def": "@usuario", "max": 30},
                R("size", "Tamaño", 0.03, 0.1, 0.05), COL("color", "Color", "ffffff"),
                {"k": "pos", "label": "Posición", "type": "select", "def": "bottom",
                 "options": [{"v": "top", "l": "Arriba"}, {"v": "mid", "l": "Centro"}, {"v": "bottom", "l": "Abajo"}]}],
               vf=tag, layer=49)

    def countdown(p, a, b, ctx):
        f = font_opt(ctx)
        if not f:
            return []
        fs = int(ctx["W"] * 0.32)
        out = []
        for k, num in enumerate(("3", "2", "1")):
            t0 = a + k * 0.7
            out.append(f"drawtext={f}:text='{num}':fontcolor=white:fontsize={fs}:x=(w-text_w)/2:y=(h-text_h)/2:borderw=10:bordercolor=black"
                       f":enable='between(t,{N(t0,2)},{N(t0+0.66,2)})'" if not ctx.get("preview") else
                       f"drawtext={f}:text='{num}':fontcolor=white:fontsize={fs}:x=(w-text_w)/2:y=(h-text_h)/2:borderw=10:bordercolor=black"
                       if k == 0 else "")
        return out
    api.effect("countdown", "overlay", "Cuenta 3-2-1", "⏳", "Números gigantes 3, 2, 1 desde el punto elegido (gancho).", [], vf=countdown, timed=True,
               default_t=(0, 2.1), layer=49)

    # ---------- transiciones
    def fade_in(p, a, b, ctx):
        return [f"fade=t=in:st={N(a,2)}:d={N(p['dur'],2)}:color={'white' if p['color']=='white' else 'black'}"]
    def fade_out(p, a, b, ctx):
        return [f"fade=t=out:st={N(max(0, ctx['dur'] - p['dur']),2)}:d={N(p['dur'],2)}:color={'white' if p['color']=='white' else 'black'}"]
    COLSEL = {"k": "color", "label": "Color", "type": "select", "def": "black",
              "options": [{"v": "black", "l": "Negro"}, {"v": "white", "l": "Blanco"}]}
    api.effect("fade_in", "trans", "Entrada con fundido", "🌅", "El clip aparece desde negro o blanco.", [R("dur", "Duración (s)", 0.2, 2, 0.6), COLSEL],
               vf=fade_in, timed=False, layer=60)
    api.effect("fade_out", "trans", "Salida con fundido", "🌇", "El clip termina hacia negro o blanco.", [R("dur", "Duración (s)", 0.2, 2, 0.6), COLSEL],
               vf=fade_out, timed=False, layer=60)

    def whip(p, a, b, ctx):
        # «barrido»: zoom + desenfoque + destello cortos al inicio
        W, H = ctx["W"], ctx["H"]
        d = max(0.1, p["dur"])
        z = f"1+0.25*max(0,1-t/{N(d,2)})"
        return [f"scale=w='trunc(iw*({z})/2)*2':h='trunc(ih*({z})/2)*2':eval=frame:flags=bilinear",
                f"crop={W}:{H}:'(in_w-{W})/2':'(in_h-{H})/2'",
                f"gblur=sigma=12:enable='lt(t,{N(d,2)})'", f"eq=brightness=0.3:enable='lt(t,{N(d*0.4,2)})'"]
    api.effect("whip_in", "trans", "Entrada con latigazo", "💨", "Entra con zoom, desenfoque y destello (muy de TikTok).", [R("dur", "Duración (s)", 0.15, 1, 0.4)],
               vf=whip, timed=False, layer=61)

    def glitch_open(p, a, b, ctx):
        d = max(0.1, p["dur"])
        w = f"lt(t,{N(d,2)})*lt(mod(t,0.12),0.06)" if not ctx.get("preview") else "1"
        return [f"rgbashift=rh=14:bh=-14:enable='{w}'", f"noise=alls=45:allf=t:enable='{w}'"]
    api.effect("glitch_in", "trans", "Entrada glitch", "👾", "Los primeros instantes salen con glitch.", [R("dur", "Duración (s)", 0.2, 1.5, 0.5)],
               vf=glitch_open, timed=False, layer=61)

