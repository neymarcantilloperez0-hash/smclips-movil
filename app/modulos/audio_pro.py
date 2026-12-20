# -*- coding: utf-8 -*-
TITULO = "Audio Pro"
"""Efectos de sonido y voz con filtros de FFmpeg (se aplican antes de normalizar el volumen)."""


def register(api):
    api.group("audio", "Audio y voz", "🔊", order=40)
    N, en = api.fnum, api.en
    R = lambda k, label, lo, hi, d, step=0.05: {"k": k, "label": label, "min": lo, "max": hi, "def": d, "step": step}

    api.effect("bass", "audio", "Graves potentes", "🥁", "Más cuerpo y golpe en los graves.", [R("amt", "Ganancia (dB)", 2, 14, 8, 1)],
               af=lambda p, a, b, c: [f"bass=g={int(p['amt'])}:f=110:w=0.6"], timed=False)
    api.effect("clarity", "audio", "Voz clara", "🎙️", "Quita graves molestos y realza la voz.", [],
               af=lambda p, a, b, c: ["highpass=f=100", "equalizer=f=3000:t=q:w=1:g=4", "acompressor=threshold=-20dB:ratio=3:attack=5:release=80"], timed=False)
    api.effect("denoise_a", "audio", "Quitar ruido de fondo", "🔇", "Limpia el siseo y el ruido constante.", [R("amt", "Fuerza (dB)", 10, 40, 25, 1)],
               af=lambda p, a, b, c: ["highpass=f=80", f"afftdn=nf=-{int(p['amt'])}"], timed=False)
    api.effect("echo", "audio", "Eco", "🏔️", "Eco de cañón / montaña.", [R("amt", "Fuerza", 0.2, 0.7, 0.4)],
               af=lambda p, a, b, c: [f"aecho=0.8:0.88:{int(180)}|{int(320)}:{N(p['amt'])}|{N(p['amt']*0.6)}"], timed=False)
    api.effect("reverb", "audio", "Sala grande", "🏛️", "Reverberación de sala.", [R("amt", "Fuerza", 0.15, 0.5, 0.3)],
               af=lambda p, a, b, c: [f"aecho=0.8:0.9:40|70|90:{N(p['amt'])}|{N(p['amt']*0.8)}|{N(p['amt']*0.6)}"], timed=False)
    api.effect("pitch_up", "audio", "Voz aguda", "🐿️", "Voz de ardilla (misma duración).", [R("amt", "Subida", 1.1, 1.8, 1.35)],
               af=lambda p, a, b, c: [f"asetrate=44100*{N(p['amt'])}", "aresample=44100", f"atempo={N(1/p['amt'],4)}"], timed=False)
    api.effect("pitch_down", "audio", "Voz grave", "👹", "Voz de monstruo (misma duración).", [R("amt", "Bajada", 0.6, 0.95, 0.75)],
               af=lambda p, a, b, c: [f"asetrate=44100*{N(p['amt'])}", "aresample=44100", f"atempo={N(1/p['amt'],4)}"], timed=False)
    api.effect("robot", "audio", "Robot", "🤖", "Voz metálica.", [],
               af=lambda p, a, b, c: ["tremolo=f=45:d=0.8", "aecho=0.8:0.88:8:0.5"], timed=False)
    api.effect("phone", "audio", "Teléfono / radio", "📻", "Suena como por una bocina chica.", [],
               af=lambda p, a, b, c: ["highpass=f=450", "lowpass=f=3200", "volume=1.5"], timed=False)
    api.effect("underwater", "audio", "Bajo el agua", "🌊", "Sonido apagado y borroso.", [],
               af=lambda p, a, b, c: ["lowpass=f=600", "aecho=0.8:0.8:25:0.5"], timed=False)
    api.effect("doublevoice", "audio", "Voz doble", "👥", "Efecto coro: voz más llena.", [],
               af=lambda p, a, b, c: ["chorus=0.7:0.9:55:0.4:0.25:2"], timed=False)
    api.effect("deess", "audio", "Quitar siseos (s)", "🐍", "Suaviza las «s» muy agudas.", [],
               af=lambda p, a, b, c: ["deesser=i=0.4"], timed=False)
    api.effect("loud", "audio", "Más volumen seguro", "📢", "Sube el volumen sin saturar.", [R("amt", "Subida", 1.1, 2.5, 1.6)],
               af=lambda p, a, b, c: [f"volume={N(p['amt'])}", "alimiter=limit=0.92"], timed=False)
    api.effect("vol_range", "audio", "Volumen en un rango", "🎚️", "Bajar, silenciar o subir el volumen entre dos momentos (0 = silencio).",
               [R("amt", "Volumen (0 = mudo)", 0, 2.5, 0, 0.05)],
               af=lambda p, a, b, c: [f"volume={N(p['amt'])}:enable='between(t,{N(a,2)},{N(b,2)})'"], layer=70, default_t=(0, 1))
    api.effect("pulse_tremolo", "audio", "Tremolo", "〰️", "El volumen vibra rápido.", [R("amt", "Profundidad", 0.2, 0.9, 0.5)],
               af=lambda p, a, b, c: [f"tremolo=f=7:d={N(p['amt'])}"], timed=False)
