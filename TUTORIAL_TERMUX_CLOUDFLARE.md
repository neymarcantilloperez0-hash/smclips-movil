# SmClips Móvil v6.5 · Servidor gratis con Termux + Cloudflare

Todo desde el celular, sin PC, sin tarjeta y sin pagar. Tu celular es el servidor y Cloudflare le da una dirección pública gratis.

## 1. Preparar el servidor (una sola vez)
En Termux:
```
smclipsm actualizar        # si ya tenías SmClips; si no, usa instalar.sh como siempre
smclipsm admin             # te pide tu contraseña de administrador (la del botón Admin)
smclipsm key "Mi nombre" 30   # crea tu primera key, válida 30 días (sin número = sin vencimiento)
```

## 2. Abrirlo a internet
```
smclipsm publicar
```
Te muestra una dirección tipo `https://algo-raro.trycloudflare.com`. Ábrela en el navegador, escribe tu key y listo. Deja Termux abierto (la notificación de Termux debe seguir ahí).

## 3. Keys desde Termux
```
smclipsm key "Nombre" 30   crear
smclipsm keys              ver todas
smclipsm revocar Nombre    quitar acceso
smclipsm activar Nombre
smclipsm renovar Nombre 30
smclipsm borrarkey Nombre
```
También puedes hacerlo en la app: Ajustes → **Admin** → contraseña. Ahí ves quién está conectado, qué hace, creas keys, mandas avisos y subes la APK. Los avisos salen arriba con una ✕ y se cierran solos a los 12 s.

## 4. La APK
1. Sube el proyecto a un repo **privado** de GitHub.
2. Actions → *Build APK* → Run workflow. Escribe en `server_url` tu dirección de Cloudflare (o déjala vacía: la app te la pide al abrir).
3. Descarga la APK desde Artifacts e instálala. Si tenías una versión anterior firmada distinto, desinstálala una vez.

## 5. La dirección cambia cada vez que reinicias
Es normal en los túneles gratis. Dos formas de que la APK la encuentre sola:
- **Manual:** en la APK, botón «Dirección del servidor» y pegas la nueva.
- **Automática (puntero):** crea un repo **público** `usuario/puntero`, y en Termux `smclipsm puntero usuario/puntero`. Cada `smclipsm publicar` sube la dirección nueva a `direccion.txt`. Al compilar la APK pon en `pointer_url` la URL raw de ese archivo.

## 6. Que arranque solo
```
smclipsm autoarranque
```
Instala **Termux:Boot** (F-Droid), ábrelo una vez, y quita la optimización de batería a Termux (Ajustes → Batería → Sin restricciones).

## Si Termux se apaga solo («Process completed (signal 9)»)
Es Android 12 o más matando los procesos de Termux. Dos defensas:
- **Vigilante (ya incluido):** `smclipsm` y `smclipsm publicar` ahora vuelven a encender SmClips solos si Android lo mata. Si lo apagas tú con `smclipsm stop`, no insiste.
- **Quitar el límite de Android (una sola vez, desde el celular, con Wi-Fi):** escribe `smclipsm anticierre` y sigue los pasos (activar *Depuración inalámbrica* en Opciones de desarrollador y pasarle el código). Luego reinicia el celular.
- Ajustes → Aplicaciones → Termux → Batería → **Sin restricciones**, y que la notificación de Termux diga «wake lock held».

## Cosas honestas
- Si el celular se apaga, pierde wifi o Android cierra Termux, el servidor se cae. Déjalo cargando y con wake-lock (`publicar` ya lo activa).
- Cloudflare no garantiza el túnel gratis; si se cae, `smclipsm publicar` otra vez.
- Todos los usuarios comparten la misma biblioteca de clips.
- Si algún día tienes tarjeta y un dominio, se puede cambiar a un túnel con nombre fijo y la dirección ya no cambia.
