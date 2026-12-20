# -*- coding: utf-8 -*-
TITULO = "Extras Pro (entradas, glow, lente)"
"""Más efectos de edición: entrada con zoom (pop), zoom de salida, brillo suave (glow), ojo de pez, HDR, estela, congelado de color y paquetes nuevos."""


def register(api):
    N, en, gate = api.fnum, api.en, api.gate
    R = lambda k, label, lo, hi, d, step=0.01: {"k": k, "label": label, "min": lo, "max": hi, "def": d, "step": step}
    api.group("trans", "Transiciones", "🔀", order=35)
    api.group("color", "Color y look", "🎨", order=10)
    api.group("motion", "Movimiento y golpes", "💥", order=20)

    def zoomc(z, ctx):
        W, H = ctx["W"], ctx["H"]
        return [f"scale=w='trunc(iw*({z})/2)*2':h='trunc(ih*({z})/2)*2':eval=frame:flags=bilinear", f"crop={W}:{H}"]

    def pop(p, a, b, ctx):
        return zoomc(f"1+{N(p['amt'])}*pow(max(0,1-t/{N(max(0.1, p['dur']), 2)}),2)", ctx)
    api.effect("pop_in", "trans", "Pop de entrada", "🎯", "Arranca con un zoom rápido que se asienta (muy TikTok).",
               [R("amt", "Fuerza", 0.05, 0.6, 0.25), R("dur", "Dura (s)", 0.15, 1.5, 0.45)], vf=pop, timed=False, layer=20)

    def zout(p, a, b, ctx):
        d = max(0.1, p["dur"])
        return zoomc(f"1+{N(p['amt'])}*pow(max(0,(t-{N(max(0.0, ctx['dur'] - d), 2)})/{N(d, 2)}),2)", ctx)
    api.effect("zoom_out_end", "trans", "Zoom de salida", "🚪", "Al final se acerca y corta: deja con ganas de más.",
               [R("amt", "Fuerza", 0.05, 0.6, 0.2), R("dur", "Dura (s)", 0.15, 1.5, 0.5)], vf=zout, timed=False, layer=20)

    def flash_in(p, a, b, ctx):
        return [f"eq=brightness={N(p['amt'])}:enable='lt(t,{N(p['dur'], 2)})'"]
    api.effect("flash_in", "trans", "Flash de entrada", "💫", "Destello blanco al empezar para enganchar la vista.",
               [R("amt", "Intensidad", 0.1, 1.0, 0.7), R("dur", "Dura (s)", 0.05, 0.5, 0.14)], vf=flash_in, timed=False, layer=60)

    def glow_g(p, a, b, ctx):
        return ("{i}split[ga{k}][gb{k}];[gb{k}]gblur=sigma=" + N(p["rad"], 1) + "[gc{k}];[ga{k}][gc{k}]blend=all_mode=screen:all_opacity=" +
                N(p["amt"], 2) + "{o}")
    api.effect("glow", "color", "Brillo suave (glow)", "✨", "Halo luminoso tipo sueño / bloom.",
               [R("amt", "Fuerza", 0.1, 1.0, 0.45), R("rad", "Radio", 4, 40, 18, 1)], graph=glow_g, timed=False, layer=25)

    def fish(p, a, b, ctx):
        return [f"lenscorrection=k1={N(p['amt'])}:k2={N(p['amt'])}"]
    api.effect("fisheye", "motion", "Ojo de pez", "🐟", "Deforma el centro como un lente gran angular.",
               [R("amt", "Curvatura", -0.5, 0.5, 0.25)], vf=fish, timed=False, layer=35)

    def hdr(p, a, b, ctx):
        f = p["amt"]
        return [f"curves=all='0/0 0.25/{N(0.25 - 0.06 * f, 3)} 0.75/{N(0.75 + 0.06 * f, 3)} 1/1'", f"eq=saturation={N(1 + 0.25 * f, 2)}",
                f"unsharp=5:5:{N(0.6 + 0.8 * f, 2)}:5:5:0"]
    api.effect("hdr", "color", "Look HDR", "🔆", "Más contraste local, detalle y color.", [R("amt", "Fuerza", 0.1, 1.0, 0.6)], vf=hdr, timed=False, layer=15)

    def trail(p, a, b, ctx):
        return [f"tmix=frames={int(p['n'])}"]
    api.effect("trail", "motion", "Estela de movimiento", "👻", "Deja una estela fantasma tras lo que se mueve.",
               [R("n", "Cuadros mezclados", 2, 8, 3, 1)], vf=trail, timed=False, layer=36)

    def warm(p, a, b, ctx):
        t = p["amt"]
        return [f"colorbalance=rs={N(0.12 * t, 3)}:gs={N(0.03 * t, 3)}:bs={N(-0.14 * t, 3)}:rm={N(0.08 * t, 3)}:bm={N(-0.10 * t, 3)}:rh={N(0.06 * t, 3)}:bh={N(-0.08 * t, 3)}"]
    api.effect("temp", "color", "Temperatura (frío ↔ cálido)", "🌡️", "Tira la imagen a tonos cálidos (dorado) o fríos (azul).",
               [R("amt", "Frío ← → Cálido", -1.0, 1.0, 0.4)], vf=warm, timed=False, layer=12)

    def vib(p, a, b, ctx):
        return [f"vibrance=intensity={N(min(2.0, p['amt']), 2)}"]
    api.effect("vibrance", "color", "Colores vibrantes", "🍭", "Sube los colores apagados sin quemar los fuertes.",
               [R("amt", "Fuerza", 0.1, 2.0, 0.8)], vf=vib, timed=False, layer=14)

    def tilt(p, a, b, ctx):
        return [f"hue=h={int(p['deg'])}"]
    api.effect("hueshift", "color", "Cambio de tono (hue)", "🌈", "Gira todos los colores de la imagen.", [R("deg", "Grados", -180, 180, 40, 1)], vf=tilt, timed=False, layer=16)

    P = api.preset

    def fx(id, t0=0, t1=-1, **p):
        return {"id": id, "t0": t0, "t1": t1, "p": p}
    P("tiktok_pop", "TikTok pop", "🎯", "Pop de entrada, colores vibrantes y salida con zoom.", [fx("pop_in"), fx("vibrance", amt=0.9), fx("zoom_out_end")], cap="pop_blanco")
    P("sueno", "Sueño suave", "🌙", "Glow, tonos cálidos y flash de entrada suave.", [fx("glow", amt=0.5, rad=24), fx("temp", amt=0.5), fx("flash_in", amt=0.3, dur=0.2)])
    P("epico", "Épico HDR", "🔥", "HDR, glow suave y zoom lento que sube la tensión.", [fx("hdr", amt=0.8), fx("glow", amt=0.3), fx("slowzoom", 0, -1, amt=0.12), fx("vignette")], cap="mrbeast")
