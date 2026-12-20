# -*- coding: utf-8 -*-
TITULO = "Color y look"
"""Filtros de color y acabado (todos son filtros de FFmpeg baratos: no frenan el render en el celular)."""


def register(api):
    api.group("color", "Color y look", "🎨", order=10)
    A = lambda lo, hi, d, label="Intensidad", k="amt", step=0.05: {"k": k, "label": label, "min": lo, "max": hi, "def": d, "step": step}
    N = api.fnum

    def eq(c=1.0, s=1.0, b=0.0):
        return f"eq=contrast={N(c)}:saturation={N(s)}:brightness={N(b)}"

    def lerp(a, b, t):
        return a + (b - a) * t

    # --- looks (se aplican a todo el clip; «Intensidad» mezcla entre el original y el look)
    api.effect("cine_teal", "color", "Cine teal y naranja", "🎬", "Sombras azules, luces cálidas: look de película.",
               [A(0.2, 1.5, 1.0)], timed=False, layer=10,
               vf=lambda p, a, b, c: [f"colorbalance=rs={N(-0.12*p['amt'])}:gs={N(-0.02*p['amt'])}:bs={N(0.12*p['amt'])}:"
                                      f"rh={N(0.12*p['amt'])}:gh={N(0.02*p['amt'])}:bh={N(-0.12*p['amt'])}",
                                      eq(lerp(1, 1.1, p['amt']), lerp(1, 1.15, p['amt']))])
    api.effect("noir", "color", "Blanco y negro", "🖤", "Blanco y negro con contraste.", [A(0.8, 1.6, 1.3, "Contraste")],
               timed=False, layer=10, vf=lambda p, a, b, c: ["hue=s=0", eq(p['amt'], 1, -0.02)])
    api.effect("sepia", "color", "Sepia", "🟤", "Tono antiguo marrón.", [], timed=False, layer=10,
               vf=lambda p, a, b, c: ["colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131"])
    api.effect("vhs", "color", "VHS", "📼", "Cinta vieja: ruido, colores corridos.", [A(0.3, 1.5, 1.0)], timed=False, layer=10,
               vf=lambda p, a, b, c: [f"noise=alls={int(12*p['amt'])}:allf=t", f"chromashift=crh={int(3*p['amt'])}:cbh={int(-3*p['amt'])}",
                                      eq(1.05, 1.25)])
    api.effect("retro80", "color", "Retro 80s", "🌆", "Magenta y cian de los 80.", [A(0.3, 1.5, 1.0)], timed=False, layer=10,
               vf=lambda p, a, b, c: [f"colorbalance=rs={N(0.1*p['amt'])}:gs={N(-0.05*p['amt'])}:bs={N(0.15*p['amt'])}:"
                                      f"rm={N(0.05*p['amt'])}:bm={N(0.1*p['amt'])}", eq(1.05, 1.3)])
    api.effect("neon_pop", "color", "Color explosivo", "🌈", "Saturación y nitidez fuertes, estilo TikTok.", [A(0.8, 2.0, 1.5, "Saturación")],
               timed=False, layer=10, vf=lambda p, a, b, c: [eq(1.12, p['amt']), "unsharp=5:5:0.7:5:5:0"])
    api.effect("pastel", "color", "Pastel suave", "🍑", "Colores suaves y claros.", [], timed=False, layer=10,
               vf=lambda p, a, b, c: [eq(0.92, 0.75, 0.06)])
    api.effect("cyber", "color", "Cyberpunk", "🟣", "Violetas y cian intensos.", [A(0.3, 1.5, 1.0)], timed=False, layer=10,
               vf=lambda p, a, b, c: [f"colorbalance=rs={N(0.15*p['amt'])}:gs={N(-0.1*p['amt'])}:bs={N(0.2*p['amt'])}:"
                                      f"rh={N(-0.1*p['amt'])}:bh={N(0.15*p['amt'])}", eq(1.2, 1.4)])
    api.effect("night", "color", "Noche", "🌙", "Oscuro y azulado.", [], timed=False, layer=10,
               vf=lambda p, a, b, c: [eq(1.15, 0.8, -0.08), "colorbalance=bs=0.12:bm=0.08"])
    api.effect("sunny", "color", "Día soleado", "☀️", "Cálido y brillante.", [], timed=False, layer=10,
               vf=lambda p, a, b, c: ["colorbalance=rs=0.06:rm=0.05:bs=-0.05", eq(1.0, 1.2, 0.04)])
    api.effect("bleach", "color", "Desaturado duro", "🪖", "Estilo guerra / documental.", [], timed=False, layer=10,
               vf=lambda p, a, b, c: [eq(1.3, 0.55)])
    api.effect("horror", "color", "Terror", "👻", "Verdoso, oscuro y con contraste.", [A(0.3, 1.5, 1.0)], timed=False, layer=10,
               vf=lambda p, a, b, c: [f"colorbalance=gs={N(0.06*p['amt'])}:gm={N(0.05*p['amt'])}:rs={N(-0.05*p['amt'])}",
                                      eq(1.2, 0.6, -0.05), "vignette=angle=0.7"])

    # --- acabado
    api.effect("sharp", "color", "Nitidez", "🔍", "Más definición.", [A(0.2, 2.0, 0.9, "Fuerza")], timed=False, layer=15,
               vf=lambda p, a, b, c: [f"unsharp=5:5:{N(p['amt'])}:5:5:0"])
    api.effect("denoise", "color", "Quitar ruido", "🧽", "Limpia la imagen granulada (un poco más lento).",
               [A(1, 6, 3, "Fuerza", step=1)], timed=False, layer=12,
               vf=lambda p, a, b, c: [f"hqdn3d={int(p['amt'])}:{int(p['amt'])}:{int(p['amt']*2)}:{int(p['amt']*2)}"])
    api.effect("grain", "color", "Grano de película", "🎞️", "Ruido fino tipo cine.", [A(4, 40, 14, "Cantidad", step=1)], timed=False, layer=45,
               vf=lambda p, a, b, c: [f"noise=alls={int(p['amt'])}:allf=t+u"])
    api.effect("vignette", "color", "Viñeta", "⚫", "Bordes oscuros que enfocan al centro.", [A(0.3, 1.2, 0.7, "Tamaño")],
               timed=False, layer=44, vf=lambda p, a, b, c: [f"vignette=angle={N(p['amt'])}"])
    api.effect("autoenhance", "color", "Mejora automática", "✨", "Un toque de contraste, color y nitidez.", [],
               timed=False, layer=11, vf=lambda p, a, b, c: [eq(1.08, 1.18, 0.0), "unsharp=3:3:0.6:3:3:0"])
    api.effect("brighten", "color", "Brillo / contraste", "💡", "Ajuste manual.",
               [A(-0.3, 0.3, 0.05, "Brillo", "br", 0.01), A(0.6, 1.6, 1.05, "Contraste", "co", 0.01), A(0.0, 2.0, 1.1, "Saturación", "sa", 0.05)],
               timed=False, layer=11, vf=lambda p, a, b, c: [eq(p['co'], p['sa'], p['br'])])
