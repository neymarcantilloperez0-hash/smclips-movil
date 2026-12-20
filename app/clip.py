#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SmClips - saca los mejores momentos de un VOD (Kick, Twitch, YouTube...) y los deja
listos para TikTok / Facebook Reels. Flask + FFmpeg + yt-dlp. Pensado para Termux.

Instalar (una sola vez):
    pkg update && pkg install python ffmpeg
    pip install flask yt-dlp
    pkg install python-pillow     (para el título estilo clipero con emojis a color; sin esto sale una versión simple sin emojis)
    (opcional para links de Kick)  pip install "yt-dlp[default,curl-cffi]"

Usar:
    python clip.py          ->  abre http://localhost:5000 en Chrome
    (ya no hace falta termux-wake-lock: el servidor despierta el celular solo mientras trabaja y se apaga solo si no lo usas)
    python clip.py --install-autostart  ->  (una vez) al abrir Termux el servidor arranca solo; --remove-autostart lo quita

Claves opcionales (se pegan en la pestaña Ajustes -> Claves de IA, una por proveedor):
    OpenAI, Gemini, DeepSeek, MiniMax, Kimi, Groq, OpenRouter
    -> en «Qué IA hace cada cosa» eliges cuál elige los clips/títulos (texto), cuál mira las imágenes (visión)
       y cuál transcribe (voz). Basta UNA clave de texto y una de voz para que todo funcione.

=============================================================================
ACTUALIZACIONES (cualquier IA que lea o modifique este archivo DEBE añadir aquí
todo lo nuevo que introduzca; nunca borrar entradas anteriores):
-----------------------------------------------------------------------------
2026-12-05 · MÓVIL v6.2: Clips de hoy con varios VODs (v62.kick_today), finales por streamer (v61 perfiles),
  reencuadre inteligente (v62 scan + capcut.html), VIGILANTE voz/música/silencio (v62.vigilante, enganchado
  antes de dedupe_clips en analyze_job), barra de carga real en pc.html. Detalle en CHANGELOG.md.
2026-10-30
  - v4.5: CLIPS CON SENTIDO + LOGOS POR STREAMER + PANEL NUEVO. (A) modulos/sentido.py (Fase 1): fuse_peaks (une picos <20 s), remate (final 1-2 s tras el pico; en clips elegidos por la IA solo recorta colas >8 s), noise_flags/min_content (alertas, donaciones, sin voz clara, clips vacíos salvo chat >=7), story_score (planteamiento/tensión/desenlace desde el volumen), needs_context («eso», «mira», «¿viste?»), doubtful (la IA revisa solo clips dudosos: classify_with_ai), vote_bias (aprende de ✓/🚫 por categoría, streamer, voz, chat, palabras y duración; data/votes.json), snap_word (ajuste fino: /api/clip_words/<jid>/<n> + /api/clip_snap/<jid>/<n>), reasons_text (razón en `why`). Enganches en analyze_job (justo antes de dedupe_clips y en el bucle de `top`). Ajustes por análisis: fuse_peaks, remate, only_best + best_thr (modo «solo los mejores»), ai_review_doubtful. /api/feedback ahora guarda {jid, i, reason} (botón «Mal clip» con motivo). (B) modulos/look_streamer.py: logos extra por streamer (perfil `logos`, hasta 4, x/y/size/opacity/anim, se suman a los overlays en render_clip vía streamer_logo_overlays; item["no_streamer_logos"] los apaga), look por tipo de clip (item["look"] o perfil `look`: filtro auto/risas/terror/epico, viñeta, nitidez, zoom/flash/temblor en el pico) con LOOK.vf en render_clip, dominant_color(), zona segura SAFE. Endpoints: POST /api/streamers/<slug>/look, POST /api/streamers/<slug>/apply_all. Los overlays de imagen aceptan opacity y anim (none|fade). (C) modulos/manejo.py (Fase 2/3): modo batería Auto/Rápido/Ahorro (/api/power, Termux:API), aviso de espacio antes de exportar (507 + force), etiqueta de resolución por clip (src_res → res en public_export), /api/retry_hd (rehace solo los <720p), papelera de 24 h para clips exportados (/api/trash_exports), /api/zip/<jid>, /api/summary/<jid>, /api/caption/<jid>/<i>?platform=, /api/profanity/<jid>/<i>, /api/covers/<jid>/<n>, /api/tail/<jid>/<i>, metas semanales (/api/goal), cola nocturna (export con night:true), «ya publiqué esto» por red (pub en public_export), duración ideal por red (advice), /api/selftest (prueba los 13 layouts). api_home trae estado del teléfono, cola, meta, «seguir donde quedé» y streamers. (D) static/index.html: menú inferior de 5 espacios (Inicio, Streams, Crear al centro, Clips, Cuenta), panel principal nuevo (#home45), ventana «Logos y look» con logos arrastrables, revisión rápida deslizando, zona segura de TikTok en la vista previa del editor, cola nocturna y tema por hora. Los módulos nuevos tienen register(api) vacío porque motor.py carga todo lo de modulos/.
  - v4.18: VERSIÓN PARA WINDOWS (.exe). clip.py corre igual en PC: IS_WIN, _prio_kw() (prioridad baja con creationflags en vez de preexec_fn), _ffpath() (fontfile de drawtext con «C:»), fuentes de C:\\Windows\\Fonts, gallery_dir() = Videos\\SmClips, enlace duro si no hay symlink, sin apagado por inactividad, actualizar yt-dlp con yt-dlp.exe -U. El .exe lo arma windows/build.bat (lanzador con ventana propia). Ver CHANGELOG.md.
  - v4.17: DRIVE «COMO KICK». Ya no se espera a bajar el original completo: download_low_drive() pide a Drive su versión LIVIANA (≤480p, vía yt-dlp) y con eso analiza, igual que con un VOD de Kick; los clips se cortan del ORIGINAL por rangos HTTP (drive_clip_source + drive_direct: FFmpeg lee solo el tramo con margen, la URL firmada se renueva sola, cae a plan B si no hay rangos). Plan B automático si Drive no tiene versión liviana o falta yt-dlp: se baja el original completo una vez (comportamiento de v4.16) y se trabaja como video local. _drive_open() separa el paso de confirmación de Drive. Hooks: download_low (params drive_id) y download_clip_source. En v4.16 el link se convertía en video local desde el inicio; ahora params url sigue siendo el link y drive_id marca el modo.
  - v4.16: LINKS DE GOOGLE DRIVE. Pegas el link de un directo/VOD que está en Drive (archivo compartido como «Cualquier persona con el vínculo») y SmClips lo analiza y saca clips como con cualquier VOD. api_analyze detecta el link (drive_file_id / DRIVE_RE: /file/d/ID, open?id=, uc?id=, drive.usercontent) y download_drive() baja el archivo COMPLETO una sola vez a source.<ext> (original, sin recompresión; maneja la pantalla de confirmación de archivos grandes, reanuda si se corta, revisa el espacio libre y da mensajes claros si es privado, no existe o Google limitó las descargas); después se trata como video local (params url="", file_name=source.*): análisis y renders salen del original en calidad completa, sin volver a bajar nada por clip. Carpetas de Drive no se admiten. Variable CH_DRIVE_URL solo para pruebas. UI: texto de ayuda bajo el campo de URL.
  - v4.15: DOS DISEÑOS SIN BORDES + EDITOR MÁS RÁPIDO + REVISIÓN QUE LIMPIA. (A) Layouts «solonegro» (modo solo_negro: cámara de borde a borde, fondo NEGRO liso) y «soloblur» (modo solo_blur: cámara de borde a borde, fondo borroso), ambos SIN esquinas redondeadas; el «solo» original (tarjeta redondeada con blur) no cambió. Título arriba y logo/URL abajo funcionan igual (variable is_solo en render_clip). Tocó: LAYOUTS, MODES, pick_clip_layout, apply_profile, ramas «solonegro»/«soloblur» de build(); en index.html: LAY, prevBox, stageTitle, stageBg (clases .negro/.recto de .soloprev), selector «Clips de hoy», novedades. (B) Vista previa del editor: start_preview la arma en 480p/24 fps; fila propia PREVIEW_SEM (ya no espera a un «Guardar clip»); caché de transcripciones por clip (stt_cache_get/put, recorta por ventana) y de decisiones de IA (rc_get/rc_put: diseño inteligente, pantalla doble, reencuadre); warm_clip_cache + POST /api/warm/<jid>/<i> transcribe el clip al abrir el editor. (C) Revisión: discard_clip_files() cancela el render y borra borrador, vista previa y descarga anticipada del clip descartado (conserva lo que ya está en la galería y los datos del clip para poder recuperarlo); /api/render_approved además limpia todos los descartados y devuelve freed_mb.
  - v4.14: OmeTV sin franjas (recorte de interfaz OMETV_CROP), logo de Kick abajo al centro, avisos arriba descartables, botón de música en encabezado/Cuenta, quitada vista automática de tarjetas, diccionario de censura propio (/api/censura). Ver CHANGELOG.md.
  - v4.13: INTRO CLÁSICA DE VUELTA (por defecto) + YOUTUBE EN EL PANEL DE MÚSICA. La intro de antes (logo con su movimiento y barra) vuelve como «clásica»; la 3D y la claqueta quedan como opciones. smmusic.js suma la fuente YouTube (canciones completas) y ayuda para Spotify. Ver CHANGELOG.md.
  - v4.12: INTRO 3D CON EL LOGO DE LA APP + MÚSICA PROPIA. static/smmusic.js (panel de música: tus canciones, lo-fi de la app o Spotify; se pausa sola al reproducir un clip y vuelve al terminar), /api/jukebox y /jukebox/<archivo> (data/jukebox/), intro «logo 3D» (#fx3d) por defecto. Ver CHANGELOG.md.
  - v4.11: REVISIÓN POR DESLIZAMIENTO + FINAL DE MARCA + APRENDE DE TI + CENSURA MEJORADA. static/smreview.js (pantalla completa, modo maratón, portada elegible, tarjetas del inicio, compartir, intro con tus clips); /api/review_queue, /api/swipe, /api/render_approved, /api/insights, /api/cover; append_outro() pega un video final opcional (static/final_extra.mp4) al final de cada clip (ajuste «outro», activo por defecto); modulos/censura.py. Ver CHANGELOG.md.
  - v4.10: STREAMERS VIVOS + INTRO NUEVA + MÚSICA. Fila de streamers con foto real de Kick, toque que abre «Clips de hoy» con el nombre escrito, contador, racha, borde LIVE, último VOD, +, varios, atajos de pantalla y aviso al terminar un directo; intro nueva; música opcional; start_export() ya no renderiza dos clips iguales. Ver CHANGELOG.md.
  - v4.9: DURACIÓN 40 s–5 min + INTERFAZ «CLIPERO». (A) clip.py: MIN_CLIP_S=40 y MAX_CLIP_S=300; enforce_len() alarga/recorta cada clip al final del análisis (descarta los que no llegan, resuelve solapes), deep_candidates y snap_bounds usan esos límites, «Duración típica» sube de 40 a 300 máx. (B) static/smfx.css + smfx.js: intro de claqueta con subtítulo karaoke, fondo clipero (cintas de película, pantallas 9:16, chat fantasma, reacciones, línea de tiempo con corte, marco REC/LIVE, grano y viñeta), medidor de FPS con nivel automático (auto/alto/medio/bajo en el panel «Sistema en línea»), barra de «clip detectado», cuenta regresiva 3-2-1-REC antes de crear clips, modo directo y tarjetas que se reproducen solas. Ver CHANGELOG.md.
  - v4.8: MINIATURA CON IA (frases naturales + 3 variantes con contraste automático desde un cuadro HD limpio) — modulos/miniaturas.py. Ver CHANGELOG.md.
  - v4.7: PROBABLE VIRAL (estimación 0-99 con razón y confianza), RESULTADOS REALES (ranking por streamer/categoría/duración), RECORDATORIO DE VISTAS (2 y 7 días) — modulos/resultados.py. Ver CHANGELOG.md.
  - v4.6: EDITOR ▶ = CLIP REAL (borrador rápido con tu layout/título; no es un export), botón «Publicado» (redes + vistas) y botones con texto. Ver CHANGELOG.md.
  - v4.3.6 (entrada que faltaba en CHANGELOG.md): la plantilla «Tarjeta + Blur» ahora se muestra como «Tarjeta» (ya no hay blur: CARD_BLUR=False); se quitó __pycache__ del paquete.
2026-10-27
  - v4.4: MÁS MEJORAS. (1) Estilo del título al pedir «✨ Elegir título con IA»: titular / gancho corto / pregunta (TITLE_MODES; /api/title acepta {"style"}). (2) Aviso en el editor si no hay clave de IA. (3) multicam_voice_mask(): solo se marca quién habla cuando hay voz (volumen sobre el piso del clip). (4) Botones «Aplicar a todos los clips» para tamaño del título y opciones de multicámara (api_save_clips).
  - v4.4: TÍTULOS = TITULAR, NO CITA. (1) TITLE_RULES/TITLE_SYSTEM/gen_ai_title piden un titular en tercera persona que resuma lo que ocurre (antes pedían «citar o parafrasear» la transcripción y la IA copiaba frases del streamer). (2) looks_like_speech(): detecta títulos que son habla (estamos/vamos/oye/tú/yo, preguntas) o copian 6+ palabras seguidas de la transcripción; gen_ai_title reintenta una vez y si sigue igual falla. (3) transcript_title (sin IA) ya no devuelve frases habladas. (4) api_save_clips guarda title_scale y mc_opts.
  - v4.4: MULTICÁMARA+ (item["mc_opts"] = {bubble: tl|tr|bl|br, order: [arriba, abajo, bolita] con main/girl/spec, speak, sharp, grow}). (1) Bolita en cualquiera de las 4 esquinas. (2) Intercambiar roles: quién va arriba, abajo y en la bolita. (3) Nitidez: hqdn3d + lanczos + unsharp en las cámaras que se estiran más de 1.3×. (4) Quien habla crece un poco (multicam_speakers: movimiento de la cabeza de cada cámara, APROXIMADO porque el audio viene mezclado; arriba/abajo cambian de alto y la bolita crece, con overlay enable=between(t,...)).
  - v4.4: TAMAÑO DEL TÍTULO. Ajuste por clip item["title_scale"] (0.3–1.5, 1 = normal) con botones «− Más chico» / «+ Más grande» y barra en Editar → Título; multiplica el tamaño y el ancho del título al renderizar (clip.py, bloque show_title).
  - v4.4: LAYOUT «MULTICÁMARA» (layout "multicam", modo "multicam"). Para directos con varias cámaras en el mismo cuadro: estilo OmeTV: hombre GRANDE arriba, chica GRANDE abajo (título chico en la unión) y el de rulitos/espectador (ventanita de arriba a la derecha) en una BOLITA chica arriba a la IZQUIERDA sobre la cámara del hombre. Rectángulos: por clip item["mc"], del directo job["multicam"], si no la IA ubica las cámaras (multicam_detect_ai: la más grande = principal, la de arriba a la derecha = espectador) y si no MC_DEFAULT. Geometría en multicam_geom(), filtros en multicam_parts().
  - v4.3.6: CLIPS DE YOUTUBE EN ALTA CALIDAD + TARJETA SIN BLUR. (1) download_clip_source pedía un archivo "combinado" (b[height<=N]); YouTube solo los ofrece en 360p, por eso los clips de directos salían borrosos. Ahora pide mejor video + mejor audio (bv*+ba, tope 1080p en YouTube) y cae al combinado solo si falla. (2) Layout "card": se quitó el fondo borroso; el gameplay ocupa todo el cuadro y la cámara (tarjeta redondeada) va encima, arriba.
  - v4.3.5: SIN EFECTOS + TIKTOK LIVE DE v4.0. SIN_EFECTOS=True en motor.py (no se registra ningún efecto/paquete/estilo Pro) y el panel ✨ Pro ya no se carga en index(). modulos/tiktok_live.py es el de v4.0 (se descartan los cambios v4.2.2/v4.2.3 de ese archivo). Añadido el mensaje de novedades en la app (CHANGELOG de static/index.html).
  - v4.2.3: TIKTOK LIVE: «Esperando a que entre en directo» aunque ya estaba en vivo. Se quitaron palabras demasiado amplias del detector de «no está en vivo» (p. ej. «ended» coincidía con «extended») y el registro ahora muestra el mensaje crudo de yt-dlp mientras espera.
  - v4.2.2: TIKTOK LIVE: GRABACIÓN MÁS ROBUSTA Y CON ERRORES VISIBLES. (1) Antes, si FFmpeg fallaba al abrir el directo, la sesión decía «se corta a los pocos segundos» y culpaba a TikTok sin mostrar la causa. Ahora el registro de la sesión muestra el error real de FFmpeg.
    (2) Dos métodos: A = FFmpeg lee la dirección real con las cabeceras que da yt-dlp; si falla 2 veces seguidas pasa solo al B = yt-dlp descarga con su propia red y FFmpeg graba por tubería. (3) Mensaje final con el último error en vez de un texto genérico. Solo cambia modulos/tiktok_live.py.
2026-10-26
  - v4.2.1: LOGO MÁS PEQUEÑO Y DEBAJO DEL VIDEO. El logo (de Kick o del streamer) ya no se sale ni se corta: ancho 32% (tope 45%, KICK_LOGO_W / KICK_LOGO_MAXW) y queda debajo del video con un huequito (KICK_LOGO_OVERLAP negativo), no montado encima.
  - v4.2: SOLO CÁMARA COMO CAPCUT. (1) El video central de «Solo cámara» es más grande (SOLO_W/H/Y = 98% ancho, 60% alto, a 20% del borde de arriba; antes 94%/48%/26%) y la vista previa del editor ya lo muestra con fondo borroso y esquinas redondeadas. (2) Título arriba y centrado (SOLO_TITLE_C = 12% del alto). (3) Logo centrado justo debajo del video: el de Kick (lista de streamers) o, si no, el logo del streamer (Ajustes → Streamers y logos; tamaño con «logo_size», 0.16 = igual que el de Kick); también se puede poner cualquier imagen como capa. (4) Guía de centrado en el editor: al arrastrar título, textos o logos salen líneas azules al centro y se pegan (imán) cuando quedan centrados.
  - v4.1: ARREGLOS. (1) SFX en el segundo elegido (ajuste sfx_list, Audio → «＋ Poner aquí»), ya no como música en bucle. (2) Sin cámara ubicada, Cámara+Gameplay/círculo usan un solo video (antes se veía duplicado). (3) Panel de texto estilo CapCut: estilos, colores, tamaño, posición y tiempos de un toque. Ver CHANGELOG.md.
  - v4.0: MODO PRO + TIKTOK LIVE EN VIVO + ESTRUCTURA EN MÓDULOS. (1) clip.py se partió: la interfaz sale a static/index.html, los efectos viven en motor.py + modulos/*.py
    (cada archivo es un módulo; si uno falla la app sigue). Comando único: `smclips` (instalar.sh). (2) Panel «✨ Pro» en el editor: paquetes, efectos por rango, subtítulos con estilo, audio Pro.
    Enganches en clip.py: _mods_vf / _mods_af / _mods_post / _mods_caption / _mods_clean (render_clip, api_save_clips, api_export, public_job guarda `mods`). (3) TikTok LIVE nuevo
    (modulos/tiktok_live.py): graba por partes con FFmpeg (copia directa, reconecta, reanuda), cada parte se analiza sola con el flujo normal y los clips salen mientras sigue el directo;
    reemplaza el método de yt-dlp de un solo archivo de v3.15 (que no analizaba hasta el final). Detalle en CHANGELOG.md.
2026-10-25
  - v3.15: GRABACIÓN CONTINUA DE TIKTOK LIVE. Al pegar un LIVE, intenta grabar desde el momento actual hasta que el extractor detecte el fin de la transmisión; luego ejecuta el análisis de mejores momentos. Cerrar la página del navegador no debería detener el trabajo mientras el servidor de SmClips siga activo. Si Android/Termux detiene el proceso o TikTok bloquea la captura, no puede garantizarse la grabación.
2026-10-24
  - v3.12.1: EDITOR NUEVO ÚNICO. (1) Se quitó la ruedita ⚙ y el «Modo CapCut»: el editor estilo CapCut/TikTok es ahora el único (el clásico queda solo como motor
    interno de los paneles). (2) Todas las funciones del editor anterior están en el nuevo: Encuadre/Título/Recortar/Transición (Editar), Sonido, Texto y capas, Efectos,
    Magia (IA), Subtítulos, Superposición, Stickers, Filtros, Fondo y la herramienta nueva «Exportar» (calidad, resolución, fps, guardar plantilla, copiar diseño a otros
    clips, ver el clip creado, 👍/👎 y datos del clip). (3) ARREGLO: las herramientas de abajo (Texto, Efectos, Sonido…) no abrían su panel porque el CSS buscaba `.ccx.sheet` en un elemento que no tenía esa clase; ahora es `#ccx.sheet`/`#ccx.full` (también arregla pantalla completa). (4) ARREGLO del play: la barrita/línea de tiempo no avanzaba porque el navegador ignoraba el salto al momento
    elegido y el video arrancaba en 0; ahora se espera a que el video pueda reproducir, se verifica el salto y, mientras carga, el cursor se queda quieto en vez de irse al inicio.
    La línea de tiempo se mueve con requestAnimationFrame (fluido). Los textos/imágenes solo se ven en su rango de tiempo al reproducir. La pista de sonido muestra la música elegida.
  - v3.12: NUEVO LAYOUT «OmeTV» (layout "ometv", modo "ometv"). El video original trae dos cámaras lado a lado: la de la DERECHA es siempre el streamer y la de la
    IZQUIERDA el visitante. Salida vertical: streamer ARRIBA, visitante ABAJO, título PEQUEÑO en la unión entre los dos y el logo de Kick justo debajo del video
    (no pegado al borde). Constantes: OMETV_SPLIT_X (dónde se parte el video original, 0.50; por clip se puede cambiar con item["ometv_x"]) y OMETV_TOP/OMETV_H
    (posición y alto del bloque de video). Se elige en el modo «OmeTV» o en el diseño del clip. El logo sale para los streamers de tu lista «Logo de Kick».
2026-10-23
  - v3.11: EDITOR ESTILO CAPCUT/TIKTOK + LOGO DE KICK PEGADO AL VIDEO. (1) Nuevo editor con la carcasa de CapCut: vista previa grande, tiempo 00:00/00:00, play, deshacer/rehacer,
    pantalla completa, línea de tiempo con miniaturas y cursor fijo al centro, capas (texto/imagen/panel) movibles, fila «Agregar sonido», barra de herramientas (Editar, Sonido, Texto, Efectos,
    Magia, Subtítulos, Superposición, Stickers, Filtros, Fondo) y flecha roja para guardar. Reusa los paneles del editor clásico (⚙ vuelve al clásico). Funciones nuevas: ccxMount / openEditor (JS).
    (2) El logo blanco de Kick ahora va justo DEBAJO del video (montado 30% sobre su borde inferior) y más grande (42% del ancho): KICK_LOGO_W / KICK_LOGO_OVERLAP / KICK_LOGO_BOTTOM.
  - v3.10.2: IA CON RESPALDO REAL + «🧪 Probar IA». (1) call_ai() y whisper() ya NO se quedan con una IA que falla: si da error
    (sin saldo, modelo inexistente, respuesta vacía…) prueban la siguiente con clave (hasta 3 de texto/visión, 2 de voz). Antes solo
    cambiaban de IA si faltaba la clave. (2) Los modelos que «piensan» (Gemini 2.5, DeepSeek, MiniMax) ahora tienen margen mínimo de
    2500 tokens; antes los títulos (límite 120) podían salir vacíos y caer en el banco de títulos genéricos. (3) Ajustes → Diagnóstico →
    «Probar IA»: prueba cada IA con clave en texto, visión y voz y muestra ✅/❌ con el motivo (/api/ai/test).
  - v3.10.1: TARJETA + BLUR NUEVA y sin movimiento de cámara. (1) Layout "card": la cámara ahora es una tarjeta grande de tamaño fijo
    (CARD_CAM_W/H/Y = 60% del ancho, 29% del alto, a 8.5% del borde de arriba), esquinas más redondeadas (9%), y el gameplay empieza
    casi pegado a ella (53% del alto) con el resto borroso; si hay badge de Kick/canal, se mantiene debajo de la cámara como antes.
    La cámara se recorta centrada para llenar la tarjeta; el editor (recorte de cámara/gameplay) usa las mismas proporciones.
    (2) Se QUITÓ la deriva/movimiento automático de cámara (cam_drift) en todas las plantillas; los zooms manuales siguen.
    (3) Se QUITÓ el proveedor Qwen (Alibaba): texto y visión los hacen los demás proveedores. Claves guardadas de Qwen se ignoran.
  - v3.10: VARIAS IA (multi-proveedor). Claves para OpenAI, Gemini, DeepSeek, MiniMax, Qwen, Kimi, Groq y OpenRouter
    (Ajustes -> Claves de IA). Nueva tarjeta «Qué IA hace cada cosa»: eligen proveedor y modelo para TEXTO (elegir clips, títulos,
    traducción), VISIÓN (cámara, seguir cara, encuadre) y VOZ (transcripción: OpenAI o Groq). call_ai() y whisper() ahora
    enrutan con ai_pick(task); las llamadas existentes no cambian. Proveedores compatibles con formato OpenAI van por
    _call_openai_compat (imágenes como image_url, quita <think>…</think>). Si el proveedor elegido no tiene clave o no tiene
    visión, se usa otro que sí. has_llm()/has_stt() reemplazan a get_key(clave de IA) en las comprobaciones.
    URL de cada proveedor editable (Avanzado) por si cambia la región o el endpoint. Compatible con claves ya guardadas.
2026-10-22
  - v3.9.2: EDITOR SIN ESPERAS. (1) Guardado automático: cualquier cambio en el editor se guarda solo (debounce 700 ms); desaparece «Guardar diseño»
    y queda un solo botón «Guardar clip». (2) DOS FILAS DE RENDER: el clip que editas se crea en EDIT_SEM (prioridad normal, lane "edit") y no espera
    a los clips de fondo (RENDER_SEM, prioridad baja, lane "bulk"); corren a la vez. /api/export acepta {lane:"edit"}. (3) Móvil: la línea de tiempo
    ya no vive dentro de la vista previa fija (al añadir textos/imágenes crecía y tapaba el video); ahora se desliza con las opciones y
    el botón Guardar clip queda fijo abajo.
  - v3.9.1: RECORTE ESTILO ANDROID (mountCrops y «Encuadre pantalla completa»): el recuadro elegido deja el resto oscurecido, tiene
    cuadrícula de tercios, esquinas en L y barritas en los lados (zonas táctiles de 44 px), se mueve arrastrando por dentro y se ajusta
    desde esquinas/lados anclado al lado opuesto. Se toca un recuadro para elegirlo (el otro queda con línea punteada). Mantiene la
    proporción de la ranura para que lo dibujado sea exactamente lo que sale en el clip. «Encuadre» ahora también cambia de tamaño (zoom) desde las 4 esquinas.
  - v3.9: LIMPIEZA Y RENDIMIENTO (celular). Se quitó: publicar/programar en redes (cuentas, cola, calendario), hashtags,
    marca de agua/logo automático, outro/intro y la pestaña Creadores. Los clips terminados se MUEVEN directo a la galería
    (Movies/SmClips, con aviso a Android) y ya no quedan copias en archivos. «Exportar elegidos»: eliges clips con la casilla,
    se exportan y los no elegidos se borran (lo que ya está en la galería no se toca). 1 render a la vez con prioridad baja,
    registro de trabajo acotado, menos consultas periódicas, videos y fotogramas con caché (carga más rápida) y
    KEEP_DAYS=7. Recorte de cámara/gameplay con 8 asideros (esquinas y lados) manteniendo la proporción del montaje.
  - v3.8: PACK SFX REAL (Piero Cesti / Comment SFX): Switch, Data Loading, Reverb Hit, Glitch Transition,
    Gears, Open UI, Success UI, Negative Glitch 1/2/3, Macbook Keyboard. Aparecen en el catálogo de sonidos
    del editor con su nombre para colocarlos, recortarlos y usarlos en transiciones.
  - v3.8: ZOOM MANUAL en el editor: marcador tipo «pantallita» en la vista previa (posición XY + tamaño);
    eliges rango de tiempo (desde–hasta), velocidad de acercamiento y de vuelta a normal. Al terminar el
    rango vuelve al encuadre original. Compatible con movimiento de cámara.
  - v3.8: MOVIMIENTO SUTIL de cámara siempre activo en plantilla Tarjeta + Blur (layout card): deriva leve
    continua para que la pantalla no se vea estática y retenga la atención.
  - v3.8: OUTRO POR STREAMER: si el streamer lo tiene configurado, al final de CADA clip se
    concatena el promo (assets/outro.mp4) tal cual, sin editar.
  - v3.8: MARCA DE AGUA por defecto (assets/wm_default.png, foto circular): pequeña, semi-transparente,
    arriba a la izquierda en todos los clips (se puede desactivar o cambiar en Ajustes).
2026-10-21
  - v3.7.4: en el editor, el título se arrastra con el dedo en la vista previa; las capas también se pueden pellizcar para cambiar tamaño. Colores y resto de la UI sin cambios.
  - v3.7.3: editor móvil con vista previa fija arriba (ves el texto/posición mientras bajas a las opciones); plantilla Tarjeta: cámara redondeada centrada, sin tapar el gameplay; recorte automático de bandas negras en videos tipo TikTok (no en gameplay).
  - v3.7.2: editor móvil: el video queda bloqueado (no captura gestos) y la página se desliza para ver las opciones; solo los títulos/capas añadidos se pueden mover.
  - v3.7.1: arreglo de desplazamiento táctil en móvil; el panel usa scroll vertical propio y el lienzo deja pasar gestos.
  - v3.6: Editor de acabado profesional: nueva pestaña FX con filtros de color y transiciones renderizadas por FFmpeg;
    los ajustes se guardan por clip, se envían al exportador y aparecen en la línea de tiempo. La pista de audio muestra
    la música seleccionada y los bloques de capas conservan su duración editable.
  - v3.5: SIN LÍMITE DE SEGUNDOS (casilla «♾️ Sin límite», activa por defecto): el clip dura lo que necesite y ya no se corta
    a media frase/historia. La IA decide el largo (mínimo 20 s); el final sigue la charla seguida y termina tras la reacción;
    el análisis solapa 2 min entre tramos para no partir un momento en el borde. Tope de seguridad NOLIMIT_MAX = 900 s.
    El editor ya no recorta a 180 s ni los subtítulos del editor se quedan en los primeros 180 s. «Duración» pasa a ser
    solo la duración típica (hasta 600 s).
  - v3.4: MEJOR CALIDAD DE CLIPS (menos relleno, más contexto):
      * Ya NO se rellena hasta el máximo con clips flojos: «Cuántos clips» es un TOPE, no una meta.
        Nuevo ajuste «Rigor» (Flexible / Normal / Estricto) con nota mínima distinta para análisis completo y solo audio.
        Si nada pasa la nota se dejan los 3 mejores marcados como «nota baja».
      * Contexto: la IA debe incluir el planteamiento (6-20 s antes del punto fuerte); si un clip empieza a media
        idea («y entonces…», «eso…») se retrocede por frases seguidas hasta que se entienda solo.
        snap_bounds retrocede por varias frases (antes solo una). Largo mínimo de clip 20 s.
      * Prompts más estrictos y calibrados; la IA puntúa «standalone» (se entiende sin ver lo anterior) y los
        clips que no se entienden sueltos bajan de nota. También bajan saludos, esperas y relleno.
  - v3.3: NUEVA PLANTILLA «Tarjeta + Blur» (layout "card", modo "tarjeta_blur"): fondo = el gameplay
    borroso, gameplay en banda grande al centro, cámara en tarjeta redondeada ARRIBA y debajo de ella
    un badge estilo Kick (logo + /usuario + check verde). El badge sale de «URL del canal» (Ajustes /
    Streamers) o, si está vacío, del link de Kick del VOD. Si no hay Pillow usa texto simple.
    Respeta zoom/recorte por clip (Editar), «Seguir la acción» y «El gameplay se ve…» (recortado/completo).
    El título automático va justo debajo del badge. Función nueva: make_kick_badge_png / kick_badge_text.
2026-04-20
  - v3.0.1: fix crash get(), notificaciones limpias, logo en barra de contexto.
  - v3.0: panel pro, pipeline, riesgo, bandeja, revisión rápida, gestos, flash, watermark pulse.
  - v2.9: etiquetas manuales; emojis de títulos conservados.
  - v2.8: detección donaciones/subathon, actualizar yt-dlp, diagnóstico 1 clic.
  - v2.7: anti-música, debate, safe/hard, watermark drag, plantilla streamer, 60fps, sync.
  - v2.6: captions/hashtags, top N, dedupe, presets, cola, diccionario, watermark, copiar diseño.
  - v2.5: títulos desde vídeo/transcripción; se quitan plantillas NAME/GENERAL_TITLES.
  - v2.4: layout por clip (solo cam vs split), Guardar diseño sin exportar, no redescargar VOD al reanudar.
  - Descarga HLS Kick: fallbacks sin -map de programa (arregla error 0:p:N:v:0 / hls2).
  - CHANGELOG UI v2.3.
  - Pantalla Actualizaciones (CHANGELOG UI): entrada v2.2 con colas paralelas,
    facecam, avisos Termux y editor.
  - Colas paralelas de análisis: subida manual (archivo local) y descarga/VOD
    (link Kick/Twitch/YouTube) ya no se bloquean entre sí. Antes un solo
    ANALYSIS_LOCK obligaba a esperar que terminara uno para empezar el otro.
    Ahora hay UPLOAD_SEM y DOWNLOAD_SEM (1 cada uno) = pueden correr a la vez.
  - Render de clips: RENDER_SEM pasa de 1 a 2 para poder exportar dos clips
    en paralelo cuando el teléfono aguante.
  - Detección de cámara (facecam): más fotogramas, orden IA → bordes → básico,
    validación de tamaño/aspecto más tolerante y reintento en picos de audio.
  - Notificaciones: además del canal web/APK, intenta termux-notification
    (Termux:API) para avisos nativos aunque el navegador esté en segundo plano.
  - Editor: panel de edición ya no se tapa con el video; scroll propio;
    pestaña Diseño muestra layout cámara+gameplay con colocación visual;
    los cambios de layout/crop se guardan al instante en el clip (no hace falta
    “rehacer todos”); solo se re-exporta el clip actual al pulsar Crear/Guardar.
  - Regla permanente: toda feature nueva debe documentarse en ACTUALIZACIONES
    (docstring) Y en el array CHANGELOG de la UI (pestaña Actualizaciones),
    con versión nueva (ej. 2.3) y lista de viñetas en español.
=============================================================================
"""
import base64
import copy
import difflib
import hashlib
import html as _html
import itertools
import json
import math
import os
import random
import re
import shutil
import socket
import statistics
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import unicodedata
import uuid
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

from flask import Flask, Response, abort, jsonify, redirect, request, send_file

try:
    import motor            # motor de módulos (modulos/*.py): efectos, estilos de subtítulos y paquetes
except Exception as _motor_err:   # noqa
    motor = None
    print("[SmClips] motor.py no cargó, sigo sin efectos Pro:", _motor_err, file=sys.stderr)


_VF_OK = {}


def _vf_chain_ok(chain, W, H):
    """Prueba la cadena de filtros en 2 cuadros de juguete. Así un efecto que este FFmpeg no soporte se omite en vez de tumbar el render."""
    key = (",".join(chain), W, H)
    if key not in _VF_OK:
        try:
            r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", f"testsrc2=s={int(W)}x{int(H)}:r=30:d=1",
                                "-vf", ",".join(chain + ["format=yuv420p"]), "-frames:v", "2", "-f", "null", "-"],
                               capture_output=True, text=True, timeout=40)
            _VF_OK[key] = (r.returncode == 0)
        except Exception:
            _VF_OK[key] = True      # si la prueba misma falla, no bloqueamos el efecto
    return _VF_OK[key]


def _mods_vf(item, s, dur, W, H, fps, font):
    try:
        if not motor:
            return []
        chain = motor.video_filters(item, s, dur, W, H, fps, font=font or "")
        if not chain or _vf_chain_ok(chain, W, H):
            return chain
        good = []                       # algo falla: se prueba efecto por efecto y se dejan solo los que sirven
        for it in (motor.sanitize((item or {}).get("mods")).get("fx") or []):
            one = {"mods": {"fx": [it], "cap": ""}}
            c1 = motor.video_filters(one, s, dur, W, H, fps, font=font or "")
            if c1 and not _vf_chain_ok(c1, W, H):
                logx("warn", "mods", f"efecto omitido (este FFmpeg no lo soporta): {it.get('id')}")
                continue
            good.append(it)
        return motor.video_filters({"mods": {"fx": good, "cap": ""}}, s, dur, W, H, fps, font=font or "")
    except Exception as e:
        logx("warn", "mods", f"efectos de video: {e}")
        return []


def _mods_af(item, s, dur):
    try:
        return motor.audio_filters(item, s, dur) if motor else []
    except Exception as e:
        logx("warn", "mods", f"efectos de audio: {e}")
        return []


def _mods_post(job, sub, out, s, n, item):
    try:
        return motor.post_pass(job, sub, out, s, n, item) if motor else out
    except Exception as e:
        if e.__class__.__name__ == "Cancelled":
            raise
        logx("warn", "mods", f"pasada extra: {e}")
        return out


def _mods_clean(m):
    try:
        return motor.sanitize(m) if motor else None
    except Exception:
        return None


def _mods_caption(item, path, cap, W, H, fam, dur, base_fn):
    """Subtítulos con el estilo elegido en el panel Pro; si no hay estilo o falla, usa el de siempre."""
    try:
        sid = ((item or {}).get("mods") or {}).get("cap") or ""
        if motor and sid:
            n = motor.caption_ass(sid, path, cap, W, H, fam, dur)
            if n:
                return n
    except Exception as e:
        logx("warn", "mods", f"estilo de subtítulos: {e}")
    return base_fn(path, cap, W, H, fam, dur)

try:
    from modulos import sentido as SENT          # v4.5 Fase 1: clips con sentido (frases, ruido, historia, aprender de ✓/🚫)
except Exception as _sent_err:   # noqa
    SENT = None
    print("[SmClips] modulos/sentido.py no cargó:", _sent_err, file=sys.stderr)
try:
    from modulos import resultados as RES        # v4.6: resultados reales, nota de probable viral, ranking, recordatorio de vistas
except Exception as _res_err:   # noqa
    RES = None
    print("[SmClips] modulos/resultados.py no cargó:", _res_err, file=sys.stderr)
try:
    from modulos import miniaturas as THU        # v4.7: miniaturas (frases naturales + 3 variantes + contraste automático)
except Exception as _thu_err:   # noqa
    THU = None
    print("[SmClips] modulos/miniaturas.py no cargó:", _thu_err, file=sys.stderr)
try:
    from modulos import manejo as MAN            # v4.5 Fase 2/3: batería, espacio, HD, zip, portadas, metas…
except Exception as _man_err:   # noqa
    MAN = None
    print("[SmClips] modulos/manejo.py no cargó:", _man_err, file=sys.stderr)
try:
    from modulos import look_streamer as LOOK    # v4.5: logos por streamer, look por tipo de clip, efectos del pico
except Exception as _look_err:   # noqa
    LOOK = None
    print("[SmClips] modulos/look_streamer.py no cargó:", _look_err, file=sys.stderr)
try:
    from modulos import censura as CEN           # v4.11: censura de groserías mejorada (alargadas, partidas, sin falsos positivos)
except Exception as _cen_err:   # noqa
    CEN = None
    print("[SmClips] modulos/censura.py no cargó:", _cen_err, file=sys.stderr)

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("CH_DATA") or (BASE / "data"))
JOBS_DIR = DATA / "jobs"
ASSETS_DIR = DATA / "assets"
CONFIG_FILE = DATA / "config.json"
STREAMERS_FILE = DATA / "streamers_config.json"
QUEUE_FILE = DATA / "queue.json"
for _d in (JOBS_DIR, ASSETS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ffmpeg / yt-dlp locales (sin Termux): carpeta bin/ o junto a clip.py
_LOCAL_BINS = [BASE / "bin", BASE] + sorted(BASE.glob("ffmpeg*/bin"))
for _b in _LOCAL_BINS:
    if _b.is_dir():
        os.environ["PATH"] = str(_b) + os.pathsep + os.environ.get("PATH", "")

PORT = int(os.environ.get("PORT", 5000))
MODEL = os.environ.get("AI_MODEL", "")
STEP = 0.5  # segundos por muestra de audio
KEEP_DAYS = 7
NOLIMIT_MAX = 900.0     # tope de seguridad (s) cuando no hay límite de duración
MIN_CLIP_S = 40.0       # v4.9: ningún clip dura menos de 40 s
MAX_CLIP_S = 300.0      # v4.9: ni más de 5 min


def enforce_len(c, total):
    """v4.9: deja el clip entre MIN_CLIP_S y MAX_CLIP_S: alarga con contexto de antes (60 %) y de después (40 %) o recorta
    alrededor del pico. Devuelve False si el VOD es demasiado corto para llegar al mínimo."""
    total = float(total)
    st, en = float(c["start"]), float(c["end"])
    pk = c.get("t_peak")
    pk = float(pk) if pk is not None else (st + en) / 2
    if en - st > MAX_CLIP_S:
        st = max(st, min(pk - MAX_CLIP_S * 0.6, en - MAX_CLIP_S))
        en = st + MAX_CLIP_S
    if en - st < MIN_CLIP_S:
        need = MIN_CLIP_S - (en - st)
        back = min(st, need * 0.6)
        st -= back
        need -= back
        fwd = max(0.0, min(total - en, need))
        en += fwd
        need -= fwd
        if need > 0:
            st = max(0.0, st - need)
    c["start"], c["end"] = round(st, 1), round(min(total, en), 1)
    return (c["end"] - c["start"]) >= MIN_CLIP_S - 0.5

CARD_CAM_W, CARD_CAM_H, CARD_CAM_Y, CARD_BAND_H = 0.60, 0.29, 0.085, 0.53   # plantilla Tarjeta + Blur (fracciones de 1080x1920)
OMETV_SPLIT_X = 0.50     # plantilla OmeTV: en el video original la mitad DERECHA = streamer (va arriba), la IZQUIERDA = visitante (va abajo)
MC_DEFAULT = {   # plantilla MULTICAM: rectángulos por defecto en el video original (fracciones 0-1). Se pueden cambiar por clip (item["mc"]) o del directo (job["multicam"]).
    "main": {"x": 0.02, "y": 0.0, "w": 0.62, "h": 1.0},      # hombre (cámara grande)
    "girl": {"x": 0.837, "y": 0.772, "w": 0.161, "h": 0.208},  # invitada (abajo a la derecha)
    "spec": {"x": 0.754, "y": 0.0, "w": 0.187, "h": 0.344},    # espectador (arriba a la derecha) -> va en bolita
}
MC_MAIN_Y, MC_MAIN_H, MC_ROW_H, MC_GAP = 0.13, 0.44, 0.24, 0.012   # plantilla MULTICAM: posición y alto (fracciones del alto de salida)
OMETV_TOP, OMETV_H = 0.0, 1.0   # v4.14: las dos camaras llenan TODO el cuadro (sin franjas negras)
OMETV_CROP = (0.07, 0.10, 0.0, 0.04)   # v4.14: recorte de la interfaz de OmeTV en el video original (arriba, abajo, izquierda, derecha) como fraccion   # plantilla OmeTV: donde empieza el bloque de video y cuanto mide (fracciones del alto); el logo de Kick va justo debajo
CONTEXT_LEAD = 10.0      # segundos máximos que se retroceden para dar contexto cuando un clip empieza a media idea

# APIs de redes (se pueden cambiar por variables de entorno, sirve para pruebas)
FB_GRAPH = os.environ.get("CH_FB_GRAPH", "https://graph.facebook.com/v25.0")
FB_RUPLOAD = os.environ.get("CH_FB_RUPLOAD", "https://rupload.facebook.com/video-upload/v25.0")
FB_DIALOG = os.environ.get("CH_FB_DIALOG", "https://www.facebook.com/v25.0/dialog/oauth")
TT_BASE = os.environ.get("CH_TT_BASE", "https://open.tiktokapis.com")
TT_AUTH = os.environ.get("CH_TT_AUTH", "https://www.tiktok.com/v2/auth/authorize/")
TT_CHUNK = int(os.environ.get("CH_TT_CHUNK", 64 * 1024 * 1024))  # 5 MB .. 64 MB

JOBS = {}
JOBS_LOCK = threading.RLock()
CFG_LOCK = threading.RLock()

import traceback

LOG_STATS = {"started": time.time(), "ai_calls": 0, "ai_err": 0, "tok_in": 0, "tok_out": 0, "whisper_calls": 0,
             "whisper_err": 0, "whisper_sec": 0.0, "ffmpeg_err": 0, "http_err": 0, "errors": 0}


def logx(level, src, msg):
    """Sin panel de logs: no guarda nada (antes escribía a disco cada línea)."""
    return


class JobLog(list):
    """Lista del registro de un trabajo: cada línea que se agrega también va al panel de logs."""

    def __init__(self, tag="", items=()):
        super().__init__(items)
        self.tag = tag

    def append(self, x):
        super().append(x)
        if len(self) > 250:     # el registro no crece sin límite (memoria y job.json)
            del self[:100]

    def __deepcopy__(self, memo):
        return list(self)




# ---------------------------------------------------------------- configuracion
def load_config():
    try:
        cfg = json.loads(CONFIG_FILE.read_text())
        # Migración única: dejar de guardar cada exportación en la galería automáticamente.
        # La opción seguirá siendo configurable desde los ajustes después de esta migración.
        if isinstance(cfg, dict) and not cfg.get("manual_gallery_choice_migrated"):
            if isinstance(cfg.get("defaults"), dict):
                cfg["defaults"]["save_gallery"] = False
            cfg["manual_gallery_choice_migrated"] = True
            try:
                save_config(cfg)
            except Exception:
                pass
        return cfg
    except Exception:
        return {}


def save_config(cfg):
    with CFG_LOCK:
        tmp = CONFIG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg))
        try:
            os.chmod(tmp, 0o600)
        except Exception:
            pass
        os.replace(tmp, CONFIG_FILE)


def cfg_update(fn):
    with CFG_LOCK:
        cfg = load_config()
        fn(cfg)
        save_config(cfg)
        return cfg


def get_key(name):
    return os.environ.get(name.upper()) or load_config().get(name.lower()) or ""


def account(name):
    return dict((load_config().get("accounts") or {}).get(name) or {})


def set_account(name, data):
    def fn(cfg):
        cfg.setdefault("accounts", {})[name] = data
    cfg_update(fn)


# ---------------------------------------------------------------- utilidades
def hms(sec):
    sec = max(0, int(round(sec)))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def parse_time(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        parts = [float(x) for x in s.replace(",", ".").split(":")]
    except ValueError:
        return None
    t = 0.0
    for p in parts:
        t = t * 60 + p
    return t


def even(n):
    return max(2, int(round(n / 2.0)) * 2)


def clamp(v, lo, hi, default):
    try:
        v = float(v)
        if v != v:
            return default
        return min(max(v, lo), hi)
    except Exception:
        return default


def now():
    return time.time()


FONT_CANDIDATES = [
    os.environ.get("FONT_FILE", ""),
    os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arialbd.ttf"),
    os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "segoeuib.ttf"),
    os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arial.ttf"),
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/system/fonts/Roboto-Bold.ttf", "/system/fonts/Roboto-Regular.ttf",
    "/system/fonts/NotoSans-Bold.ttf", "/system/fonts/DroidSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
_FONT_CACHE = {}


def find_font():
    if "p" in _FONT_CACHE:
        return _FONT_CACHE["p"]
    found = ""
    for p in FONT_CANDIDATES:
        if p and os.path.exists(p):
            found = p
            break
    if not found:
        for d in ("/system/fonts", "/data/data/com.termux/files/usr/share/fonts", os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")):
            if os.path.isdir(d):
                for root, _, files in os.walk(d):
                    for f in files:
                        if f.lower().endswith((".ttf", ".otf")):
                            found = os.path.join(root, f)
                            break
                    if found:
                        break
            if found:
                break
    _FONT_CACHE["p"] = found
    return found


def ttf_family(path):
    """Nombre de familia de una fuente .ttf/.otf (lo necesitan los subtitulos .ass)."""
    try:
        data = Path(path).read_bytes()
        off = 0
        if data[:4] == b"ttcf":
            off = struct.unpack(">I", data[12:16])[0]
        n = struct.unpack(">H", data[off + 4:off + 6])[0]
        for i in range(n):
            rec = data[off + 12 + 16 * i: off + 28 + 16 * i]
            if rec[:4] == b"name":
                o, ln = struct.unpack(">II", rec[8:16])
                tbl = data[o:o + ln]
                count, soff = struct.unpack(">HH", tbl[2:6])
                best = None
                for k in range(count):
                    pid, _eid, _lid, nid, l2, o2 = struct.unpack(">HHHHHH", tbl[6 + 12 * k: 18 + 12 * k])
                    if nid == 1:
                        raw = tbl[soff + o2: soff + o2 + l2]
                        s = raw.decode("utf-16-be" if pid in (0, 3) else "latin-1", "ignore")
                        if s:
                            best = s
                            if pid == 3:
                                break
                return best
    except Exception:
        pass
    return None


def ytdlp_cmd():
    env = os.environ.get("CLIP_YTDLP")
    if env:
        return env.split()
    for _b in (BASE / "bin", BASE):
        for _n in ("yt-dlp.exe", "yt-dlp"):
            _p = _b / _n
            if _p.is_file():
                return [str(_p)] if _n.endswith(".exe") else [sys.executable, str(_p)]
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        return None


def parse_rate(s):
    try:
        a, b = str(s).split("/")
        return float(a) / float(b) if float(b) else 0
    except Exception:
        try:
            return float(s)
        except Exception:
            return 0


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("No pude leer el video: " + r.stderr[-300:])
    j = json.loads(r.stdout)
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        raise RuntimeError("El archivo no tiene video")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    try:
        rot = int(float(v.get("tags", {}).get("rotate", 0)))
    except Exception:
        pass
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    if abs(rot) % 180 == 90:
        w, h = h, w
    a = next((s for s in j["streams"] if s.get("codec_type") == "audio"), None)
    return {"width": w, "height": h, "vcodec": v.get("codec_name"), "has_audio": a is not None,
            "fps": parse_rate(v.get("avg_frame_rate")) or parse_rate(v.get("r_frame_rate")) or 30.0,
            "duration": float(j.get("format", {}).get("duration") or v.get("duration") or 0),
            "size": int(j.get("format", {}).get("size") or 0)}


class Cancelled(Exception):
    pass


def setp(job, pct, stage=None):
    job["progress"] = max(job.get("progress", 0), min(100, int(pct)))
    if stage:
        _same = re.sub(r"[0-9%.]+", "", stage) == re.sub(r"[0-9%.]+", "", str(job.get("_laststage", "")))
        job["stage"] = stage
        job["_laststage"] = stage
        if not _same:
            job["log"].append(stage)


def _low_prio():
    """FFmpeg de render con prioridad baja: la app y el celular siguen fluidos."""
    try:
        os.nice(10)
    except Exception:
        pass


IS_WIN = os.name == "nt"


def _prio_kw(low=True):
    """Argumentos de Popen para prioridad baja. En Windows no existe preexec_fn: se usan creationflags (sin ventana de consola)."""
    if IS_WIN:
        return {"creationflags": 0x08000000 | (0x00004000 if low else 0)}   # CREATE_NO_WINDOW | BELOW_NORMAL
    return {"preexec_fn": _low_prio} if low else {}


def _ffpath(p):
    """Ruta dentro de un filtro de FFmpeg (fontfile=...): barras normales y los dos puntos de «C:» escapados."""
    return str(p).replace("\\", "/").replace(":", "\\:")


def run_ffmpeg(job, args, label, total=None, p0=0, p1=100):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin", "-progress", "pipe:1", "-nostats"] + args
    errpath = job["dir"] / f"err_{label}.log"
    with open(errpath, "w+") as errf:
        proc = subprocess.Popen(cmd, cwd=job["dir"], stdout=subprocess.PIPE, stderr=errf, text=True,
                                **_prio_kw(not (str(label).startswith("hls") or getattr(_LANE, "fast", False))))
        job["proc"] = proc
        for line in proc.stdout:
            if job.get("cancel"):
                proc.terminate()
                break
            if total and (line.startswith("out_time_us=") or line.startswith("out_time_ms=")):
                try:
                    setp(job, p0 + (p1 - p0) * min(1.0, int(line.split("=")[1]) / 1e6 / total))
                except Exception:
                    pass
        proc.wait()
        job["proc"] = None
        if job.get("cancel"):
            raise Cancelled()
        if proc.returncode != 0:
            errf.seek(0)
            _msg = f"FFmpeg ({label}) falló: " + errf.read()[-600:]
            LOG_STATS["ffmpeg_err"] += 1
            logx("error", "ffmpeg", _msg)
            raise RuntimeError(_msg)


def multipart(fields, files):
    boundary = "----ch" + uuid.uuid4().hex
    body = b""
    for k, v in fields:
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, fname, data, ctype in files:
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{fname}"\r\n'
                 f'Content-Type: {ctype}\r\n\r\n').encode() + data + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def http_json(method, url, headers=None, json_body=None, form=None, timeout=60):
    """Llamada HTTP simple -> (status, objeto_json). No lanza error por 4xx/5xx."""
    h = dict(headers or {})
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode()
        h.setdefault("Content-Type", "application/json; charset=UTF-8")
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
        h.setdefault("Content-Type", "application/x-www-form-urlencoded")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    _u, _t0 = urllib.parse.urlparse(url), time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw = r.status, r.read().decode(errors="ignore")
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read().decode(errors="ignore")
    except urllib.error.URLError as e:
        LOG_STATS["http_err"] += 1
        logx("error", "red", f"{method} {_u.netloc}{_u.path}: no conecta · {e.reason}")
        raise RuntimeError(f"No pude conectar con {_u.netloc}: {e.reason}")
    if status >= 400:
        LOG_STATS["http_err"] += 1
    logx("warn" if status >= 400 else "debug", "red", f"{method} {_u.netloc}{_u.path} → {status} ({int((time.time() - _t0) * 1000)} ms)"
         + (f" · {raw[:140]}" if status >= 400 else ""))
    try:
        return status, json.loads(raw) if raw.strip() else {}
    except ValueError:
        return status, {"raw": raw[:300]}


def fmt_when(ts):
    return datetime.fromtimestamp(ts).strftime("%d/%m %H:%M")


# ---------------------------------------------------------------- IA (opcional)
# ---------------------------------------------------------------- varios proveedores de IA
# kind "alt" = API propia; kind "openai" = formato /chat/completions (lo usan casi todos).
# "text" / "vision" / "stt" = modelo recomendado para cada tarea ("" = ese proveedor no sirve para esa tarea).
# Los modelos y URLs se pueden cambiar en Ajustes (los nombres cambian seguido).
AI_PROVIDERS = {
    "gemini": {"name": "Google Gemini", "kind": "openai",
               "url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
               "text": "gemini-3.8-flash", "vision": "gemini-3.8-flash", "stt": "",
               "key_url": "https://aistudio.google.com/apikey"},
    "groq": {"name": "Groq (voz)", "kind": "openai", "url": "https://api.groq.com/openai/v1/chat/completions",
             "text": "", "vision": "",
             "stt": "whisper-large-v3-turbo", "stt_url": "https://api.groq.com/openai/v1/audio/transcriptions",
             "key_url": "https://console.groq.com/keys"},
    "openrouter": {"name": "OpenRouter (una clave, muchos modelos)", "kind": "openai",
                   "url": "https://openrouter.ai/api/v1/chat/completions",
                   "text": "deepseek/deepseek-chat", "vision": "google/gemini-2.5-flash", "stt": "",
                   "key_url": "https://openrouter.ai/keys"},
}


def _raw_key(name):
    return os.environ.get(name.upper()) or load_config().get(name.lower()) or ""


def ai_key(pid):
    return _raw_key(pid + "_key")


def ai_with_keys(task):
    """Proveedores con clave guardada que sirven para la tarea (text / vision / stt)."""
    return [p for p, P in AI_PROVIDERS.items() if P.get(task) and ai_key(p)]


def has_llm():
    return bool(ai_with_keys("text"))


def has_stt():
    return bool(ai_with_keys("stt"))


def ai_providers_public():
    urls = load_config().get("ai_urls") or {}
    return [{"id": p, "name": P["name"], "has": bool(ai_key(p)), "mask": mask(ai_key(p)) if ai_key(p) else "",
             "key_url": P["key_url"], "url": P["url"], "url_custom": urls.get(p, ""),
             "text": P["text"], "vision": P["vision"], "stt": P["stt"]} for p, P in AI_PROVIDERS.items()]


def ai_route_public():
    r = load_config().get("ai_route") or {}
    return {t: {"p": (r.get(t) or {}).get("p", ""), "m": (r.get(t) or {}).get("m", "")} for t in ("text", "vision", "stt")}


def ai_candidates(task):
    """Lista ordenada de (proveedor, modelo, url, clave) que sirven para la tarea y tienen clave:
    primero la elegida en Ajustes, luego OpenAI y las demás."""
    cfg = load_config()
    r = (cfg.get("ai_route") or {}).get(task) or {}
    chosen = r.get("p") or ""
    order = ([chosen] if chosen in AI_PROVIDERS else []) + list(AI_PROVIDERS)
    out, seen = [], set()
    for pid in order:
        if pid in seen:
            continue
        seen.add(pid)
        P = AI_PROVIDERS[pid]
        if not P.get(task) or not ai_key(pid):
            continue
        model = (r.get("m") or "").strip() if pid == chosen and r.get("m") else P[task]
        url = P["stt_url"] if task == "stt" else ((cfg.get("ai_urls") or {}).get(pid) or P["url"])
        out.append((pid, model, url, ai_key(pid)))
    return out


def ai_pick(task):
    """-> la primera opción de ai_candidates(task); si no hay ninguna, explica qué falta."""
    c = ai_candidates(task)
    if c:
        return c[0]
    if task == "vision":
        raise RuntimeError("Ninguna IA con visión: añade una clave de Gemini, OpenAI, Groq u OpenRouter")
    if task == "stt":
        raise RuntimeError("falta una clave de voz (OpenAI o Groq)")
    raise RuntimeError("falta la clave de una IA (Ajustes → Claves de IA)")


_AI_DOWN = {}   # proveedor -> hasta cuándo (time.time()) se deja para el final de la cola


def _ai_mark_down(pid, err, secs=900):
    """Si la IA falla por saldo / modelo inexistente / clave / bloqueo, no se vuelve a probar primero durante unos minutos."""
    m = str(err)
    if re.search(r"\b(401|402|403|404|429)\b|credit|balance|saldo|no longer available|suspended|insufficient", m, re.I):
        _AI_DOWN[pid] = time.time() + secs


def _ai_sort(cands):
    now = time.time()
    good = [c for c in cands if _AI_DOWN.get(c[0], 0) <= now]
    bad = [c for c in cands if _AI_DOWN.get(c[0], 0) > now]
    return good + bad


def call_ai(system, content, max_tokens=3000, timeout=120):
    """Llama a la IA elegida (el nombre se mantiene por compatibilidad). content = texto o lista de bloques.
    Si esa IA falla (error, sin saldo, modelo que no existe…), prueba con la siguiente que tenga clave (hasta 3)."""
    blocks = content if isinstance(content, list) else [{"type": "text", "text": str(content)}]
    task = "vision" if any(isinstance(b, dict) and b.get("type") == "image" for b in blocks) else "text"
    cands = ai_candidates(task)
    if not cands:
        ai_pick(task)           # lanza el error que explica qué falta
    cands = _ai_sort(cands)
    errs = []
    for cand in cands:          # prueba TODAS las IA con clave, no solo las 3 primeras
        try:
            for _try in range(3):           # v6.0: «alta demanda» (503) y similares son pasajeros: reintenta con espera antes de cambiar de IA
                try:
                    return _call_one(cand, system, content, blocks, max_tokens, timeout)
                except Exception as e0:
                    if _try < 2 and re.search(r"\b(500|502|503|504)\b|high demand|overloaded|timed out|temporar", str(e0), re.I):
                        time.sleep(2 + _try * 4)
                        continue
                    raise
        except Exception as e:
            _ai_mark_down(cand[0], e)
            _n, _m = AI_PROVIDERS[cand[0]]["name"], str(e)[:150]
            errs.append(_m if _m.startswith(_n) else f"{_n}: {_m}")
            logx("warn", "ia", f"{cand[0]} falló, pruebo otra IA · {str(e)[:120]}")
    raise RuntimeError(" | ".join(errs)[:450])


def _call_one(cand, system, content, blocks, max_tokens, timeout):
    pid, model, url, key = cand
    if AI_PROVIDERS[pid]["kind"] == "alt":
        return _call_alt(model, url, key, system, content, max_tokens, timeout)
    return _call_openai_compat(pid, model, url, key, system, blocks, max_tokens, timeout)


def _call_alt(model, url, key, system, content, max_tokens, timeout):
    body = json.dumps({"model": model, "max_tokens": max_tokens, "system": system,
                       "messages": [{"role": "user", "content": content}]}).encode()
    req = urllib.request.Request(url, data=body,
                                 headers={"x-api-key": key, "x-api-version": "2023-06-01",
                                          "content-type": "application/json", "User-Agent": "Mozilla/5.0 (Linux; Android 13) SmClips/3.10"})
    t0 = time.time()
    LOG_STATS["ai_calls"] += 1
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        LOG_STATS["ai_err"] += 1
        body = e.read().decode(errors="ignore")[:200]
        logx("error", "ia", f"IA {model}: error {e.code} tras {int((time.time() - t0) * 1000)} ms · {body}")
        raise RuntimeError(f"IA {e.code}: {body}")
    except Exception as e:
        LOG_STATS["ai_err"] += 1
        logx("error", "ia", f"IA {model}: {type(e).__name__}: {str(e)[:160]}")
        raise
    u = data.get("usage") or {}
    LOG_STATS["tok_in"] += int(u.get("input_tokens") or 0)
    LOG_STATS["tok_out"] += int(u.get("output_tokens") or 0)
    logx("debug", "ia", f"IA {model}: {int((time.time() - t0) * 1000)} ms · {u.get('input_tokens', '?')}→{u.get('output_tokens', '?')} tokens")
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")


def _call_openai_compat(pid, model, url, key, system, blocks, max_tokens, timeout, _cap=None):
    """DeepSeek, MiniMax, Kimi, Gemini, Groq, OpenRouter y OpenAI (formato /chat/completions)."""
    name = AI_PROVIDERS[pid]["name"]
    has_img = any(isinstance(b, dict) and b.get("type") == "image" for b in blocks)
    if has_img:
        parts = []
        for b in blocks:
            if b.get("type") == "image":
                src = b.get("source") or {}
                parts.append({"type": "image_url", "image_url": {
                    "url": f"data:{src.get('media_type', 'image/jpeg')};base64,{src.get('data', '')}"}})
            elif b.get("type") == "text":
                parts.append({"type": "text", "text": b.get("text", "")})
        user = parts
    else:
        user = "\n".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if pid == "openai":
        body["max_completion_tokens"] = max_tokens
    else:       # los modelos que «piensan» (Gemini 2.5, DeepSeek, MiniMax…) gastan tokens antes de contestar: margen amplio
        body["max_tokens"] = min(8000, max(2500, max_tokens * 2))
    if _cap:
        body["max_tokens"] = _cap
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (Linux; Android 13) SmClips/3.10"}
    if pid == "openrouter":
        headers["X-Title"] = "SmClips"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    t0 = time.time()
    LOG_STATS["ai_calls"] += 1
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        LOG_STATS["ai_err"] += 1
        eb = e.read().decode(errors="ignore")[:400]
        logx("error", "ia", f"{name} {model}: error {e.code} · {eb[:200]}")
        _m = re.search(r"can only afford (\d+)", eb)      # v6.0: poco saldo (OpenRouter): vuelve a pedir con menos tokens en vez de fallar
        if e.code == 402 and _m and not _cap and int(_m.group(1)) >= 400:
            return _call_openai_compat(pid, model, url, key, system, blocks, max_tokens, timeout, _cap=int(_m.group(1)) - 150)
        raise RuntimeError(f"{name} {e.code}: {eb[:200]}")
    except Exception as e:
        LOG_STATS["ai_err"] += 1
        logx("error", "ia", f"{name} {model}: {type(e).__name__}: {str(e)[:160]}")
        raise
    u = data.get("usage") or {}
    LOG_STATS["tok_in"] += int(u.get("prompt_tokens") or 0)
    LOG_STATS["tok_out"] += int(u.get("completion_tokens") or 0)
    logx("debug", "ia", f"{name} {model}: {int((time.time() - t0) * 1000)} ms")
    try:
        _ch = (data.get("choices") or [{}])[0]
        msg, fin = _ch.get("message") or {}, _ch.get("finish_reason")
    except Exception:
        msg, fin = {}, None
    txt = msg.get("content") or ""
    if isinstance(txt, list):
        txt = "".join(p.get("text", "") for p in txt if isinstance(p, dict))
    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S | re.I)
    if "</think>" in txt:
        txt = txt.split("</think>")[-1]
    if "<think>" in txt:        # el modelo se quedó pensando y se cortó antes de responder
        txt = ""
    if not txt.strip():
        if fin == "length":
            raise RuntimeError(f"{name}: se cortó antes de responder (modelo que piensa mucho): usa otro modelo")
        raise RuntimeError(f"{name}: respuesta vacía ({str(data)[:120]})")
    return txt


def extract_json(text, kind="{"):
    end = "}" if kind == "{" else "]"
    a, b = text.find(kind), text.rfind(end)
    return json.loads(text[a:b + 1])


def img_block(path):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": base64.b64encode(Path(path).read_bytes()).decode()}}


# v4.15 · caché de transcripciones por clip: la vista previa del editor ya no vuelve a mandar el audio a Whisper cada vez
_STT_CACHE = {}          # id del trabajo -> [(a, b, idioma, diccionario, transcripción)]  (a, b = segundos del VOD)
_STT_LOCK = threading.Lock()


def _stt_slice(raw, off, dur):
    if not isinstance(raw, dict):
        return raw
    out = dict(raw)

    def cut(items):
        res = []
        for w in items or []:
            try:
                a0, b0 = float(w.get("start", 0)) - off, float(w.get("end", 0)) - off
            except Exception:
                continue
            if b0 <= 0 or a0 >= dur:
                continue
            res.append(dict(w, start=max(0.0, a0), end=min(dur, b0)))
        return res
    if "words" in raw:
        out["words"] = cut(raw.get("words"))
        out["text"] = " ".join(str(w.get("word", "")).strip() for w in out["words"])
    if "segments" in raw:
        out["segments"] = cut(raw.get("segments"))
    return out


def stt_cache_get(job, start, dur, lang, prompt):
    with _STT_LOCK:
        for a, b, lg, pr, raw in _STT_CACHE.get(job["id"], []):
            if lg == lang and pr == prompt and a <= start + 0.05 and b >= start + dur - 0.05:
                return _stt_slice(raw, start - a, dur)
    return None


def stt_cache_put(job, start, dur, lang, prompt, raw):
    if not isinstance(raw, dict):
        return
    with _STT_LOCK:
        lst = _STT_CACHE.setdefault(job["id"], [])
        lst.append((float(start), float(start) + float(dur), lang, prompt, raw))
        del lst[:-24]


# v4.15 · caché de decisiones costosas (diseño inteligente, pantalla doble, reencuadre con IA): se calculan una vez por clip
_RC = {}


def rc_get(job, kind, start, dur):
    return _RC.get((job["id"], kind, round(float(start), 1), round(float(dur), 1)))


def rc_put(job, kind, start, dur, val):
    if len(_RC) > 400:
        _RC.clear()
    _RC[(job["id"], kind, round(float(start), 1), round(float(dur), 1))] = val


def whisper(audio_path, verbose=False, prompt="", words=True, language=""):
    """Transcribe con la IA de voz elegida (OpenAI o Groq: mismo formato). Si falla, prueba con la otra."""
    cands = ai_candidates("stt")
    if not cands:
        ai_pick("stt")
    cands = _ai_sort(cands)
    errs = []
    for cand in cands:
        try:
            return _whisper_one(cand, audio_path, verbose, prompt, words, language)
        except Exception as e:
            _ai_mark_down(cand[0], e)
            _n, _m = AI_PROVIDERS[cand[0]]["name"], str(e)[:150]
            errs.append(_m if _m.startswith(_n) else f"{_n}: {_m}")
    raise RuntimeError(" | ".join(errs)[:400])


def _whisper_one(cand, audio_path, verbose=False, prompt="", words=True, language=""):
    pid, model, url, key = cand
    name = AI_PROVIDERS[pid]["name"]
    fields = [("model", model), ("response_format", "verbose_json" if verbose else "text")]
    if verbose:
        if words:
            fields.append(("timestamp_granularities[]", "word"))
        fields.append(("timestamp_granularities[]", "segment"))
    lang = (language or "").strip().lower()[:8]
    if lang and lang not in ("auto", ""):
        fields.append(("language", lang))
    if prompt:
        fields.append(("prompt", prompt[:600]))
    body, ctype = multipart(fields, [("file", "a.mp3", Path(audio_path).read_bytes(), "audio/mpeg")])
    req = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {key}", "Content-Type": ctype, "User-Agent": "Mozilla/5.0 (Linux; Android 13) SmClips/3.10"})
    t0 = time.time()
    LOG_STATS["whisper_calls"] += 1
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            raw = r.read().decode()
    except urllib.error.HTTPError as e:
        LOG_STATS["whisper_err"] += 1
        eb = e.read().decode(errors="ignore")[:150]
        logx("error", "ia", f"{name} voz: error {e.code} · {eb}")
        raise RuntimeError(f"{name} {e.code}: {eb}")
    except Exception as e:
        LOG_STATS["whisper_err"] += 1
        logx("error", "ia", f"{name} voz: {type(e).__name__}: {str(e)[:160]}")
        raise
    logx("debug", "ia", f"{name} voz: {int((time.time() - t0) * 1000)} ms")
    return json.loads(raw) if verbose else raw.strip()


def cut_audio(job, src, start, dur, out):
    run_ffmpeg(job, ["-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
                     "-b:a", "48k", out], "aud")


# palabras que delatan el tipo de momento (se usan cuando hay transcripcion)
KEYWORDS = {
    "risas": ["jaja", "jeje", "risa", "me muero", "qué risa", "que risa", "lol", "lmao", "xd", "me meo"],
    "terror": ["ay no", "qué fue eso", "que fue eso", "qué es eso", "miedo", "susto", "grito", "dios mío", "dios mio",
               "no no no", "ayuda", "socorro", "me asusté", "me asuste"],
    "polemica": ["mentira", "mentiroso", "estás loco", "estas loco", "cállate", "callate", "qué te pasa", "que te pasa",
                 "no me jodas", "racista", "trampa", "tramposo", "hacker", "reportar", "pelea", "discusión", "discusion",
                 "funar", "cancelado", "denuncia", "quejarme"],
    "epico": ["increíble", "increible", "qué locura", "que locura", "gg", "vamos", "let's go", "clutch", "no puede ser",
              "ganamos", "victoria", "pentakill", "ace"],
    "fail": ["qué fail", "que fail", "me caí", "me cai", "la cagué", "la cague", "la regué", "la regue", "lag",
             "se me cayó", "se me cayo", "perdí", "perdi"],
}


def keyword_scan(text):
    """-> (categoria_o_None, bonus 0..1.5)."""
    low = (text or "").lower()
    if not low.strip():
        return None, 0.0
    best, best_hits, total = None, 0, 0
    for cat, words in KEYWORDS.items():
        hits = sum(low.count(w) for w in words)
        total += hits
        if hits > best_hits:
            best, best_hits = cat, hits
    return best, min(1.5, 0.5 * total)


TITLE_RULES = """REGLAS DEL TÍTULO: escríbelo como el titular de un canal de clips o un medio de entretenimiento profesional: una frase completa y clara de 6 a 12 palabras (máximo 70 caracteres) que diga QUIÉN y QUÉ pasó, con el contexto suficiente para entenderlo sin haber visto el directo.
- Usa nombres propios, el tema o la situación concreta que se mencionan en la transcripción o se ven en pantalla (el streamer, el invitado, el juego, el reto, el asunto de la discusión). Si no sabes un nombre, no lo inventes: describe la situación.
- Tono profesional y natural: informativo, con un gancho elegante. Sin jerga exagerada, sin emojis, sin signos de exclamación, sin punto final.
- Evita los títulos cortos y vacíos tipo "Qué susto" o "Así reaccionó". Tampoco clickbait que prometa algo que no ocurre.
- PROHIBIDO sonar a plantilla: nada de "nadie esperaba", "nadie vio venir", "no vas a creer", "increíble", "locura", "lo que pasó después", "esto cambió todo", "de repente", "se armó", "el chat explotó", "en pleno directo", "momento", "épico", "mira lo que pasó", "todo se complicó".
- Sin horas, sin hashtags, sin nombres de categoría.
- ES UN TITULAR, NO UNA CITA: NUNCA copies lo que dice el streamer ni lo pongas en primera o segunda persona («estamos», «vamos», «oye», «mira», «yo», «tú») ni como pregunta dicha en voz alta. Resume lo que OCURRE, en tercera persona y con tus propias palabras. Ejemplo de la transformación (de otro clip, no lo copies): si dice «estamos aquí en Medallo, Melo, ¿qué hacemos?» el título correcto es «Melo y el streamer llegan a Medellín sin plan y no saben qué hacer».
- Ejemplos de FORMATO (de otros temas, no los copies): "Ibai explica por qué abandonó el reto a mitad de la partida", "El invitado confiesa lo que nunca le contó a su familia", "Discusión entre los jugadores por el reparto del botín final"."""

CLASSIFY_PROMPT = """Eres editor profesional de clips para TikTok y Facebook Reels. Analizas candidatos de un directo: recibes varios fotogramas reales, estadísticas de audio y, cuando existe, la transcripción.
Devuelve SOLO un array JSON, un objeto por candidato:
{"i": <int>, "category": "risas"|"terror"|"polemica"|"epico"|"fail"|"raro"|"otro", "title": <título en español>,
 "score": <1-10 según lo entretenido e interesante que sea como clip>, "standalone": <1-10: cuánto se entiende SIN haber visto nada antes>, "reason": <una frase breve en español>}
""" + TITLE_RULES + """
Busca variedad de lo que más se comparte: polémica, sustos, risas, fails, cosas raras o inesperadas y jugadas épicas. Usa "raro" para lo extraño o inexplicable.
Puntúa con rigor: 1-3 si es aburrido, relleno, saludos/esperas, o no se entiende sin contexto; 4-5 si es normal y no lo publicarías; 6-7 si es bueno y sí lo publicarías; 8-9 muy bueno; 10 casi nunca. Ante la duda, baja la nota. Un clip que empieza a media idea o sin explicar de qué va debe tener "standalone" bajo (1-4). No confundas un pico de audio con un buen clip."""

DEEP_PROMPT = """Eres un editor humano experto en clips virales de streams (Kick, Twitch, YouTube) para TikTok y Reels, en español latino.
Recibes un tramo de la transcripción de un directo con marcas [h:mm:ss]. Entre paréntesis puede aparecer (E7) = energía de la voz (gritos, risas, subidas bruscas) de 0 a 10, solo si es alta, y líneas "(sonido fuerte sin palabras)".
Tu trabajo: elegir SOLO los momentos que funcionan como clip independiente: alguien que NO vio el directo debe entender qué pasa y disfrutarlo en menos de un minuto. CALIDAD ANTES QUE CANTIDAD: es normal que un tramo de 12 minutos tenga 0 o 1 momentos buenos; devolver [] es una respuesta correcta. Nunca rellenes solo para llegar a {k}.
Todo buen clip tiene tres partes, y las tres deben ir DENTRO del clip:
1) CONTEXTO (planteamiento): la frase o situación que explica de qué va (quién, qué pasa, por qué importa).
2) PUNTO FUERTE: chiste, susto, discusión, fail, jugada, confesión, frase memorable.
3) REMATE: la reacción, la risa o la consecuencia; corta 1-2 segundos después, nunca a media frase.
Empieza donde ARRANCA el planteamiento (normalmente 6 a 20 segundos antes del punto fuerte: el inicio de la pregunta, del tema o de la historia), nunca en la reacción ni a media frase. Si lo primero que se oye depende de algo anterior ("eso", "él", "lo que dijo", "y entonces", "pero…"), retrocede hasta que se entienda solo. Mejor un clip con 10 s de contexto claro que uno corto que nadie entiende.
Prueba antes de incluirlo: (a) ¿se entiende sin haber visto nada antes? (b) ¿los primeros 3 segundos enganchan? (c) ¿hay un remate claro? Si falla (a), amplía el inicio o descártalo; si falla (b) o (c) y no se arregla recortando, descártalo.
Descarta: silencio, charla de relleno, saludos y bienvenidas, agradecer subs o donaciones, leer el chat sin reacción, esperas ("ya vengo", "un segundo"), problemas técnicos, menús y pantallas de carga, explicar reglas, repetir lo mismo y todo lo que no se entienda sin ver lo anterior.
Cada clip dura entre {min_len} y {max_len} segundos y no se solapa con los otros. Devuelve como máximo {k} momentos y solo los que valgan la pena; si no hay ninguno bueno devuelve [].
Puntúa con rigor de 1 a 10: 1-3 relleno o no se entiende; 4-5 normal, no lo publicarías; 6-7 bueno, sí lo publicarías; 8-9 muy bueno; 10 excepcional (casi nunca). Ante la duda, baja la nota. "standalone" (1-10) = cuánto se entiende el clip TAL COMO lo cortaste, sin haber visto nada antes.
Devuelve SOLO un array JSON: [{"start": "h:mm:ss", "end": "h:mm:ss", "category": "risas"|"terror"|"polemica"|"epico"|"fail"|"raro"|"otro", "score": <1-10>, "standalone": <1-10>, "title": <título>, "reason": <una frase: qué pasa y por qué funciona>}]
""" + TITLE_RULES

FACECAM_PROMPT = """This is a frame from a livestream. Find the streamer's FACE-CAM: the small rectangle with the streamer's webcam
(a real person's face / room), usually overlaid on a corner of the game. Do NOT confuse it with game characters or UI.
Return ONLY JSON: {"found": true|false, "x": <left 0-1>, "y": <top 0-1>, "w": <width 0-1>, "h": <height 0-1>}
relative to the whole image (origin top-left). Draw the box tightly around the webcam image, without overlay borders."""

CAPTION_PROMPT = """You write social media captions for short vertical clips from a livestream (TikTok / Facebook Reels).
For each clip you get a title, a category and sometimes a transcript. Return ONLY a JSON array, one object per clip:
{"i": <int>, "caption": <Spanish caption, max 120 chars, punchy, can use 1-2 emojis, NO hashtags>,
 "hashtags": [<4 to 6 relevant lowercase hashtags without the # sign>]}
Do not invent facts that are not in the title/transcript."""


# ---------------------------------------------------------------- trabajos (guardado en disco)
SAVE_LOCK = threading.Lock()
SKIP_KEYS = {"dir", "proc", "cancel"}


def _clean(d):
    return {k: v for k, v in d.items() if k not in SKIP_KEYS}


def save_job(job):
    for attempt in range(4):
        try:
            d = _clean(job)
            d["exports"] = [_clean(e) for e in list(job.get("exports", []))]
            d["clips"] = [dict(c) for c in list(job.get("clips", []))]
            raw = json.dumps(d, default=str)
            break
        except RuntimeError:  # otro hilo estaba cambiando el dict
            time.sleep(0.05)
    else:
        return
    with SAVE_LOCK:
        if not job["dir"].exists():  # el trabajo se borró mientras se guardaba
            return
        try:
            tmp = job["dir"] / "job.json.tmp"
            tmp.write_text(raw, encoding="utf-8")
            os.replace(tmp, job["dir"] / "job.json")
        except FileNotFoundError:
            pass


def new_job(params, label, settings, auto):
    jid = uuid.uuid4().hex[:12]
    jd = JOBS_DIR / jid
    jd.mkdir(parents=True)
    job = {"id": jid, "dir": jd, "created": now(), "label": label, "params": params, "status": "queued", "progress": 0,
           "stage": "En cola…", "log": JobLog(jid[:6]), "clips": [], "facecam": None, "facecam_src": "", "gamerect": None, "error": None,
           "cancel": False, "proc": None, "exports": [], "next_export": 0, "base_offset": 0, "meta": None, "low": None,
           "has_audio": True, "ai_used": False, "orig": params.get("file_name"), "orig_info": None,
           "settings": settings, "auto": bool(auto), "auto_pending": False}
    with JOBS_LOCK:
        JOBS[jid] = job
    return job


def load_jobs():
    n = 0
    for p in sorted(JOBS_DIR.glob("*/job.json")):
        try:
            job = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        job["dir"] = p.parent
        job["proc"], job["cancel"] = None, False
        if job.get("status") in ("queued", "running"):
            job["status"], job["error"] = "error", "Se cerró la app mientras analizaba. Pulsa «Reanudar» para seguir desde donde iba."
        for e in job.get("exports", []):
            e["dir"], e["proc"], e["cancel"] = job["dir"], None, False
            if e.get("status") in ("queued", "running"):
                e["status"], e["error"] = "error", "Se cerró la app mientras creaba este clip. Pulsa Rehacer."
        job.setdefault("next_export", max([e["n"] for e in job.get("exports", [])] + [-1]) + 1)
        job.setdefault("settings", {})
        job.setdefault("facecam_src", "")
        job.setdefault("gamerect", None)
        job["log"] = JobLog(str(job.get("id", ""))[:6], job.get("log") or [])
        job.setdefault("auto_pending", False)
        try:   # trabajos viejos: calcula ranking y parecidos al cargarlos
            if job.get("clips") and any("rank" not in c for c in job["clips"]):
                annotate_ranking(job["clips"])
        except Exception:
            pass
        with JOBS_LOCK:
            JOBS[job["id"]] = job
        n += 1
    return n


def purge_trash_exports():
    """v4.5 (12): borra de verdad los clips que llevan más de 24 h en la papelera."""
    for j in list(JOBS.values()):
        keep = []
        for t in j.get("trash_exports") or []:
            if now() - t["trashed"] > 86400:
                (j["dir"] / "trash24" / str(t.get("file"))).unlink(missing_ok=True)
            else:
                keep.append(t)
        if len(keep) != len(j.get("trash_exports") or []):
            j["trash_exports"] = keep
            save_job(j)


def cleanup_old_jobs():
    try:
        purge_trash_exports()
    except Exception:
        pass
    cutoff = now() - KEEP_DAYS * 86400
    keep = {t["job"] for t in QUEUE if t["status"] in ("pending", "running")}
    for jid, job in list(JOBS.items()):
        if (job["created"] < cutoff or (job.get("trashed") and now() - job["trashed"] > 7 * 86400)) and jid not in keep and job["status"] != "running":
            delete_job(jid)


def delete_job(jid):
    with JOBS_LOCK:
        job = JOBS.pop(jid, None)
    if job:
        job["cancel"] = True
        shutil.rmtree(job["dir"], ignore_errors=True)


# ---------------------------------------------------------------- descarga
LIVE_HOOK = [None]      # lo pone modulos/tiktok_live.py: función (url, form) -> respuesta Flask o None


def is_tiktok_url(url):
    """Reconoce enlaces completos y cortos de TikTok, incluidos vt.tiktok.com."""
    try:
        host = (urllib.parse.urlparse(str(url or "")).hostname or "").lower().rstrip(".")
        return host == "tiktok.com" or host.endswith(".tiktok.com")
    except Exception:
        return "tiktok.com" in str(url or "").lower()


def dl_extra(url):
    """Cabeceras extra según el sitio de origen."""
    return ["--referer", "https://kick.com/"] if ("kick.com" in url or "m3u8" in url) else []


def friendly_dl_error(tail, url=""):
    if is_tiktok_url(url):
        txt = "\n".join(tail)
        low = txt.lower()
        if "unsupported url" in low or "no suitable extractor" in low or "not a valid url" in low:
            return ("SmClips no pudo abrir este TikTok LIVE: la versión actual de yt-dlp no reconoce esta URL o "
                    "TikTok no expone el video a la descarga. Actualiza yt-dlp con Ajustes → Diagnóstico → Actualizar yt-dlp. "
                    "Si sigue igual, esta transmisión no se puede capturar por URL con el método integrado; prueba con la repetición "
                    "del LIVE cuando esté disponible o sube una grabación.")
        if any(k in low for k in ("403", "forbidden", "captcha", "login", "verify", "sign in", "private")):
            return ("TikTok bloqueó el acceso automático al LIVE (posible inicio de sesión, restricción regional o bloqueo anti-bot). "
                    "SmClips no puede saltarse ese bloqueo. Prueba una repetición pública o sube una grabación del directo.")
    txt = "\n".join(tail)
    low = txt.lower()
    if "impersonat" in low and any(k in low for k in ("404", "403", "not found", "forbidden")):
        return ("Kick protege su API y yt-dlp necesita 'curl-cffi' para entrar (sin eso responde 404 o 403). "
                "En Termux prueba: pip install \"yt-dlp[default,curl-cffi]\". "
                "Si no se deja instalar en tu celular, no hay forma de bajar ese VOD por link: sube el video directamente "
                "(o grábalo con la grabadora de pantalla mientras lo ves).")
    if "subscriber" in low:
        return ("Ese VOD es solo para suscriptores, así que Kick no deja descargarlo con un link. "
                "Descarga el video por otro lado y súbelo aquí desde tu celular.")
    if "404" in low or "not found" in low:
        return ("El sitio dice que ese VOD no existe (error 404). Casi siempre: 1) ya expiró o lo borraron (Kick guarda "
                "los VODs 7 días, o hasta 30 si el canal está verificado), 2) es privado, o 3) yt-dlp está desactualizado "
                "(pip install -U yt-dlp). Ábrelo en Chrome: si ahí tampoco se ve, ya no está disponible.")
    if any(k in low for k in ("403", "cloudflare", "impersonat", "captcha", "forbidden")):
        return ("La página bloqueó la descarga automática (pasa seguido con Kick). "
                "Prueba subiendo el video directamente o pegando un enlace .m3u8. Detalle: " + (tail[-1][:200] if tail else ""))
    if "unsupported url" in low:
        return "Ese enlace no es compatible. Usa el enlace del VOD (video guardado), no el del canal en vivo."
    return "No pude descargar el VOD: " + (tail[-1][:250] if tail else "error desconocido")


CAT_LABEL = {"risas": "Risas", "terror": "Terror", "polemica": "Polémica", "epico": "Épico", "fail": "Fail",
             "susto": "Susto", "hype": "Hype", "fuerte": "Intenso", "raro": "Rarísimo", "otro": "Clip"}


KICK_ID_RE = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", re.I)


def _find_m3u8(obj):
    """Busca recursivamente el primer texto que parezca un enlace .m3u8."""
    if isinstance(obj, str):
        return obj if (obj.startswith("http") and ".m3u8" in obj) else ""
    if isinstance(obj, dict):
        for k in ("source", "vod", "playback_url", "url"):
            if k in obj:
                r = _find_m3u8(obj[k])
                if r:
                    return r
        for v in obj.values():
            r = _find_m3u8(v)
            if r:
                return r
    if isinstance(obj, list):
        for v in obj:
            r = _find_m3u8(v)
            if r:
                return r
    return ""


def kick_vod_m3u8(url):
    """Metodo directo para VODs de Kick (Kick quito su API vieja /api/v1/video/ y yt-dlp aun no la actualiza).
    Prueba 1) la lista de videos del canal, 2) la API movil. Devuelve (m3u8 o None, motivo del fallo)."""
    m = KICK_ID_RE.search(url or "")
    if not m:
        return None, "no encontré el ID del video en el link (debe tener algo como xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx)"
    vid = m.group(1).lower()
    cm = re.search(r"kick\.com/([A-Za-z0-9_.-]+)/videos/", url)
    slug = cm.group(1) if cm else ""
    try:
        from curl_cffi import requests as cr
    except Exception as e:
        return None, f"curl_cffi no se pudo cargar ({str(e)[:80]})"
    why = []
    hdr = {"Accept": "application/json", "Referer": "https://kick.com/"}

    # 1) lista de videos del canal (el link trae el nombre del canal)
    if slug:
        api = f"https://kick.com/api/v2/channels/{slug}/videos"
        for imp in ("chrome", "chrome120"):
            try:
                r = cr.get(api, impersonate=imp, timeout=30, headers=hdr)
            except Exception as e:
                why.append(f"lista del canal ({imp}): {str(e)[:70]}")
                continue
            if r.status_code != 200:
                why.append(f"lista del canal → HTTP {r.status_code}")
                break
            try:
                data = r.json()
            except Exception:
                why.append("lista del canal: no es JSON")
                break
            items = data if isinstance(data, list) else (data.get("data") or data.get("videos") or [])
            for it in items:
                if vid in json.dumps(it).lower():
                    src = _find_m3u8(it)
                    if src:
                        return src, ""
                    why.append("el video salió en la lista pero sin enlace (¿solo suscriptores?)")
                    break
            else:
                why.append("el video no aparece en la lista del canal (solo trae los más recientes)")
            break

    # 2) API movil de Kick (la misma que usa su app)
    payload = {
        "video_player": {"player": {"player_name": "android_ivs", "player_version": "android_40.26.0",
                                     "player_software": "IVS Player", "player_software_version": "1.52.0"},
                         "mux_sdk": {"sdk_available": True, "mux_sdk_version": "8.9.2"},
                         "datazoom_sdk": {"sdk_available": False, "datazoom_sdk_version": ""},
                         "google_ads_sdk": {"sdk_available": False, "google_ads_sdk_version": ""}},
        "video_session": {"page_type": "UNKNOWN", "player_remote_played": False,
                          "viewer_connection_type": "WIFI", "enable_sampling": True},
        "user_session": {"player_device_id": uuid.uuid4().hex[:16], "player_resettable_id": str(uuid.uuid4()),
                         "player_resettable_consent_type": "idfa"},
    }
    api = f"https://mobile.kick.com/api/v1/stream/{vid}/playback"
    for imp in ("chrome", None):
        try:
            kw = {"impersonate": imp} if imp else {}
            r = cr.post(api, json=payload, timeout=30, headers=hdr, **kw)
        except Exception as e:
            why.append(f"API móvil: {str(e)[:70]}")
            continue
        if r.status_code == 200:
            try:
                src = _find_m3u8((r.json().get("playback_url") or {}).get("vod") or r.json())
            except Exception:
                src = ""
            if src:
                return src, ""
            why.append("API móvil respondió sin enlace del VOD")
            break
        why.append(f"API móvil → HTTP {r.status_code}")
    return None, "; ".join(why) or "sin respuesta"


def is_hls(url):
    return ".m3u8" in (url or "").lower().split("?")[0]


def hls_headers(url):
    """Cabeceras HTTP para FFmpeg/ffprobe (Kick exige Referer y a veces User-Agent)."""
    if "kick.com" in (url or "") or "kick" in (url or "").lower():
        return ["-headers",
                "Referer: https://kick.com/\r\n"
                "User-Agent: Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36\r\n"
                "Origin: https://kick.com\r\n"]
    return []


def hls_lowest_map(url):
    """En un .m3u8 maestro, elige la calidad mas liviana (menos bitrate).
    Devuelve lista de -map o [] si no aplica / no es fiable (Kick a veces miente con program_id)."""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-print_format", "json", "-show_programs", "-show_streams"]
            + hls_headers(url) + [url],
            capture_output=True, text=True, timeout=60)
        data = json.loads(r.stdout or "{}")
        progs = data.get("programs") or []
        # Solo mapear por programa si hay varios y el program_id es un entero válido
        best = None
        for pg in progs:
            try:
                pid = pg.get("program_id")
                if pid is None:
                    continue
                pid = int(pid)
            except (TypeError, ValueError):
                continue
            br = int((pg.get("tags") or {}).get("variant_bitrate") or 0)
            nstreams = len(pg.get("streams") or [])
            if nstreams <= 0:
                continue
            if best is None or (br and br < best[0]) or (not best[0] and br):
                best = (br or 10**12, pid)
        if best and len(progs) > 1:
            pid = best[1]
            # '?' hace que FFmpeg no falle si falta audio o el programa no existe
            return ["-map", f"0:p:{pid}:v:0?", "-map", f"0:p:{pid}:a:0?"]
    except Exception:
        pass
    return []


def _strip_ffmpeg_maps(args):
    """Quita pares -map X de la lista de argumentos de FFmpeg."""
    out, i = [], 0
    while i < len(args):
        if args[i] == "-map" and i + 1 < len(args):
            i += 2
            continue
        out.append(args[i])
        i += 1
    return out


def download_low_hls(job):
    """Descarga un .m3u8 a low.mp4. Varios intentos: copy+map → copy sin map → reencode sin map."""
    p = job["params"]
    url = p["url"]
    a, b = p["t_from"], p["t_to"]
    job["base_offset"] = a or 0
    pre = hls_headers(url)
    if a:
        pre += ["-ss", f"{a:.2f}"]
    if b:
        pre += ["-t", f"{max(10.0, b - (a or 0)):.2f}"]
    total = None
    try:
        total = probe(url)["duration"] if not b else (b - (a or 0))
        if a and not b:
            total -= a
    except Exception:
        pass

    maps = hls_lowest_map(url)
    job["stage"] = "Descargando el VOD (enlace .m3u8)…"
    last_err = None

    # 1) copy con mapa de calidad baja (si hay)
    try:
        args = pre + ["-i", url] + maps + ["-c", "copy", "-bsf:a", "aac_adtstoasc",
                                           "-movflags", "+faststart", "low.mp4"]
        run_ffmpeg(job, args, "hls", total=total, p0=3, p1=30)
        return "low.mp4"
    except RuntimeError as e:
        last_err = e
        job["log"].append("HLS copy+map falló; reintento sin mapa…")

    # 2) copy sin -map (FFmpeg elige el primer video/audio del maestro)
    try:
        args = pre + ["-i", url, "-map", "0:v:0?", "-map", "0:a:0?", "-c", "copy",
                      "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart", "low.mp4"]
        run_ffmpeg(job, args, "hls_nomap", total=total, p0=3, p1=30)
        return "low.mp4"
    except RuntimeError as e:
        last_err = e
        job["log"].append("HLS copy sin mapa falló; recodifico liviano…")

    # 3) reencode liviano sin mapas de programa (evita el error 0:p:N:v:0)
    try:
        args = pre + ["-i", url, "-map", "0:v:0?", "-map", "0:a:0?",
                      "-c:v", "libx264", "-preset", "ultrafast", "-crf", "34",
                      "-vf", "scale=-2:360", "-c:a", "aac", "-b:a", "48k",
                      "-movflags", "+faststart", "low.mp4"]
        run_ffmpeg(job, args, "hls2", total=total, p0=3, p1=30)
        return "low.mp4"
    except RuntimeError as e:
        last_err = e

    # 4) último recurso: sin ningún -map
    try:
        args = pre + ["-i", url, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "34",
                      "-vf", "scale=-2:360", "-c:a", "aac", "-b:a", "48k",
                      "-movflags", "+faststart", "low.mp4"]
        run_ffmpeg(job, args, "hls3", total=total, p0=3, p1=30)
        return "low.mp4"
    except RuntimeError as e:
        last_err = e

    raise RuntimeError(str(last_err) if last_err else "No pude descargar el HLS del VOD")


def download_low(job):
    p = job["params"]
    if p.get("drive_id"):
        return download_low_drive(job)
    if is_hls(p["url"]):
        return download_low_hls(job)
    cmd = ytdlp_cmd()
    if not cmd:
        if "kick.com" in p["url"]:
            src, why = kick_vod_m3u8(p["url"])
            if src:
                p["url"] = src
                return download_low_hls(job)
        raise RuntimeError("Falta yt-dlp. En Termux: pip install yt-dlp")
    args = cmd + ["--no-playlist", "--newline", "--no-warnings", "--concurrent-fragments", "4",
                  "-f", "b[height<=360]/worst/best", "--merge-output-format", "mp4", "-o", "low.%(ext)s"]
    # TikTok LIVE: grabar continuamente desde el momento actual hasta que termine.
    # No usar --live-from-start (puede fallar si TikTok no ofrece formatos desde el inicio).
    # No aplicar --download-sections a un LIVE: podría limitar o romper la captura continua.
    tiktok_live = is_tiktok_url(p["url"]) and "/live" in p["url"].lower()
    if tiktok_live:
        args += ["--no-live-from-start", "--hls-use-mpegts"]
        job["stage"] = "Conectando con TikTok LIVE…"
        job["log"].append("TikTok LIVE: intentando grabación continua desde el momento actual. Al finalizar la transmisión, SmClips analizará el video y buscará los mejores clips.")
    a, b = p["t_from"], p["t_to"]
    if not tiktok_live and (a is not None or b is not None):
        args += ["--download-sections", f"*{a or 0}-{b if b else 'inf'}"]
    job["base_offset"] = a or 0
    args += dl_extra(p["url"])
    args.append(p["url"])
    proc = subprocess.Popen(args, cwd=job["dir"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    job["proc"] = proc
    tail = deque(maxlen=12)
    for line in proc.stdout:
        tail.append(line.rstrip())
        if job.get("cancel"):
            proc.terminate()
            break
        m = re.search(r"\[download\]\s+([0-9.]+)%", line)
        if m:
            pct = float(m.group(1))
            if tiktok_live:
                job["stage"] = f"Grabando TikTok LIVE… {pct:.0f}% del segmento disponible"
            else:
                job["stage"] = f"Descargando el VOD en baja calidad… {pct:.0f}%"
            setp(job, 3 + 27 * pct / 100)
        elif tiktok_live and any(k in line.lower() for k in ("fragment", "live", "hls", "download")):
            job["stage"] = "🔴 Grabando TikTok LIVE continuamente…"
    proc.wait()
    job["proc"] = None
    if job.get("cancel"):
        raise Cancelled()
    files = [f for f in job["dir"].glob("low.*") if f.suffix not in (".part", ".ytdl")]
    if proc.returncode != 0 or not files:
        msg = friendly_dl_error(list(tail), p["url"])
        if "kick.com" in p["url"]:
            job["stage"] = "yt-dlp no pudo con Kick; pruebo el método directo…"
            src, why = kick_vod_m3u8(p["url"])
            if src:
                job["log"].append("yt-dlp falló con Kick; usé el método directo de Kick.")
                p["url"] = src
                return download_low_hls(job)
            msg += f" | Método directo de Kick: {why}. | yt-dlp dijo: {(tail[-1] if tail else '')[:200]}"
        raise RuntimeError(msg)
    return files[0].name


def make_playable(job, name):
    """Deja el archivo en un formato que Chrome reproduzca y permita saltar."""
    path = job["dir"] / name
    info = probe(path)
    ok_ext = path.suffix.lower() in (".mp4", ".m4v", ".mov", ".webm")
    ok_codec = info["vcodec"] in ("h264", "vp8", "vp9", "av1", "hevc")
    if ok_ext and ok_codec:
        return name, info
    if info["duration"] > 1800:
        # Directos largos: convertir tarda horas. FFmpeg analiza el original tal cual; solo se pierde la vista previa del navegador.
        job["log"].append("Video largo en formato que Chrome no reproduce: lo analizo directo, sin vista previa.")
        return name, info
    setp(job, 30, "Convirtiendo el video a un formato compatible…")
    out = "low_play.mp4"
    run_ffmpeg(job, ["-i", name, "-vf", "scale=-2:480", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30",
                     "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", out], "conv",
               total=info["duration"], p0=30, p1=36)
    return out, probe(job["dir"] / out)


# ---------------------------------------------------------------- deteccion de momentos
def read_series(path):
    vals = []
    try:
        for line in open(path, errors="ignore"):
            if "=" in line and not line.startswith("frame:"):
                try:
                    vals.append(float(line.strip().split("=", 1)[1]))
                except ValueError:
                    vals.append(-80.0)
    except FileNotFoundError:
        pass
    return vals


def _excess(rms, L):
    """Cuanto sube el volumen sobre lo normal de su alrededor (dB), suavizado."""
    r = [max(v, -80.0) for v in (rms + [-80.0] * L)[:L]]
    sm = []
    for i in range(L):
        w = r[max(0, i - 1):i + 2]
        sm.append(sum(w) / len(w))
    W = int(60 / STEP)
    base = [0.0] * L
    for i0 in range(0, L, 10):
        seg = sorted(sm[max(0, i0 - W):min(L, i0 + W)])
        med = seg[len(seg) // 2]
        for j in range(i0, min(L, i0 + 10)):
            base[j] = med
    score = [s_ - b for s_, b in zip(sm, base)]
    k = int(3 / STEP)
    val = []
    for i in range(L):
        w = score[max(0, i - k):i + k + 1]
        val.append(score[i] + 0.5 * (sum(w) / len(w)))
    return sm, score, val


# ---------------------------------------------------------------- detector por CHAT
# Cuando el chat se llena de "JAJAJA", "LOL" o emotes de golpe, casi siempre paso algo bueno:
# es una de las senales mas fiables de que hay un clip. La leo del chat del VOD cuando la
# plataforma lo permite (YouTube lo da siempre; Kick cuando su API lo devuelve) y la uso como
# un atributo mas del puntaje. Si no hay chat, no pasa nada: se ignora y sigo con audio + voz + IA.
CHAT_LAUGH = re.compile(r"(?i)(?:ja){2,}|(?:je){2,}|(?:ji){2,}|(?:jo){2,}|(?:ha){2,}|lol|lmao|lmfao|kek|xd+|jajaj|risas|muerto de risa|me muero|no puedo|😂|🤣|😹|💀|☠️|🫠|🤡")
CHAT_HYPE = re.compile(r"(?i)\b(?:omg|wtf|wow+|no way|incre[ií]ble|brutal|épico|epico|goat|clutch|gg|pog+|insane|lets go|vamos+|nooo+|siii+|ohh+|ostia|hostia|madre m[ií]a|qu[eé] loco|joder|dios m[ií]o|pogchamp)\b")
CHAT_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2190-\u21FF\u2B00-\u2BFF]")
CHAT_EMOTE = re.compile(r"\[emote:\d+:[^\]]+\]|:[a-z0-9_]{2,}:")


def _chat_flags(txt):
    t = txt or ""
    laugh = 1 if CHAT_LAUGH.search(t) else 0
    hype = 1 if CHAT_HYPE.search(t) else 0
    emo = len(CHAT_EMOJI.findall(t)) + len(CHAT_EMOTE.findall(t))
    return laugh, hype, emo


def chat_series(msgs, a0, adur, step=STEP, win=6.0):
    """msgs: [(segundo_absoluto, texto)]. Devuelve (serie 0..10 por STEP, resumen) o (None, motivo)."""
    if not msgs:
        return None, {"msgs": 0}
    L = max(1, int(adur / step) + 1)
    counts = [0] * L
    laughs = [0] * L
    hypes = [0] * L
    emos = [0] * L
    total = 0
    for t, txt in msgs:
        i = int((t - a0) / step)
        if 0 <= i < L:
            counts[i] += 1
            total += 1
            l, h, e = _chat_flags(txt)
            laughs[i] += l
            hypes[i] += h
            emos[i] += e
    if total < 8:
        return None, {"msgs": total}
    k = max(1, int(win / step))
    mean_rate = total / float(L)
    series = []
    for i in range(L):
        lo, hi = max(0, i - k), min(L, i + k + 1)
        span = max(1, hi - lo)
        c = sum(counts[lo:hi]); l = sum(laughs[lo:hi]); h = sum(hypes[lo:hi]); e = sum(emos[lo:hi])
        rate = c / float(span)
        rel = rate / (mean_rate + 0.4)          # 1.0 = ritmo normal del chat
        sc = max(0.0, (rel - 1.0) * 3.2) + l * 0.45 + h * 0.6 + min(3.0, e * 0.22)
        series.append(round(min(10.0, sc), 2))
    return series, {"msgs": total, "peak": round(max(series), 1) if series else 0}


def chat_at(series, t, a0, step=STEP, win=4.0):
    """Valor de chat (0..10) alrededor del segundo t (absoluto)."""
    if not series:
        return 0.0
    i = int((t - a0) / step)
    k = max(1, int(win / step))
    lo, hi = max(0, i - k), min(len(series), i + k + 1)
    seg = series[lo:hi]
    return round(max(seg), 1) if seg else 0.0


def _parse_live_chat(path):
    """Lee el .live_chat.json de yt-dlp (una accion JSON por linea). Devuelve [(t, texto)]."""
    msgs = []
    try:
        with open(path, errors="ignore") as f:
            raw = f.read()
    except OSError:
        return msgs
    objs = []
    for line in raw.splitlines():
        line = line.strip().rstrip(",")
        if not line or line in ("[", "]"):
            continue
        try:
            objs.append(json.loads(line))
        except Exception:
            continue
    if not objs:                      # por si viniera como un unico JSON
        try:
            data = json.loads(raw)
            objs = data if isinstance(data, list) else [data]
        except Exception:
            return msgs
    for o in objs:
        if not isinstance(o, dict):
            continue
        t = None
        vo = o.get("videoOffsetTimeMsec")
        if vo is not None:
            try:
                t = float(vo) / 1000.0
            except (TypeError, ValueError):
                t = None
        acts = ((o.get("replayChatItemAction") or {}).get("actions")) or []
        text = ""
        for a in acts:
            item = ((a.get("addChatItemAction") or {}).get("item")) or {}
            r = (item.get("liveChatTextMessageRenderer") or item.get("liveChatPaidMessageRenderer")
                 or item.get("liveChatMembershipItemRenderer") or item.get("liveChatPaidStickerRenderer"))
            if not r:
                continue
            runs = ((r.get("message") or {}).get("runs")) or []
            text = "".join(str(x.get("text") or "") for x in runs)
            if not text:
                for x in runs:
                    em = (x.get("emoji") or {}).get("emojiId")
                    if em:
                        text += " " + em
            if t is None:
                try:
                    t = float(r.get("timestampUsec")) / 1e6
                except (TypeError, ValueError):
                    t = None
            break
        if t is not None and text.strip():
            msgs.append((t, text.strip()))
    return msgs


def _parse_kick_chat(data):
    """Intenta sacar (t, texto) de respuestas variadas de Kick."""
    msgs = []
    arr = data
    if isinstance(data, dict):
        arr = data.get("data") or data.get("messages") or data.get("items") or []
        if isinstance(arr, dict):
            arr = arr.get("messages") or []
    if not isinstance(arr, list):
        return msgs
    for m in arr:
        if not isinstance(m, dict):
            continue
        txt = str(m.get("content") or m.get("message") or "").strip()
        t = None
        for key in ("video_offset", "offset", "time"):
            if m.get(key) is not None:
                try:
                    t = float(m[key])
                except (TypeError, ValueError):
                    t = None
                break
        if txt and t is not None:
            msgs.append((t, txt))
    return msgs


def fetch_chat_replay(job, url):
    """Baja el chat del VOD si la plataforma lo permite. Devuelve [(t, texto)] o None."""
    if not url:
        return None
    jd = job["dir"]
    u = url.lower()
    # 1) yt-dlp: YouTube (y otras que expongan 'live_chat') lo baja como subtitulo.
    try:
        cmd0 = ytdlp_cmd()
        if cmd0:
            for f in jd.glob("smchat*"):
                f.unlink(missing_ok=True)
            cmd = cmd0 + ["--skip-download", "--no-warnings", "--write-subs", "--write-auto-subs",
                          "--sub-langs", "live_chat,rechat", "--sub-format", "json3",
                          "-o", str(jd / "smchat.%(ext)s"), url]
            subprocess.run(cmd, cwd=jd, capture_output=True, timeout=600)
            for f in sorted(jd.glob("smchat*.json")):
                msgs = _parse_live_chat(f)
                if msgs:
                    job["log"].append(f"Lei el chat del directo: {len(msgs)} mensajes.")
                    return msgs
    except Exception:
        pass
    # 2) Kick: su API a veces devuelve el chat; lo intento sin romper nada.
    if "kick.com" in u:
        try:
            m = re.search(r"kick\.com/([A-Za-z0-9_.-]+)/videos/([A-Za-z0-9-]+)", url)
            if m:
                slug, vid = m.group(1), m.group(2)
                for ep in (f"https://kick.com/api/v2/channels/{slug}/videos/{vid}/chat",
                           f"https://kick.com/api/v2/videos/{vid}/chat"):
                    try:
                        req = urllib.request.Request(ep, headers={"Accept": "application/json",
                                                                  "Referer": "https://kick.com/",
                                                                  "User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, timeout=25) as resp:
                            data = json.loads(resp.read().decode("utf-8", "ignore"))
                        msgs = _parse_kick_chat(data)
                        if msgs:
                            job["log"].append(f"Lei el chat del directo: {len(msgs)} mensajes.")
                            return msgs
                    except Exception:
                        continue
        except Exception:
            pass
    job["log"].append("No pude leer el chat de este directo (la plataforma no lo da). Sigo con audio, voz y la IA.")
    return None


def detect_moments(rms, a0, n, clip_len, total_dur, vrms=None, chat=None, context=None):
    """rms: nivel (dB) cada STEP s desde a0. vrms: lo mismo pero solo en la banda de la voz (300-3400 Hz).
    chat: serie 0..10 del chat (JAJAJA/emotes) alineada al audio, o None. context: segundos ANTES del
    momento que se incluyen en el clip (el gancho suele estar antes de la risa). Devuelve hasta n candidatos."""
    L = len(rms)
    if L < 20:
        return []
    sm, score, val = _excess(rms, L)
    vsm = vval = None
    if vrms and len(vrms) >= L * 0.9:
        vsm, _vs, vval = _excess(vrms, L)
        val = [0.45 * a + 0.75 * b for a, b in zip(val, vval)]
    if chat and len(chat) >= L * 0.9:
        # el chat sube el momento: un pico de mensajes/risas vale como una subida de voz
        val = [a + 1.6 * b for a, b in zip(val, chat)]
    order = sorted(range(L), key=lambda i: -val[i])
    picked, min_sep = [], max(clip_len * 1.2, 20) / STEP
    for i in order:
        if len(picked) >= n or val[i] < 2.0:
            break
        if vsm is not None and vsm[i] < -46:   # casi nadie hablando: ruido del juego
            continue
        if all(abs(i - j) >= min_sep for j in picked):
            picked.append(i)

    out = []
    for i in picked:
        t_peak = a0 + i * STEP
        before = sm[max(0, i - 16):max(1, i - 2)]
        spike = sm[i] - (statistics.median(before) if before else sm[i])
        around = score[max(0, i - 10):i + 11]
        sustain = sum(1 for x in around if x > 4) / max(1, len(around))
        if spike >= 15 and sustain < 0.5:
            cat = "susto"
        elif sustain >= 0.5:
            cat = "hype"
        else:
            cat = "fuerte"
        cval = round(chat[i], 1) if (chat and i < len(chat)) else 0.0
        if cval >= 7 and cat in ("fuerte", "hype"):
            cat = "risas"        # el chat se lleno de risas: casi seguro es un momento de risas
        pre = float(context) if context else clip_len * 0.6
        pre = max(2.0, min(pre, clip_len - 3.0))     # deja al menos 3 s despues del pico
        start = max(0.0, t_peak - pre)
        end = min(total_dur, start + clip_len)
        if end - start < clip_len * 0.8:
            start = max(0.0, end - clip_len)
        out.append({"t_peak": round(t_peak, 1), "start": round(start, 1), "end": round(end, 1),
                    "audio": round(min(10.0, val[i] / 2.0), 1), "intensity": round(min(10.0, val[i] / 2.0), 1),
                    "voice": round(min(10.0, (vval[i] if vval else val[i]) / 2.0), 1), "voice_db": round(vsm[i], 1) if vsm else None,
                    "chat": cval, "visual": 0.0, "kw": 0.0, "cat": cat, "title": "", "reason": "", "transcript": ""})
    out.sort(key=lambda c: c["start"])
    return out


def visual_activity(job, low, start, dur):
    """Cuanta accion visual hay (cambios de escena / movimiento brusco) en una ventana. 0..10."""
    jd = job["dir"]
    _vf = f"va_{uuid.uuid4().hex[:8]}.txt"       # v6.1: un archivo por llamada (se corre en paralelo)
    (jd / _vf).unlink(missing_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(jd / low),
                    "-an", "-vf", f"fps=4,scale=160:-2,select='gte(scene,0)',metadata=print:file={_vf}", "-f", "null", "-"],
                   cwd=jd, capture_output=True)
    vals = []
    try:
        for line in open(jd / _vf, errors="ignore"):
            if "lavfi.scene_score" in line:
                try:
                    vals.append(float(line.strip().split("=")[1]))
                except ValueError:
                    pass
    except FileNotFoundError:
        pass
    try:
        (jd / _vf).unlink()
    except OSError:
        pass
    if not vals:
        return 0.0
    mean = sum(vals) / len(vals)
    top = sorted(vals)[-3:]
    return round(min(10.0, mean * 60 + (sum(top) / len(top)) * 8), 1)




PIPELINE_STATES = ("detected", "review", "approved", "exported", "published", "archived", "discarded")


def clip_risk_report(c, s=None):
    """Desactivado (v3.1): no aporta y añadía ruido/tiempo. Siempre ok."""
    return {"level": "ok", "reasons": []}


def default_pipeline_status(c, job=None):
    st = c.get("pipeline") or c.get("status_pipe")
    if st in PIPELINE_STATES:
        return st
    # infer from exports
    if job:
        for e in job.get("exports") or []:
            if e.get("i") == c.get("i") and e.get("status") == "done":
                return "exported"
    return "detected"


def is_donation_moment(c):
    """Detecta lecturas de donaciones, subathons, metas y 'gracias por el gift' (poco virales)."""
    tr = (c.get("transcript") or c.get("title") or "").lower()
    keys = (
        "gracias por el sub", "gracias por la donación", "gracias por la donacion", "gracias por el gift",
        "gracias por el prime", "thank you for the", "thanks for the sub", "thanks for the gift",
        "subathon", "sub aton", "meta de subs", "meta de donaciones", "leer donaciones", "leo donaciones",
        "donación de", "donacion de", "gifted", "regaló un sub", "regalo un sub", "bits de",
        "channel points", "puntos del canal", "redeemed", "canjeó", "canjeo",
        "suscriptor de", "nuevo suscriptor", "new subscriber", "prime gaming",
    )
    hits = sum(1 for k in keys if k in tr)
    if hits >= 1 and len(tr) < 120:
        return True
    if hits >= 2:
        return True
    # muchas menciones de montos/tiros de meta sin acción de juego
    if re.search(r"\$\s*\d+|\d+\s*(bits|subs?|meses)", tr) and hits >= 1:
        return True
    return False


def combined_score(c):

    ai = c.get("ai_score")
    base, vis, kw = c["audio"], c["visual"], min(c["kw"], 1.0)
    voice = c.get("voice", base)
    deep = c.get("deep_score")
    chat = c.get("chat", 0.0) or 0.0
    if deep is not None:       # la IA leyó la transcripción completa: su nota pesa más que el volumen
        parts = [(0.55, deep), (0.10, base), (0.10, voice), (0.05, vis)]
        if ai is not None:
            parts.append((0.30, ai))
        if chat:
            parts.append((0.18, chat))   # el chat (risas/emotes de golpe) es una señal muy fiable
        sc = sum(w * v for w, v in parts) / sum(w for w, _v in parts) + 0.3 * kw
    elif ai is not None:
        sc = 0.3 * base + 0.2 * voice + 0.1 * vis + 0.5 * kw + 0.5 * ai + 0.25 * chat
    else:
        sc = 0.35 * base + 0.4 * voice + 0.2 * vis + 1.0 * kw + 0.3 * chat
    w = c.get("words")
    if w is not None and deep is None:   # hay transcripcion: el silencio o 2 palabras sueltas no es un clip
        if w < 5:
            sc -= 2.5
        elif w >= 15:
            sc += 0.5
    # Contexto: si no se entiende sin lo anterior, baja (hasta ~2 puntos)
    _sa = [float(v) for v in (c.get("standalone"), c.get("standalone_ai")) if v is not None]
    if _sa:
        _s = sum(_sa) / len(_sa)
        c["standalone_avg"] = round(_s, 1)
        if _s < 5.0:
            sc -= (5.0 - _s) * 0.5
    if is_filler_moment(c):                  # saludos, esperas, redes, problemas técnicos
        c["filler"] = True
        sc -= 1.5
    # Lectura de donaciones / subathon / metas: suelen aburrir en clips
    if c.get("donation_spam") or is_donation_moment(c):
        c["donation_spam"] = True
        sc -= 2.2
    return round(max(0.0, min(10.0, sc)), 1)


def why_text(c):
    """Explicacion corta de por que se eligio el momento (puntuacion de viralidad)."""
    r = []
    if c.get("reason"):
        r.append(c["reason"].rstrip("."))
    if c.get("voice", 0) >= 6:
        r.append("subes la voz de golpe (gritos o reacción fuerte)")
    elif c.get("audio", 0) >= 6:
        r.append("pico de volumen muy por encima de lo normal")
    if c.get("chat", 0) >= 6:
        r.append("el chat se llenó de risas y emotes de golpe")
    if c.get("kw", 0) >= 0.5:
        r.append("lo que dices indica " + CAT_LABEL.get(c.get("cat"), "un momento fuerte").lower())
    if c.get("visual", 0) >= 5:
        r.append("mucha acción en pantalla")
    if c.get("donation_spam"):
        r.append("parece lectura de donaciones/subathon (baja prioridad)")
    if c.get("words") is not None and c["words"] < 5:
        r.append("casi no se habla (puede ser flojo)")
    if c.get("lead_ext"):
        r.append("le añadí unos segundos antes para que se entienda")
    if c.get("standalone_avg") is not None and c["standalone_avg"] < 5:
        r.append("puede faltar contexto: revisa el inicio")
    if c.get("filler"):
        r.append("parece saludo/espera/relleno")
    if c.get("weak"):
        r.append("nota baja: la dejé solo para que tengas opciones")
    return ". ".join(x[0].upper() + x[1:] for x in r if x)[:220] or "Momento con más energía que el resto del directo"


def snap_bounds(c, total, clip_len, lead=CONTEXT_LEAD, no_limit=False):
    """Alinea el inicio/final del clip con frases completas (si hay transcripcion), para no cortar a media frase."""
    segs = c.get("segs") or []
    if not segs:
        return
    t0 = c["start"]
    ab = [(t0 + a, t0 + b) for a, b in segs]
    pk = c["t_peak"]
    cur = next((x for x in ab if x[0] <= pk <= x[1] + 0.6), None) or min(ab, key=lambda x: abs((x[0] + x[1]) / 2 - pk))
    st = cur[0]
    for x in reversed([x for x in ab if x[1] <= cur[0]]):     # frases seguidas (pausa <= 2.2 s) hasta `lead` s antes
        if st - x[1] > 2.2 or cur[0] - x[0] > lead:
            break
        st = x[0]
    st -= 1.0
    en = max(cur[1], pk) + 3.0
    lo, hi = MIN_CLIP_S, min(MAX_CLIP_S, max(clip_len * 1.35, MIN_CLIP_S + 10))
    if no_limit:        # sin límite: el final sigue la charla seguida (pausa <= 2.2 s) y cierra 1.5 s después de la reacción
        en = max(cur[1], pk)
        for x in ab:
            if x[0] >= cur[1] - 0.01 and x[0] - en <= 2.2:
                en = max(en, x[1])
            elif x[0] - en > 2.2 and x[0] > cur[1]:
                break
        en += 1.5
        lo, hi = MIN_CLIP_S, MAX_CLIP_S
    if en - st < lo:
        en = st + lo
    if en - st > hi:
        st = max(st, en - hi)
    st = max(0.0, st)
    en = min(total, en)
    if en - st >= 8:
        c["start"], c["end"] = round(st, 1), round(en, 1)


# ---------------------------------------------------------------- analisis completo del VOD
DEEP_CHUNK = 600.0   # segundos de audio por peticion a Whisper
HALLU = re.compile(r"amara\.org|subt[ií]tulos (realizados|por|de)|gracias por (ver|vernos|su atenci)|suscr[ií]bete|no olvides suscribirte|♪|www\.", re.I)


def energy_series(rms, vrms):
    """Energia 0..10 por muestra de STEP s (gritos, risas, subidas bruscas de voz)."""
    L = len(rms)
    if L < 4:
        return []
    _sm, _sc, val = _excess(rms, L)
    if vrms and len(vrms) >= L * 0.9:
        _vs, _vc, vval = _excess(vrms, L)
        val = [0.45 * a + 0.75 * b for a, b in zip(val, vval)]
    return [max(0.0, min(10.0, v / 2.0)) for v in val]


def _eidx(energy, t0, t1, a0):
    i0 = max(0, int((t0 - a0) / STEP))
    i1 = min(len(energy), int((t1 - a0) / STEP) + 1)
    return i0, i1


def energy_at(energy, t0, t1, a0=0.0):
    i0, i1 = _eidx(energy, t0, t1, a0)
    seg = energy[i0:i1]
    return max(seg) if seg else 0.0


def energy_peak(energy, t0, t1, a0=0.0):
    i0, i1 = _eidx(energy, t0, t1, a0)
    if i1 <= i0 or max(energy[i0:i1]) <= 0:
        return (t0 + t1) / 2
    k = max(range(i0, i1), key=lambda i: energy[i])
    return a0 + k * STEP


def load_fulltr(job):
    """Transcripcion completa guardada en disco: lista de [inicio, fin, texto] (tiempos del archivo de analisis)."""
    try:
        d = json.loads((job["dir"] / "fulltr.json").read_text(encoding="utf-8"))
        out = []
        for k in sorted(d.get("chunks", {}), key=int):
            out += d["chunks"][k]
        return out
    except Exception:
        return []


def transcribe_full(job, low, a0, adur, vrms, p0, p1):
    """Transcribe TODO el VOD en trozos de 10 min. Cada trozo se guarda en disco: si se reanuda no se paga dos veces."""
    jd = job["dir"]
    cache_f = jd / "fulltr.json"
    try:
        cache = json.loads(cache_f.read_text(encoding="utf-8"))
    except Exception:
        cache = {}
    if cache.get("a0") != round(a0, 1) or cache.get("adur") != round(adur, 1):
        cache = {"a0": round(a0, 1), "adur": round(adur, 1), "chunks": {}}
    chunks = cache["chunks"]
    n = max(1, int(math.ceil(adur / DEEP_CHUNK)))
    bad = 0
    for k in range(n):
        key = str(k)
        if key in chunks:
            continue
        if job["cancel"]:
            raise Cancelled()
        st = a0 + k * DEEP_CHUNK
        d = min(DEEP_CHUNK, a0 + adur - st)
        if d < 3:
            chunks[key] = []
            continue
        if vrms:   # trozo sin nadie hablando: no lo mando a Whisper
            i0, i1 = int((st - a0) / STEP), int((st - a0 + d) / STEP)
            vals = sorted(vrms[i0:i1])
            if len(vals) > 20 and vals[int(len(vals) * 0.9)] < -52:
                chunks[key] = []
                continue
        setp(job, p0 + (p1 - p0) * k / n, f"Transcribiendo todo el VOD… trozo {k + 1} de {n}")
        cut_audio(job, low, st, d, "deep.mp3")
        wd, err = None, None
        for attempt in range(3):
            try:
                _st = job.get("settings") or {}
                _dic = str(_st.get("dictionary") or "")
                _lang = str(_st.get("whisper_lang") or _st.get("caption_lang") or "")
                wd = whisper(jd / "deep.mp3", verbose=True, words=False, prompt=_dic, language=_lang)
                break
            except Exception as e:
                err = e
                if ai_hint(str(e))[1]:
                    raise RuntimeError("OpenAI: " + ai_hint(str(e))[0])
                time.sleep(2 * (attempt + 1))
        if wd is None:
            bad += 1
            job["log"].append(f"No pude transcribir el trozo {k + 1}: {str(err)[:100]}")
            if bad > max(2, n // 4):
                raise RuntimeError("fallaron demasiados trozos de transcripción")
            continue
        out, prev = [], []
        for sg in (wd.get("segments") or []):
            tx = (sg.get("text") or "").strip()
            if not tx or HALLU.search(tx):
                continue
            if (sg.get("no_speech_prob") or 0) > 0.6 and (sg.get("avg_logprob") or 0) < -0.8:
                continue
            if (sg.get("compression_ratio") or 0) > 2.6:
                continue
            if len(prev) >= 2 and prev[-1] == tx and prev[-2] == tx:   # Whisper repitiendo lo mismo en bucle
                continue
            prev.append(tx)
            out.append([round(st + float(sg["start"]), 2), round(st + float(sg["end"]), 2), tx])
        chunks[key] = out
        LOG_STATS["whisper_sec"] += d
        cache_f.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    cache_f.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return load_fulltr(job)


def make_blocks(segs, a0, adur, size=720.0, overlap=60.0):
    """Parte la transcripcion en tramos de 12 min (con 1 min de solape para no cortar un momento en el borde)."""
    blocks, t, end = [], a0, a0 + adur
    while t < end - 5:
        b1 = min(end, t + size)
        part = [s for s in segs if s[1] > t and s[0] < b1]
        if part:
            blocks.append((t, b1, part))
        if b1 >= end:
            break
        t = b1 - overlap
    return blocks


def format_block(part, energy, a0, pool, b0, b1):
    rows = []
    for s0, s1, tx in part:
        e = energy_at(energy, s0, s1, a0)
        rows.append((s0, f"[{hms(s0)}] {tx}" + (f" (E{int(round(e))})" if e >= 5 else "")))
    for c in pool:
        t = c["t_peak"]
        if b0 <= t <= b1 and c.get("audio", 0) >= 6 and not any(abs((s0 + s1) / 2 - t) < 4 for s0, s1, _x in part):
            rows.append((t, f"[{hms(t)}] (sonido fuerte sin palabras, E{int(round(c['audio']))})"))
    rows.sort(key=lambda r: r[0])
    return f"Tramo del directo de {hms(b0)} a {hms(b1)}:\n" + "\n".join(r for _t, r in rows)


def parse_moments(arr, b0, b1, min_len, max_len, total):
    out = []
    for o in (arr if isinstance(arr, list) else []):
        if not isinstance(o, dict):
            continue
        st, en = parse_time(str(o.get("start", ""))), parse_time(str(o.get("end", "")))
        if st is None or en is None:
            continue
        st, en = max(st, b0), min(en, b1)
        if en <= st:
            continue
        if en - st < min_len:
            en = min(total, st + min_len)
        if en - st > max_len:
            en = st + max_len
        cat = o.get("category") if o.get("category") in ("risas", "terror", "polemica", "epico", "fail", "raro", "otro") else "otro"
        title = re.sub(r"\s+", " ", str(o.get("title", ""))).strip(" \"'“”")[:80]
        out.append({"start": st, "end": en, "cat": cat, "score": clamp(o.get("score"), 1, 10, 5),
                    "title": title, "reason": str(o.get("reason", ""))[:160],
                    "standalone": clamp(o.get("standalone"), 1, 10, None)})
    return out


def _overlap(a, b):
    ov = min(a["end"], b["end"]) - max(a["start"], b["start"])
    short = max(1.0, min(a["end"] - a["start"], b["end"] - b["start"]))
    return ov / short if ov > 0 else 0.0


_CONT_RE = re.compile(r"^\W*(y|e|o|u|pero|entonces|pues|o sea|es que|porque|por eso|eso|ese|esa|esto|asi que|así que|ademas|además|"
                      r"luego|despues|después|tambien|también|igual|and|but|so|then)\b", re.I)
FILLER_KEYS = ("bienvenid", "buenas a todos", "hola chat", "hola a todos", "gracias por estar", "gracias por venir", "ya vengo",
               "un segundo", "espérame", "esperame", "dame un momento", "voy al baño", "voy al bano", "me escuchan", "se escucha",
               "no se escucha", "hablo muy bajo", "reiniciando", "pantalla de carga", "cargando", "suscríbete", "suscribete",
               "sígueme", "sigueme", "las redes", "mi discord", "en el discord", "lo leo en el chat", "leyendo el chat")
RIGOR_THR = {"flexible": (4.5, 3.5), "normal": (5.5, 4.5), "estricto": (6.5, 5.5)}   # (análisis completo, solo audio)


def starts_mid_thought(text):
    """True si el texto parece empezar a media idea (depende de algo dicho antes)."""
    tx = str(text or "").strip()
    if len(tx) < 3:
        return False
    return bool(_CONT_RE.match(tx[:40])) or tx[0].islower()


def is_filler_moment(c):
    """Saludos, esperas, avisos de redes y problemas técnicos: casi nunca sirven como clip."""
    tr = (c.get("transcript") or "").lower()
    if not tr.strip():
        return False
    hits = sum(1 for k in FILLER_KEYS if k in tr)
    return hits >= 2 or (hits >= 1 and len(tr) < 160)


def extend_lead(segs, st, lead=CONTEXT_LEAD, gap=2.2):
    """Retrocede desde st por frases seguidas (pausa <= gap s) hasta `lead` s, parando en un inicio de frase claro."""
    prev = [x for x in segs if x[1] <= st + 0.3]
    new = st
    for s0, s1, tx in reversed(prev):
        if new - s1 > gap or st - s0 > lead:
            break
        new = s0
        if st - new >= 3.0 and not starts_mid_thought(tx):
            break
    return max(0.0, new - 0.4) if new < st else st


def moment_to_clip(m, segs, energy, a0, total, lead=CONTEXT_LEAD, max_len=120, tail=4.0):
    st, en = m["start"], m["end"]
    for s0, s1, _x in segs:             # no empezar a media frase
        if s0 - 0.3 <= st <= s1:
            if st - s0 <= 4:
                st = s0 - 0.4
            break
    for s0, s1, _x in segs:             # ni terminar a media frase
        if s0 <= en <= s1 + 0.3:
            if s1 - en <= tail:
                en = s1 + 0.8
            break
    st, en = max(0.0, st), min(total, en)
    first = next((x for x in segs if x[1] > st), None)
    lead_ext = False
    if lead and first and starts_mid_thought(first[2]):      # empieza a media idea: retrocede para dar contexto
        new_st = extend_lead(segs, st, lead)
        if new_st < st:
            new_st = max(new_st, en - float(max_len))
            lead_ext = new_st < st - 0.5
            st = min(st, new_st)
    inside = [x for x in segs if x[1] > st and x[0] < en]
    tr = " ".join(x[2] for x in inside)
    e_pk = energy_at(energy, st, en, a0)
    _cat, bonus = keyword_scan(tr)
    return {"t_peak": round(min(max(energy_peak(energy, st + 1, en - 1, a0), st + 0.8), en - 0.8), 1),
            "start": round(st, 1), "end": round(en, 1), "audio": round(e_pk, 1), "intensity": round(m["score"], 1),
            "voice": round(e_pk, 1), "voice_db": None, "visual": 0.0, "kw": bonus, "cat": m["cat"], "title": m["title"],
            "reason": m["reason"], "transcript": tr[:1500], "words": len(re.findall(r"\w+", tr)),
            "deep_score": m["score"], "snapped": True, "standalone": m.get("standalone"), "lead_ext": lead_ext}


CATEGORY_HINTS = {
    "podcast": "\nCATEGORÍA DEL STREAM: PODCAST / ENTREVISTA. Busca frases citables, opiniones fuertes, debates y discusiones, anécdotas completas con remate, "
               "confesiones, datos que sorprenden y respuestas graciosas. Prefiere tramos donde hay intercambio entre las personas. No elijas silencios ni muletillas.",
    "irl": "\nCATEGORÍA DEL STREAM: IRL (en la calle). Busca interacciones con desconocidos, situaciones inesperadas, reacciones del streamer, peleas, sustos, "
           "retos y momentos raros o graciosos de la vida real. Prefiere donde pasa algo, no solo caminar.",
    "chatting": "\nCATEGORÍA DEL STREAM: JUST CHATTING (charla con el chat). Busca historias con remate, opiniones polémicas, reacciones a videos o al chat, "
                "momentos de risa, confesiones y respuestas virales. Prefiere frases que funcionan solas, sin contexto previo.",
    "gaming": "\nCATEGORÍA DEL STREAM: JUEGOS. Busca jugadas épicas, clutch, fails graciosos, rabias, sustos y reacciones fuertes del streamer. "
              "La reacción del streamer pesa más que la jugada sola.",
    "react": "\nCATEGORÍA DEL STREAM: REACCIÓN A VIDEOS. Busca las reacciones más fuertes, comentarios graciosos y momentos donde el streamer opina con ganas.",
}


def _v61_aff(c, slug):
    """v6.1: multiplicador 0.75–1.25 según lo que sueles aprobar o descartar (1.0 si aún hay pocos datos)."""
    try:
        import v61 as _v
        return _v.affinity_factor(c, slug)
    except Exception:
        return 1.0


def _v61_hint(slug):
    try:
        import v61 as _v
        return _v.prefs_hint(slug or "")
    except Exception:
        return ""


def deep_candidates(job, low, a0, adur, rms, vrms, audio_pool, p, meta):
    """Analiza TODO el VOD: lo transcribe completo y la IA lee la charla entera para elegir los momentos que
    tienen sentido. El audio (gritos/risas) solo apoya. Devuelve candidatos con el mismo formato que detect_moments."""
    segs = transcribe_full(job, low, a0, adur, vrms, 56, 80)
    if not segs:
        raise RuntimeError("no se pudo transcribir nada del VOD")
    energy = energy_series(rms, vrms)
    clip_len = p["clip_len"]
    min_len = int(MIN_CLIP_S)                    # v4.9: mínimo 40 s
    max_len = int(MAX_CLIP_S)                    # v4.9: máximo 5 min
    no_limit = bool(p.get("no_limit", True))
    if no_limit:
        max_len = int(MAX_CLIP_S)
    lead_s = float(p.get("context") or 0) or CONTEXT_LEAD
    blocks = make_blocks(segs, a0, adur, overlap=(120.0 if no_limit else 60.0))
    k = int(max(3, min(8, math.ceil(p["n_clips"] * 3 / max(1, len(blocks))))))
    _dp = DEEP_PROMPT
    if no_limit:
        _dp = _dp.replace("Cada clip dura entre {min_len} y {max_len} segundos y no se solapa con los otros.",
                          "SIN LÍMITE DE DURACIÓN: cada clip dura lo que necesite para que se entienda y termine el remate, nunca cortes una historia, "
                          "discusión o jugada a la mitad (normalmente 40-120 s; más largo solo si el momento de verdad lo pide y no se hace pesado). "
                          "Mínimo {min_len} segundos. No se solapa con los otros.")
    system = (_dp.replace("{min_len}", str(min_len)).replace("{max_len}", str(max_len)).replace("{k}", str(k))
              + name_rules(p.get("streamer_name"), p.get("streamer_slug")) + _v61_hint(p.get("streamer_slug")))
    system += CATEGORY_HINTS.get(str(p.get("category") or ""), "")
    found, fails = [], 0
    _vtl = []
    if CAZ:          # v4.24: también MIRA el video (fotogramas de todo el directo), no solo escucha
        try:
            _vtl = CAZ.build_timeline(job, low, adur, lambda p_, t_: setp(job, p_, t_))
            if _vtl:
                job["log"].append(f"Miré el video del directo: {len(_vtl)} fotogramas descritos por la IA.")
                system += ("\nTambién recibes líneas «LO QUE SE VE» con fotogramas del video. Úsalas: prefiere momentos donde la imagen confirma la acción "
                           "y descarta tramos de pantalla de espera, pausa o chat solo. Si lo que se ve no tiene relación con lo que se dice, desconfía.")
        except Cancelled:
            raise
        except Exception as e:
            job["log"].append(f"No pude mirar el video del directo (sigo con audio y texto): {str(e)[:100]}")
    for bi, (b0, b1, part) in enumerate(blocks):
        if job["cancel"]:
            raise Cancelled()
        setp(job, 80 + 5 * bi / len(blocks), f"La IA está leyendo todo el VOD… tramo {bi + 1} de {len(blocks)}")
        text = format_block(part, energy, a0, audio_pool, b0, b1)
        if _vtl:
            text += CAZ.visual_lines(job, b0, b1)
        arr, err = None, None
        for attempt in range(2):
            try:
                arr = extract_json(call_ai(system, [{"type": "text", "text": text}], max_tokens=2500, timeout=150), "[")
                break
            except Cancelled:
                raise
            except Exception as e:
                err = e
                if ai_hint(str(e))[1]:
                    raise RuntimeError(ai_hint(str(e))[0])
                time.sleep(2 * (attempt + 1) if "429" not in str(e) else 20)
        if arr is None:
            fails += 1
            job["log"].append(f"La IA no pudo leer el tramo {bi + 1}: {str(err)[:100]}")
            continue
        found += parse_moments(arr, b0, b1, min_len, max_len, a0 + adur)
    if fails == len(blocks):
        raise RuntimeError("la IA no pudo leer ningún tramo")
    kept = []
    for m in sorted(found, key=lambda m: -m["score"]):       # quito repetidos (por el solape entre tramos)
        if all(_overlap(m, x) < 0.3 for x in kept):
            kept.append(m)
    cap = int(min(60, max(12, p["n_clips"] * 2)))
    cands = [moment_to_clip(m, segs, energy, a0, a0 + adur, lead=lead_s, max_len=max_len, tail=(10.0 if no_limit else 4.0)) for m in kept[:cap]]
    # unos pocos picos de audio muy fuertes que la IA no eligió (gritos sin palabras, sustos); luego los puntúa la IA con fotogramas
    extra, n_extra = [], max(2, p["n_clips"] // 4)
    for c in sorted(audio_pool, key=lambda c: -(c["audio"] + c.get("voice", 0))):
        if len(extra) >= n_extra:
            break
        if c["audio"] < 6.5 or c.get("voice", 0) < 5.5:
            continue
        if any(_overlap(c, x) > 0.2 for x in cands + extra):
            continue
        inside = [x for x in segs if x[1] > c["start"] and x[0] < c["end"]]
        c["transcript"] = " ".join(x[2] for x in inside)[:1500]
        c["words"] = len(re.findall(r"\w+", c["transcript"]))
        c["kw"] = keyword_scan(c["transcript"])[1]
        c["segs"] = [(round(x[0] - c["start"], 2), round(x[1] - c["start"], 2)) for x in inside][:40]
        extra.append(c)
    job["log"].append(f"Analicé el VOD completo: {len(segs)} frases transcritas, la IA eligió {len(cands)} momentos"
                      f" y sumé {len(extra)} picos de audio fuertes.")
    return cands + extra



def extract_frames(path, stamps, prefix, cwd, width=384):
    out = []
    for k, t in enumerate(stamps):
        name = f"{prefix}{k}.jpg"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1",
                            "-vf", f"scale='min({width},iw)':-2", "-q:v", "5", name], cwd=cwd, capture_output=True)
        if r.returncode == 0 and (cwd / name).exists():
            out.append((t, name))
    return out


def classify_with_ai(job, clips):
    """Fotogramas + datos a la IA, de 10 en 10 (una sola peticion con decenas de imagenes falla o sale floja)."""
    ok, last = 0, None
    if SENT and job.get("deep") and (job.get("settings") or {}).get("ai_review_doubtful", True):
        _doubt = [c for c in clips if SENT.doubtful(c)]       # v4.5 (57): la IA revisa solo los clips dudosos → menos cuota
        if len(_doubt) < len(clips):
            job["log"].append(f"Revisión de IA solo en {len(_doubt)} de {len(clips)} clips dudosos (ahorro de cuota).")
        clips = _doubt
    for b in range(0, len(clips), 10):
        if job.get("cancel"):
            raise Cancelled()
        try:
            _classify_batch(job, clips[b:b + 10])
            ok += 1
        except Cancelled:
            raise
        except Exception as e:
            last = e
            job["log"].append(f"La IA no pudo puntuar un lote de clips: {str(e)[:100]}")
    if not ok and last:
        raise last


def _classify_batch(job, clips):
    low = job["dir"] / job["low"]
    dur = job["meta"]["duration"]
    content = []
    for c in clips:
        d = c["end"] - c["start"]
        stats = {"i": c["i"], "time_in_vod": hms(job["base_offset"] + c["t_peak"]), "audio_pattern": c["cat"],
                 "audio_intensity": c["audio"], "visual_activity": c["visual"]}
        if c["transcript"]:
            stats["transcript"] = c["transcript"][:900]
            stats["begins_mid_thought"] = starts_mid_thought(c["transcript"])
        if c.get("deep_score") is not None and c.get("reason"):
            stats["editor_note"] = c["reason"]
        content.append({"type": "text", "text": "Candidate: " + json.dumps(stats, ensure_ascii=False)})
        for k, frac in enumerate((0.25, 0.55, 0.85)):
            name = f"cf_{c['i']}_{k}.jpg"
            t = min(dur - 0.2, c["start"] + d * frac)
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(low), "-frames:v", "1",
                                "-vf", "scale='min(384,iw)':-2", "-q:v", "6", name], cwd=job["dir"], capture_output=True)
            if r.returncode == 0 and (job["dir"] / name).exists():
                content.append(img_block(job["dir"] / name))
    content.append({"type": "text", "text": "Return the JSON array now."})
    _pp = job.get("params") or {}
    arr = extract_json(call_ai(CLASSIFY_PROMPT + name_rules(_pp.get("streamer_name"), _pp.get("streamer_slug")) + _v61_hint(_pp.get("streamer_slug")), content, max_tokens=4000), "[")
    by_i = {c["i"]: c for c in clips}
    for o in arr:
        c = by_i.get(o.get("i"))
        if not c:
            continue
        if o.get("category") in ("risas", "terror", "polemica", "epico", "fail", "raro", "otro"):
            c["cat"] = o["category"]
        c["title"] = str(o.get("title", ""))[:90]
        if c.get("deep_score") is None or not c.get("reason"):
            c["reason"] = str(o.get("reason", ""))[:160]
        sc = clamp(o.get("score"), 1, 10, None)
        if sc is not None:
            c["ai_score"] = sc
        sa = clamp(o.get("standalone"), 1, 10, None)
        if sa is not None:
            c["standalone_ai"] = sa


# ---------------------------------------------------------------- camara
def detect_facecam_ai(job):
    frame = job["dir"] / "facecam_frame.jpg"
    text = call_ai(FACECAM_PROMPT, [img_block(frame), {"type": "text", "text": "Return the JSON now."}], max_tokens=300)
    o = extract_json(text, "{")
    if not o.get("found"):
        return None
    x, y, w, h = (clamp(o.get(k), 0, 1, None) for k in ("x", "y", "w", "h"))
    # Más tolerante: cámaras grandes (hasta ~80%) o pequeñas (desde 4%)
    if None in (x, y, w, h) or w < 0.04 or h < 0.04 or w > 0.85 or h > 0.85:
        return None
    x, y = min(x, 1 - w), min(y, 1 - h)
    return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}


def _is_skin(r, g, b):
    if r < 60:
        return False
    cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
    return 77 <= cb <= 127 and 133 <= cr <= 173


def detect_facecam_edges(job, times):
    """Busca la cámara SIN IA: un rectángulo pegado a una esquina cuyos bordes se repiten en todos los fotogramas
    (el juego cambia, el marco de la cámara no) y que tiene piel de una persona dentro."""
    FW, FH = 320, 180
    low = job["dir"] / job["low"]
    frames = []
    for t in times:
        r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(low), "-frames:v", "1",
                            "-vf", f"scale={FW}:{FH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        if len(r.stdout) == FW * FH * 3:
            frames.append(r.stdout)
    if len(frames) < 4:
        return None
    grays = []
    for raw in frames:
        grays.append([(raw[i] * 3 + raw[i + 1] * 6 + raw[i + 2]) // 10 for i in range(0, FW * FH * 3, 3)])
    nf = len(grays)
    q = max(0, nf // 3)
    T = 10
    indv = [[0] * FW for _ in range(FH)]      # borde vertical persistente en (y, x)
    indh = [[0] * FW for _ in range(FH)]      # borde horizontal persistente
    for y in range(1, FH - 1):
        row = y * FW
        for x in range(1, FW - 1):
            gxs = sorted(abs(g[row + x + 1] - g[row + x - 1]) for g in grays)
            gys = sorted(abs(g[row + FW + x] - g[row - FW + x]) for g in grays)
            if gxs[q] >= T:
                indv[y][x] = 1
            if gys[q] >= T:
                indh[y][x] = 1
    # dilato 1 px para tolerar bordes suaves
    # columnas: prefijo en y para el indicador vertical dilatado
    colv = [[0] * (FH + 1) for _ in range(FW)]
    for x in range(FW):
        a = 0
        for y in range(FH):
            a += 1 if (indv[y][x] or (x > 0 and indv[y][x - 1]) or (x < FW - 1 and indv[y][x + 1])) else 0
            colv[x][y + 1] = a
    rowh = [[0] * (FW + 1) for _ in range(FH)]
    for y in range(FH):
        a = 0
        for x in range(FW):
            a += 1 if (indh[y][x] or (y > 0 and indh[y - 1][x]) or (y < FH - 1 and indh[y + 1][x])) else 0
            rowh[y][x + 1] = a

    def skin_ratio(x0, y0, x1, y1):
        tot = hit = 0
        for raw in frames[::max(1, nf // 6)]:
            for yy in range(y0, y1, 2):
                base = yy * FW * 3
                for xx in range(x0, x1, 2):
                    i = base + xx * 3
                    tot += 1
                    if _is_skin(raw[i], raw[i + 1], raw[i + 2]):
                        hit += 1
        return hit / float(max(1, tot))

    best = None
    for corner in ("tr", "tl", "br", "bl"):
        for cw in range(int(FW * 0.13), int(FW * 0.52), 2):
            for chh in range(int(FH * 0.18), int(FH * 0.60), 2):
                x0 = FW - cw if corner[1] == "r" else cw
                y1 = chh if corner[0] == "t" else FH - chh
                # línea vertical interior (x0) y horizontal interior (y1)
                if corner[0] == "t":
                    va, vb = 0, chh
                else:
                    va, vb = FH - chh, FH
                cov_v = (colv[x0][vb] - colv[x0][va]) / float(chh)
                if corner[1] == "r":
                    ha, hb = x0, FW
                else:
                    ha, hb = 0, x0
                cov_h = (rowh[y1][hb] - rowh[y1][ha]) / float(cw)
                sc = min(cov_v, cov_h)
                if sc >= 0.75 and (best is None or sc > best[0] + 0.02 or (abs(sc - best[0]) <= 0.02 and cw * chh > best[1] * best[2])):
                    best = (sc, cw, chh, corner, x0, y1)
    if not best:
        return None
    sc, cw, chh, corner, x0, y1 = best
    bx0, bx1 = (x0, FW) if corner[1] == "r" else (0, x0)
    by0, by1 = (0, y1) if corner[0] == "t" else (y1, FH)
    asp = (bx1 - bx0) / float(max(1, by1 - by0))
    # una cámara real tiene piel dentro o, si la luz es oscura, forma de cámara (4:3 a 16:9) y tamaño razonable;
    # así se descartan minimapas (cuadrados), barras y paneles.
    skin = skin_ratio(bx0 + 2, by0 + 2, bx1 - 2, by1 - 2)
    # movimiento dentro del recuadro: una camara en vivo cambia entre fotogramas; un menu o panel fijo no
    mt = mc = 0
    for ga, gb in zip(grays, grays[1:]):
        for yy in range(by0 + 2, by1 - 2, 2):
            for xx in range(bx0 + 2, bx1 - 2, 2):
                mt += abs(ga[yy * FW + xx] - gb[yy * FW + xx])
                mc += 1
    motion = mt / float(max(1, mc))
    area = ((bx1 - bx0) * (by1 - by0)) / float(FW * FH)
    live = motion >= 0.7 and 0.45 <= asp <= 2.4 and area <= 0.3
    squareish = 0.9 <= asp <= 1.25 and sc < 0.9      # minimapas y recuadros cuadrados del juego
    if skin < 0.025 and not (live and not squareish):
        return None
    w, h = (bx1 - bx0) / float(FW), (by1 - by0) / float(FH)
    inset = 0.006
    x = (1 - w + inset) if corner[1] == "r" else 0.0
    y = (1 - h + inset) if corner[0] == "b" else 0.0
    w, h = w - inset, h - inset
    return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}


def detect_facecam_basic(job, times):
    """Busca la camara sin IA: una esquina con mucho color de piel que se repite en varios fotogramas."""
    FW, FH = 192, 108
    low = job["dir"] / job["low"]
    frames = []
    for t in times:
        r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(low), "-frames:v", "1",
                            "-vf", f"scale={FW}:{FH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        if len(r.stdout) == FW * FH * 3:
            frames.append(r.stdout)
    if len(frames) < 2:
        return None
    rw, rh = int(FW * 0.36), int(FH * 0.44)
    regions = {"tl": (0, 0), "tr": (FW - rw, 0), "bl": (0, FH - rh), "br": (FW - rw, FH - rh)}
    cx0, cy0 = (FW - rw) // 2, (FH - rh) // 2
    counts = {}
    for name, (x0, y0) in list(regions.items()) + [("c", (cx0, cy0))]:
        grid = [[0] * rw for _ in range(rh)]
        for raw in frames:
            for yy in range(rh):
                base = ((y0 + yy) * FW + x0) * 3
                row = grid[yy]
                for xx in range(rw):
                    i = base + xx * 3
                    if _is_skin(raw[i], raw[i + 1], raw[i + 2]):
                        row[xx] += 1
        counts[name] = grid
    nf = len(frames)
    ratio = {k: sum(sum(1 for v in row if v) for row in g) / float(rw * rh * nf) for k, g in counts.items()}
    corner = max(regions, key=lambda k: ratio[k])
    if ratio[corner] < 0.04 or ratio[corner] < 1.6 * ratio["c"]:
        return None
    grid, (x0, y0) = counts[corner], regions[corner]
    need = max(1, math.ceil(0.5 * nf))
    pts = [(xx, yy) for yy in range(rh) for xx in range(rw) if grid[yy][xx] >= need] or \
          [(xx, yy) for yy in range(rh) for xx in range(rw) if grid[yy][xx] >= 1]
    if not pts:
        return None
    bx0, bx1 = min(p[0] for p in pts) + x0, max(p[0] for p in pts) + x0
    by0, by1 = min(p[1] for p in pts) + y0, max(p[1] for p in pts) + y0
    bw, bh = max(1, bx1 - bx0), max(1, by1 - by0)
    padx, pady = 0.7 * bw, 0.8 * bh
    if corner[1] == "r":
        left, right = bx0 - padx, FW
    else:
        left, right = 0, bx1 + padx
    if corner[0] == "b":
        top, bottom = by0 - pady, FH
    else:
        top, bottom = 0, by1 + pady
    left, right = max(0, left), min(FW, right)
    top, bottom = max(0, top), min(FH, bottom)
    w, h = (right - left) / FW, (bottom - top) / FH
    w, h = min(max(w, 0.16), 0.5), min(max(h, 0.2), 0.55)
    x = (1 - w) if corner[1] == "r" else 0.0
    y = (1 - h) if corner[0] == "b" else 0.0
    return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}


# ---------------------------------------------------------------- analisis completo
# Dos fuentes independientes: subida manual vs descarga de VOD.
# Así puedes subir un video a editar mientras otro trabajo descarga/analiza un link.
UPLOAD_SEM = threading.Semaphore(1)      # archivos que subes tú

# Sonidos creativos generados localmente (sin copyright, sin descargas)
SFX_CATALOG = []  # v4.3: sin efectos de sonido


def ensure_sfx_pack():
    """Genera MP3/WAV cortos con ffmpeg si no existen (pack creativo gratis) e instala el pack real Comment SFX."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    # definiciones: (id, ffmpeg filtergraph seconds)
    specs = {} if True else {
        "sfx_whoosh": ("anullsrc=r=44100:cl=mono", "sine=f=800:d=0.35,afade=t=in:d=0.02,afade=t=out:st=0.2:d=0.15,volume=0.35", 0.4),
        "sfx_pop": ("anullsrc=r=44100:cl=mono", "sine=f=220:d=0.08,afade=t=out:st=0.02:d=0.06,volume=0.5", 0.12),
        "sfx_blip": ("anullsrc=r=44100:cl=mono", "sine=f=1200:d=0.06,afade=t=out:st=0.02:d=0.04,volume=0.4", 0.1),
        "sfx_blup": ("anullsrc=r=44100:cl=mono", "sine=f=180:d=0.2,afade=t=in:d=0.02,afade=t=out:st=0.1:d=0.1,volume=0.45", 0.25),
        "sfx_click": ("anullsrc=r=44100:cl=mono", "sine=f=2000:d=0.03,afade=t=out:st=0.005:d=0.025,volume=0.35", 0.05),
        "sfx_boom": ("anullsrc=r=44100:cl=mono", "sine=f=60:d=0.35,afade=t=out:st=0.05:d=0.3,volume=0.55", 0.4),
        "sfx_riser": ("anullsrc=r=44100:cl=mono", "sine=f=200:d=0.8,afade=t=in:d=0.7,volume=0.3", 0.85),
        "sfx_sting": ("anullsrc=r=44100:cl=mono", "sine=f=440:d=0.15,sine=f=330:d=0.2,volume=0.4", 0.25),
        "sfx_air": ("anullsrc=r=44100:cl=mono", "anoisesrc=c=pink:d=0.3,afade=t=out:st=0.05:d=0.25,volume=0.2", 0.35),
        "sfx_notify": ("anullsrc=r=44100:cl=mono", "sine=f=880:d=0.12,sine=f=1320:d=0.15,volume=0.35", 0.3),
        "sfx_fail": ("anullsrc=r=44100:cl=mono", "sine=f=300:d=0.2,sine=f=180:d=0.25,volume=0.4", 0.3),
        "sfx_win": ("anullsrc=r=44100:cl=mono", "sine=f=523:d=0.1,sine=f=659:d=0.1,sine=f=784:d=0.15,volume=0.35", 0.4),
    }
    for sid, (src, filt, dur) in specs.items():
        out = ASSETS_DIR / f"{sid}.wav"
        if out.is_file() and out.stat().st_size > 200:
            continue
        try:
            cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", src, "-t", str(dur), "-af", filt, str(out)]
            subprocess.run(cmd, capture_output=True, timeout=15)
        except Exception:
            pass
    # Pack real Comment SFX: copiar WAVs embebidos / junto al script si faltan
    real_sfx = {} if True else {
        "sfx_switch": "switch.wav",
        "sfx_data_loading": "data_loading.wav",
        "sfx_reverb_hit": "reverb_hit.wav",
        "sfx_glitch_transition": "glitch_transition.wav",
        "sfx_gears": "gears.wav",
        "sfx_open_ui": "open_ui.wav",
        "sfx_success_ui": "success_ui.wav",
        "sfx_negative_glitch_1": "negative_glitch_1.wav",
        "sfx_negative_glitch_2": "negative_glitch_2.wav",
        "sfx_negative_glitch_3": "negative_glitch_3.wav",
        "sfx_macbook_keyboard": "macbook_keyboard.wav",
    }
    search_dirs = [
        BASE / "sfx_pack",
        BASE / "assets_seed",
        Path(__file__).resolve().parent / "sfx_pack",
        Path("/home/workdir/artifacts/sfx_extract"),
    ]
    for sid, fname in real_sfx.items():
        out = ASSETS_DIR / f"{sid}.wav"
        if out.is_file() and out.stat().st_size > 200:
            continue
        for d in search_dirs:
            srcp = d / fname
            if srcp.is_file() and srcp.stat().st_size > 200:
                try:
                    import shutil
                    shutil.copy2(srcp, out)
                except Exception:
                    pass
                break
    # Assets por defecto
    seed_map = {
    }
    seed_dirs = [
        BASE / "assets_seed",
        BASE / "assets",  # recursos incluidos en el paquete de SmClips
        Path("/home/workdir/artifacts/smclips_assets"),
        Path("/home/workdir/attachments"),
        BASE,
    ]
    for dest_name, candidates in seed_map.items():
        dest = ASSETS_DIR / dest_name
        if dest.is_file() and dest.stat().st_size > 200:
            continue
        for d in seed_dirs:
            for c in candidates:
                sp = d / c
                if sp.is_file() and sp.stat().st_size > 200:
                    try:
                        import shutil
                        shutil.copy2(sp, dest)
                    except Exception:
                        pass
                    break
            if dest.is_file():
                break


DOWNLOAD_SEM = threading.Semaphore(2)    # hasta 2 VOD en paralelo (multi-stream más rápido)
ANALYSIS_LOCK = DOWNLOAD_SEM             # alias por compatibilidad con código viejo
TRACK_PROMPT = ("You see {k} frames in time order from a horizontal livestream clip that will be cropped to vertical 9:16 around one horizontal "
                "position that moves over time. For each frame return the horizontal position (0 = far left, 1 = far right) of the center of the "
                "most important thing: the streamer's face if there is one, otherwise the main action. Return ONLY JSON {\"x\": [{k} numbers]}.")


def ai_track_x(job, src, ss, dur, n, W, H, sw, sh):
    jd = job["dir"]
    k = int(min(8, max(3, dur // 4)))
    stamps = [dur * (i + 0.5) / k for i in range(k)]
    blocks = []
    for i, t in enumerate(stamps):
        pth = jd / f"track_{n}_{i}.jpg"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{ss + t:.2f}", "-i", str(jd / src), "-frames:v", "1",
                            "-vf", "scale=512:-2", str(pth)], capture_output=True)
        if r.returncode != 0 or not pth.exists():
            return None
        blocks += [{"type": "text", "text": f"Frame {i + 1}"}, img_block(pth)]
    text = call_ai(TRACK_PROMPT.replace("{k}", str(k)), blocks + [{"type": "text", "text": "Return the JSON now."}], 200)
    xs = extract_json(text, "{").get("x")
    if not isinstance(xs, list) or len(xs) != k:
        return None
    xs = [clamp(v, 0, 1, 0.5) for v in xs]
    sm = [sum(xs[max(0, i - 1):i + 2]) / len(xs[max(0, i - 1):i + 2]) for i in range(k)]
    cwf = min(1.0, (W / H) * (sh / sw))

    def conv(fx):
        left = min(max(fx - cwf / 2, 0.0), 1.0 - cwf)
        return left / (1.0 - cwf) if cwf < 0.999 else 0.5
    return [(0.0, conv(sm[0]))] + [(stamps[i], conv(sm[i])) for i in range(k)] + [(dur, conv(sm[-1]))]



def clip_safety(c):
    """soft = apto redes; hard = lenguaje fuerte / riesgo para Reels."""
    tr = str(c.get("transcript") or "")
    words = re.findall(r"\w+", tr.lower())
    hits = 0
    for w in words:
        try:
            if _PROF.match(_norm_word(w)):
                hits += 1
        except Exception:
            pass
    if hits >= 2 or (hits >= 1 and len(words) < 18):
        return "hard"
    return "soft"


def estimate_music_risk(c):
    """0..1: mucho volumen y poca voz → posible música de fondo (riesgo copyright)."""
    a = float(c.get("audio") or 0)
    v = float(c.get("voice") or 0)
    w = int(c.get("words") or 0)
    if a >= 6.5 and v <= 4.0 and w < 8:
        return min(1.0, 0.45 + (a - v) * 0.08)
    if a >= 7.5 and v < a - 2.5:
        return min(1.0, 0.35 + (a - v) * 0.06)
    return 0.0


def maybe_tag_debate(c):
    """Marca debates/peleas por keywords + voz alta."""
    tr = (c.get("transcript") or "").lower()
    keys = ("cállate", "callate", "estás loco", "estas loco", "mentira", "pelea", "discut", "respétame", "respetame",
            "qué te pasa", "que te pasa", "no me jodas", "idiota", "tonto", "payaso", "te reporto")
    hits = sum(1 for k in keys if k in tr)
    voice = float(c.get("voice") or 0)
    if hits >= 2 or (hits >= 1 and voice >= 6.5):
        c["debate"] = True
        if c.get("cat") in ("otro", "risas", None, ""):
            c["cat"] = "polemica"
        c["intensity"] = min(10.0, float(c.get("intensity") or 5) + 0.8)
    else:
        c["debate"] = False
    return c


def dedupe_clips(ranked):
    """Quita momentos repetidos por solape de tiempo, picos cercanos o contenido muy parecido."""
    kept = []
    for c in ranked:
        dup = False
        for k in kept:
            ov = min(c["end"], k["end"]) - max(c["start"], k["start"])
            short = max(1.0, min(c["end"] - c["start"], k["end"] - k["start"]))
            if (ov > 0 and ov / short > 0.28) or abs(c.get("t_peak", 0) - k.get("t_peak", 1e9)) < 18:
                dup = True
                break
            try:
                if clip_similarity(c, k) >= 0.55:
                    dup = True
                    break
            except Exception:
                pass
        if not dup:
            kept.append(c)
    return kept


SIM_WARN = 0.45   # a partir de este parecido (0..1) se avisa


def _noaccent(t):
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    return "".join(ch for ch in t if not unicodedata.combining(ch))


_SIM_STOP = {}


def _sim_tokens(text):
    if not _SIM_STOP:
        extra = "pero porque entonces bueno vale pues eso esto asi tipo como hay son era ese esa aqui ahi esta estan".split()
        _SIM_STOP["s"] = {_noaccent(w) for w in list(TITLE_STOP) + extra}
    return [w for w in re.findall(r"[a-zñ0-9]{3,}", _noaccent(text)) if w not in _SIM_STOP["s"]]


def _cos(a, b):
    num = sum(a[w] * b[w] for w in a if w in b)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def clip_similarity(a, b):
    """Parecido 0..1 entre dos clips: lo que se dice (transcripción) pesa más que el título; si están pegados en el
    stream y son de la misma categoría suma un poco (suele ser la misma escena)."""
    ta, tb = Counter(_sim_tokens(a.get("transcript"))), Counter(_sim_tokens(b.get("transcript")))
    tr = _cos(ta, tb) if sum(ta.values()) >= 8 and sum(tb.values()) >= 8 else None
    na, nb = _noaccent(a.get("title")).strip(), _noaccent(b.get("title")).strip()
    ti = None
    if na and nb:
        wa, wb = set(_sim_tokens(na)), set(_sim_tokens(nb))
        jac = len(wa & wb) / float(len(wa | wb)) if (wa or wb) else 0.0
        ti = max(difflib.SequenceMatcher(None, na, nb).ratio(), jac)
    if tr is not None and ti is not None:
        sim = 0.7 * tr + 0.3 * ti
    elif tr is not None:
        sim = tr
    elif ti is not None:
        sim = 0.8 * ti          # solo títulos: menos fiable, hay que parecerse más para avisar
    else:
        return 0.0
    if a.get("cat") == b.get("cat") and abs((a.get("t_peak") or 0) - (b.get("t_peak") or 1e9)) < 90:
        sim += 0.1
    return min(1.0, sim)



def fill_clip_packs(job, clips):
    """Genera caption + hashtags por clip (batch IA). Guarda en cada clip: caption, hashtags."""
    if not clips or not has_llm():
        for c in clips:
            c.setdefault("caption", c.get("title") or "")
            c.setdefault("hashtags", ["kick", "streamer", "fyp", "clips"])
        return
    payload = []
    for c in clips:
        payload.append({"i": c.get("i"), "title": c.get("title") or "", "category": c.get("cat") or "otro",
                        "transcript": (c.get("transcript") or "")[:400]})
    try:
        text = call_ai(CAPTION_PROMPT + name_rules((job.get("params") or {}).get("streamer_name"),
                                                       (job.get("params") or {}).get("streamer_slug")),
                           [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                           max_tokens=2200, timeout=120)
        arr = extract_json(text, "[")
        by = {int(o.get("i")): o for o in (arr or []) if isinstance(o, dict) and o.get("i") is not None}
        for c in clips:
            o = by.get(c.get("i")) or {}
            cap = re.sub(r"\s+", " ", str(o.get("caption") or c.get("title") or "")).strip()[:120]
            tags = o.get("hashtags") if isinstance(o.get("hashtags"), list) else []
            tags = [re.sub(r"^#", "", str(t).lower())[:30] for t in tags if str(t).strip()][:6]
            if len(tags) < 3:
                extra = list((job.get("settings") or {}).get("default_hashtags") or []) + ["kick", "fyp", "clips", str(c.get("cat") or "stream")]
                tags = list(dict.fromkeys(tags + [re.sub(r"^#", "", str(t).lower()) for t in extra]))[:6]
            tpl = (job.get("settings") or {}).get("caption_tpl") or ""
            if tpl and "{titulo}" in tpl:
                cap = tpl.replace("{titulo}", cap).replace("{streamer}", str((job.get("params") or {}).get("streamer_name") or ""))[:120]
            c["caption"], c["hashtags"] = cap, tags
    except Exception as e:
        job["log"].append(f"No pude generar captions/hashtags: {str(e)[:100]}")
        for c in clips:
            c.setdefault("caption", c.get("title") or "")
            c.setdefault("hashtags", ["kick", "fyp", "clips"])


def annotate_ranking(clips):
    """Pone a cada clip su lugar (rank 1 = el mejor) y la lista 'similar' con los clips que se le parecen mucho.
    better=True significa que el OTRO clip tiene mejor nota (este es el candidato a sobrar)."""
    clips = [c for c in clips if isinstance(c, dict)]
    ranked = sorted(clips, key=lambda c: -(c.get("intensity") or 0))
    for k, c in enumerate(ranked):
        c["rank"] = k + 1
        c["similar"] = []
    for a, b in itertools.combinations(ranked, 2):      # a siempre tiene mejor nota que b
        sm = clip_similarity(a, b)
        if sm >= SIM_WARN:
            pct = int(round(sm * 100))
            a["similar"].append({"i": b.get("i"), "pct": pct, "better": False})
            b["similar"].append({"i": a.get("i"), "pct": pct, "better": True})
    for c in clips:
        c["similar"].sort(key=lambda x: -x["pct"])
    return clips


def load_feedback():
    try:
        return json.loads((DATA / "feedback.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


VOTES_FILE = DATA / "votes.json"


def load_votes():
    try:
        v = json.loads(VOTES_FILE.read_text(encoding="utf-8"))
        return v if isinstance(v, list) else []
    except Exception:
        return []


def save_vote(v):
    with CFG_LOCK:
        lst = load_votes()
        lst.append(v)
        VOTES_FILE.write_text(json.dumps(lst[-800:], ensure_ascii=False), encoding="utf-8")


def cat_weight(cat):
    f = load_feedback().get(cat or "otro") or {}
    up, down = f.get("up", 0), f.get("down", 0)
    return 1.0 + 0.25 * (up - down) / (up + down + 4)


NOTIFS = deque(maxlen=30)   # ultimos avisos: el navegador los lee en /api/notifications


APP_POLL = [0.0]   # ultima vez que la app del celular (APK) pidio los avisos


def notify(title, text, key="smclips", force=False, url="", image=""):
    """Aviso web/APK + termux-notification más limpio (título corto, sin JSON de errores)."""
    if not force and load_config().get("notify", True) is False:
        return False
    # Limpia mensajes técnicos feos para la notificación del sistema
    clean_title = re.sub(r"\s+", " ", str(title or "SmClips")).strip()[:60]
    clean_text = re.sub(r"\s+", " ", str(text or "")).strip()
    # No mostrar JSON crudo ni stacks en la notificación
    if "{" in clean_text and "error" in clean_text.lower():
        if "credits" in clean_text.lower() or "no credits" in clean_text.lower():
            clean_text = "OpenAI sin créditos. Revisa la clave o el saldo."
        elif "API key" in clean_text or "scoped" in clean_text.lower() or "invalid_request" in clean_text:
            clean_text = "La clave de la IA es inválida o no tiene permiso. Revísala en Ajustes → Claves de IA."
        elif "got 4" in clean_text or "arguments" in clean_text:
            clean_text = "Error interno corregible. Pulsa Reanudar o vuelve a intentar."
        else:
            clean_text = "Hubo un problema al analizar. Abre SmClips para ver el detalle."
    clean_text = clean_text[:160]
    NOTIFS.append({"ts": now(), "title": clean_title, "text": clean_text, "native": False,
                   "tag": key, "url": url, "force": bool(force), "image": image or ""})
    logx("info", "sistema", f"Aviso: {clean_title} — {clean_text}")
    termux_ok = False
    try:
        tn = shutil.which("termux-notification")
        if tn:
            # Título siempre con marca SmClips; contenido corto y legible
            t_title = clean_title if clean_title.lower().startswith("smclips") else f"SmClips · {clean_title}"
            cmd = [tn, "--id", re.sub(r"[^A-Za-z0-9_.-]", "", str(key))[:40] or "smclips",
                   "--title", t_title[:65],
                   "--content", clean_text or "Toca para abrir",
                   "--priority", "high",
                   "--group", "smclips"]
            # Imagen del logo si existe (Termux:API --image)
            img = image
            if img and Path(img).is_file():
                cmd += ["--image", str(img)]
            # Botón abrir app / URL local
            try:
                port = int(load_config().get("port") or PORT)
            except Exception:
                port = PORT
            open_url = url if url and str(url).startswith("http") else f"http://127.0.0.1:{port}/{(url or '').lstrip('/')}"
            cmd += ["--action", f"am start -a android.intent.action.VIEW -d {open_url}"]
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            termux_ok = True
    except Exception:
        termux_ok = False
    app_ok = now() - APP_POLL[0] < 30
    return app_ok or termux_ok


def a_name(n):
    """«a Carlos Gato» / «al Cuque» (junta «a» + «el»)."""
    n = re.sub(r"\s+", " ", str(n or "")).strip()
    m = re.match(r"(?i)^el\s+(.+)$", n)
    return ("al " + m.group(1)) if m else ("a " + n)


def mid_name(n):
    """Nombre para el medio de una frase: «El Cuque» -> «el Cuque»."""
    n = re.sub(r"\s+", " ", str(n or "")).strip()
    return ("el " + n[3:]) if n.lower().startswith("el ") else n



# cache avatar de Kick (misma fuente que «Clips de hoy»)
_KICK_CH_CACHE = {}
_KICK_CH_TS = {}


def kick_channel_info(slug, ttl=3600):
    """Nombre + avatar del canal en Kick (profile_pic), sin subir logo a mano."""
    slug = re.sub(r"^https?://(?:www\.)?kick\.com/", "", str(slug or "").strip().strip("@"), flags=re.I).split("/")[0]
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,50}", slug or ""):
        return {"slug": "", "name": "", "avatar": ""}
    key = slug.lower()
    now_t = time.time()
    if key in _KICK_CH_CACHE and (now_t - _KICK_CH_TS.get(key, 0)) < ttl:
        return dict(_KICK_CH_CACHE[key])
    out = {"slug": slug, "name": slug, "avatar": "", "live": False}
    try:
        from curl_cffi import requests as cr
        headers = {"Accept": "application/json", "Referer": "https://kick.com/", "User-Agent": "Mozilla/5.0"}
        resp = cr.get(f"https://kick.com/api/v2/channels/{urllib.parse.quote(slug)}",
                      impersonate="chrome", timeout=15, headers=headers)
        if resp.status_code == 200:
            channel = resp.json()
            out["live"] = bool(isinstance(channel, dict) and channel.get("livestream"))
            if isinstance(channel, dict):
                ch = channel.get("user") or channel.get("channel") or channel
                if isinstance(ch, dict):
                    out["name"] = str(ch.get("username") or ch.get("slug") or ch.get("name") or slug)
                    out["avatar"] = str(ch.get("profile_pic") or ch.get("profile_picture") or ch.get("avatar") or "")
                    # a veces el avatar está en channel.user
                    if not out["avatar"] and isinstance(channel.get("user"), dict):
                        u = channel["user"]
                        out["avatar"] = str(u.get("profile_pic") or u.get("profilepic") or u.get("avatar") or "")
    except Exception:
        pass
    _KICK_CH_CACHE[key] = dict(out)
    _KICK_CH_TS[key] = now_t
    return out


def kick_slug(url):

    m = re.search(r"kick\.com/([A-Za-z0-9_.-]+)", str(url or ""))
    s = m.group(1) if m else ""
    return "" if s.lower() in ("video", "videos", "categories") else s


def name_rules(name="", slug=""):
    """Reglas para que la IA use el nombre del streamer y hable como la gente, no como un manual."""
    txt = ("\nSobre el protagonista: nunca escribas «el streamer», «el creador» ni «el youtuber». Habla como se habla en la calle, "
           "sin palabras formales ni de manual (nada de «mediante», «reacción», «respuesta», «sorprendido»): mejor «se quedó mudo», "
           "«no se lo esperaba», «le respondió bien feo».")
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if name:
        txt += (f"\nEl protagonista del directo se llama «{name}» (así le dicen sus seguidores). Úsalo en el título cuando el clip sea sobre él, "
                f"tal cual, sin cambiarlo. Ejemplos de tono con su nombre: «{name} no se esperaba esto», "
                f"«Los seguidores le tiran la buena {a_name(name)}», «{name} se quedó mudo con lo que le dijeron». "
                "No los copies: son solo una guía; adáptalos a lo que pasa en el clip.")
    elif slug:
        txt += (f"\nEl canal se llama «{slug}». Si es un apodo escrito todo junto, dilo como lo diría la gente (por ejemplo «ELKukehumor» -> «El Kuke»). "
                "En los fotogramas a veces sale el nombre del canal: úsalo.")
    return txt


def plural(n, uno, varios):
    return f"{n} {uno if n == 1 else varios}"


def fmt_dur(sec):
    sec = int(max(0, sec))
    if sec < 90:
        return f"{sec} s"
    if sec < 3600:
        return f"{round(sec / 60)} min"
    return f"{sec // 3600} h {round(sec % 3600 / 60)} min"


def ai_hint(msg):
    """Explica en cristiano los errores de las APIs de IA. Devuelve (texto, es_fatal): fatal = no tiene sentido seguir llamando."""
    m = str(msg or "").lower()
    if "credit balance" in m or "billing" in m or "insufficient_quota" in m or "exceeded your current quota" in m or "insufficient balance" in m or " 402" in m:
        return "Se acabó el saldo de la API de IA: recarga en Plans & Billing y vuelve a intentar.", True
    if "401" in m or "invalid x-api-key" in m or "incorrect api key" in m or "authentication" in m:
        return "La clave de la API no es válida (error 401): revísala en Ajustes.", True
    if "429" in m or "rate_limit" in m or "overloaded" in m or "529" in m:
        return "La IA está saturada o llegaste al límite por minuto: espera unos minutos.", False
    if "timed out" in m or "timeout" in m:
        return "La IA tardó demasiado en responder.", False
    return "", False


def analysis_notice(job, top):
    """Aviso de "análisis listo": cuántos clips, el mejor y cuánto tardó."""
    n = len(top)
    best = max(top, key=lambda c: c.get("intensity") or 0) if top else None
    parts = []
    if best and best.get("title"):
        parts.append(f"Mejor: «{str(best['title'])[:48]}»")
        if best.get("intensity"):
            parts[-1] += f" ({min(10, round(best['intensity']))}/10)"
    strong = sum(1 for c in top if (c.get("intensity") or 0) >= 7)
    if strong and n > 1:
        parts.append(f"{strong} con nota alta")
    parts.append(("Leí todo el VOD" if job.get("deep") else "Analicé el audio") + f" en {fmt_dur(now() - job['created'])}")
    return (f"🎬 {plural(n, 'clip listo', 'clips listos')} para revisar", " · ".join(parts))


LANGS = {"en": "English", "pt": "Portuguese", "fr": "French", "it": "Italian", "de": "German"}
FOCUS_PROMPT = ("You see 3 frames from a horizontal livestream clip that will be cropped to vertical 9:16 around ONE horizontal position. "
                "Return the horizontal position (0 = far left, 1 = far right) of the center of the most important thing to keep in frame: "
                "the streamer's face if a person is the focus, otherwise the main action. Return ONLY JSON like {\"x\": 0.5}.")


def translate_cap(cap, lang):
    words = cap.get("words") or []
    lines, cur = [], []
    for w in words:
        if cur and (w["start"] - cur[-1]["end"] > 0.7 or len(cur) >= 8):
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    if not lines:
        return cap
    texts = [" ".join(w["word"] for w in ln) for ln in lines]
    out = call_ai(f"Translate each subtitle line to {LANGS[lang]}. Keep the meaning, short and natural. "
                      f"Return ONLY a JSON array with exactly {len(texts)} strings, same order.", json.dumps(texts, ensure_ascii=False), 2500)
    arr = extract_json(out, "[")
    if not isinstance(arr, list) or len(arr) != len(texts):
        return cap
    ew = []
    for ln, t in zip(lines, arr):
        toks, a, b = str(t).split(), ln[0]["start"], ln[-1]["end"]
        if not toks or b <= a:
            continue
        step = (b - a) / len(toks)
        ew += [{"word": tk, "start": a + k * step, "end": a + (k + 1) * step} for k, tk in enumerate(toks)]
    return {"words": ew} if ew else cap


def ai_focus_x(job, src, ss, dur, n):
    jd = job["dir"]
    blocks = []
    for k, f in enumerate((0.2, 0.5, 0.8)):
        pth = jd / f"focus_{n}_{k}.jpg"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{ss + dur * f:.2f}", "-i", str(jd / src), "-frames:v", "1",
                            "-vf", "scale=512:-2", str(pth)], capture_output=True)
        if r.returncode == 0 and pth.exists():
            blocks.append(img_block(pth))
    if not blocks:
        return None
    text = call_ai(FOCUS_PROMPT, blocks + [{"type": "text", "text": "Return the JSON now."}], 120)
    return clamp(extract_json(text, "{").get("x"), 0, 1, None)


def make_thumb(job, c):
    """Imagen de portada del clip (un fotograma). Si ya existe no hace nada. Devuelve True si hay miniatura."""
    try:
        jd = job["dir"]; name = f"thumb_{c['i']}.jpg"
        if (jd / name).exists():
            c["thumb"] = name; return True
        src = jd / str(job.get("low") or "")
        if not src.is_file():
            return False
        a, b = float(c.get("start") or 0), float(c.get("end") or 0)
        t = a + max(0.3, min((b - a) * 0.3, 20)) if b > a else 0.5
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1",
                        "-vf", "scale='min(480,iw)':-2", "-q:v", "5", name], cwd=jd, capture_output=True, timeout=60)
        c["thumb"] = name if (jd / name).exists() else ""
        return bool(c["thumb"])
    except Exception:
        return False


def backfill_thumbs():
    """Trabajos viejos o cortes del directo sin miniatura: se las crea en segundo plano."""
    for j in list(JOBS.values()):
        try:
            ch = False
            for c in j.get("clips") or []:
                if not c.get("thumb") and make_thumb(j, c):
                    ch = True
            if ch:
                save_job(j)
        except Exception:
            pass


def manual_job(job):
    p = job["params"]
    try:
        job["status"] = "running"
        # Vídeo subido por el usuario: no ejecutar análisis de VOD ni IA de cámara.
        # Solo se prepara el formato reproducible que necesita la vista previa/editor.
        setp(job, 20, "Abriendo tu vídeo…")
        job["base_offset"] = 0
        low, meta = make_playable(job, p["file_name"])
        job["low"], job["meta"], job["has_audio"] = low, meta, meta["has_audio"]
        end = round(min(meta["duration"], NOLIMIT_MAX), 1)
        job["clips"] = [{"i": 0, "start": 0.0, "end": end, "t_peak": round(end / 2, 1), "cat": "otro", "intensity": 10.0, "audio": 0,
                         "title": (job.get("label") or "Mi video")[:40], "why": "Vídeo listo para editar"}]
        job["facecam"] = None
        job["facecam_src"] = "manual"
        make_thumb(job, job["clips"][0])
        job["status"] = "ready"
        setp(job, 100, "Listo para editar")
        save_job(job)
        notify("Listo para editar", job.get("label") or "Tu video", key=f"smclips-m-{job['id'][:6]}", url="/#job=" + job["id"])
    except Exception as e:
        job["status"], job["error"] = "error", str(e)[:300]
        save_job(job)


AUTO_DRAFT = False         # al terminar el análisis, saca borradores rápidos (720p, ligeros) de todos; el render bueno solo al «Guardar clip»
AUTO_RENDER_ALL = False   # False: no se renderiza todo; tú editas y solo lo que guardes se renderiza
KICK_LOGO_ON = True      # logo blanco de Kick abajo (reemplaza el badge /usuario y la URL en texto)
KICK_LOGO_W = 0.32       # ancho del logo: 32 por ciento del ancho del video (más pequeño, sin cortarse en los bordes)
KICK_LOGO_MAXW = 0.45    # tope: ningún logo pasa del 45 por ciento del ancho, aunque el ajuste «tamaño del logo» esté muy alto
KICK_LOGO_Y = 0.86       # centro del logo: 86 por ciento del alto (abajito, sin pegarse al borde)
KICK_LOGO_OVERLAP = -0.10  # negativo = el logo queda DEBAJO del video, con un huequito (10% de su alto); positivo lo montaría sobre el borde del video
KICK_LOGO_BOTTOM = 0.80   # alto (fracción) donde termina el video si el layout no tiene tarjeta (igual que la plantilla solo: SOLO_Y+SOLO_H)
SOLO_W, SOLO_H, SOLO_Y = 0.98, 0.60, 0.20   # plantilla Solo cámara: video redondeado grande al centro (fracciones de 1080x1920); título arriba, logo abajo
SOLO_TITLE_C = 0.12   # centro del título en Solo cámara (fracción del alto): en el hueco de arriba, debajo de la zona de la interfaz de TikTok
_KICK_WHITE_B64 = "iVBORw0KGgoAAAANSUhEUgAAAaQAAACxCAYAAACLIMmpAACW/klEQVR42u39TaxlW7YeBI5vrn1OxP2LePlIpXCaRz3LpFySJTqJ5VJBldIS1UFANShbUKoWDRq0aJRU9HyfqkXDElI1qoOw5A6S3SuJQlUIXoIECJVTgORnfh6US5V2Yh7PZEbc9L0R5+w1Pxpr/nxjzLn3OXtHnJM37TVTkTfi/Oy911pzjp9vjPF9Zvva1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va1772ta997Wtf+9rXvva1r33ta1/72te+9rWvfe1rX/va17729W1YJLHfhX3tyy98wIFafi0uEFif0cikC+8pzIy/SrsIIF9hSNOvyf7OAPhtffY//vGP7Uc/+hHt7/118T77gPv698V++xbdm/r+fIrnv0ej+9rXvva125tfyTpceqMB8G/91b/16YvffvFP3NzcLCT54sWLfDweebADyyvSzLJ4UPQ3POBoRzvYwY52tMPhQDNLRzvCjkYz4+Fw4PF4hB0OsONRI/J8OByymfF43F7DDgYzS8fjMZkZ13XFsiwGAPf39+9//vnn/wmAb+pnf6oNCIDv3r37EyT/YTNbzSwdDgcc++enmVm5tvp3Ox6PLboo96ZmTfU+pMPhkMrPZf2eRifHo+Eg96J8n8fjEYfDAe/fv09mZsuyHA9m90ezJef8888+++wnl1zjL37xi998efPyf7Pamhcu2Q7GxYxHcnvmB6MdzepeOB6PC4C0LAvNjjwe23XpvaCZ4XA4JDse03G7N/l4PBqAg5klkmu5r+3n65+6l8pKJTNevvnmm7/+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"


def _norm_slug(x):
    return re.sub(r"[^a-z0-9]", "", str(x or "").lower())


def kick_logo_list():
    v = load_config().get("kick_logo_slugs") or []
    if isinstance(v, str):
        v = re.split(r"[,\n;]+", v)
    return [x for x in (_norm_slug(i) for i in v) if x]


def kick_logo_for(job):
    """True si el streamer de este trabajo está en tu lista de «Logo de Kick»."""
    if not KICK_LOGO_ON:
        return False
    wl = set(kick_logo_list())
    if not wl:
        return False
    p = job.get("params") or {}
    cands = [p.get("streamer_slug"), p.get("streamer"), p.get("streamer_name")]
    try:
        cands.append(kick_slug(p.get("url") or ""))
    except Exception:
        pass
    return any(_norm_slug(c) in wl for c in cands if c)


def kick_logo_path():
    """Logo blanco de Kick (PNG con transparencia). Se escribe en assets la primera vez."""
    try:
        f = ASSETS_DIR / "kick_white.png"
        if not f.is_file():
            ASSETS_DIR.mkdir(parents=True, exist_ok=True)
            f.write_bytes(base64.b64decode(_KICK_WHITE_B64))
        return f
    except Exception:
        return None


def gallery_dir():
    """Carpeta DCIM del celular (la galería la muestra sin más); si no se puede, Download. Sin subcarpeta SmClips ni Movies, para no duplicar.
    Devuelve None si el celular no dio permiso de almacenamiento."""
    if IS_WIN:
        try:
            d = Path.home() / "Videos" / "SmClips"
            d.mkdir(parents=True, exist_ok=True)
            return d
        except Exception:
            return None
    for base in (Path.home() / "storage" / "dcim", Path("/sdcard/DCIM"), Path("/storage/emulated/0/DCIM"),
                 Path.home() / "storage" / "downloads", Path("/sdcard/Download"), Path("/storage/emulated/0/Download")):
        try:
            if base.exists() and os.access(base, os.W_OK):
                return base
        except Exception:
            continue
    return None


def export_path(job, e):
    """Dónde está el archivo de un clip exportado: galería si ya se movió allá, si no la carpeta del trabajo."""
    g = e.get("gpath")
    if g and os.path.exists(g):
        return Path(g)
    return job["dir"] / e["file"]


def media_scan(path):
    """Avisa a Android para que el video aparezca en la galería (con Termux:API o por broadcast)."""
    for cmd in (["termux-media-scan", str(path)],
                ["am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE", "-d", "file://" + str(path)]):
        try:
            subprocess.run(cmd, capture_output=True, timeout=15)
            return
        except Exception:
            continue


def deliver_to_gallery(job, sub):
    """MUEVE el clip editado a Download (sale en la galería; no deja copia en la carpeta del trabajo)."""
    d = gallery_dir()
    if not d:
        sub["log"].append("No pude guardar en la galería (falta permiso: ejecuta termux-setup-storage). El clip queda en la app.")
        return
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", sub.get("title") or "clip").strip("_")[:40] or "clip"
    dest = d / f"{safe}_{job['id'][:6]}_{sub['n']}.mp4"
    shutil.move(str(job["dir"] / sub["file"]), str(dest))
    sub["gpath"] = str(dest)
    media_scan(dest)


def discard_clip_files(job, i):
    """v4.15: al descartar un clip en la revisión se cancela su render y se borran sus archivos (borrador, vista previa, descarga anticipada).
    Se conserva solo lo que ya mandaste a la galería y los datos del clip (corte y miniatura, casi no pesan) para poder recuperarlo."""
    freed = 0
    for e in list(job.get("exports", [])):
        if e.get("i") != i:
            continue
        if e.get("status") in ("queued", "running"):
            e["cancel"] = True
            if e.get("proc"):
                try:
                    e["proc"].terminate()
                except Exception:
                    pass
        if e.get("gpath"):          # ya está en tu galería: no se toca
            continue
        if e.get("file"):
            try:
                pth = job["dir"] / e["file"]
                freed += pth.stat().st_size if pth.exists() else 0
                pth.unlink(missing_ok=True)
            except Exception:
                pass
        try:
            job["exports"].remove(e)
        except ValueError:
            pass
    try:
        _drop_previews(job["id"], i, None)
    except Exception:
        pass
    for f in list(job["dir"].glob(f"prefetch_{i}.*")) + list(job["dir"].glob(f"warm_{i}.*")):
        try:
            freed += f.stat().st_size
            f.unlink()
        except Exception:
            pass
    return freed


def purge_unselected(job, keep_ids):
    """Borra los clips que NO se eligieron para exportar (y sus archivos temporales). Lo ya guardado en la galería no se toca."""
    removed = 0
    for c in list(job.get("clips", [])):
        i = c.get("i")
        if i in keep_ids:
            continue
        for e in list(job.get("exports", [])):
            if e.get("i") == i and e.get("status") not in ("queued", "running"):
                if e.get("file") and not e.get("gpath"):
                    try:
                        (job["dir"] / e["file"]).unlink()
                    except Exception:
                        pass
                job["exports"].remove(e)
        for f in list(job["dir"].glob(f"prefetch_{i}.*")) + list(job["dir"].glob(f"thumb_{i}.jpg")):
            try:
                f.unlink()
            except Exception:
                pass
        job["clips"].remove(c)
        removed += 1
    return removed


def analyze_job(job):
    p = job["params"]
    jd = job["dir"]
    try:
        job["status"] = "running"
        # Si ya hay video de análisis (reanudar / rehacer diseño), NO volver a descargar el VOD
        existing = None
        if job.get("low") and (jd / str(job["low"])).is_file():
            existing = job["low"]
        else:
            for cand in ("low.mp4", "low_play.mp4", "low.webm", "low.mkv"):
                if (jd / cand).is_file():
                    existing = cand
                    break
            if not existing and p.get("file_name") and (jd / str(p["file_name"])).is_file():
                existing = p["file_name"]
        if existing:
            job["log"].append(f"Reutilizo el video ya descargado ({existing}): no vuelvo a bajar el VOD.")
            setp(job, 30, "Usando el video ya descargado…")
            low = existing
            if p.get("t_from") is not None:
                job["base_offset"] = p.get("t_from") or 0
        elif p["url"]:
            setp(job, 2, "Descargando el VOD · preparando el análisis…")
            low = download_low(job)
        else:
            low = p["file_name"]
            job["base_offset"] = 0
        low, meta = make_playable(job, low)
        job["low"], job["meta"] = low, meta
        job["has_audio"] = meta["has_audio"]
        if not meta["has_audio"]:
            raise RuntimeError("El video no tiene audio, y busco los momentos por el audio.")
        setp(job, 38, f"VOD listo: {hms(meta['duration'])} de duración")

        a0, adur = 0.0, meta["duration"]
        if not p["url"]:
            if p["t_from"]:
                a0 = min(p["t_from"], max(0, meta["duration"] - 10))
            adur = (max(10.0, min(p["t_to"], meta["duration"]) - a0) if p["t_to"] else meta["duration"] - a0)
        setp(job, 40, "Analizando el audio de todo el VOD…")
        n_samp = int(16000 * STEP)
        fg = (f"[0:a]aformat=channel_layouts=mono,aresample=16000,asplit=2[x][y];"
              f"[x]asetnsamples=n={n_samp}:p=0,astats=metadata=1:reset=1,"
              f"ametadata=mode=print:key=lavfi.astats.Overall.RMS_level:file=rms.txt[o1];"
              f"[y]highpass=f=250,lowpass=f=3400,asetnsamples=n={n_samp}:p=0,astats=metadata=1:reset=1,"
              f"ametadata=mode=print:key=lavfi.astats.Overall.RMS_level:file=voice.txt[o2]")
        (jd / "rms.txt").unlink(missing_ok=True)
        (jd / "voice.txt").unlink(missing_ok=True)
        try:
            run_ffmpeg(job, ["-ss", f"{a0:.2f}", "-t", f"{adur:.2f}", "-i", low, "-vn", "-filter_complex", fg,
                             "-map", "[o1]", "-f", "null", "-", "-map", "[o2]", "-f", "null", "-"],
                       "audio", total=adur, p0=40, p1=55)
        except RuntimeError:
            (jd / "voice.txt").unlink(missing_ok=True)
            af = (f"aresample=16000,asetnsamples=n={n_samp}:p=0,astats=metadata=1:reset=1,"
                  f"ametadata=mode=print:key=lavfi.astats.Overall.RMS_level:file=rms.txt")
            run_ffmpeg(job, ["-ss", f"{a0:.2f}", "-t", f"{adur:.2f}", "-i", low, "-vn", "-ac", "1", "-af", af, "-f", "null", "-"],
                       "audio", total=adur, p0=40, p1=55)
        rms = read_series(jd / "rms.txt")
        vrms = read_series(jd / "voice.txt")
        want_deep = bool(p.get("deep", True))
        deep_on = want_deep and bool(has_stt()) and bool(has_llm())
        if want_deep and not deep_on:
            job["log"].append("Análisis completo del VOD desactivado: necesita una clave de voz (OpenAI o Groq) y una de texto (Gemini, DeepSeek…) en Ajustes. Uso solo el audio.")
        # chat del directo (JAJAJA/LOL/emotes): una señal muy fiable de que pasó algo bueno
        ctx_secs = float(p.get("context") or 0) or None
        no_limit = bool(p.get("no_limit", True))
        chat = None
        if p.get("use_chat", True):
            setp(job, 55, "Leyendo el chat del directo…")
            try:
                _msgs = fetch_chat_replay(job, p.get("url") or "")
                if _msgs:
                    chat, _cinfo = chat_series(_msgs, a0, adur)
                    if chat:
                        job["log"].append(f"Detector por chat activo: {_cinfo.get('msgs', 0)} mensajes, pico {_cinfo.get('peak', 0)}/10.")
            except Cancelled:
                raise
            except Exception as e:
                job["log"].append(f"No pude usar el chat ({str(e)[:100]}).")
        job["chat_on"] = bool(chat)
        # picos de audio: apoyo para la IA (y plan B si no hay claves)
        pool_n = min(160, max(p["n_clips"] + 8, p["n_clips"] * 4))
        audio_pool = detect_moments(rms, a0, pool_n, p["clip_len"] * (1.6 if no_limit else 1.0), meta["duration"], vrms=vrms, chat=chat, context=ctx_secs)
        for k, c in enumerate(audio_pool):
            c["i"] = k

        # camara
        setp(job, 55, "Detectando la cámara y ajustando el encuadre…")
        peak_times = [c["t_peak"] for c in sorted(audio_pool, key=lambda c: -c["audio"])] or [meta["duration"] * 0.5]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{peak_times[0]:.2f}", "-i", str(jd / low),
                        "-frames:v", "1", "-vf", "scale='min(960,iw)':-2", "-q:v", "3", "facecam_frame.jpg"],
                       cwd=jd, capture_output=True)
        job["facecam"], job["facecam_src"] = None, ""
        _slug = str(p.get("streamer_slug") or p.get("streamer") or "").lower()
        _prof = load_streamers().get(_slug) if _slug else None
        if _prof and sanitize_rect(_prof.get("cam_rect")):
            job["facecam"], job["facecam_src"] = sanitize_rect(_prof["cam_rect"]), "perfil"
            job["gamerect"] = sanitize_rect(_prof.get("game_rect"))
            job["log"].append(f"Uso la cámara y el gameplay fijos de @{_slug} (perfil guardado): no hace falta detectarlos.")
        # Detección de cámara: IA → bordes (más fotogramas) → básico en picos → reintento bordes en picos
        if not job["facecam"] and has_llm():
            try:
                # Fotograma en un momento con voz/acción si hay picos
                t_frame = peak_times[0] if peak_times else meta["duration"] * 0.35
                try:
                    run_ffmpeg(job, ["-ss", f"{t_frame:.2f}", "-i", low, "-frames:v", "1", "-q:v", "3", "facecam_frame.jpg"], "fcframe")
                except Exception:
                    pass
                fc = detect_facecam_ai(job)
                if fc:
                    job["facecam"], job["facecam_src"] = fc, "ia"
            except Cancelled:
                raise
            except Exception as e:
                job["log"].append(f"La IA no pudo ubicar la cámara ({str(e)[:100]}).")
        if not job["facecam"] and CAZ:           # v4.22: detección de caras (sin IA): la cara fija del streamer marca la cámara
            try:
                setp(job, 52, "Buscando tu cámara por detección de caras…")
                fc = CAZ.face_cam(job)
                if fc:
                    job["facecam"], job["facecam_src"] = fc, "cv"
                    job["log"].append("Cámara ubicada por detección de caras.")
            except Cancelled:
                raise
            except Exception as e:
                job["log"].append(f"No pude ubicar la cámara por caras: {str(e)[:100]}")
        if not job["facecam"]:
            try:
                spread = [meta["duration"] * (k + 0.5) / 14.0 for k in range(14)]
                if peak_times:
                    spread = sorted(set([round(t, 2) for t in (spread + peak_times[:8]) if 0 <= t <= meta["duration"]]))[:16]
                fc = detect_facecam_edges(job, spread)
                if fc:
                    job["facecam"], job["facecam_src"] = fc, "cv"
            except Cancelled:
                raise
            except Exception as e:
                job["log"].append(f"No pude buscar la cámara por bordes: {str(e)[:100]}")
        if not job["facecam"]:
            try:
                times_b = peak_times[:10] if peak_times else [meta["duration"] * (k + 0.5) / 8.0 for k in range(8)]
                fc = detect_facecam_basic(job, times_b)
                if fc:
                    job["facecam"], job["facecam_src"] = fc, "auto"
            except Exception as e:
                job["log"].append(f"No pude buscar la cámara automáticamente: {str(e)[:100]}")
        if not job["facecam"]:
            # Último intento: bordes solo en esquinas típicas de stream (BR/BL)
            try:
                times_c = peak_times[:6] if peak_times else [meta["duration"] * 0.2, meta["duration"] * 0.5, meta["duration"] * 0.8]
                fc = detect_facecam_edges(job, times_c)
                if fc:
                    job["facecam"], job["facecam_src"] = fc, "cv"
            except Exception:
                pass
        if not job["facecam"]:
            job["facecam"] = {"x": 0.74, "y": 0.60, "w": 0.25, "h": 0.37}
            job["facecam_src"] = "guess"
        setp(job, 56, {"perfil": "Cámara y gameplay fijos del streamer", "ia": "Cámara encontrada con IA", "cv": "Cámara encontrada automáticamente", "auto": "Cámara encontrada (revísala)",
                       "guess": "No encontré la cámara: márcala tú"}[job["facecam_src"]])

        # momentos: transcribo TODO el VOD y la IA lo lee completo
        clips, deep_done = [], False
        if deep_on:
            try:
                clips = deep_candidates(job, low, a0, adur, rms, vrms, audio_pool, p, meta)
                deep_done = any(c.get("deep_score") is not None for c in clips)
            except Cancelled:
                raise
            except Exception as e:
                job["log"].append(f"El análisis completo del VOD falló ({str(e)[:160]}). Uso el método de audio.")
                clips = []
        job["deep"] = deep_done
        if not clips:
            clips = audio_pool
        if not clips:
            raise RuntimeError("No encontré momentos claros. Prueba con otro rango o un directo con más reacciones.")
        if chat:
            for c in clips:
                if not c.get("chat"):
                    c["chat"] = chat_at(chat, c.get("t_peak", c.get("start", 0.0)), a0)
        for k, c in enumerate(clips):
            c["i"] = k
        job["log"].append(f"Encontré {len(clips)} momentos candidatos")

        # vistas previas y accion visual de cada candidato
        tp0 = 86 if deep_done else 60
        setp(job, tp0, "Preparando vistas previas de los momentos…")
        def _prep_cand(c):      # v6.1: miniatura + actividad visual de cada candidato, varios a la vez (el celular tiene varios núcleos)
            name = f"thumb_{c['i']}.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{c['t_peak']:.2f}", "-i", str(jd / low),
                            "-frames:v", "1", "-vf", "scale='min(480,iw)':-2", "-q:v", "5", name], cwd=jd, capture_output=True)
            c["thumb"] = name if (jd / name).exists() else ""
            c["visual"] = visual_activity(job, low, c["start"], min(c["end"] - c["start"], 40))
        from concurrent.futures import ThreadPoolExecutor as _TPE
        _nw = max(2, min(4, (os.cpu_count() or 4) // 2))
        with _TPE(max_workers=_nw) as _ex:
            _futs = [_ex.submit(_prep_cand, c) for c in clips]
            for k, _f in enumerate(_futs):
                if job["cancel"]:
                    for _g in _futs:
                        _g.cancel()
                    raise Cancelled()
                _f.result()
                setp(job, tp0 + (90 - tp0) * (k + 1) / len(clips))

        # plan B sin analisis completo: transcribo solo cada candidato
        if not deep_done and has_stt():
            setp(job, 90, "Generando transcripciones de los candidatos…")
            for k, c in enumerate(clips[:45]):
                if job["cancel"]:
                    raise Cancelled()
                try:
                    cut_audio(job, low, c["start"], c["end"] - c["start"], "cand.mp3")
                    wd = whisper(jd / "cand.mp3", verbose=True)
                    c["transcript"] = (wd.get("text") or "").strip()
                    c["words"] = len(re.findall(r"\w+", c["transcript"]))
                    c["segs"] = [(round(x["start"], 2), round(x["end"], 2)) for x in (wd.get("segments") or [])][:40]
                    cat, bonus = keyword_scan(c["transcript"])
                    c["kw"] = bonus
                    if cat:
                        c["cat"] = cat
                except Cancelled:
                    raise
                except Exception as e:
                    job["log"].append(f"No pude transcribir: {str(e)[:100]}")
                    break
                setp(job, 90 + 2 * (k + 1) / len(clips))
        job["ai_used"] = False
        if has_llm():
            setp(job, 91, "La IA está puntuando y ordenando los mejores momentos…")
            try:
                classify_with_ai(job, clips)
                job["ai_used"] = True
            except Cancelled:
                raise
            except Exception as e:
                job["log"].append(f"La IA no pudo clasificar ({str(e)[:120]}); uso solo el audio.")

        # ranking final: me quedo con los mejores
        for c in clips:
            c["intensity"] = combined_score(c)
        for c in clips:
            c["intensity"] = round(c["intensity"] * cat_weight(c.get("cat")) * _v61_aff(c, _slug), 2)    # v6.1: lo que aprendió de tus deslizamientos
            maybe_tag_debate(c)
            c["safety"] = clip_safety(c)
            # risk desactivado (v3.1) — no calcular music_risk ni informe
            c["music_risk"] = 0.0
            c["risk"] = {"level": "ok", "reasons": []}
            c["pipeline"] = c.get("pipeline") or "detected"
        if SENT:
            try:
                clips = SENT.apply_all(clips, meta["duration"], series=rms, a0=a0, step=STEP, votes=load_votes(), streamer=_slug,
                                       fuse=bool(p.get("fuse_peaks", True)), do_remate=False, log=job["log"].append)
                for k, c in enumerate(clips):
                    c["i"] = k
            except Exception as e:
                job["log"].append(f"Clips con sentido: se omitió ({str(e)[:100]}).")
        try:                                                        # v6.2: vigilante — saca clips sin charla (música / silencio)
            import v62 as _v62
            setp(job, 93, "El vigilante revisa que en cada clip se oiga hablar…")
            clips = _v62.vigilante(job, clips, low, p, log=job["log"].append)
        except Cancelled:
            raise
        except Exception as e:
            job["log"].append(f"Vigilante: se omitió ({str(e)[:100]}).")
        try:                                                        # v6.4: reacción automática — el clip empieza donde está la reacción
            import v64 as _v64
            setp(job, 94, "Buscando la reacción de cada clip…")
            clips = _v64.reaction_trim(job, clips, low, log=job["log"].append)
        except Cancelled:
            raise
        except Exception as e:
            job["log"].append(f"Reacción: se omitió ({str(e)[:100]}).")
        ranked = dedupe_clips(sorted(clips, key=lambda c: -c["intensity"]))
        if p.get("only_best") and SENT:                          # 65: modo «solo los mejores»
            _thr = float(p.get("best_thr") or 7.0)
            _before = len(ranked)
            ranked = [c for c in ranked if c["intensity"] >= _thr and not c.get("empty") and not c.get("noise")]
            job["log"].append(f"Solo los mejores (nota ≥ {_thr:g}): {len(ranked)} de {_before}.")
        min_score = float(p.get("min_score") or 0)
        rigor = str(p.get("rigor") or "normal")
        rigor = rigor if rigor in RIGOR_THR else "normal"
        thr = (min_score / 10.0) if min_score > 0 else RIGOR_THR[rigor][0 if job.get("deep") else 1]
        good = [c for c in ranked if c["intensity"] >= thr]
        MIN_KEEP = 3
        top = good[:p["n_clips"]]
        if min_score > 0:
            job["log"].append(f"Umbral {int(min_score)}/100: guardé {len(top)} de {len(clips)} momentos.")
        else:
            job["log"].append(f"Filtro de calidad «{rigor}»: {len(good)} de {len(ranked)} momentos pasaron la nota {int(round(thr * 10))}/100; "
                              f"no relleno hasta {p['n_clips']} con clips flojos.")
        if len(top) < min(MIN_KEEP, p["n_clips"]):       # al menos unos pocos para elegir, marcados como nota baja
            for c in ranked:
                if len(top) >= min(MIN_KEEP, p["n_clips"]):
                    break
                if c not in top:
                    c["weak"] = True
                    top.append(c)
            job["log"].append(f"Pocos momentos llegaron a la nota: te dejo los {len(top)} mejores marcados como «nota baja».")
        st0 = job.get("settings") or {}
        if st0.get("safe_mode"):
            soft = [c for c in top if c.get("safety") != "hard"]
            if soft:
                dropped = len(top) - len(soft)
                top = soft
                if dropped:
                    job["log"].append(f"Modo seguro: oculté {dropped} clip(s) con lenguaje fuerte (Reels/TikTok).")
            else:
                job["log"].append("Modo seguro activo pero todos los momentos tienen lenguaje fuerte; los dejé igual.")
        job["log"].append(f"De {len(clips)} momentos candidatos elegí los {len(top)} mejores ({len(good)} con nota alta).")
        for c in top:
            if not c.get("snapped"):
                snap_bounds(c, meta["duration"], p["clip_len"], lead=(ctx_secs or CONTEXT_LEAD), no_limit=no_limit)
            if ctx_secs and c.get("t_peak") is not None:      # clips con contexto: no recorto el gancho de antes
                want = max(0.0, c["t_peak"] - float(ctx_secs))
                if c["start"] > want + 0.6 and (no_limit or (c["end"] - want) <= p["clip_len"] * 1.4):
                    c["start"] = round(want, 1)
            if SENT and p.get("remate", True) and c.get("t_peak") is not None:     # 59: final con remate
                _segs = [(c["start"] + a, c["start"] + b) for a, b in (c.get("segs") or [])]
                _hi = 2.0 if not c.get("snapped") else 8.0      # clips elegidos por la IA con la charla completa: solo recorto colas largas
                SENT.remate(c, meta["duration"], lo=1.0, hi=_hi, segs=_segs)
            c["why"] = why_text(c)
            _extra = SENT.reasons_text(c) if SENT else ""
            if _extra:
                c["why"] = (c["why"].rstrip(".") + ". " + _extra)[:300]
            c.pop("segs", None)
        for mk in (p.get("marks") or []):
            t = mk - job.get("base_offset", 0)
            if 0 <= t <= meta["duration"] and not any(c["start"] <= t <= c["end"] for c in top):
                a = max(0.0, t - p["clip_len"] * 0.35)
                top.append({"start": round(a, 1), "end": round(min(meta["duration"], a + p["clip_len"]), 1), "t_peak": round(t, 1), "cat": "hype",
                            "intensity": 10.0, "audio": 0, "title": "Momento marcado", "why": "Lo marcaste tú"})
        # v4.9: todo clip dura entre 40 s y 5 min (alarga con contexto o recorta alrededor del pico)
        _short = [c for c in top if not enforce_len(c, meta["duration"])]
        if _short:
            top = [c for c in top if c not in _short]
            job["log"].append(f"Descarté {len(_short)} clip(s): el video no alcanza para 40 s.")
        top.sort(key=lambda c: c["start"])
        _keep = []
        for c in top:      # al alargar pueden pisarse: si se juntan mucho, queda el de mejor nota
            if _keep and c["start"] < _keep[-1]["end"] - 0.5 * min(c["end"] - c["start"], _keep[-1]["end"] - _keep[-1]["start"]):
                if c.get("intensity", 0) > _keep[-1].get("intensity", 0):
                    _keep[-1] = c
                continue
            _keep.append(c)
        top = _keep
        top.sort(key=lambda c: c["start"])
        for k, c in enumerate(top):
            c["i"] = k
        if has_llm():
            # Título final con IA: ve fotogramas reales y la charla de antes y durante el clip; queda fijo para todo el clip.
            used_ai, ai_err = [], None
            for k, c in enumerate(top):
                setp(job, 96 + 3 * (k + 1) / max(1, len(top)), f"Escribiendo títulos con IA ({k + 1}/{len(top)})…")
                try:
                    t = gen_ai_title(job, c, c["i"], avoid=used_ai)
                    if t and (is_template_title(t) or is_generic_title(t)):
                        t2 = gen_ai_title(job, c, c["i"], avoid=used_ai, bad=t)
                        if t2 and not is_template_title(t2) and not is_generic_title(t2):
                            t = t2
                        else:
                            t = None
                    if t and not is_generic_title(t) and not is_template_title(t):
                        c["title"] = t
                        used_ai.append(t)
                    else:
                        # IA genérica → título desde transcript/reason, no listas fijas
                        fb = fallback_title(c, set(x.lower() for x in used_ai), name=(job.get("params") or {}).get("streamer_name", ""))
                        c["title"] = fb
                        used_ai.append(fb)
                except Cancelled:
                    raise
                except Exception as e:
                    ai_err = ai_err or str(e)
                    hint, fatal = ai_hint(str(e))
                    job["log"].append(f"No pude mejorar el título {k + 1}: {hint or str(e)[:120]}")
                    fb = fallback_title(c, set(x.lower() for x in used_ai), name=(job.get("params") or {}).get("streamer_name", ""))
                    c["title"] = fb
                    used_ai.append(fb)
                    if fatal:
                        job["log"].append("Sin saldo/clave de IA: el resto de títulos salen del audio del clip (no plantillas). Arregla la clave y usa «✨ Elegir título con IA» si quieres.")
                        # rellena el resto con transcript y sale del bucle de IA
                        for c2 in top[k + 1:]:
                            fb2 = fallback_title(c2, set(x.lower() for x in used_ai), name=(job.get("params") or {}).get("streamer_name", ""))
                            c2["title"] = fb2
                            used_ai.append(fb2)
                        break
        else:
            job["log"].append("Sin clave de IA: títulos sacados de lo que se dice en cada clip (no plantillas fijas).")
        used_t = {str(c.get("title") or "").strip().lower() for c in top if c.get("title")}
        rng_t = random.Random(str(job.get("id") or time.time()))
        name_s = (job.get("params") or {}).get("streamer_name", "")
        for c in top:
            if is_generic_title(c.get("title")) or is_template_title(c.get("title")):
                c["title"] = fallback_title(c, used_t, rng_t, name=name_s)
            if (job.get("settings") or {}).get("title_emoji"):
                c["title"] = add_cat_emoji(c["title"], c.get("cat"))
        annotate_ranking(top)
        # Plantilla del streamer: logo en TODOS los clips (posición movible en el editor)
        st_logo = job.get("settings") or {}
        if st_logo.get("logo") and st_logo.get("watermark", True):
            for c in top:
                if c.get("logo_x") is None and st_logo.get("logo_x") is not None:
                    c["logo_x"] = st_logo.get("logo_x")
                if c.get("logo_y") is None and st_logo.get("logo_y") is not None:
                    c["logo_y"] = st_logo.get("logo_y")
        # Layout sugerido por clip (charla → cámara; gameplay → split). No reexporta nada.
        st = job.get("settings") or {}
        for c in top:
            if not c.get("layout"):
                c["layout"] = pick_clip_layout(c, st)
        # Top N del stream (mejores)
        top_n = int(clamp((st or {}).get("top_n"), 1, 60, 5))
        for c in top:
            c["top_pick"] = bool((c.get("rank") or 999) <= top_n)
        job["clips"] = top
        job["status"] = "ready"
        setp(job, 100, "¡Listo! Elige tus clips")
        # alerta de MOMENTO ÉPICO: si algún clip pasa de 90, aviso ya para publicar mientras el directo sigue
        epic = [c for c in top if (c.get("intensity") or 0) >= 9.0]
        if epic:
            job["epic"] = [c["i"] for c in epic]
            e0 = max(epic, key=lambda c: c.get("intensity") or 0)
            _en = f"⚡ ¡MOMENTO ÉPICO! Nota {int(round((e0.get('intensity') or 0) * 10))}/100"
            _ex = (e0.get("title") or "Un clip brutal") + f" · min {int(e0['start'] // 60)}:{int(e0['start'] % 60):02d}. Publícalo ya, ¡el directo sigue!"
            notify(_en, _ex, key=f"smclips-epic-{job['id'][:6]}", force=True, url="/#job=" + job["id"])
            job["log"].append(f"⚡ Momento épico detectado (nota {int(round((e0.get('intensity') or 0) * 10))}/100): aviso enviado para publicar en directo.")
        _nt, _nx = analysis_notice(job, top)
        notify(_nt, _nx, key=f"smclips-a-{job['id'][:6]}", url="/#job=" + job["id"])
        save_job(job)
        if job["auto"] and not AUTO_RENDER_ALL:
            if AUTO_DRAFT:
                job["log"].append("Borradores rápidos listos para ver; edita y pulsa «Guardar clip» para el render final.")
                start_drafts(job, [{"i": c["i"], "start": c["start"], "end": c["end"], "title": c["title"],
                                    "layout": c.get("layout") or ""} for c in top])
            else:
                job["log"].append("Listo: edita los clips que quieras y pulsa «Guardar clip»; solo esos se renderizan.")
        if job["auto"] and AUTO_RENDER_ALL:
            if job["facecam_src"] == "guess":
                job["log"].append("No encontré tu cámara: usé una posición por defecto. Ajústala y pulsa 'Guardar cámara' para rehacer.")
            start_export(job, [{"i": c["i"], "start": c["start"], "end": c["end"], "title": c["title"],
                                "layout": c.get("layout") or ""} for c in top], job["settings"])
        save_job(job)
    except Cancelled:
        job["status"] = "cancelled"
        job["stage"] = "Cancelado"
        save_job(job)
    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)
        job["log"].append("Error: " + str(e))
        logx("error", "job:" + job["id"][:6], "Detalle técnico:\n" + traceback.format_exc()[-1500:])
        save_job(job)
        try:
            _hint = ai_hint(str(e))[0]
            _msg = _hint or str(e)
            if "got 4" in _msg or "at most 2 arguments" in _msg:
                _msg = "Error interno al puntuar clips. Actualiza y pulsa Reanudar."
            elif "API key" in _msg or "scoped" in _msg:
                _msg = "Clave de IA inválida. Revísala en Ajustes → Claves de IA."
            elif "credits" in _msg.lower():
                _msg = "OpenAI sin créditos para transcribir."
            # logo del streamer si hay
            _img = ""
            try:
                _sl = (job.get("params") or {}).get("streamer_slug") or (job.get("params") or {}).get("streamer")
                st = load_streamers().get(str(_sl or "").lower()) if _sl else None
                if st and st.get("logo"):
                    ap = asset_path(st["logo"])
                    if ap:
                        _img = str(ap)
            except Exception:
                pass
            notify("No pude analizar el VOD", _msg[:140], key=f"smclips-a-{job['id'][:6]}", url="/#job=" + job["id"], image=_img)
        except Exception:
            pass


# ---------------------------------------------------------------- ajustes de los clips

def pick_clip_layout(c, settings=None):
    """Elige layout por clip sin re-renderizar: charla/texto → solo cámara; acción → cámara+gameplay.
    Respeta mode/layout fijo del trabajo si el usuario ya eligió uno concreto."""
    s = settings or {}
    mode = str(s.get("mode") or "")
    fixed = str(s.get("layout") or "auto")
    if fixed and fixed not in ("auto", "smart", ""):
        return fixed
    if mode == "solo_camara":
        return "solo"
    if mode == "solo_negro":
        return "solonegro"
    if mode == "solo_blur":
        return "soloblur"
    if mode == "tarjeta_blur":
        return "card"
    if mode == "ometv":
        return "ometv"
    if mode == "multicam":
        return "multicam"
    cat = str(c.get("cat") or "")
    words = int(c.get("words") or 0)
    vis = float(c.get("visual") or 0)
    audio = float(c.get("audio") or c.get("voice") or 0)
    # Charla / polémica / risas con poca acción visual → prioriza cara
    if cat in ("polemica", "risas", "otro") and words >= 10 and vis < 4.0:
        return "solo" if mode != "camara_gameplay" else "cam"
    if mode == "camara_gameplay":
        return "split"
    # Jugadas, fails, sustos con movimiento → split
    if cat in ("epico", "fail", "terror", "susto", "hype", "fuerte") or vis >= 4.5:
        return "split"
    if words >= 15 and vis < 3.5:
        return "solo"
    if audio >= 7 and vis < 3:
        return "solo"
    return "smart"

TTS_VOICES = ("nova", "alloy", "echo", "fable", "onyx", "shimmer", "local")
def ometv_crop(item):
    """Recorte (arriba, abajo, izquierda, derecha) de la interfaz de OmeTV; por clip con item['ometv_crop'] o global con ajustes 'ometv_crop'."""
    v = (item or {}).get("ometv_crop")
    if not (isinstance(v, (list, tuple)) and len(v) == 4):
        v = OMETV_CROP
    out = []
    for a in v:
        try:
            out.append(max(0.0, min(0.3, float(a))))
        except Exception:
            out.append(0.0)
    return tuple(out)


try:
    import functools
    import pc_extras as PCX
except Exception as _e:   # pragma: no cover
    PCX = None
CAZ = None   # v4.22: módulo cazador (lo pone cazador.init)
LAYOUTS = ("auto", "split", "circle", "cam", "game", "horizontal", "entero", "fill", "dual", "solo", "solonegro", "soloblur", "smart", "card", "flotante", "ometv", "multicam", "duo")
ASSET_RE = re.compile(r"^[A-Za-z0-9_.-]{1,90}$")
DEFAULT_SETTINGS = {
    "layout": "auto", "cam_order": "top", "split_pct": 38, "resolution": "1080", "fps": "30", "quality": "alta",
    "normalize": True, "titles": True, "captions": True, "caption_style": "karaoke", "zoom_peak": True,
    "sfx": "none", "sfx_list": [], "follow_action": False, "music": "", "music_volume": 0.18, "music_duck": True,
    "logo": "", "logo_pos": "br", "intro_text": "", "outro_text": "", "game_fit": "blur", "game_x": 50,
    "circle_pos": "br", "auto_create": True, "save_gallery": False, "enhance_speech": False, "loop_fade": False, "ai_reframe": True, "caption_lang": "", "whisper_lang": "", "dictionary": "", "follow_face": False, "progress_bar": False,
    "mute_profanity": False, "profanity_sound": "mute", "overlays": [],
    "logo_x": None, "logo_y": None, "logo_size": 0.12, "channel_url": "", "title_pos": "top",
    "outro_video": "", "outro_streamer": "",
    "dest_preset": "tiktok", "watermark": True, "top_n": 5,
    "manual_zooms": [],  # [{x,y,size,t0,t1,speed_in,speed_out}]

    "duck_music": True, "safe_mode": False, "facecam_delay_ms": 0, "export_60": False, "hq_export": False,
    "title_style": "lines", "title_red": True, "title_emoji": False, "solo_style": "blur",
    "outro": False, "cut_silence": False, "speed": 1.0, "tts_text": "", "tts_voice": "nova",
}


def asset_path(name):
    if name and ASSET_RE.match(name):
        p = ASSETS_DIR / name
        if p.is_file():
            return p
    return None


def sanitize_bg(b):
    b = b if isinstance(b, dict) else {}
    hx = lambda v, d: (str(v or "").lstrip("#").lower() if re.fullmatch(r"#?[0-9a-fA-F]{6}", str(v or "")) else d)
    return {"mode": "chroma" if b.get("mode") == "chroma" else "none", "color": hx(b.get("color"), "00ff00"),
            "sim": round(clamp(b.get("sim"), 0.02, 0.6, 0.25), 2), "back": "image" if b.get("back") == "image" else "color",
            "bgcolor": hx(b.get("bgcolor"), "000000"), "bgimg": str(b.get("bgimg") or "") if asset_path(str(b.get("bgimg") or "")) else ""}


FL_DEF = {"cam": (0.144, 0.089, 0.667, 0.252), "game": (0.083, 0.24, 0.834, 0.64)}   # v4.22: «Cámara flotante» (fracciones del cuadro 9:16)


def sanitize_fl(d):
    """Medidas del layout «flotante»: caja de la cámara y ventana del gameplay (x,y,w,h en 0-1), radios y badge."""
    d = d if isinstance(d, dict) else {}

    def box(k, df):
        b = d.get(k) if isinstance(d.get(k), dict) else {}
        w = clamp(b.get("w"), 0.1, 1.0, df[2])
        h = clamp(b.get("h"), 0.05, 1.0, df[3])
        return {"x": round(clamp(b.get("x"), 0.0, 1.0 - w, df[0]), 4), "y": round(clamp(b.get("y"), 0.0, 1.0 - h, df[1]), 4),
                "w": round(w, 4), "h": round(h, 4)}
    return {"cam": box("cam", FL_DEF["cam"]), "game": box("game", FL_DEF["game"]),
            "radius": round(clamp(d.get("radius"), 0.0, 0.5, 0.065), 3), "gr": round(clamp(d.get("gr"), 0.0, 0.5, 0.0), 3),
            "badge": d.get("badge") is True}


def sanitize_lbg(b, legacy_black=False):
    """Fondo del layout: blur (desenfocado) | black | color | none (transparente: sale como .webm con alfa)."""
    b = b if isinstance(b, dict) else {}
    mode = b.get("mode") if b.get("mode") in ("blur", "black", "color", "none") else ("black" if legacy_black else "blur")
    col = str(b.get("color") or "").lstrip("#").lower()
    return {"mode": mode, "color": col if re.fullmatch(r"[0-9a-f]{6}", col) else "000000", "blur": int(clamp(b.get("blur"), 5, 60, 30))}


def lbg_source(lbg, W, H, fps):
    if lbg["mode"] == "none":      # (el filtro color ignora el alfa: se pone a 0 con colorchannelmixer)
        return f"color=c=black:s={W}x{H}:r={fps},format=rgba,colorchannelmixer=aa=0"
    col = "0x" + (lbg["color"] if lbg["mode"] == "color" else "000000")
    return f"color=c={col}:s={W}x{H}:r={fps}"


def sanitize_overlays(lst):
    """Textos e imagenes puestos encima del clip (como en CapCut). x,y = centro (0-1); size = fraccion del ancho."""
    out = []
    for o in (lst or [])[:12]:
        if not isinstance(o, dict):
            continue
        typ = o.get("type")
        if typ == "text":
            txt = str(o.get("text", "")).strip()[:100]
            if not txt:
                continue
            col = str(o.get("color", "ffffff")).lstrip("#")
            col = col if re.fullmatch(r"[0-9a-fA-F]{6}", col) else "ffffff"
            bg = o.get("bg") if o.get("bg") in ("none", "outline", "card", "box") else "outline"
            stroke = o.get("stroke") if o.get("stroke") in ("black", "white", "yellow", "red", "blue", "green", "none") else "black"
            shadow = o.get("shadow") if o.get("shadow") in ("none", "soft", "hard", "glow") else "hard"
            font_style = o.get("font") if o.get("font") in ("system", "impact", "serif", "mono", "rounded") else "system"
            d = {"type": "text", "text": txt, "color": col.lower(), "bg": bg, "font": font_style,
                 "stroke": stroke, "strokeWidth": int(clamp(o.get("strokeWidth"), 0, 8, 2)), "shadow": shadow,
                 "size": round(clamp(o.get("size"), 0.025, 0.2, 0.06), 3)}
        elif typ == "image":
            nm = str(o.get("asset", ""))
            if not asset_path(nm):
                continue
            d = {"type": "image", "asset": nm, "size": round(clamp(o.get("size"), 0.04, 1.0, 0.2), 3),
                 "opacity": round(clamp(o.get("opacity"), 0.1, 1.0, 1.0), 2),
                 "anim": o.get("anim") if o.get("anim") in ("none", "fade", "pop", "pulse") else "none"}
        elif typ == "panel":
            # panel/pantalla: un rectangulo (normalmente negro) que tapa el video, con texto opcional encima
            col = str(o.get("color", "000000")).lstrip("#")
            col = col if re.fullmatch(r"[0-9a-fA-F]{6}", col) else "000000"
            tcol = str(o.get("tcolor", "ffffff")).lstrip("#")
            tcol = tcol if re.fullmatch(r"[0-9a-fA-F]{6}", tcol) else "ffffff"
            stroke = o.get("stroke") if o.get("stroke") in ("black", "white", "yellow", "red", "blue", "green", "none") else "black"
            shadow = o.get("shadow") if o.get("shadow") in ("none", "soft", "hard", "glow") else "hard"
            font_style = o.get("font") if o.get("font") in ("system", "impact", "serif", "mono", "rounded") else "system"
            d = {"type": "panel", "color": col.lower(), "tcolor": tcol.lower(),
                 "opacity": round(clamp(o.get("opacity"), 0.0, 1.0, 1.0), 2),
                 "w": round(clamp(o.get("w"), 0.1, 1.0, 1.0), 3), "h": round(clamp(o.get("h"), 0.1, 1.0, 1.0), 3),
                 "text": str(o.get("text", "")).strip()[:100], "font": font_style, "stroke": stroke,
                 "strokeWidth": int(clamp(o.get("strokeWidth"), 0, 8, 2)), "shadow": shadow,
                 "size": round(clamp(o.get("size"), 0.025, 0.2, 0.07), 3)}
        else:
            continue
        d["x"] = round(clamp(o.get("x"), 0, 1, 0.5), 3)
        d["y"] = round(clamp(o.get("y"), 0, 1, 0.1), 3)
        d["t0"] = round(clamp(o.get("t0"), 0, 600, 0), 2)
        t1 = o.get("t1")
        d["t1"] = -1 if t1 in (None, "", -1) else round(clamp(t1, 0, 600, -1), 2)
        out.append(d)
    return out


def streamer_logo_overlays(job, s, item):
    """v4.5: logos extra guardados en el perfil del streamer; se ponen solos en TODOS sus clips (movibles desde el perfil)."""
    try:
        if not LOOK or (item or {}).get("no_streamer_logos"):
            return []
        p = (job or {}).get("params") or {}
        _k, st = match_streamer(p.get("streamer_slug") or p.get("streamer") or "", s.get("_streamer_name") or p.get("streamer_name") or "")
        return LOOK.streamer_overlays(st) if st else []
    except Exception as e:
        logx("warn", "logos", str(e)[:120])
        return []


def sanitize_settings(s0, base=None):
    s = dict(DEFAULT_SETTINGS)
    s.update({k: v for k, v in (base or {}).items() if k in DEFAULT_SETTINGS})
    s0 = s0 or {}

    def pick(k, allowed):
        v = s0.get(k, s[k])
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            v = str(int(v)) if k in ("resolution", "fps") else v
        return v if v in allowed else s[k]

    def flag(k):
        return bool(s0[k]) if k in s0 else bool(s[k])

    s["layout"] = pick("layout", LAYOUTS)
    s["solo_style"] = pick("solo_style", ("blur", "negro"))      # v4.19: cuando la IA ve «solo cámara», fondo borroso o negro (lo elige el cliente)
    s["cam_order"] = pick("cam_order", ("top", "bottom"))
    s["split_pct"] = int(clamp(s0.get("split_pct", s["split_pct"]), 20, 60, 38))
    s["resolution"] = pick("resolution", ("480", "720", "1080"))
    s["fps"] = pick("fps", ("original", "24", "30", "60"))
    s["quality"] = pick("quality", ("alta", "media", "baja"))
    for k in ("normalize", "titles", "captions", "zoom_peak", "follow_action", "music_duck", "auto_create", "mute_profanity", "outro", "save_gallery", "enhance_speech", "loop_fade", "ai_reframe", "follow_face", "progress_bar"):
        s[k] = flag(k)
    s["overlays"] = sanitize_overlays(s0["overlays"]) if "overlays" in s0 else sanitize_overlays(s.get("overlays"))
    s["profanity_sound"] = pick("profanity_sound", ("mute", "beep", "low"))
    s["caption_lang"] = pick("caption_lang", ("", "es", "en", "pt", "fr", "it", "de"))
    s["whisper_lang"] = pick("whisper_lang", ("", "es", "en", "pt", "fr", "it", "de"))
    s["dictionary"] = str(s0.get("dictionary", s["dictionary"]) or "").strip()[:800]
    s["dest_preset"] = pick("dest_preset", ("tiktok", "reels", "draft", "custom"))
    s["watermark"] = bool(s0["watermark"]) if "watermark" in s0 else bool(s.get("watermark", True))
    s["top_n"] = int(clamp(s0.get("top_n", s.get("top_n", 5)), 1, 60, 5))
    for k in ("duck_music", "safe_mode", "export_60", "hq_export"):
        s[k] = bool(s0[k]) if k in s0 else bool(s.get(k, False if k != "duck_music" else True))
    s["facecam_delay_ms"] = int(clamp(s0.get("facecam_delay_ms", s.get("facecam_delay_ms", 0)), -500, 500, 0))
    if s.get("export_60"):
        s["fps"] = "60"
    if s.get("hq_export") and s.get("quality") != "baja":
        s["quality"] = "alta"
    # Presets de calidad por destino (solo si no es custom)
    if s["dest_preset"] == "tiktok":
        s["resolution"], s["fps"], s["quality"] = "1080", "30", "alta"
    elif s["dest_preset"] == "reels":
        s["resolution"], s["fps"], s["quality"] = "1080", "30", "alta"
    elif s["dest_preset"] == "draft":
        s["resolution"], s["fps"], s["quality"] = "720", "30", "baja"
    s["caption_style"] = pick("caption_style", ("karaoke", "palabra", "simple"))
    s["sfx"] = "none"  # v4.3: sin efectos de sonido
    s["music_volume"] = round(clamp(s0.get("music_volume", s["music_volume"]), 0.03, 0.6, 0.18), 3)
    s["sfx_list"] = []  # v4.3: sin efectos de sonido
    for k in ("music", "logo"):
        v = str(s0.get(k, s[k]) or "")
        s[k] = v if asset_path(v) else ""
    s["logo_pos"] = pick("logo_pos", ("tl", "tr", "bl", "br"))
    for k in ("logo_x", "logo_y"):
        v = s0.get(k, s[k])
        s[k] = None if v in (None, "") else round(clamp(v, 0, 1, 0.5), 3)
    s["logo_size"] = round(clamp(s0.get("logo_size", s["logo_size"]), 0.05, 0.6, 0.16), 3)
    s["channel_url"] = str(s0.get("channel_url", s["channel_url"]) or "").strip()[:60]
    s["title_pos"] = pick("title_pos", ("top", "mid"))
    s["title_style"] = pick("title_style", TITLE_STYLES)
    s["title_red"] = flag("title_red")
    s["title_emoji"] = flag("title_emoji")
    for k in ("intro_text", "outro_text"):
        s[k] = str(s0.get(k, s[k]) or "").strip()[:80]
    ov = str(s0.get("outro_video", s.get("outro_video", "")) or "")
    s["outro_video"] = ov if asset_path(ov) and Path(ov).suffix.lower() in (".mp4", ".mov", ".webm", ".mkv", ".m4v") else ""
    s["outro_streamer"] = str(s0.get("outro_streamer", s.get("outro_streamer", "")) or "").strip()[:60]
    s["game_fit"] = pick("game_fit", ("blur", "crop"))
    s["game_x"] = int(clamp(s0.get("game_x", s["game_x"]), 0, 100, 50))
    s["circle_pos"] = pick("circle_pos", ("br", "bl", "tr", "tl", "bc"))
    s["cut_silence"] = flag("cut_silence")
    s["speed"] = round(clamp(s0.get("speed", s["speed"]), 0.5, 2.0, 1.0), 2)
    s["tts_text"] = str(s0.get("tts_text", s["tts_text"]) or "").strip()[:300]
    s["tts_voice"] = pick("tts_voice", TTS_VOICES)
    return s


# ---------------------------------------------------------------- streamers (logo y posicion fijos)
MODES = {"auto": "Automático (por clip)", "solo_camara": "Solo cámara", "solo_negro": "Solo cámara · fondo negro, sin bordes", "solo_blur": "Solo cámara · fondo borroso, sin bordes", "camara_gameplay": "Cámara + Gameplay",
         "tarjeta_blur": "Tarjeta (cámara redondeada arriba, gameplay a pantalla completa, badge Kick)",
         "ometv": "OmeTV (streamer arriba, visitante abajo, título en medio, logo abajo)",
         "multicam": "Multicámara (cámara grande + invitada + espectador en bolita)",
         "duo": "Dos personas (una arriba y otra abajo, título en medio)"}
SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]{1,50}$")


def load_streamers():
    try:
        d = json.loads(STREAMERS_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_streamers(d):
    with CFG_LOCK:
        tmp = STREAMERS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, STREAMERS_FILE)


def streamer_view(st):
    out = dict(st)
    out["logo_ok"] = bool(asset_path(st.get("logo", "")))
    out["logo_url"] = ("/assets/" + st["logo"]) if out["logo_ok"] else ""
    return out


PROFILE_KEYS = ("cam_rect", "game_rect", "split_pct", "cam_order", "game_fit", "title_style", "title_red", "title_emoji", "mode", "layout", "caption_tpl", "hashtags", "dictionary", "logo_size", "channel_url", "logos", "look")



def default_wm_path():
    """Marca de agua por defecto (foto circular)."""
    for name in ("wm_default.png", "246082.png"):
        p = ASSETS_DIR / name
        if p.is_file() and p.stat().st_size > 500:
            return p
    for alt in (BASE / "assets_seed" / "wm_default.png",
                Path("/home/workdir/artifacts/smclips_assets/wm_default.png"),
                Path("/home/workdir/attachments/246082.png")):
        if alt.is_file() and alt.stat().st_size > 500:
            return alt
    return None


def match_streamer(slug, name=""):
    """Encuentra streamer registrado por slug o nombre (tolerante: elbombii ~ elbombii1)."""
    sts = load_streamers() or {}
    key = re.sub(r"[^a-z0-9_]+", "", str(slug or "").lower())
    name_l = re.sub(r"\s+", " ", str(name or "").lower()).strip()
    if key and key in sts:
        return key, sts[key]
    # match parcial
    best = None
    for k, st in sts.items():
        kk = re.sub(r"[^a-z0-9_]+", "", k.lower())
        sn = re.sub(r"\s+", " ", str(st.get("name") or "").lower()).strip()
        score = 0
        if key and (key == kk or key in kk or kk in key):
            score += 3
        if name_l and sn and (name_l == sn or name_l in sn or sn in name_l):
            score += 2
        if key and sn and key in re.sub(r"[^a-z0-9_]+", "", sn):
            score += 1
        if score and (best is None or score > best[0]):
            best = (score, k, st)
    if best:
        return best[1], best[2]
    return (str(slug or "").lower() or ""), None


def apply_profile(s, slug, mode):

    """Aplica a los ajustes un modo de edicion fijo y el logo/posicion guardados del streamer."""
    s = dict(s)
    _mk0, st0 = match_streamer(slug, s.get("_streamer_name") or "")
    if st0 is None:
        st0 = load_streamers().get(str(slug or "").lower())
    if not mode and st0 and st0.get("mode") in MODES:
        mode = st0["mode"]
    if mode == "auto":
        s.update(layout="smart", cam_order="top", split_pct=38, game_fit="blur", titles=True, title_pos="mid", logo_pos="br")
    elif mode == "solo_camara":
        s.update(layout="solo", titles=True, title_pos="top", logo_pos="br")
    elif mode == "solo_negro":
        s.update(layout="solonegro", titles=True, title_pos="top", logo_pos="br")
    elif mode == "solo_blur":
        s.update(layout="soloblur", titles=True, title_pos="top", logo_pos="br")
    elif mode == "camara_gameplay":
        s.update(layout="split", cam_order="top", split_pct=38, game_fit="crop", titles=True, title_pos="mid",
                 channel_url="", logo_pos="br")
    elif mode == "tarjeta_blur":
        s.update(layout="card", game_fit="crop", titles=True, title_pos="mid", logo_pos="br")
    elif mode == "ometv":
        s.update(layout="ometv", titles=True, title_pos="mid", logo_pos="br", channel_url="")
    elif mode == "multicam":
        s.update(layout="multicam", titles=True, title_pos="mid", logo_pos="br", channel_url="")
    _mk, st = match_streamer(slug, s.get("_streamer_name") or "")
    if st is None:
        st = load_streamers().get(str(slug or "").lower())
    if st:
        s["logo"] = st.get("logo", "")
        if s.get("logo"):
            s["watermark"] = True
        lx, ly = st.get("logo_x"), st.get("logo_y")
        # El logo va ABAJO por defecto (abajo-derecha), como pide el usuario. Solo respeto una posición
        # guardada del streamer si de verdad la movió (distinta de la antigua por defecto arriba-izquierda).
        if lx is None or ly is None or (abs(float(lx) - 0.12) < 0.001 and abs(float(ly) - 0.07) < 0.001):
            s["logo_x"], s["logo_y"], s["logo_pos"] = None, None, "br"
        else:
            s["logo_x"], s["logo_y"] = float(lx), float(ly)
        s["logo_size"] = st.get("logo_size", 0.16)
        if mode != "camara_gameplay":
            s["channel_url"] = st.get("url_text", "") if st.get("show_url") else (st.get("channel_url") or s.get("channel_url") or "")
        # plantilla del streamer: layout, diccionario, hashtags por defecto
        if st.get("layout") in LAYOUTS and mode not in ("ometv", "multicam", "solo_negro", "solo_blur"):
            s["layout"] = st["layout"]
        if st.get("dictionary"):
            s["dictionary"] = str(st["dictionary"])[:800]
        if st.get("hashtags"):
            s["default_hashtags"] = st["hashtags"] if isinstance(st["hashtags"], list) else str(st["hashtags"]).split()
        if st.get("caption_tpl"):
            s["caption_tpl"] = str(st["caption_tpl"])[:200]
        # perfil fijo: lo que dejaste guardado en el editor («⭐ Fijar para este streamer»)
        if mode not in ("solo_camara", "solo_negro", "solo_blur", "tarjeta_blur", "ometv", "multicam"):
            for k in ("split_pct", "cam_order", "game_fit"):
                if st.get(k) not in (None, ""):
                    s[k] = st[k]
        for k in ("title_style", "title_red", "title_emoji"):
            if k in st:
                s[k] = st[k]
    return sanitize_settings(s)


# ---------------------------------------------------------------- geometria
def ig_video_args(fps=30):
    """v4.3: video compatible con Instagram/Facebook Reels: H.264 High, nivel 4.1/4.2, bitrate topado a 10 Mbps, BT.709."""
    lvl = "4.2" if float(fps or 30) > 30 else "4.1"
    return ["-profile:v", "high", "-level", lvl, "-maxrate", "10M", "-bufsize", "20M",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def out_dims(layout, resolution):
    res = int(resolution)
    if layout == "horizontal":
        return even(res * 16 / 9), even(res)
    return even(res), even(res * 16 / 9)


def game_region(inl, outl, W, H, fit, gx):
    """El gameplay llenando un rectangulo WxH. gx: numero 0..1 o expresion de ffmpeg (en t)."""
    if fit == "crop":
        return (f"[{inl}]scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H}:x='(iw-ow)*({gx})':y='(ih-oh)/2'[{outl}]")
    return (f"[{inl}]split=2[{outl}a][{outl}b];"
            f"[{outl}a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=20:2[{outl}bg];"
            f"[{outl}b]scale={W}:{H}:force_original_aspect_ratio=decrease[{outl}fg];"
            f"[{outl}bg][{outl}fg]overlay=(W-w)/2:(H-h)/2[{outl}]")


def cam_rect_px(fc, sw, sh):
    cw = min(even(fc["w"] * sw), even(sw))
    ch = min(even(fc["h"] * sh), even(sh))
    cx = max(0, min(even(fc["x"] * sw), sw - cw))
    cy = max(0, min(even(fc["y"] * sh), sh - ch))
    return cx, cy, cw, ch


def detect_black_bars(src, ss, dur, sw, sh):
    """Detecta bandas negras SIMETRICAS (video de TikTok/vertical metido en un lienzo ancho, o con barras arriba/abajo)
    y devuelve (x, y, w, h) del contenido en pixeles, o None si no hay bandas claras.
    Mide 3 momentos y une los resultados; solo acepta bandas parecidas a cada lado, asi una escena oscura de un juego no se recorta."""
    import re as _re
    xs0, ys0, xs1, ys1 = [], [], [], []
    for f in (0.2, 0.5, 0.8):
        try:
            t = max(0.0, ss + dur * f)
            r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{t:.2f}", "-t", "1.5", "-i", str(src),
                                "-vf", "cropdetect=limit=28:round=2:reset=0", "-an", "-f", "null", "-"],
                               capture_output=True, text=True, timeout=60)
            m = _re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", r.stderr or "")
            if not m:
                continue
            w, h, x, y = (int(v) for v in m[-1])
            xs0.append(x); ys0.append(y); xs1.append(x + w); ys1.append(y + h)
        except Exception:
            continue
    if len(xs0) < 2:
        return None
    x0, y0, x1, y1 = min(xs0), min(ys0), max(xs1), max(ys1)
    left, right, top, bot = x0, sw - x1, y0, sh - y1
    tolx, toly = 0.04 * sw, 0.04 * sh
    cx0, cx1, cy0, cy1 = 0, sw, 0, sh
    if (left + right) >= 0.08 * sw and abs(left - right) <= tolx:
        cx0, cx1 = x0, x1
    if (top + bot) >= 0.08 * sh and abs(top - bot) <= toly:
        cy0, cy1 = y0, y1
    w, h = even(cx1 - cx0), even(cy1 - cy0)
    if w * h >= 0.92 * sw * sh or w < sw * 0.25 or h < sh * 0.25:
        return None
    return max(0, even(cx0)), max(0, even(cy0)), w, h


def game_rect_without_cam(fc, sw, sh):
    """Rectangulo del video SIN la camara: el mas grande que quede a un lado o arriba/abajo de ella.
    Asi el gameplay de abajo no vuelve a mostrar tu camara. Devuelve (x, y, w, h) en pixeles."""
    cx, cy, cw, ch = cam_rect_px(fc, sw, sh)
    m = max(2, int(0.006 * sw))
    opts = []
    if cx + cw >= sw - 2 * m:                 # camara pegada a la derecha -> me quedo con lo de su izquierda
        opts.append((0, 0, cx - m, sh))
    if cx <= 2 * m:                           # pegada a la izquierda
        opts.append((cx + cw + m, 0, sw - (cx + cw + m), sh))
    if cy <= 2 * m:                           # pegada arriba -> me quedo con lo de abajo
        opts.append((0, cy + ch + m, sw, sh - (cy + ch + m)))
    if cy + ch >= sh - 2 * m:                 # pegada abajo
        opts.append((0, 0, sw, cy - m))
    best = None
    for x, y, w, h in opts:
        w, h = even(w), even(h)
        if w < sw * 0.3 or h < sh * 0.3:
            continue
        if best is None or w * h > best[2] * best[3]:
            best = (max(0, even(x)), max(0, even(y)), w, h)
    return best or (0, 0, even(sw), even(sh))


def make_circle_assets(job, D):
    jd = job["dir"]
    if (jd / f"mask_{D}.png").exists() and (jd / f"ring_{D}.png").exists():
        return f"mask_{D}.png", f"ring_{D}.png"
    R = D / 2.0
    mask = f"clip(({R}-hypot(X-{R}+0.5,Y-{R}+0.5))*2,0,1)*255"
    band = max(4, D // 40)
    ring = f"clip(({R}-hypot(X-{R}+0.5,Y-{R}+0.5))*2,0,1)*clip((hypot(X-{R}+0.5,Y-{R}+0.5)-({R}-{band}))*2,0,1)*255"
    run_ffmpeg(job, ["-f", "lavfi", "-i", f"nullsrc=s={D}x{D}:d=1,format=gray,geq=lum='{mask}'", "-frames:v", "1",
                     f"mask_{D}.png"], "mask")
    run_ffmpeg(job, ["-f", "lavfi", "-i", f"nullsrc=s={D}x{D}:d=1,format=rgba,geq=r=255:g=255:b=255:a='{ring}'",
                     "-frames:v", "1", "-pix_fmt", "rgba", f"ring_{D}.png"], "ring")
    return f"mask_{D}.png", f"ring_{D}.png"


def make_round_mask(job, w, h, r):
    name = f"rmask_{w}x{h}.png"
    if (job["dir"] / name).exists():
        return name
    hw, hh = w / 2.0, h / 2.0
    expr = (f"clip(({r}-hypot(max(abs(X-{hw}+0.5)-{hw - r},0),max(abs(Y-{hh}+0.5)-{hh - r},0)))*2,0,1)*255")
    run_ffmpeg(job, ["-f", "lavfi", "-i", f"nullsrc=s={w}x{h}:d=1,format=gray,geq=lum='{expr}'", "-frames:v", "1", name], "rmask")
    return name


MC_PROMPT = """This is a frame from a livestream with SEVERAL webcams shown at once (one big, others as small windows/overlays).
Return ONLY JSON: {"cams":[{"x":0.0,"y":0.0,"w":0.0,"h":0.0}, ...]} with one tight box per webcam (relative 0-1, origin top-left).
Include the big main webcam as well. Ignore chat, alerts, game and overlays that are not a live person camera."""


def multicam_detect_ai(job):
    """Pide a la IA todas las cámaras del cuadro y asigna roles por regla: la más grande = principal;
    la que está arriba a la derecha = espectador (bolita); la otra = invitada. Devuelve dict parcial o None."""
    frame = job["dir"] / "facecam_frame.jpg"
    if not frame.exists() or not has_llm():
        return None
    text = call_ai(MC_PROMPT, [img_block(frame), {"type": "text", "text": "Return the JSON now."}], max_tokens=500)
    o = extract_json(text, "{")
    cams = []
    for c in (o.get("cams") or []):
        r = sanitize_rect(c, 0.04)
        if r:
            cams.append(r)
    if len(cams) < 2:
        return None
    area = lambda r: r["w"] * r["h"]
    cams.sort(key=area, reverse=True)
    main, others = cams[0], cams[1:]
    spec = next((r for r in others if r["x"] + r["w"] / 2 > 0.5 and r["y"] + r["h"] / 2 < 0.5), None)
    rest = [r for r in others if r is not spec]
    girl = rest[0] if rest else None
    # la cámara grande no debe incluir las ventanitas encima de ella
    for r in others:
        if r["x"] > main["x"] and r["y"] < main["y"] + main["h"] and r["x"] < main["x"] + main["w"]:
            main = dict(main, w=round(max(0.2, r["x"] - main["x"] - 0.01), 4))
    out = {"main": main}
    if girl:
        out["girl"] = girl
    if spec:
        out["spec"] = spec
    return out


def multicam_rects(job, item):
    """Rectángulos de las 3 cámaras: por clip (item["mc"]) > del directo (job["multicam"]) > IA > por defecto."""
    got = {}
    for src in (item.get("mc"), job.get("multicam")):
        if isinstance(src, dict):
            for k in ("main", "girl", "spec"):
                if k not in got:
                    r = sanitize_rect(src.get(k), 0.04)
                    if r:
                        got[k] = r
    if len(got) < 3 and "multicam_ai" not in job:
        try:
            job["multicam_ai"] = multicam_detect_ai(job) or {}
        except Exception as e:
            job["multicam_ai"] = {}
            try:
                job["log"].append(f"Multicámara: la IA no ubicó las cámaras ({str(e)[:80]}); uso posiciones por defecto.")
            except Exception:
                pass
    for k, r in (job.get("multicam_ai") or {}).items():
        got.setdefault(k, r)
    for k, r in MC_DEFAULT.items():
        got.setdefault(k, dict(r))
    return got


MC_KEYS = ("main", "girl", "spec")
MC_OPTS_DEFAULT = {"bubble": "tl", "order": list(MC_KEYS), "speak": True, "sharp": True, "grow": 0.10}
MC_BUB_BIAS = {"main": (0.65, 0.30), "girl": (0.50, 0.35), "spec": (0.50, 0.50)}   # dónde centrar el cuadrado cuando esa cámara va en la bolita


def sanitize_mc_opts(d):
    """Opciones del layout multicámara por clip: posición de la bolita, quién va dónde, resaltar al que habla, nitidez."""
    if not isinstance(d, dict):
        return None
    o = {}
    if d.get("bubble") in ("tl", "tr", "bl", "br"):
        o["bubble"] = d["bubble"]
    od = d.get("order")
    if isinstance(od, (list, tuple)) and sorted(map(str, od)) == sorted(MC_KEYS):
        o["order"] = [str(x) for x in od]
    for k in ("speak", "sharp"):
        if d.get(k) is not None:
            o[k] = bool(d[k])
    if d.get("grow") is not None:
        o["grow"] = round(clamp(d.get("grow"), 0.0, 0.30, 0.10), 2)
    return o or None


def multicam_opts(item):
    o = dict(MC_OPTS_DEFAULT)
    o["order"] = list(MC_KEYS)
    o.update(sanitize_mc_opts(item.get("mc_opts")) or {})
    return o


def multicam_state(W, H, o, active=None):
    """Medidas (px) del layout en un estado: active = None | 'top' | 'bot' | 'bub' (quién está hablando: crece un poco)."""
    oh, top = even(H * 0.74 / 2), even(H * 0.05)   # multicámara conserva su medida de siempre (0.74 / 0.05)
    k = float(o.get("grow", 0.10))
    th = bh = oh
    if active == "top":
        th = even(oh * (1 + k)); bh = 2 * oh - th
    elif active == "bot":
        bh = even(oh * (1 + k)); th = 2 * oh - bh
    D = even(W * 0.27)
    if active == "bub":
        D = even(D * (1 + 3 * k))
    m = even(W * 0.03)
    bottom = top + 2 * oh
    x = m if o["bubble"] in ("tl", "bl") else W - D - m
    y = top + m if o["bubble"] in ("tl", "tr") else bottom - D - m
    return {"oh": oh, "top": top, "th": th, "bh": bh, "mid": top + oh, "bottom": bottom, "bub": (x, y, D)}


def multicam_geom(W, H, o=None):
    g = multicam_state(W, H, o or MC_OPTS_DEFAULT)
    g["title_c"] = g["mid"] / float(H)
    return g


def multicam_voice_mask(job, src, ss, dur, n):
    """True/False por cada muestra de 0.2 s: ¿hay sonido de voz? (volumen sobre el piso del clip). None si no se pudo medir."""
    import numpy as np
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", src,
                            "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], cwd=job["dir"], capture_output=True, timeout=120)
        a = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32)
        step = 1600                                     # 0.2 s a 8 kHz
        m = len(a) // step
        if m < 4:
            return None
        rms = np.sqrt((a[: m * step].reshape(m, step) ** 2).mean(axis=1))
        thr = max(np.percentile(rms, 20) * 2.0, np.percentile(rms, 95) * 0.15, 80.0)
        v = np.convolve((rms > thr).astype(np.float32), np.ones(3), mode="same") > 0      # tolera pausas cortas
        out = [bool(v[min(i, m - 1)]) for i in range(n)]
        return out if any(out) else None
    except Exception:
        return None


def multicam_speakers(job, src, ss, dur, rects, o):
    """Quién habla, de forma APROXIMADA: mide el movimiento de la cara/cabeza de cada cámara (5 muestras por segundo) y marca
    como 'activa' la que más se mueve sobre su propio nivel de calma. Devuelve [(t0, t1, 'top'|'bot'|'bub')] en segundos del clip."""
    import numpy as np
    pos_of = {o["order"][0]: "top", o["order"][1]: "bot", o["order"][2]: "bub"}
    keys = list(MC_KEYS)
    sw, sh = job["meta"]["width"], job["meta"]["height"]
    try:
        info = probe(job["dir"] / src)
        sw, sh = info["width"], info["height"]
    except Exception:
        pass
    GW, GH = 48, 36
    chains, outs = [], []
    for i, k in enumerate(keys):
        r = rects[k]
        cx0, cy0, cw0, ch0 = cam_rect_px(r, sw, sh)
        fx, fy, fw, fh = even(cw0 * 0.15), 0, max(2, even(cw0 * 0.70)), max(2, even(ch0 * 0.70))   # zona de la cabeza
        chains.append(f"[s{i}]crop={fw}:{fh}:{cx0 + fx}:{cy0 + fy},scale={GW}:{GH},format=gray[o{i}]")
        outs += ["-map", f"[o{i}]", "-f", "rawvideo", f"mcsp_{i}.raw"]
    fg = f"[0:v]fps=5,split={len(keys)}" + "".join(f"[s{i}]" for i in range(len(keys))) + ";" + ";".join(chains)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", src,
           "-filter_complex", fg] + outs
    subprocess.run(cmd, cwd=job["dir"], capture_output=True, timeout=180, check=True)
    en = []
    for i, _k in enumerate(keys):
        a = np.fromfile(job["dir"] / f"mcsp_{i}.raw", dtype=np.uint8)
        a = a[: (len(a) // (GW * GH)) * GW * GH].reshape(-1, GW * GH).astype(np.float32)
        d = np.abs(np.diff(a, axis=0)).mean(axis=1) if len(a) > 1 else np.zeros(1, np.float32)
        en.append(d)
        (job["dir"] / f"mcsp_{i}.raw").unlink(missing_ok=True)
    n = min(len(e) for e in en)
    if n < 4:
        return []
    voice = multicam_voice_mask(job, src, ss, dur, n)          # solo se marca a alguien cuando de verdad hay voz
    sc = []
    for e in en:
        e = e[:n]
        e = np.maximum(e - np.percentile(e, 15), 0)           # quita el ruido propio de esa cámara
        e = e / max(float(np.percentile(e, 95)), 0.3)         # y la compara con SU propio movimiento fuerte (cada cámara se mueve distinto)
        sc.append(np.convolve(e, np.ones(3) / 3.0, mode="same"))   # suaviza ~0.6 s
    sc = np.stack(sc)
    best = sc.argmax(axis=0)
    srt = np.sort(sc, axis=0)
    top1, top2 = srt[-1], srt[-2]
    lab = [pos_of[keys[int(best[i])]] if (top1[i] > 0.5 and top1[i] >= 1.6 * max(top2[i], 0.1) and (voice is None or voice[i])) else None
           for i in range(n)]
    segs, i = [], 0
    while i < n:
        j = i
        while j + 1 < n and lab[j + 1] == lab[i]:
            j += 1
        if lab[i]:
            segs.append([i / 5.0, (j + 1) / 5.0, lab[i]])
        i = j + 1
    merged = []
    for sg in segs:        # une tramos iguales separados por menos de 0.6 s
        if merged and merged[-1][2] == sg[2] and sg[0] - merged[-1][1] < 0.6:
            merged[-1][1] = sg[1]
        else:
            merged.append(sg)
    return [(round(a, 2), round(min(b, dur), 2), r) for a, b, r in merged if b - a >= 1.0]


def multicam_parts(job, W, H, sw, sh, rects, add_in, o=None, segs=None):
    """Filtros de FFmpeg del layout 'multicam'. Entrada [0:v], salida [vb]. Devuelve (parts, geom).
    Arriba/abajo/bolita según o['order']; la bolita en la esquina o['bubble']; quien habla (segs) crece un poco."""
    o = o or dict(MC_OPTS_DEFAULT)
    segs = segs or []
    top_k, bot_k, bub_k = o["order"]
    states = [None] + [st for st in ("top", "bot") if any(sg[2] == st for sg in segs)]
    bub_big = any(sg[2] == "bub" for sg in segs)
    g = multicam_geom(W, H, o)
    bias = {top_k: 0.30, bot_k: 0.40}
    # fuentes necesarias: 2 recuadros por estado + bolita normal (+ bolita grande)
    need = [(st, "top") for st in states] + [(st, "bot") for st in states] + [("b0", "bub")] + ([("b1", "bub")] if bub_big else [])
    lbl = {nm: f"mq{i}" for i, nm in enumerate(need)}
    parts = ["[0:v]split=%d%s" % (len(need), "".join(f"[{lbl[nm]}]" for nm in need))]

    def tile(inl, key, w, h, outl, cyb):
        cx0, cy0, cw0, ch0 = cam_rect_px(rects[key], sw, sh)
        sc = max(w / float(cw0), h / float(ch0))
        w2, h2 = max(w, even(cw0 * sc)), max(h, even(ch0 * sc))
        small = o.get("sharp", True) and sc > 1.3        # cámara chica estirada: suaviza el ruido y da nitidez
        pre = "hqdn3d=2:2:3:3," if small else ""
        post = ",unsharp=5:5:0.9:3:3:0.0" if small else ""
        fl = ":flags=lanczos" if small else ""
        parts.append(f"[{inl}]crop={cw0}:{ch0}:{cx0}:{cy0},{pre}scale={w2}:{h2}{fl},"
                     f"crop={w}:{h}:x='(iw-ow)/2':y='(ih-oh)*{cyb}'{post}[{outl}]")

    cols = {}
    for st in states:
        gs = multicam_state(W, H, o, st)
        tile(lbl[(st, "top")], top_k, W, gs["th"], f"mt_{st}", bias[top_k])
        tile(lbl[(st, "bot")], bot_k, W, gs["bh"], f"mb_{st}", bias[bot_k])
        parts.append(f"[mt_{st}][mb_{st}]vstack=inputs=2[mc_{st}]")
        cols[st] = f"mc_{st}"
    parts.append(f"[{cols[None]}]pad={W}:{H}:0:{g['top']}:color=black[mcur0]")
    cur, ci = "mcur0", 0
    for st in states[1:]:
        en = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b, r in segs if r == st)
        ci += 1
        parts.append(f"[{cur}][{cols[st]}]overlay=0:{g['top']}:enable='{en}'[mcur{ci}]")
        cur = f"mcur{ci}"

    def bubble(nm, active, enable):
        nonlocal cur, ci
        bx, by, D = multicam_state(W, H, o, active)["bub"]
        mask, ring = make_circle_assets(job, D)
        cx0, cy0, cw0, ch0 = cam_rect_px(rects[bub_k], sw, sh)
        sq = min(cw0, ch0)
        fx, fy = MC_BUB_BIAS.get(bub_k, (0.5, 0.5))
        mi = add_in(["-loop", "1", "-i", mask])
        ri = add_in(["-loop", "1", "-i", ring])
        parts.append(f"[{lbl[(nm, 'bub')]}]crop={sq}:{sq}:{cx0 + int((cw0 - sq) * fx)}:{cy0 + int((ch0 - sq) * fy)},"
                     f"scale={D}:{D}:flags=lanczos,format=yuva420p[{nm}a]")
        parts.append(f"[{nm}a][{mi}:v]alphamerge[{nm}m]")
        e = f":enable='{enable}'" if enable else ""
        ci += 1
        parts.append(f"[{cur}][{nm}m]overlay={bx}:{by}{e}[mcur{ci}]")
        ci += 1
        parts.append(f"[mcur{ci - 1}][{ri}:v]overlay={bx}:{by}:shortest=1{e}[mcur{ci}]")
        cur = f"mcur{ci}"

    bubble("b0", None, None)
    if bub_big:
        bubble("b1", "bub", "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b, r in segs if r == "bub"))
    parts.append(f"[{cur}]null[vb]")
    return parts, g


def pl_expr(pts):
    """Interpolacion lineal por tramos en t: pts = [(t, valor), ...]."""
    if len(pts) == 1:
        return f"{pts[0][1]:.4f}"
    e = f"{pts[-1][1]:.4f}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pts, pts[1:]))):
        e = f"if(lt(t,{t1:.2f}),{v0:.4f}+({v1 - v0:.4f})*(t-{t0:.2f})/{max(0.01, t1 - t0):.2f},{e})"
    return e


def motion_track(src, ss, dur, region_w, region_h, sw, sh, fc):
    """Sigue la accion: donde hay mas movimiento (horizontal). Devuelve [(t, gx 0..1)] o None."""
    w, h = 64, 36
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}", "-i", str(src), "-an",
                        "-vf", f"fps=5,scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    raw = r.stdout
    nfr = len(raw) // (w * h)
    if nfr < 6:
        return None
    scale = max(region_w / float(sw), region_h / float(sh))
    iw, ow = sw * scale, float(region_w)
    if iw <= ow + 2:
        return None
    mx0 = mx1 = my0 = my1 = -1
    if fc:
        mx0, mx1 = int(fc["x"] * w) - 1, int((fc["x"] + fc["w"]) * w) + 1
        my0, my1 = int(fc["y"] * h) - 1, int((fc["y"] + fc["h"]) * h) + 1
    cents = []
    prev = raw[:w * h]
    for f in range(1, nfr):
        cur = raw[f * w * h:(f + 1) * w * h]
        e_tot, e_x = 0.0, 0.0
        for y in range(h):
            row = y * w
            for x in range(w):
                if mx0 <= x <= mx1 and my0 <= y <= my1:
                    continue
                d = abs(cur[row + x] - prev[row + x])
                if d > 12:
                    e_tot += d
                    e_x += d * x
        cents.append((f / 5.0, (e_x / e_tot) / (w - 1) if e_tot > 60 else None))
        prev = cur
    pts, last, gx_prev = [], 0.5, 0.5
    for sec in range(0, int(dur) + 1):
        vals = [c for (t, c) in cents if sec - 0.5 <= t < sec + 0.5 and c is not None]
        c = sum(vals) / len(vals) if vals else last
        last = c
        c = 0.35 * 0.5 + 0.65 * c
        gx = (c * iw - ow / 2.0) / (iw - ow)
        gx = min(1.0, max(0.0, gx))
        gx = gx_prev + max(-0.25, min(0.25, 0.6 * (gx - gx_prev)))
        gx_prev = gx
        pts.append((float(sec), gx))
    return pts[:60] if len(pts) > 1 else None


# ---------------------------------------------------------------- sonidos y textos
def sfx_asset(kind):
    p = ASSETS_DIR / f"sfx_{kind}.wav"
    if p.exists():
        return p
    fmt = "aformat=sample_rates=44100:channel_layouts=stereo"
    if kind == "boom":
        args = ["-f", "lavfi", "-i", "sine=f=50:d=1.0", "-f", "lavfi", "-i", "anoisesrc=d=0.4:c=brown:a=0.8",
                "-filter_complex", f"[0]afade=t=out:st=0.05:d=0.95,volume=2.2[a];[1]afade=t=out:st=0:d=0.4[b];"
                                   f"[a][b]amix=inputs=2:normalize=0,{fmt},alimiter=limit=0.9"]
    elif kind == "whoosh":
        args = ["-f", "lavfi", "-i", "anoisesrc=d=0.8:c=pink:a=0.7", "-af",
                f"highpass=f=300,lowpass=f=5000,afade=t=in:st=0:d=0.4,afade=t=out:st=0.4:d=0.4,{fmt}"]
    else:
        args = ["-f", "lavfi", "-i", "sine=f=1480:d=0.9", "-af", f"afade=t=out:st=0.02:d=0.88,volume=0.7,{fmt}"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin"] + args + [str(p)], check=True, capture_output=True)
    return p


def wrap_lines(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines[:3]) or text


_PROF = re.compile(
    r"^(hij[oa]?p[uo]?t[ao]s?|hueput[ao]s?|hijueput[ao]s?|hpt[ao]?|hp|gonorre[ao]s?|malparid[oa]s?|maric[ao]s?|maricon(es)?|"
    r"put[ao]s?|mierd[ao]s?|carajo|co[ñn]o|jod(er|ido|ida|idos|e)|verg[ao]s?|pendej[oa]s?|cabron(es|a|as)?|chingad[oa]s?|"
    r"chinga(r|n|s)?|culer[oa]s?|pinche|mamaguev[oa]s?|guevon(es|a)?|huevon(es|a)?|cojud[oa]s?|cag(ar|ada|ado|ue|o|on|ones)|"
    r"culo|culos|fuck\w*|shit\w*|bitch\w*|asshole|cunt|dick|motherfucker\w*|nigg\w+|puñeta|puneta|gilipollas|zorra|perra)$")


def _norm_word(w):
    w = unicodedata.normalize("NFKD", str(w).lower())
    w = "".join(ch for ch in w if not unicodedata.combining(ch))
    return re.sub(r"[^a-zñ0-9]", "", w)


def is_profane(w):
    n = _norm_word(w)
    return bool(n) and bool(_PROF.match(n))


def profane_ranges(words, dur):
    """Rangos (inicio, fin) en segundos de cada palabra grosera. 'hijo de puta' tapa las 3 palabras."""
    out = []
    ws = [(w, _norm_word(w.get("word", ""))) for w in words]
    k = 0
    while k < len(ws):
        w, n = ws[k]
        hit = 1 if is_profane(w.get("word", "")) else 0
        if not hit and n in ("hijo", "hija") and k + 2 < len(ws) + 0 and ws[k + 1][1] == "de" and ws[k + 2][1].startswith("put"):
            hit = 3
        if hit:
            a = max(0.0, float(w["start"]) - 0.06)
            b = min(dur, float(ws[k + hit - 1][0]["end"]) + 0.14)
            if b > a:
                out.append((a, b))
            k += hit
        else:
            k += 1
    return out[:80]


def censor_text(t):
    return " ".join((x[0] + "*" * max(2, len(x) - 1)) if is_profane(x) else x for x in str(t).split())


if CEN:   # v4.11: la versión nueva reemplaza a la de arriba (que queda de respaldo si el módulo no carga)
    def is_profane(w):
        return CEN.is_profane(w)

    def profane_ranges(words, dur):
        return CEN.ranges(words, dur)


def drawtext(jd, name, text, fs, color, y_expr, t0, t1, W, font, box=False, upper=False, fade=True, card=False, x_expr="(w-text_w)/2", border_color="black@0.9", border_width=None, shadow_mode="hard", balance=False):
    if upper:
        text = text.upper()
    wch = max(8, int(W * 0.86 / (fs * (0.64 if upper else 0.56))))
    if balance and text.split():
        nl = 1 if len(text) <= 14 else (2 if len(text) <= 32 else 3)
        def _n(w):
            k, cur = 0, ""
            for wd in text.split():
                if cur and len(cur) + len(wd) + 1 > w:
                    k, cur = k + 1, wd
                else:
                    cur = (cur + " " + wd).strip()
            return k + 1
        wch = max(max(len(w) for w in text.split()), -(-len(text) // nl) + 2)
        while _n(wch) > 3:
            wch += 1
    (jd / f"{name}.txt").write_text(wrap_lines(text, wch), encoding="utf-8")
    alpha = (f"if(lt(t\\,{t0:.2f}+0.2)\\,(t-{t0:.2f})/0.2\\,if(gt(t\\,{t1:.2f}-0.2)\\,({t1:.2f}-t)/0.2\\,1))"
             if fade else "1")
    ff = f"fontfile='{_ffpath(font)}':" if font else ""
    boxopt = f":box=1:boxcolor=black@0.55:boxborderw={fs // 3}" if box else ""
    if card:  # tarjeta blanca con texto negro (estilo StreamLadder)
        boxopt = f":box=1:boxcolor=white@0.96:boxborderw={fs // 2}"
        return (f"drawtext={ff}textfile={name}.txt:expansion=none:fontsize={fs}:fontcolor=0x111111:"
                f"line_spacing={fs // 5}:x={x_expr}:y={y_expr}:alpha='{alpha}':"
                f"enable='between(t\\,{t0:.2f}\\,{t1:.2f})'{boxopt}")
    bw = max(0, int(border_width if border_width is not None else max(2, fs // 14)))
    shadows = {"none": "shadowx=0:shadowy=0", "soft": "shadowx=1:shadowy=2:shadowcolor=black@0.65", "glow": f"shadowx=0:shadowy=0:shadowcolor=0x{color}@0.9", "hard": "shadowx=2:shadowy=2:shadowcolor=black@0.9"}
    borderopt = f":borderw={bw}:bordercolor={border_color}" if bw > 0 else ":borderw=0"
    return (f"drawtext={ff}textfile={name}.txt:expansion=none:fontsize={fs}:fontcolor=0x{color}:"
            f"{shadows.get(shadow_mode, shadows['hard'])}:line_spacing={fs // 6}:x={x_expr}:y={y_expr}:alpha='{alpha}':"
            f"enable='between(t\\,{t0:.2f}\\,{t1:.2f})'{borderopt}{boxopt}")


def caption_items(data, dur):
    """Frases cortas para los subtitulos simples: [(t0, t1, texto)]."""
    words = data.get("words") or []
    items = []
    if words:
        chunk = []
        for w in words:
            chunk.append(w)
            txt = " ".join(x["word"].strip() for x in chunk)
            if len(chunk) >= 4 or len(txt) >= 22 or re.search(r"[.!?,;]$", w["word"].strip()):
                items.append((chunk[0]["start"], chunk[-1]["end"], txt))
                chunk = []
        if chunk:
            items.append((chunk[0]["start"], chunk[-1]["end"], " ".join(x["word"].strip() for x in chunk)))
    else:
        for sgm in data.get("segments") or []:
            items.append((sgm["start"], sgm["end"], sgm["text"].strip()))
    out = []
    for k, (a, b, t) in enumerate(items):
        nxt = items[k + 1][0] if k + 1 < len(items) else dur
        b = min(max(b, a + 0.3), nxt if nxt > a + 0.3 else b)
        if t:
            out.append((a, min(b + 0.15, dur), t))
    return out[:90]


def ass_ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass_clean(w):
    return re.sub(r"[{}\\\r\n]", "", str(w)).strip()


def make_ass(path, cap, W, H, fontname, dur, style="karaoke"):
    """Subtitulos estilo TikTok: grupos de 1-3 palabras y la que se dice resaltada en amarillo."""
    fs = int(min(W, H) * 0.085)
    outline = max(3, fs // 12)
    y = int(H * (0.70 if H >= W else 0.84))
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2",
             "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
             "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
             "MarginR, MarginV, Encoding",
             f"Style: Cap,{fontname},{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,{outline},2,5,"
             f"40,40,0,1", "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    n_ev = 0
    pos = "\\an5\\pos(%d,%d)" % (W // 2, y)
    words = [w for w in (cap.get("words") or []) if ass_clean(w.get("word", ""))]
    if words:
        groups, cur = [], []
        for w in words:
            cur.append({"w": ass_clean(w["word"]), "s": float(w["start"]), "e": float(w["end"])})
            total = sum(len(x["w"]) for x in cur) + len(cur) - 1
            if len(cur) >= (1 if style == "palabra" else 3) or total >= 16 or re.search(r"[.!?,;:]$", cur[-1]["w"]):
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        for g in groups:
            for j, wd in enumerate(g):
                t0 = wd["s"]
                t1 = g[j + 1]["s"] if j + 1 < len(g) else wd["e"] + 0.12
                t1 = max(t1, t0 + 0.08)
                if t0 >= dur:
                    continue
                parts = [("{\\c&H00E6FF&}" if k == j else "{\\c&HFFFFFF&}") + x["w"].upper() for k, x in enumerate(g)]
                text = "{" + pos + "\\fscx88\\fscy88\\t(0,80,\\fscx100\\fscy100)}" + " ".join(parts)
                lines.append(f"Dialogue: 0,{ass_ts(t0)},{ass_ts(min(t1, dur))},Cap,,0,0,0,,{text}")
                n_ev += 1
    else:
        for sg in cap.get("segments") or []:
            t = ass_clean(sg.get("text", "")).upper()
            if t and float(sg["start"]) < dur:
                lines.append(f"Dialogue: 0,{ass_ts(float(sg['start']))},{ass_ts(min(float(sg['end']), dur))},Cap,,0,0,0,,"
                             "{" + pos + "}" + t)
                n_ev += 1
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return n_ev


_METRICS = {}


def font_metrics(path):
    """Anchos de letra de una fuente TTF/OTF (python puro) para medir el título. None si no se puede leer."""
    if path in _METRICS:
        return _METRICS[path]
    res = None
    try:
        data = Path(path).read_bytes()
        off = struct.unpack(">I", data[12:16])[0] if data[:4] == b"ttcf" else 0
        n = struct.unpack(">H", data[off + 4:off + 6])[0]
        tb = {}
        for i in range(n):
            rec = data[off + 12 + 16 * i: off + 28 + 16 * i]
            tb[rec[:4].decode("latin-1")] = struct.unpack(">II", rec[8:16])
        upem = struct.unpack(">H", data[tb["head"][0] + 18: tb["head"][0] + 20])[0]
        nh = struct.unpack(">H", data[tb["hhea"][0] + 34: tb["hhea"][0] + 36])[0]
        asc, desc = struct.unpack(">hh", data[tb["hhea"][0] + 4: tb["hhea"][0] + 8])
        winh = asc - desc
        if "OS/2" in tb and tb["OS/2"][1] >= 78:
            wa, wd = struct.unpack(">HH", data[tb["OS/2"][0] + 74: tb["OS/2"][0] + 78])
            if wa + wd > 0:
                winh = wa + wd
        ho = tb["hmtx"][0]
        adv = [struct.unpack(">H", data[ho + 4 * g: ho + 4 * g + 2])[0] for g in range(nh)]
        co = tb["cmap"][0]
        nt = struct.unpack(">H", data[co + 2: co + 4])[0]
        sub = None
        for i in range(nt):
            pid, eid, so = struct.unpack(">HHI", data[co + 4 + 8 * i: co + 12 + 8 * i])
            fmt = struct.unpack(">H", data[co + so: co + so + 2])[0]
            if fmt in (4, 12) and (pid, eid) in ((3, 1), (3, 10), (0, 3), (0, 4), (0, 6)):
                sub = (co + so, fmt)
                if fmt == 12 or (pid, eid) == (3, 1):
                    pass
        cmap = {}
        if sub:
            o, fmt = sub
            if fmt == 4:
                segx2 = struct.unpack(">H", data[o + 6: o + 8])[0]
                sc = segx2 // 2
                ends = struct.unpack(">%dH" % sc, data[o + 14: o + 14 + segx2])
                starts = struct.unpack(">%dH" % sc, data[o + 16 + segx2: o + 16 + 2 * segx2])
                deltas = struct.unpack(">%dh" % sc, data[o + 16 + 2 * segx2: o + 16 + 3 * segx2])
                ro = o + 16 + 3 * segx2
                ranges = struct.unpack(">%dH" % sc, data[ro: ro + segx2])
                for k in range(sc):
                    for ch in range(starts[k], min(ends[k], 0x24FF) + 1):
                        if ch == 0xFFFF:
                            continue
                        if ranges[k] == 0:
                            g = (ch + deltas[k]) & 0xFFFF
                        else:
                            gi = ro + 2 * k + ranges[k] + 2 * (ch - starts[k])
                            g = struct.unpack(">H", data[gi: gi + 2])[0]
                            g = (g + deltas[k]) & 0xFFFF if g else 0
                        cmap[ch] = g
            else:
                ng = struct.unpack(">I", data[o + 12: o + 16])[0]
                for k in range(ng):
                    a, b, g0 = struct.unpack(">III", data[o + 16 + 12 * k: o + 28 + 12 * k])
                    for ch in range(a, min(b, 0x24FF) + 1):
                        cmap[ch] = g0 + ch - a
        if cmap:
            res = {"adv": adv, "cmap": cmap, "upem": upem, "winh": winh}
    except Exception:
        res = None
    _METRICS[path] = res
    return res


def text_px(m, text, fs):
    """Ancho aproximado en pixeles de un texto con tamaño ASS fs."""
    tot = 0
    for ch in text:
        g = m["cmap"].get(ord(ch), 0)
        tot += m["adv"][g] if g < len(m["adv"]) else m["adv"][-1]
    return tot * fs / m["winh"] * 1.03


TITLE_STOP = set("a al algo ante con contra cual cuando de del desde donde e el ella ellos en entre era es esa ese eso esta este esto fue ha hay la las le les lo los me mi mis muy ni no nos o para pero por que se si sin sobre su sus te tu un una uno unos y ya yo más mas como".split())


_HL_CACHE = {}


def ai_highlight_words(title):
    """La IA elige la palabra más importante del título (la que se pondrá en rojo; 2 como máximo en títulos largos). None si no hay IA."""
    key = re.sub(r"\s+", " ", str(title)).strip().lower()
    if key in _HL_CACHE:
        return _HL_CACHE[key]
    res = None
    if has_llm() and key:
        try:
            txt = call_ai("Eres editor de títulos para clips. Del título que te paso elige UNA sola palabra: la más importante "
                              "(la acción, el nombre propio o lo que más llama la atención). Solo si el título tiene 7 palabras o más, puedes elegir dos. "
                              "Cópiala EXACTA del título. Responde SOLO un array JSON de strings, por ejemplo [\"palabra\"].",
                              [{"type": "text", "text": str(title)}], 80, 25)
            arr = extract_json(txt, "[")
            res = {re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]", "", str(w)).lower() for w in arr[:2]} - {""}
        except Exception:
            res = None
    if res:
        _HL_CACHE[key] = res
    return res


def pick_red_words(words):
    """Índices de las palabras que van en rojo: solo 1 (2 si el título es largo) para no abusar del resaltado."""
    n = len(words)
    k = 0 if n <= 1 else (1 if n <= 6 else 2)
    if not k:
        return set()
    clean = [re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]", "", w).lower() for w in words]
    ai = ai_highlight_words(" ".join(words))
    if ai:
        hit = sorted((i for i, c in enumerate(clean) if c in ai), key=lambda i: (-len(clean[i]), i))
        if hit:
            return set(hit[:k])
    cand = [i for i, c in enumerate(clean) if len(c) >= 4 and c not in TITLE_STOP]
    cand.sort(key=lambda i: (-len(clean[i]), i))
    return set(cand[:k])


TITLE_CENTER = 0.16   # centro de la tarjeta del título, como fracción del alto del video (igual en todos los layouts)


def title_anchor(title_y, s):
    """Altura (0-1) del centro del título: la que elige el usuario en el editor o, si no, la misma para todos los clips."""
    if title_y is not None:
        return title_y
    return clamp((s or {}).get("title_center"), 0.05, 0.40, TITLE_CENTER)


def split_junction_center(s, H):
    """Centro vertical (0-1) de la unión cámara/gameplay en el layout 'split'.

    Es la línea exacta donde se juntan la cámara (arriba) y el gameplay (abajo); ahí es donde el
    usuario quiere el título de forma automática. Si la cámara va abajo, la unión es la misma línea.
    """
    Hc = even(H * clamp((s or {}).get("split_pct"), 5, 95, 38) / 100)
    return (Hc / H) if (s or {}).get("cam_order", "top") == "top" else ((H - Hc) / H)


def make_title_ass(path, text, W, H, fam, m, fs, y_top, y_center, dur, style="lines", red=True, bold=False, y_bottom=None, hl=None):
    """Título estilo clipero en ASS: tarjeta blanca con letras negras (o solo contorno negro), con palabras clave en rojo."""
    words = [ass_clean(w) for w in str(text).upper().split() if ass_clean(w)]
    if not words or not m:
        return False
    card = style in ("card", "lines")
    per_line = style == "lines"
    padx, pady = fs * 0.55, fs * 0.30
    maxw = W * 0.78 - (2 * padx if card else 0)
    space = text_px(m, " ", fs)
    wid = [text_px(m, w, fs) for w in words]

    def greedy(limit):
        lines, cur, cw = [], [], 0.0
        for i, w in enumerate(wid):
            add = w if not cur else cw + space + w
            if cur and add > limit:
                lines.append(cur)
                cur, cw = [i], w
            else:
                cur.append(i)
                cw = add
        if cur:
            lines.append(cur)
        return lines
    lines = greedy(maxw)
    nl = min(len(lines), 5)
    best = None
    for cuts in itertools.combinations(range(1, len(words)), nl - 1):
        idx = [0, *cuts, len(words)]
        cand = [list(range(idx[k], idx[k + 1])) for k in range(nl)]
        ws = [sum(wid[i] for i in ln) + space * (len(ln) - 1) for ln in cand]
        if max(ws) > maxw and nl == len(greedy(maxw)):
            continue
        key = (round(max(ws)), sum((x - max(ws)) ** 2 for x in ws))
        if best is None or key < best[0]:
            best = (key, cand)
    lines = best[1] if best else lines[:5]
    lw = [sum(wid[i] for i in ln) + space * (len(ln) - 1) for ln in lines]
    pitch = fs * ((1.34 if per_line else 1.12) if card else 1.08)
    bh = pitch * len(lines)
    ch = bh + (0 if per_line else 2 * pady)
    cw = max(lw) + 2 * padx
    top = (y_center * H - ch / 2) if y_center is not None else (y_bottom - ch if y_bottom is not None else y_top)
    if y_center is None and y_bottom is None:
        top = max(6.0, min(top, H * 0.30 - ch)) if ch > H * 0.13 else top
    top = max(6, min(top, H - ch - 6))
    reds = title_red_indexes(words, hl, red)
    RED, BLACK, WHITE = "&H303BFF&", "&H000000&", "&HFFFFFF&"
    base = BLACK if card else WHITE
    outline = 0 if card else max(4, int(fs * 0.13))
    out = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
           "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           f"Style: Tit,{fam},{int(fs)},{base.replace('&H','&H00').rstrip('&')},&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,{outline},{0 if card else 2},5,0,0,0,1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    t1 = ass_ts(dur)
    if card:
        f = lambda v: int(round(v))

        def rbox(w_, h_, r):
            k = 0.5523 * r
            return (f"m {f(r)} 0 l {f(w_ - r)} 0 b {f(w_ - r + k)} 0 {w_} {f(r - k)} {w_} {f(r)} l {w_} {f(h_ - r)} "
                    f"b {w_} {f(h_ - r + k)} {f(w_ - r + k)} {h_} {f(w_ - r)} {h_} l {f(r)} {h_} "
                    f"b {f(r - k)} {h_} 0 {f(h_ - r + k)} 0 {f(h_ - r)} l 0 {f(r)} b 0 {f(r - k)} {f(r - k)} 0 {f(r)} 0")
        boxes = []
        if per_line:       # una tarjeta por línea, como en los clips de TikTok
            for j, wj in enumerate(lw):
                bw = int(wj + 2 * padx)
                boxes.append((bw, int(pitch + 1), (W - bw) / 2, top + pitch * j))
        else:
            boxes.append((int(cw), int(ch), (W - int(cw)) / 2, top))
        for bw, bh, bx, by in boxes:
            out.append(f"Dialogue: 0,{ass_ts(0)},{t1},Tit,,0,0,0,,{{\\an7\\pos({f(bx)},{f(by)})\\p1\\bord0\\shad0\\1c&HFFFFFF&\\fad(120,0)}}{rbox(bw, bh, fs * 0.3)}")
    for j, ln in enumerate(lines):
        yc = top + (pady if (card and not per_line) else 0) + pitch * (j + 0.5)
        parts = [("{\\1c%s}" % (RED if i in reds else base)) + words[i] for i in ln]
        out.append(f"Dialogue: 1,{ass_ts(0)},{t1},Tit,,0,0,0,,{{\\an5\\pos({int(W / 2)},{int(yc)})\\fad(120,0)}}{' '.join(parts)}")
    Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")
    return True


# ---------------------------------------------------------------- título estilo clipero (PNG con Pillow)
EMOJI_RE = re.compile(
    "(?:[\U0001F1E6-\U0001F1FF]{2}|[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2B55\u231A\u231B\u23E9-\u23F3\u2B05-\u2B07\u2B1B\u2B1C]"
    "[\uFE0F\U0001F3FB-\U0001F3FF]?(?:\u200D[\U0001F300-\U0001FAFF\u2600-\u27BF]\uFE0F?)*)")
TITLE_STYLES = ("lines", "card", "outline")
TITLE_FONT_CANDIDATES = [
    os.environ.get("TITLE_FONT", ""),
    os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "impact.ttf"),
    os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "arialbd.ttf"),
    os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "segoeuib.ttf"),
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/system/fonts/Roboto-Black.ttf", "/system/fonts/Roboto-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
EMOJI_FONT_CANDIDATES = [
    os.environ.get("EMOJI_FONT", ""),
    str(ASSETS_DIR / "emoji.ttf"),
    "/system/fonts/NotoColorEmoji.ttf", "/system/fonts/SamsungColorEmoji.ttf",
    "/data/data/com.termux/files/usr/share/fonts/NotoColorEmoji.ttf",
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
]
_EMO_CACHE = {}
TCACHE = DATA / "tcache"
TCACHE.mkdir(parents=True, exist_ok=True)


def strip_emoji(text):
    return re.sub(r"\s+", " ", EMOJI_RE.sub("", str(text or ""))).strip()


def have_pillow():
    try:
        import PIL  # noqa: F401
        return True
    except Exception:
        return False


def find_title_font():
    for p in TITLE_FONT_CANDIDATES:
        if p and os.path.exists(p):
            return p
    return find_font()


def _emoji_font():
    from PIL import ImageFont
    if "f" in _EMO_CACHE:
        return _EMO_CACHE["f"]
    f = None
    for path in EMOJI_FONT_CANDIDATES:
        if not (path and os.path.exists(path)):
            continue
        for size in (109, 136, 128, 96, 72, 64, 48):
            try:
                cand = ImageFont.truetype(path, size)
                bb = cand.getbbox("\U0001F525")
                if bb and (bb[2] - bb[0]) > 2:
                    f = cand
                    break
            except Exception:
                f = None
        if f:
            break
    _EMO_CACHE["f"] = f
    return f


def _emoji_codepoints(cluster):
    """Código Twemoji (sin FE0F) a partir del cluster Unicode."""
    parts = []
    for ch in cluster:
        o = ord(ch)
        if o in (0xFE0F, 0x200D):  # variation selector / ZWJ se mantiene en hex de twemoji
            if o == 0x200D:
                parts.append("200d")
            continue
        if 0x1F3FB <= o <= 0x1F3FF:  # skin tone
            parts.append(f"{o:x}")
            continue
        parts.append(f"{o:x}")
    return "-".join(parts) if parts else ""


def _emoji_bundled(code):
    """v4.31 / v6.8: emojis estilo iPhone incluidos en static/emoji/ (256 px, sin descargar nada). Devuelve PIL.Image o None."""
    from PIL import Image
    base = Path(__file__).resolve().parent
    c = code.replace("-fe0f", "")
    for d in (base / "static" / "emoji", base / "app" / "static" / "emoji"):
        for name in (c, code):
            f = d / f"{name}.png"
            if f.is_file():
                try:
                    return Image.open(f).convert("RGBA")
                except Exception:
                    pass
    return None


def _emoji_twemoji_png(cluster, px):
    """Emoji a color. v6.0: intenta primero el estilo 3D (Fluent) y, si no hay red o no existe ese emoji, usa Twemoji plano.
    Se descarga una sola vez y queda guardado en assets/emoji_cache."""
    from PIL import Image
    import io as _io
    code = _emoji_codepoints(cluster)
    if not code:
        return None
    _ib = _emoji_bundled(code)                              # 1) emoji estilo iPhone incluido en la app
    if _ib is not None:
        try:
            return _ib.resize((max(1, int(px)), max(1, int(px))), Image.LANCZOS)
        except Exception:
            pass
    cache_dir = ASSETS_DIR / "emoji_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / f"{code}.png"
    d3 = cache_dir / f"3d_{code}.png"
    im = None
    for f in (d3, dest):                                    # ya descargado antes
        if f.is_file() and f.stat().st_size > 50:
            try:
                im = Image.open(f).convert("RGBA")
                break
            except Exception:
                pass
    if im is None:
        c3 = code.replace("-fe0f", "") if "-200d-" not in code else code
        cands = [(d3, f"https://cdn.jsdelivr.net/npm/@lobehub/fluent-emoji-3d@latest/assets/{c3}.webp"),
                 (d3, f"https://cdn.jsdelivr.net/npm/@lobehub/fluent-emoji-3d@latest/assets/{c3}.png"),
                 (dest, f"https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/72x72/{code}.png"),
                 (dest, f"https://cdnjs.cloudflare.com/ajax/libs/twemoji/14.0.2/72x72/{code}.png")]
        for f, url in cands:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "SmClips/6.0"})
                with urllib.request.urlopen(req, timeout=8) as r:
                    data = r.read()
                if data[:4] not in (b"\x89PNG", b"RIFF"):
                    continue
                im = Image.open(_io.BytesIO(data)).convert("RGBA")
                im.save(f, "PNG")
                break
            except Exception:
                continue
    if im is None:
        return None
    try:
        return im.resize((max(1, int(px)), max(1, int(px))), Image.LANCZOS)
    except Exception:
        return None


def _emoji_fallback_badge(cluster, px):
    """Si no hay fuente ni red: círculo de color con símbolo, NUNCA hueco vacío."""
    from PIL import Image, ImageDraw, ImageFont
    size = max(16, int(px))
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    # color según hash del emoji
    h = sum(ord(c) for c in cluster) * 2654435761 & 0xFFFFFF
    fill = ((h >> 16) & 255, (h >> 8) & 255, h & 255, 255)
    margin = max(1, size // 12)
    dr.ellipse((margin, margin, size - margin - 1, size - margin - 1), fill=fill)
    # intentar dibujar el carácter con fuente del sistema
    try:
        font = ImageFont.truetype(find_title_font() or find_font(), max(10, int(size * 0.55)))
        dr.text((size / 2, size / 2), cluster, font=font, fill=(255, 255, 255, 255), anchor="mm")
    except Exception:
        try:
            dr.text((size / 2, size / 2), "★", fill=(255, 255, 255, 255), anchor="mm")
        except Exception:
            pass
    return img


def _emoji_image(cluster, px):
    """Emoji a color ~px de alto. Orden: Twemoji cache → fuente color → badge visible (nunca None útil vacío)."""
    from PIL import Image, ImageDraw
    key = ("emo", cluster, int(px))
    if key in _EMO_CACHE and _EMO_CACHE[key] is not None:
        return _EMO_CACHE[key]
    img = None
    # 1) Twemoji PNG (mejor en Android/Termux)
    try:
        img = _emoji_twemoji_png(cluster, px)
    except Exception:
        img = None
    # 2) Fuente color local
    if img is None:
        ef = _emoji_font()
        if ef:
            for embedded in (True, False):
                try:
                    bb = ef.getbbox(cluster)
                    if not bb:
                        continue
                    x0, y0, x1, y1 = bb
                    tmp = Image.new("RGBA", (max(1, x1 - x0 + 12), max(1, y1 - y0 + 12)), (0, 0, 0, 0))
                    kwargs = {"font": ef}
                    if embedded:
                        kwargs["embedded_color"] = True
                    ImageDraw.Draw(tmp).text((4, 4), cluster, **kwargs)
                    box = tmp.getbbox()
                    if not box:
                        continue
                    tmp = tmp.crop(box)
                    # si casi transparente, falló el color font
                    extrema = tmp.getextrema()
                    if extrema and len(extrema) >= 4 and extrema[3][1] < 10:
                        continue
                    sc = px / float(max(tmp.width, tmp.height, 1))
                    img = tmp.resize((max(1, int(tmp.width * sc)), max(1, int(tmp.height * sc))), Image.LANCZOS)
                    break
                except Exception:
                    img = None
    # 3) Badge visible (nunca hueco)
    if img is None:
        img = _emoji_fallback_badge(cluster, px)
    _EMO_CACHE[key] = img
    return img


def title_red_indexes(words, hl, red):
    """Palabras en rojo: las que elige el usuario (hl) o, si no hay, 1-2 automáticas."""
    if not red:
        return set()
    clean = [re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]", "", strip_emoji(w)).lower() for w in words]
    if hl:
        hs = {re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]", "", str(h)).lower() for h in hl} - {""}
        return {i for i, c in enumerate(clean) if c and c in hs}
    return pick_red_words([w for w in words])


def make_title_png(path, text, W, style="lines", hl=None, red=True):
    """Dibuja el título como en los canales de clips: una tarjeta blanca redondeada POR LÍNEA, letras negras en mayúsculas,
    palabras clave en rojo y emojis a color. Devuelve (ancho, alto) del PNG o None si no se pudo (sin Pillow)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if not text:
        return None
    style = style if style in TITLE_STYLES else "lines"
    fs = max(18, int(W * 0.060))
    if style == "card":      # tarjeta única (estilo del ejemplo): letra más chica cuanto más largo el título → 2-3 líneas
        _n = len(text)
        fs = max(18, int(W * (0.060 if _n <= 36 else 0.052 if _n <= 60 else 0.046)))
    try:
        font = ImageFont.truetype(find_title_font(), fs)
    except Exception:
        return None
    epx = int(fs * 1.02)
    have_emo = True  # siempre ruta emoji (Twemoji/badge); no dejar huecos
    words = _title_words(text, True)
    if not words:
        return None
    plain = [("".join(s for _k, s in segs)) for segs in words]
    sp = font.getlength(" ")
    padx = fs * 0.46 if style != "outline" else fs * 0.2
    pitch = fs * (1.34 if style != "outline" else 1.2)
    maxw = W * 0.90 - 2 * padx

    def seg_w(k, s):
        return epx * 1.08 if k == "e" else font.getlength(s)
    wid = [sum(seg_w(k, s) for k, s in segs) for segs in words]

    def greedy(limit):
        lines, cur, cw = [], [], 0.0
        for i, w in enumerate(wid):
            add = w if not cur else cw + sp + w
            if cur and add > limit:
                lines.append(cur)
                cur, cw = [i], w
            else:
                cur.append(i)
                cw = add
        if cur:
            lines.append(cur)
        return lines
    lines = greedy(maxw)
    nl = len(lines)
    if 1 < nl <= 6 and len(words) <= 18:
        best = None
        for cuts in itertools.combinations(range(1, len(words)), nl - 1):
            idx = [0, *cuts, len(words)]
            cand = [list(range(idx[k], idx[k + 1])) for k in range(nl)]
            ws = [sum(wid[i] for i in ln) + sp * (len(ln) - 1) for ln in cand]
            if max(ws) > maxw:
                continue
            key = (round(max(ws)), sum((x - max(ws)) ** 2 for x in ws))
            if best is None or key < best[0]:
                best = (key, cand)
        if best:
            lines = best[1]
    lw = [sum(wid[i] for i in ln) + sp * (len(ln) - 1) for ln in lines]
    reds = title_red_indexes(plain, hl, red)
    RED, BLACK, WHITE = (235, 30, 38, 255), (17, 17, 17, 255), (255, 255, 255, 255)
    cw = int(max(lw) + 2 * padx) + 4
    chh = int(pitch * len(lines)) + 4
    S = 3
    r = fs * 0.30
    if style != "outline":
        mask = Image.new("L", (cw * S, chh * S), 0)
        md = ImageDraw.Draw(mask)
        if style == "card":
            md.rounded_rectangle([2 * S, 2 * S, (cw - 2) * S, (chh - 2) * S], radius=r * S * 1.2, fill=255)
        else:
            for k, w_ in enumerate(lw):
                bw = w_ + 2 * padx
                x0 = (cw - bw) / 2.0
                y0 = 2 + k * pitch
                md.rounded_rectangle([x0 * S, y0 * S, (x0 + bw) * S, (y0 + pitch + 1.5) * S], radius=r * S, fill=255)
        mask = mask.resize((cw, chh), Image.LANCZOS)
        canvas = Image.new("RGBA", (cw, chh), (255, 255, 255, 0))
        canvas.paste(Image.new("RGBA", (cw, chh), WHITE), (0, 0), mask)
    else:
        canvas = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    dr = ImageDraw.Draw(canvas)
    cap = font.getbbox("H")[3] - font.getbbox("H")[1]
    stroke = max(3, int(fs * 0.11)) if style == "outline" else 0
    for k, ln in enumerate(lines):
        yc = 2 + pitch * (k + 0.5)
        base = yc + cap / 2.0
        x = (cw - lw[k]) / 2.0
        for wi in ln:
            col = (RED if wi in reds else (WHITE if style == "outline" else BLACK))
            for kind, s in words[wi]:
                if kind == "e":
                    im = _emoji_image(s, epx)
                    if im is None:
                        im = _emoji_fallback_badge(s, epx)
                    canvas.alpha_composite(im, (int(x + (epx * 1.08 - im.width) / 2), int(yc - im.height / 2)))
                    x += max(epx * 1.08, im.width + 2)
                else:
                    dr.text((x, base), s, font=font, fill=col, anchor="ls",
                            stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
                    x += font.getlength(s)
            x += sp
    canvas.save(str(path), "PNG")
    return canvas.width, canvas.height


def _title_words(text, have_emoji=True):
    """Segmentos [("t", TEXTO) | ("e", emoji)]. Los emojis SIEMPRE van como "e" (Twemoji/badge, nunca hueco)."""
    out = []
    for w in str(text).split():
        segs, pos = [], 0
        for m in EMOJI_RE.finditer(w):
            if m.start() > pos:
                segs.append(("t", w[pos:m.start()].upper()))
            segs.append(("e", m.group(0)))
            pos = m.end()
        if pos < len(w):
            segs.append(("t", w[pos:].upper()))
        if segs:
            out.append(segs)
    return out



CLIP_TAGS = {
    "fire": "🔥",
    "sleep": "💤",
    "ask": "❓",
    "gold": "⭐",
    "nope": "🚫",
}


PUB_PLATFORMS = ("tiktok", "facebook", "instagram", "youtube")


def sanitize_published(v, old=None):
    """v4.6 · «Publicado»: {plataforma: {at: epoch, views: int|None, views_at: epoch|None, url: str}}. None/False en una plataforma = la quita."""
    out = dict(old or {})
    if not isinstance(v, dict):
        return out
    for k, val in v.items():
        if k not in PUB_PLATFORMS:
            continue
        if not val:
            out.pop(k, None)
            continue
        cur = dict(out.get(k) or {})
        if isinstance(val, dict):
            if val.get("at") is not None:
                cur["at"] = clamp(val.get("at"), 0, 4102444800, now())
            if "views" in val:
                if val.get("views") in (None, ""):
                    cur.pop("views", None)
                    cur.pop("views_at", None)
                else:
                    cur["views"] = int(clamp(val.get("views"), 0, 10 ** 10, 0))
                    cur["views_at"] = now()
            if val.get("url") is not None:
                cur["url"] = str(val.get("url"))[:200]
        cur.setdefault("at", now())
        out[k] = cur
    return out


def sanitize_tags(v):
    if not isinstance(v, (list, tuple)):
        return []
    out = []
    for x in v:
        k = str(x or "").strip().lower()
        if k in CLIP_TAGS and k not in out:
            out.append(k)
        # permitir pegar el emoji directo
        for kk, emo in CLIP_TAGS.items():
            if str(x).strip() == emo and kk not in out:
                out.append(kk)
    return out[:5]


def record_tag_feedback(cat, tags):
    """La IA 'aprende' qué etiquetas usas por categoría (pesos en feedback.json)."""
    if not tags:
        return
    try:
        fb = load_feedback()
        key = "tags_" + (cat or "otro")
        bucket = fb.get(key) or {}
        for t in tags:
            bucket[t] = int(bucket.get(t, 0)) + 1
        fb[key] = bucket
        (DATA / "feedback.json").write_text(json.dumps(fb, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def sanitize_hl(v):

    if not isinstance(v, (list, tuple)):
        return None
    out = []
    for x in v[:8]:
        c = re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]", "", str(x))[:30].lower()
        if c and c not in out:
            out.append(c)
    return out


def sanitize_rect(d, minv=0.04):
    """Rectángulo relativo {x,y,w,h} (0-1) o None."""
    if not isinstance(d, dict):
        return None
    x, y, w, h = (clamp(d.get(k), 0, 1, None) for k in ("x", "y", "w", "h"))
    if None in (x, y, w, h) or w < minv or h < minv:
        return None
    x, y = min(x, 1 - w), min(y, 1 - h)
    return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}


def kick_badge_text(job, s):
    """Texto del badge de la plantilla 'card'. Devuelve (texto, es_kick). Sale de «URL del canal» o del link de Kick del VOD."""
    return "", False        # v4.22: el badge de Kick se quitó (salía con el ID del VOD y tapaba el título)
    raw = str((s or {}).get("channel_url") or "").strip()
    if not raw:
        try:
            u = str(((job or {}).get("params") or {}).get("url") or "")
        except Exception:
            u = ""
        if re.search(r"kick\.com/", u, re.I):
            raw = u
    if not raw:
        return "", False
    m = re.search(r"kick\.com/([A-Za-z0-9_.-]+)", raw, re.I)
    if m:
        return "/" + m.group(1).upper(), True
    raw = re.sub(r"^https?://(www\.)?", "", raw, flags=re.I).strip().strip("/")
    raw = raw.split("/")[-1] if "/" in raw else raw
    if not raw:
        return "", False
    return (raw if raw[0] in "@/" else "/" + raw).upper()[:30], False


def make_kick_badge_png(path, text, W, kick=True):
    """Badge bajo la cámara: [K verde] /USUARIO [check verde], letras blancas con contorno oscuro.
    Devuelve (ancho, alto) o None si no hay Pillow / fuente."""
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
    except Exception:
        return None
    text = str(text or "").strip()
    if not text:
        return None
    GREEN, DARK, WHITE = (83, 252, 24, 255), (14, 14, 14, 255), (255, 255, 255, 255)
    fs = max(18, int(W * 0.060))
    try:
        font = ImageFont.truetype(find_title_font(), fs)
    except Exception:
        return None
    stroke = max(2, fs // 9)
    icon = int(fs * 1.12)
    gap = int(fs * 0.20)
    pad = stroke + 4
    tw = int(font.getlength(text))
    wid = pad * 2 + tw + (icon * 2 + gap * 2 if kick else 0)
    hgt = icon + pad * 2
    S = 4

    def outlined(mask, color):
        k = min(31, 2 * stroke * S + 1)
        k += 0 if k % 2 else 1
        big = mask.filter(ImageFilter.MaxFilter(k))
        lay = Image.new("RGBA", mask.size, (0, 0, 0, 0))
        lay.paste(DARK, mask=big)
        lay.paste(color, mask=mask)
        return lay

    img = Image.new("RGBA", (wid, hgt), (0, 0, 0, 0))
    x = pad
    if kick:
        u = (icon - 2 * stroke) * S
        m = Image.new("L", (u + 2 * stroke * S + 2, u + 2 * stroke * S + 2), 0)
        d = ImageDraw.Draw(m)
        o = stroke * S + 1
        P = lambda px, py: (o + px * u, o + py * u)
        d.rectangle([P(0, 0), P(0.30, 1)], fill=255)                                     # tallo de la K
        d.polygon([P(0.28, 0.42), P(0.60, 0.0), P(1.0, 0.0), P(0.60, 0.50)], fill=255)   # brazo de arriba
        d.polygon([P(0.60, 0.50), P(1.0, 1.0), P(0.60, 1.0), P(0.28, 0.58)], fill=255)   # brazo de abajo
        ic = outlined(m, GREEN).resize((icon, icon), Image.LANCZOS)
        img.alpha_composite(ic, (x, pad))
        x += icon + gap
    ImageDraw.Draw(img).text((x, hgt / 2.0), text, font=font, fill=WHITE, anchor="lm",
                             stroke_width=stroke, stroke_fill=DARK)
    x += tw + gap
    if kick:
        u = (icon - 2 * stroke) * S
        m = Image.new("L", (u + 2 * stroke * S + 2, u + 2 * stroke * S + 2), 0)
        d = ImageDraw.Draw(m)
        c0 = (m.width / 2.0, m.height / 2.0)
        R = u / 2.0
        pts = [(c0[0] + R * (1 + 0.10 * math.cos(8 * a)) / 1.10 * math.cos(a),
                c0[1] + R * (1 + 0.10 * math.cos(8 * a)) / 1.10 * math.sin(a))
               for a in (k * math.pi / 90 for k in range(180))]
        d.polygon(pts, fill=255)
        lay = outlined(m, GREEN)
        dl = ImageDraw.Draw(lay)
        w_ = max(2, int(u * 0.13))
        ck = [(c0[0] - R * 0.46, c0[1] + R * 0.02), (c0[0] - R * 0.12, c0[1] + R * 0.38), (c0[0] + R * 0.52, c0[1] - R * 0.34)]
        dl.line(ck, fill=WHITE, width=w_, joint="curve")
        for qx, qy in (ck[0], ck[2]):
            dl.ellipse([qx - w_ / 2, qy - w_ / 2, qx + w_ / 2, qy + w_ / 2], fill=WHITE)
        img.alpha_composite(lay.resize((icon, icon), Image.LANCZOS), (x, pad))
    img.save(path)
    return img.size


def render_card(job, name, text, W, H, fps, font):
    jd = job["dir"]
    dur = 2.0
    fs = int(H * 0.075)
    (jd / f"{name}_t.txt").write_text(wrap_lines(text, max(8, int(W * 0.86 / (fs * 0.56)))), encoding="utf-8")
    ff = f"fontfile='{_ffpath(font)}':" if font else ""
    alpha = "if(lt(t\\,0.4)\\,t/0.4\\,if(gt(t\\,1.7)\\,(2.0-t)/0.3\\,1))"
    dt = (f"drawtext={ff}textfile={name}_t.txt:expansion=none:fontsize={fs}:fontcolor=white:borderw={max(2, fs // 14)}:"
          f"bordercolor=black@0.9:line_spacing={fs // 6}:x=(w-text_w)/2:y=(h-text_h)/2:alpha='{alpha}'")
    run_ffmpeg(job, ["-f", "lavfi", "-i", f"color=c=0x101018:s={W}x{H}:r={fps}:d={dur}",
                     "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{dur}",
                     "-vf", f"vignette=PI/5,{dt},format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
                     "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", f"{name}.mp4"], name)
    return f"{name}.mp4"


# ---------------------------------------------------------------- render de un clip
# v4.16 · LINKS DE GOOGLE DRIVE: se baja el archivo completo UNA vez (original, sin recompresión) y se trabaja como un video local
DRIVE_RE = re.compile(r"https?://(?:drive|docs)\.google\.com/(?:file/(?:u/\d+/)?d/|open\?(?:[^#]*&)?id=|uc\?(?:[^#]*&)?id=)([A-Za-z0-9_-]{15,})|https?://drive\.usercontent\.google\.com/download\?(?:[^#]*&)?id=([A-Za-z0-9_-]{15,})")


def drive_file_id(url):
    m = DRIVE_RE.search(url or "")
    return (m.group(1) or m.group(2)) if m else None


def _drive_open(fid):
    """Abre la descarga de un archivo público de Drive (pasa la pantalla de confirmación de archivos grandes).
    Devuelve (respuesta, función get, cookiejar). Lanza RuntimeError con un mensaje claro si es privado, no existe o hay límite de descargas."""
    import http.cookiejar
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    ua = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"}

    def get(url, extra=None):
        req = urllib.request.Request(url, headers=dict(ua, **(extra or {})))
        return op.open(req, timeout=60)

    def html_problem(html):
        low = html.lower()
        if "accounts.google.com" in low or "servicelogin" in low or "sign in" in low[:6000] and "download" not in low[:6000]:
            return "Ese archivo de Drive es privado. En Drive: Compartir → Acceso general → «Cualquier persona con el vínculo», y pega el link otra vez."
        if "too many users" in low or "demasiados usuarios" in low or "quota" in low or "cuota" in low:
            return "Google puso un límite de descargas a ese archivo (demasiada gente lo bajó). Haz una copia en tu Drive (Archivo → Hacer una copia), compártela y pega el link de la copia."
        if "not found" in low or "no se encontr" in low or "can't be found" in low or "404" in low[:3000]:
            return "No encuentro ese archivo en Drive: revisa que el link esté completo y que no lo hayan borrado."
        return None

    r = get(os.environ.get("CH_DRIVE_URL", "https://drive.usercontent.google.com/download") + f"?id={fid}&export=download&confirm=t")
    for _ in range(3):
        if "text/html" not in (r.headers.get("Content-Type") or "").lower():
            break
        html = r.read(400000).decode("utf-8", "ignore")
        bad = html_problem(html)
        fm = re.search(r'<form[^>]+action="([^"]+)"', html)
        if not fm:
            raise RuntimeError(bad or "Drive no me dejó bajar ese archivo (no es un archivo de video público).")
        import html as _h
        act = _h.unescape(fm.group(1))
        q = {}
        for im in re.finditer(r'<input[^>]+type="hidden"[^>]*>', html):
            tag = im.group(0)
            nm, vl = re.search(r'name="([^"]+)"', tag), re.search(r'value="([^"]*)"', tag)
            if nm:
                q[nm.group(1)] = _h.unescape(vl.group(1)) if vl else ""
        q.setdefault("confirm", "t")
        r = get(act + ("&" if "?" in act else "?") + urllib.parse.urlencode(q))
    if "text/html" in (r.headers.get("Content-Type") or "").lower():
        raise RuntimeError(html_problem(r.read(400000).decode("utf-8", "ignore")) or "Drive no me dejó bajar ese archivo.")
    return r, get, cj


_DRIVE_URLS = {}      # id del trabajo -> (momento, url directa, cabeceras)  (la url firmada de Drive caduca; se renueva sola)
_DRIVE_LOCK = threading.Lock()


def drive_direct(job, refresh=False):
    """URL directa + cabeceras (cookies) para que FFmpeg lea el original de Drive por rangos, sin bajarlo entero."""
    k = job["id"]
    c = _DRIVE_URLS.get(k)
    if c and not refresh and time.time() - c[0] < 1800:
        return c[1], c[2]
    r, _get, cj = _drive_open(job["params"]["drive_id"])
    url = r.geturl()
    r.close()
    ck = "; ".join(f"{x.name}={x.value}" for x in cj)
    hdr = ("Cookie: " + ck + "\r\n" if ck else "") + "User-Agent: Mozilla/5.0 (Linux; Android 13) Chrome/120 Mobile Safari/537.36\r\n"
    _DRIVE_URLS[k] = (time.time(), url, hdr)
    return url, hdr


def download_drive(job, fid, set_orig=True):
    """Baja un archivo público de Drive («cualquier persona con el vínculo») a la carpeta del trabajo. Devuelve el nombre del archivo."""
    jd = job["dir"]
    setp(job, 2, "Conectando con Google Drive…")
    r, get, _cj = _drive_open(fid)
    total = int(r.headers.get("Content-Length") or 0)
    free = shutil.disk_usage(str(jd)).free
    if total and total > free - 500 * 1048576:
        raise RuntimeError(f"No hay espacio: el archivo pesa {total / 1073741824:.1f} GB y al celular le quedan {free / 1073741824:.1f} GB libres. Borra trabajos viejos y prueba otra vez.")
    cd = r.headers.get("Content-Disposition") or ""
    nm = re.search(r"filename\*=UTF-8''([^;]+)|filename=\"([^\"]+)\"", cd)
    ext = Path(urllib.parse.unquote((nm.group(1) or nm.group(2)) if nm else "")).suffix.lower()
    ext = ext if ext in (".mp4", ".mkv", ".mov", ".webm", ".ts", ".m4v", ".avi", ".flv") else ".mp4"
    part, final = jd / "source.part", jd / ("source" + ext)
    got, tries, last_t = 0, 0, 0.0
    with open(part, "wb") as fh:
        while True:
            try:
                while True:
                    if job.get("cancel"):
                        raise Cancelled()
                    buf = r.read(1 << 20)
                    if not buf:
                        break
                    fh.write(buf)
                    got += len(buf)
                    if time.time() - last_t > 0.7:
                        last_t = time.time()
                        pct = (got / total * 100) if total else 0
                        setp(job, 2 + 26 * pct / 100, f"Descargando de Drive… {got / 1048576:.0f} MB" + (f" de {total / 1048576:.0f} MB ({pct:.0f}%)" if total else ""))
                if total and got < total:
                    raise OSError("descarga incompleta")
                break
            except Cancelled:
                raise
            except Exception:
                tries += 1
                if tries > 6 or not got:
                    raise RuntimeError("Se cortó la descarga de Drive. Revisa tu conexión y vuelve a intentarlo.")
                time.sleep(3 * tries)          # reanuda desde donde se cortó
                r = get(r.geturl(), {"Range": f"bytes={got}-"})
    os.replace(part, final)
    if set_orig:
        job["params"]["file_name"], job["orig"] = final.name, final.name
    return final.name


def download_low_drive(job):
    """v4.17 · Drive «como Kick»: 1) baja la versión LIVIANA (≤480p) que Drive ya tiene del video (rápido, pesa una fracción);
    los clips se cortan después del ORIGINAL por rangos, sin bajarlo entero. 2) Si Drive no tiene versión liviana, baja el original completo (v4.16)."""
    p = job["params"]
    fid = p["drive_id"]
    a, b = p.get("t_from"), p.get("t_to")
    job["base_offset"] = a or 0
    cmd = ytdlp_cmd()
    if cmd:
        setp(job, 2, "Buscando la versión liviana del video en Drive…")
        args = cmd + ["--no-playlist", "--newline", "--no-warnings", "--concurrent-fragments", "4",
                      "-f", "b[height<=480]/bv*[height<=480]+ba", "--merge-output-format", "mp4", "-o", "low.%(ext)s"]
        if a or b:
            args += ["--download-sections", f"*{a or 0}-{b if b else 'inf'}"]
        args.append(p["drive_url"])
        for old in job["dir"].glob("low.*"):
            old.unlink(missing_ok=True)
        proc = subprocess.Popen(args, cwd=job["dir"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        job["proc"] = proc
        for line in proc.stdout:
            if job.get("cancel"):
                proc.terminate()
                break
            m = re.search(r"\[download\]\s+([0-9.]+)%", line)
            if m:
                pct = float(m.group(1))
                setp(job, 3 + 27 * pct / 100, f"Viendo el video desde Drive (versión liviana)… {pct:.0f}%")
        proc.wait()
        job["proc"] = None
        if job.get("cancel"):
            raise Cancelled()
        files = [f for f in job["dir"].glob("low.*") if f.suffix not in (".part", ".ytdl")]
        if proc.returncode == 0 and files:
            job["log"].append("Drive: usé su versión liviana para analizar; los clips saldrán del original en calidad completa.")
            return files[0].name
        job["log"].append("Drive no ofrece versión liviana de este video (o yt-dlp no pudo): bajo el original completo.")
    else:
        job["log"].append("Falta yt-dlp para la versión liviana de Drive: bajo el original completo.")
    fn = download_drive(job, fid)                  # plan B: original completo → se trata como video local
    p["url"], p["t_from"], p["t_to"] = "", a, b
    job["orig_info"] = probe(job["dir"] / fn)
    job["base_offset"] = 0
    return fn


def drive_clip_source(job, abs_start, abs_end, stem, cap):
    """Corta de Drive solo el tramo del clip (con margen), leyendo el original por rangos. Si no se puede, baja el original una vez y corta de ahí."""
    jd = job["dir"]
    out = f"{stem}.mp4"
    vf = f"scale=-2:'min({cap},ih)'"
    dur = max(1.0, abs_end - abs_start)

    def cut(src_args):
        for old in jd.glob(f"{stem}.*"):
            old.unlink(missing_ok=True)
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin"] + src_args[0] + ["-ss", f"{abs_start:.2f}", "-i", src_args[1],
                           "-t", f"{dur:.2f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                           "-c:a", "aac", "-b:a", "160k", out], cwd=jd, capture_output=True, text=True, timeout=1800)
        return r.returncode == 0 and (jd / out).exists() and (jd / out).stat().st_size > 2000
    for refresh in (False, True):
        try:
            url, hdr = drive_direct(job, refresh=refresh)
            if cut((["-headers", hdr, "-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "8"], url)):
                return out
        except Exception as e:
            job["log"].append(f"Drive: no pude leer el tramo por rangos ({str(e)[:90]}).")
    with _DRIVE_LOCK:                              # plan B: el original completo, una sola vez
        loc = next((f for f in jd.glob("source.*") if f.suffix not in (".part",)), None)
        if loc is None:
            job["log"].append("Drive: no se puede cortar por rangos; bajo el original completo (una sola vez).")
            try:
                loc = jd / download_drive(job, job["params"]["drive_id"], set_orig=False)
            except Exception as e:
                job["log"].append(f"Drive: tampoco pude bajar el original ({str(e)[:100]}).")
                return None
    return out if cut(([], str(loc))) else None


def download_clip_source(job, abs_start, abs_end, n, cap, prefix=None):
    """v6.7: si Termux se cerró en pleno render, el tramo ya descargado se reutiliza (no se baja otra vez)."""
    stem = prefix or f"clipsrc_{n}"
    mk = job["dir"] / f"ok_{stem}.json"
    if not prefix:
        try:
            d = json.loads(mk.read_text(encoding="utf-8"))
            f = job["dir"] / d["f"]
            if f.is_file() and f.stat().st_size == d["sz"] and abs(d["a"] - abs_start) < 0.06 and abs(d["b"] - abs_end) < 0.06:
                try:
                    job["log"].append("Reanudando: uso el tramo que ya había descargado.")
                except Exception:
                    pass
                return d["f"]
        except Exception:
            pass
    r = _download_clip_source_raw(job, abs_start, abs_end, n, cap, prefix)
    if r and not prefix:
        try:
            mk.write_text(json.dumps({"f": r, "sz": (job["dir"] / r).stat().st_size, "a": abs_start, "b": abs_end}), encoding="utf-8")
        except Exception:
            pass
    return r


def _download_clip_source_raw(job, abs_start, abs_end, n, cap, prefix=None):
    """Descarga un segmento; prefix permite precargarlo mientras se renderiza otro clip."""
    stem = prefix or f"clipsrc_{n}"
    if job["params"].get("drive_id") and job["params"].get("url"):      # v4.17: Drive se corta por rangos (no necesita yt-dlp)
        for old in job["dir"].glob(f"{stem}.*"):
            old.unlink()
        return drive_clip_source(job, abs_start, abs_end, stem, cap)
    cmd = ytdlp_cmd()
    if not cmd and not is_hls(job["params"]["url"]):
        return None
    for old in job["dir"].glob(f"{stem}.*"):
        old.unlink()
    url = job["params"]["url"]
    if is_hls(url):
        out = f"{stem}.mp4"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin"] + hls_headers(url) +
                           ["-ss", f"{abs_start:.2f}", "-t", f"{abs_end - abs_start:.2f}", "-i", url, "-vf",
                            f"scale=-2:'min({cap},ih)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                            "-c:a", "aac", "-b:a", "128k", out], cwd=job["dir"], capture_output=True, text=True)
        return out if r.returncode == 0 and (job["dir"] / out).exists() else None
    # v4.3.6: YouTube solo ofrece archivos "combinados" (video+audio juntos) en 360p; la calidad alta viene en pistas separadas.
    # Antes se pedía "b[height<=N]" (combinado) y por eso los clips de directos de YouTube salían en baja calidad.
    # Ahora se pide la mejor pista de video + la mejor de audio (yt-dlp las une con FFmpeg) y solo si falla se usa el combinado.
    if "youtu" in url.lower():
        cap = min(cap, 1080)       # 1080p sobra para una salida vertical de 1080x1920 y evita bajar 4K en el celular
    fmts = [f"bv*[height<={cap}]+ba/b[height<={cap}]/bv*+ba/b/w", f"b[height<={cap}]/b/w"]
    for fmt in fmts:
        for old in job["dir"].glob(f"{stem}.*"):
            old.unlink()
        args = cmd + ["--no-playlist", "--newline", "--no-warnings", "--concurrent-fragments", "4",
                      "-f", fmt, "--merge-output-format", "mp4",
                      "--download-sections", f"*{abs_start:.1f}-{abs_end:.1f}", "-o", f"{stem}.%(ext)s"] + dl_extra(url) + [url]
        r = subprocess.run(args, cwd=job["dir"], capture_output=True, text=True)
        files = [f for f in job["dir"].glob(f"{stem}.*") if f.suffix not in (".part", ".ytdl")]
        if r.returncode == 0 and files:
            return files[0].name
        try:
            _e = [l for l in (r.stderr or "").splitlines() if l.strip()]
            job["log"].append("yt-dlp no pudo bajar el tramo: " + (_e[-1][:220] if _e else "sin detalle")
                              + " · (si es YouTube: Ajustes → Diagnóstico → Actualizar yt-dlp)")
        except Exception:
            pass
    return None


def default_cam():
    return {"x": 0.74, "y": 0.60, "w": 0.25, "h": 0.37}


def detect_dual_screen(path, ss, dur, sw, sh):
    """Detecta si el video ya trae DOS pantallas (lado a lado o arriba/abajo) separadas por una costura recta.
    Devuelve {"axis": "v"|"h", "pos": 0..1} o None."""
    FW, FH = 320, 180
    fr = []
    for f in (0.1, 0.3, 0.5, 0.7, 0.9):
        try:
            r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(0.0, ss + dur * f):.2f}", "-i", str(path),
                                "-frames:v", "1", "-vf", f"scale={FW}:{FH},format=gray", "-f", "rawvideo", "-"],
                               capture_output=True, timeout=60)
        except Exception:
            continue
        if len(r.stdout) == FW * FH:
            fr.append(r.stdout)
    if len(fr) < 3:
        return None
    TH = 18  # salto de brillo que cuenta como "borde"

    def seams(raw, axis):
        out = {}
        if axis == "v":
            lo, hi = int(FW * 0.30), int(FW * 0.70)
            for c in range(lo, hi):
                hit = sum(1 for y in range(FH) if abs(raw[y * FW + c] - raw[y * FW + c - 1]) >= TH)
                if hit >= 0.65 * FH:
                    out[c] = hit
        else:
            lo, hi = int(FH * 0.25), int(FH * 0.75)
            for rr in range(lo, hi):
                hit = sum(1 for x in range(FW) if abs(raw[rr * FW + x] - raw[(rr - 1) * FW + x]) >= TH)
                if hit >= 0.65 * FW:
                    out[rr] = hit
        return out

    def spread(raw, axis, pos):
        """Que cada lado tenga contenido (no sea un fondo liso)."""
        vals = []
        if axis == "v":
            for x0, x1 in ((0, pos), (pos, FW)):
                px = [raw[y * FW + x] for y in range(0, FH, 3) for x in range(x0, x1, 3)]
                vals.append(statistics.pstdev(px) if len(px) > 1 else 0)
        else:
            for y0, y1 in ((0, pos), (pos, FH)):
                px = [raw[y * FW + x] for y in range(y0, y1, 3) for x in range(0, FW, 3)]
                vals.append(statistics.pstdev(px) if len(px) > 1 else 0)
        return min(vals)

    for axis in ("v", "h"):
        per = [seams(raw, axis) for raw in fr]
        votes = {}
        for d in per:
            for c in d:
                votes[c] = votes.get(c, 0) + 1
        if not votes:
            continue
        # sumo los vecinos (+-1) para tolerar compresion
        score = {c: votes.get(c - 1, 0) + votes.get(c, 0) + votes.get(c + 1, 0) for c in votes}
        best = max(score, key=lambda c: score[c])
        # una costura de verdad es UNA sola linea; varias lineas rectas = franjas/patron/interfaz, no pantalla doble
        distinct = []
        for c in sorted(votes):
            if votes[c] >= 2 and (not distinct or c - distinct[-1] > 3):
                distinct.append(c)
        if len(distinct) > 1:
            continue
        frames_with = sum(1 for d in per if any(abs(c - best) <= 1 for c in d))
        if frames_with < math.ceil(0.8 * len(fr)):
            continue
        if min(spread(raw, axis, best) for raw in fr) < 6:
            continue
        size = FW if axis == "v" else FH
        return {"axis": axis, "pos": round(best / float(size), 4)}
    return None


def resolve_auto_layout(job, sub, src, ss, dur, sw, sh, force_dual=False):
    """Elige solo el mejor diseno: video ya vertical, pantalla doble, camara pequena encontrada, o pantalla completa."""
    if force_dual:
        try:
            d = detect_dual_screen(job["dir"] / src, ss, dur, sw, sh)
        except Exception:
            d = None
        if d:
            return "dual", d
        sub["log"].append("No encontré dos pantallas en este clip → pantalla completa.")
        return "fill", None
    if sh >= sw * 1.2:
        sub["log"].append("Diseño inteligente: el video ya es vertical → pantalla completa.")
        return "fill", None
    try:
        d = detect_dual_screen(job["dir"] / src, ss, dur, sw, sh)
    except Exception as e:
        d = None
        sub["log"].append(f"No pude revisar si es pantalla doble: {str(e)[:80]}")
    if d:
        sub["log"].append("Diseño inteligente: detecté pantalla doble → apilo las dos pantallas.")
        return "dual", d
    fc = job.get("facecam")
    # solo confío en la cámara marcada por IA o por ti (la automática por color de piel se equivoca)
    if job.get("facecam_src") in ("ia", "manual", "cv", "auto", "perfil") and fc:
        if fc.get("w", 0) * fc.get("h", 0) > 0.42:
            sub["log"].append("Diseño inteligente: tu cámara ocupa casi todo el video → pantalla completa.")
            return "fill", None
        sub["log"].append("Diseño inteligente: encontré tu cámara → cámara + gameplay.")
        return "split", None
    sub["log"].append("Diseño inteligente: no hay cámara confiable ni pantalla doble → pantalla completa.")
    return "fill", None


SMART_PROMPT = """These are 2 frames from the SAME short clip of a livestream. Decide how the screen is laid out. Return ONLY JSON:
{"type": "cam_only" | "podcast" | "gameplay_cam" | "gameplay_only", "cam": {"x": <left 0-1>, "y": <top 0-1>, "w": <width 0-1>, "h": <height 0-1>} | null}
- cam_only: ONE real person on camera fills most of the picture (talking to camera, reacting, IRL walking outdoors, vlog). No video game, no second person's own camera box. This also covers "just talking" content.
- podcast: TWO OR MORE real people, each in their own camera box at the same time (a podcast, an interview, a call, a duo reaction) — not one person with a small guest bubble, but separate same-size-ish camera boxes sharing the frame. No video game is the main content.
- gameplay_cam: a video game, app or video is the main content AND the streamer's webcam is a smaller overlay on it.
- gameplay_only: a game or screen with no streamer webcam visible.
"cam" only for gameplay_cam: a tight box around the webcam picture (relative to the whole image, origin top-left), otherwise null."""


def smart_layout(job, sub, src, ss, dur, sw, sh, fc, n):
    """Decide por clip: cámara sola -> 'solo'; juego con cámara -> 'split'; juego sin cámara -> 'game'."""
    jd = job["dir"]
    if sh >= sw * 1.2:
        sub["log"].append("Automático: el video ya es vertical → solo cámara.")
        return "solo", None
    job_fc_ok = bool(job.get("facecam")) and job.get("facecam_src") in ("ia", "manual", "cv", "auto", "perfil")
    if (job.get("params") or {}).get("category") == "podcast" and not has_llm():
        sub["log"].append("Automático: el stream es un podcast → Dos personas (una arriba, otra abajo).")
        return "duo", None
    if has_llm():
        try:
            content = []
            for k, frac in enumerate((0.3, 0.7)):
                name = f"smart_{n}_{k}.jpg"
                r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{max(0.0, ss + dur * frac):.2f}", "-i", str(jd / src),
                                    "-frames:v", "1", "-vf", "scale='min(640,iw)':-2", "-q:v", "5", name], cwd=jd, capture_output=True)
                if r.returncode == 0 and (jd / name).exists():
                    content.append(img_block(jd / name))
            if content:
                content.append({"type": "text", "text": "Return the JSON now."})
                o = extract_json(call_ai(SMART_PROMPT, content, max_tokens=300), "{")
                kind = o.get("type")
                if kind == "cam_only":
                    sub["log"].append("Automático: detecté cámara sola (IRL o video hablando) → modo Solo cámara.")
                    return "solo", None
                if kind == "podcast":
                    sub["log"].append("Automático: detecté podcast/dos personas → Dos personas (una arriba, otra abajo).")
                    return "duo", None
                if kind == "gameplay_only":
                    sub["log"].append("Automático: detecté gameplay sin cámara → solo gameplay.")
                    return "game", None
                if kind == "gameplay_cam":
                    if job.get("facecam_src") == "perfil" and job_fc_ok:
                        sub["log"].append("Automático: cámara + gameplay → uso la cámara y el gameplay fijos del streamer.")
                        return "split", None
                    cam = o.get("cam") or {}
                    x, y, w, h = (clamp(cam.get(k), 0, 1, None) for k in ("x", "y", "w", "h"))
                    if None not in (x, y, w, h) and 0.05 <= w <= 0.7 and 0.05 <= h <= 0.7:
                        sub["log"].append("Automático: detecté gameplay con cámara → Cámara + Gameplay.")
                        return "split", {"x": round(min(x, 1 - w), 4), "y": round(min(y, 1 - h), 4), "w": round(w, 4), "h": round(h, 4)}
                    if job_fc_ok:
                        sub["log"].append("Automático: gameplay con cámara (uso la cámara guardada) → Cámara + Gameplay.")
                        return "split", None
                    sub["log"].append("Automático: gameplay pero no ubiqué la cámara → solo gameplay.")
                    return "game", None
        except Cancelled:
            raise
        except Exception as e:
            sub["log"].append(f"Automático: la IA falló ({str(e)[:70]}); uso la cámara guardada.")
    if job_fc_ok and fc and fc.get("w", 0) * fc.get("h", 0) <= 0.42:
        sub["log"].append("Automático (sin IA): hay cámara pequeña → Cámara + Gameplay.")
        return "split", None
    sub["log"].append("Automático (sin IA): sin cámara pequeña → Solo cámara.")
    return "solo", None


def duo_crops(people, sw, sh, W, Ht, Hb):
    """Dos recortes (arriba y abajo), cada uno centrado en una persona. Sin personas detectadas: mitad izquierda arriba, mitad derecha abajo."""
    outs = []
    for k, hh in enumerate((Ht, Hb)):
        p = people[k] if people and len(people) > k else None
        asp = W / float(hh)
        if p:
            fx, fy, fw, fh = p["x"] * sw, p["y"] * sh, p["w"] * sw, p["h"] * sh
            cw = max(fw * 4.4, 0.2 * sw)
            ch = cw / asp
            if ch < fh * 3.2:
                ch = fh * 3.2
                cw = ch * asp
            cx, cy = fx + fw / 2, fy + fh / 2 + 0.16 * ch              # la cara queda un poco por encima del centro
        else:
            cw, ch = sw / 2.0, sh
            if cw / ch > asp:
                cw = ch * asp
            else:
                ch = cw / asp
            cx, cy = sw * (0.25 if k == 0 else 0.75), sh / 2.0
        if cw > sw:
            cw, ch = sw, sw / asp
        if ch > sh:
            ch, cw = sh, sh * asp
        x = min(max(cx - cw / 2, 0), sw - cw)
        y = min(max(cy - ch / 2, 0), sh - ch)
        cw_i, ch_i = max(2, int(cw) // 2 * 2), max(2, int(ch) // 2 * 2)
        outs.append((cw_i, ch_i, min(int(x) // 2 * 2, int(sw) - cw_i), min(int(y) // 2 * 2, int(sh) - ch_i)))
    return outs


def render_clip(job, sub, item, s, fc):
    jd = job["dir"]
    n = item["n"]
    start, end = float(item["start"]), float(item["end"])
    dur = max(3.0, end - start)
    _px_peak = item.get("t_peak")
    s = PCX.apply_item_overrides(item, s, min(max((float(_px_peak) - start) if _px_peak is not None else dur * 0.6, 0.8), max(0.8, dur - 0.8)), dur) if PCX else s
    orig = clip_by_i(job, item.get("i")) if item.get("i") is not None else None
    if orig:
        item.setdefault("music_risk", orig.get("music_risk", 0))
        item.setdefault("safety", orig.get("safety", "soft"))
    layout = item.get("layout")if item.get("layout") in LAYOUTS else s["layout"]
    cx_ = clamp(item.get("cx"), 0, 1, 0.5)
    cy_ = clamp(item.get("cy"), 0, 1, 0.5)
    zoom_ = clamp(item.get("zoom"), 1, 4, 1.0)
    show_title = item.get("title_on") if item.get("title_on") is not None else s["titles"]
    show_title = bool(show_title) and bool(item.get("title"))
    title_style = item.get("title_style") if item.get("title_style") in TITLE_STYLES else s.get("title_style", "lines")
    title_red = bool(item.get("title_red")) if item.get("title_red") is not None else bool(s.get("title_red", True))
    title_hl = sanitize_hl(item.get("title_hl"))
    cam_item, game_item = sanitize_rect(item.get("cam")), sanitize_rect(item.get("game"))
    title_y = clamp(item.get("title_y"), 0.02, 0.98, None) if item.get("title_y") is not None else None
    logo_xv = clamp(item.get("logo_x"), 0, 1, None) if item.get("logo_x") is not None else s.get("logo_x")
    logo_yv = clamp(item.get("logo_y"), 0, 1, None) if item.get("logo_y") is not None else s.get("logo_y")
    W, H = out_dims(layout, s["resolution"])
    fps = int(s["fps"]) if s["fps"] != "original" else int(min(60, max(24, round(job["meta"]["fps"]))))
    pad = 3.0
    rel_peak = item.get("t_peak")
    rel_peak = (float(rel_peak) - start) if rel_peak is not None else dur * 0.6
    rel_peak = min(max(rel_peak, 0.8), max(0.8, dur - 0.8))
    font = find_font()

    # ---- fuente del clip
    src, ss, sw, sh, has_audio = None, start, job["meta"]["width"], job["meta"]["height"], job["has_audio"]
    prefetched = None
    if job["params"]["url"] and not item.get("preview"):     # v4.6: la vista previa real del editor usa el VOD ya bajado (rápido)
        a_abs = max(0.0, job["base_offset"] + start - pad)
        ci = item.get("i")
        if ci is not None and (jd / f"prefetch_{ci}.ready").is_file():
            prefetched_files = [f for f in jd.glob(f"prefetch_{ci}.*")
                                if f.suffix not in (".part", ".ytdl", ".ready")]
            if prefetched_files:
                prefetched = prefetched_files[0].name
                (jd / f"prefetch_{ci}.ready").unlink(missing_ok=True)
        if prefetched:
            z = prefetched
            sub["stage"] = "Usando descarga anticipada · renderizando…"
            sub["progress"] = max(sub.get("progress", 0), 3)
        else:
            setp(sub, 3, "Descargando el clip en alta calidad…")
            z = download_clip_source(job, a_abs, job["base_offset"] + end + pad, n, 2160 if int(s["resolution"]) >= 1080 else 1080)
        if z:
            info = probe(jd / z)
            src, ss, sw, sh, has_audio = z, job["base_offset"] + start - a_abs, info["width"], info["height"], info["has_audio"]
        else:
            sub["log"].append("No pude bajar la calidad alta; uso la calidad de análisis (baja).")
    if src is None:
        if job["params"].get("file_name"):
            src = job["orig"]
            sw, sh = job["orig_info"]["width"], job["orig_info"]["height"]
        else:
            src = job["low"]

    # ---- v4.24 layout inteligente: si el clip es de SOLO cámara, nunca sale como «cámara + gameplay» (se vería repetido o vacío)
    duo_people, duo_ht = None, None
    _auto_pick = (item.get("layout") or s.get("layout")) in ("auto", "smart")
    if CAZ and layout in ("split", "card", "flotante", "circle", "smart", "auto"):
        try:
            _sc = rc_get(job, "scene", start, dur)
            if _sc is None:
                _sc = CAZ.scene_kind(job, start, start + dur)
                rc_put(job, "scene", start, dur, _sc)
            if _sc.get("kind") == "duo" and _auto_pick:
                sub["log"].append("Layout inteligente: detecté DOS personas → Dos personas (una arriba, otra abajo).")
                layout, duo_people = "duo", _sc.get("people")
            elif _sc.get("kind") == "cam_only" and layout != "auto" and not (layout == "smart" and has_llm()):
                sub["log"].append("Layout inteligente: este clip es de solo cámara → Solo cámara (no cámara + gameplay).")
                layout = "solo"
        except Cancelled:
            raise
        except Exception:
            pass
    # ---- diseno inteligente
    dual = None
    if layout == "smart":
        _rk = rc_get(job, "smart", start, dur)
        if _rk is None:
            _rk = smart_layout(job, sub, src, ss, dur, sw, sh, fc, n)
            if has_llm():
                rc_put(job, "smart", start, dur, _rk)
        layout, fc_o = _rk
        if fc_o:
            fc = fc_o
    if layout in ("auto", "dual"):
        _ak = "auto" + ("D" if layout == "dual" else "")
        _rk = rc_get(job, _ak, start, dur)
        if _rk is None:
            _rk = resolve_auto_layout(job, sub, src, ss, dur, sw, sh, force_dual=(layout == "dual"))
            rc_put(job, _ak, start, dur, _rk)
        layout, dual = _rk
    if layout == "solo":        # v4.19: «solo cámara» siempre sin bordes: borroso o negro según lo que eligió el cliente
        layout = "solonegro" if s.get("solo_style") == "negro" else "soloblur"
    if layout == "fill" and s.get("ai_reframe", True) and sw > sh and abs(cx_ - 0.5) < 0.001 and has_llm() and not s.get("follow_face"):
        try:
            _fk = rc_get(job, "focus", start, dur)
            if _fk is None:
                _fk = (ai_focus_x(job, src, ss, dur, n),)
                if _fk[0] is not None:
                    rc_put(job, "focus", start, dur, _fk)
            fx = _fk[0]
            if fx is not None:
                cwf = min(1.0, (W / H) * (sh / sw))
                left = min(max(fx - cwf / 2, 0.0), 1.0 - cwf)
                cx_ = left / (1.0 - cwf) if cwf < 0.999 else 0.5
                sub["log"].append(f"Reencuadre con IA: centro el video en {int(fx * 100)}% del ancho.")
        except Exception as e:
            sub["log"].append(f"No pude reencuadrar con IA: {str(e)[:80]}")

    if cam_item:          # recorte de cámara elegido por ti para este clip
        fc = cam_item
    game_rect = game_item or sanitize_rect(job.get("gamerect"))   # recorte de gameplay (por clip o del directo)
    cam_known = bool(cam_item) or job.get("facecam_src") in ("ia", "manual", "cv", "auto", "perfil")
    # v4.1: si el diseno usa camara + gameplay pero NO hay camara ubicada (o la "camara" es casi todo el cuadro),
    # arriba y abajo saldria la MISMA imagen (video duplicado). En ese caso se usa un solo video a pantalla completa.
    if layout in ("split", "circle") and not game_rect:
        _fa = float((fc or {}).get("w", 0) or 0) * float((fc or {}).get("h", 0) or 0)
        if not cam_known or _fa > 0.62:
            sub["log"].append("Cámara+Gameplay sin cámara ubicada: usé un solo video a pantalla completa (evita que se vea repetido).")
            layout = "fill"

    lbg = sanitize_lbg(item.get("lbg"), legacy_black=(layout == "solonegro"))   # v4.22: el fondo es una opción, ya no un layout aparte
    if layout == "solonegro":
        layout = "soloblur"
    flv = sanitize_fl(item.get("fl"))
    alpha = bool(lbg["mode"] == "none" and layout in ("flotante", "soloblur", "solo"))
    is_solo = layout in ("solo", "soloblur")
    # ---- recorte de bandas negras: solo videos "normales" (TikTok, etc.), nunca gameplay/directos con cámara
    trim_crop = None
    if layout in ("fill", "solo", "solonegro", "soloblur", "cam", "horizontal") and not cam_known and not game_rect and not s.get("safe_mode"):
        try:
            _bb = detect_black_bars(src, ss, dur, sw, sh)
            if _bb:
                trim_crop = f"crop={_bb[2]}:{_bb[3]}:{_bb[0]}:{_bb[1]}"
                sub["log"].append(f"Recorté las bandas negras: me quedo con la parte donde hay imagen ({_bb[2]}x{_bb[3]}).")
                sw, sh = _bb[2], _bb[3]
        except Exception as e_bb:
            sub["log"].append(f"No pude detectar bandas negras ({str(e_bb)[:70]}).")

    # ---- seguir la accion (solo recorte del gameplay)
    gx_expr = None
    if s["follow_action"] and ((s["game_fit"] == "crop" and layout in ("split", "circle", "game", "card")) or layout == "fill"):
        setp(sub, 8, "Siguiendo la acción…")
        try:
            if layout == "split":
                Hc = even(H * s["split_pct"] / 100)
                rw, rh = W, H - Hc
            elif layout == "card":
                rw, rh = W, H       # v4.3.6: el gameplay ocupa todo el cuadro
            else:
                rw, rh = W, H
            pts = motion_track(jd / src, ss, dur, rw, rh, sw, sh, fc if layout not in ("game", "fill") else None)
            if pts:
                gx_expr = pl_expr(pts)
        except Exception as e:
            sub["log"].append(f"No pude seguir la acción: {str(e)[:80]}")
    gx_val = gx_expr if gx_expr else f"{clamp(s['game_x'], 0, 100, 50) / 100.0:.3f}"
    fill_x = gx_expr if (gx_expr and layout == "fill") else f"{cx_:.3f}"
    if s.get("follow_face") and layout == "fill" and sw > sh and (has_llm() or PCX):
        try:
            tpts = None
            if PCX:
                tpts = PCX.face_track_pts(jd / src, ss, dur, W, H, sw, sh)
            if not tpts and has_llm():
                tpts = ai_track_x(job, src, ss, dur, n, W, H, sw, sh)
            if tpts:
                fill_x = pl_expr(tpts)
                sub["log"].append(f"Seguimiento de cara: {len(tpts) - 2} puntos de control suavizados.")
        except Exception as e:
            sub["log"].append(f"No pude seguir la cara: {str(e)[:80]}")

    # ---- subtitulos (transcripcion)
    cap = None
    cap_raw = None
    mute_r = []
    edited = item.get("cap_lines") or []
    need_tr = (s["captions"] and not edited) or s["mute_profanity"]
    if need_tr and not has_stt():
        if s["mute_profanity"]:
            sub["log"].append("No pude tapar groserías: falta la clave de OpenAI (Ajustes).")
    elif need_tr:
        try:
            _wl = str(s.get("whisper_lang") or s.get("caption_lang") or "")
            _wp = s.get("dictionary", "")
            cap_raw = stt_cache_get(job, start, dur, _wl, _wp)
            if cap_raw is not None:
                sub["log"].append("Subtítulos: usé la transcripción ya guardada (más rápido).")
            else:
                setp(sub, 12, "Escuchando el clip (subtítulos / groserías)…")
                capf = f"cap_{n}.mp3"
                run_ffmpeg(sub, ["-ss", f"{ss:.2f}", "-t", f"{dur:.2f}", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
                                 "-b:a", "48k", capf], f"cap{n}")
                cap_raw = whisper(jd / capf, verbose=True, prompt=_wp, language=_wl)
                stt_cache_put(job, start, dur, _wl, _wp, cap_raw)
        except Cancelled:
            raise
        except Exception as e:
            sub["log"].append(f"No pude transcribir el clip: {str(e)[:120]}")
    if s["mute_profanity"] and cap_raw:
        mute_r = profane_ranges(cap_raw.get("words") or [], dur)
        sub["log"].append(f"Tapé {len(mute_r)} grosería(s)." if mute_r else "No encontré groserías en este clip.")
    if edited and s["captions"]:
        ew = []
        for ln in edited[:80]:
            try:
                a, b, tx = float(ln[0]), float(ln[1]), str(ln[2]).strip()
            except Exception:
                continue
            toks = tx.split()
            if not toks or b <= a:
                continue
            step = (b - a) / len(toks)
            ew += [{"word": t, "start": a + k * step, "end": a + (k + 1) * step} for k, t in enumerate(toks)]
        cap = {"words": ew} if ew else None
    elif s["captions"] and cap_raw:
        cap = cap_raw
    if cap and s.get("caption_lang") and not edited and has_llm():
        try:
            cap = translate_cap(cap, s["caption_lang"])
            sub["log"].append("Subtítulos traducidos.")
        except Exception as e:
            sub["log"].append(f"No pude traducir los subtítulos: {str(e)[:80]}")
    if cap and s["mute_profanity"] and cap.get("words"):
        cap = dict(cap, words=[dict(w, word=censor_text(w.get("word", ""))) for w in cap["words"]])

    sfx = None
    if s["sfx"] != "none":
        try:
            sfx = sfx_asset(s["sfx"])
        except Exception as e:
            sub["log"].append(f"No pude crear el efecto de sonido: {str(e)[:80]}")
    music = asset_path(s["music"]) if s["music"] else None
    logo = asset_path(s["logo"]) if s["logo"] else None
    use_kick = kick_logo_for(job)   # solo los streamers de tu lista llevan el logo blanco de Kick
    # marca de agua eliminada; solo en «Solo cámara» se usa el logo propio del streamer (centrado debajo del video), si no lleva logo de Kick
    logo = logo if (is_solo and logo and not use_kick) else None
    _using_default_wm = False
    crf = {"alta": 16, "media": 22, "baja": 28}.get(s["quality"], 23)
    vpre = "ultrafast" if s.get("dest_preset") == "draft" else "veryfast"
    if MAN:                      # v4.5 (29): modo batería Auto/Rápido/Ahorro
        try:
            _pw = MAN.power_mode(str(load_config().get("power_mode") or "auto"), MAN.battery())
            _pp = MAN.preset_for(_pw, s.get("dest_preset") == "draft")
            vpre, crf = _pp["preset"], crf + _pp["crf_add"]
            sub["power"] = _pw
        except Exception:
            pass
    if s.get("hq_export"):
        crf = min(crf, 14)  # más calidad (archivo más grande); no es HDR real
    fps = int(s["fps"]) if s.get("fps") and s["fps"] != "original" else fps
    if s.get("export_60"):
        fps = 60
    cx, cy, cw, ch = cam_rect_px(fc, sw, sh)
    camcrop = f"crop={cw}:{ch}:{cx}:{cy}"
    fit = "crop" if layout == "split" else s["game_fit"]   # v6.6: el dividido sale IGUAL que la vista previa del editor (gameplay completo en su mitad, sin franja ni blur)
    main_name = f"main_{n}.webm" if alpha else f"main_{n}.mp4"

    solo_w = even(W * SOLO_W)
    solo_h = even(H * SOLO_H)
    solo_x = even((W - solo_w) / 2)
    solo_y = even(H * SOLO_Y)

    # ---- plantilla 'card': fondo borroso + gameplay + cámara redondeada arriba + badge (Kick) debajo de la cámara
    card = None
    if layout == "card":
        c_w = even(W * CARD_CAM_W)      # tarjeta grande y de tamaño fijo: la cámara se recorta (centrada) para llenarla
        c_h = even(H * CARD_CAM_H)
        _cy = even(H * CARD_CAM_Y)
        _badge_h = int(W * 0.06)
        _top = _cy + c_h + int(H * 0.010) + _badge_h + int(H * 0.012)   # el gameplay empieza DEBAJO de la cámara y el badge
        _bot = even(H * 0.96)
        card = {"w": c_w, "h": c_h, "x": even((W - c_w) / 2), "y": _cy,
                "band_y": even(_top), "band_h": even(max(H * 0.30, _bot - _top)), "crop": None, "gw": even(sw), "gh": even(sh)}
        if game_rect:
            gx0, gy0, gw0, gh0 = cam_rect_px(game_rect, sw, sh)
            card.update(crop=(gx0, gy0), gw=gw0, gh=gh0)
        elif cam_known:
            gx0, gy0, gw0, gh0 = game_rect_without_cam(fc, sw, sh)
            card.update(crop=(gx0, gy0), gw=gw0, gh=gh0)
        else:
            sub["log"].append("Plantilla tarjeta: no sé dónde está tu cámara; ajústala en Editar → cámara.")
        _bt, _bk = kick_badge_text(job, s)
        if use_kick:
            _bt = ""
        card["badge_text"] = _bt
        card["badge"] = None
        if _bt:
            try:
                card["badge"] = make_kick_badge_png(jd / f"badge_{n}.png", _bt, W, _bk)
            except Exception as e_b:
                sub["log"].append(f"No pude dibujar el badge ({str(e_b)[:80]}); uso texto simple.")
        card["badge_y"] = card["y"] + card["h"] + int(H * 0.010)
        _bh_real = card["badge"][1] if card["badge"] else int(W * 0.06)
        if card["badge"] or card.get("badge_text"):
            _nt = even(card["badge_y"] + _bh_real + int(H * 0.012))
            card["band_y"], card["band_h"] = _nt, even(max(H * 0.30, even(H * 0.96) - _nt))
        else:       # sin badge: el gameplay empieza casi pegado a la cámara (como el ejemplo) y el resto queda borroso
            _nt = even(card["y"] + card["h"] - int(H * 0.004))
            card["band_y"], card["band_h"] = _nt, even(min(H * CARD_BAND_H, max(H * 0.30, even(H * 0.96) - _nt)))
        card["title_c"] = (card["badge_y"] + (card["badge"][1] if card["badge"] else int(W * 0.06))) / float(H) + 0.045
        # v4.3.6: SIN BLUR. El gameplay llena todo el cuadro (9:16) y la cámara va ENCIMA, arriba.
        card["band_y"], card["band_h"] = 0, even(H)
        card["pan"] = gx_expr if gx_expr else f"{cx_:.3f}"

    # ---- v4.22 plantilla 'flotante': fondo + ventana de gameplay centrada + cámara redonda encima + badge debajo
    fl = None
    if layout == "flotante":
        _g, _c = flv["game"], flv["cam"]
        fl = {"gx": even(W * _g["x"]), "gy": even(H * _g["y"]), "gw": max(16, even(W * _g["w"])), "gh": max(16, even(H * _g["h"])),
              "cx": even(W * _c["x"]), "cy": even(H * _c["y"]), "cw": max(16, even(W * _c["w"])), "ch": max(16, even(H * _c["h"])),
              "crop": None, "gsw": even(sw), "gsh": even(sh), "badge": None}
        if game_rect:
            gx0, gy0, gw0, gh0 = cam_rect_px(game_rect, sw, sh)
            fl.update(crop=(gx0, gy0), gsw=gw0, gsh=gh0)
        elif cam_known:
            gx0, gy0, gw0, gh0 = game_rect_without_cam(fc, sw, sh)
            fl.update(crop=(gx0, gy0), gsw=gw0, gsh=gh0)
        else:
            sub["log"].append("Cámara flotante: no sé dónde está tu cámara; ajústala en Editar → cámara.")
        fl["title_c"] = max(0.045, _c["y"] / 2.0)
        if flv["badge"] and not use_kick:
            _bt, _bk = kick_badge_text(job, s)
            if _bt:
                try:
                    fl["badge"] = make_kick_badge_png(jd / f"badge_{n}.png", _bt, W, _bk)
                except Exception as e_b:
                    sub["log"].append(f"No pude dibujar el badge ({str(e_b)[:80]}).")
        fl["badge_y"] = int(fl["gy"] + fl["gh"] - (fl["badge"][1] if fl["badge"] else int(W * 0.06)) * 0.55)

    # ---- plantilla 'ometv': el video trae dos camaras lado a lado (streamer a la DERECHA, visitante a la IZQUIERDA).
    # Salida vertical: streamer ARRIBA, visitante ABAJO, titulo chico en la union y logo (Kick) justo debajo del video.
    ometv = None
    if layout == "ometv":
        _oh = even(H * OMETV_H / 2)
        _ot = even(H * OMETV_TOP)
        ometv = {"h": _oh, "top": _ot, "mid": _ot + _oh, "bottom": _ot + 2 * _oh,
                 "x": clamp(item.get("ometv_x"), 0.2, 0.8, OMETV_SPLIT_X),
                 "crop": ometv_crop(item)}

    mc_rects, mc_geom, mc_o, mc_segs = None, None, None, []
    if layout == "multicam":
        mc_rects = multicam_rects(job, item)
        mc_o = multicam_opts(item)
        mc_geom = multicam_geom(W, H, mc_o)
        if mc_o.get("speak") and mc_o.get("grow", 0) > 0:
            try:
                mc_segs = multicam_speakers(job, src, ss, dur, mc_rects, mc_o)
                sub["log"].append(f"Multicámara: marqué {len(mc_segs)} tramos de quién habla (aproximado, por movimiento de la cara).")
            except Exception as e_sp:
                mc_segs = []
                sub["log"].append(f"Multicámara: no pude detectar quién habla ({str(e_sp)[:80]}); queda todo del mismo tamaño.")

    def build(mode):
        """mode: 'ass' (subtitulos animados) | 'simple' (drawtext) | 'none' (sin textos)."""
        inputs = ["-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", src]
        idx = [1]

        def add_in(args):
            inputs.extend(args)
            idx[0] += 1
            return idx[0] - 1

        parts = []
        if layout in ("horizontal", "entero"):      # entero = el cuadro COMPLETO del stream, sin recortar ni acercar, centrado sobre negro (vertical)
            parts.append(f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black[vb]")
        elif layout == "cam":
            parts.append(f"[0:v]{camcrop},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[vb]")
        elif layout == "game":
            if game_rect:
                gx0, gy0, gw0, gh0 = cam_rect_px(game_rect, sw, sh)
                parts += [f"[0:v]crop={gw0}:{gh0}:{gx0}:{gy0}[gsrc]", game_region("gsrc", "vb", W, H, fit, gx_val)]
            else:
                parts.append(game_region("0:v", "vb", W, H, fit, gx_val))
        elif layout == "fill":
            sc = max(W / float(sw), H / float(sh)) * zoom_
            sw2, sh2 = max(W, even(sw * sc)), max(H, even(sh * sc))
            parts.append(f"[0:v]scale={sw2}:{sh2},crop={W}:{H}:x='(iw-ow)*({fill_x})':y='(ih-oh)*{cy_:.3f}'[vb]")
        elif layout == "dual":
            m = 0.012
            if dual["axis"] == "v":
                Ht = even(H / 2)
                Hb = H - Ht
                lw = even(sw * max(0.2, dual["pos"] - m))
                rx = even(sw * min(0.8, dual["pos"] + m))
                rw = max(2, even(sw - rx))
                parts += ["[0:v]split=2[da][db]",
                          f"[da]crop={lw}:{even(sh)}:0:0,scale={W}:{Ht}:force_original_aspect_ratio=increase,crop={W}:{Ht}[dt]",
                          f"[db]crop={rw}:{even(sh)}:{rx}:0,scale={W}:{Hb}:force_original_aspect_ratio=increase,crop={W}:{Hb}[dm]",
                          "[dt][dm]vstack=inputs=2[vb]"]
            else:
                share = min(0.65, max(0.35, dual["pos"]))
                Ht = even(H * share)
                Hb = H - Ht
                th = even(sh * max(0.2, dual["pos"] - m))
                ry = even(sh * min(0.8, dual["pos"] + m))
                bh = max(2, even(sh - ry))
                parts += ["[0:v]split=2[da][db]",
                          f"[da]crop={even(sw)}:{th}:0:0,scale={W}:{Ht}:force_original_aspect_ratio=increase,crop={W}:{Ht}[dt]",
                          f"[db]crop={even(sw)}:{bh}:0:{ry},scale={W}:{Hb}:force_original_aspect_ratio=increase,crop={W}:{Hb}[dm]",
                          "[dt][dm]vstack=inputs=2[vb]"]
        elif layout == "duo":
            duo_ht = even(H / 2)
            _pp = duo_people
            if not _pp and CAZ:
                try:
                    _s2 = CAZ.scene_kind(job, start, start + dur)
                    _pp = _s2.get("people") if _s2.get("kind") == "duo" else None
                except Exception:
                    _pp = None
            (c0w, c0h, c0x, c0y), (c1w, c1h, c1x, c1y) = duo_crops(_pp, sw, sh, W, duo_ht, H - duo_ht)
            parts += ["[0:v]split=2[da][db]",
                      f"[da]crop={c0w}:{c0h}:{c0x}:{c0y},scale={W}:{duo_ht}[dt]",
                      f"[db]crop={c1w}:{c1h}:{c1x}:{c1y},scale={W}:{H - duo_ht}[dm]",
                      "[dt][dm]vstack=inputs=2[vb]"]
        elif layout == "flotante":
            gw_, gh_ = fl["gsw"], fl["gsh"]
            if lbg["mode"] == "blur":
                parts.append("[0:v]split=3[fbs][fgs0][fcs]")
                parts.append(f"[fbs]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur={lbg['blur']}:3,eq=brightness=-0.12[fbg]")
            else:
                parts.append("[0:v]split=2[fgs0][fcs]")
                _bi = add_in(["-f", "lavfi", "-t", f"{dur:.3f}", "-i", lbg_source(lbg, W, H, fps)])
                parts.append(f"[{_bi}:v]format={'yuva420p' if alpha else 'yuv420p'}[fbg]")
            parts.append(f"[fgs0]crop={gw_}:{gh_}:{fl['crop'][0]}:{fl['crop'][1]}[fgs]" if fl["crop"] else "[fgs0]null[fgs]")
            scg = max(fl["gw"] / float(gw_), fl["gh"] / float(gh_)) * zoom_
            sw5, sh5 = max(fl["gw"], even(gw_ * scg)), max(fl["gh"], even(gh_ * scg))
            gpan = gx_expr if gx_expr else f"{cx_:.3f}"
            gline = f"[fgs]scale={sw5}:{sh5},crop={fl['gw']}:{fl['gh']}:x='(iw-ow)*({gpan})':y='(ih-oh)*{cy_:.3f}'"
            if flv["gr"] > 0.001:
                gmk = make_round_mask(job, fl["gw"], fl["gh"], int(fl["gw"] * flv["gr"]))
                gmi = add_in(["-loop", "1", "-i", gmk])
                parts += [gline + ",format=yuva420p[fga]", f"[fga][{gmi}:v]alphamerge[fgr]"]
            else:
                parts.append(gline + "[fgr]")
            cmk = make_round_mask(job, fl["cw"], fl["ch"], int(fl["cw"] * flv["radius"]))
            cmi = add_in(["-loop", "1", "-i", cmk])
            parts += [f"[fcs]{camcrop},scale={fl['cw']}:{fl['ch']}:force_original_aspect_ratio=increase,"
                      f"crop={fl['cw']}:{fl['ch']},format=yuva420p[fcf]",
                      f"[fcf][{cmi}:v]alphamerge[fcr]",
                      f"[fbg][fgr]overlay={fl['gx']}:{fl['gy']}:format=auto[fb1]",
                      f"[fb1][fcr]overlay={fl['cx']}:{fl['cy']}:format=auto[fb2]"]
            if fl["badge"]:
                kbi = add_in(["-loop", "1", "-i", str(jd / f"badge_{n}.png")])
                parts += [f"[{kbi}:v]format=rgba[fbd]",
                          f"[fb2][fbd]overlay=x={int((W - fl['badge'][0]) / 2)}:y={fl['badge_y']}:shortest=1:format=auto[vb]"]
            else:
                parts.append("[fb2]null[vb]")
        elif layout == "soloblur":
            # v4.15: cámara de borde a borde SIN esquinas redondeadas; el resto del cuadro lleva la misma imagen desenfocada
            scb = max(W / float(sw), solo_h / float(sh)) * zoom_
            swb, shb = max(W, even(sw * scb)), max(solo_h, even(sh * scb))
            if lbg["mode"] == "blur":
                parts += ["[0:v]split=2[sa][sb]",
                          f"[sa]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur={lbg['blur']}:3,eq=brightness=-0.12[sbg]"]
                _sfin = "sb"
            else:
                _bi = add_in(["-f", "lavfi", "-t", f"{dur:.3f}", "-i", lbg_source(lbg, W, H, fps)])
                parts.append(f"[{_bi}:v]format={'yuva420p' if alpha else 'yuv420p'}[sbg]")
                _sfin = "0:v"
            parts += [f"[{_sfin}]scale={swb}:{shb},crop={W}:{solo_h}:x='(iw-ow)*({fill_x})':y='(ih-oh)*{cy_:.3f}'[sfr]",
                      f"[sbg][sfr]overlay=0:{solo_y}:format=auto[vb]"]
        elif layout == "solonegro":
            # v4.15: cámara de borde a borde (ancho completo, esquinas rectas), fondo NEGRO liso, sin blur
            scn = max(W / float(sw), solo_h / float(sh)) * zoom_
            swn, shn = max(W, even(sw * scn)), max(solo_h, even(sh * scn))
            parts.append(f"[0:v]scale={swn}:{shn},crop={W}:{solo_h}:x='(iw-ow)*({fill_x})':y='(ih-oh)*{cy_:.3f}',"
                         f"pad={W}:{H}:0:{solo_y}:color=black[vb]")
        elif layout == "solo":
            if lbg["mode"] == "blur":
                parts += ["[0:v]split=2[sa][sb]",
                          f"[sa]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur={lbg['blur']}:3,eq=brightness=-0.12[sbg]"]
                _sfin = "sb"
            else:
                _bi = add_in(["-f", "lavfi", "-t", f"{dur:.3f}", "-i", lbg_source(lbg, W, H, fps)])
                parts.append(f"[{_bi}:v]format={'yuva420p' if alpha else 'yuv420p'}[sbg]")
                _sfin = "0:v"
            scs = max(solo_w / float(sw), solo_h / float(sh)) * zoom_
            sw3, sh3 = max(solo_w, even(sw * scs)), max(solo_h, even(sh * scs))
            smask = make_round_mask(job, solo_w, solo_h, int(solo_w * 0.07))
            smi = add_in(["-loop", "1", "-i", smask])
            parts += [f"[{_sfin}]scale={sw3}:{sh3},crop={solo_w}:{solo_h}:x='(iw-ow)*({fill_x})':y='(ih-oh)*{cy_:.3f}',format=yuva420p[sfa]",
                      f"[sfa][{smi}:v]alphamerge[sfr]",
                      f"[sbg][sfr]overlay={solo_x}:{solo_y}:format=auto[vb]"]
        elif layout == "multicam":
            _mp, _mg = multicam_parts(job, W, H, sw, sh, mc_rects, add_in, mc_o, mc_segs)
            parts += _mp
        elif layout == "ometv":
            _oh = ometv["h"]
            _ct, _cb, _cl, _cr = ometv["crop"]
            _y0 = even(sh * _ct)
            _sh = max(2, even(sh * (1 - _ct - _cb)))
            _xs = even(sw * ometv["x"])
            _lx0 = even(sw * _cl)
            _gap = even(sw * 0.008)       # pequeño margen a cada lado del corte para que no se vea la línea divisoria de OmeTV
            _rw = max(2, even(sw * (1 - _cr)) - _xs - _gap)
            _lw = max(2, _xs - _gap - _lx0)

            def _op(inl, x0, w0, outl):
                _sc = max(W / float(w0), _oh / float(_sh)) * zoom_
                _w2, _h2 = max(W, even(w0 * _sc)), max(_oh, even(_sh * _sc))
                return (f"[{inl}]crop={w0}:{_sh}:{x0}:{_y0},scale={_w2}:{_h2},"
                        f"crop={W}:{_oh}:x='(iw-ow)/2':y='(ih-oh)*{cy_:.3f}'[{outl}]")
            parts += ["[0:v]split=2[oma][omb]",
                      _op("oma", _xs + _gap, _rw, "omtop"),      # derecha -> streamer (arriba)
                      _op("omb", _lx0, _lw, "omvis"),     # izquierda -> visitante (abajo)
                      f"[omtop][omvis]vstack=inputs=2,pad={W}:{H}:0:{ometv['top']}:color=black[vb]"]
        elif layout == "card":
            gw_, gh_ = card["gw"], card["gh"]
            if card["crop"]:
                parts += ["[0:v]split=2[kg0][kc0]", f"[kg0]crop={gw_}:{gh_}:{card['crop'][0]}:{card['crop'][1]}[kfs]"]
            else:
                parts.append("[0:v]split=2[kfs][kc0]")
            # gameplay a pantalla completa (sin fondo borroso); se recorta para llenar y sigue la acción si está activado
            scc = max(W / float(gw_), H / float(gh_)) * zoom_
            sw4, sh4 = max(W, even(gw_ * scc)), max(H, even(gh_ * scc))
            parts.append(f"[kfs]scale={sw4}:{sh4},crop={W}:{H}:x='(iw-ow)*({card['pan']})':y='(ih-oh)*{cy_:.3f}'[kb1]")
            cmask = make_round_mask(job, card["w"], card["h"], int(card["w"] * 0.09))
            cmi = add_in(["-loop", "1", "-i", cmask])
            parts += [f"[kc0]{camcrop},scale={card['w']}:{card['h']}:force_original_aspect_ratio=increase,"
                      f"crop={card['w']}:{card['h']},format=yuva420p[kcf]",
                      f"[kcf][{cmi}:v]alphamerge[kcr]",
                      f"[kb1][kcr]overlay={card['x']}:{card['y']}[kb2]"]
            if card["badge"]:
                kbi = add_in(["-loop", "1", "-i", str(jd / f"badge_{n}.png")])
                parts += [f"[{kbi}:v]format=rgba[kbd]",
                          f"[kb2][kbd]overlay=x={int((W - card['badge'][0]) / 2)}:y={card['badge_y']}:shortest=1[vb]"]
            else:
                parts.append("[kb2]null[vb]")
        elif layout == "split":
            Hc = even(H * s["split_pct"] / 100)
            Hg = H - Hc
            if game_rect:        # recorte de gameplay elegido por ti
                gx0, gy0, gw0, gh0 = cam_rect_px(game_rect, sw, sh)
                parts += ["[0:v]split=2[gs0][cs]", f"[gs0]crop={gw0}:{gh0}:{gx0}:{gy0}[gs]"]
            elif cam_known:
                gx0, gy0, gw0, gh0 = game_rect_without_cam(fc, sw, sh)
                parts += ["[0:v]split=2[gs0][cs]", f"[gs0]crop={gw0}:{gh0}:{gx0}:{gy0}[gs]"]
            else:
                parts += ["[0:v]split=2[gs][cs]"]
            parts += [game_region("gs", "gv", W, Hg, fit, gx_val),
                      f"[cs]{camcrop},scale={W}:{Hc}:force_original_aspect_ratio=increase,crop={W}:{Hc}[cv]"]
            parts.append("[cv][gv]vstack=inputs=2[vb]" if s["cam_order"] == "top" else "[gv][cv]vstack=inputs=2[vb]")
        else:  # circle
            D = even(W * 0.40)
            mask, ring = make_circle_assets(job, D)
            m = int(W * 0.04)
            pos = s["circle_pos"]
            X = {"bl": m, "tl": m, "br": W - D - m, "tr": W - D - m, "bc": (W - D) // 2}[pos]
            Y = int(H * 0.12) if pos in ("tl", "tr") else H - D - int(H * 0.14)
            sq = min(cw, ch)
            mi = add_in(["-loop", "1", "-i", mask])
            ri = add_in(["-loop", "1", "-i", ring])
            if game_rect:
                gx0, gy0, gw0, gh0 = cam_rect_px(game_rect, sw, sh)
                parts += ["[0:v]split=2[gs0][cs]", f"[gs0]crop={gw0}:{gh0}:{gx0}:{gy0}[gs]"]
            else:
                parts += ["[0:v]split=2[gs][cs]"]
            parts += [game_region("gs", "gbase", W, H, fit, gx_val),
                      f"[cs]crop={sq}:{sq}:{cx + (cw - sq) // 2}:{cy + (ch - sq) // 2},scale={D}:{D},format=yuva420p[sq]",
                      f"[sq][{mi}:v]alphamerge[cc]", f"[gbase][cc]overlay={X}:{Y}[t1]",
                      f"[t1][{ri}:v]overlay={X}:{Y}:shortest=1[vb]"]
        cur = "vb"
        bgc = item.get("bg") or {}
        if bgc.get("mode") == "chroma":
            parts.append(f"[{cur}]format=rgba,chromakey=0x{bgc['color']}:{bgc['sim']}:0.1[ck]")
            bap = asset_path(bgc.get("bgimg") or "") if bgc.get("back") == "image" else None
            if bap:
                bi = add_in(["-loop", "1", "-i", str(bap)])
                parts.append(f"[{bi}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=rgba[bgp]")
            else:
                bi = add_in(["-f", "lavfi", "-t", f"{dur:.2f}", "-i", f"color=c=0x{bgc['bgcolor']}:s={W}x{H}:r=30"])
                parts.append(f"[{bi}:v]format=rgba[bgp]")
            parts.append("[bgp][ck]overlay=shortest=1,format=yuv420p[vbg]")
            cur = "vbg"
        if s["zoom_peak"] and layout not in ("horizontal", "entero"):
            z = f"if(gte(t,{rel_peak:.2f}),0.12*exp(-5*(t-{rel_peak:.2f})),0)"
            parts.append(f"[{cur}]scale=w='trunc({W}*(1+{z})/2)*2':h='trunc({H}*(1+{z})/2)*2':eval=frame,crop={W}:{H}[vz]")
            cur = "vz"
        # Flash de color en el pico (brillo+saturación breve)
        if s.get("peak_flash", True) and layout not in ("horizontal", "entero"):
            parts.append(
                f"[{cur}]eq=brightness='if(between(t,{rel_peak:.2f},{rel_peak+0.22:.2f}),0.14,0)':"
                f"saturation='if(between(t,{rel_peak:.2f},{rel_peak+0.22:.2f}),1.35,1)'[vflash]"
            )
            cur = "vflash"
        # (v3.10.1) Sin movimiento automático de cámara: el encuadre queda fijo salvo los zooms manuales del editor.
        # Zooms manuales del editor: lista de {x,y,size,t0,t1,speed_in,speed_out}
        # x,y = centro normalizado 0-1; size = factor de zoom (ej. 1.4); t0/t1 en segundos del clip
        mzooms = s.get("manual_zooms") or item.get("manual_zooms") or []
        if isinstance(mzooms, list) and mzooms and layout not in ("horizontal", "entero"):
            zexpr = "1"
            for zi, mz in enumerate(mzooms[:6]):
                try:
                    t0 = float(mz.get("t0", 0))
                    t1 = float(mz.get("t1", t0 + 2))
                    zf = float(mz.get("size", mz.get("zoom", 1.35)))
                    zin = max(0.05, float(mz.get("speed_in", 0.35)))
                    zout = max(0.05, float(mz.get("speed_out", 0.35)))
                    zf = min(2.5, max(1.05, zf))
                    # rampa de entrada y salida
                    zexpr = (
                        f"if(between(t,{t0:.2f},{t1:.2f}),"
                        f"if(lt(t,{t0+zin:.2f}),1+{(zf-1):.3f}*(t-{t0:.2f})/{zin:.2f},"
                        f"if(gt(t,{t1-zout:.2f}),1+{(zf-1):.3f}*({t1:.2f}-t)/{zout:.2f},{zf:.3f})),"
                        f"{zexpr})"
                    )
                except Exception:
                    continue
            parts.append(
                f"[{cur}]scale=w='trunc({W}*({zexpr})/2)*2':h='trunc({H}*({zexpr})/2)*2':eval=frame,"
                f"crop={W}:{H}[vmanz]"
            )
            cur = "vmanz"
        if logo and s.get("watermark", True):
            li = add_in(["-i", str(logo)])
            lw = max(16, even(W * s.get("logo_size", 0.12 if _using_default_wm else 0.16)))
            mg = int(W * 0.03)
            lx = f"{mg}" if s["logo_pos"] in ("tl", "bl") else f"W-w-{mg}"
            ly = f"{mg}" if s["logo_pos"] in ("tl", "tr") else f"H-h-{mg}"
            if is_solo:     # logo centrado justo debajo del video; el tamaño sigue el ajuste «tamaño del logo» (0.16 = como el logo de Kick)
                lw = max(16, even(min(W * KICK_LOGO_MAXW, W * KICK_LOGO_W * float(s.get("logo_size") or 0.16) / 0.16)))
                lx = "(W-w)/2"
                ly = f"{int(solo_y + solo_h)}-h*{KICK_LOGO_OVERLAP}"
            if logo_xv is not None and logo_yv is not None:
                lx = f"max(0,min(W-w,W*{logo_xv}-w/2))"
                ly = f"max(0,min(H-h,H*{logo_yv}-h/2))"
            # Opacidad más suave en la marca por defecto (foto)
            aa = 0.55 if _using_default_wm else 0.88
            parts.append(f"[{li}:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={aa}[lg0]")
            if is_solo:
                parts.append("[lg0]null[lg]")
            else:
                parts.append(f"[lg0]fade=t=in:st=0:d=0.01,fade=t=out:st=7.2:d=0.4:alpha=1,fade=t=in:st=7.6:d=0.4:alpha=1[lg]")
            parts.append(f"[{cur}][lg]overlay=x='{lx}':y='{ly}':repeatlast=1[vl]")
            cur = "vl"
        if use_kick and layout != "horizontal":
            _kp = kick_logo_path()
            if _kp:
                _ki = add_in(["-loop", "1", "-i", str(_kp)])
                _kw = max(16, even(W * KICK_LOGO_W))
                parts.append(f"[{_ki}:v]scale={_kw}:-1,format=rgba[kklogo]")
                # el logo va pegado justo DEBAJO del video (montado un poquito sobre su borde inferior), no al fondo de la pantalla
                if card:
                    _kb = int(card['y'] + card['h'])
                elif fl:
                    _kb = int(fl["gy"] + fl["gh"])
                elif is_solo:
                    _kb = int(solo_y + solo_h)
                elif layout == "duo" and duo_ht:
                    _kb = int(duo_ht + H * 0.042)
                elif ometv:
                    _kb = int(ometv["bottom"])
                elif mc_geom:
                    _kb = int(mc_geom["bottom"])
                else:
                    _kb = int(H * KICK_LOGO_BOTTOM)
                _ky = f"{_kb}-h*{KICK_LOGO_OVERLAP}"
                if ometv:      # v4.14: sin franja negra, el logo va ENCIMA del video, centrado abajo
                    _ky = f"H-h-H*0.045"
                parts.append(f"[{cur}][kklogo]overlay=x='(W-w)/2':y='{_ky}':shortest=1[vkick]")
                cur = "vkick"
        ovs = sanitize_overlays(list(s.get("overlays") or []) + list(item.get("overlays") or []) + streamer_logo_overlays(job, s, item))
        for ov in ovs:
            if ov["type"] != "image":
                continue
            ap = asset_path(ov["asset"])
            if not ap:
                continue
            oi = add_in(["-loop", "1", "-i", str(ap)])
            ow = max(16, even(W * ov["size"]))
            t1 = ov["t1"] if ov["t1"] >= 0 else dur
            nm = f"oi{oi}"
            _lf = ("," + ",".join(LOOK.logo_filters(ov, ow, dur))) if LOOK and LOOK.logo_filters(ov, ow, dur) else ""
            parts.append(f"[{oi}:v]scale={ow}:-2,format=rgba{_lf}[{nm}]")
            parts.append(f"[{cur}][{nm}]overlay=x='max(0,min(W-w,W*{ov['x']}-w/2))':y='max(0,min(H-h,H*{ov['y']}-h/2))':"
                         f"enable='between(t,{ov['t0']:.2f},{t1:.2f})':shortest=1[ovo{oi}]")
            cur = f"ovo{oi}"
        post = []
        # paneles/pantallas (normalmente negros) que tapan el video durante un tramo; van debajo de textos y titulos
        for k2, ov in enumerate(ovs):
            if ov["type"] != "panel":
                continue
            t1 = ov["t1"] if ov["t1"] >= 0 else dur
            op = ov.get("opacity", 1.0)
            post.append(f"drawbox=x='iw*{ov['x']}-iw*{ov['w']}/2':y='ih*{ov['y']}-ih*{ov['h']}/2':"
                        f"w='iw*{ov['w']}':h='ih*{ov['h']}':color=0x{ov['color']}@{op}:t=fill:"
                        f"enable='between(t,{ov['t0']:.2f},{t1:.2f})'")
        if mode != "none":
            for k2, ov in enumerate(ovs):
                if ov["type"] == "panel":
                    if not ov.get("text"):
                        continue
                    t1 = ov["t1"] if ov["t1"] >= 0 else dur
                    xe = f"max(8\\,min(w-text_w-8\\,w*{ov['x']}-text_w/2))"
                    ye = f"max(8\\,min(h-text_h-8\\,h*{ov['y']}-text_h/2))"
                    fs2 = max(14, int(W * ov["size"]))
                    stroke_colors = {"black": "black@0.9", "white": "white@0.98", "yellow": "yellow@0.98", "red": "red@0.98", "blue": "blue@0.98", "green": "lime@0.98", "none": "black@0"}
                    post.append(drawtext(jd, f"pan_{n}_{k2}", ov["text"], fs2, ov["tcolor"], ye, ov["t0"], max(ov["t0"] + 0.5, t1), W,
                                         font, fade=False, x_expr=xe,
                                         border_color=stroke_colors.get(ov.get("stroke", "black"), "black@0.9"),
                                         border_width=int(fs2 * max(0, min(8, ov.get("strokeWidth", 2))) / 14), shadow_mode=ov.get("shadow", "hard")))
                    continue
                if ov["type"] != "text":
                    continue
                t1 = ov["t1"] if ov["t1"] >= 0 else dur
                xe = f"max(8\\,min(w-text_w-8\\,w*{ov['x']}-text_w/2))"
                ye = f"max(8\\,min(h-text_h-8\\,h*{ov['y']}-text_h/2))"
                fs2 = max(14, int(W * ov["size"]))
                stroke_colors = {"black":"black@0.9", "white":"white@0.98", "yellow":"yellow@0.98", "red":"red@0.98", "blue":"blue@0.98", "green":"lime@0.98", "none":"black@0"}
                post.append(drawtext(jd, f"ov_{n}_{k2}", ov["text"], fs2, ov["color"], ye, ov["t0"], max(ov["t0"] + 0.5, t1), W,
                                     font, box=(ov["bg"] == "box"), fade=False, card=(ov["bg"] == "card"), x_expr=xe,
                                     border_color=stroke_colors.get(ov.get("stroke", "black"), "black@0.9"),
                                     border_width=int(fs2 * max(0, min(8, ov.get("strokeWidth", 2))) / 14), shadow_mode=ov.get("shadow", "hard")))
            if show_title:
                # Título en tarjeta, centrado en el hueco libre entre la parte alta (zona de la interfaz de TikTok) y el
                # video, para que quede más abajo y pegado al video en vez de arriba del todo.
                _tl = len(re.sub(r"\s+", " ", str(item.get("title", ""))).strip())
                tfs = int(W * 0.07 * (1.0 if _tl <= 56 else 0.92))   # mismo tamaño en todos los layouts
                _tw = W
                if ometv or mc_geom:        # OmeTV / Multicámara: título pequeño (cabe en la unión sin tapar las caras)
                    tfs, _tw = int(tfs * 0.72), int(W * 0.72)
                _ts = clamp(item.get("title_scale"), 0.3, 1.5, 1.0)   # v4.4: tamaño del título por clip (botones − / + del editor)
                if abs(_ts - 1.0) > 0.01:
                    tfs, _tw = max(18, int(tfs * _ts)), max(120, int(_tw * _ts))
                # MISMA altura en todos los layouts (antes cada uno lo ponía en otro lado: arriba, pegado al video, en la unión
                # cámara/juego...). Solo cambia si tú mueves el título a mano en el editor o pones "title_center" en los ajustes.
                t_c, t_top, y_bottom = title_anchor(title_y, s), H * 0.10, None
                # En el montaje cámara + gameplay el título va AUTOMÁTICAMENTE en la unión: la línea
                # justo entre la cámara de arriba y el gameplay de abajo (como en la referencia). Si el
                # usuario lo movió a mano en el editor (title_y) se respeta su posición.
                if title_y is None and layout == "split":
                    t_c = split_junction_center(s, H)
                elif title_y is None and layout == "card" and card:
                    t_c = card["title_c"]      # justo debajo del badge de la cámara
                elif title_y is None and layout == "flotante" and fl:
                    t_c = fl["title_c"]        # encima de la cámara flotante
                elif title_y is None and layout == "duo" and duo_ht:
                    t_c = duo_ht / float(H)         # en la unión de las dos personas
                elif title_y is None and mc_geom:
                    t_c = mc_geom["title_c"]        # en la unión hombre / chica (como OmeTV)
                elif title_y is None and ometv:
                    t_c = ometv["mid"] / float(H)   # justo en la mitad: unión streamer / visitante
                elif title_y is None and is_solo:
                    t_c = SOLO_TITLE_C              # arriba, centrado en el hueco sobre el video
                ty = f"h*{t_c:.3f}-text_h/2" if t_c is not None else f"{int(t_top)}"
                clean_title = re.sub(r"\s+", " ", str(item.get("title", ""))).strip()[:90]
                if clean_title:
                    done = False
                    try:     # título estilo clipero: PNG (tarjeta por línea, rojo, emojis) encima del video
                        dims = make_title_png(jd / f"title_{n}.png", clean_title, _tw, title_style, title_hl, title_red)
                    except Exception as e_t:
                        dims = None
                        sub["log"].append(f"No pude dibujar el título con Pillow ({str(e_t)[:80]}); uso el método simple.")
                    if dims:
                        ti = add_in(["-loop", "1", "-i", str(jd / f"title_{n}.png")])
                        ty_px = max(6, min(H - dims[1] - 6, int(H * t_c - dims[1] / 2)))
                        parts.append(f"[{ti}:v]format=rgba[tpng]")
                        parts.append(f"[{cur}][tpng]overlay=x={int((W - dims[0]) / 2)}:y={ty_px}:shortest=1[vtt]")
                        cur = "vtt"
                        done = True
                    elif title_style != "outline" and not have_pillow():
                        sub["log"].append("Para ver los emojis y el título completo instala Pillow: pkg install python-pillow")
                    # No borrar emojis del usuario: solo si el fallback ASS/drawtext no puede pintarlas
                    if not done:
                        if _emoji_font() is None and not have_pillow():
                            sub["log"].append("Emojis en el título: instala Pillow y una fuente (NotoColorEmoji) o pkg install python-pillow.")
                        # Mantener emojis en el texto; drawtext puede fallar en algunos, pero no dejamos huecos vacíos a propósito
                        pass
                    fam_t = ttf_family(font) if (font and not done) else None
                    met = font_metrics(font) if (font and not done) else None
                    if fam_t and met and clean_title:
                        if make_title_ass(jd / f"title_{n}.ass", clean_title, W, H, fam_t, met, tfs, t_top, t_c, dur, y_bottom=y_bottom,
                                          style=title_style, red=title_red, hl=title_hl,
                                          bold=("bold" not in Path(font).name.lower())):
                            (jd / "fonts").mkdir(exist_ok=True)
                            shutil.copy(font, jd / "fonts" / Path(font).name)
                            post.append(f"subtitles=filename=title_{n}.ass:fontsdir=fonts")
                            done = True
                    if not done and clean_title:
                        post.append(drawtext(jd, f"title_{n}", clean_title, tfs, "ffffff", ty, 0, dur, W, font,
                                             upper=True, fade=False, border_width=max(4, tfs // 8), shadow_mode="hard", balance=True))
            if layout == "card" and card and not card["badge"] and not use_kick and s.get("channel_url"):
                ufs = int(W * 0.055)
                post.append(drawtext(jd, f"url_{n}", s["channel_url"], ufs, "ffffff", f"{card['badge_y']}", 0, dur, W, font,
                                     fade=False, border_width=max(3, ufs // 8)))
            if is_solo and not use_kick and s.get("channel_url"):
                ufs = int(W * 0.055)
                post.append(drawtext(jd, f"url_{n}", s["channel_url"], ufs, "ffffff",
                                     f"{solo_y + solo_h}-text_h-{int(solo_h * 0.05)}", 0, dur, W, font, fade=False,
                                     border_width=max(3, ufs // 8)))
            if cap:
                if mode == "ass":
                    fam = ttf_family(font) if font else None
                    if fam and _mods_caption(item, jd / f"cap_{n}.ass", cap, W, H, fam, dur, functools.partial(make_ass, style=s.get("caption_style", "karaoke"))):
                        (jd / "fonts").mkdir(exist_ok=True)
                        shutil.copy(font, jd / "fonts" / Path(font).name)
                        post.append(f"subtitles=filename=cap_{n}.ass:fontsdir=fonts")
                    else:
                        mode = "simple"
                if mode == "simple":
                    for k, (a, b, t) in enumerate(caption_items(cap, dur)):
                        post.append(drawtext(jd, f"cap_{n}_{k}", t, int(W * 0.066), "ffe600", "h*0.68", a, b, W, font,
                                             upper=True, fade=False))
        # Acabado por clip: estos filtros se renderizan en el MP4 final, no son solo decorativos en la interfaz.
        _filter = item.get("filter", "none")
        _filter_chain = {
            "cinematic": "eq=contrast=1.12:saturation=0.86:brightness=-0.015",
            "vivid": "eq=contrast=1.08:saturation=1.32:brightness=0.01",
            "mono": "hue=s=0",
            "warm": "colorbalance=rs=0.08:gs=0.025:bs=-0.06",
            "cool": "colorbalance=rs=-0.045:gs=0.015:bs=0.075",
            "vintage": "eq=contrast=0.94:saturation=0.72:brightness=0.025",
            "dramatic": "eq=contrast=1.24:saturation=1.12:brightness=-0.025",
        }.get(_filter)
        if _filter_chain:
            post.append(_filter_chain)
        _transition = item.get("transition", "none")
        if _transition == "fade":
            post += ["fade=t=in:st=0:d=0.35", f"fade=t=out:st={max(0.0, dur - 0.4):.2f}:d=0.35"]
        elif _transition == "flash":
            post.append("eq=brightness=0.28:enable='between(t,0,0.12)'" )
        if s.get("loop_fade"):
            post += ["fade=t=in:st=0:d=0.25", f"fade=t=out:st={max(0.0, dur - 0.3):.2f}:d=0.3"]
        post += _mods_vf(item, s, dur, W, H, fps, font)   # efectos Pro de video (módulos)
        if CAZ and item.get("dyn_zoom"):                  # v4.22: zoom dinámico en los picos
            try:
                _dz = CAZ.dyn_zoom_vf(job, item, start, dur, W, H)
                if _dz and _vf_chain_ok(_dz, W, H):
                    post += _dz
            except Exception as e:
                logx("warn", "dynzoom", str(e)[:120])
        if LOOK:                                          # v4.5: look por tipo de clip, viñeta, nitidez, zoom/flash/temblor en el pico
            try:
                _it_lk = item
                if not item.get("look"):         # sin look propio: usa el del perfil del streamer
                    try:
                        _pp = (job or {}).get("params") or {}
                        _k0, _st0 = match_streamer(_pp.get("streamer_slug") or _pp.get("streamer") or "", s.get("_streamer_name") or "")
                        if _st0 and _st0.get("look"):
                            _it_lk = dict(item, look=_st0["look"])
                    except Exception:
                        pass
                _lk = LOOK.vf(_it_lk, s, dur, W, H, rel_peak, item.get("cat") or "")
                if _lk and _vf_chain_ok(_lk, W, H):
                    post += _lk
                elif _lk:
                    logx("warn", "look", "este FFmpeg no soporta el look; se omite")
            except Exception as e:
                logx("warn", "look", str(e)[:120])
        post += [f"fps={fps}", "setsar=1", "format=" + ("yuva420p" if alpha else "yuv420p")]
        if s.get("progress_bar") and not alpha:
            bi = add_in(["-f", "lavfi", "-t", f"{dur:.2f}", "-i", f"color=c=0x19d3c5:s={W}x16:r={fps}"])
            parts.append(f"[{cur}]{','.join(post)}[vpb]")
            parts.append(f"[vpb][{bi}:v]overlay=x='-w+w*t/{dur:.2f}':y=main_h-16:shortest=1,format=yuv420p[vout]")
        else:
            parts.append(f"[{cur}]{','.join(post)}[vout]")

        # ---- audio
        if has_audio:
            af = "aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo"
            if s.get("enhance_speech"):
                af += ",highpass=f=90,afftdn=nf=-28,acompressor=threshold=-21dB:ratio=3:attack=5:release=80"
            if s["normalize"]:
                af += ",loudnorm=I=-16:TP=-1.5:LRA=11"
            for (ma, mb) in mute_r:   # silencia SOLO la palabra (de su inicio a su final)
                af += f",volume=enable='between(t,{ma:.2f},{mb:.2f})':volume=0"
            _afx = _mods_af(item, s, dur)                      # efectos Pro de audio (módulos)
            if _afx:
                af += "," + ",".join(_afx)
            beep = s.get("profanity_sound") in ("beep", "low") and mute_r
            if beep:
                bi = add_in(["-f", "lavfi", "-t", f"{dur:.2f}", "-i", f"sine=frequency={1000 if s['profanity_sound'] == 'beep' else 400}:sample_rate=44100"])
                ex = "+".join(f"between(t,{ma:.2f},{mb:.2f})" for ma, mb in mute_r)
                parts.append(f"[0:a]{af}[a0m]")
                parts.append(f"[{bi}:a]aformat=sample_fmts=fltp:channel_layouts=stereo,volume='0.3*({ex})':eval=frame[bp]")
                parts.append("[a0m][bp]amix=inputs=2:duration=first:normalize=0[a0]")
            else:
                parts.append(f"[0:a]{af}[a0]")
        else:
            si = add_in(["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=r=44100:cl=stereo"])
            parts.append(f"[{si}:a]aformat=sample_fmts=fltp:channel_layouts=stereo[a0]")
        ca = "a0"
        if sfx:
            xi = add_in(["-i", str(sfx)])
            d = int(max(0.0, rel_peak - 0.15) * 1000)
            parts.append(f"[{xi}:a]adelay={d}|{d},volume=0.8[sx]")
            parts.append(f"[{ca}][sx]amix=inputs=2:duration=first:normalize=0[a1]")
            ca = "a1"
        for _k, _sf in enumerate(s.get("sfx_list") or []):
            _sp = asset_path(_sf["name"])
            if not _sp or _sf["t"] >= dur:
                continue
            _xi = add_in(["-i", str(_sp)])
            _d = int(_sf["t"] * 1000)
            parts.append(f"[{_xi}:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,"
                         f"adelay={_d}|{_d},volume={_sf['vol']:.2f}[sfx{_k}]")
            parts.append(f"[{ca}][sfx{_k}]amix=inputs=2:duration=first:normalize=0:dropout_transition=0[asf{_k}]")
            ca = f"asf{_k}"
        if music:
            mi2 = add_in(["-stream_loop", "-1", "-i", str(music)])
            parts.append(f"[{mi2}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                         f"volume={s['music_volume']:.3f}[mus]")
            if s["music_duck"]:
                parts.append(f"[{ca}]asplit=2[vm][vk]")
                parts.append("[mus][vk]sidechaincompress=threshold=0.03:ratio=10:attack=15:release=400[md]")
                parts.append("[vm][md]amix=inputs=2:duration=first:normalize=0[a2]")
            else:
                parts.append(f"[{ca}][mus]amix=inputs=2:duration=first:normalize=0[a2]")
            ca = "a2"
        # Música de fondo sospechosa: atenúa graves/agudos de "pista" y comprime (reduce riesgo de ban por audio)
        if s.get("duck_music") and float(item.get("music_risk") or 0) >= 0.35:
            parts.append(f"[{ca}]equalizer=f=80:t=q:w=1.2:g=-10,equalizer=f=10000:t=q:w=1.2:g=-6,acompressor=threshold=-22dB:ratio=3:attack=20:release=250[adm]")
            ca = "adm"
            sub["log"].append("Audio: bajé posible música de fondo (anti-ban aproximado).")
        # Sync labios / facecam: retrasa o adelanta el audio unos ms
        dly = int(s.get("facecam_delay_ms") or 0)
        if dly > 0:
            parts.append(f"[{ca}]adelay={dly}|{dly}[aad]")
            ca = "aad"
        elif dly < 0:
            parts.append(f"[{ca}]atrim=start={abs(dly)/1000.0:.3f},asetpts=PTS-STARTPTS[aad]")
            ca = "aad"
        parts.append(f"[{ca}]afade=t=in:st=0:d=0.12,afade=t=out:st={max(0.0, dur - 0.25):.2f}:d=0.25[aout]")
        if trim_crop:
            for _i, _p in enumerate(parts):
                if "[0:v]" in _p:
                    parts[_i] = _p.replace("[0:v]", f"[0:v]{trim_crop},", 1)
                    break
        if alpha:       # v4.22: fondo transparente -> WebM VP9 con canal alfa (los overlays conservan la transparencia)
            parts = [p.replace("overlay=", "overlay=format=auto:") if ("overlay=" in p and "format=auto" not in p) else p for p in parts]
            _vc = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "26", "-deadline", "realtime", "-cpu-used", "6",
                   "-auto-alt-ref", "0", "-r", str(fps)]
            _ac = ["-c:a", "libopus", "-b:a", "128k", "-ar", "48000", "-ac", "2"]
            return inputs + ["-filter_complex", ";".join(parts), "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.3f}"] + _vc + _ac + [main_name]
        args = inputs + ["-filter_complex", ";".join(parts), "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.3f}",
                         "-c:v", "libx264", "-preset", vpre, "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(fps)] + ig_video_args(fps) + [
                         "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", main_name]
        return args

    try:
        sub["src_res"] = int(min(sw, sh))            # v4.5 (3): resolución real del video de origen
    except Exception:
        pass
    setp(sub, 20, "Renderizando…")
    _ov_all = sanitize_overlays(list(s.get("overlays") or []) + list(item.get("overlays") or []))
    has_text_ov = any(o.get("type") == "text" or (o.get("type") == "panel" and o.get("text")) for o in _ov_all)
    wants_text = bool(cap) or show_title or has_text_ov or bool(is_solo and not use_kick and s.get("channel_url")) or bool(layout == "card" and card and not card["badge"] and not use_kick and s.get("channel_url"))
    modes = ((["simple", "none"] if s.get("caption_style") == "simple" else ["ass", "simple", "none"]) if cap else ["simple", "none"]) if wants_text else ["none"]
    last_err = None
    # v6.7: si el render principal ya había terminado antes del cierre, no se repite (solo se sigue con lo que faltaba)
    _ck = jd / f"ok_main_{n}.json"
    _sigm = f"{start:.2f}-{end:.2f}-{n}"
    try:
        _d = json.loads(_ck.read_text(encoding="utf-8"))
        if _d.get("sig") == _sigm and (jd / main_name).is_file() and (jd / main_name).stat().st_size == _d.get("sz") and _d.get("mode") in modes:
            build(_d["mode"])      # sin FFmpeg: solo deja listos los archivos auxiliares
            modes = []
            setp(sub, 94, "Reanudando: el render principal ya estaba listo…")
            sub["log"].append("Reanudando: el render principal ya estaba terminado; sigo con lo que faltaba.")
    except Exception:
        pass
    for k, mode in enumerate(modes):
        try:
            run_ffmpeg(sub, build(mode), f"clip{n}{mode}", total=dur, p0=20, p1=94)
            try:
                _ck.write_text(json.dumps({"sig": _sigm, "mode": mode, "sz": (jd / main_name).stat().st_size}), encoding="utf-8")
            except Exception:
                pass
            if k > 0:
                sub["log"].append({"simple": "Los subtítulos animados fallaron; usé subtítulos simples.",
                                   "none": "No pude dibujar textos (¿falta una fuente?); el clip salió sin textos."}[mode])
            last_err = None
            break
        except Cancelled:
            raise
        except RuntimeError as e:
            last_err = e
    if last_err:
        raise last_err

    # ---- intro / final con texto + video final
    out = f"clip_{n}_{uuid.uuid4().hex[:5]}." + ("webm" if alpha else "mp4")
    _pp = job.get("params") or {}
    _slug = str(_pp.get("streamer") or _pp.get("streamer_slug") or s.get("_streamer_slug") or "")
    _sname = str(_pp.get("streamer_name") or s.get("_streamer_name") or "")
    # Outro configurable: video elegido en Ajustes, opcionalmente limitado a un streamer.
    custom_outro = None
    target_name = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(s.get("outro_streamer") or "").lower()).encode("ascii", "ignore").decode("ascii"))
    current_name = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", f"{_slug} {_sname}".lower()).encode("ascii", "ignore").decode("ascii"))
    custom_matches = bool(custom_outro and (not target_name or target_name in current_name))
    cg_outro = None
    need_concat = False   # intro/outro eliminados
    if need_concat:
        setp(sub, 95, "Agregando intro/final…")
        files, args = [], []
        if s.get("intro_text"):
            files.append(render_card(sub, f"intro{n}", s["intro_text"], W, H, fps, font))
        files.append(main_name)
        if s.get("outro_text"):
            files.append(render_card(sub, f"outro{n}", s["outro_text"], W, H, fps, font))
        if cg_outro:
            # Copiar promo al job dir y reescalar a W x H para concatenar limpio
            cg_local = jd / f"cg_outro_{n}.mp4"
            try:
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(cg_outro),
                     "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,fps={fps},setsar=1,format=yuv420p",
                     "-c:v", "libx264", "-preset", vpre, "-crf", str(crf),
                     "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
                     "-shortest", str(cg_local)],
                    capture_output=True, timeout=120, check=True)
                files.append(cg_local.name)
                sub["log"].append("Video final añadido al clip automáticamente.")
            except Exception as e_cg:
                sub["log"].append(f"No pude añadir el video final: {str(e_cg)[:80]}")
        for f in files:
            args += ["-i", f if isinstance(f, str) and not str(f).startswith("/") else str(f)]
        # Normalizar paths relativos al jd
        args = []
        for f in files:
            fp = jd / f if not Path(str(f)).is_absolute() else Path(f)
            # main_name y cards ya están en jd
            if not fp.is_file():
                fp = jd / Path(str(f)).name
            args += ["-i", str(fp if fp.is_file() else (jd / f))]
        g = "".join(f"[{i}:v]fps={fps},setsar=1,format=yuv420p[v{i}];[{i}:a]aresample=44100,aformat=sample_fmts=fltp:"
                    f"channel_layouts=stereo[a{i}];" for i in range(len(files)))
        ins = "".join(f"[v{i}][a{i}]" for i in range(len(files)))
        args += ["-filter_complex", f"{g}{ins}concat=n={len(files)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
                 "-c:v", "libx264", "-preset", vpre, "-crf", str(crf), "-pix_fmt", "yuv420p"] + ig_video_args(fps) + ["-c:a", "aac",
                 "-b:a", "160k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", out]
        run_ffmpeg(sub, args, f"cards{n}")
    else:
        os.replace(jd / main_name, jd / out)
    if alpha:
        sub["log"].append("Fondo transparente: salió un .webm con transparencia (sirve para editar en otro programa; TikTok/Instagram lo ven con fondo negro).")
    else:
        _sx = dict(s)
        if item.get("cut_silence") is not None:           # v4.22: quitar silencios por clip (manda sobre el ajuste general)
            _sx["cut_silence"] = bool(item.get("cut_silence"))
        out = post_fx(job, sub, out, _sx, n)
        if PCX and item.get("hook_first"):
            out = PCX.hook_first(job, sub, out, min(max((float(item.get("t_peak")) - start) if item.get("t_peak") is not None else dur * 0.6, 0.8), max(0.8, dur - 0.8)), n, bool(has_audio))
        out = append_outro(job, sub, out, s, n)
        out = _mods_post(job, sub, out, s, n, item)   # efectos Pro que cambian el tiempo (cámara lenta, congelar…)
    cleanup_files = (list(jd.glob(f"clipsrc_{n}.*")) + list(jd.glob(f"cap_{n}*")) + list(jd.glob(f"title_{n}.txt")) + list(jd.glob(f"url_{n}.txt")) + list(jd.glob(f"smart_{n}_*.jpg")) +
                    list(jd.glob(f"intro{n}*")) + list(jd.glob(f"outro{n}*")) + list(jd.glob(f"main_{n}.mp4")) +
                    list(jd.glob(f"ok_clipsrc_{n}.json")) + list(jd.glob(f"ok_main_{n}.json")))
    if prefetched:
        cleanup_files += list(jd.glob(f"prefetch_{item.get('i')}.*"))
    for f in cleanup_files:
        try:
            f.unlink()
        except Exception:
            pass
    return out



# ---------------------------------------------------------------- efectos finales: quitar silencios, velocidad, texto a voz
def tts_synth(text, voice, outpath):
    """Genera la voz. 1) OpenAI (si hay clave y no pides 'local')  2) espeak-ng instalado en Termux."""
    text = (text or "").strip()[:300]
    if not text:
        raise RuntimeError("Escribe el texto que quieres que se lea")
    outpath = Path(outpath)
    key = get_key("openai_key") or get_key("openai")
    if voice != "local" and key:
        body = json.dumps({"model": "tts-1", "voice": voice if voice in TTS_VOICES else "nova",
                           "input": text, "response_format": "mp3"}).encode()
        req = urllib.request.Request(os.environ.get("CH_OPENAI_TTS_URL", "https://api.openai.com/v1/audio/speech"),
                                     data=body, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                outpath.write_bytes(r.read())
            if outpath.stat().st_size > 500:
                return outpath
        except urllib.error.HTTPError as e:
            if voice != "local" and not shutil.which("espeak-ng") and not shutil.which("espeak"):
                raise RuntimeError(f"OpenAI {e.code}: {e.read().decode(errors='ignore')[:120]}")
        except Exception as e:
            if not shutil.which("espeak-ng") and not shutil.which("espeak"):
                raise RuntimeError("No pude generar la voz: " + str(e)[:120])
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise RuntimeError("Para texto a voz conecta tu clave de OpenAI en Mi cuenta, o instala una voz local con: pkg install espeak")
    wav = outpath.with_suffix(".wav")
    r = subprocess.run([exe, "-v", "es", "-s", "160", "-w", str(wav), text], capture_output=True, text=True, timeout=60)
    if r.returncode or not wav.exists() or wav.stat().st_size < 500:
        raise RuntimeError("La voz local falló: " + (r.stderr or "")[-100:])
    return wav


def _audio_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def detect_silences(path, noise_db=-32, min_d=0.7):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-vn", "-af",
                        f"silencedetect=noise={noise_db}dB:d={min_d}", "-f", "null", "-"],
                       capture_output=True, text=True)
    st, out = None, []
    for ln in r.stderr.splitlines():
        m = re.search(r"silence_start:\s*(-?[\d.]+)", ln)
        if m:
            st = max(0.0, float(m.group(1)))
        m = re.search(r"silence_end:\s*([\d.]+)", ln)
        if m and st is not None:
            out.append((st, float(m.group(1))))
            st = None
    return out


def keep_ranges(silences, total, pad=0.18, max_cuts=70):
    """Intervalos que se conservan: se quita el silencio pero se deja un respiro (pad) en cada borde."""
    cuts = [(a + pad, b - pad) for a, b in silences if (b - a) - 2 * pad >= 0.25]
    cuts = sorted(sorted(cuts, key=lambda c: c[0] - c[1])[:max_cuts])
    keep, pos = [], 0.0
    for a, b in cuts:
        if a - pos > 0.05:
            keep.append((pos, a))
        pos = b
    if total - pos > 0.05:
        keep.append((pos, total))
    return keep, sum(b - a for a, b in cuts)


OUTRO_FILE = BASE / "static" / "final_extra.mp4"   # opcional: si pones un video con ese nombre se pega al final de cada clip


def _vinfo(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", str(p)],
                       capture_output=True, text=True, timeout=30)
    st = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
    try:
        a, b = str(st.get("r_frame_rate") or "30/1").split("/")
        fps = float(a) / max(float(b), 1.0)
    except Exception:
        fps = 30.0
    r2 = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(p)],
                        capture_output=True, text=True, timeout=30)
    return int(st.get("width") or 1080), int(st.get("height") or 1920), min(max(fps, 15.0), 60.0), bool(r2.stdout.strip())


def append_outro(job, sub, cur, s, n):
    """v4.11: un video final opcional (static/final_extra.mp4) se pega al terminar cada clip. Si el archivo no existe, no hace nada."""
    if not s.get("outro") or not OUTRO_FILE.is_file() or s.get("dest_preset") in ("draft", "preview"):
        return cur
    try:
        setp(sub, 99, "Agregando el video final…")
        jd = job["dir"]
        w, h, fps, has_a = _vinfo(jd / cur)
        w -= w % 2
        h -= h % 2
        total = (_audio_dur(jd / cur) or sub.get("dur") or 0) + 3.0
        a0 = ("[0:a]aformat=sample_rates=44100:channel_layouts=stereo[a0];" if has_a
              else f"anullsrc=r=44100:cl=stereo,atrim=0:{max(1.0, total - 3):.2f}[a0];")
        g = (f"[0:v]scale={w}:{h},setsar=1,fps={fps:.3f},format=yuv420p[v0];"
             f"[1:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps:.3f},format=yuv420p[v1];"
             + a0 + "[1:a]aformat=sample_rates=44100:channel_layouts=stereo[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
        nm = f"clip_{n}_{uuid.uuid4().hex[:5]}.mp4"
        run_ffmpeg(sub, ["-i", cur, "-i", str(OUTRO_FILE), "-filter_complex", g, "-map", "[v]", "-map", "[a]",
                         "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p"] + ig_video_args(round(fps))
                   + ["-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", nm],
                   f"outro{n}", total=max(1.0, total))
        (jd / cur).unlink(missing_ok=True)
        return nm
    except Cancelled:
        raise
    except Exception as e:
        sub["log"].append("No pude pegar el final de tu marca: " + str(e)[:140])
        return cur


def post_fx(job, sub, out, s, n):
    """Aplica sobre el clip ya renderizado: quitar silencios + velocidad (1 pasada) y despues texto a voz."""
    jd = job["dir"]
    sp = float(s.get("speed") or 1.0)
    want_sil, want_sp, tts_text = bool(s.get("cut_silence")), abs(sp - 1.0) > 0.01, (s.get("tts_text") or "").strip()
    if not (want_sil or want_sp or tts_text):
        return out
    cur = out
    if want_sil or want_sp:
        try:
            setp(sub, 96, "Quitando silencios y ajustando velocidad…")
            total = _audio_dur(jd / cur) or sub.get("dur") or 0
            vf, af, newdur = [], [], total
            if want_sil:
                keep, removed = keep_ranges(detect_silences(jd / cur), total)
                if removed >= 0.6 and keep:
                    ex = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in keep)
                    vf += [f"select='{ex}'", "setpts=N/FRAME_RATE/TB"]
                    af += [f"aselect='{ex}'", "asetpts=N/SR/TB"]
                    newdur = total - removed
                    sub["log"].append(f"Quité {removed:.1f} s de silencio.")
                else:
                    sub["log"].append("No encontré silencios largos que quitar.")
            if want_sp:
                vf.append(f"setpts=PTS/{sp:.3f}")
                af.append(f"atempo={sp:.3f}")
                newdur = newdur / sp
            if vf:
                nm = f"clip_{n}_{uuid.uuid4().hex[:5]}.mp4"
                run_ffmpeg(sub, ["-i", cur, "-vf", ",".join(vf), "-af", ",".join(af), "-c:v", "libx264", "-preset", "veryfast",
                                 "-crf", "20", "-pix_fmt", "yuv420p"] + ig_video_args(30) + ["-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", nm],
                           f"fx{n}", total=max(1.0, newdur))
                (jd / cur).unlink(missing_ok=True)
                cur = nm
        except Cancelled:
            raise
        except Exception as e:
            sub["log"].append("No pude quitar silencios/velocidad: " + str(e)[:120])
    if tts_text:
        try:
            setp(sub, 98, "Generando la voz…")
            vp = tts_synth(tts_text, s.get("tts_voice") or "nova", jd / f"tts_{n}.mp3")
            L = _audio_dur(vp)
            ms = 300
            nm = f"clip_{n}_{uuid.uuid4().hex[:5]}.mp4"
            g = (f"[0:a]aformat=sample_fmts=fltp:channel_layouts=stereo,volume='if(between(t,{ms/1000:.2f},{ms/1000 + L:.2f}),0.25,1)':eval=frame[a0];"
                 f"[1:a]aformat=sample_fmts=fltp:channel_layouts=stereo,adelay={ms}|{ms}[v];"
                 f"[a0][v]amix=inputs=2:duration=first:dropout_transition=0,volume=1.9,alimiter=limit=0.95[a]")
            run_ffmpeg(sub, ["-i", cur, "-i", str(vp), "-filter_complex", g, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", nm], f"tts{n}")
            (jd / cur).unlink(missing_ok=True)
            cur = nm
            try:
                vp.unlink()
            except Exception:
                pass
        except Cancelled:
            raise
        except Exception as e:
            sub["log"].append("No pude agregar la voz: " + str(e)[:140])
    return cur

# ---------------------------------------------------------------- cola de render
RENDER_SEM = threading.Semaphore(1)  # fila de fondo: clips automáticos / exportar elegidos (1 a la vez, prioridad baja)
PREVIEW_SEM = threading.Semaphore(1)  # v4.15: la vista previa del editor tiene su propia fila (no espera a que termine un «Guardar clip»)
EDIT_SEM = threading.Semaphore(1)    # fila aparte SOLO para el clip que editas: no espera a los de fondo
_LANE = threading.local()            # _LANE.fast = True en el hilo de un render de edición (FFmpeg con prioridad normal)


def clip_by_i(job, i):
    return next((c for c in job["clips"] if c.get("i") == i), None)


def start_export(job, items, settings, lane="bulk"):
    """items: [{i, start, end, title, layout}]. Devuelve la lista de numeros de export creados."""
    s = sanitize_settings(settings, job.get("settings"))
    work, ns = [], []
    # v4.10: nunca dos renders iguales (mismo clip, mismo rango y mismo título) ni uno nuevo si ya hay otro igual en cola o corriendo
    _seen, _items = set(), []
    for it in items:
        _t = str(it.get("title", ""))[:90].strip().lower()
        _k = (it.get("i"), round(float(it.get("start") or 0), 1), round(float(it.get("end") or 0), 1), _t)
        if _k in _seen:
            continue
        _seen.add(_k)
        _act = next((e for e in job["exports"] if e.get("i") == it.get("i") and e["status"] in ("queued", "running")
                     and str(e.get("title", "")).strip().lower() == _t), None)
        if _act:
            ns.append(_act["n"])
            continue
        _items.append(it)
    items = _items
    for it in items:
        c = clip_by_i(job, it.get("i"))
        n = job["next_export"]
        job["next_export"] += 1
        sub = {"dir": job["dir"], "n": n, "i": it.get("i"), "status": "queued", "progress": 0, "stage": "En cola", "log": JobLog(f"{job['id'][:6]}/c{n}"),
               "file": None, "error": None, "cancel": False, "proc": None, "title": str(it.get("title", ""))[:90],
               "layout": it.get("layout") or s["layout"], "created": now(), "dur": 0, "lane": lane, "title_on": it.get("title_on", True)}
        job["exports"].append(sub)
        work.append((dict(it, n=n, t_peak=c.get("t_peak") if c else None, cat=(c.get("cat") if c else None)), sub))
        ns.append(n)
    if work:
        threading.Thread(target=export_worker, args=(job, work, s, lane), daemon=True).start()
    return ns


# v4.6 · Vista previa REAL del editor: al dar ▶ se arma un borrador rápido del clip con tu layout, título, cámara y textos,
# y se reproduce ese mismo clip (en vez del VOD crudo detrás de capas fijas). No es un export: no va a la galería ni a la lista de clips.
PREVIEWS = {}   # jid -> {n: sub}


def _drop_previews(jid, i=None, kind="edit"):
    j = JOBS.get(jid)
    for n, sub in list(PREVIEWS.get(jid, {}).items()):
        if i is not None and sub.get("i") != i:
            continue
        if kind is not None and sub.get("kind", "edit") != kind:
            continue
        sub["cancel"] = True
        if sub.get("proc"):
            try:
                sub["proc"].terminate()
            except Exception:
                pass
        if j and sub.get("file"):
            try:
                (j["dir"] / sub["file"]).unlink(missing_ok=True)
            except Exception:
                pass
        PREVIEWS.get(jid, {}).pop(n, None)


def start_preview(job, item, settings, hq=False, kind="edit"):
    """hq=False: borrador rápido sobre el VOD ya bajado (vista previa del editor). hq=True: mini-render con la fuente en alta (miniaturas)."""
    if hq:
        s = sanitize_settings(dict(settings or {}), job.get("settings"))
    else:
        s = sanitize_settings(dict(settings or {}, dest_preset="draft", hq_export=False), job.get("settings"))
        s["resolution"], s["fps"] = "480", "24"      # v4.15: la vista previa del editor sale más chica y ligera (480p, 24 fps): se arma en menos de la mitad del tiempo
    _drop_previews(job["id"], item.get("i"), kind)
    c = clip_by_i(job, item.get("i"))
    n = job["next_export"]
    job["next_export"] += 1
    sub = {"dir": job["dir"], "n": n, "i": item.get("i"), "status": "queued", "progress": 0, "stage": "En cola", "log": JobLog(f"{job['id'][:6]}/p{n}"),
           "file": None, "error": None, "cancel": False, "proc": None, "title": str(item.get("title", ""))[:90],
           "layout": item.get("layout") or s["layout"], "created": now(), "dur": 0, "lane": "preview", "kind": kind}
    PREVIEWS.setdefault(job["id"], {})[n] = sub
    it = dict(item, n=n, preview=(not hq), t_peak=c.get("t_peak") if c else None, cat=(c.get("cat") if c else None))
    threading.Thread(target=export_worker, args=(job, [(it, sub)], s, "preview"), daemon=True).start()
    return n


def prune_exports(job, i, keep_n):
    busy = {(t["job"], t.get("export")) for t in QUEUE if t["status"] in ("pending", "running")}
    for e in list(job["exports"]):
        if e.get("i") == i and e["n"] != keep_n and e["status"] in ("done", "error", "cancelled") \
                and (job["id"], e["n"]) not in busy:
            if e.get("file"):
                try:
                    export_path(job, e).unlink()
                except Exception:
                    pass
            job["exports"].remove(e)


def _prefetch_clip_source(job, it, settings):
    """Prepara segmentos de alta calidad en segundo plano para que coincidan con el render."""
    if not job.get("params", {}).get("url") or job.get("cancel"):
        return
    try:
        start, end = float(it["start"]), float(it["end"])
        pad = 3.0
        a_abs = max(0.0, job["base_offset"] + start - pad)
        b_abs = job["base_offset"] + end + pad
        cap = 2160 if int(settings["resolution"]) >= 1080 else 1080
        ci = int(it.get("i") or 0)
        ready = job["dir"] / f"prefetch_{ci}.ready"
        ready.unlink(missing_ok=True)
        name = download_clip_source(job, a_abs, b_abs, ci, cap, prefix=f"prefetch_{ci}")
        if not name:
            return
        ready.write_text("ok", encoding="utf-8")
    except Exception as e:
        job.setdefault("log", []).append(f"Precarga de clip omitida: {str(e)[:100]}")


def export_worker(job, work, s, lane="bulk"):
    try:
        import mobile_extras as _mx
        _mx.apply_streamer_censor(job)          # v6.0: groserías propias del streamer
    except Exception:
        pass
    # lane "edit": clip que tú editaste -> fila propia y FFmpeg con prioridad normal (sale rápido).
    # lane "bulk": resto de clips -> fila de fondo con prioridad baja. Las dos corren a la vez.
    with (PREVIEW_SEM if lane == "preview" else EDIT_SEM if lane == "edit" else RENDER_SEM):
        _LANE.fast = (lane in ("edit", "preview"))
        # Mientras FFmpeg renderiza el primer clip, se descargan en paralelo los segmentos
        # de los siguientes. Si una plataforma falla, render_clip conserva su descarga normal.
        prefetch_threads = []
        if job.get("params", {}).get("url") and len(work) > 1:
            from concurrent.futures import ThreadPoolExecutor
            pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="lico-prefetch")
            # El primero lo descarga el render normal; precargamos los siguientes para evitar duplicados.
            prefetch_threads = [pool.submit(_prefetch_clip_source, job, it, s) for it, _ in work[1:]]
        else:
            pool = None
        try:
            for it, sub in work:
                if sub.get("cancel") or job["id"] not in JOBS:
                    sub["status"] = "cancelled"
                    continue
                while it.get("night") and MAN and not sub.get("cancel") and job["id"] in JOBS and not MAN.night_ready(MAN.battery()):
                    sub["status"], sub["stage"] = "queued", "Cola nocturna: espera de noche y con el celular cargando…"
                    time.sleep(30)
                if sub.get("cancel") or job["id"] not in JOBS:
                    sub["status"] = "cancelled"
                    continue
                try:
                    sub["status"] = "running"
                    sub["t_start"] = now()
                    sub["stage"] = "Preparando render…"
                    fc = job.get("facecam") or default_cam()
                    for _try in (1, 2):         # v6.6: si un clip falla, se reintenta una vez solo antes de dar error
                        try:
                            sub["file"] = render_clip(job, sub, it, s, fc)
                            break
                        except Cancelled:
                            raise
                        except Exception as _e1:
                            if _try == 2 or sub.get("cancel"):
                                raise
                            sub["log"].append("Reintentando el render: " + str(_e1)[:120])
                            setp(sub, 5, "Reintentando…")
                    try:
                        sub["dur"] = round(probe(job["dir"] / sub["file"])["duration"], 1)
                    except Exception:
                        pass
                    sub["status"] = "done"
                    try:
                        if lane in ("edit", "bulk"):      # v6.6: lo que editas Y lo que apruebas en el maratón va directo a la galería (DCIM)
                            deliver_to_gallery(job, sub)
                    except Exception as e_g:
                        sub["log"].append("No pude mandarlo a la galería: " + str(e_g)[:100])
                    setp(sub, 100, "Listo")
                    if lane != "preview":       # la vista previa no es un export: no borra los de verdad
                        prune_exports(job, sub["i"], sub["n"])
                except Cancelled:
                    sub["status"] = "cancelled"
                except Exception as e:
                    sub["status"] = "error"
                    sub["error"] = str(e)[:400]
                    sub["log"].append("Error: " + str(e)[:300])
                save_job(job)
            try:   # un solo aviso al terminar todo el lote
                ok_n = sum(1 for _it, sb in work if sb["status"] == "done")
                bad_n = sum(1 for _it, sb in work if sb["status"] == "error")
                if (ok_n or bad_n) and lane != "preview":
                    _secs = sum(max(0.0, float(it.get("end", 0)) - float(it.get("start", 0))) for it, sb in work if sb["status"] == "done")
                    notify(("✅ " + plural(ok_n, "clip exportado", "clips exportados")) if ok_n else "⚠️ Falló la exportación",
                           ((f"{fmt_dur(_secs)} de video listo para publicar" if _secs else "Listos para publicar")
                            + (f" · {plural(bad_n, 'falló', 'fallaron')}" if bad_n else "")) if ok_n
                           else "No se pudo crear ningún clip: abre el trabajo para ver el error.",
                           key=f"smclips-e-{job['id'][:6]}", url="/#job=" + job["id"])
            except Exception:
                pass
        finally:
            if pool:
                pool.shutdown(wait=False, cancel_futures=True)


# ---------------------------------------------------------------- (publicar en redes: eliminado)
QUEUE = []                      # se conserva vacío por compatibilidad con código viejo
Q_LOCK = threading.RLock()
PENDING = ("pending", "running")


def mask(s):
    s = s or ""
    return (s[:4] + "…" + s[-3:]) if len(s) > 10 else ("•" * len(s))


def save_queue():
    return


def load_queue():
    return 0


def scheduler_loop():
    return


# ---------------------------------------------------------------- servidor web
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = None  # sin límite: los directos de varias horas pesan mucho
JID_RE = re.compile(r"[0-9a-f]{12}")


def get_job(jid):
    if not JID_RE.fullmatch(jid) or jid not in JOBS:
        abort(404)
    return JOBS[jid]


def err(msg, code=400):
    return jsonify({"error": msg}), code


@app.get("/ping")
def ping():
    return "ok", 200


@app.get("/")
def index():
    p = BASE / "static" / "index.html"
    try:
        html = p.read_text(encoding="utf-8")
    except Exception:
        return Response("Falta static/index.html (reinstala SmClips con instalar.sh).", status=500, mimetype="text/plain")
    # los módulos (panel «✨ Pro», pantalla de TikTok LIVE) se enganchan solos; si algo falla, la interfaz base sigue igual
    inj = ('<link rel="stylesheet" href="/static/live_ui.css"><script src="/static/live_ui.js" defer></script>')   # v4.3.4: sin panel ✨ Pro (solo la pantalla LIVE)
    html = html.replace("</body>", inj + "</body>", 1) if "</body>" in html else html + inj
    return Response(html, mimetype="text/html", headers={"Cache-Control": "no-cache"})


SMCLIPS_LOGO = __import__("base64").b64decode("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")


@app.get("/smclips-logo.jpg")
def smclips_logo():
    try:                                 # logo nuevo (transparente) en static/logo.png; si falta, el de siempre
        return Response((Path(__file__).resolve().parent / "static" / "logo.png").read_bytes(), mimetype="image/png",
                        headers={"Cache-Control": "no-cache"})
    except Exception:
        return Response(SMCLIPS_LOGO, mimetype="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/favicon.ico")
def favicon():
    return Response(status=204)



@app.get("/api/diag")
def api_diag():
    """Diagnóstico de un clic: FFmpeg, yt-dlp, claves, espacio, etc."""
    import importlib.util
    import shutil as _sh
    rows = []
    def ok(name, good, detail=""):
        rows.append({"name": name, "ok": bool(good), "detail": detail})

    ff = shutil.which("ffmpeg") or (str(BASE / "bin" / "ffmpeg") if (BASE / "bin" / "ffmpeg").is_file() else None)
    ok("FFmpeg", bool(ff), ff or "No está en PATH. En Termux: pkg install ffmpeg")

    yd = ytdlp_cmd()
    ver = ""
    if yd:
        try:
            r = subprocess.run(yd + ["--version"], capture_output=True, text=True, timeout=12)
            ver = (r.stdout or r.stderr or "").splitlines()[0][:80] if r.returncode == 0 or r.stdout else ""
        except Exception as e:
            ver = str(e)[:80]
    ok("yt-dlp", bool(yd), ver or "Falta. En Termux: pip install -U yt-dlp")

    ok("curl-cffi (Kick)", importlib.util.find_spec("curl_cffi") is not None,
       "OK" if importlib.util.find_spec("curl_cffi") else 'pip install "yt-dlp[default,curl-cffi]"')

    ok("IA de texto (clips y títulos)", has_llm(), ", ".join(AI_PROVIDERS[p]["name"] for p in ai_with_keys("text")) or "Pega una clave en Ajustes")
    ok("IA de voz (transcripción)", has_stt(), ", ".join(AI_PROVIDERS[p]["name"] for p in ai_with_keys("stt")) or "Pega una clave de OpenAI o Groq en Ajustes")
    ok("Fuente de texto", bool(find_font()), find_font() or "Instala una fuente (fonts-dejavu)")

    try:
        usage = _sh.disk_usage(str(DATA))
        free_gb = usage.free / (1024 ** 3)
        ok("Espacio libre", free_gb >= 1.0, f"{free_gb:.1f} GB libres en datos")
    except Exception as e:
        ok("Espacio libre", False, str(e)[:80])

    try:
        jobs_n = sum(1 for j in JOBS.values() if not j.get("trashed"))
        ok("Trabajos en memoria", True, f"{jobs_n} stream(s)")
    except Exception:
        ok("Trabajos en memoria", False, "error")

    ok("Notificaciones app", (now() - APP_POLL[0] < 30), "App conectada" if (now() - APP_POLL[0] < 30) else "Abre la app o permite avisos")
    return jsonify({"rows": rows, "ts": now()})


@app.post("/api/update_ytdlp")
def api_update_ytdlp():
    """Actualiza yt-dlp con pip (desde Ajustes)."""
    try:
        _yd0 = ytdlp_cmd() if getattr(sys, "frozen", False) else None
        r = subprocess.run(
            (_yd0 + ["-U"]) if _yd0 else [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"],
            capture_output=True, text=True, timeout=180, encoding="utf-8", errors="replace",
        )
        out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()[-1500:]
        ok = r.returncode == 0
        ver = ""
        yd = ytdlp_cmd()
        if yd:
            try:
                v = subprocess.run(yd + ["--version"], capture_output=True, text=True, timeout=12)
                ver = (v.stdout or "").splitlines()[0][:80]
            except Exception:
                pass
        return jsonify({"ok": ok, "log": out, "version": ver})
    except Exception as e:
        return err(str(e)[:200], 500)


@app.post("/api/ai/test")
def api_ai_test():
    """Prueba cada IA con clave (texto, visión y voz) y dice cuál funciona y cuál falla, con el motivo."""
    import concurrent.futures as cf
    tmp = DATA / "aitest"
    tmp.mkdir(parents=True, exist_ok=True)
    jpg, mp3 = tmp / "t.jpg", tmp / "t.mp3"
    if shutil.which("ffmpeg"):
        for out, args in ((jpg, ["-f", "lavfi", "-i", "color=c=red:s=96x96", "-frames:v", "1"]),
                          (mp3, ["-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "1", "-b:a", "32k"])):
            try:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin"] + args + [str(out)], capture_output=True, timeout=30)
            except Exception:
                pass
    items = [("texto", c) for c in ai_candidates("text")]
    if jpg.is_file():
        items += [("visión", c) for c in ai_candidates("vision")]
    if mp3.is_file():
        items += [("voz", c) for c in ai_candidates("stt")]

    def run(it):
        task, cand = it
        t0 = time.time()
        res = {"task": task, "provider": AI_PROVIDERS[cand[0]]["name"], "model": cand[1], "ok": False, "ms": 0, "msg": ""}
        try:
            if task == "voz":
                _whisper_one(cand, str(mp3))
                res["ok"] = True
            else:
                if task == "visión":
                    blocks = [img_block(jpg), {"type": "text", "text": "¿De qué color es la imagen? Responde con una palabra."}]
                else:
                    blocks = [{"type": "text", "text": "Di OK."}]
                out = _call_one(cand, "Responde en una sola palabra.", blocks, blocks, 1500, 60)
                res["ok"], res["msg"] = bool(out.strip()), out.strip()[:40]
        except Exception as e:
            res["msg"] = str(e)[:200]
        res["ms"] = int((time.time() - t0) * 1000)
        return res
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(run, items))
    return jsonify({"results": results})


@app.get("/api/config")
def api_config_get():
    import importlib.util
    cfg = load_config()
    return jsonify({"ai": has_llm(), "stt": has_stt(),
                    "ai_mask": mask(ai_key("alt")), "stt_mask": mask(ai_key("openai")),
                    "providers": ai_providers_public(), "ai_route": ai_route_public(),
                    "ffmpeg": bool(shutil.which("ffmpeg")), "ytdlp": bool(ytdlp_cmd()), "font": bool(find_font()),
                    "impers": importlib.util.find_spec("curl_cffi") is not None,
                    "defaults": sanitize_settings(cfg.get("defaults") or {}), "port": PORT,
                    "notify": cfg.get("notify", True) is not False, "termux_api": False, "app_notify": (now() - APP_POLL[0] < 30),
                    "autostart": autostart_installed(), "idle_off_min": cfg.get("idle_off_min", 30),
                    "streamer_names": cfg.get("streamer_names") or {},
                    "kick_logo_slugs": cfg.get("kick_logo_slugs") or []})


@app.post("/api/config")
def api_config_set():
    d = request.get_json(silent=True) or {}

    def fn(cfg):
        ks = {}
        for k in ("alt_key", "openai_key"):      # compatibilidad con la versión anterior
            if k in d:
                ks[k[:-4]] = d.get(k, "")
        if isinstance(d.get("keys"), dict):
            for pid, v in d["keys"].items():
                if pid in AI_PROVIDERS:
                    ks[pid] = v
        for pid, v in ks.items():
            v = str(v or "").strip()
            if v == "-":
                cfg.pop(pid + "_key", None)
            elif v:
                cfg[pid + "_key"] = v
        if isinstance(d.get("ai_route"), dict):
            r = {}
            for task in ("text", "vision", "stt"):
                x = d["ai_route"].get(task) or {}
                p = str(x.get("p", "")).strip()
                if p == "" or p in AI_PROVIDERS:
                    r[task] = {"p": p, "m": str(x.get("m", "")).strip()[:80]}
            cfg["ai_route"] = r
        if isinstance(d.get("ai_urls"), dict):
            urls = dict(cfg.get("ai_urls") or {})
            for pid, u in d["ai_urls"].items():
                u = str(u or "").strip()
                if pid not in AI_PROVIDERS:
                    continue
                if not u:
                    urls.pop(pid, None)
                elif u.startswith("https://") or u.startswith("http://localhost") or u.startswith("http://127."):
                    urls[pid] = u[:300]
            cfg["ai_urls"] = urls
        if isinstance(d.get("defaults"), dict):
            cfg["defaults"] = sanitize_settings(d["defaults"])
        if "kick_logo_slugs" in d:
            _v = d["kick_logo_slugs"]
            _v = re.split(r"[,\n;]+", _v) if isinstance(_v, str) else (_v if isinstance(_v, list) else [])
            cfg["kick_logo_slugs"] = [x for x in dict.fromkeys(_norm_slug(i) for i in _v) if x][:60]
        if "notify" in d:
            cfg["notify"] = bool(d["notify"])
        if "idle_off_min" in d:
            cfg["idle_off_min"] = int(clamp(d.get("idle_off_min"), 0, 720, 30))
    cfg_update(fn)
    return api_config_get()


# ---- trabajos
def export_eta(e):
    """Segundos que faltan para este clip (None si no se puede estimar todavia)."""
    try:
        pr = e.get("progress", 0)
        if e.get("status") == "running" and e.get("t_start") and pr >= 8:
            return int((now() - e["t_start"]) / pr * (100 - pr))
    except Exception:
        pass
    return None


def public_export(j, e):
    return {"n": e["n"], "i": e.get("i"), "status": e["status"], "progress": e.get("progress", 0), "stage": e.get("stage", ""),
            "error": e.get("error"), "title": e.get("title", ""), "layout": e.get("layout", ""), "ready": bool(e.get("file")),
            "dur": e.get("dur", 0), "log": e.get("log", [])[-3:], "created": e.get("created", 0), "eta": export_eta(e), "lane": e.get("lane", "bulk"),
            "res": (MAN.res_label(e.get("src_res")) if MAN else {}), "pub": (MAN.published_map(QUEUE, j["id"]).get(e["n"], []) if MAN else []),
            "advice": (MAN.duration_advice(e.get("dur") or 0) if (MAN and e.get("dur")) else {}), "power": e.get("power", "")}


def _streamer_of(j):
    p = j.get("params") or {}
    try:
        return p.get("streamer_slug") or p.get("streamer") or (kick_slug(p.get("url")) if p.get("url") else "") or ""
    except Exception:
        return ""


def _public_job_base(j):
    return {"id": j["id"], "label": j.get("label", ""), "created": j["created"], "status": j["status"],
            "progress": j["progress"], "stage": j["stage"], "log": j["log"][-25:], "error": j["error"],
            "base_offset": j["base_offset"], "ai": j["ai_used"], "facecam": j["facecam"], "facecam_src": j.get("facecam_src", ""), "gamerect": j.get("gamerect"),
            "auto": j.get("auto", False), "auto_pending": j.get("auto_pending", False),
            "settings": sanitize_settings(j.get("settings") or {}),
            "meta": j["meta"] and {"width": j["meta"]["width"], "height": j["meta"]["height"], "duration": j["meta"]["duration"]},
            "has_url": bool(j["params"].get("url")), "streamer_slug": j["params"].get("streamer_slug") or j["params"].get("streamer") or kick_slug(j["params"].get("url")), "streamer_name": j["params"].get("streamer_name", ""),
            "streamer_avatar": (j["params"].get("streamer_avatar") or (kick_channel_info(j["params"].get("streamer_slug") or j["params"].get("streamer") or kick_slug(j["params"].get("url")) or {}).get("avatar") or "")),
            "clips": [{k: c.get(k) for k in ("i", "start", "end", "t_peak", "intensity", "cat", "title", "reason", "layout", "cx", "cy",
                                             "zoom", "title_on", "title_y", "logo_x", "logo_y", "title_style", "title_hl", "title_red", "title_scale", "mc_opts", "cam", "game", "transcript", "why", "voice", "words", "mods", "overlays", "cap_lines", "rank", "similar", "caption", "hashtags", "top_pick", "safety", "music_risk", "debate", "look", "no_streamer_logos", "fl", "lbg", "dyn_zoom", "cut_silence", "captions", "cap_style", "loop_fade", "follow_face", "hook_first", "sfx_auto", "progress_bar", "vx", "search", "story", "story_parts", "noise", "empty", "fused", "remate", "needs_ctx", "published", "pipeline", "tags")}
                      | {"thumb": f"/api/pc/v64/thumb/{j['id']}/{c['i']}"} for c in j["clips"]],
            "exports": [public_export(j, e) for e in j["exports"]]}


def public_job(j):
    d = _public_job_base(j)
    if RES:        # v4.6: nota de «probable viral» por clip (estimación; mejora con las vistas que anotas en «Publicado»)
        try:
            hist = RES.history(list(JOBS.values()), _streamer_of)
            slug = _streamer_of(j)
            src = {c.get("i"): c for c in j.get("clips", [])}
            for c in d["clips"]:
                c.update(RES.viral_for(src.get(c["i"]) or c, slug, hist))
        except Exception as e:
            logx("error", "viral", f"nota viral: {e}")
    return d


@app.get("/api/results")
def api_results():
    if not RES:
        return err("El módulo de resultados no cargó", 500)
    def nm(slug):
        try:
            st = (load_streamers() or {}).get(slug) or {}
            return st.get("name") or slug
        except Exception:
            return slug
    return jsonify(RES.ranking(list(JOBS.values()), _streamer_of, nm))


@app.get("/api/views_due")
def api_views_due():
    return jsonify({"items": RES.views_due(list(JOBS.values())) if RES else []})


@app.get("/api/analysis_queue")
def api_analysis_queue():
    """Cola visible de análisis: subidas y descargas en paralelo."""
    out = []
    for j in JOBS.values():
        if j.get("trashed"):
            continue
        if j.get("status") not in ("queued", "running"):
            continue
        src = "upload" if (j.get("params") or {}).get("manual") or not (j.get("params") or {}).get("url") else "download"
        out.append({"id": j["id"], "label": j.get("label") or "", "status": j["status"],
                    "progress": j.get("progress", 0), "stage": j.get("stage") or "",
                    "source": src, "created": j.get("created", 0)})
    out.sort(key=lambda x: x["created"])
    return jsonify({"items": out, "upload_busy": sum(1 for x in out if x["source"] == "upload"),
                    "download_busy": sum(1 for x in out if x["source"] == "download")})


@app.get("/api/jobs")
def api_jobs():
    out = [{"id": j["id"], "label": j.get("label", ""), "created": j["created"], "status": j["status"],
            "progress": j["progress"], "clips": len(j["clips"]),
            "done": sum(1 for e in j["exports"] if e["status"] == "done"), "exports": len(j["exports"])}
           for j in JOBS.values() if not j.get("trashed")]
    out.sort(key=lambda x: -x["created"])
    return jsonify(out)


@app.post("/api/today/lookup")
def api_today_lookup():
    """Busca el VOD más reciente visible para cada canal de Kick (sin descargarlo)."""
    d = request.get_json(silent=True) or {}
    raw = d.get("streamers") or []
    slugs = []
    for value in raw[:4]:
        slug = str(value or "").strip().strip("@")
        slug = re.sub(r"^https?://(?:www\.)?kick\.com/", "", slug, flags=re.I).split("/")[0]
        if re.fullmatch(r"[A-Za-z0-9_.-]{1,50}", slug) and slug.lower() not in [x.lower() for x in slugs]:
            slugs.append(slug)
    if not slugs:
        return err("Escribe al menos un nombre de streamer de Kick.")
    try:
        from curl_cffi import requests as cr
    except Exception:
        return err('Falta curl-cffi. En Termux prueba: pip install "yt-dlp[default,curl-cffi]"', 500)

    results = []
    headers = {"Accept": "application/json", "Referer": "https://kick.com/", "User-Agent": "Mozilla/5.0"}
    for slug in slugs:
        item = {"slug": slug, "name": slug, "avatar": "", "vod_url": "", "title": "", "created_at": "", "duration": "", "error": ""}
        try:
            channel = None
            for endpoint in (f"https://kick.com/api/v2/channels/{urllib.parse.quote(slug)}",):
                try:
                    resp = cr.get(endpoint, impersonate="chrome", timeout=20, headers=headers)
                    if resp.status_code == 200:
                        channel = resp.json(); break
                except Exception:
                    pass
            info = kick_channel_info(slug)
            item["name"] = info.get("name") or slug
            item["avatar"] = info.get("avatar") or ""
            if isinstance(channel, dict) and not item["avatar"]:
                ch = channel.get("user") or channel.get("channel") or channel
                if isinstance(ch, dict):
                    item["name"] = str(ch.get("username") or ch.get("slug") or ch.get("name") or item["name"])
                    item["avatar"] = str(ch.get("profile_pic") or ch.get("profile_picture") or ch.get("avatar") or "")
            resp = cr.get(f"https://kick.com/api/v2/channels/{urllib.parse.quote(slug)}/videos", impersonate="chrome", timeout=25, headers=headers)
            if resp.status_code != 200:
                item["error"] = f"Kick respondió HTTP {resp.status_code}; no pude consultar sus VODs."
                results.append(item); continue
            data = resp.json()
            videos = data if isinstance(data, list) else (data.get("data") or data.get("videos") or data.get("livestreams") or [])
            if isinstance(videos, dict):
                videos = videos.get("data") or videos.get("videos") or []
            if not isinstance(videos, list): videos = []
            chosen = None
            for v in videos:
                if not isinstance(v, dict): continue
                # Kick suele incluir UUID en video.uuid o video.id; exigimos un identificador usable.
                vid = str(v.get("uuid") or v.get("video_uuid") or v.get("id") or "")
                nested = v.get("video") if isinstance(v.get("video"), dict) else {}
                vid = str(nested.get("uuid") or nested.get("id") or vid)
                if not vid or not re.fullmatch(r"[0-9a-fA-F-]{20,40}", vid):
                    continue
                chosen = (v, vid); break
            if not chosen:
                item["error"] = "No encontré un VOD público reciente en la respuesta de Kick. Puede que el canal no tenga VODs disponibles o que Kick haya cambiado su API."
            else:
                v, vid = chosen
                item["vod_url"] = f"https://kick.com/{slug}/videos/{vid}"
                item["title"] = str(v.get("session_title") or v.get("title") or v.get("livestream_title") or "Último VOD disponible")[:180]
                item["created_at"] = str(v.get("created_at") or v.get("published_at") or v.get("start_time") or "")[:50]
                item["duration"] = str(v.get("duration") or v.get("length") or "")[:30]
                thumb = v.get("thumbnail") or v.get("thumbnail_url") or v.get("screenshot")
                if isinstance(thumb, dict): thumb = thumb.get("url") or thumb.get("src")
                item["thumbnail"] = str(thumb or "")
        except Exception as e:
            item["error"] = (str(e) or "Error consultando Kick")[:220]
        results.append(item)
    return jsonify({"results": results})


@app.post("/api/analyze")
def api_analyze():
    if not shutil.which("ffmpeg"):
        return err("FFmpeg no está instalado (pkg install ffmpeg)", 500)
    url = request.form.get("url", "").strip()
    f = request.files.get("file")
    lpath = request.form.get("path", "").strip().strip('"').strip("'")
    if lpath:
        lp = Path(os.path.expanduser(lpath))
        if not lp.is_file():
            return err(f"No encuentro ese archivo en el celular: {lpath}. En Termux las descargas están en /sdcard/Download/ "
                       "(corre antes termux-setup-storage).")
    if not url and not lpath and not (f and f.filename):
        return err("Pega el link del VOD, escribe la ruta del archivo o sube un video")
    if url and not re.match(r"https?://", url):
        return err("El link debe empezar con http:// o https://")
    if url and LIVE_HOOK[0]:                       # TikTok LIVE: lo atiende modulos/tiktok_live.py (graba por partes y saca clips en vivo)
        try:
            _lv = LIVE_HOOK[0](url, request.form)
        except Exception as e:
            logx("error", "live", f"no pude iniciar el LIVE: {e}")
            return err("No pude iniciar la grabación del LIVE: " + str(e)[:200], 500)
        if _lv is not None:
            return _lv
    try:
        s_in = json.loads(request.form.get("settings") or "{}")
    except ValueError:
        s_in = {}
    settings = sanitize_settings(s_in, load_config().get("defaults"))
    p_mode = (request.form.get("mode") or "").strip()
    p_streamer = (request.form.get("streamer") or "").strip()
    p_name = (request.form.get("streamer_name") or "").strip()
    if not p_streamer and url:
        p_streamer = kick_slug(url) or ""
    # Si coincide con un streamer guardado → plantilla + logo en todos los clips
    matched_slug, matched_st = match_streamer(p_streamer, p_name)
    if matched_st:
        p_streamer = matched_slug or p_streamer
        if not p_name:
            p_name = matched_st.get("name") or p_name
        settings["_streamer_name"] = p_name
        settings = apply_profile(settings, p_streamer, p_mode if p_mode in MODES else "")
        settings["watermark"] = True if settings.get("logo") else settings.get("watermark", True)
    elif p_mode in MODES or p_streamer:
        settings = apply_profile(settings, p_streamer, p_mode if p_mode in MODES else "")
    params = {"url": url, "file_name": None, "t_from": parse_time(request.form.get("t_from")),
              "t_to": parse_time(request.form.get("t_to")),
              "n_clips": int(clamp(request.form.get("n_clips"), 1, 60, 20)),
              "clip_len": int(clamp(request.form.get("clip_len"), 40, 300, 40)),
              "no_limit": request.form.get("no_limit", "1") != "0",
              "manual": request.form.get("manual") == "1",
              "deep": request.form.get("deep", "1") != "0",
              "use_chat": request.form.get("use_chat", "1") != "0",
              "min_score": int(clamp(request.form.get("min_score"), 0, 100, 0)),
              "context": int(clamp(request.form.get("context"), 0, 60, 0)),
              "rigor": request.form.get("rigor") if request.form.get("rigor") in RIGOR_THR else "normal",
              "category": (request.form.get("category") or "").strip().lower()[:20],
              "marks": [t for t in (parse_time(x) for x in re.split(r"[,;\s]+", request.form.get("marks") or "") if x) if t]}
    form_name = re.sub(r"\s+", " ", request.form.get("streamer_name") or "").strip()[:40]
    if form_name:
        p_name = form_name
    slug = (p_streamer or kick_slug(url) or "")[:50]
    # Re-match por si el slug del URL encaja con favoritos
    ms, mst = match_streamer(slug, p_name or "")
    if mst:
        slug = ms or slug
        if not p_name:
            p_name = mst.get("name") or p_name
        if not settings.get("logo") and mst.get("logo"):
            settings = apply_profile(settings, slug, p_mode if p_mode in MODES else "")
            settings["watermark"] = True
    saved = load_config().get("streamer_names") or {}
    if not p_name and slug:
        p_name = saved.get(slug.lower(), "")
    if p_name and slug and saved.get(slug.lower()) != p_name:
        cfg_update(lambda cfg: cfg.setdefault("streamer_names", {}).__setitem__(slug.lower(), p_name))
    params["streamer_name"], params["streamer_slug"] = p_name or "", slug
    try:
        if slug:
            _inf = kick_channel_info(slug)
            if _inf.get("avatar"):
                params["streamer_avatar"] = _inf["avatar"]
            if not p_name and _inf.get("name"):
                params["streamer_name"] = _inf["name"]
    except Exception:
        pass
    cleanup_old_jobs()
    label = (url.rstrip("/").split("/")[-1][:40] if url else (Path(lpath).name if lpath else (f.filename or "video"))[:40])
    drive_id = drive_file_id(url)
    if drive_id:                      # v4.16: link de Google Drive → se baja el archivo completo y se trata como video local
        params["drive_id"], params["drive_url"] = drive_id, url      # v4.17: se ve «como Kick» (versión liviana) y los clips se cortan por rangos
        label = "Video de Google Drive"
    job = new_job(params, label, settings, settings["auto_create"] and not params["manual"])
    file_name = None
    if lpath and not url:
        ext = lp.suffix.lower()
        file_name = "source" + (ext if re.fullmatch(r"\.[a-z0-9]{2,5}", ext) else ".mp4")
        try:
            os.symlink(lp.resolve(), job["dir"] / file_name)  # sin copiar: sirve para videos de muchas horas
        except (OSError, NotImplementedError):
            try:
                os.link(lp.resolve(), job["dir"] / file_name)   # Windows sin admin: enlace duro (mismo disco)
            except (OSError, NotImplementedError):
                shutil.copyfile(lp, job["dir"] / file_name)
        params["file_name"] = file_name
        job["orig"] = file_name
    elif f and f.filename and not url:
        ext = Path(f.filename).suffix.lower()
        file_name = "source" + (ext if re.fullmatch(r"\.[a-z0-9]{2,5}", ext) else ".mp4")
        f.save(job["dir"] / file_name)
        params["file_name"] = file_name
        job["orig"] = file_name

    def run():
        fname = file_name
        if fname:
            try:
                job["orig_info"] = probe(job["dir"] / fname)
            except Exception as e:
                job["status"], job["error"] = "error", str(e)
                save_job(job)
                return
        # Subida manual y descarga de VOD usan colas distintas: pueden ir en paralelo.
        sem = UPLOAD_SEM if (fname or params.get("manual")) else DOWNLOAD_SEM
        with sem:
            (manual_job if params["manual"] else analyze_job)(job)

    threading.Thread(target=run, daemon=True).start()
    return jsonify({"id": job["id"]})


@app.get("/api/job/<jid>")
def api_job(jid):
    return jsonify(public_job(get_job(jid)))


@app.post("/api/job/<jid>/label")
def api_job_label(jid):
    j = get_job(jid)
    lab = str((request.get_json(silent=True) or {}).get("label", "")).strip()[:80]
    if not lab:
        return err("Escribe un nombre")
    j["label"] = lab
    save_job(j)
    return jsonify({"label": lab})


@app.post("/api/job/<jid>/resume")
def api_job_resume(jid):
    j = get_job(jid)
    if j["status"] not in ("error", "cancelled"):
        return err("Este trabajo no está detenido")
    j.update({"status": "queued", "error": None, "progress": 0, "stage": "Reanudando...", "cancel": False, "log": JobLog(j["id"][:6])})
    save_job(j)
    def _resume():
        # Reanudar usa la cola de descarga/análisis (mismo camino que analyze_job)
        with DOWNLOAD_SEM:
            analyze_job(j)
    threading.Thread(target=_resume, daemon=True).start()
    return jsonify({"ok": True})


@app.post("/api/backup")
def api_backup():
    import zipfile
    base = next((b for b in (Path.home() / "storage" / "downloads", Path("/sdcard/Download"), Path.home() / "Documents", DATA) if b.exists() and os.access(b, os.W_OK)), DATA)
    path = base / f"SmClips-respaldo-{time.strftime('%Y%m%d-%H%M')}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in DATA.rglob("*"):
            rel = f.relative_to(DATA)
            if f.is_file() and rel.parts[0] not in ("jobs", "backups") and f != path:
                z.write(f, str(rel))
    return jsonify({"path": str(path)})


@app.post("/api/restore")
def api_restore():
    import zipfile, io
    f = request.files.get("file")
    if not f:
        return err("Elige el archivo de respaldo")
    try:
        z = zipfile.ZipFile(io.BytesIO(f.read()))
    except Exception:
        return err("Ese archivo no es un respaldo válido")
    n = 0
    root = DATA.resolve()
    for name in z.namelist():
        parts = Path(name).parts
        if name.endswith("/") or not parts or ".." in parts or Path(name).is_absolute() or parts[0] in ("jobs", "backups"):
            continue
        dest = (DATA / name).resolve()
        if root not in dest.parents:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(z.read(name))
        n += 1
    return jsonify({"restored": n})


@app.delete("/api/job/<jid>")
def api_job_delete(jid):
    j = get_job(jid)
    if any(t["job"] == jid and t["status"] in PENDING for t in QUEUE):
        return err("Este trabajo tiene publicaciones pendientes. Cancélalas primero en la pestaña Cola.", 409)
    stop_job(j)
    j["trashed"] = now()
    save_job(j)
    return jsonify({"ok": True})


@app.get("/api/trash")
def api_trash():
    return jsonify([{"id": j["id"], "label": j.get("label", ""), "created": j["created"],
                     "days_left": max(0, int(7 - (now() - j["trashed"]) / 86400) + 1)} for j in JOBS.values() if j.get("trashed")])


@app.post("/api/trash/<jid>/restore")
def api_trash_restore(jid):
    j = get_job(jid)
    j.pop("trashed", None)
    save_job(j)
    return jsonify({"ok": True})


@app.delete("/api/trash/<jid>")
def api_trash_purge(jid):
    j = get_job(jid)
    stop_job(j)
    delete_job(jid)
    return jsonify({"ok": True})


@app.post("/api/feedback")
def api_feedback():
    d = request.get_json(silent=True) or {}
    cat = str(d.get("cat") or "otro")[:20]
    f = load_feedback()
    f.setdefault(cat, {"up": 0, "down": 0})["up" if d.get("good") else "down"] += 1
    (DATA / "feedback.json").write_text(json.dumps(f), encoding="utf-8")
    if SENT:        # v4.5: voto con características del clip + motivo del botón «Mal clip»
        try:
            j = JOBS.get(str(d.get("jid") or ""))
            c = clip_by_i(j, d.get("i")) if j else None
            base = dict(c or {})
            base.setdefault("cat", cat)
            reason = str(d.get("reason") or "")
            if reason not in SENT.BAD_REASONS:
                reason = "otro" if (not d.get("good") and reason) else ""
            slug = str(((j or {}).get("params") or {}).get("streamer_slug") or "").lower()
            save_vote(SENT.make_vote(base, bool(d.get("good")), reason, slug))
        except Exception as e:
            logx("warn", "votos", str(e)[:120])
    return jsonify({"ok": True})


@app.get("/api/clip_words/<jid>/<int:n>")
def api_clip_words(jid, n):
    """68: palabras del clip con su tiempo (relativo al inicio del clip) para tocar una y mover inicio/final."""
    j = get_job(jid)
    c = clip_by_i(j, n)
    if not c:
        return err("Clip no encontrado", 404)
    cache = j["dir"] / f"words_{n}_{int(c['start'])}_{int(c['end'])}.json"
    if cache.is_file():
        return jsonify({"words": json.loads(cache.read_text(encoding="utf-8")), "cached": True})
    if not has_stt():
        return err("Falta una clave de voz (OpenAI o Groq) en Ajustes.")
    try:
        cut_audio(j, j["low"], c["start"], c["end"] - c["start"], f"w_{n}.mp3")
        wd = whisper(j["dir"] / f"w_{n}.mp3", verbose=True, words=True)
        words = [{"w": str(x.get("word", "")).strip(), "s": round(float(x["start"]), 2), "e": round(float(x["end"]), 2)}
                 for x in (wd.get("words") or []) if str(x.get("word", "")).strip()]
    except Exception as e:
        return err(f"No pude transcribir: {str(e)[:120]}", 500)
    cache.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    return jsonify({"words": words})


@app.post("/api/clip_snap/<jid>/<int:n>")
def api_clip_snap(jid, n):
    """68: {edge: start|end, t: seg. relativo} → ajusta inicio o final del clip a la palabra tocada. No renderiza."""
    j = get_job(jid)
    c = clip_by_i(j, n)
    d = request.get_json(silent=True) or {}
    if not c or d.get("edge") not in ("start", "end"):
        return err("Datos inválidos")
    cache = next(iter(sorted(j["dir"].glob(f"words_{n}_*.json"))), None)
    words = json.loads(cache.read_text(encoding="utf-8")) if cache else []
    t = SENT.snap_word(words, float(d.get("t") or 0), d["edge"]) if SENT else float(d.get("t") or 0)
    total = float((j.get("meta") or {}).get("duration") or 86400)
    if d["edge"] == "start":
        c["start"] = round(max(0.0, min(c["end"] - 3, c["start"] + t)), 1)
    else:
        c["end"] = round(min(total, max(c["start"] + 3, c["start"] + t)), 1)
    save_job(j)
    return jsonify({"ok": True, "start": c["start"], "end": c["end"]})


@app.post("/api/pinned/<jid>/<int:n>")
def api_pinned(jid, n):
    j = get_job(jid)
    c = clip_by_i(j, n)
    if not c:
        return err("Clip no encontrado", 404)
    if not has_llm():
        return err("Falta una clave de IA en Ajustes → Claves de IA")
    try:
        txt = call_ai("Eres community manager de un streamer. Escribe UN comentario corto (máx 100 caracteres), en español, para fijar en el video: "
                          "una pregunta o provocación amistosa que haga que la gente comente. Sin groserías ni hashtags. Responde solo el comentario.",
                          json.dumps({"titulo": c.get("title", ""), "categoria": c.get("cat", ""), "transcripcion": (c.get("transcript") or "")[:500]},
                                     ensure_ascii=False), 100)
        return jsonify({"comment": txt.strip().strip('"')[:120]})
    except Exception as e:
        return err(f"La IA no pudo: {e}", 500)


@app.delete("/api/job/<jid>/_unused")
def _unused(jid):
    return jsonify({})


def stop_job(j):
    j["cancel"] = True
    for e in j["exports"]:
        e["cancel"] = True
        if e.get("proc"):
            try:
                e["proc"].terminate()
            except Exception:
                pass
    if j.get("proc"):
        try:
            j["proc"].terminate()
        except Exception:
            pass


@app.post("/api/cancel/<jid>")
def api_cancel(jid):
    j = get_job(jid)
    stop_job(j)
    return jsonify({"ok": True})


@app.get("/api/file/<jid>/<name>")
def api_file(jid, name):
    j = get_job(jid)
    if not re.fullmatch(r"(thumb_\d+|facecam_frame|cover_\d+_\d+|mini_\d+_\d+_[a-z]+)\.jpg", name):
        abort(404)
    p = j["dir"] / name
    if not p.exists():
        abort(404)
    return send_file(p, mimetype="image/jpeg", max_age=0)


@app.get("/vod/<jid>")
def vod(jid):
    j = get_job(jid)
    if not j["low"]:
        abort(404)
    return send_file(j["dir"] / j["low"], conditional=True, max_age=86400)


def start_drafts(job, items):
    """Borradores rápidos: baja resolución y preset ultrarrápido. No van a la galería."""
    ds = dict(job["settings"], dest_preset="draft", hq_export=False)
    return start_export(job, items, ds, "draft")


def maybe_auto_export(j):
    if j.get("auto_pending") and j["status"] == "ready":
        j["auto_pending"] = False
        if not AUTO_RENDER_ALL:
            if AUTO_DRAFT:
                start_drafts(j, [{"i": c["i"], "start": c["start"], "end": c["end"], "title": c["title"],
                                  "layout": c.get("layout") or ""} for c in j["clips"]])
            return
        start_export(j, [{"i": c["i"], "start": c["start"], "end": c["end"], "title": c["title"], "layout": c.get("layout") or ""}
                         for c in j["clips"]], j["settings"])


@app.post("/api/finish/<jid>")
def api_finish(jid):
    """Borra los clips que no editaste/guardaste (y sus archivos temporales). Lo ya renderizado o en cola se queda."""
    j = get_job(jid)
    keep = {e.get("i") for e in j.get("exports", []) if e.get("lane") != "draft" and e.get("status") in ("queued", "running", "done")}
    removed = purge_unselected(j, keep)
    save_job(j)
    return jsonify({"removed": removed, "kept": len(j.get("clips", []))})


@app.post("/api/facecam/<jid>")
def api_facecam_set(jid):
    j = get_job(jid)
    d = request.get_json(silent=True) or {}
    x, y, w, h = (clamp(d.get(k), 0, 1, None) for k in ("x", "y", "w", "h"))
    if None in (x, y, w, h) or w < 0.04 or h < 0.04:
        return err("Rectángulo inválido")
    j["facecam"] = {"x": x, "y": y, "w": min(w, 1 - x), "h": min(h, 1 - y)}
    j["facecam_src"] = "manual"
    if "game" in d:      # recorte de gameplay del directo (null = automático: todo menos la cámara)
        j["gamerect"] = sanitize_rect(d.get("game"))
    maybe_auto_export(j)
    save_job(j)
    return jsonify({"facecam": j["facecam"], "gamerect": j.get("gamerect"), "auto_started": not j.get("auto_pending")})


@app.get("/api/title_png")
def api_title_png():
    """Vista previa EXACTA del título (el mismo dibujo que sale en el clip final)."""
    q = request.args
    text = re.sub(r"\s+", " ", q.get("text", "")).strip()[:90]
    if not text:
        abort(404)
    style = q.get("style") if q.get("style") in TITLE_STYLES else "lines"
    hl = sanitize_hl([x for x in q.get("hl", "").split(",") if x])
    red = q.get("red", "1") != "0"
    key = hashlib.sha1(json.dumps([text, style, hl, red], ensure_ascii=False).encode()).hexdigest()[:16]
    p = TCACHE / f"{key}.png"
    if not p.exists():
        try:
            dims = make_title_png(p, text, 1080, style, hl, red)
        except Exception:
            dims = None
        if not dims:
            abort(404)
        for o in sorted(TCACHE.glob("*.png"), key=lambda x: x.stat().st_mtime)[:-80]:
            try:
                o.unlink()
            except Exception:
                pass
    return send_file(p, mimetype="image/png", max_age=3600)


@app.get("/api/emoji")
def api_emoji():
    """v6.3: un emoji dibujado como en el titulo del clip (estilo PC, sin los de Android). ?c=<emoji>"""
    c = (request.args.get("c") or "").strip()[:16]
    if not c or not have_pillow():
        abort(404)
    try:
        import io as _io
        img = _emoji_twemoji_png(c, 96)
        if img is None:
            abort(404)
        buf = _io.BytesIO()
        img.save(buf, "PNG")
        return Response(buf.getvalue(), mimetype="image/png", headers={"Cache-Control": "public, max-age=86400"})
    except HTTPException:
        raise
    except Exception:
        abort(404)


@app.post("/api/facecam/<jid>/detect")
def api_facecam_detect(jid):
    j = get_job(jid)
    if CAZ:
        try:
            _f0 = CAZ.face_cam(j)
        except Exception:
            _f0 = None
        if _f0:
            j["facecam"], j["facecam_src"] = _f0, "cv"
            save_job(j)
            return jsonify({"facecam": _f0, "by": "caras"})
    if not has_llm():
        return err("Para detectar la cámara con IA pega una clave de IA con visión (Gemini, OpenAI…). También puedes marcarla con el dedo.")
    try:
        fc = detect_facecam_ai(j)
    except Exception as e:
        msg = str(e)
        if "401" in msg or "authentication" in msg.lower():
            msg = ("La clave de la IA no es válida (error 401). Revísala en Ajustes → Claves de IA; algunas necesitan saldo. "
                   "Si el error es de visión, elige una IA con visión (Gemini, OpenAI). "
                   "Mientras tanto marca tu cámara con el dedo.")
        return err(f"No pude detectar la cámara: {msg[:300]}", 500)
    if not fc:
        return err("No encontré una cámara en ese fotograma. Márcala con el dedo.", 404)
    j["facecam"], j["facecam_src"] = fc, "ia"
    save_job(j)
    return jsonify({"facecam": fc})


@app.post("/api/settings/<jid>")
def api_job_settings(jid):
    j = get_job(jid)
    j["settings"] = sanitize_settings((request.get_json(silent=True) or {}), j.get("settings"))
    save_job(j)
    return jsonify({"settings": j["settings"]})


@app.post("/api/retitle/<jid>")
def api_retitle(jid):
    """Regenera títulos. free=1 fuerza banco local (sin IA)."""
    j = get_job(jid)
    d = request.get_json(silent=True) or {}
    ids = d.get("ids")
    force_free = bool(d.get("free") or d.get("no_ai"))
    name_s = (j.get("params") or {}).get("streamer_name", "") or (j.get("params") or {}).get("streamer_slug", "")
    used = set()
    out = []
    use_ai = (not force_free) and bool(has_llm())
    for c in j.get("clips") or []:
        if ids is not None and c.get("i") not in ids:
            continue
        t = ""
        if use_ai:
            try:
                t = gen_ai_title(j, c, c.get("i") or 0, avoid=list(used)[:12])
            except Exception as e:
                j["log"].append(f"Retítulo IA {c.get('i')}: {str(e)[:80]}")
                t = ""
        if not t or is_generic_title(t) or is_template_title(t):
            t = fallback_title(c, used, name=name_s)
        c["title"] = t
        used.add(str(t).lower())
        out.append({"i": c.get("i"), "title": t})
    save_job(j)
    j["log"].append(f"Títulos regenerados ({'IA+local' if use_ai else 'solo local gratis'}): {len(out)}")
    return jsonify({"ok": True, "titles": out, "mode": "ai" if use_ai else "free"})


@app.post("/api/clips/<jid>")

def api_save_clips(jid):
    """Guarda diseño/título/recorte de clips SIN exportar ni re-descargar. La calidad se aplica al exportar."""
    j = get_job(jid)
    if j["status"] != "ready":
        return err("El análisis aún no termina")
    d = request.get_json(silent=True) or {}
    total = float((j.get("meta") or {}).get("duration") or 86400)
    saved = []
    for c in (d.get("clips") or [])[:40]:
        orig = clip_by_i(j, c.get("i"))
        if not orig:
            continue
        st = clamp(c.get("start"), 0, total, orig.get("start", 0))
        en = clamp(c.get("end"), 0, total, orig.get("end", st + 10))
        if en - st < 3:
            en = min(total, st + 3)
        if c.get("title") is not None:
            orig["title"] = str(c.get("title") or "")[:90]
        orig["start"], orig["end"] = st, en
        if c.get("layout") in LAYOUTS or c.get("layout") == "":
            orig["layout"] = c.get("layout") or ""
        for k, lo, hi, dflt in (("cx", 0, 1, 0.5), ("cy", 0, 1, 0.5), ("zoom", 1, 4, 1.0)):
            if c.get(k) is not None:
                orig[k] = clamp(c.get(k), lo, hi, dflt)
        if c.get("cam") is not None:
            orig["cam"] = sanitize_rect(c.get("cam"))
        if c.get("game") is not None:
            orig["game"] = sanitize_rect(c.get("game"))
        if c.get("overlays") is not None:
            orig["overlays"] = sanitize_overlays(c.get("overlays"))
        if c.get("bg") is not None:
            orig["bg"] = sanitize_bg(c.get("bg"))
        if c.get("title_y") is not None:
            orig["title_y"] = round(clamp(c.get("title_y"), 0.02, 0.98, 0.12), 3)
        elif "title_y" in c:
            orig.pop("title_y", None)
        if c.get("title_style") in TITLE_STYLES:
            orig["title_style"] = c["title_style"]
        if "title_hl" in c:                      # v6.3: palabras del titulo que el usuario eligio en rojo
            _hl = sanitize_hl(c.get("title_hl"))
            if _hl:
                orig["title_hl"] = _hl
            else:
                orig.pop("title_hl", None)
        if c.get("title_red") is not None:
            orig["title_red"] = bool(c["title_red"])
        if c.get("title_on") is not None:
            orig["title_on"] = bool(c["title_on"])
        if c.get("title_scale") is not None:
            orig["title_scale"] = round(clamp(c.get("title_scale"), 0.3, 1.5, 1.0), 2)
        if c.get("published") is not None:          # v4.6: botón «Publicado» (dónde lo subiste y cuántas vistas tuvo)
            orig["published"] = sanitize_published(c.get("published"), orig.get("published"))
            if RES:
                RES.invalidate()
            if orig["published"]:
                orig["pipeline"] = "published"
            elif orig.get("pipeline") == "published":
                orig["pipeline"] = "approved"
        if c.get("mc_opts") is not None:
            orig["mc_opts"] = sanitize_mc_opts(c.get("mc_opts"))
        if c.get("filter") in ("none", "cinematic", "vivid", "mono", "warm", "cool", "vintage", "dramatic"):
            orig["filter"] = c.get("filter")
        if c.get("transition") in ("none", "fade", "flash"):
            orig["transition"] = c.get("transition")
        if c.get("mods") is not None:
            orig["mods"] = _mods_clean(c.get("mods")) or {"fx": [], "cap": ""}
        if c.get("look") is not None and LOOK:
            orig["look"] = LOOK.clean_look(c.get("look"))
        if c.get("no_streamer_logos") is not None:
            orig["no_streamer_logos"] = bool(c.get("no_streamer_logos"))
        if c.get("fl") is not None:
            orig["fl"] = sanitize_fl(c.get("fl"))
        if c.get("lbg") is not None:
            orig["lbg"] = sanitize_lbg(c.get("lbg"))
        if c.get("dyn_zoom") is not None:
            orig["dyn_zoom"] = int(clamp(c.get("dyn_zoom"), 0, 3, 0))
        if c.get("cut_silence") is not None:
            orig["cut_silence"] = bool(c.get("cut_silence"))
        if PCX:
            orig.update(PCX.clean_pc_keys(c))
        saved.append(orig.get("i"))
    save_job(j)
    return jsonify({"ok": True, "saved": saved})


@app.post("/api/export/<jid>")
def api_export(jid):
    j = get_job(jid)
    if j["status"] != "ready":
        return err("El análisis aún no termina")
    d = request.get_json(silent=True) or {}
    preview = d.get("lane") == "preview"
    s = sanitize_settings(d.get("settings") or {}, j.get("settings"))
    if not preview:
        j["settings"] = s
    total = j["meta"]["duration"]
    items = []
    for c in (d.get("clips") or [])[:20]:
        orig = clip_by_i(j, c.get("i"))
        if not orig:
            continue
        st = clamp(c.get("start"), 0, total, orig["start"])
        en = clamp(c.get("end"), 0, total, orig["end"])
        if en - st < 3:
            continue
        en = min(en, st + NOLIMIT_MAX)
        title = str(c.get("title", orig.get("title", "")))[:90]
        lay = c.get("layout") if c.get("layout") in LAYOUTS else ""
        extra = {"cx": clamp(c.get("cx"), 0, 1, 0.5), "cy": clamp(c.get("cy"), 0, 1, 0.5),
                 "zoom": clamp(c.get("zoom"), 1, 4, 1.0),
                 "title_on": (bool(c["title_on"]) if c.get("title_on") is not None else None),
                 "title_y": (round(clamp(c.get("title_y"), 0.02, 0.98, TITLE_CENTER), 3) if c.get("title_y") is not None else None),
                 "logo_x": (round(clamp(c.get("logo_x"), 0, 1, 0.12), 3) if c.get("logo_x") is not None else None),
                 "logo_y": (round(clamp(c.get("logo_y"), 0, 1, 0.07), 3) if c.get("logo_y") is not None else None),
                 "title_style": (c.get("title_style") if c.get("title_style") in TITLE_STYLES else None),
                 "title_hl": sanitize_hl(c.get("title_hl")),
                 "title_scale": (round(clamp(c.get("title_scale"), 0.3, 1.5, 1.0), 2) if c.get("title_scale") is not None else None),
                 "mc_opts": sanitize_mc_opts(c.get("mc_opts")),
                 "title_red": (bool(c["title_red"]) if c.get("title_red") is not None else None),
                 "cam": sanitize_rect(c.get("cam")), "game": sanitize_rect(c.get("game")),
                 "overlays": sanitize_overlays(c.get("overlays")), "bg": sanitize_bg(c.get("bg")),
                 "cap_lines": [[round(float(x[0]), 2), round(float(x[1]), 2), str(x[2])[:90]] for x in (c.get("cap_lines") or [])[:80]
                               if isinstance(x, (list, tuple)) and len(x) >= 3],
                 "filter": c.get("filter") if c.get("filter") in ("none", "cinematic", "vivid", "mono", "warm", "cool", "vintage", "dramatic") else orig.get("filter", "none"),
                 "transition": c.get("transition") if c.get("transition") in ("none", "fade", "flash") else orig.get("transition", "none"),
                 "tags": sanitize_tags(c.get("tags")),
                 "mods": (_mods_clean(c.get("mods")) if c.get("mods") is not None else orig.get("mods")),
                 "look": (LOOK.clean_look(c.get("look")) if (LOOK and c.get("look") is not None) else orig.get("look")),
                 "no_streamer_logos": (bool(c["no_streamer_logos"]) if c.get("no_streamer_logos") is not None else bool(orig.get("no_streamer_logos"))),
                 "fl": (sanitize_fl(c.get("fl")) if c.get("fl") is not None else orig.get("fl")),
                 "lbg": (sanitize_lbg(c.get("lbg")) if c.get("lbg") is not None else orig.get("lbg")),
                 "dyn_zoom": int(clamp(c.get("dyn_zoom") if c.get("dyn_zoom") is not None else orig.get("dyn_zoom"), 0, 3, 0)),
                 "cut_silence": (bool(c["cut_silence"]) if c.get("cut_silence") is not None else orig.get("cut_silence")),
                 "pipeline": (c.get("pipeline") if c.get("pipeline") in PIPELINE_STATES else None)}
        if PCX:
            extra.update(PCX.clean_pc_keys(c, orig))
        if extra.get("tags"):
            record_tag_feedback(orig.get("cat"), extra["tags"])
        orig.update({"start": st, "end": en, "title": title, "layout": lay, **extra})
        items.append({"i": orig["i"], "start": st, "end": en, "title": title, "layout": lay, **extra})
    if not items:
        return err("No hay clips válidos para exportar")
    if preview:                                     # v4.6: vista previa real del editor (no es un export)
        return jsonify({"started": [start_preview(j, dict(items[0]), s)], "preview": True})
    if MAN and not d.get("force"):                  # v4.5 (13): avisa si no cabe antes de empezar
        _ok, _need, _free = MAN.space_check(len(items), sum(it["end"] - it["start"] for it in items), DATA)
        if not _ok:
            return jsonify({"error": f"Poco espacio libre: necesito ~{_need} MB y quedan {_free} MB. Libera espacio o exporta igual.",
                            "low_space": True, "need_mb": _need, "free_mb": _free}), 507
    if d.get("night"):
        for it in items:
            it["night"] = True
    ns = start_export(j, items, s, "edit" if d.get("lane") == "edit" else "bulk")
    removed = purge_unselected(j, {it["i"] for it in items}) if d.get("cleanup") else 0
    save_job(j)
    return jsonify({"started": ns, "removed": removed})


def find_export(jid, n):
    j = get_job(jid)
    e = next((x for x in j["exports"] if x["n"] == n), None)
    if not e:
        abort(404)
    return j, e


@app.post("/api/export/<jid>/<int:n>/cancel")
def api_export_cancel(jid, n):
    j, e = find_export(jid, n)
    e["cancel"] = True
    if e.get("proc"):
        try:
            e["proc"].terminate()
        except Exception:
            pass
    return jsonify({"ok": True})


@app.delete("/api/export/<jid>/<int:n>")
def api_export_delete(jid, n):
    j, e = find_export(jid, n)
    if any(t["job"] == jid and t["export"] == n and t["status"] in PENDING for t in QUEUE):
        return err("Este clip tiene una publicación pendiente. Cancélala primero.", 409)
    if e["status"] in ("queued", "running"):
        return err("Cancela el clip antes de borrarlo.", 409)
    if e.get("file"):
        try:                                # v4.5 (12): papelera de 24 h; se puede restaurar
            td = j["dir"] / "trash24"
            td.mkdir(exist_ok=True)
            shutil.move(str(export_path(j, e)), str(td / e["file"]))
            j.setdefault("trash_exports", []).append({**{k: e.get(k) for k in ("n", "i", "title", "layout", "file", "dur", "created", "src_res")},
                                                      "trashed": now()})
        except Exception:
            try:
                export_path(j, e).unlink()
            except Exception:
                pass
    j["exports"].remove(e)
    save_job(j)
    return jsonify({"ok": True, "trash": "24h"})


@app.get("/api/trash_exports")
def api_trash_exports():
    out = []
    for j in JOBS.values():
        for t in j.get("trash_exports") or []:
            out.append({"job": j["id"], "n": t["n"], "title": t.get("title", ""), "left_h": max(0, round(24 - (now() - t["trashed"]) / 3600, 1))})
    return jsonify(out)


@app.post("/api/trash_exports/<jid>/<int:n>/restore")
def api_trash_exports_restore(jid, n):
    j = get_job(jid)
    t = next((x for x in j.get("trash_exports") or [] if x["n"] == n), None)
    if not t:
        return err("No está en la papelera", 404)
    src = j["dir"] / "trash24" / t["file"]
    if src.is_file():
        shutil.move(str(src), str(j["dir"] / t["file"]))
    j["exports"].append({"n": t["n"], "i": t.get("i"), "status": "done", "progress": 100, "stage": "", "title": t.get("title", ""),
                         "layout": t.get("layout", ""), "file": t["file"], "dur": t.get("dur", 0), "created": t.get("created", now()),
                         "src_res": t.get("src_res"), "dir": j["dir"], "proc": None, "cancel": False, "error": None,
                         "log": JobLog(f"{jid[:6]}/c{n}"), "lane": "bulk"})
    j["trash_exports"].remove(t)
    save_job(j)
    return jsonify({"ok": True})


@app.get("/api/preview_real/<jid>/<int:n>")
def api_preview_real(jid, n):
    sub = PREVIEWS.get(jid, {}).get(n)
    if not sub:
        return jsonify({"status": "gone"})
    return jsonify({"status": sub["status"], "progress": sub.get("progress", 0), "stage": sub.get("stage", ""),
                    "error": sub.get("error"), "ready": bool(sub.get("file")) and sub["status"] == "done", "dur": sub.get("dur", 0)})


_WARMING = set()


def warm_clip_cache(job, c):
    """v4.15: al abrir el editor, transcribe el clip en segundo plano (con 6 s de margen a cada lado) para que el primer ▶ ya no espere a Whisper."""
    key = (job["id"], c.get("i"))
    if key in _WARMING:
        return
    _WARMING.add(key)
    try:
        s = job.get("settings") or {}
        if not (s.get("captions") or s.get("mute_profanity")) or not has_stt() or job["id"] not in JOBS:
            return
        start, end = float(c["start"]), float(c["end"])
        a, b = max(0.0, start - 6.0), end + 6.0
        lang, pr = str(s.get("whisper_lang") or s.get("caption_lang") or ""), s.get("dictionary", "")
        if stt_cache_get(job, start, end - start, lang, pr) is not None:
            return
        src = job["orig"] if job["params"].get("file_name") else job["low"]
        jd = job["dir"]
        f = jd / f"warm_{c['i']}.mp3"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(jd / src),
                            "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(f)], capture_output=True, timeout=120)
        if r.returncode != 0 or not f.is_file():
            return
        try:
            raw = whisper(f, verbose=True, prompt=pr, language=lang)
            stt_cache_put(job, a, b - a, lang, pr, raw)
        finally:
            f.unlink(missing_ok=True)
    except Exception:
        pass
    finally:
        _WARMING.discard(key)


@app.post("/api/warm/<jid>/<int:i>")
def api_warm(jid, i):
    j = get_job(jid)
    c = clip_by_i(j, i)
    if c:
        threading.Thread(target=warm_clip_cache, args=(j, c), daemon=True).start()
    return jsonify({"ok": True})


@app.post("/api/preview_real/<jid>/<int:n>/cancel")
def api_preview_cancel(jid, n):
    sub = PREVIEWS.get(jid, {}).get(n)
    if sub:
        sub["cancel"] = True
        if sub.get("proc"):
            try:
                sub["proc"].terminate()
            except Exception:
                pass
    return jsonify({"ok": True})


@app.get("/previewfile/<jid>/<int:n>")
def previewfile(jid, n):
    j = get_job(jid)
    sub = PREVIEWS.get(jid, {}).get(n)
    if not sub or not sub.get("file"):
        abort(404)
    return send_file(j["dir"] / sub["file"], mimetype="video/mp4", conditional=True, max_age=0)


# ---- v4.7 · Miniaturas: mini-render HD limpio (sin título/logos/subtítulos) -> mejores cuadros -> 3 variantes con la frase elegida
THUMBS = {}     # (jid, i) -> {"frames": [rutas], "n": n_del_render}
THUMB_SETTINGS = {"titles": False, "captions": False, "logo": "", "watermark": False, "intro_text": "", "outro_text": "", "outro_video": "",
                  "music": "", "sfx": "none", "zoom_peak": False, "progress_bar": False, "tts_text": "", "cut_silence": False,
                  "speed": 1.0, "hq_export": False, "dest_preset": "tiktok", "quality": "alta", "resolution": "1080",
                  "mute_profanity": False, "enhance_speech": False, "loop_fade": False}


def _thumb_item(c):
    pk = c.get("t_peak")
    mid = float(pk) if pk is not None and c["start"] <= float(pk) <= c["end"] else c["start"] + (c["end"] - c["start"]) * 0.55
    st = max(float(c["start"]), min(mid - 1.2, float(c["end"]) - 3.2))
    return {"i": c["i"], "start": st, "end": max(st + 3.2, min(float(c["end"]), st + 3.2)), "title": "", "title_on": False,
            "layout": c.get("layout") or "", "cx": c.get("cx"), "cy": c.get("cy"), "zoom": c.get("zoom"), "cam": c.get("cam"),
            "game": c.get("game"), "bg": c.get("bg"), "overlays": [], "cap_lines": [], "no_streamer_logos": True,
            "filter": c.get("filter") or "none", "transition": "none", "mods": {}}


def _thumb_phrases(j, c, n=6):
    title, cat = c.get("title") or "", c.get("cat") or ""
    out = []
    if has_llm():
        try:
            tx = str(c.get("transcript") or "")[:700]
            txt = call_ai(THU.ai_prompt(), [{"type": "text", "text": f"Título del clip: {title}\nCategoría: {cat}\nStreamer: {_streamer_of(j)}\nLo que se dice: {tx}"}], 300, 40)
            out = THU.clean_phrases(extract_json(txt, "["), n)
        except Exception as e:
            logx("warn", "thumb", f"frases con IA: {e}")
    have = {x.lower() for x in out}
    return (out + [x for x in THU.phrases_local(title, cat, n) if x.lower() not in have])[:n + 2]


def _thumb_extract(j, sub, i):
    src = j["dir"] / sub["file"]
    dur = float(sub.get("dur") or probe(src)["duration"])
    frames = []
    for k in range(10):
        name = f"thumbsrc_{i}_{k}.jpg"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{dur * (k + 0.5) / 10:.2f}", "-i", str(src), "-frames:v", "1",
                            "-q:v", "2", str(j["dir"] / name)], capture_output=True)
        if r.returncode == 0:
            frames.append(j["dir"] / name)
    best = [str(x) for x in MAN.pick_covers(frames, 3)] if (MAN and frames) else [str(x) for x in frames[:3]]
    for f in frames:
        if str(f) not in best:
            f.unlink(missing_ok=True)
    try:
        src.unlink(missing_ok=True)
    except Exception:
        pass
    return best


@app.post("/api/thumb/<jid>/<int:i>")
def api_thumb(jid, i):
    if not THU:
        return err("El módulo de miniaturas no cargó", 500)
    j = get_job(jid)
    c = clip_by_i(j, i)
    if not c:
        return err("Clip no encontrado", 404)
    d = request.get_json(silent=True) or {}
    T = THUMBS.setdefault((jid, i), {"frames": [], "n": None})
    if d.get("more") or not c.get("thumb_phrases"):
        c["thumb_phrases"] = _thumb_phrases(j, c)
    phrase = str(d.get("phrase") or "").strip()[:60] or c["thumb_phrases"][0]
    if d.get("fresh"):
        for f in T["frames"]:
            Path(f).unlink(missing_ok=True)
        T["frames"] = []
    frames = [p for p in T["frames"] if os.path.exists(p)]
    if not frames:
        n = T.get("n")
        sub = PREVIEWS.get(jid, {}).get(n) if n is not None else None
        if sub is None:
            T["n"] = start_preview(j, _thumb_item(c), THUMB_SETTINGS, hq=True, kind="thumb")
            return jsonify({"ready": False, "progress": 0, "stage": "Armando cuadros limpios…"})
        if sub["status"] in ("error", "cancelled"):
            T["n"] = None
            return err("No pude sacar los cuadros del clip: " + str(sub.get("error") or sub["status"]), 500)
        if sub["status"] != "done":
            return jsonify({"ready": False, "progress": sub.get("progress", 0), "stage": sub.get("stage", "")})
        frames = _thumb_extract(j, sub, i)
        PREVIEWS.get(jid, {}).pop(n, None)
        T["frames"], T["n"] = frames, None
    if not frames:
        return err("No encontré cuadros utilizables en este clip", 500)
    for old in j["dir"].glob(f"mini_{i}_*.jpg"):
        old.unlink(missing_ok=True)
    vs = THU.render_variants(frames, phrase, j["dir"], f"mini_{i}_{int(time.time()) % 100000}", find_font())
    save_job(j)
    return jsonify({"ready": True, "phrase": phrase, "phrases": c["thumb_phrases"],
                    "variants": [{"style": v["style"], "url": f"/api/file/{jid}/{v['file']}"} for v in vs]})


@app.get("/clipfile/<jid>/<int:n>")
def clipfile(jid, n):
    j, e = find_export(jid, n)
    if not e.get("file"):
        abort(404)
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", e.get("title") or f"clip{n}")[:40] or f"clip{n}"
    _ext = Path(str(e.get("file"))).suffix.lower() or ".mp4"
    return send_file(export_path(j, e), mimetype=("video/webm" if _ext == ".webm" else "video/mp4"), conditional=True, max_age=86400,
                     as_attachment=request.args.get("dl") == "1", download_name=f"{name}{_ext}")


@app.get("/api/frame/<jid>/<int:t>")
def api_frame(jid, t):
    """Un cuadro del video en el segundo t (para elegir el recorte de cada clip)."""
    j = get_job(jid)
    if not j.get("low"):
        abort(404)
    t = int(clamp(t, 0, max(0, int(j["meta"]["duration"]) - 1), 0))
    name = f"frame_{t}.jpg"
    p = j["dir"] / name
    if not p.exists():
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", str(t), "-i", str(j["dir"] / j["low"]),
                            "-frames:v", "1", "-vf", "scale='min(720,iw)':-2", "-q:v", "4", name],
                           cwd=j["dir"], capture_output=True)
        if r.returncode or not p.exists():
            abort(404)
        old = sorted(j["dir"].glob("frame_*.jpg"), key=lambda x: x.stat().st_mtime)[:-40]
        for o in old:
            o.unlink(missing_ok=True)
    return send_file(p, mimetype="image/jpeg", max_age=86400)


# ---------------------------------------------------------------- subtitulos editables, plantillas, referencia, agente
TEMPLATES_FILE = DATA / "templates.json"
TPL_LOCK = threading.Lock()


def load_templates():
    try:
        return json.loads(TEMPLATES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_templates(lst):
    with TPL_LOCK:
        TEMPLATES_FILE.write_text(json.dumps(lst, ensure_ascii=False), encoding="utf-8")


@app.post("/api/captions/<jid>")
def api_captions(jid):
    """Transcribe un tramo del clip y devuelve las lineas de subtitulos para corregirlas antes de renderizar."""
    j = get_job(jid)
    if j["status"] != "ready" or not j.get("low"):
        return err("El análisis aún no termina")
    if not has_stt():
        return err("Para sacar los subtítulos hace falta una clave de voz: OpenAI o Groq (Ajustes → Claves de IA).")
    d = request.get_json(silent=True) or {}
    total = j["meta"]["duration"]
    st = clamp(d.get("start"), 0, total, 0)
    en = clamp(d.get("end"), 0, total, min(total, st + 30))
    if en - st < 2:
        return err("El clip es muy corto")
    try:
        cut_audio(j, str(j["dir"] / j["low"]), st, min(en - st, NOLIMIT_MAX), "capedit.mp3")
        data = whisper(j["dir"] / "capedit.mp3", verbose=True)
    except Exception as e:
        msg = str(e)
        return err("No pude escuchar el clip: " + ("tu clave de OpenAI no es válida." if "401" in msg else msg[:200]), 500)
    lines = [[round(a, 2), round(b, 2), t] for a, b, t in caption_items(data, en - st)]
    return jsonify({"lines": lines})


@app.post("/api/tts")
def api_tts():
    d = request.get_json(silent=True) or {}
    voice = d.get("voice") if d.get("voice") in TTS_VOICES else "nova"
    p = DATA / f"tts_preview_{uuid.uuid4().hex[:6]}.mp3"
    try:
        f = tts_synth(str(d.get("text") or ""), voice, p)
    except Exception as e:
        return err(str(e))
    resp = send_file(f, mimetype="audio/wav" if str(f).endswith(".wav") else "audio/mpeg", max_age=0)
    @resp.call_on_close
    def _rm():
        for x in (p, p.with_suffix(".wav")):
            try:
                x.unlink()
            except Exception:
                pass
    return resp


@app.get("/api/templates")
def api_templates():
    return jsonify(load_templates())


@app.post("/api/templates")
def api_templates_add():
    d = request.get_json(silent=True) or {}
    name = str(d.get("name", "")).strip()[:40]
    if not name:
        return err("Ponle un nombre a la plantilla")
    st = sanitize_settings(d.get("settings") or {})
    st.pop("auto_create", None)
    lst = [t for t in load_templates() if t["name"].lower() != name.lower()]
    lst.append({"id": uuid.uuid4().hex[:8], "name": name, "settings": st, "created": now()})
    save_templates(lst[-30:])
    return jsonify(lst[-30:])


@app.delete("/api/templates/<tid>")
def api_templates_del(tid):
    lst = [t for t in load_templates() if t["id"] != tid]
    save_templates(lst)
    return jsonify(lst)


REFERENCE_PROMPT = """You help a streamer recreate the editing style of a REFERENCE short vertical video (TikTok/Reels clip) for his own clips.
You get some frames of the reference (maybe none) and the streamer's instructions. Work out how it was edited and return ONLY JSON:
{"layout": "fill"|"split"|"circle"|"dual", "titles": true|false, "captions": true|false, "caption_style": "karaoke"|"simple",
 "zoom_peak": true|false, "logo_pos": "tl"|"tr"|"bl"|"br"|"",
 "overlays": [{"type": "text", "text": <a FIXED label that stays on screen, e.g. channel name / handle / watermark / "KICK  Name">,
   "x": <center 0-1>, "y": <center 0-1>, "size": <font size as fraction of video width, 0.03-0.12>, "color": "rrggbb",
   "bg": "none"|"outline"|"card"|"box", "t0": 0, "t1": -1}],
 "notes": <one short Spanish sentence describing the style>}
Rules: the per-clip headline card and the spoken subtitles are NOT overlays (use titles/captions). Only fixed labels or watermarks are overlays.
If the video shows another streamer's name, REPLACE it with the new name the streamer gives you. Never copy someone else's name.
If the streamer wrote instructions, follow them (they win over what you see). Use at most 6 overlays. Text in Spanish unless the video says otherwise."""


def _reference_friendly(msg):
    if "401" in msg or "authentication" in msg.lower():
        return ("La clave de la IA no es válida (error 401). Revísala en Ajustes → Claves de IA; algunas necesitan saldo.")
    return msg[:300]


def _style_from_ai(o):
    st = {}
    if o.get("layout") in ("fill", "split", "circle", "dual"):
        st["layout"] = o["layout"]
    for k in ("titles", "captions", "zoom_peak"):
        if isinstance(o.get(k), bool):
            st[k] = o[k]
    if o.get("caption_style") in ("karaoke", "palabra", "simple"):
        st["caption_style"] = o["caption_style"]
    if o.get("logo_pos") in ("tl", "tr", "bl", "br"):
        st["logo_pos"] = o["logo_pos"]
    ovs = sanitize_overlays([x for x in (o.get("overlays") or []) if isinstance(x, dict) and x.get("type") == "text"])
    return {"settings": st, "overlays": ovs, "notes": str(o.get("notes", ""))[:200]}


def _ai_style(frames, new_name, prompt):
    content = []
    for f in frames:
        content.append(img_block(f))
    txt = f"Nuevo nombre del streamer: {new_name or '(no dado)'}\nInstrucciones del streamer: {prompt or '(ninguna)'}\n"
    txt += "Devuelve el JSON ahora." if frames else "No hay video de referencia: usa solo las instrucciones. Devuelve el JSON ahora."
    content.append({"type": "text", "text": txt})
    raw = call_ai(REFERENCE_PROMPT, content, max_tokens=1500)
    return _style_from_ai(extract_json(raw, "{"))


@app.post("/api/reference")
def api_reference():
    """Edicion con video de referencia: lee su estilo (textos fijos, marca, diseno) y lo adapta al nombre del streamer."""
    if not has_llm():
        return err("Para leer el video de referencia hace falta una clave de IA con visión válida (Ajustes → Claves de IA).")
    name = request.form.get("name", "").strip()[:40]
    prompt = request.form.get("prompt", "").strip()[:600]
    f = request.files.get("file")
    tmp = DATA / f"ref_{uuid.uuid4().hex[:8]}"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        frames = []
        if f and f.filename:
            vp = tmp / ("ref" + (Path(f.filename).suffix.lower() or ".mp4"))
            f.save(vp)
            try:
                dur = probe(vp)["duration"]
            except Exception:
                return err("No pude abrir ese video de referencia.")
            for k, frac in enumerate((0.08, 0.3, 0.55, 0.8)):
                nm = tmp / f"f{k}.jpg"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{dur * frac:.2f}", "-i", str(vp),
                                "-frames:v", "1", "-vf", "scale='min(540,iw)':-2", "-q:v", "5", str(nm)], capture_output=True)
                if nm.exists():
                    frames.append(nm)
        if not frames and not prompt:
            return err("Sube un video de referencia o escribe lo que quieres.")
        try:
            res = _ai_style(frames, name, prompt)
        except Exception as e:
            return err("No pude analizar la referencia: " + _reference_friendly(str(e)), 500)
        return jsonify(res)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@app.post("/api/agent")
def api_agent():
    """Agente IA: escribes lo que quieres ('subtítulos amarillos, mi nombre arriba…') y devuelve ajustes + textos."""
    if not has_llm():
        return err("El Agente IA necesita una clave de IA válida (Ajustes → Claves de IA).")
    d = request.get_json(silent=True) or {}
    prompt = str(d.get("prompt", "")).strip()[:800]
    if not prompt:
        return err("Escribe qué quieres que haga")
    try:
        return jsonify(_ai_style([], str(d.get("name", ""))[:40], prompt))
    except Exception as e:
        return err("No pude: " + _reference_friendly(str(e)), 500)


@app.get("/manifest.json")
def manifest():
    sc = []
    for k, v in list(load_streamers().items())[:4]:     # v4.10: atajos de pantalla (mantén presionado el ícono de la app)
        nm = str(v.get("name") or k)
        sc.append({"name": "Clips de hoy · " + nm, "short_name": nm[:12], "url": "/?today=" + urllib.parse.quote(k),
                   "icons": [{"src": "/static/smclips_icon192.png", "sizes": "192x192", "type": "image/png"}]})
    return jsonify({"name": "SmClips", "short_name": "SmClips", "start_url": "/", "display": "standalone",
                    "background_color": "#061329", "theme_color": "#18c9ff", "shortcuts": sc,
                    "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"}]})


@app.get("/icon.svg")
def icon_svg():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="#18c9ff"/>'
           '<path d="M38 28v44l36-22z" fill="#061329"/></svg>')
    return Response(svg, mimetype="image/svg+xml")


SW_JS = """const CACHE='smclips-offline-v2';
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.add(new Request('/offline.html',{cache:'reload'}))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  if(e.request.mode!=='navigate')return;
  e.respondWith(fetch(e.request).catch(()=>caches.match('/offline.html').then(r=>r||new Response('Servidor apagado',{status:503}))));
});
self.addEventListener('notificationclick',e=>{e.notification.close();const u=(e.notification.data&&e.notification.data.url)||'/';
  e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(l=>{for(const c of l){if('focus' in c){return c.focus().then(w=>{try{if(w&&'navigate' in w)return w.navigate(u)}catch(_){}})}}return clients.openWindow(u)}))});
"""


@app.get("/sw.js")
def sw_js():
    return Response(SW_JS, mimetype="application/javascript", headers={"Cache-Control": "no-cache"})


from werkzeug.exceptions import HTTPException


@app.errorhandler(Exception)
def _on_error(e):
    if isinstance(e, HTTPException):
        return e
    if request.path.startswith("/api/"):
        return jsonify({"error": f"Error interno: {str(e)[:160]}"}), 500
    return Response("Error interno del servidor", 500)


# ---------------------------------------------------------------- publicación, favoritos, avisos de VOD y estadísticas
def _clean_tags(raw):
    if isinstance(raw, str):
        raw = re.split(r"[\s,]+", raw)
    out = []
    for t in raw or []:
        t = re.sub(r"[^\w]", "", str(t).lstrip("#"), flags=re.UNICODE)[:40]
        if t and t.lower() not in [x.lower() for x in out]:
            out.append(t)
    return out[:15]


def _clean_slug(v):
    s = re.sub(r"^https?://(?:www\.)?kick\.com/", "", str(v or "").strip(), flags=re.I).strip("@/ ").split("/")[0]
    return s if SLUG_RE.match(s) else ""


def merged_tags(slug):
    """Hashtags guardados del streamer + su apodo + los globales (sin repetir, máx. 15)."""
    cfg = load_config()
    sets = cfg.get("tag_sets") or {}
    k = str(slug or "").lower()
    nick = re.sub(r"[^\w]", "", (cfg.get("streamer_names") or {}).get(k, ""), flags=re.UNICODE).lower() if k else ""
    out = []
    for t in list(sets.get(k) or []) + ([nick] if nick else []) + list(sets.get("global") or []):
        if t and t.lower() not in [x.lower() for x in out]:
            out.append(t)
    return out[:15]


def _peak_slots():
    out = []
    for s in (load_config().get("peak_slots") or ["12:30", "19:30", "21:00"]):
        m = re.fullmatch(r"\s*([01]?\d|2[0-3]):([0-5]\d)\s*", str(s))
        if m:
            out.append((int(m.group(1)), int(m.group(2))))
    return sorted(set(out)) or [(12, 30), (19, 30), (21, 0)]


def free_slots(n=3):
    """Próximas horas pico libres (sin chocar a menos de 25 min con otra publicación programada)."""
    from datetime import timedelta
    busy = [float(t["when"]) for t in QUEUE if t.get("status") in PENDING and t.get("when")]
    out, base = [], datetime.now()
    for day in range(0, 30):
        for h, mi in _peak_slots():
            dt = (base + timedelta(days=day)).replace(hour=h, minute=mi, second=0, microsecond=0)
            ts = dt.timestamp()
            if ts < now() + 600 or any(abs(ts - b) < 25 * 60 for b in busy):
                continue
            out.append({"ts": ts, "label": dt.strftime("%d/%m %H:%M")})
            busy.append(ts)
            if len(out) >= n:
                return out
    return out


def _norm_txt(s):
    return re.sub(r"\W+", " ", str(s or "").lower()).strip()


def kick_latest_vod(slug):
    """Último VOD público de un canal de Kick (o None)."""
    try:
        from curl_cffi import requests as cr
    except Exception:
        raise RuntimeError('Falta curl-cffi. En Termux: pip install "yt-dlp[default,curl-cffi]"')
    headers = {"Accept": "application/json", "Referer": "https://kick.com/", "User-Agent": "Mozilla/5.0"}
    resp = cr.get(f"https://kick.com/api/v2/channels/{urllib.parse.quote(slug)}/videos", impersonate="chrome", timeout=25, headers=headers)
    if resp.status_code != 200:
        raise RuntimeError(f"Kick respondió HTTP {resp.status_code}")
    data = resp.json()
    videos = data if isinstance(data, list) else (data.get("data") or data.get("videos") or data.get("livestreams") or [])
    if isinstance(videos, dict):
        videos = videos.get("data") or videos.get("videos") or []
    for v in videos if isinstance(videos, list) else []:
        if not isinstance(v, dict):
            continue
        nested = v.get("video") if isinstance(v.get("video"), dict) else {}
        vid = str(nested.get("uuid") or nested.get("id") or v.get("uuid") or v.get("video_uuid") or v.get("id") or "")
        if vid and re.fullmatch(r"[0-9a-fA-F-]{20,40}", vid):
            return {"id": vid, "url": f"https://kick.com/{slug}/videos/{vid}",
                    "title": str(v.get("session_title") or v.get("title") or v.get("livestream_title") or "VOD")[:180],
                    "created_at": str(v.get("created_at") or v.get("published_at") or v.get("start_time") or "")[:50]}
    return None


def vod_watch_check(notify_new=True):
    cfg = load_config()
    names = cfg.get("streamer_names") or {}
    seen, info, out = dict(cfg.get("vod_seen") or {}), dict(cfg.get("vod_info") or {}), []
    for slug in (cfg.get("fav_streamers") or [])[:12]:
        k, nm = slug.lower(), (names.get(slug.lower()) or slug)
        try:
            v = kick_latest_vod(slug)
        except Exception as ex:
            out.append({"slug": slug, "name": nm, "error": str(ex)[:140], "new": False})
            continue
        if not v:
            out.append({"slug": slug, "name": nm, "error": "Sin VODs públicos", "new": False})
            continue
        is_new = bool(seen.get(k)) and seen.get(k) != v["id"]
        seen[k] = v["id"]
        info[k] = {"title": v["title"], "created_at": v["created_at"], "url": v["url"], "ts": now()}
        out.append({"slug": slug, "name": nm, "title": v["title"], "url": v["url"], "new": is_new})
        if is_new and notify_new:
            notify(f"Nuevo VOD de {nm}", v["title"], key=f"vod:{k}", url="/?go=today")
            logx("info", "sistema", f"VOD nuevo de {slug}: {v['title']}")

    def fn(c):
        c["vod_seen"], c["vod_info"], c["vod_last_check"] = seen, info, now()
    cfg_update(fn)
    return out


def vod_watch_loop():
    time.sleep(60)
    while True:
        try:
            cfg = load_config()
            vw = cfg.get("vod_watch") or {}
            if vw.get("on") and cfg.get("fav_streamers"):
                if now() - float(cfg.get("vod_last_check") or 0) >= max(5, int(vw.get("interval_min") or 20)) * 60:
                    vod_watch_check()
        except Exception as ex:
            logx("warn", "sistema", f"Revisión de VODs: {ex}")
        time.sleep(60)


def _prefs_view():
    cfg = load_config()
    return {"favs": cfg.get("fav_streamers") or [], "names": cfg.get("streamer_names") or {},
            "vod_watch": cfg.get("vod_watch") or {"on": False, "interval_min": 20}, "vod_info": cfg.get("vod_info") or {},
            "tag_sets": cfg.get("tag_sets") or {}, "peak_slots": [f"{h:02d}:{m:02d}" for h, m in _peak_slots()]}


@app.get("/api/pub/prefs")
def api_pub_prefs():
    return jsonify(_prefs_view())


@app.post("/api/pub/prefs")
def api_pub_prefs_set():
    d = request.get_json(silent=True) or {}
    bad = []

    def fn(cfg):
        favs = list(cfg.get("fav_streamers") or [])
        if "fav_add" in d:
            s = _clean_slug(d["fav_add"])
            if not s:
                bad.append("Escribe un nombre de Kick válido.")
            elif s.lower() not in [x.lower() for x in favs]:
                if len(favs) >= 12:
                    bad.append("Máximo 12 favoritos.")
                else:
                    favs.append(s)
        if "fav_remove" in d:
            favs = [x for x in favs if x.lower() != str(d["fav_remove"]).lower()]
            for key in ("vod_seen", "vod_info"):
                (cfg.get(key) or {}).pop(str(d["fav_remove"]).lower(), None)
        cfg["fav_streamers"] = favs
        if isinstance(d.get("nick"), dict):
            s = _clean_slug(d["nick"].get("slug"))
            nm = re.sub(r"\s+", " ", str(d["nick"].get("name") or "")).strip()[:40]
            if s:
                names = cfg.setdefault("streamer_names", {})
                if nm:
                    names[s.lower()] = nm
                else:
                    names.pop(s.lower(), None)
        if isinstance(d.get("vod_watch"), dict):
            cfg["vod_watch"] = {"on": bool(d["vod_watch"].get("on")), "interval_min": int(clamp(d["vod_watch"].get("interval_min"), 5, 720, 20))}
        if isinstance(d.get("tags"), dict):
            who = "global" if str(d["tags"].get("who")) == "global" else _clean_slug(d["tags"].get("who")).lower()
            if who:
                sets = cfg.setdefault("tag_sets", {})
                tg = _clean_tags(d["tags"].get("tags"))
                if tg:
                    sets[who] = tg
                else:
                    sets.pop(who, None)
        if "peak_slots" in d:
            raw = d["peak_slots"] if isinstance(d["peak_slots"], list) else re.split(r"[,\s]+", str(d["peak_slots"]))
            good = []
            for s in raw:
                m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", str(s).strip())
                if m:
                    good.append(f"{int(m.group(1)):02d}:{m.group(2)}")
            if good:
                cfg["peak_slots"] = sorted(set(good))
            else:
                cfg.pop("peak_slots", None)
    cfg_update(fn)
    if bad:
        return err(bad[0])
    return jsonify(_prefs_view())


@app.post("/api/pub/vodcheck")
def api_pub_vodcheck():
    if not (load_config().get("fav_streamers")):
        return err("Primero agrega algún favorito.")
    return jsonify({"results": vod_watch_check(notify_new=False)})


@app.get("/api/stats/streamers")
def api_stats_streamers():
    names = load_config().get("streamer_names") or {}

    def key_of(j):
        p = j.get("params") or {}
        return (p.get("streamer_slug") or kick_slug(p.get("url")) or "otros").lower()
    stats, jobkey = {}, {}
    for jid, j in list(JOBS.items()):
        if j.get("trashed"):
            continue
        k = key_of(j)
        jobkey[jid] = k
        s = stats.setdefault(k, {"slug": k, "name": names.get(k) or (k if k != "otros" else "Otros / sin canal"), "jobs": 0, "clips": 0,
                                 "exports": 0, "published": 0, "by_platform": {}, "waiting": 0, "errors": 0})
        s["jobs"] += 1
        s["clips"] += len(j.get("clips") or [])
        s["exports"] += sum(1 for e in (j.get("exports") or []) if e.get("status") == "done")
    for t in list(QUEUE):
        s = stats.get(jobkey.get(t.get("job")))
        if not s:
            continue
        if t.get("status") == "done":
            s["published"] += 1
            s["by_platform"][t.get("platform")] = s["by_platform"].get(t.get("platform"), 0) + 1
        elif t.get("status") in PENDING:
            s["waiting"] += 1
        elif t.get("status") == "error":
            s["errors"] += 1
    return jsonify(sorted(stats.values(), key=lambda x: (-x["published"], -x["exports"])))


# ---------------------------------------------------------------- bateria: despierta el celular SOLO mientras trabaja
WAKE = {"held": False}
LAST_ACTIVE = [time.time()]


def wake_set(on):
    """termux-wake-lock mientras hay trabajo; termux-wake-unlock cuando no (así no gasta batería de más)."""
    if WAKE["held"] == on:
        return
    cmd = shutil.which("termux-wake-lock" if on else "termux-wake-unlock")
    if not cmd:
        return
    try:
        subprocess.run([cmd], timeout=10, capture_output=True)
        WAKE["held"] = on
        logx("debug", "sistema", "Celular " + ("mantenido despierto (wake lock activado)" if on else "libre para dormir (wake lock soltado)"))
    except Exception:
        pass


def server_busy():
    """Qué está haciendo el servidor ahora (texto) o '' si está libre."""
    with JOBS_LOCK:
        for j in JOBS.values():
            if j.get("status") in ("running", "queued"):
                return "analizando un VOD"
            for e in j.get("exports", []):
                if e.get("status") in ("queued", "running"):
                    return "exportando clips"
    for t in QUEUE:
        if t.get("status") == "running" or (t.get("status") == "pending" and not t.get("native")
                                            and (not t.get("when") or t["when"] <= now() + 120)):
            return "publicando"
    return ""


def scheduled_pending():
    """Hay publicaciones programadas (de TikTok, que salen desde este celular) que todavía no han salido."""
    return any(t.get("status") == "pending" and not t.get("native") and t.get("when") and t["when"] > now() - 60 for t in QUEUE)


def power_loop():
    while True:
        time.sleep(15)
        try:
            busy = server_busy()
            wake_set(bool(busy) or scheduled_pending())
            mins = float(load_config().get("idle_off_min", 30) or 0)
            if mins > 0 and not IS_WIN and not os.environ.get("SMCLIPS_SERVIDOR") and not busy and not scheduled_pending() and time.time() - LAST_ACTIVE[0] > mins * 60:
                print(f"SmClips se apaga solo: {int(mins)} min sin usarse (para ahorrar batería).", flush=True)
                wake_set(False)
                os._exit(0)
        except Exception:
            pass


@app.before_request
def _touch_activity():
    """Marca que alguien usa la app. Los avisos de la APK y los 'ping' no cuentan; las consultas automáticas solo cuentan si la pantalla está visible."""
    if request.headers.get("X-Lico-App"):
        return
    p = request.path
    if p in ("/ping", "/api/notifications", "/sw.js", "/offline.html", "/manifest.json", "/icon.svg"):
        return
    if request.method == "GET" and p.startswith("/api/") and request.headers.get("X-Vis") != "1":
        return
    LAST_ACTIVE[0] = time.time()


@app.post("/api/server/stop")
def api_server_stop():
    if os.environ.get("SMCLIPS_SERVIDOR"):
        return err("Está en modo servidor: se queda encendido y no se apaga desde la app. Para apagarlo usa «smclipsm stop» en Termux.")
    busy = server_busy()
    if busy:
        return err(f"No lo apago: ahora mismo está {busy}.")
    if scheduled_pending():
        return err("Tienes publicaciones programadas pendientes: si apago el servidor no saldrían.")

    logx("info", "sistema", "Servidor apagado a petición del usuario")

    def bye():
        time.sleep(0.7)
        wake_set(False)
        os._exit(0)
    threading.Thread(target=bye, daemon=True).start()
    return jsonify({"ok": True})


def setup_run_command():
    """Deja a Termux aceptar órdenes de la app del celular (para el botón «Encender servidor» sin abrir Termux)."""
    d = Path.home() / ".termux"
    d.mkdir(exist_ok=True)
    f = d / "termux.properties"
    txt = f.read_text(encoding="utf-8") if f.exists() else ""
    if re.search(r"^\s*allow-external-apps\s*=\s*true", txt, re.M):
        msg = "Ya estaba activado."
    else:
        txt = re.sub(r"^\s*#?\s*allow-external-apps\s*=.*\n?", "", txt, flags=re.M)
        f.write_text(txt.rstrip("\n") + ("\n" if txt.strip() else "") + "allow-external-apps = true\n", encoding="utf-8")
        msg = "Activado."
    if shutil.which("termux-reload-settings"):
        subprocess.run(["termux-reload-settings"], capture_output=True)
    return msg + " Ahora, en los ajustes de Android de la app del celular, permite «Ejecutar comandos en Termux» (ver APK_encender_servidor.md)."


# ---- pantalla "servidor apagado" + botón para encenderlo
def start_command():
    """Comando que deja el servidor corriendo en segundo plano dentro de Termux."""
    env = f"PORT={PORT} " if os.environ.get("PORT") else ""
    return f'cd "{BASE}" && ({env}nohup python clip.py >> "{DATA}/server.log" 2>&1 &)'


AS_BEGIN = "# >>> smclips autostart >>>"
AS_END = "# <<< smclips autostart <<<"


def _bashrc():
    return Path.home() / ".bashrc"


def _boot_script():
    return Path.home() / ".termux" / "boot" / "smclips.sh"


def autostart_snippet():
    return (f"{AS_BEGIN}\n"
            f"if ! python -c \"import urllib.request as u;u.urlopen('http://127.0.0.1:{PORT}/ping',timeout=1)\" >/dev/null 2>&1; then\n"
            f"  {start_command()}\n"
            f"fi\n{AS_END}\n")


def _strip_block(text):
    a, b = text.find(AS_BEGIN), text.find(AS_END)
    if a == -1 or b == -1 or b < a:
        return text
    before, after = text[:a], text[b + len(AS_END):]
    return before.rstrip("\n") + ("\n" if before.strip() else "") + after.lstrip("\n")


def autostart_installed():
    try:
        return AS_BEGIN in _bashrc().read_text(encoding="utf-8")
    except Exception:
        return False


def install_autostart():
    """Al abrir Termux, si el servidor no responde, lo arranca solo (no necesita permisos extra de Termux)."""
    rc = _bashrc()
    try:
        old = rc.read_text(encoding="utf-8")
    except FileNotFoundError:
        old = ""
    base = _strip_block(old)
    rc.write_text((base.rstrip("\n") + "\n\n" if base.strip() else "") + autostart_snippet(), encoding="utf-8")
    extra = ""
    boot = _boot_script()
    if boot.parent.is_dir():   # solo si tienes la app Termux:Boot instalada
        boot.write_text("#!/data/data/com.termux/files/usr/bin/sh\n" + start_command() + "\n", encoding="utf-8")
        os.chmod(boot, 0o755)
        extra = " También lo dejé en Termux:Boot, así arranca cuando prendes el celular."
    return "Listo: ahora el servidor arranca solo cuando abres Termux." + extra


def remove_autostart():
    rc = _bashrc()
    try:
        rc.write_text(_strip_block(rc.read_text(encoding="utf-8")), encoding="utf-8")
    except FileNotFoundError:
        pass
    boot = _boot_script()
    try:
        if boot.is_file() and "clip.py" in boot.read_text(encoding="utf-8"):
            boot.unlink()
    except Exception:
        pass
    return "Encendido automático quitado."


def port_in_use(host, port):
    s_ = socket.socket()
    s_.settimeout(0.5)
    try:
        return s_.connect_ex(("127.0.0.1" if host in ("0.0.0.0", "") else host, port)) == 0
    finally:
        s_.close()


OFFLINE_HTML = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#061329"><title>SmClips · servidor apagado</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#061329;color:#e8f1ff;font:16px/1.45 system-ui,sans-serif;padding:20px}
.box{max-width:420px;width:100%;text-align:center}.ic{font-size:54px}h1{font-size:22px;margin:8px 0 6px}p{color:#9db4d6;margin:6px 0}
button{font:inherit;border:0;border-radius:14px;padding:14px 18px;width:100%;margin-top:14px;cursor:pointer;background:#18c9ff;color:#061329;font-weight:700;font-size:17px}
button.sec{background:#12284a;color:#e8f1ff;font-weight:600;font-size:15px;padding:11px}
#st{min-height:22px;margin-top:12px;font-size:14px;color:#ffd37a}
details{margin-top:16px;text-align:left;background:#0b1f3d;border-radius:12px;padding:10px 12px}summary{cursor:pointer;color:#9db4d6}
textarea{width:100%;height:92px;margin-top:8px;background:#061329;color:#cfe8ff;border:1px solid #1d3a66;border-radius:8px;padding:8px;font:12px monospace}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#ffb020;margin-right:6px;animation:b 1.2s infinite}@keyframes b{50%{opacity:.25}}

/* Mobile editor: barra de herramientas anclada al borde inferior */
@media(max-width:900px){
 .modal.editfs>div{padding-bottom:0!important;}
 .modal.editfs .big{display:flex!important;flex-direction:column!important;gap:0!important;}
 .modal.editfs .big>div:first-child{flex:1 1 auto!important;min-height:0!important;}
 .modal.editfs .big>div:last-child{position:relative!important;display:flex!important;flex-direction:column!important;flex:0 0 auto!important;max-height:36dvh!important;overflow:hidden!important;padding:0 0 env(safe-area-inset-bottom)!important;background:#0b0e15!important;border:1px solid #252a35!important;border-radius:14px 14px 0 0!important;}
 .modal.editfs #e_pane{order:1!important;flex:1 1 auto!important;min-height:0!important;max-height:17dvh!important;overflow:auto!important;padding:7px 8px!important;}
 .modal.editfs #e_tabs{order:2!important;position:relative!important;top:auto!important;bottom:auto!important;left:auto!important;right:auto!important;z-index:90!important;display:flex!important;flex:0 0 auto!important;flex-wrap:nowrap!important;overflow-x:auto!important;gap:3px!important;margin:0!important;padding:8px 3px calc(8px + env(safe-area-inset-bottom))!important;border:0!important;border-top:1px solid #252a35!important;border-radius:0!important;background:#090b10!important;box-shadow:0 -8px 24px #0006!important;}
 .modal.editfs #e_tabs button{flex:0 0 62px!important;min-width:58px!important;}
 .modal.editfs .big>div:last-child>.g2,.modal.editfs .big>div:last-child>#e_tpl,.modal.editfs .big>div:last-child>.row{display:none!important;}
 .modal.editfs #e_stage{cursor:pointer!important;touch-action:manipulation!important;}
}

/* v3.7.1 — FIX REAL DE DESLIZAMIENTO EN MÓVIL
   El escenario no captura gestos de página; el panel de herramientas es el área desplazable. */
@media(max-width:900px){
 .modal.editfs{overflow:hidden!important;touch-action:pan-y!important}
 .modal.editfs>div{overflow:hidden!important;min-height:0!important;touch-action:pan-y!important}
 .modal.editfs .big{overflow:hidden!important;min-height:0!important;touch-action:pan-y!important}
 .modal.editfs .big>div:first-child{pointer-events:none!important;touch-action:pan-y!important}
 .modal.editfs #e_stage{pointer-events:none!important;touch-action:pan-y!important}
 .modal.editfs #e_stage video,.modal.editfs #e_stage img:not(.ov){pointer-events:none!important;touch-action:pan-y!important}
 .modal.editfs #e_stage .ov{pointer-events:auto!important;touch-action:none!important}
 .modal.editfs #e_stage .ov *{pointer-events:none!important}
 .modal.editfs .big>div:last-child{pointer-events:auto!important;touch-action:pan-y!important;overflow:hidden!important}
 .modal.editfs #e_pane{display:block!important;flex:1 1 auto!important;min-height:0!important;max-height:none!important;height:auto!important;overflow-y:scroll!important;overflow-x:hidden!important;touch-action:pan-y!important;overscroll-behavior-y:contain!important;-webkit-overflow-scrolling:touch!important;pointer-events:auto!important;}
 .modal.editfs #e_tabs{flex-shrink:0!important;touch-action:pan-x!important;}
 .modal.editfs #e_pane *{touch-action:pan-y pinch-zoom;}
 .modal.editfs #e_pane input,.modal.editfs #e_pane select,.modal.editfs #e_pane textarea,.modal.editfs #e_pane button{touch-action:manipulation!important}
}
</style></head><body><div class="box">
<div class="ic">🔌</div><h1>El servidor está apagado</h1>
<p>SmClips necesita su servidor encendido en Termux para funcionar.</p>
<button id="go">⚡ Encender servidor</button>
<div id="st"></div>
<p style="font-size:13px"><span class="dot"></span>Esta pantalla se reconecta sola cuando el servidor vuelva.</p>
<details id="help"><summary>Encenderlo a mano</summary>
<p style="font-size:13px">Abre Termux y pega este comando (mantén pulsado → Pegar):</p>
<textarea id="cmd" readonly>__CMD_HTML__</textarea>
<button class="sec" id="cp">Copiar comando</button>

</details></div>
<script>
const CMD=__CMD_JS__;const $=s=>document.querySelector(s);
async function copyCmd(){try{await navigator.clipboard.writeText(CMD);return true}catch(e){const t=$("#cmd");t.focus();t.select();try{return document.execCommand("copy")}catch(_){return false}}}
$("#go").onclick=async()=>{
  if(window.LicoBridge&&LicoBridge.startServer){LicoBridge.startServer();$("#st").textContent="Encendiendo el servidor… en unos segundos entra solo.";return}
  const ok=await copyCmd();
  $("#st").textContent=ok?"Comando copiado. Abriendo Termux…":"Abriendo Termux…";
  location.href="intent:#Intent;action=android.intent.action.MAIN;category=android.intent.category.LAUNCHER;package=com.termux;end";
  setTimeout(()=>{if(!document.hidden){$("#help").open=true;$("#st").innerHTML="No pude abrir Termux desde aquí. Ábrelo tú: si activaste el encendido automático arranca solo; si no, pega el comando que ya copié."}},1600);
};
$("#cp").onclick=async()=>{$("#st").textContent=(await copyCmd())?"Comando copiado":"Selecciona el texto y cópialo a mano"};
async function check(){try{const r=await fetch("/ping",{cache:"no-store"});if(r.ok)location.replace(location.pathname==="/offline.html"?"/":location.href)}catch(e){}}
setInterval(check,2500);check();
</script></body></html>
"""


@app.get("/offline.html")
def offline_page():
    cmd = start_command()
    page = (OFFLINE_HTML.replace("__CMD_JS__", json.dumps(cmd).replace("</", "<\\/")).replace("__CMD_HTML__", _html.escape(cmd)))
    return Response(page, mimetype="text/html", headers={"Cache-Control": "no-store"})


@app.post("/api/autostart")
def api_autostart():
    d = request.get_json(silent=True) or {}
    try:
        msg = install_autostart() if d.get("on") else remove_autostart()
    except Exception as e:
        return err("No pude modificar ~/.bashrc: " + str(e)[:150], 500)
    return jsonify({"installed": autostart_installed(), "message": msg})


# ---- avisos
@app.get("/api/notifications")
def api_notifications():
    try:
        since = float(request.args.get("since", 0) or 0)
    except ValueError:
        since = 0.0
    if request.headers.get("X-Lico-App"):
        APP_POLL[0] = now()
    return jsonify({"items": [n for n in list(NOTIFS) if n["ts"] > since], "now": now()})


@app.post("/api/notify/test")
def api_notify_test():
    native = notify("SmClips", "Así te aviso cuando terminen tus clips 🎬", key="smclips-test", force=True)
    has_termux = bool(shutil.which("termux-notification"))
    if native and has_termux:
        msg = "Listo: aviso enviado (Termux:API y/o app del celular)."
    elif native:
        msg = "Listo: en unos segundos te llega el aviso de la app del celular."
    elif has_termux:
        msg = "Se intentó termux-notification. Si no viste el aviso, revisa permisos de Termux:API."
    else:
        msg = ("Abre la app del celular (la APK) una vez y acepta notificaciones, o instala Termux:API "
               "(pkg install termux-api) y concede el permiso. En el navegador solo avisa con la página abierta.")
    return jsonify({"native": native, "message": msg, "app_notify": native, "termux_api": has_termux})


def home_extra():
    """v4.5: datos del panel principal (estado del teléfono, cola, meta semanal, seguir donde quedé, streamers)."""
    cfg = load_config()
    free = MAN.disk_free(DATA)
    batt = MAN.battery()
    mode = str(cfg.get("power_mode") or "auto")
    run = [e for j in JOBS.values() for e in j["exports"] if e["status"] in ("running", "queued")]
    etas = [x for x in (export_eta(e) for e in run) if x]
    times = [e.get("created") for j in JOBS.values() for e in j["exports"] if e["status"] == "done"]
    last = max(JOBS.values(), key=lambda j: j.get("created", 0), default=None)
    day0 = now() - (time.localtime().tm_hour * 3600 + time.localtime().tm_min * 60 + time.localtime().tm_sec)
    today = [c for j in JOBS.values() if j.get("created", 0) >= day0 for c in j.get("clips", [])]
    return {
        "free_gb": round(free / 1e9, 1) if free is not None else None,
        "battery": batt, "power": {"setting": mode, "effective": MAN.power_mode(mode, batt)},
        "queue": {"running": len(run), "eta": sum(etas) if etas else None},
        "week": MAN.week_progress(times, cfg.get("weekly_goal") or 0),
        "resume": ({"id": last["id"], "label": last.get("label") or "Stream", "status": last["status"], "progress": last.get("progress", 0),
                    "stage": last.get("stage", ""), "clips": len(last.get("clips", []))} if last else None),
        "today": {"found": len(today), "good": sum(1 for c in today if (c.get("intensity") or 0) >= 7.5),
                  "noisy": sum(1 for c in today if c.get("noise") or c.get("empty"))},
        "streamers": _streamers_home(),
    }


@app.route("/api/power", methods=["GET", "POST"])
def api_power():
    """29: modo batería. POST {mode: auto|fast|saver}."""
    if request.method == "POST":
        m = str((request.get_json(silent=True) or {}).get("mode") or "auto")
        if m not in ("auto", "fast", "saver"):
            return err("Modo no válido")
        cfg_update(lambda c: c.__setitem__("power_mode", m))
    cfg = load_config()
    batt = MAN.battery() if MAN else None
    mode = str(cfg.get("power_mode") or "auto")
    return jsonify({"mode": mode, "effective": MAN.power_mode(mode, batt) if MAN else "fast", "battery": batt})


@app.post("/api/goal")
def api_goal():
    g = int(clamp((request.get_json(silent=True) or {}).get("goal"), 0, 500, 0))
    cfg_update(lambda c: c.__setitem__("weekly_goal", g))
    return jsonify({"ok": True, "goal": g})


@app.get("/api/zip/<jid>")
def api_zip(jid):
    """14: todos los clips listos (o ?ns=1,2,3) en un zip."""
    j = get_job(jid)
    want = {int(x) for x in re.findall(r"\d+", request.args.get("ns", ""))}
    files = []
    for e in j["exports"]:
        if e["status"] == "done" and e.get("file") and (not want or e["n"] in want):
            nm = re.sub(r"[^A-Za-z0-9_-]+", "_", e.get("title") or f"clip{e['n']}")[:40] or f"clip{e['n']}"
            files.append((export_path(j, e), f"{e['n'] + 1:02d}_{nm}.mp4"))
    if not files:
        return err("No hay clips listos para el zip", 404)
    out = j["dir"] / "lote.zip"
    MAN.zip_exports(files, out)
    return send_file(out, mimetype="application/zip", as_attachment=True, download_name=f"smclips_{jid[:6]}.zip")


@app.post("/api/retry_hd/<jid>")
def api_retry_hd(jid):
    """4: rehace en HD solo los clips cuyo origen era de baja calidad (<720p)."""
    j = get_job(jid)
    bad = MAN.needs_hd(j["exports"])
    items = []
    for n in bad:
        e = next(x for x in j["exports"] if x["n"] == n)
        c = clip_by_i(j, e.get("i"))
        if c:
            items.append({"i": c["i"], "start": c["start"], "end": c["end"], "title": c.get("title", ""), "layout": c.get("layout") or "",
                          **{k: c[k] for k in ("cx", "cy", "zoom", "overlays", "look", "title_scale", "title_y", "fl", "lbg", "dyn_zoom", "cut_silence", "captions", "cap_style", "loop_fade", "follow_face", "hook_first", "sfx_auto", "progress_bar") if k in c}})
    if not items:
        return jsonify({"ok": True, "redo": 0})
    for n in bad:
        e = next(x for x in j["exports"] if x["n"] == n)
        if e.get("file"):
            try:
                export_path(j, e).unlink()
            except Exception:
                pass
        j["exports"].remove(e)
    ns = start_export(j, items, j.get("settings") or {}, "bulk")
    return jsonify({"ok": True, "redo": len(ns)})


@app.get("/api/summary/<jid>")
def api_summary(jid):
    return jsonify(MAN.stream_summary(get_job(jid)))


@app.get("/api/caption/<jid>/<int:i>")
def api_caption(jid, i):
    """25: descripción y hashtags según la red (?platform=tiktok|reels|shorts|facebook)."""
    j = get_job(jid)
    c = clip_by_i(j, i)
    if not c:
        return err("Clip no encontrado", 404)
    p = j.get("params") or {}
    slug = str(p.get("streamer_slug") or "")
    _k, st = match_streamer(slug, p.get("streamer_name") or "")
    base = (st or {}).get("hashtags") or []
    base = base if isinstance(base, list) else str(base).split()
    return jsonify(MAN.platform_text(c, request.args.get("platform", "tiktok"), slug, base))


@app.get("/api/profanity/<jid>/<int:i>")
def api_profanity(jid, i):
    """55: groserías encontradas en el clip antes de exportar (se silencian con «tapar groserías»)."""
    c = clip_by_i(get_job(jid), i)
    if not c:
        return err("Clip no encontrado", 404)
    ws = MAN.profanity_review(c.get("transcript"), is_profane)
    return jsonify({"words": ws, "count": len(ws), "safe": not ws})


@app.get("/api/covers/<jid>/<int:n>")
def api_covers(jid, n):
    """54: 3 portadas sugeridas (aproximado: nitidez + piel + contraste) sacadas del clip ya exportado."""
    j, e = find_export(jid, n)
    if not e.get("file"):
        return err("El clip aún no está listo", 409)
    src = export_path(j, e)
    dur = float(e.get("dur") or probe(src)["duration"])
    frames = []
    for k in range(12):
        name = f"cover_{n}_{k}.jpg"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{dur * (k + 0.5) / 12:.2f}", "-i", str(src), "-frames:v", "1",
                            "-vf", "scale=540:-2", "-q:v", "4", str(j["dir"] / name)], capture_output=True)
        if r.returncode == 0:
            frames.append(j["dir"] / name)
    best = MAN.pick_covers(frames, 3)
    return jsonify({"covers": [f"/api/file/{jid}/{Path(p).name}" for p in best], "approx": True})


@app.get("/api/tail/<jid>/<int:i>")
def api_tail(jid, i):
    """53: si el clip termina con varios segundos vacíos, sugiere el nuevo final (un toque lo aplica con /api/clip_snap)."""
    j = get_job(jid)
    c = clip_by_i(j, i)
    if not c:
        return err("Clip no encontrado", 404)
    dur = c["end"] - c["start"]
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostdin", "-ss", f"{c['start']:.2f}", "-t", f"{dur:.2f}", "-i", str(j["dir"] / j["low"]),
                        "-vn", "-af", "silencedetect=noise=-32dB:d=0.8", "-f", "null", "-"], capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    sil = [(a, (en[k] if k < len(en) else dur)) for k, a in enumerate(st)]
    sug = MAN.tail_suggestion(sil, dur)
    return jsonify({"suggest": sug, "new_end": round(c["start"] + sug, 1) if sug else None, "dur": round(dur, 1)})


def layouts_selftest(resolution=360):
    """30: prueba cada layout con un video de juguete y dice cuáles renderizan. No usa tus clips."""
    d = DATA / "selftest"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=5", "-f", "lavfi", "-i", "sine=f=440:d=5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(d / "src.mp4")], check=True)
    meta = probe(d / "src.mp4")
    job = {"id": "selftest00000", "dir": d, "meta": meta, "has_audio": True, "params": {"url": "", "file_name": "src.mp4"}, "orig": "src.mp4",
           "orig_info": meta, "low": "src.mp4", "base_offset": 0, "clips": [], "log": JobLog("selftest"), "cancel": False, "proc": None,
           "exports": [], "next_export": 0, "settings": {}}
    res = []
    for k, lay in enumerate(LAYOUTS):
        t0 = time.time()
        sub = {"dir": d, "n": k, "i": None, "status": "running", "progress": 0, "stage": "", "log": JobLog("s"), "file": None, "error": None,
               "cancel": False, "proc": None, "title": "", "layout": lay, "created": 0, "dur": 0, "lane": "edit"}
        try:
            s = sanitize_settings({"layout": lay, "titles": True, "resolution": resolution})
            out = render_clip(job, sub, {"n": k, "start": 0.5, "end": 4.5, "layout": lay, "title": "Prueba de layout"}, s, {"x": 0.7, "y": 0.6, "w": 0.25, "h": 0.35})
            inf = probe(d / out)
            res.append({"layout": lay, "ok": inf["height"] > inf["width"] or lay == "horizontal", "size": f"{inf['width']}x{inf['height']}", "sec": round(time.time() - t0, 1)})
        except Exception as e:
            res.append({"layout": lay, "ok": False, "error": str(e)[:120], "sec": round(time.time() - t0, 1)})
    shutil.rmtree(d, ignore_errors=True)
    return res


@app.get("/api/selftest")
def api_selftest():
    r = layouts_selftest()
    return jsonify({"ok": all(x["ok"] for x in r), "layouts": r})


# ---- v4.10: estado de streamers (foto real de Kick, en directo, color), racha y datos de la fila de inicio
_ST_STATE = {}
_ST_THREAD = {"on": False}


def _streamer_of(j):
    p = j.get("params") or {}
    return str(p.get("streamer_slug") or p.get("streamer") or kick_slug(p.get("url")) or "").strip().strip("@").lower()


def _avatar_dir():
    d = Path(DATA) / "avatars"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _avatar_file(slug):
    return _avatar_dir() / (re.sub(r"[^a-z0-9_.-]", "_", str(slug).lower()) + ".jpg")


def _fetch_avatar(slug, url):
    p = _avatar_file(slug)
    try:
        from curl_cffi import requests as cr
        r = cr.get(url, impersonate="chrome", timeout=15, headers={"Referer": "https://kick.com/"})
        if r.status_code == 200 and r.content:
            p.write_bytes(r.content)
    except Exception:
        pass
    return p if p.is_file() else None


def _color_hex(path):
    try:
        col = LOOK.dominant_color(str(path)) if LOOK else None
        if isinstance(col, (tuple, list)) and len(col) >= 3:
            return "#%02x%02x%02x" % tuple(int(x) for x in col[:3])
        if isinstance(col, str) and re.fullmatch(r"#?[0-9a-fA-F]{6}", col):
            return "#" + col.lstrip("#")
    except Exception:
        pass
    return ""


def _st_refresh():
    for slug in list(load_streamers().keys()):
        try:
            info = kick_channel_info(slug, ttl=100)
            s = _ST_STATE.setdefault(slug, {})
            s["live"] = bool(info.get("live"))
            av = info.get("avatar") or ""
            if av and (av != s.get("src") or not s.get("file")):
                f = _fetch_avatar(slug, av)
                if f:
                    s.update(src=av, file=f.name, color=_color_hex(f))
        except Exception:
            pass


def _st_loop():
    while True:
        try:
            _st_refresh()
        except Exception:
            pass
        time.sleep(120)


@app.get("/api/streamers_status")
def api_streamers_status():
    if not _ST_THREAD["on"]:
        _ST_THREAD["on"] = True
        threading.Thread(target=_st_loop, daemon=True).start()
    return jsonify({k: {"live": v.get("live", False), "avatar": ("/api/avatar/" + k) if v.get("file") else "", "color": v.get("color", "")}
                    for k, v in list(_ST_STATE.items())})


@app.get("/api/avatar/<slug>")
def api_avatar(slug):
    p = _avatar_file(slug)
    if not p.is_file():
        abort(404)
    return send_file(p, mimetype="image/jpeg", max_age=3600)


@app.post("/api/streamers/quick")
def api_streamers_quick():
    d0 = request.get_json(silent=True) or {}
    slug = re.sub(r"^https?://(?:www\.)?kick\.com/", "", str(d0.get("slug") or "").strip().strip("@"), flags=re.I).split("/")[0]
    if not SLUG_RE.match(slug):
        return err("Escribe el nombre de Kick (solo letras, números, _ . -).")
    key = slug.lower()
    d = load_streamers()
    if key not in d:
        info = kick_channel_info(slug)
        d[key] = {"slug": slug, "name": str(info.get("name") or slug)[:50], "logo": "", "logo_x": 0.86, "logo_y": 0.9,
                  "logo_size": 0.16, "show_url": False, "url_text": f"kick.com/{slug}"}
        save_streamers(d)
    return jsonify(streamer_view(d[key]))


def _streamers_home():
    day0 = now() - (time.localtime().tm_hour * 3600 + time.localtime().tm_min * 60 + time.localtime().tm_sec)
    stats = {}
    for j in JOBS.values():
        k = _streamer_of(j)
        if not k:
            continue
        s = stats.setdefault(k, {"days": set(), "uses": 0, "last": 0, "dur": 0, "found": 0, "good": 0})
        s["uses"] += 1
        cr = j.get("created", 0)
        s["days"].add(time.strftime("%Y-%m-%d", time.localtime(cr)))
        if cr > s["last"]:
            s["last"] = cr
            s["dur"] = int(((j.get("meta") or {}).get("duration")) or 0)
        if cr >= day0:
            for cl in j.get("clips", []):
                s["found"] += 1
                if (cl.get("intensity") or 0) >= 7.5:
                    s["good"] += 1
    out = []
    for k, v in load_streamers().items():
        st = stats.get(k.lower(), {})
        days, d, streak = st.get("days", set()), time.time(), 0
        if time.strftime("%Y-%m-%d", time.localtime(d)) not in days:
            d -= 86400
        while time.strftime("%Y-%m-%d", time.localtime(d)) in days:
            streak += 1
            d -= 86400
        out.append({"slug": k, "name": v.get("name") or k,
                    "logo": ("/assets/" + v["logo"]) if v.get("logo") and asset_path(v["logo"]) else "",
                    "found": st.get("found", 0), "good": st.get("good", 0), "streak": streak,
                    "last": st.get("last", 0), "dur": st.get("dur", 0), "uses": st.get("uses", 0)})
    out.sort(key=lambda x: (-x["last"], -x["uses"]))   # los que usas más reciente primero
    return out[:24]


# ---- v4.11: revisión con deslizamiento, aprende de ti, insights del inicio y portada elegible
PREFS_FILE = Path(DATA) / "prefs.json"
_PREFS_LOCK = threading.Lock()
_EXPORT_KEYS = ("i", "start", "end", "title", "layout", "cx", "cy", "zoom", "title_on", "title_y", "logo_x", "logo_y", "title_style", "title_hl",
                "title_scale", "mc_opts", "title_red", "cam", "game", "overlays", "bg", "cap_lines", "filter", "transition", "tags", "mods",
                "look", "no_streamer_logos", "fl", "lbg", "dyn_zoom", "cut_silence", "captions", "cap_style", "loop_fade", "follow_face", "hook_first", "sfx_auto", "progress_bar")


def _prefs():
    try:
        p = json.loads(PREFS_FILE.read_text("utf-8"))
    except Exception:
        p = {}
    for k in ("cat", "streamer", "bucket"):
        if not isinstance(p.get(k), dict):
            p[k] = {}
    p["n"] = int(p.get("n") or 0)
    return p


def _bucket_of(c):
    d = float(c.get("end") or 0) - float(c.get("start") or 0)
    try:
        return str(RES.dur_bucket(d)) if RES else ("corto" if d < 60 else "medio" if d < 150 else "largo")
    except Exception:
        return "medio"


def _aff(c, slug, pf):
    ps = []
    for k, v in (("cat", str(c.get("cat") or "otro")), ("streamer", slug or "-"), ("bucket", _bucket_of(c))):
        ok, no = (pf.get(k, {}).get(v) or [0, 0])
        ps.append((ok + 1.0) / (ok + no + 2.0))
    return sum(ps) / len(ps)


def _review_items(discarded=False):
    pf = _prefs()
    out = []
    sn = {k: str(v.get("name") or k) for k, v in load_streamers().items()}
    t_min = now() - 14 * 86400
    want = ("discarded",) if discarded else ("detected", "review")
    for j in list(JOBS.values()):
        if j.get("trashed") or not j.get("low") or not j.get("clips") or j.get("created", 0) < t_min:
            continue
        slug = _streamer_of(j)
        for c in j["clips"]:
            st = default_pipeline_status(c, j)
            if st not in want:
                continue
            base = float(c.get("intensity") or 0) * 10
            a = _aff(c, slug, pf)
            tag = ""
            if pf["n"] >= 8:
                tag = "Te suele gustar" if a >= 0.62 else ("Sueles descartarlos" if a <= 0.38 else "")
            out.append({"job": j["id"], "i": c["i"], "title": c.get("title") or "", "start": float(c.get("start") or 0), "end": float(c.get("end") or 0),
                        "score": int(round(base)), "cat": c.get("cat") or "otro", "why": str(c.get("why") or "")[:160], "streamer": slug,
                        "name": sn.get(slug, slug), "state": st, "tag": tag,
                        "thumb": "/api/pc/v64/thumb/%s/%s" % (j["id"], c["i"]),
                        "rank": base * (0.6 + 0.8 * a) if pf["n"] >= 8 else base})
    out.sort(key=lambda x: -x["rank"])
    return out[:120], pf


@app.get("/api/review_queue")
def api_review_queue():
    items, pf = _review_items(request.args.get("discarded") == "1")
    if request.args.get("count") == "1":
        return jsonify({"pending": len(items)})
    return jsonify({"items": items, "pending": len(items), "learn_n": pf["n"]})


@app.post("/api/swipe")
def api_swipe():
    d = request.get_json(silent=True) or {}
    j = get_job(str(d.get("job") or ""))
    try:
        c = clip_by_i(j, int(d.get("i")))
    except Exception:
        c = None
    if not c:
        return err("Ese clip ya no existe.", 404)
    act = d.get("action")
    if act not in ("approve", "discard", "undo", "restore"):
        return err("Acción no válida.")
    slug = _streamer_of(j)
    keys = (("cat", str(c.get("cat") or "otro")), ("streamer", slug or "-"), ("bucket", _bucket_of(c)))
    with _PREFS_LOCK:
        pf = _prefs()

        def bump(idx, delta):
            for k, v in keys:
                cur = pf[k].setdefault(v, [0, 0])
                cur[idx] = max(0, cur[idx] + delta)
            pf["n"] = max(0, pf["n"] + delta)
        if act == "approve":
            c["pipeline"] = "approved"
            bump(0, 1)
        elif act == "discard":
            c["pipeline"] = "discarded"
            bump(1, 1)
            try:
                discard_clip_files(j, c["i"])
            except Exception:
                pass
        elif act == "undo":
            prev = d.get("prev")
            c["pipeline"] = prev if prev in PIPELINE_STATES else "detected"
            bump(0 if d.get("was") == "approve" else 1, -1)
        else:
            c["pipeline"] = "review"
            bump(1, -1)
        try:
            PREFS_FILE.write_text(json.dumps(pf, ensure_ascii=False), "utf-8")
        except Exception:
            pass
    save_job(j)
    return jsonify({"ok": True, "pipeline": c["pipeline"]})


@app.post("/api/render_approved")
def api_render_approved():
    started = njobs = 0
    for j in list(JOBS.values()):
        if j.get("trashed") or not j.get("low"):
            continue
        items = []
        for c in j.get("clips", []):
            if default_pipeline_status(c, j) != "approved":
                continue
            if any(e.get("i") == c["i"] and e.get("status") in ("queued", "running", "done") for e in j.get("exports", [])):
                continue
            it = {k: c.get(k) for k in _EXPORT_KEYS}
            it["layout"] = it["layout"] or ""
            items.append(it)
        if items:
            items = items[:20]
            start_export(j, items, dict(j.get("settings") or {}), "bulk")
            save_job(j)
            started += len(items)
            njobs += 1
    freed = 0
    for j in list(JOBS.values()):          # v4.15: de paso se borra todo lo que quedó de los descartados
        try:
            for c in j.get("clips", []):
                if default_pipeline_status(c, j) == "discarded":
                    freed += discard_clip_files(j, c["i"])
            save_job(j)
        except Exception:
            pass
    return jsonify({"started": started, "jobs": njobs, "freed_mb": round(freed / 1048576, 1)})


@app.get("/api/insights")
def api_insights():
    pf = _prefs()
    jobs = [j for j in JOBS.values() if not j.get("trashed")]
    t_week, t_month = now() - 7 * 86400, now() - 30 * 86400
    best, week_n, per, thumbs = None, 0, {}, []
    for j in jobs:
        cr = j.get("created", 0)
        slug = _streamer_of(j)
        for c in j.get("clips", []):
            sc = float(c.get("intensity") or 0) * 10
            th = "/api/pc/v64/thumb/%s/%s" % (j["id"], c["i"])
            if cr >= t_month and th:
                thumbs.append((sc, th))
            if cr < t_week:
                continue
            week_n += 1
            per[slug] = per.get(slug, 0) + 1
            if best is None or sc > best["score"]:
                best = {"job": j["id"], "i": c["i"], "title": c.get("title") or "", "score": int(round(sc)), "streamer": slug, "thumb": th}
    if best:
        best["name"] = str((load_streamers().get(best["streamer"]) or {}).get("name") or best["streamer"])
    top_s = max(per, key=per.get) if per else ""

    def tab(k):
        out = []
        for v, (ok, no) in (pf.get(k) or {}).items():
            if ok + no >= 3:
                out.append({"k": v, "ok": ok, "no": no, "pct": round(100.0 * ok / (ok + no))})
        return sorted(out, key=lambda x: -x["pct"])[:5]
    cat_v, hours = {}, {}
    for j in jobs:
        for c in j.get("clips", []):
            for plat, p in (c.get("published") or {}).items():
                if not isinstance(p, dict) or p.get("views") is None:
                    continue
                v = int(p["views"])
                cv = cat_v.setdefault(str(c.get("cat") or "otro"), [0, 0])
                cv[0] += v
                cv[1] += 1
                if p.get("at"):
                    hv = hours.setdefault(time.localtime(float(p["at"])).tm_hour, [0, 0])
                    hv[0] += v
                    hv[1] += 1
    views = sorted([{"k": k, "avg": round(v[0] / v[1]), "n": v[1]} for k, v in cat_v.items() if v[1] >= 2], key=lambda x: -x["avg"])[:5]
    hrs = sorted([{"h": h, "avg": round(v[0] / v[1]), "n": v[1]} for h, v in hours.items() if v[1] >= 2], key=lambda x: -x["avg"])
    remind = [{"slug": r["slug"], "name": r["name"], "days": int((now() - r["last"]) // 86400)}
              for r in _streamers_home() if r["uses"] and r["last"] and (now() - r["last"]) >= 3 * 86400]
    remind.sort(key=lambda x: -x["days"])
    thumbs.sort(key=lambda x: -x[0])
    return jsonify({"best": best, "week_n": week_n, "top_streamer": (str((load_streamers().get(top_s) or {}).get("name") or top_s) if top_s else ""),
                    "learn": {"n": pf["n"], "cat": tab("cat"), "streamer": tab("streamer")}, "views": views,
                    "best_hour": hrs[0] if len(hrs) >= 2 else None, "remind": remind[:6], "thumbs": [t for _, t in thumbs[:5]]})


@app.post("/api/cover/<jid>/<int:i>")
def api_cover(jid, i):
    j = get_job(jid)
    c = clip_by_i(j, i)
    if not c:
        abort(404)
    d = request.get_json(silent=True) or {}
    t = clamp(d.get("t"), float(c.get("start") or 0), float(c.get("end") or 0), float(c.get("start") or 0))
    src = j["dir"] / (j.get("orig") or "")
    if not (j.get("orig") and src.is_file() and not j.get("base_offset")):
        src = j["dir"] / j["low"]
    name = f"cover_{i}_{int(t * 10)}.jpg"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1", "-q:v", "2",
                        "-vf", "scale='min(720,iw)':-2", str(j["dir"] / name)], capture_output=True, timeout=60)
    if r.returncode or not (j["dir"] / name).exists():
        return err("No pude sacar esa imagen del video.")
    c["thumb"] = name
    c["cover_t"] = round(t, 2)
    save_job(j)
    return jsonify({"thumb": "/api/file/%s/%s" % (jid, name), "t": round(t, 2)})


# ---- v4.12: música del panel (tus propias canciones)
# ---------- v4.14 · diccionario de censura propio ----------
CENSOR_DIC = Path(DATA) / "censura_dic.json"


def censor_dic_load():
    try:
        d = json.loads(CENSOR_DIC.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    return {"words": [str(x)[:40] for x in (d.get("words") or [])][:500], "allowed": [str(x)[:40] for x in (d.get("allowed") or [])][:500]}


def censor_dic_apply():
    if CEN and hasattr(CEN, "set_custom"):
        d = censor_dic_load()
        CEN.set_custom(d["words"], d["allowed"])


censor_dic_apply()


@app.get("/api/censura")
def api_censura_get():
    return jsonify(censor_dic_load())


@app.post("/api/censura")
def api_censura_set():
    d = request.get_json(silent=True) or {}
    cur = censor_dic_load()
    for k in ("words", "allowed"):
        if isinstance(d.get(k), list):
            seen, out = set(), []
            for x in d[k]:
                x = str(x).strip()[:40]
                if x and x.lower() not in seen:
                    seen.add(x.lower())
                    out.append(x)
            cur[k] = out[:500]
    Path(DATA).mkdir(parents=True, exist_ok=True)
    CENSOR_DIC.write_text(json.dumps(cur, ensure_ascii=False), encoding="utf-8")
    censor_dic_apply()
    return jsonify(cur)


@app.post("/api/censura/test")
def api_censura_test():
    t = str((request.get_json(silent=True) or {}).get("text", ""))[:600]
    res = CEN.check(t) if CEN and hasattr(CEN, "check") else []
    return jsonify({"words": [{"w": w, "hit": bool(h)} for w, h in res]})


MUSIC_DIR = Path(DATA) / "jukebox"
MUSIC_EXT = (".mp3", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".wav", ".flac", ".webm", ".mp4")


def _music_list():
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    fs = [f for f in MUSIC_DIR.iterdir() if f.is_file() and f.suffix.lower() in MUSIC_EXT]
    fs.sort(key=lambda f: f.stat().st_mtime)
    return [{"id": f.name, "name": f.stem, "size": f.stat().st_size} for f in fs]


@app.get("/api/jukebox")
def api_jukebox():
    return jsonify({"tracks": _music_list()})


@app.post("/api/jukebox")
def api_jukebox_add():
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    added = 0
    for f in request.files.getlist("files")[:60]:
        nm = re.sub(r"[^\w.\- ()\[\]]", "_", Path(f.filename or "").name).strip(" .")
        if Path(nm).suffix.lower() not in MUSIC_EXT:
            continue
        dest, k = MUSIC_DIR / nm, 1
        while dest.exists():
            dest = MUSIC_DIR / f"{Path(nm).stem} ({k}){Path(nm).suffix}"
            k += 1
        f.save(dest)
        added += 1
    if not added:
        return err("No recibí ninguna canción válida (mp3, m4a, ogg, wav, flac…).")
    return jsonify({"added": added, "tracks": _music_list()})


@app.post("/api/jukebox/delete")
def api_jukebox_del():
    i = str((request.get_json(silent=True) or {}).get("id") or "")
    if i in {t["id"] for t in _music_list()}:
        (MUSIC_DIR / i).unlink(missing_ok=True)
    return jsonify({"tracks": _music_list()})


@app.get("/jukebox/<path:name>")
def jukebox_file(name):
    if name not in {t["id"] for t in _music_list()}:
        abort(404)
    return send_file(MUSIC_DIR / name, conditional=True)


@app.get("/api/home")
def api_home():
    exports_done = sum(1 for j in JOBS.values() for e in j["exports"] if e["status"] == "done")
    published = sum(1 for t in QUEUE if t["status"] == "done")
    waiting = sum(1 for t in QUEUE if t["status"] in PENDING)
    top = []
    for j in JOBS.values():
        for c in j["clips"]:
            ex = [e for e in j["exports"] if e.get("i") == c["i"] and e["status"] == "done"]
            top.append({"job": j["id"], "i": c["i"], "title": c.get("title", ""), "cat": c.get("cat", ""),
                        "score": int(round((c.get("intensity") or 0) * 10)), "dur": int(c["end"] - c["start"]),
                        "why": str(c.get("why") or "")[:110],
                        "thumb": f"/api/pc/v64/thumb/{j['id']}/{c['i']}",
                        "clip": f"/clipfile/{j['id']}/{max(e['n'] for e in ex)}" if ex else ""})
    top.sort(key=lambda x: -x["score"])
    cats = {}
    for t_ in top:
        cats[t_["cat"] or "otro"] = cats.get(t_["cat"] or "otro", 0) + 1
    avg = round(sum(t_["score"] for t_ in top) / len(top), 1) if top else 0
    extra = home_extra() if MAN else {}
    try:
        extra = dict(extra, views_due=len(RES.views_due(list(JOBS.values()))) if RES else 0)
    except Exception:
        pass
    return jsonify({**extra, "jobs": len(JOBS), "clips": exports_done, "published": published, "waiting": waiting, "top": top[:12],
                    "cats": cats, "avg": avg, "found": len(top),
                    "fb": sum(1 for t in QUEUE if t["status"] == "done" and t.get("platform") == "facebook"),
                    "tt": sum(1 for t in QUEUE if t["status"] == "done" and t.get("platform") == "tiktok")})


# ---- recursos (musica, logo)
@app.get("/assets/<name>")
def asset_file(name):
    if not ASSET_RE.match(name):
        abort(404)
    p = ASSETS_DIR / name
    if not p.is_file():
        abort(404)
    return send_file(p)


@app.get("/api/assets")
def api_assets():
    try:
        ensure_sfx_pack()
    except Exception:
        pass
    out = []
    sfx_meta = {x["id"]: x for x in SFX_CATALOG}
    for p in sorted(ASSETS_DIR.iterdir()):
        if not p.is_file():
            continue
        if p.stem.startswith("sfx_"):
            continue  # v4.3: sin efectos de sonido
        ext = p.suffix.lower()
        if ext in (".mp3", ".m4a", ".aac", ".wav", ".ogg"):
            kind = "music"
        elif ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            kind = "logo"
        elif ext in (".mp4", ".mov", ".webm", ".mkv", ".m4v"):
            kind = "video"
        else:
            continue
        meta = sfx_meta.get(p.stem) or {}
        out.append({
            "name": p.name, "kind": kind, "size": p.stat().st_size,
            "label": meta.get("name") or p.stem.replace("_", " "),
            "cat": meta.get("cat") or ("sfx" if kind == "sfx" else kind),
            "desc": meta.get("desc") or "",
            "url": "/assets/" + p.name,
        })
    return jsonify(out)


@app.post("/api/assets")
def api_assets_add():
    f = request.files.get("file")
    if not f or not f.filename:
        return err("Elige un archivo")
    ext = Path(f.filename).suffix.lower()
    if ext not in (".mp3", ".m4a", ".aac", ".wav", ".ogg", ".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mov", ".webm", ".mkv", ".m4v"):
        return err("Usa audio, imagen o video (mp4, mov, webm, mkv)")
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", (request.form.get("label") or "").strip() or Path(f.filename).stem).strip("_")[:50] or "recurso"
    name = stem + ext
    k = 1
    while (ASSETS_DIR / name).exists():
        k += 1
        name = f"{stem}_{k}{ext}"
    f.save(ASSETS_DIR / name)
    return jsonify({"name": name})


@app.delete("/api/assets/<name>")
def api_assets_del(name):
    p = asset_path(name)
    if not p:
        abort(404)
    p.unlink()
    return jsonify({"ok": True})


# ---- streamers (logo + posicion guardados para siempre)
@app.get("/api/streamers")
def api_streamers():
    return jsonify([streamer_view(v) for v in load_streamers().values()])


@app.post("/api/streamers")
def api_streamers_save():
    slug = re.sub(r"^https?://(?:www\.)?kick\.com/", "", (request.form.get("slug") or "").strip().strip("@"), flags=re.I).split("/")[0]
    if not SLUG_RE.match(slug):
        return err("Escribe el nombre de Kick del streamer (solo letras, números, _ . -).")
    key = slug.lower()
    d = load_streamers()
    old = d.get(key, {})
    st = {"slug": slug, "name": (request.form.get("name") or "").strip()[:50] or slug, "logo": old.get("logo", "")}
    # plantilla del canal
    ht = (request.form.get("hashtags") or "").strip()
    if ht:
        st["hashtags"] = [re.sub(r"^#", "", x.strip().lower()) for x in re.split(r"[\s,]+", ht) if x.strip()][:8]
    elif old.get("hashtags"):
        st["hashtags"] = old["hashtags"]
    ct = (request.form.get("caption_tpl") or "").strip()[:200]
    if ct:
        st["caption_tpl"] = ct
    elif old.get("caption_tpl"):
        st["caption_tpl"] = old["caption_tpl"]
    dic = (request.form.get("dictionary") or "").strip()[:800]
    if dic:
        st["dictionary"] = dic
    elif old.get("dictionary"):
        st["dictionary"] = old["dictionary"]
    f = request.files.get("logo")
    if f and f.filename:
        ext = Path(f.filename).suffix.lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp"):
            return err("El logo debe ser png, jpg o webp (mejor png con fondo transparente).")
        name = f"streamer_{re.sub(r'[^A-Za-z0-9_-]+', '_', key)}{ext}"
        if old.get("logo") and old["logo"] != name:
            (ASSETS_DIR / old["logo"]).unlink(missing_ok=True)
        f.save(ASSETS_DIR / name)
        st["logo"] = name
    for _k in PROFILE_KEYS:
        if _k in old:
            st[_k] = old[_k]
    st["logo_x"] = round(clamp(request.form.get("logo_x"), 0, 1, 0.86), 3)
    st["logo_y"] = round(clamp(request.form.get("logo_y"), 0, 1, 0.90), 3)
    st["logo_size"] = round(clamp(request.form.get("logo_size"), 0.05, 0.6, 0.16), 3)
    st["show_url"] = request.form.get("show_url") == "1"
    st["url_text"] = (request.form.get("url_text") or "").strip()[:60] or f"kick.com/{slug}"
    d[key] = st
    save_streamers(d)
    return jsonify(streamer_view(st))


@app.post("/api/streamers/<slug>/look")
def api_streamer_look(slug):
    """v4.5: guarda los logos extra (movibles) y el look del streamer. Body: {logos:[{asset,x,y,size,opacity,anim}], look:{...}}."""
    slug = re.sub(r"^@", "", str(slug or "").strip())
    if not SLUG_RE.match(slug):
        return err("Nombre de streamer no válido.")
    key = slug.lower()
    d = load_streamers()
    st = d.get(key) or {"slug": slug, "name": slug, "logo": "", "logo_x": 0.86, "logo_y": 0.9, "logo_size": 0.16,
                        "show_url": False, "url_text": f"kick.com/{slug}"}
    b = request.get_json(silent=True) or {}
    if "logos" in b and LOOK:
        raw = [x for x in (b.get("logos") or []) if isinstance(x, dict) and asset_path(str(x.get("asset") or ""))]
        st["logos"] = [{"asset": x["asset"], **{k: v for k, v in LOOK.streamer_overlays({"logos": [x]})[0].items()
                                                  if k in ("x", "y", "size", "opacity", "anim")}} for x in raw[:4]]
    if "look" in b and LOOK:
        st["look"] = LOOK.clean_look(b.get("look"))
    d[key] = st
    save_streamers(d)
    return jsonify(streamer_view(st))


@app.post("/api/streamers/<slug>/apply_all")
def api_streamer_apply_all(slug):
    """v4.5: «Aplicar a todos sus clips»: copia el look del streamer a todos sus clips ya creados (los logos entran solos al exportar)."""
    key = re.sub(r"^@", "", str(slug or "").strip()).lower()
    st = load_streamers().get(key) or {}
    n = 0
    with JOBS_LOCK:
        for j in list(JOBS.values()):
            p = j.get("params") or {}
            if str(p.get("streamer_slug") or p.get("streamer") or "").lower() != key:
                continue
            for c in j.get("clips") or []:
                if st.get("look") and LOOK:
                    c["look"] = LOOK.clean_look(st["look"])
                c.pop("no_streamer_logos", None)
                n += 1
            save_job(j)
    return jsonify({"ok": True, "clips": n, "logos": len(st.get("logos") or [])})


@app.post("/api/streamers/<slug>/profile")
def api_streamer_profile(slug):
    """Guarda (o borra) el perfil fijo del streamer: dónde está su cámara y su gameplay, el montaje y el estilo del título."""
    slug = re.sub(r"^@", "", str(slug or "").strip())
    if not SLUG_RE.match(slug):
        return err("Nombre de streamer no válido.")
    key = slug.lower()
    d = load_streamers()
    st = d.get(key) or {"slug": slug, "name": slug, "logo": "", "logo_x": 0.86, "logo_y": 0.9, "logo_size": 0.16,
                        "show_url": False, "url_text": f"kick.com/{slug}"}
    b = request.get_json(silent=True) or {}
    if b.get("clear"):
        for k in PROFILE_KEYS:
            st.pop(k, None)
        d[key] = st
        save_streamers(d)
        logx("info", "sistema", f"Perfil fijo de @{slug} borrado")
        return jsonify(streamer_view(st))
    cam = sanitize_rect(b.get("cam"))
    if not cam:
        return err("Falta el recuadro de la cámara.")
    st["cam_rect"] = cam
    st["game_rect"] = sanitize_rect(b.get("game"))          # None = gameplay automático (todo menos la cámara)
    if b.get("split_pct") is not None:
        st["split_pct"] = int(clamp(b.get("split_pct"), 5, 95, 38))
    if b.get("cam_order") in ("top", "bottom"):
        st["cam_order"] = b["cam_order"]
    if b.get("game_fit") in ("blur", "crop", "fit"):
        st["game_fit"] = b["game_fit"]
    if b.get("look"):                                         # título como el ejemplo: tarjeta blanca, sin rojo, emoji al final
        st["title_style"], st["title_red"], st["title_emoji"] = "card", False, True
    st["mode"] = b.get("mode") if b.get("mode") in MODES else "auto"
    d[key] = st
    save_streamers(d)
    logx("info", "sistema", f"Perfil fijo de @{slug} guardado: cámara {cam}, gameplay {st['game_rect'] or 'automático'}, modo {st['mode']}")
    return jsonify(streamer_view(st))


@app.delete("/api/streamers/<slug>")
def api_streamers_del(slug):
    d = load_streamers()
    st = d.pop(slug.lower(), None)
    if st is None:
        abort(404)
    if st.get("logo") and ASSET_RE.match(st["logo"]):
        (ASSETS_DIR / st["logo"]).unlink(missing_ok=True)
    save_streamers(d)
    return jsonify({"ok": True})


# ---- publicar / cola
GENERIC_TITLES = ("momento", "un momento inesperado", "el streamer reacciona", "mi video", "clip")
FALLBACK_TITLES = {
    "risas": ["El streamer no puede contener la risa con lo que acaba de pasar", "Las risas se apoderan del directo tras este comentario", "Un comentario inesperado deja a todos riéndose en el chat"],
    "terror": ["El streamer se lleva un susto enorme con lo que aparece en pantalla", "Un grito rompe la calma del directo", "La reacción del streamer ante el susto más fuerte de la noche"],
    "susto": ["El streamer se lleva un susto enorme con lo que aparece en pantalla", "Un grito rompe la calma del directo", "La reacción del streamer ante el susto más fuerte de la noche"],
    "polemica": ["Fuerte intercambio de opiniones durante el directo", "El streamer responde sin filtro a una opinión polémica", "Discusión en vivo por un comentario que no cayó bien"],
    "epico": ["La jugada que el streamer ejecuta a la perfección", "Una jugada de alto nivel que sorprende a todos", "El streamer remata una partida complicada con una gran jugada"],
    "fail": ["El streamer comete un error que no pasa desapercibido", "Una jugada que salió muy diferente a lo planeado", "El fallo que termina con la partida del streamer"],
    "hype": ["El ambiente del directo sube de nivel con esta jugada", "La emoción se contagia entre el streamer y su comunidad", "Gran reacción del streamer ante un momento clave de la partida"],
    "raro": ["Una situación muy extraña que nadie en el directo logra explicar", "Algo fuera de lo común ocurre durante la transmisión", "El streamer no sabe cómo reaccionar ante lo que acaba de ver"],
}
GENERAL_TITLES = ["La reacción del streamer ante lo que acaba de ocurrir en el directo", "El streamer responde a un comentario que nadie esperaba escuchar",
                  "Así reacciona el streamer cuando le cuentan lo que pasó", "Una conversación que se pone seria entre el streamer y su invitado",
                  "El streamer explica su postura sobre el tema del momento", "Una anécdota que el streamer cuenta con todos los detalles",
                  "El streamer se queda sin palabras ante la pregunta del chat", "Un intercambio entre el streamer y su comunidad que vale la pena ver",
                  "Lo que el streamer piensa de la situación y no había dicho antes", "El streamer cuenta cómo vivió uno de los días más raros del año"]

# frases que delatan un título hecho por plantilla / IA (incluye los viejos NAME_TITLES / GENERAL_TITLES)
AI_TITLE_RE = re.compile(
    r"nadie (esperaba|vio venir|se lo|le creyó|quer[ií]a|supo)|no (vas a|lo vas a|te lo vas a) creer|incre[ií]ble|locura|"
    r"lo que (pas[óo]|hizo) (despu[ée]s|aqu[ií])|cambi[óo] todo|de repente|se arm[óo]|el chat (explot|enloqu|no se)|"
    r"en pleno directo|mira lo que|\b[ée]pic|viral|impactante|hasta el final|no te despegues|"
    r"todo se complic|no estaba en el gui[óo]n|\bel (streamer|creador|youtuber)\b|"
    r"no se esperaba esto|se qued[oó] mudo|no lo vio venir|no pudo con esta|casi se muere de la risa|"
    r"se puso serio de una|no supo qu[eé] contestar|le dijeron la verdad|lo agarraron desprevenido|"
    r"se le sali[oó] el chiste|qu[eé] susto se peg[oó]|tiran la buena|"
    r"reacci[oó]n del streamer|as[ií] reacciona|una an[eé]cdota que|intercambio entre el streamer|"
    r"explica su postura|tema del momento|d[ií]as m[aá]s raros|vale la pena ver|"
    r"no hab[ií]a dicho antes|pregunta del chat|lo que acaba de ocurrir|"
    r"intenso en \d+|hype del directo|intenso del directo|momento en \d+|"
    r"^(risas|terror|pol[eé]mica|[eé]pico|fail|hype|intenso|susto|clip) del directo$|"
    r":\s*(intenso|hype|risas|susto|fail|[eé]pico)\s*(en\s*)?\d*",
    re.I)


def is_generic_title(t):
    t = re.sub(r"\s+", " ", str(t or "")).strip().lower()
    if (not t) or t.startswith("momento") or t in GENERIC_TITLES:
        return True
    if is_template_title(t):
        return True
    # «nombre: intenso en 3:54» / solo hora
    if re.search(r"\ben\s+\d{1,2}:\d{2}\b", t) and re.search(r"\b(intenso|hype|risas|susto|fail|clip|[eé]pico)\b", t):
        return True
    if re.search(r"\b(intenso|hype|risas)\s+del\s+directo\b", t):
        return True
    return False


SPEECH_RE = re.compile(r"\b(estamos|vamos|oye|oigan|mira|miren|yo|t[uú]|usted(es)?|nosotros|quiero|quieres|dime|dale|eh|ey|chicos|amigos|parce|bro|compa|hermano|mano|wey|g[uü]ey|aqu[ií] estamos|bueno|pues)\b|[?¿]", re.I)


def _wd(t):
    return re.findall(r"[a-z0-9áéíóúñü]+", str(t or "").lower())


TITLE_MODES = {
    "titular": "",
    "gancho": "\nESTILO PEDIDO: GANCHO CORTO. De 4 a 8 palabras, directo y llamativo, que despierte curiosidad SIN inventar nada ni usar plantillas. Sigue siendo tercera persona y basado en lo que ocurre.",
    "pregunta": "\nESTILO PEDIDO: PREGUNTA AL ESPECTADOR. Una sola pregunta corta (6 a 12 palabras) sobre lo que ocurre en el clip, que invite a seguir viendo, escrita por ti (no copiada de lo que dice el streamer). Es la ÚNICA excepción a la regla de no usar preguntas.",
}


def looks_like_speech(t, tr="", allow_q=False):
    """True si el título parece una frase DICHA (primera/segunda persona, pregunta) o copia 6+ palabras seguidas de la transcripción."""
    t = str(t or "")
    if SPEECH_RE.search(t.replace("?", "").replace("¿", "") if allow_q else t):
        return True
    tw, rw = _wd(t), _wd(tr)
    if len(tw) >= 6 and rw:
        grams = {" ".join(rw[i:i + 6]) for i in range(0, len(rw) - 5)}
        if any(" ".join(tw[i:i + 6]) in grams for i in range(0, len(tw) - 5)):
            return True
    return False


def is_template_title(t):
    """True si el título suena a plantilla reutilizable (las mismas frases en todos los streams)."""
    return bool(AI_TITLE_RE.search(str(t or "")))


def transcript_title(c, name=""):
    """Sin IA: construye un título a partir de lo que se dice o del motivo del clip (nunca plantilla fija)."""
    tr = re.sub(r"\s+", " ", str(c.get("transcript") or "")).strip()
    reason = re.sub(r"\s+", " ", str(c.get("reason") or "")).strip()
    best, best_sc = "", 0.0
    chunks = []
    if tr:
        chunks += re.split(r"(?<=[.!?¡¿])\s+", tr)[:40]
        # también ventanas de 8-12 palabras del transcript continuo
        words = tr.split()
        for i in range(0, max(0, len(words) - 7), 4):
            chunks.append(" ".join(words[i:i + 12]))
    if reason and len(reason.split()) >= 4:
        chunks.append(reason)
    for sent in chunks:
        w = sent.strip(" ¡!¿?.,;:\"'“”").split()
        if not (4 <= len(w) <= 14):
            continue
        if any(_PROF.match(_norm_word(x)) for x in w):
            continue
        if looks_like_speech(" ".join(w)):      # v4.4: no uses frases dichas por el streamer como título
            continue
        sc = (2.0 if re.search(r"[!?]", sent) else 0.0)
        sc += 1.5 if keyword_scan(sent)[0] else 0.0
        sc += 1.0 if 6 <= len(w) <= 12 else 0.0
        # penaliza frases vacías tipo "el streamer"
        low = " ".join(w).lower()
        if re.search(r"\b(el streamer|la comunidad|el chat|el directo)\b", low):
            sc -= 2.0
        if sc > best_sc:
            best, best_sc = " ".join(w[:12]), sc
    if best:
        t = best[:70].rstrip(" ,;:")
        if name and name.lower() not in t.lower() and len(t.split()) <= 10:
            # opcional: anteponer el nombre si cabe y no es plantilla
            cand = f"{name} · {t}"
            if len(cand) <= 70:
                t = cand
        return t
    return ""


NAME_TITLES = []  # desactivado: generaba los mismos títulos en todos los streams


def free_title_bank(c, name=""):
    """Banco de títulos usables sin IA ni transcript, variados por categoría y señales."""
    cat = (c.get("cat") or "otro").lower()
    voice = float(c.get("voice") or 0)
    audio = float(c.get("audio") or 0)
    chat = float(c.get("chat") or 0)
    vis = float(c.get("visual") or 0)
    nm = (name or "").strip()
    who = nm if nm else "El streamer"
    bank = {
        "risas": [
            f"{who} no puede parar de reír",
            f"Se le escapa la risa a {who}" if nm else "Se le escapa la risa en vivo",
            "El chat y él se ríen a la vez",
            "Se parte con lo que acaba de pasar",
            "Risa que corta el directo",
            f"A {who} se le sale el aire de la risa" if nm else "Se le sale el aire de la risa",
        ],
        "terror": [
            f"{who} se lleva el susto de la noche",
            "Ese salto casi lo saca del asiento",
            "No estaba listo para lo que salió en pantalla",
            f"A {who} se le fue el alma un segundo" if nm else "Se le fue el alma un segundo",
            "Grito que no estaba en el plan",
        ],
        "susto": [
            f"{who} se asusta de verdad",
            "El susto le salió natural",
            "No vio venir ese momento",
            "Reacción de puro susto",
        ],
        "polemica": [
            f"{who} se pone serio de golpe",
            "La charla se tensa en segundos",
            "Ahí ya no había chiste",
            f"{who} no se muerde la lengua" if nm else "No se muerde la lengua",
            "El ambiente cambia por completo",
        ],
        "epico": [
            f"{who} saca una jugada limpia",
            "Ese momento pide clip solo",
            "Cuando todo sale perfecto",
            f"La jugada que salvó a {who}" if nm else "La jugada del stream",
            "El directo se prende con esto",
        ],
        "fail": [
            f"El fail de {who}" if nm else "El fail del stream",
            "Salía bien… hasta que no",
            "Se le complica todo en un segundo",
            "Ese error duele verlo",
            f"{who} no se lo puede creer" if nm else "No se lo puede creer",
        ],
        "hype": [
            "El chat se enciende de golpe",
            f"{who} y el chat en modo hype" if nm else "Directo en modo hype",
            "Se arma el momento del stream",
            "Todo el mundo reacciona a la vez",
        ],
        "raro": [
            "Nadie esperaba que pasara esto",
            "Momento raro que hay que ver dos veces",
            f"A {who} también le sorprendió" if nm else "Hasta él se quedó raro",
            "Qué fue eso del directo",
        ],
        "fuerte": [
            f"{who} reacciona con todo",
            "Sube la voz y se nota",
            "Momento intenso sin relleno",
            "Ahí se le salió de verdad",
        ],
        "otro": [
            f"Momento destacado de {who}" if nm else "Momento destacado del directo",
            "Hay que ver este fragmento",
            "Lo que pasó en este tramo del stream",
            f"{who} en un momento clave" if nm else "Un momento clave del stream",
        ],
    }
    opts = list(bank.get(cat) or bank["otro"])
    # señales extra → frases prioritarias
    if chat >= 7:
        opts = [f"El chat explota mientras {who} reacciona" if nm else "El chat explota en este momento",
                "El chat no para en este tramo"] + opts
    if voice >= 7.5:
        opts = [f"{who} se escucha a todo volumen" if nm else "Se escucha a todo volumen",
                "Grito que corta la escena"] + opts
    if audio >= 7.5 and voice < 5:
        opts = ["Hay mucho ruido y poca calma", "El audio se dispara aquí"] + opts
    if vis >= 6:
        opts = ["En pantalla pasa de todo", "La acción en pantalla se descontrola"] + opts
    return opts


def fallback_title(c, used=None, rng=None, name=""):
    """Títulos gratis (sin IA): transcript si hay, si no banco + señales del clip."""
    seed = int(float(c.get("t_peak") or c.get("start") or 0) * 17) ^ int(float(c.get("intensity") or 0) * 100) ^ 0xA5A5
    rng = rng or random.Random(seed)
    used = used if used is not None else set()
    name = (name or "").strip()

    # 0) v6: titular de tema «NOMBRE habla sobre X» sacado de la transcripción (sin IA)
    try:
        import mobile_extras as _mx
        tt0 = _mx.topic_title(name, c.get("transcript") or "", c.get("cat") or "")
        if tt0 and tt0.lower() not in used and not is_generic_title(tt0):
            used.add(tt0.lower())
            return tt0[:70]
    except ImportError:
        pass
    # 1) Transcript / reason
    for maker in (lambda: transcript_title(c, name), lambda: transcript_title(c, "")):
        tt = maker()
        if tt and tt.lower() not in used and not is_template_title(tt) and not is_generic_title(tt):
            used.add(tt.lower())
            return tt[:70]

    # 2) why / reason legible
    for raw in ((c.get("reason") if c.get("deep_score") is not None else None),):   # v4.22: el «por qué» técnico ya no se usa de título
        s = re.sub(r"\s+", " ", str(raw or "")).strip().rstrip(".")
        # quita prefijos técnicos largos
        s = re.sub(r"^(porque |porqué |motivo:\s*)", "", s, flags=re.I)
        if len(s.split()) >= 5 and not is_template_title(s) and not is_generic_title(s):
            s = s[:68].rstrip(" ,;:")
            s = s[0].upper() + s[1:] if s else s
            if s.lower() not in used:
                used.add(s.lower())
                return s

    # 3) Banco variado por categoría + señales
    opts = free_title_bank(c, name)
    rng.shuffle(opts)
    for t in opts:
        t = re.sub(r"\s+", " ", str(t)).strip()[:68]
        if t and t.lower() not in used and not is_template_title(t) and not is_generic_title(t):
            used.add(t.lower())
            return t

    # 4) Combinaciones de señales
    parts = []
    if float(c.get("chat") or 0) >= 6:
        parts.append("chat loco")
    if float(c.get("voice") or 0) >= 6:
        parts.append("voz al máximo")
    if (c.get("cat") or "") in ("risas", "terror", "epico", "fail", "polemica"):
        parts.append(CAT_LABEL.get(c.get("cat"), "momento").lower())
    if parts:
        t = f"{name + ': ' if name else ''}{' + '.join(parts[:2])}"
        t = t[0].upper() + t[1:] if t else t
        if t.lower() not in used:
            used.add(t.lower())
            return t[:70]

    t = f"{name + ': ' if name else ''}Momento que destaca"
    n = 1
    base = t
    while t.lower() in used and n < 15:
        t = f"{base} ({n})"
        n += 1
    used.add(t.lower())
    return t[:70]


TITLE_SYSTEM = (
    "Eres editor de clips de streams (Kick/Twitch) para TikTok y Reels. "
    "Escribes UN título en español basándote SOLO en los fotogramas y en la transcripción real del clip. "
    "OBLIGATORIO: menciona algo concreto que se diga o se vea (nombre propio, lugar, juego, tema de la discusión) pero ESCRIBE UN TITULAR que resuma lo que ocurre, no una cita de lo que dice el streamer. "
    "PROHIBIDO: frases genéricas reutilizables, plantillas, 'el streamer', 'no se esperaba esto', 'se quedó mudo', "
    "'así reacciona', 'anécdota', 'tema del momento', 'vale la pena ver'. "
    "ESTILO v6: el título es un TITULAR DE TEMA en tercera persona, tipo noticia de canal de clips: «NOMBRE habla sobre X», «NOMBRE se enfrenta a X», «NOMBRE reacciona a X», «Se bajó el ring en el directo de NOMBRE». Usa el nombre del streamer que te paso en «streamer» y el tema o persona concreta de la que se habla. NUNCA repitas frases dichas. "
    "Si te paso títulos ya usados, no copies su estructura. "
    "Si la transcripción es pobre, describe lo visual del fotograma con precisión.\n"
    + TITLE_RULES + "\nResponde solo con el título, sin comillas."
)


EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27bf]\ufe0f?")
EMOJI_RULE = ("\nEXCEPCIÓN a la regla de emojis: termina el título con UN solo emoji al final (después de un espacio) que encaje con lo que pasa: "
              "😱 susto o sorpresa, 😂 risa, 😳 vergüenza o incomodidad, 🔥 jugada o momento fuerte, 😡 pelea o enojo, 🤔 algo raro. "
              "Solo uno, solo al final, nunca en medio.")
CAT_EMOJI = {"risas": "😂", "terror": "😱", "susto": "😱", "polemica": "😡", "epico": "🔥", "fail": "😅", "hype": "🔥", "raro": "🤔"}


def add_cat_emoji(title, cat):
    t = str(title or "").strip()
    return t if EMOJI_RE.search(t) else (t + " " + CAT_EMOJI.get(cat, "😳")).strip()


def clean_title_text(txt, emoji=False):
    t = str(txt or "").strip().split("\n")[0]
    em = EMOJI_RE.findall(t)
    t = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]", "", t)          # sin emojis (salvo el final, si el perfil lo pide)
    t = t.replace("!", "").replace("¡", "")
    t = re.sub(r"^[\s\"'“”]+|[\s\"'“”.]+$", "", t)
    t = re.sub(r"\s+", " ", t)
    if len(t) > 75:
        t = t[:75].rsplit(" ", 1)[0]
    t = t.strip(" ,;:")
    return (t + " " + em[-1].replace("\ufe0f", "")) if (emoji and em and t) else t


def gen_ai_title(j, c, n, avoid=None, bad=None, style="titular"):
    """Pide a la IA un título natural viendo fotogramas reales del clip, su transcripción y lo que se dijo antes."""
    a, b = float(c.get("start", 0)), float(c.get("end", 0))
    before = after = ""
    segs = load_fulltr(j)
    if segs:
        before = " ".join(x[2] for x in segs if a - 45 <= x[0] < a)[-450:]
        after = " ".join(x[2] for x in segs if a <= x[0] <= b + 5)[:900]
    tr = (c.get("transcript") or after or "")[:1400]
    _pp0 = j.get("params") or {}
    info = {
        "streamer": _pp0.get("streamer_name") or _pp0.get("streamer_slug") or "",
        "categoria": c.get("cat", ""),
        "que_pasa_segun_el_editor": c.get("reason", ""),
        "transcripcion_del_clip": tr,
        "dicho_justo_antes": before,
        "titulos_ya_usados_en_este_stream": list(avoid or [])[-15:],
        "regla_de_oro": "Escribe un TITULAR en tercera persona que resuma lo que OCURRE en el clip (quién, qué, dónde, por qué importa), con tus propias palabras. Úsalo de base: nombres, lugares, temas y hechos de la transcripción/fotogramas. NO copies frases del streamer ni escribas en primera/segunda persona ni como pregunta.",
    }
    if c.get("live_hint"):
        info["pista_directo"] = ("Es un corte de un directo. Resume TODO lo que se dijo y pasó en un titular corto y relacionado con el tema "
                                 "(ejemplo: «Se bajó al ring»), con tus palabras. NO copies frases dichas ni hagas una lista de lo hablado.")
    if bad:
        info["rechazado_por_sonar_a_plantilla"] = bad
        info["instruccion"] = (
            "Ese título es genérico, plantilla o una frase dicha por el streamer. Reescríbelo como TITULAR en tercera persona "
            "que cuente lo que pasa, usando nombres, lugares o temas concretos del clip, SIN copiar frases ni usar "
            "primera/segunda persona ni preguntas. Prohibido repetir estructuras tipo 'X no se esperaba esto' o 'Así reacciona el streamer'."
        )
    content = [{"type": "text", "text": json.dumps(info, ensure_ascii=False)}]
    low = j.get("low")
    if low and (j["dir"] / low).is_file():
        duration = max(1.0, b - a)
        for k, frac in enumerate((0.12, 0.35, 0.55, 0.78)):
            frame = j["dir"] / f"title_ai_{n}_{k}.jpg"
            stamp = max(0.0, a + duration * frac)
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-nostdin", "-ss", f"{stamp:.2f}",
                                "-i", str(j["dir"] / low), "-frames:v", "1", "-vf", "scale='min(720,iw)':-2",
                                "-q:v", "4", str(frame)], capture_output=True)
            if r.returncode == 0 and frame.is_file():
                content.append(img_block(frame))
    content.append({"type": "text", "text": "Devuelve únicamente el título final (una sola línea)."})
    _pp = j.get("params") or {}
    _emoji = bool((j.get("settings") or {}).get("title_emoji"))
    _sys = TITLE_SYSTEM + name_rules(_pp.get("streamer_name"), _pp.get("streamer_slug")) + (EMOJI_RULE if _emoji else "") + TITLE_MODES.get(style, "")
    _aq = style == "pregunta"
    title = clean_title_text(call_ai(_sys, content, 120), emoji=_emoji)
    if title and looks_like_speech(title, tr + " " + before, _aq):      # v4.4: salió una cita del streamer → un reintento pidiendo titular
        info["rechazado_por_ser_una_frase_dicha"] = title
        info["instruccion"] = ("Ese título copia o imita lo que dice el streamer. Escribe un TITULAR en tercera persona que RESUMA lo que "
                               "ocurre (quién, dónde, qué hacen), con tus palabras, sin primera/segunda persona ni preguntas.")
        content[0] = {"type": "text", "text": json.dumps(info, ensure_ascii=False)}
        title2 = clean_title_text(call_ai(_sys, content, 120), emoji=_emoji)
        if title2 and not looks_like_speech(title2, tr + " " + before, _aq):
            title = title2
        else:
            raise RuntimeError("La IA devolvió una frase del streamer en vez de un titular: " + title[:60])
    if not title:
        raise RuntimeError("La IA no devolvió un título válido.")
    if is_template_title(title) or is_generic_title(title):
        raise RuntimeError("La IA devolvió un título genérico/plantilla: " + title[:60])
    try:
        import mobile_extras as _mx
        if _mx.copies_speech(title, tr + " " + before):
            info["rechazado_por_copiar_lo_dicho"] = title
            info["instruccion"] = "Copia demasiadas palabras de lo dicho. Resume el TEMA con otras palabras: «NOMBRE habla sobre X»."
            content[0] = {"type": "text", "text": json.dumps(info, ensure_ascii=False)}
            t3 = clean_title_text(call_ai(_sys, content, 120), emoji=_emoji)
            if t3 and not _mx.copies_speech(t3, tr + " " + before) and not is_generic_title(t3):
                title = t3
    except ImportError:
        pass
    return title


@app.post("/api/title/<jid>/<int:n>")
def api_title(jid, n):
    j = get_job(jid)
    c = clip_by_i(j, n)
    if not c:
        return err("Clip no encontrado", 404)
    if not has_llm():
        return err("Falta una clave de IA en Ajustes → Claves de IA")
    style = str((request.get_json(silent=True) or {}).get("style") or "titular")
    try:
        return jsonify({"title": gen_ai_title(j, c, n, style=style if style in TITLE_MODES else "titular")})
    except Exception as e:
        return err(f"La IA no pudo: {e}", 500)


# (la interfaz vive ahora en static/index.html; se sirve desde index())


def _init_mods():
    if not motor:
        return
    try:
        motor.init(sys.modules[__name__])
    except Exception as e:
        print("[SmClips] el motor de módulos no pudo arrancar:", e, file=sys.stderr)


_init_mods()

try:                                    # v4.22: cazador de clips (búsqueda por palabra, nota viral, títulos, zoom dinámico, zip)
    import cazador as _cazador
    _cazador.init(app, sys.modules[__name__])
except Exception as _e:
    print("[SmClips] el cazador de clips no pudo arrancar:", _e, file=sys.stderr)

try:                                    # v4.19: interfaz de PC, licencia, GPU, copias, estilos (ver pc_backend.py)
    import pc_backend as _pc_backend
    _pc_backend.init(app, sys.modules[__name__])
except Exception as _e:
    print("[SmClips] pc_backend no pudo arrancar:", _e, file=sys.stderr)


def main():
    if "--install-autostart" in sys.argv:
        print(install_autostart())
        return
    if "--remove-autostart" in sys.argv:
        print(remove_autostart())
        return
    if "--setup-run-command" in sys.argv:
        print(setup_run_command())
        return
    if port_in_use(os.environ.get("HOST", "127.0.0.1"), PORT):
        print(f"SmClips ya está encendido -> abre http://localhost:{PORT} en Chrome")
        return
    try:
        ensure_sfx_pack()
    except Exception:
        pass
    n = load_jobs()
    threading.Thread(target=backfill_thumbs, daemon=True).start()
    q = load_queue()
    cleanup_old_jobs()
    threading.Thread(target=vod_watch_loop, daemon=True).start()
    try:
        import mobile_extras as _mx
        _mx.start_cleanup_loop()
    except Exception as _e:
        print("[SmClips] limpieza automática no arrancó:", _e, file=sys.stderr)
    logx("info", "sistema", f"SmClips iniciado (pid {os.getpid()}, puerto {PORT}, {n} trabajos, {q} en cola)")
    threading.Thread(target=power_loop, daemon=True).start()
    host = os.environ.get("HOST", "127.0.0.1")
    print(f"SmClips listo -> abre http://localhost:{PORT} en Chrome   ({n} trabajos guardados, {q} publicaciones en cola)")
    if not IS_WIN:
        print("Batería: el servidor despierta el celular solo mientras trabaja y se apaga solo tras un rato sin uso (Ajustes).")
    app.run(host=host, port=PORT, threaded=True)


if __name__ == "__main__":
    main()

