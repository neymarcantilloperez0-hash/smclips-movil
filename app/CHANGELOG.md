## v6.8 (emojis estilo iPhone)
- Los emojis de los títulos y los del editor (`/api/emoji`) usan el pack **estilo iPhone** incluido en `static/emoji/` (256 px, sin red). Si falta alguno, se usa el sistema anterior (Fluent 3D / Twemoji).
- Bordes limpios y 😶‍🌫️ reparado.
## v6.7 (reanudar renders sin volver al inicio)
- Si Termux/Android cierra la app en pleno render, al volver a abrirla los clips **ya terminados no se tocan** y los que faltaban (el que se estaba renderizando y los que esperaban) siguen **en orden**, en un solo lote.
- El tramo de video ya descargado de un clip se reutiliza (no se baja otra vez) y, si el render principal de ese clip ya había terminado, no se repite.
- Las exportaciones quedan anotadas en disco en el mismo instante en que las pides (antes se anotaban al terminar el primer clip).
- Respaldo: si un clip cortado no quedó en la lista de pendientes, se reconstruye con los datos del clip.
- Al arrancar se cierran los FFmpeg huérfanos que quedaron de la sesión anterior (gastaban CPU y calor).
- Límite honesto: el clip que estaba a medio codificar cuando se cortó repite SOLO su codificación final (un clip, no la lista).
## v6.6 (panel de cristal líquido)
- Galería: todo se guarda en **DCIM** (gallery_dir() prueba DCIM y, si no se puede, Download). Los clips que EDITAS y los que apruebas en el MARATÓN se mandan solos a la galería al terminar el render (lane edit y bulk); si un render falla se reintenta una vez solo.
- Layout dividido (cámara + gameplay): el render usa game_fit=crop, igual que la vista previa del editor (sin franja ni fondo borroso).
- Sin borradores automáticos (AUTO_DRAFT=False): nada se renderiza hasta que apruebas en el maratón; los descartados se borran al renderizar los aprobados.
- Nuevo v66.py / v66.js / v66.css: barra inferior flotante de cristal, campanita arriba a la derecha con insignia (reemplaza el aviso «Qué hay de nuevo»), Mis clips (resumen por Hoy/Semana/Mes, clips por streamer), Aprobados (Todos, Aprobados, Listos para editar, Publicados), Ajustes y estilo (idioma Español/English/Português para lo nuevo, efectos, campanita), menú de cortar/copiar/pegar, diálogos de cristal (SM66.dialog), avisos de cristal y efectos (luz de agua, metal líquido, rayo del borde, luz bajo el dedo, brillo especular). Endpoints: /api/pc/v66/stats, /api/pc/v66/clips, /api/pc/v66/news.
## v6.5 (servidor gratis con Cloudflare)
- v6.5.1: al terminar una compilación o los cortes sueltos, el servidor los copia solo a Descargas (galería) igual que los clips normales, y la tarjeta dice si quedó o por qué no.
- Los reproductores de compilación/cortes ya no muestran «Descargar» en su menú ⋮ (usaba el gestor de Android, que falla); el guardado verifica el tamaño del archivo copiado.
- «Descargar» / «Guardar en la galería» de compilaciones y cortes sueltos: ahora lo hace el servidor (copia a Descargas con `gallery_dir` y avisa a Android con `media_scan`), sin APK ni gestor de descargas. Ruta `POST /api/pc/v65/compila/<jid>/<cid>/guardar` (`what`: file, all o número de corte). Si falta permiso avisa: `termux-setup-storage`.
- Compilación → «Cortes sueltos»: cada corte sale como su propio video (con su botón Descargar y Guardar/compartir, y «Guardar todos») para llevarlo a otro editor sin depender del video de la compilación completa. También sale de una compilación ya hecha con «Cortes sueltos». Reusa los cortes ya renderizados.
- Compilación SIN ZOOM: nuevo diseño «Cuadro completo» (layout `entero`, por defecto): muestra todo el cuadro del stream centrado sobre negro, sin recortar; además sin zoom automático ni destello en los picos.
- Compilación: si el video de una compilación ya no está en el celular, la pantalla lo avisa y deja «Armar de nuevo» (los cortes se conservan); el reproductor muestra el primer cuadro.
- Compilación: botón «Guardar en la galería / compartir» (usa el guardado interno de la app; funciona incluso con la APK anterior, sin depender del gestor de descargas).
- Compilación → «Editar» abre el editor de recortar (CapCut) con el video ya armado; «Cambiar cortes» vuelve a la lista de cortes.
- APK: las descargas ya no usan el gestor de descargas de Android (fallaba con el servidor local); la app descarga sola y guarda en Descargas y avisa el motivo si falla.
- `smclipsm`: vigilante que reenciende SmClips si Android lo mata (signal 9) y `smclipsm anticierre` (guiado) para quitar el límite de procesos de Android.
- COMPILACIÓN de mejores momentos (menú Más → Compilación, `v65.py` + `static/v65.js`): SmClips escoge los mejores momentos hasta 1, 1:30, 2 o 3 min y los pega en UN video con cortes secos (sin transición ni silencio). Puedes reordenar, ajustar inicio/final de cada corte viendo el video, quitar, agregar momentos detectados o cortar uno tú, elegir diseño y subtítulos palabra por palabra. Cada corte se guarda: si cambias uno, solo ese se renderiza otra vez. Descarga directa.
- Aviso del admin: sale arriba, con ✕ grande, se cierra solo a los 12 s y no vuelve a salir una vez cerrado.
- TikTok LIVE: si yt-dlp dice «The channel is not currently live» con el directo encendido, SmClips ahora le pregunta directo a TikTok (API de LIVE, página y datos de la sala) antes de rendirse, y muestra qué respondió cada intento.
- TikTok LIVE: ya no confunde errores con «no está en vivo», tiene plan B (lee la página pública del directo) y muestra lo que responde TikTok/yt-dlp. La pantalla dice «Buscando el directo» en vez de «Buscando el VOD».
- Panel Admin dentro de la app (Ajustes → Admin, `static/admin.js`): usuarios conectados y lo que hacen, crear/revocar/renombrar/renovar keys, aviso a todos, subir APK, dirección pública actual. La contraseña se pone con `smclipsm admin` (variable `SMCLIPS_ADMIN_PASS`); también sirve en la pantalla de entrada (identidad `__admin__`).
- `keys_cli.py` + `smclipsm key|keys|revocar|activar|renovar|borrarkey`: keys desde Termux, sin abrir la app.
- `smclipsm publicar`: enciende el servidor y abre un túnel rápido de Cloudflare (gratis, sin cuenta); guarda la dirección en `data/tunnel_url.txt`. `smclipsm puntero usuario/repo` sube la dirección a GitHub para que la APK la encuentre sola. `smclipsm autoarranque` (Termux:Boot).
- `pc_backend.py`: latido `/api/presence`, `GET /api/admin/users` y `/api/admin/tunnel`, dueño de cada stream (`job["owner"]`), contadores de clips/streams por key, `/llaves` redirige a Ajustes, IP real tras Cloudflare con `SMCLIPS_PROXY=1`, `SMCLIPS_SERVIDOR=1` (no se apaga solo).
- APK: pide/cambia la dirección del servidor (se guarda en el celular), sigue el puntero de GitHub (`pointer_url`), cookies en descargas, firma fija (`smclips-firma.jks`) para instalar encima de la versión anterior.

## v6.4 (móvil)
- `v64.py`: `/api/pc/v64/thumb/<jid>/<i>` (miniatura siempre; clip.py y v61.py la usan en todas las listas), reacción automática (`reaction_trim`, enganchada tras el vigilante), exportaciones persistidas en `data/pending_exports.json` y reanudadas al arrancar, limpieza automática (`/api/pc/v64/cfg|cleanup`), `/api/pc/v64/queue`, `/api/pc/v64/streamers`.
- `v64.js`: menú Más por grupos, Modo Streamer (`#/streamer`), Vista feed (`#/feed`), Limpieza (`#/limpieza`). Maratón: botón Cola y filtro `#/maraton/s:<slug>`.

## v6.3 (móvil)
- Editor CapCut único: todas las rutas `#/editor`, `#/proclip` y el botón Editar abren `static/capcut.html`; Editor Pro quitado de menús.
- Pantallas Original (16:9, cámara arrastrable) + Resultado (9:16) + vista TikTok.
- Línea de tiempo: auto-desplazamiento al arrastrar bordes, pan/zoom, seek al arrastrar.
- Herramienta Superposición (`/api/assets`), palabras rojas (`title_hl`/`title_red`/`title_style`, ahora guardados en `/api/clips`), `/api/emoji`.
- Maratón: `mar=1` exporta a cola, aprueba y vuelve a `#/maraton/r`.
- Íconos de línea; `noemoji.js` en pc.html.

## v6.2.1 (móvil)
- **Fix**: el vigilante guardaba su resultado en `c["voice"]`, que ya usa el motor como número (nivel de voz) → `'>=' not supported between 'dict' and 'int'` al 93 %. Ahora usa `c["vig"]`; umbral de palabra clave corregido (kw va de 0 a 1).
- **Reanudar**: `POST /api/pc/v62/resume/<jid>` relanza `analyze_job` reutilizando el video ya descargado; botón en pantalla de progreso, aviso en Inicio y en «Mis streams».
- **Mis streams** (`#/misstreams`, `GET /api/pc/v62/streams`, `POST /api/pc/v62/purge`): lista todos los streams, reanudar/abrir/borrar de verdad (borra carpeta). «Cancelar» del progreso ahora cancela y borra.

## v6.2 (móvil)
- **Clips de hoy (Kick)**: `v62.kick_today` prueba varios VODs recientes hasta uno reproducible (antes fallaba con el primero en 404). Límite personalizado de clips (1–60).
- **Finales por streamer**: perfiles en Estilo y marca (`v61.profiles`, `/api/pc/v61/profiles...`); `C.append_outro` envuelto + `_OutroProxy` por hilo; sin perfil se usa el final general.
- **Reencuadre inteligente**: `v62.py` escanea el fotograma completo (caras, bordes persistentes, piel, IA opcional), propone cámara + gameplay (`/api/pc/v62/scan/<jid>`); ajuste manual con marcos arrastrables en `capcut.html` (herramienta 🎯), aplicable a todo el stream.
- **Vigilante** (`v62.vigilante`, enganchado en `analyze_job` antes de `dedupe_clips`): clasifica ventanas de 2 s en voz / música / silencio (modulación 3–8 Hz, pausas, variación de volumen y ZCR + palabras por segundo y letra repetida de la transcripción). Baja la nota o descarta clips sin charla; recorta el silencio inicial largo. Ajuste Apagado/Normal/Estricto (`/api/pc/v62/vigilante`, `data/v62.json`).
- **Entrada**: barra de carga real (página, fuentes, imágenes, datos, pantalla) y entra sola al llegar a 100 %.
- No se tocó el Editor Pro (subtítulos): queda para después.

## v6.1 (móvil)
- **Maratón de revisión** (deslizar clip completo: aprobar/descartar, pausa, velocidad, portada, favorito, deshacer, cola de varios streams, aviso «¿Revisar ahora?»); solo los aprobados se renderizan.
- **Modo CapCut** (`static/capcut.html`): subtítulos, filtros, transiciones, efectos, velocidad, estilos y ✨ Magia; vista previa con filtros y subtítulos.
- Estilo por defecto aplicado a los aprobados, reencuadre inteligente (Apagado/Suave/Fuerte), final de marca (texto/colores/logo o archivo propio), compartir directo y ZIP del día, ranking y clip del día, buscar por palabra.
- Motor: modos de velocidad + prueba CPU vs codificador por hardware (h264_mediacodec, con respaldo a CPU), pausa por calor/batería, miniaturas en paralelo, IA que aprende de los deslizamientos, marcador inteligente del Directo, avisos (en la app, notificación Android y termux-notification).
- APK: ya no enciende Termux solo (sin RUN_COMMAND); muestra el comando `smclipsm`; notificaciones, vibración y compartir. versionName 6.1.
- Archivos nuevos: `v61.py`, `static/v61.js`, `static/v61.css`, `static/capcut.html`.

## v6.0 (móvil)
- Títulos por tema («NOMBRE habla sobre X») con control anti-copia; sin IA se arma uno parecido con lo que se oyó.
- Portada con título, perfiles por streamer (hashtags, groserías propias), publicar con un toque, cola de trabajo, limpieza automática, salud del sistema, Qué hay de nuevo.
- Menú «Más» como hoja inferior; soporte sin botón flotante (WhatsApp con versión y pantalla, copiar registro de errores).
- Emojis 3D (Fluent, se descargan al usarse; respaldo Twemoji).
- Entrada más lenta y saltable; el servidor ya no sugiere arranque automático.
- smclipsm: actualizar, volver, reparar (todo), revisar, version, ayuda.

# SmClips · CHANGELOG y plan

Cualquier IA (o persona) que modifique SmClips debe anotar aquí lo nuevo y también en la sección ACTUALIZACIONES de `clip.py`. Nunca borrar entradas.

## v4.28 — 2026-11-14 · Avisos de publicaciones, vista de lista y apagado al terminar (solo PC)
- Avisos en la esquina cuando un clip se **publica**, **falla** una publicación o hay clips **por aprobar** (usa el mismo sistema de avisos de SmClips).
- Clips: botón **Lista** (una fila por clip) y **«Apagar PC al terminar»** (pide confirmación, avisa y se puede cancelar; solo Windows, sin probar en Windows).

## v4.27 — 2026-11-14 · Editor profesional, Redes compacto y efectos de interfaz (solo PC)
- **Editor**: línea de tiempo de varias pistas (Video con onda de audio, Título, Textos, Subtítulos, Audio con marcas de efectos y gancho), regla de tiempo, transporte (inicio, ±1 s, reproducir, final, repetir), acercar/alejar la línea de tiempo y scrub arrastrando sobre cualquier pista.
- **Redes sociales** más compacto: una fila por red con Guía, App y Conectar; cuentas como etiquetas; pestaña **Subida manual** (copiar texto, descargar archivo y abrir la página oficial de cada red, sin conectar nada); guía paso a paso por red, con ayuda para el error de celular de Meta.
- **Efectos de interfaz** (se apagan en Mi cuenta → Apariencia, y con «reducir movimiento» del sistema): luz que sigue al mouse en tarjetas, botones magnéticos, onda al hacer clic, inclinación de miniaturas, entrada escalonada de pantallas, enfoque de cuadrícula, **carrusel curvo** en Inicio y **paleta de comandos Ctrl+K**.
- Archivos nuevos: `static/pc_fx.js`.

## v4.26 — 2026-11-14 · Redes sociales, 3 títulos con IA, estilos, gancho y efectos (solo PC)
- **Redes sociales** (nueva pantalla): YouTube, TikTok, Facebook e Instagram con APIs oficiales, OAuth por usuario, tokens cifrados, cola persistente, programación, aprobación, reintentos, sin duplicados, calendario y estadísticas reales. Sin probar con cuentas reales; ver `docs/REDES_SOCIALES.md`.
- Editor: **3 títulos con IA** según lo que se dice, con palabras clave en rojo; pestañas **Subtítulos** (3 estilos), **Efectos** (gancho, efectos de sonido, seguir la cara, loop suave, barra), **Estilos** (plantillas guardables y por categoría) y **Publicar** (descripción/hashtags por red y archivos TikTok/Reels/Shorts). Atajos 1–9 y «?».
- Clips: «Aplicar estilo…» a los marcados y «Estilo por categoría».
- Archivos nuevos: `pc_extras.py`, `social.py`, `docs/REDES_SOCIALES.md`, `tests/test_social.py`.

## v4.25 — 2026-11-13 · Dos personas, texto y título en el editor, logo nuevo
- **Layout «Dos personas»**: arriba una persona, abajo la otra, título en el medio y la insignia de Kick debajo. La IA lo elige sola cuando detecta dos caras grandes (modo Automático/Inteligente); también se puede elegir a mano en el editor.
- Editor: se puede añadir texto (posición, tamaño, color, fondo, tiempo) y el título se ve en la vista previa tal como saldrá; sale quemado en el clip exportado.
- Botón «Editor Pro» (editor de línea de tiempo) en el menú y en cada clip.
- Logo nuevo centrado en la app, iconos, avisos e instalador (SetupIconFile). Tema azul de marca.
- Lanzador unificado (corregido error de argumentos al abrir sin limpiar perfil).
- Editar videos de YouTube: si el tramo en alta calidad no se puede bajar, el registro ahora dice el motivo real de yt-dlp (y SmClips usa la calidad de análisis). Sin red no pude reproducir el fallo original.

## v4.24 — 2026-11-13 · Pantallas nativas, selección de clips, categorías y atajo del Stream Deck (solo PC)
- Analíticas, Agente IA, Ajustes y Directo ahora son pantallas propias de PC (ya no se ve la interfaz del celular dentro de un marco).
- Clips: cuadro para marcar los buenos (esquina de cada clip), «Marcar todos / Quitar marcas / Invertir» y **«Borrar los no marcados»** (pide confirmación).
- Nuevo stream: elegir tipo (Automático, Juegos, Just Chatting, IRL, Podcast, Reacción). La IA ajusta qué busca; Podcast usa multicámara. Los botones de plataforma (YouTube/Twitch/Kick/TikTok) ya hacen algo.
- Stream Deck: tutorial de 3 pasos antes de conectar, atajo global configurable (Ctrl/Alt/Shift + tecla) y estado del atajo.
- Censura: más de 700 palabras en varios idiomas, variantes tipo f*ck / pu7a / puuuta y una letra mal oída. Ninguna lista llega al 100 %: se puede ampliar en Ajustes.
- El botón de WhatsApp es un círculo que no tapa los botones.

## v4.23 — 2026-11-12 · Avisos en la esquina (solo PC)
- Cuando termina de analizar, exportar o falla algo, sale abajo a la derecha un cuadro semitransparente con el logo de SmClips y dos botones (Ignorar / Ir a revisar). «Ir a revisar» abre la ventana en los clips de ese directo.
- Si no entras a revisar, a los 10 minutos sale «Te quedan clips por revisar» (máximo 3 veces; si abres el trabajo, deja de avisar).
- Los avisos aparecen mientras SmClips está abierto. Si ya hay varios, se apilan.
- Archivos: `windows/smclips_launcher.py`, `app/pc_backend.py`, `app/static/notif_logo.png`.

## v4.22 — 2026-11-12 · Buscar por palabra, puntuación viral, cámara flotante y editor nuevo
- **Buscar clips por palabra** (ej. «westcol, silla gamer»): lee el directo ya procesado y crea clips con ese contexto. Necesita la transcripción completa; si no está, ofrece transcribir ahora (clave de voz gratis de Groq).
- **Puntuación viral** con el motivo, **títulos con 6 opciones** según lo que se dice, **zoom dinámico** (suave/medio/fuerte), **quitar silencios por clip** y **exportar todos los clips en .zip** (con publicar.txt).
- **Nuevo diseño «Cámara flotante»**: gameplay al centro con fondo desenfocado y cámara redondeada encima. Se quitó «solo cámara + fondo negro»: el fondo ahora se elige en el editor (desenfocado, negro, color o transparente .webm).
- El diseño cambia en tiempo real en el editor, y la voz/audio se editan ahí mismo.
- Se quitó el badge de Kick de la Tarjeta (salía con el ID del VOD y tapaba el título). La cámara se ubica sola por detección de caras.
- **Editor de PC**: vista vertical (móvil) a la derecha con vista previa de TikTok. **Editor del celular** nuevo, estilo editor de video profesional (`static/medit.html`).
- Archivos: `cazador.py` (nuevo), `static/lay.js`, `static/medit.html`, `clip.py`, `static/index.html`, PC: `pc.js/pc.css/pc.html`.

## v4.21 — 2026-11-10 · Editor Pro, licencia firmada y build protegido corregido
- **Editor Pro** (`proeditor.py`, `static/pe.html|css|pe_a|pe_b|pe_c.js`, ruta `/pro`; también en la app de celular): timeline multipista (video/audio/texto), preview sincronizado en canvas, paleta Ctrl+K, keyframes con curvas, efectos (color, LUT .cube, chroma key, máscaras, glow, RGB, etc.), 11 transiciones, audio (volumen, EQ, reducción de ruido, quitar silencios), texto y subtítulos (importar SRT / auto-subs), congelar cuadro, velocidad, picture-in-picture, seguimiento (block-matching), proyectos guardables `.json` compatibles entre PC y celular, exportación 480p–4K, 24–60 fps, H.264/H.265, con progreso, ETA, tamaño y cancelar. Exporta con FFmpeg (GPU si hay, con reintento en CPU).
- **Licencia firmada** (`lic_pub.py`, `pc_backend.py`): el servidor firma sus respuestas con RSA; la PC las verifica con la clave pública embebida (no sirve un servidor falso ni borrar líneas), con nonce anti-repetición, id de equipo estable (MachineGuid) y 90 días de gracia con el servidor apagado: quien ya activó sigue entrando, quien no activó no puede, y una respuesta rara del servidor (página de error del túnel) ya no se confunde con «suspendida». Una activación fallida ya no borra una licencia válida. El auto-actualizador no toca `.py/.pyd/.dll/.exe` ni `lic_pub.py`.
- **Build protegido**: estructura plana (`static/`, `modulos/groserias.txt`), lista de módulos embebida (`modulos/_names.py`), la URL del servidor de licencias se fija al compilar (`--server=URL`, `SMCLIPS_LIC_SERVER` o `servidor_licencias.txt`). Se entrega SOLO `SmClipsSetup.exe`.
- Corregido: colores hex cortos (`#000`) rompían la exportación.

## v4.20 — 2026-11-09 · Directo + botón sin lag, podcast automático y protección del motor
- **Modo directo ligero** (`pc_live.py`, activado por defecto en «Directo + botón»): mientras hay directo, el botón SOLO corta y guarda el tramo (casi nada de CPU). Los clips guardados se editan y exportan de uno en uno al pulsar «Desconectar», al pasar 5 min sin video nuevo del directo (se acabó), o con «Procesar ahora». Así no se laguea el juego ni la transmisión mientras se renderiza.
- **El enlace del directo se guarda**: SmClips se reconecta solo al abrirse. «Desconectar» olvida el enlace.
- **«Qué hace la IA» ahora detecta podcast** (`SMART_PROMPT`, `smart_layout`): además de cámara sola / IRL / hablando a cámara (modo Solo cámara) y gameplay + cámara (modo Cámara + Gameplay), si ve dos o más personas cada una en su propia cámara (podcast, entrevista, llamada) usa el layout Multicámara, que ya sigue a quien habla (crece su recuadro) con el sistema de voz existente (`multicam_speakers`).
- Archivos: `clip.py`, `pc_live.py`, `static/pc.js`.

## v4.19 — 2026-11-09 · Interfaz nueva de PC, licencia por key, GPU y más
- **Interfaz nueva** (`static/pc.html|css|js`): menú SmClips «by Neymar cp», Inicio, Nuevo stream (enlace o arrastrar archivo, layout automático por IA, cámara sola con fondo blur o negro), progreso, «Clips de hoy» (YouTube/Twitch/Kick/TikTok), cuadrícula 3×3 / 4×4 con favoritos, etiquetas, cola de exportación (En espera / barra con %), calendario, Mi cuenta. Sin emojis (iconos de línea; la interfaz clásica queda en `/legacy` con `noemoji.js`). Modo oscuro y claro.
- **Editor básico**: recortar, zoom, encuadre vertical, cámara arrastrable (sin renderizar de nuevo hasta exportar), música, título, layout, deshacer y atajos de teclado.
- **Layouts**: la IA decide entre cámara + gameplay y cámara sola; la cámara sola es siempre sin bordes y el cliente elige fondo blur o negro (`solo_style`).
- **Licencia** (`pc_backend.py`): la PC pide una key una sola vez (atada al equipo); si la suspendes desde la app del celular, deja de entrar. Mensajes del administrador y actualización automática.
- **GPU**: los renders de FFmpeg usan NVENC / QuickSync / AMF si se detectan (vuelve solo a CPU si falla) y se pueden hacer varios a la vez.
- **Copia de seguridad automática**, base de groserías ES/EN (`modulos/groserias.txt`), estilos de un clic, botón de soporte por WhatsApp.
- Archivos: `clip.py`, `pc_backend.py`, `modulos/censura.py`, `modulos/groserias.txt`, `static/*`.

## v4.18 — 2026-11-08 · Versión para Windows (.exe con ventana propia)
- **SmClips.exe:** se abre con doble clic (o escribiendo `smclips` en CMD) en su propia ventana, sin barra de navegador, con el mismo editor de siempre pero en pantalla grande. No hace falta instalar Python; FFmpeg y yt-dlp van incluidos. Se arma con `build.bat` (ver `LEEME_WINDOWS.txt`).
- **Comandos:** `smclips` (abrir), `smclips live URL` (grabar un TikTok LIVE), `smclips status | stop | update`. `smclips-cli.exe` hace lo mismo con consola.
- **Datos:** `%APPDATA%\SmClips\data` (no se tocan al actualizar). Clips «de galería» van a `Videos\SmClips`. Con un archivo `portable.txt` junto al .exe todo queda en esa carpeta.
- **Ajustes en `clip.py` para PC:** prioridad baja de FFmpeg con `creationflags` (en Windows `preexec_fn` no existe), `fontfile` de drawtext escapado para rutas `C:\...`, fuentes de `C:\Windows\Fonts`, enlace duro cuando no hay symlink, sin apagado por inactividad, actualizar yt-dlp con `yt-dlp.exe -U`. En Android/Termux todo sigue igual.
- El programa (`app/`) está fuera del .exe: para actualizar a una versión nueva basta reemplazar esa carpeta (o volver a correr `build.bat`).
- Archivos: `clip.py`, `modulos/tiktok_live.py`, `windows/*`.

## v4.17 — 2026-11-08 · Drive «como Kick»
- **Ya no hay que esperar a que se baje el directo completo de Drive.** SmClips pide a Drive su versión liviana del video (la que usa para reproducirlo en el navegador, de 480p o menos) y empieza a analizar con esa, igual que con un VOD de Kick. Los clips se cortan del archivo original por rangos, así que salen en calidad completa sin bajar el original entero.
- Si Drive no tiene versión liviana de ese video (o falta yt-dlp), baja el original completo una sola vez, como en v4.16. Se ve en el registro del trabajo cuál de los dos caminos usó.
- Tip: si no la encuentra, actualiza yt-dlp en Ajustes → Diagnóstico → Actualizar yt-dlp.
- Archivos: `clip.py`, `static/index.html`.

## v4.16 — 2026-11-08 · Links de Google Drive
- **Pega el link de un directo guardado en Drive y SmClips saca los clips.** El archivo debe estar compartido como «Cualquier persona con el vínculo». Se baja completo una sola vez (calidad original, sin recomprimir), con progreso en MB, reanudación si se corta la conexión y aviso si no hay espacio. Después se analiza y se renderiza como un video local, así que los clips salen en la mejor calidad y sin descargas repetidas.
- Mensajes claros si el archivo es privado, no existe o Google limitó las descargas (en ese caso: haz una copia en tu Drive y pega el link de la copia).
- No se admiten carpetas de Drive, solo archivos. Archivos: `clip.py`, `static/index.html`.

## v4.15 — 2026-11-08 · Diseños sin bordes, editor más rápido y revisión que limpia
- **Dos diseños nuevos, ambos sin esquinas redondeadas** (cámara de borde a borde): «Solo cámara · fondo negro, sin bordes» (`solonegro`, modo `solo_negro`) y «Solo cámara · fondo borroso, sin bordes» (`soloblur`, modo `solo_blur`). Título arriba y logo (Kick o del streamer) / URL abajo, igual que «Solo cámara». Se eligen en Diseño, en «Clips de hoy» o como modo fijo de un streamer. El «Solo cámara» de antes (tarjeta redondeada) no cambió.
- **Vista previa del editor más rápida:** sale en 480p y 24 fps, tiene su propia fila (no espera a que termine un «Guardar clip»), la transcripción de cada clip se guarda y se reutiliza (también si recortas dentro del mismo tramo), las decisiones de la IA (diseño inteligente, pantalla doble, reencuadre) se calculan una sola vez y al abrir el editor el clip se transcribe en segundo plano (`/api/warm`). El render final no cambia de calidad.
- **Revisión de clips:** al descartar un clip se cancela su render y se borran su borrador, vista previa y descarga anticipada (`discard_clip_files`); se conserva lo que ya mandaste a la galería y los datos del clip para poder recuperarlo en «Descartados». «Renderizar aprobados» solo renderiza los aprobados y además limpia todo lo que quede de los descartados.
- Archivos: `clip.py`, `static/index.html`.

## v4.14 — 2026-11-03 · OmeTV sin franjas, avisos arriba, música reubicada y diccionario de censura
- **OmeTV sin franjas negras:** las dos cámaras llenan todo el cuadro (streamer arriba, visitante abajo, título en la unión). El logo de Kick va siempre centrado abajo, encima del video. Se recorta la interfaz de OmeTV del video original (`OMETV_CROP` = arriba 7 %, abajo 10 %, izquierda 0 %, derecha 4 %; por clip con `item["ometv_crop"]=[t,b,l,r]`) y un margen de 0.8 % junto al corte para que no se vea la línea divisoria. Multicámara conserva su medida anterior (0.05 / 0.74).
- **Avisos arriba:** un solo sistema (`smToast` y `smDetected` en `smfx.js`): salen debajo de la barra del celular, pequeños, con X, se quitan deslizando de lado o hacia arriba y no se repiten. Ya no tapan la barra de navegación ni el botón de exportar.
- **Botón de música:** ya no flota arriba a la derecha. Está en el encabezado del inicio (junto a «SmClips») y como tarjeta «Música» en Cuenta. El ícono se anima mientras suena.
- **Quitada la vista automática de ~3 s** (zoom + barra) que se disparaba al pasar por las tarjetas. La revisión de clips completos no cambió.
- **Diccionario de censura:** `data/censura_dic.json`, endpoints `/api/censura` y `/api/censura/test`, tarjeta en Cuenta con «Siempre tapar», «Nunca tapar» y caja de prueba. Pendiente: estilo de tapado, corrección a mano, exportar/importar.
- Pendientes del lote: banco de efectos de sonido, marcador en vivo, hashtags que funcionan, ajuste manual del recorte de OmeTV en el editor.

## v4.13 — 2026-11-02 · Intro clásica de vuelta y YouTube en la música
- **Intro «clásica»** (por defecto): la de antes, solo el logo de la app con su movimiento, anillos y barra de carga (una vez por sesión, como siempre). La 3D y la claqueta siguen disponibles en «Sistema en línea → Intro».
- **Música:** nueva fuente **YouTube** (playlists de YouTube y de YouTube Music, canciones completas, con la misma pausa automática al reproducir un clip). **Spotify** explica que las canciones completas exigen sesión Premium iniciada en el navegador y trae un botón para iniciar sesión.

## v4.12 — 2026-11-02 · Intro 3D con el logo de la app y música propia
- **Intro «logo 3D»** (por defecto, `#fx3d`): el logo de la app en una tarjeta con grosor de colores que gira en 3D al entrar y se balancea, tres anillos orbitando (celeste, rosa, amarillo), destellos, fondo de colores que rota, título con degradado animado, barra de carga arcoíris y un destello final que «entra» a la app. Se cambia en «Sistema en línea» (clásica / logo 3D / claqueta / ninguna); toca para saltarla.
- **Música del panel** (`static/smmusic.js`, botón de nota): (1) **Mis canciones**: subes mp3, m4a, ogg, wav o flac y quedan en `data/jukebox/` (lista, anterior/siguiente, aleatorio, volumen, quitar; controles también en la pantalla de bloqueo); (2) **Lo-fi de la app**; (3) **Spotify**: pegas el link de una playlist, álbum o canción y se incrusta el reproductor de Spotify (necesita internet y sesión iniciada en el navegador; sin cuenta suena solo un fragmento de 30 s).
- **Pausa automática:** cuando se reproduce un clip con sonido (tarjetas, revisión, cualquier video) la música se pausa con un fundido y vuelve sola cuando el clip se pausa, termina o se cierra. Los videos sin sonido no la pausan.
- Endpoints: `/api/jukebox` (GET lista, POST sube), `/api/jukebox/delete`, `/jukebox/<archivo>`.

## v4.11 — 2026-11-01 · Revisión por deslizamiento, final de marca, aprende de ti y censura mejorada
- **Revisión a pantalla completa / modo maratón** (`static/smreview.js`, botón «Revisar clips» en el inicio): ves el pedazo del video original completo; derecha = se queda, izquierda = se descarta (nuevo estado `discarded`, recuperable en «Descartados»). Botones, deshacer, sonido, barra para adelantar y contador con tiempo. Al final, «Renderizar aprobados» (`/api/render_approved`) renderiza solo los aprobados. Es el video original con el título encima, no el clip ya terminado.
- **Aprende de ti:** cada deslizamiento se guarda en `data/prefs.json` (categoría, streamer, duración). Los clips se ordenan por nota ajustada con tu gusto (desde 8 deslizamientos) y salen etiquetas «Te suele gustar» / «Sueles descartarlos». Tarjeta «Qué te funciona» con % de aprobados y, con las vistas que anotas en «Publicado», promedio por categoría y mejor hora.
- **Video final opcional:** si pones un video en `static/final_extra.mp4` se pega al final de cada clip renderizado (`append_outro`, tras quitar silencios). Viene apagado.
- **Portada elegible** en la revisión (`/api/cover`), **mejor clip de la semana**, **notas de por qué** (campo `why`), **recordatorios** («hace N días no sacas clips de…», una vez al día), **compartir** (menú del celular con el video adjunto), **intro con tus clips** (miniaturas de la última sesión detrás del logo) y **saludo por hora** (madrugada, días, tardes, noches).
- **Censura** (`modulos/censura.py`): detecta alargadas («puuuta»), partidas por la transcripción («hi jue puta»), frases («hijo de la gran puta») y variantes; ya no tapa «hp», «dick», «cono» ni «perra»/«zorra». El modo estricto del módulo (`strict=True`) cubre las dudosas.
- Recorte de silencios: ya existía (Ajustes → «Quitar silencios»); sigue igual y el final de marca se pega después, sin cortarse.

## v4.10 — 2026-11-01 · Streamers con foto real, intro nueva y música
- **Fila de streamers (inicio):** foto real de Kick (se guarda en `data/avatars/`), un toque abre «Clips de hoy» con el nombre ya escrito y busca solo (recuerda cuántos clips y el modo de cada streamer), pulsación larga abre logo y look. Insignia verde con los clips buenos de hoy, racha de días (confeti en 3, 5, 7, 10, 14, 21, 30, 50, 100), borde y etiqueta LIVE, último VOD («hace 2 h · 3 h 40 min»), botón «+» para agregar por nombre o link, botón «Varios» (hasta 4 a la vez) y orden por uso reciente. El aro toma el color de la foto.
- **Aviso:** cuando un streamer pasa de en directo a terminado sale la barra «terminó su directo» y al tocarla abre «Clips de hoy».
- **Atajos de pantalla:** `manifest.json` trae `shortcuts` con los 4 primeros streamers (mantén presionado el ícono de la app instalada; hay que reinstalarla una vez). También funciona `/?today=nombre`.
- **Anti-doble render:** `start_export()` descarta renders repetidos en la misma petición y reutiliza el que ya está en cola o corriendo con el mismo clip y título; el navegador además ignora el mismo POST de export repetido en 5 s.
- **Intro nueva** (retirada después a favor de la «clásica»).
- **Música opcional** (botón de nota arriba a la derecha, apagada por defecto): suena un lo-fi sintetizado sin archivos; si pones `static/musica.mp3` usa ese.
- Endpoints nuevos: `/api/streamers_status`, `/api/avatar/<slug>`, `/api/streamers/quick`. `/api/home` ahora devuelve datos extra por streamer.

## v4.9 — 2026-11-01 · Clips de 40 s a 5 min e interfaz «clipero»
- **Duración:** `MIN_CLIP_S=40` y `MAX_CLIP_S=300` en `clip.py`. `enforce_len()` corre al final del análisis: alarga con contexto de antes (60 %) y después (40 %) o recorta alrededor del pico; descarta los que el video no deja llegar a 40 s y, si dos clips se pisan, deja el de mejor nota. La IA recibe «mínimo 40 s, máximo 5 min» (`deep_candidates`), `snap_bounds` usa los mismos límites y «Duración típica» va de 40 a 300.
- **Intro nueva (`#fxin`):** claqueta que cierra con destello y subtítulo karaoke; toca para saltarla.
- **Fondo clipero (`static/smfx.css`, `smfx.js`):** cintas de película, pantallas 9:16 con play, chat de stream fantasma, reacciones (corazón, fuego, JAJA), línea de tiempo con corte, marco de cámara con REC, grano y viñeta. Reemplaza los emojis flotantes; se apaga con el interruptor de fondo de Ajustes.
- **120 FPS:** solo se animan `transform` y `opacity`. Medidor de FPS y niveles auto/alto/medio/bajo en «Sistema en línea»; en auto baja el nivel solo si los FPS caen bajo 50. Los 120 dependen de que la pantalla sea de 120 Hz.
- **Barra «clip detectado»** (engancha `smToast`), **cuenta regresiva 3-2-1-REC** antes de «Iniciar creación de clips», **modo directo** (REC pasa a LIVE y el fondo se enciende si hay un TikTok LIVE activo) y **tarjetas que se reproducen solas** (zoom y barra de avance) al quedarse en el centro.
- Pendiente: sonidos opcionales; probar en el celular y ajustar velocidades.

## v4.8 — 2026-10-31 · Miniatura con IA
- **Nuevo `modulos/miniaturas.py` + botón «🖼️ Miniatura»** en cada clip listo.
- **Frases (130):** con IA (si hay clave en Ajustes) se piden 6 frases de 2–5 palabras basadas en lo que pasa en el clip; se **descartan** las que suenan a anuncio («no puedes creer», «impresionante», «épico»…). Sin IA se arman localmente con el título y el tipo de clip. Puedes escribir la tuya o pedir más.
- **Imagen:** mini-render HD de ~3 s del momento clave **sin título, logos, subtítulos ni música** (carril `preview` con `hq=True`), se eligen los 3 mejores cuadros y se componen 3 variantes 1080×1920: **Grande** (contorno grueso), **Caja** (estilo de los títulos) y **Cine** (degradado y viñeta).
- **Contraste automático (131):** el acento se elige de una paleta brillante lo más lejano al tono dominante del cuadro y se oscurece lo justo bajo el texto si el fondo es claro.
- **Vista en tamaño de feed (120):** la miniatura elegida se muestra a 3 tamaños.
- API: `POST /api/thumb/<jid>/<i>` ({phrase, more, fresh}); archivos `mini_*.jpg` en `/api/file`.
- Nota: son imágenes **compuestas** a partir de un cuadro real, no generadas desde cero. Pendiente: formato 16:9 para YouTube y estilos por streamer.
- Descubierto al revisar: los subtítulos karaoke (`caption_style`) ya existían.

## v4.7 — 2026-10-31 · Probable viral, resultados reales y recordatorio de vistas
- **Nuevo `modulos/resultados.py`.** Todo parte de las vistas que anotas en «📤 Publicado».
- **Nota «🔮 Viral» (0–99) por clip, es una ESTIMACIÓN:** parte de la nota de detección, resta por ruido, poco contenido o falta de contexto, y con 5+ clips con vistas la ajusta según el rendimiento real de tu streamer, categoría y duración (escala log para que un clip viral no distorsione). Muestra su razón y su confianza (inicial / media / alta). Por debajo de 35 marca «🔻 Poca chance».
- **Orden «Probable viral»** y casilla «Ocultar los de poca chance».
- **📈 Resultados:** ranking por streamer (promedio, mejor categoría y duración), por categoría, por duración y tus 5 mejores clips.
- **📊 Anotar vistas:** recordatorio a los 2 días (sin dato) y a los 7 (actualizar); chip en el inicio y modal para anotarlas rápido.
- API: `GET /api/results`, `GET /api/views_due`; `/api/home` incluye `views_due`.
- Corrección: en la v4.6 la API no devolvía `published`/`pipeline`/`tags` de cada clip.

## v4.6 — 2026-10-31 · Play real del editor, «Publicado» y botones claros
- **Editor ▶ = clip real:** antes se reproducía el VOD crudo detrás de las capas fijas de la vista previa (se veía parado o duplicado). Ahora ▶ pide un borrador rápido del clip con su layout, título, cámara y textos (`lane "preview"`, `PREVIEWS`, `/api/preview_real/<jid>/<n>`, `/previewfile/<jid>/<n>`) y reproduce ese video. Usa el VOD ya bajado (no descarga en HD), no aparece en la lista de clips ni en la galería, se reutiliza si no cambiaste nada y nunca hay dos videos a la vez.
- **Botón «📤 Publicado»** por clip: menú con TikTok, Facebook, Instagram y YouTube, con campo de **vistas** (base para la nota de «probable viral» y el ranking). Se guarda en `clip["published"]` (`sanitize_published`) y pasa el clip a la etapa «Publicado».
- **Botones con texto:** ✏️ Editar · ✓ Aprobar · 👁 Revisar · ⬇️ Bajar · 📤 Publicar.
- La API de clips ahora expone `published`, `pipeline` y `tags`.
- Probado con FFmpeg y Chromium (Playwright): render de vista previa en tarjeta y split, reproducción, caché y doble toque.

## v4.5 — 2026-10-30 · Clips con sentido, logos por streamer y panel nuevo
**Fase 1 · clips con sentido** (`modulos/sentido.py`)
- Une picos vecinos (<20 s) en un solo clip; el final cierra 1–2 s después del remate (en clips elegidos por la IA solo recorta colas largas de más de 8 s).
- Filtro de ruido falso (alertas, donaciones, sin voz clara) y mínimo de contenido (clips vacíos bajan de nota, salvo chat explotando).
- Puntuación por «historia» (planteamiento, tensión, desenlace) con la curva de volumen; detecta aperturas con «eso», «mira», «¿viste?».
- La IA revisa solo los clips dudosos (menos cuota). Modo «solo los mejores» con umbral (`only_best`, `best_thr`).
- Aprende de tus ✓ y 🚫 (categoría, streamer, voz, chat, palabras, duración). Botón «Mal clip» con motivo y revisión rápida deslizando.
- Razón de cada clip en `why`. Ajuste fino por palabra: `/api/clip_words` y `/api/clip_snap` (necesita clave de voz).

**Look y logos** (`modulos/look_streamer.py`)
- Hasta 4 logos por streamer, arrastrables, con tamaño, opacidad y entrada suave; salen solos en todos sus clips. «Aplicar a todos sus clips».
- Look por tipo de clip (cálido/frío/intenso), viñeta, nitidez, zoom, flash y temblor en el pico. Zona segura de TikTok en la vista previa.

**Fase 2 y 3** (`modulos/manejo.py`)
- Modo batería Auto/Rápido/Ahorro, aviso de espacio, etiqueta de resolución, rehacer en HD solo los de baja calidad, papelera de 24 h, zip, resumen por stream, hashtags por red, duración ideal, metas semanales, cola nocturna, portadas, cola aburrida, groserías antes de exportar, autoprueba de layouts.

**Interfaz**
- Menú inferior de 5 espacios con «Crear» al centro y etiquetas alineadas. Panel principal nuevo (estado, seguir donde quedé, streamers, filtros, razón por clip).

## v4.3.6 — 2026-10-29 · YouTube en HD y Tarjeta sin blur
- Clips de YouTube en alta calidad (`bv*+ba`, tope 1080p) y la plantilla Tarjeta ya no lleva fondo borroso (`CARD_BLUR=False`). Se muestra como «Tarjeta». Se quitó `__pycache__`.

## v4.4 — 2026-10-29 · Layout MULTICÁMARA (estilo OmeTV + bolita)
- Nuevo layout/modo **Multicámara** (`layout "multicam"`): hombre grande arriba, chica grande abajo (como OmeTV, título chico en la unión) y el espectador en una **bolita con aro** arriba a la izquierda. Logo de Kick debajo.
- Cámaras: por clip `item["mc"]` → del directo `job["multicam"]` → IA (`multicam_detect_ai`: la más grande = principal, la de arriba a la derecha = espectador) → `MC_DEFAULT` en `clip.py`.
- Elegible en el modo «Multicámara» y en el diseño del clip. Probado con FFmpeg sobre una captura real.

- **Multicámara+:** en Editar → Diseño (con Multicámara) hay controles nuevos: bolita en cualquiera de las 4 esquinas; intercambiar arriba/abajo y rotar roles (quién va en la bolita); «Que crezca quien habla» (aproximado, por movimiento de la cara) con barra de cuánto crece; nitidez para cámaras chicas. Todo se guarda por clip en `mc_opts`.
- **Títulos:** botones «− Más chico / ＋ Más grande» en Editar → Título (`title_scale`).

## v4.3.5 — 2026-10-27 · Sin efectos + TikTok LIVE de v4.0 + novedades dentro de la app
- **Sin efectos:** ya no se registra ningún efecto, paquete ni estilo Pro (`SIN_EFECTOS = True` en `motor.py`) y el panel ✨ Pro no se carga en la interfaz. Para recuperarlo: `SIN_EFECTOS = False` y volver a añadir `/mods/ui.css` y `/mods/ui.js` en `index()` de `clip.py`.
- Se añadió la entrada «4.3.5» a la lista de novedades de la app (`CHANGELOG` en `static/index.html`).
- Lo demás es igual que v4.3.2 (sin sonidos, exportación para Instagram, Solo cámara, texto estilo CapCut…).
- **TikTok LIVE:** `modulos/tiktok_live.py` es el de v4.0 (el que sí funcionaba), idéntico byte a byte. Se descartan los cambios v4.2.2 y v4.2.3 de ese archivo. No se tocó nada más de TikTok LIVE ni de la pantalla `/live`.

## v4.3 — 2026-10-27 · Sin sonidos, panel Pro más corto y exportación compatible con Instagram
- **Sin efectos de sonido:** quitados los 23 SFX, el «Efecto de sonido en el momento clave», el panel «Poner aquí» y la opción de pitido/tono al tapar groserías (queda solo silencio). `ensure_sfx_pack` ya no genera sonidos y `/api/assets` esconde los `sfx_*`. La música de fondo se queda.
- **Panel ✨ Pro más corto:** lista `QUITADOS` en `motor.py` (el código sigue en `modulos/`, solo no se registra; para recuperar uno, bórralo de la lista). Quedan 37 efectos: todo el color, tapar zona, cámara lenta/rápido/congelar, golpe de zoom, zoom lento, pop de entrada, zoom de salida, fundidos, y de audio: voz clara, quitar ruido, volumen seguro y volumen en un rango.
- **Sin estilos de subtítulos Pro:** módulo `subtitulos_estilos.py` borrado y pestaña «Subtítulos» del panel Pro oculta. Los subtítulos normales del núcleo no se tocaron.
- **Paquetes:** quedan mejora, viral, cine, remate, tiktok_pop y épico (sin los efectos quitados).
- **Exportación compatible con Instagram/Facebook Reels:** H.264 High nivel 4.1 (4.2 si 60 fps), bitrate tope 10 Mbps (antes solo CRF, podía pasar de 20 Mbps), BT.709, audio AAC 44.1 kHz estéreo. Función `ig_video_args()` en `clip.py`, usada en el render principal, el de tarjetas y la pasada de efectos.
- TikTok LIVE y todo lo de TikTok no se tocó.

## v4.2.1 — 2026-10-27 · Logo más pequeño y debajo del video
- El logo (de Kick o del streamer) mide ahora 32% del ancho (tope 45%) y no se corta en los bordes.
- Queda **debajo** del video, con un huequito, en vez de montado encima.

## v4.2 — 2026-10-27 · Solo cámara como CapCut + guía de centrado
- **Video más grande:** en «Solo cámara» el video redondeado ocupa 98% del ancho y 60% del alto (constantes `SOLO_W`, `SOLO_H`, `SOLO_Y` en `clip.py`). La vista previa del editor muestra el fondo borroso y el video redondeado.
- **Título arriba:** centrado, a ~12% del alto (`SOLO_TITLE_C`). Se sigue pudiendo arrastrar y editar el texto.
- **Logo abajo:** centrado justo debajo del video. Usa el logo de Kick (si el streamer está en la lista) o el logo del streamer; su tamaño sale de `logo_size` (0.16 = igual al de Kick). También se puede añadir una imagen como capa.
- **Guía de centrado:** al arrastrar título, textos o imágenes salen líneas azules al centro y se pegan al centro (imán).

## v4.1 — 2026-10-26 · Arreglos: sonidos, video duplicado y editor de texto
- **Efectos de sonido (SFX):** antes «Usar» ponía el efecto como música de fondo en bucle y bajito. Ahora Audio → «＋ Poner aquí» lo coloca en el segundo donde está la línea de tiempo y suena UNA vez (con volumen Bajo/Normal/Fuerte, tiempo editable y botón ▶ para probar). Nuevo ajuste `sfx_list` (hasta 16 por clip) mezclado en `clip.py` con `adelay`+`amix`. Probado con FFmpeg: entran exactamente en los segundos elegidos.
- **Video duplicado:** «Cámara + Gameplay» (y círculo) sin cámara ubicada sacaba el mismo cuadro arriba y abajo. Ahora, si no hay cámara (o la «cámara» es casi todo el cuadro), usa un solo video a pantalla completa y lo avisa en el registro del clip.
- **Texto estilo TikTok/CapCut:** el panel de texto ahora es: caja para escribir, 8 estilos de un toque (Clásico, Meme, Amarillo, Neón, Tarjeta, Caja, Rojo, Suave), colores, tamaño, Arriba/Centro/Abajo, «Cuándo sale» (todo el clip / desde el cabezal / 3 s) y Duplicar/Borrar. Lo avanzado quedó en «Más opciones». Arrastrar con un dedo y pellizcar para el tamaño siguen igual.

## v4.2.2 — 2026-10-27 · TikTok LIVE más robusto
- Caso real: la sesión terminaba con «se corta a los pocos segundos» tras 8 s grabados y 0 partes. La causa no se veía.
- `modulos/tiktok_live.py`: el registro muestra el error real de FFmpeg; método A (FFmpeg + cabeceras de yt-dlp) y, si falla 2 veces, método B (yt-dlp descarga y FFmpeg graba por tubería); mensaje final con el último error.
- Probado con yt-dlp simulado: A falla (404) → cambia a B → graba, parte y analiza con el directo en marcha.

## v4.0 — 2026-10-26 · Modo Pro, TikTok LIVE en vivo y estructura en módulos
**Estructura (antes todo era un solo `clip.py` de ~11 000 líneas / 900 KB)**
- `clip.py` — núcleo (rutas, análisis, render). Ahora ~8 600 líneas; la interfaz salió a `static/index.html`.
- `motor.py` — carga `modulos/*.py`, arma los filtros de FFmpeg y expone `/api/mods/*`.
- `modulos/` — un archivo = una función. Si un módulo falla al cargar se salta y la app sigue.
- `static/` — `index.html` (interfaz), `mods_ui.js/css` (panel ✨ Pro), `live.html`, `live_ui.js/css` (pantalla 🔴 LIVE).
- Comando único: `smclips` (lo instala `instalar.sh`). Subcomandos: `live URL`, `stop`, `status`, `update`, `autostart`.

**Edición Pro (panel ✨ Pro en el editor) — 74 efectos, 10 estilos de subtítulos, 10 paquetes**
- Color y look (23): cine teal, noir, sepia, VHS, retro 80, neón pop, pastel, cyber, noche, soleado, bleach, terror, nitidez, limpiar ruido, grano, viñeta, auto-mejora, brillo, glow, HDR, temperatura, vibrance, hue.
- Movimiento y golpes (15): golpe de zoom, latido, zoom lento, temblor, balanceo, RGB split, glitch, desenfoque, flash, estrobo, invertir, fantasma, pixelar, ojo de pez, estela.
- Velocidad y tiempo (5): cámara lenta, rápido, congelar, rebobinar, rebote. Zonas: censurar zona, espejo.
- Marcos y capas (7): barras de cine, marco, líneas de TV, REC, hora, etiqueta, cuenta regresiva.
- Transiciones (7): fundido entrada/salida, latigazo, glitch de entrada, pop de entrada, zoom de salida, flash de entrada.
- Audio y voz (15): graves, claridad, quitar ruido, eco, reverb, voz aguda/grave, robot, teléfono, bajo el agua, doble voz, quitar siseo, más fuerte, volumen por tramo, trémolo.
- Cada efecto tiene rango «desde–hasta», vista previa de un cuadro y se guarda con el clip (`mods`).
- Seguridad: antes de renderizar, `clip.py` prueba la cadena de filtros en 2 cuadros de juguete; un efecto que ese FFmpeg no soporte se omite (no tumba el clip). La pasada extra (velocidad/zonas) vuelve al clip sin efectos si falla.
- Probado con FFmpeg real: 74 efectos × 3 variantes (completo, con rango, valores extremos) = 222/222 correctos; 10/10 estilos de subtítulos renderizan; exportación completa con 5 efectos a la vez verificada.

**TikTok LIVE (`modulos/tiktok_live.py`) — reemplaza el método de v3.15**
- v3.15 (GPT) bajaba el directo con yt-dlp como UN archivo y lo analizaba recién al final: no daba clips en vivo y si se cortaba se perdía todo.
- Ahora: yt-dlp resuelve la dirección real → FFmpeg graba copiando el stream (sin recodificar) en partes de 3–12 min (`.ts`) con reconexión → cada parte cerrada se convierte en un trabajo normal (mismo análisis, IA, editor y exportación) con 20 s de contexto de la parte anterior → clips en vivo + aviso → termina solo cuando el directo termina.
- Espera si el streamer aún no está en directo (hasta N min). Se detiene solo si queda <1 GB libre. Si el servidor se apaga, la sesión queda «interrumpida» y se puede reanudar.
- Pantalla `/live` + botón 🔴 en el menú + píldora flotante mientras hay un directo activo + trabajo «🔴 LIVE · usuario» en la lista.
- Probado con un directo HLS simulado (grabación, cortes en partes, análisis de cada parte con el directo aún en marcha, fin limpio). NO se pudo probar contra TikTok real desde el entorno de desarrollo (sin yt-dlp ni acceso a TikTok): si TikTok bloquea (403/login/anti-bot) la app lo dice con un mensaje claro.

## Ideas anotadas para próximas versiones (acordadas en la conversación)
- Más filtros/transiciones (glitch, zoom, shake, motion blur), más estilos de subtítulos y títulos, stickers y overlays animados, rampas de velocidad, layouts extra (tres pantallas, reacción, picture-in-picture).
- Quitar fondo, mejora de voz, ecualizador, música automática según el clip.
- Detectores de momentos nuevos (por ejemplo por kills de un juego), plantillas por streamer y por red social, más proveedores de IA, estadísticas y respaldos.
- Chat de TikTok LIVE como señal de momento épico (hoy solo se usa audio/IA).
- Sacar más cosas del string de `clip.py` (OFFLINE_HTML, SW_JS) a `static/`.

## Cómo agregar una función nueva
1. Crea `modulos/mi_cosa.py` con `def register(api): ...` (mira `modulos/extras_pro.py` como ejemplo corto).
2. `api.effect(id, grupo, nombre, icono, descripción, parámetros, vf=… | af=… | graph=… | retime=…)`.
3. Reinicia (`smclips stop && smclips`) o abre `/api/mods/reload`. El panel ✨ Pro lo muestra solo.
4. Anota aquí y en `clip.py` (ACTUALIZACIONES).

## v5.3
- Cortes del directo: se guardan y editan al instante (el modo ligero queda como opción).
- Miniaturas reales en todos los clips (también en los viejos, en segundo plano).
- Editor en celular rediseñado: video arriba, herramientas en fila, panel y línea de tiempo.

## v5.4
- Directo: campo «Título del próximo clip» antes de cortar; si lo escribes, ese título se respeta (la IA no lo cambia). Vacío = la IA lo escribe como antes.

## v5.5
- Todos los cortes se preparan y renderizan a la vez (6 en paralelo; cambia con SMCLIPS_PARALLEL).
- Título de los cortes del directo: se transcribe el clip y la IA escribe un titular relacionado (no copia lo dicho).
- Redes sociales y Directo ajustados para pantalla de celular.

## v5.6
- Menú: «Claves de IA y ajustes» visible en la lista (antes escondido en Mi cuenta).
