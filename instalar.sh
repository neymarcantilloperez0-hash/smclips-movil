#!/data/data/com.termux/files/usr/bin/bash
# Instala SmClips Móvil dentro de Termux. Uso (dentro de la carpeta descomprimida):   bash instalar.sh
# NO toca tu app de keys (carpeta ~/smclips, comando «smclips», puerto 5000): esta va en ~/smclips_movil, comando «smclipsm», puerto 5050.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${SMCLIPS_MOVIL_DIR:-$HOME/smclips_movil}"
echo "== SmClips Móvil: instalando en $DEST =="
if command -v pkg >/dev/null 2>&1; then
  pkg update -y >/dev/null 2>&1 || true
  pkg install -y python ffmpeg python-pillow >/dev/null 2>&1 || pkg install -y python ffmpeg || true
  pkg install -y python-numpy >/dev/null 2>&1 || true
fi
pip install -q flask yt-dlp 2>/dev/null || pip install -q --break-system-packages flask yt-dlp || true
pip install -q "yt-dlp[default,curl-cffi]" 2>/dev/null || echo "(aviso: curl-cffi no se instaló; Kick puede pedirlo después: smclipsm update)"
mkdir -p "$DEST"
# actualiza el programa pero NO toca tus datos (data/: clips, ajustes, key)
for f in "$SRC"/app/*; do
  n="$(basename "$f")"
  [ "$n" = "data" ] && continue
  rm -rf "$DEST/$n"; cp -r "$f" "$DEST/$n"
done
mkdir -p "$DEST/data"
BIN="${PREFIX:-$HOME/.local}/bin"; mkdir -p "$BIN"
cp -f "$SRC/smclipsm" "$BIN/smclipsm"; chmod +x "$BIN/smclipsm"
[ -d "$HOME/storage" ] || termux-setup-storage 2>/dev/null || true
echo
echo "✅ Listo."
echo "   Enciende con:   smclipsm        (NO arranca solo: lo escribes tú cada vez. Otros: smclipsm ayuda)"
echo "   Se ve en:       http://127.0.0.1:5050   (la app APK lo abre sola cuando lo enciendes)"
