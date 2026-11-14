# SmClips Móvil v5.0

Es la app de PC (v4.28) adaptada al celular, con **Directo en vivo**: pegas el link de Kick, lo ves y cortas clips con un botón.
Se compone de dos partes:

1. **El motor** corre dentro de Termux (`app/`).
2. **El APK** es la pantalla: abre SmClips y puede encender Termux con un toque (`android/`).

Tu app de keys (`~/smclips`, comando `smclips`, puerto 5000) **no se toca**. Esta usa `~/smclips_movil`, comando `smclipsm`, puerto 5050.

## 1. Instalar el motor en Termux (una vez)
1. Instala Termux desde **F-Droid** (no el de Play Store).
2. Descomprime este ZIP en el celular y entra a la carpeta desde Termux:
   `cd /sdcard/Download/smclips_movil`  (ajusta la ruta; si no ves la carpeta corre antes `termux-setup-storage`)
3. Corre: `bash instalar.sh`
4. Prueba: `smclipsm` y abre `http://127.0.0.1:5050` en Chrome.
5. Al abrirlo, pega la **key** (bloque Servidor + Key), igual que en PC.

Comandos: `smclipsm` (encender), `smclipsm stop`, `smclipsm status`, `smclipsm log`, `smclipsm update` (actualiza yt-dlp; hazlo si Kick falla).

## 2. Compilar el APK con GitHub (lo puede hacer tu amigo)
1. Crea un repositorio nuevo en github.com.
2. Sube **solo las carpetas `android` y `.github`** (en PC: arrastrar y soltar en "Add file → Upload files").
3. Pestaña **Actions** → "Compilar APK de SmClips Móvil" → **Run workflow** (también corre solo al subir).
4. Espera unos 5 minutos. Dentro de la ejecución, abajo en **Artifacts**, descarga `SmClips-Movil-APK` (zip con `app-debug.apk`).
5. Instala el APK en el celular (permite "instalar apps desconocidas"). **Instala Termux antes que el APK.**
6. Primera vez: toca **Encender SmClips** y acepta el permiso de ejecutar comandos en Termux.

Si el APK da error al compilar, copia las últimas líneas rojas del log de la ejecución y mándamelas.

## Usar el directo
1. Abre la app → botón rojo **Directo**.
2. Pega `kick.com/canal` (o solo el nombre) → **Conectar**.
3. Cuando pase algo bueno: **Cortar clip**.
4. Al desconectar (o a los 5 min de terminar el directo) se editan los cortes. Abajo salen con nota y título; la app marca los que conviene subir.
5. **Guardar marcados** los manda a Favoritos; **Tirar los no marcados** va a la papelera (7 días).

Si el reproductor de Kick no carga, toca **Ver desde la app** (unos 20–30 s de retraso).

## Notas
- La app mantiene la pantalla encendida mientras hay un directo conectado.
- Si Kick da error 403/404: `smclipsm update`.
- Probado en mi entorno con un directo simulado; el APK y el reproductor de Kick en el celular quedan por probar contigo.
