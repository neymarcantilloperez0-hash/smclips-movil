# -*- coding: utf-8 -*-
TITULO = "Paquetes de un toque"
"""Combos listos: eliges uno y se agregan varios efectos de golpe (luego los puedes ajustar o quitar uno por uno)."""


def register(api):
    P = api.preset

    def fx(id, t0=0, t1=-1, **p):
        return {"id": id, "t0": t0, "t1": t1, "p": p}

    P("mejora", "Mejora con un toque", "✨", "Más color, nitidez y voz clara. Seguro para cualquier clip.",
      [fx("autoenhance"), fx("clarity")])
    P("viral", "Viral TikTok", "🔥", "Color explosivo, nitidez y golpe de zoom al inicio.",
      [fx("neon_pop"), fx("sharp"), fx("punch", 0, 1, amt=0.16, dur=0.4)])
    P("cine", "Cine", "🎬", "Look de película: teal y naranja, viñeta, grano y zoom lento.",
      [fx("cine_teal"), fx("vignette"), fx("grain", amt=10), fx("slowzoom", 0, -1, amt=0.12), fx("fade_in")])
    P("remate", "Remate cómico", "😂", "Golpe de zoom al inicio y colores vivos para remates de chiste.",
      [fx("punch", 0, 1, amt=0.22, dur=0.5), fx("neon_pop")])
