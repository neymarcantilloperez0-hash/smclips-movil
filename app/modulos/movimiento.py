# -*- coding: utf-8 -*-
TITULO = "Movimiento y golpes"
"""Efectos de cámara y golpes visuales con rango de tiempo («desde–hasta»). Todo va dentro del mismo render."""


def register(api):
    api.group("motion", "Movimiento y golpes", "💥", order=20)
    N, en, gate = api.fnum, api.en, api.gate
    R = lambda k, label, lo, hi, d, step=0.01: {"k": k, "label": label, "min": lo, "max": hi, "def": d, "step": step}

    def zoom_chain(zexpr, ctx):
        """Acerca con scale(eval=frame)+crop manteniendo el tamaño de salida. zexpr = expresión del zoom (>=1) en función de t."""
        W, H = ctx["W"], ctx["H"]
        return [f"scale=w='trunc(iw*({zexpr})/2)*2':h='trunc(ih*({zexpr})/2)*2':eval=frame:flags=bilinear",
                f"crop={W}:{H}:'(in_w-{W})/2':'(in_h-{H})/2'"]

    # --- golpe de zoom: salta a un zoom y vuelve suave
    def punch(p, a, b, ctx):
        d = max(0.15, p["dur"])
        z = f"1+{N(p['amt'])}*max(0,1-(t-{N(a,2)})/{N(d,2)})*gte(t,{N(a,2)})*lte(t,{N(b,2)})" if not ctx.get("preview") else f"1+{N(p['amt'])}"
        return zoom_chain(z, ctx)
    api.effect("punch", "motion", "Golpe de zoom", "🔎", "Salta un zoom y vuelve: ideal en el remate del chiste o el susto.",
               [R("amt", "Fuerza", 0.04, 0.4, 0.18), R("dur", "Duración (s)", 0.15, 1.5, 0.45)], vf=punch, default_t=(0, 1))

    def pulse(p, a, b, ctx):
        z = f"1+{N(p['amt'])}*{gate(a,b,ctx)}*(0.5+0.5*sin(2*PI*{N(p['hz'],2)}*t))"
        return zoom_chain(z, ctx)
    api.effect("pulse", "motion", "Latido de zoom", "💓", "Zoom que late al ritmo.", [R("amt", "Fuerza", 0.02, 0.2, 0.07), R("hz", "Latidos/seg", 0.5, 4, 2, 0.5)],
               vf=pulse)

    def slowzoom(p, a, b, ctx):
        L = max(0.5, b - a)
        z = f"1+{N(p['amt'])}*clip((t-{N(a,2)})/{N(L,2)},0,1)" if not ctx.get("preview") else f"1+{N(p['amt'])}"
        if p.get("dir") == "out":
            z = f"1+{N(p['amt'])}*(1-clip((t-{N(a,2)})/{N(L,2)},0,1))" if not ctx.get("preview") else f"1+{N(p['amt'])}"
        return zoom_chain(z, ctx)
    api.effect("slowzoom", "motion", "Zoom lento (acercar)", "🎥", "Se acerca (o se aleja) poco a poco durante el rango.",
               [R("amt", "Cuánto", 0.05, 0.6, 0.2), {"k": "dir", "label": "Dirección", "type": "select", "def": "in",
                                                      "options": [{"v": "in", "l": "Acercar"}, {"v": "out", "l": "Alejar"}]}], vf=slowzoom)

    def shake(p, a, b, ctx):
        W, H = ctx["W"], ctx["H"]
        pad = max(2, int(W * p["amt"] * 0.5))
        g = gate(a, b, ctx)
        f = N(p["hz"], 1)
        return [f"scale={W + 2*pad}:{H + 2*pad}",
                f"crop={W}:{H}:'{pad}+{g}*{pad}*sin(2*PI*{f}*t)':'{pad}+{g}*{pad}*cos(2*PI*{f}*1.3*t)'"]
    api.effect("shake", "motion", "Temblor", "📳", "La cámara tiembla (explosiones, sustos, golpes).",
               [R("amt", "Fuerza", 0.01, 0.08, 0.03), R("hz", "Velocidad", 4, 30, 14, 1)], vf=shake, default_t=(0, 1.2))

    def wobble(p, a, b, ctx):
        W, H = ctx["W"], ctx["H"]
        g = gate(a, b, ctx)
        return [f"scale={int(W*1.18)//2*2}:{int(H*1.18)//2*2}",
                f"rotate=a='{g}*{N(p['amt'])}*sin(2*PI*{N(p['hz'],1)}*t)':ow=iw:oh=ih:c=black",
                f"crop={W}:{H}"]
    api.effect("wobble", "motion", "Balanceo", "🌀", "La imagen se mece de lado a lado (mareo / borracho).",
               [R("amt", "Ángulo", 0.02, 0.2, 0.06), R("hz", "Velocidad", 0.5, 6, 1.5, 0.5)], vf=wobble)

    def rgb(p, a, b, ctx):
        k = int(p["amt"])
        return [f"rgbashift=rh={k}:bh={-k}:rv={k//2}:bv={-(k//2)}{en(a, b, ctx)}"]
    api.effect("rgbsplit", "motion", "Aberración de color", "🔴", "Separa rojo y azul (golpe / impacto).",
               [R("amt", "Separación (px)", 2, 40, 12, 1)], vf=rgb, default_t=(0, 0.6))

    def glitch(p, a, b, ctx):
        k = int(p["amt"])
        flick = "" if ctx.get("preview") else f"*lt(mod(t,0.28),0.1)"
        on = f"{gate(a,b,ctx)}{flick}"
        return [f"rgbashift=rh={k}:bh={-k}:gv={k//2}:enable='{on}'", f"noise=alls=38:allf=t:enable='{on}'"]
    api.effect("glitch", "motion", "Glitch", "📺", "Parpadeos digitales con ruido y color partido.",
               [R("amt", "Fuerza", 4, 40, 16, 1)], vf=glitch, default_t=(0, 1))

    def blur(p, a, b, ctx):
        return [f"gblur=sigma={N(p['amt'],1)}{en(a, b, ctx)}"]
    api.effect("blur", "motion", "Desenfoque", "🌫️", "Desenfoca el rango (transición suave o censura leve).",
               [R("amt", "Fuerza", 2, 40, 14, 1)], vf=blur, default_t=(0, 0.8))

    def flash(p, a, b, ctx):
        d = max(0.05, p["dur"])
        return [f"eq=brightness={N(p['amt'])}:enable='between(t,{N(a,2)},{N(a+d,2)})'"] if not ctx.get("preview") else [f"eq=brightness={N(p['amt'])}"]
    api.effect("flash", "motion", "Destello", "⚡", "Un fogonazo blanco en el instante elegido.",
               [R("amt", "Brillo", 0.2, 1.0, 0.6), R("dur", "Duración (s)", 0.05, 0.6, 0.12)], vf=flash, default_t=(0, 0.2))

    def strobe(p, a, b, ctx):
        per = max(0.08, p["per"])
        on = f"{gate(a,b,ctx)}*lt(mod(t,{N(per,2)}),{N(per*0.4,2)})"
        return [f"eq=brightness={N(p['amt'])}:enable='{on}'"]
    api.effect("strobe", "motion", "Estroboscopio", "🚨", "Luces parpadeando.", [R("amt", "Brillo", 0.1, 0.8, 0.35), R("per", "Ciclo (s)", 0.1, 1, 0.25)],
               vf=strobe)

    def invert(p, a, b, ctx):
        return [f"negate{en(a, b, ctx, '=')}"]
    api.effect("invert", "motion", "Colores invertidos", "🙃", "Negativo del rango (susto / glitch).", [], vf=invert, default_t=(0, 0.4))

    def ghost(p, a, b, ctx):
        return [f"lagfun=decay={N(p['amt'])}"]
    api.effect("ghost", "motion", "Estela", "👤", "Deja una estela de los cuadros anteriores (todo el clip).",
               [R("amt", "Persistencia", 0.5, 0.95, 0.8)], vf=ghost, timed=False)

    def pixel(p, a, b, ctx):
        k = max(2, int(p["amt"]))
        W, H = ctx["W"], ctx["H"]
        # bajar y volver a subir al tamaño EXACTO del video (con k grande, iw*k no coincidía y quedaba 360x630)
        return [f"scale=max(2\\,trunc({W}/{k}/2)*2):max(2\\,trunc({H}/{k}/2)*2):flags=neighbor", f"scale={W}:{H}:flags=neighbor"]
    api.effect("pixelate", "motion", "Pixelado (todo el clip)", "🟦", "Mosaico en todo el video.", [R("amt", "Tamaño", 2, 30, 8, 1)],
               vf=pixel, timed=False, layer=40)
