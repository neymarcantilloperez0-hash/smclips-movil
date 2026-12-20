# SmClips Móvil v6.5

Es la app de PC (v4.28) adaptada al celular, con **Directo en vivo**: pegas el link de Kick, lo ves y cortas clips con un botón.
Se compone de dos partes:

1. **El motor** corre dentro de Termux (`app/`).
2. **El APK** es la pantalla: espera a que enciendas SmClips en Termux y entonces abre la interfaz (`android/`). **No enciende nada solo.**

Tu app de keys (`~/smclips`, comando `smclips`, puerto 5000) **no se toca**. Esta usa `~/smclips_movil`, comando `smclipsm`, puerto 5050.

## Novedades v6.5 · servidor gratis con Cloudflare + panel Admin
- **Panel Admin** en Ajustes → botón «Admin» (usuarios conectados y lo que hacen, keys, avisos, APK).
- **Keys desde Termux:** `smclipsm key "Nombre" 30`, `smclipsm keys`, `smclipsm revocar Nombre`.
- **Abrir a internet gratis:** `smclipsm publicar` (túnel de Cloudflare, sin cuenta ni tarjeta).
- **Compilación** (menú Más → Compilación): los mejores momentos pegados en un video de 1-2 min, con cortes secos, editable.
- Guía completa: **`TUTORIAL_TERMUX_CLOUDFLARE.md`**.

## Novedades v6.4
- Tarjetas con imagen, reacción automática, vista feed, Modo Streamer, cola en la Maratón, reanudar exportaciones, limpieza automática y menú ordenado.

## Novedades v6.3
- Editor CapCut en todos los «Editar» (sin Editor Pro), superposición de logos, línea de tiempo que avanza sola, palabras en rojo a elección, Maratón exporta a pendientes.

## Novedades v6.2.1
- **Reanudar donde iba** si la app se cortó en pleno análisis, y **Mis streams** (Más → Mis streams) para reanudar o borrar de verdad. «Cancelar» ahora también borra.
- Arreglado el error del vigilante al 93 %.

## Novedades v6.2
- **Clips de hoy** ya no falla si el último VOD de Kick no tiene enlace: prueba los anteriores. Puedes poner un número propio de clips (40, 50…).
- **Finales por streamer**: Más → Estilo y marca → «Finales por streamer».
- **Reencuadre inteligente**: en el editor CapCut, herramienta 🎯 Reencuadre (escanea y se ajusta con el dedo).
- **Vigilante de clips**: Estilo y marca → Apagado / Normal / Estricto. Saca clips donde solo suena música o nadie habla.
- **Entrada** con barra de carga real.
- Actualiza con `smclipsm actualizar`. El APK 6.2 se compila igual que antes.
- Sin probar en celular real: Kick en vivo, el escaneo con tus streams, el vigilante con tu audio real (los umbrales se afinan con uso), el APK.

## Novedades v6.1
- **Maratón** (menú Más → Maratón, o la tarjeta en Inicio): derecha aprueba, izquierda descarta y borra, arriba edita, doble toque favorito. Solo lo aprobado se renderiza.
- **Modo CapCut**: botón «✨ Modo CapCut» en cada clip (subtítulos, filtros, efectos, velocidad, estilos).
- **Estilo y marca**: estilo por defecto, reencuadre, final de marca, marcador del Directo.
- **Velocidad**: modos + «Probar la velocidad de mi celular» (útil con Dimensity: compara la CPU con el codificador del chip).
- **Compartir, Ranking y Buscar palabra** en el menú Más.
- Actualiza con `smclipsm actualizar` (queda apagado; vuelve a encender con `smclipsm`). El APK nuevo (6.1) se compila igual que antes.
- Aún sin probar en un celular real: el APK, el codificador por hardware, las notificaciones y el marcador del Directo.

## 1. Instalar el motor en Termux (una vez)
1. Instala Termux desde **F-Droid** (no el de Play Store).
2. Descomprime este ZIP en el celular y entra a la carpeta desde Termux:
   `cd /sdcard/Download/smclips_movil`  (ajusta la ruta; si no ves la carpeta corre antes `termux-setup-storage`)
3. Corre: `bash instalar.sh`
4. Prueba: `smclipsm` y abre `http://127.0.0.1:5050` en Chrome.
5. Al abrirlo, pega la **key** (bloque Servidor + Key), igual que en PC.

Comandos. El servidor **no arranca solo**: lo enciendes tú.
- `smclipsm` enciende · `smclipsm stop` apaga · `smclipsm status` · `smclipsm log` · `smclipsm version`
- `smclipsm actualizar` toma el último `SmClips-Movil...zip` de Descargas, guarda copia, actualiza solo la app (tus clips, ajustes y claves no se tocan) y deja el servidor apagado.
- `smclipsm volver` regresa a la versión anterior · `smclipsm revisar` comprueba que todo esté bien
- `smclipsm reparar` reinstala limpio conservando tus datos · `smclipsm reparar todo` empieza de cero (hace copia antes)
- `smclipsm update` actualiza yt-dlp (hazlo si Kick falla) · `smclipsm ayuda`

## 2. Compilar el APK con GitHub (lo puede hacer tu amigo)
1. Crea un repositorio nuevo en github.com.
2. Sube **solo las carpetas `android` y `.github`** (en PC: arrastrar y soltar en "Add file → Upload files").
3. Pestaña **Actions** → "Compilar APK de SmClips Móvil" → **Run workflow** (también corre solo al subir).
4. Espera unos 5 minutos. Dentro de la ejecución, abajo en **Artifacts**, descarga `SmClips-Movil-APK` (zip con `app-debug.apk`).
5. Instala el APK en el celular (permite "instalar apps desconocidas"). **Instala Termux antes que el APK.**
6. Cada vez: abre Termux y escribe `smclipsm`. La app (que muestra el comando y un botón para copiarlo) abre la interfaz sola cuando el servidor está listo. La primera vez acepta el permiso de notificaciones.

Si el APK da error al compilar, copia las últimas líneas rojas del log de la ejecución y mándamelas.

## Usar el directo
1. Abre la app → botón rojo **Directo**.
2. Pega `kick.com/canal` (o solo el nombre) → **Conectar**.
3. Cuando pase algo bueno: **Cortar clip**.
4. Cada corte se guarda y se edita al instante (aparece en Clips). Si el celular se calienta, activa «Modo ligero» para editarlos al terminar. Abajo salen con nota y título; la app marca los que conviene subir.
5. **Guardar marcados** los manda a Favoritos; **Tirar los no marcados** va a la papelera (7 días).

Si el reproductor de Kick no carga, toca **Ver desde la app** (unos 20–30 s de retraso).

## Notas
- La app mantiene la pantalla encendida mientras hay un directo conectado.
- Si Kick da error 403/404: `smclipsm update`.
- Probado en mi entorno con un directo simulado; el APK y el reproductor de Kick en el celular quedan por probar contigo.
