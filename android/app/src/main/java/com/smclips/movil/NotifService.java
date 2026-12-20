package com.smclips.movil;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * Avisos con la app en segundo plano (v6.15).
 * Servicio en primer plano que cada 5 s le pregunta al servidor de SmClips (Termux) si hay avisos nuevos
 * (análisis listo, clips exportados, «listo para editar»…) y los muestra como notificación de SmClips.
 * Así llegan aunque estés en WhatsApp u otra app. Solo avisa cuando la app NO está abierta en pantalla.
 * No usa Termux:API, así que el aviso sale con el nombre y el ícono de SmClips.
 */
public class NotifService extends Service {

    private static final String CH_FONDO = "smclips_fondo";
    private static final String CH_AVISOS = "smclips_avisos_v2";
    private static final int ID_FONDO = 41;
    private static final long CADA_MS = 5000;

    private HandlerThread ht;
    private Handler h;
    private volatile boolean corriendo = false;
    private String base = "http://127.0.0.1:5050/";
    private double desde = -1;
    private int notiId = 3000;

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        SharedPreferences sp = getSharedPreferences("smclips_svc", Context.MODE_PRIVATE);
        String b = intent == null ? null : intent.getStringExtra("base");
        if (b == null || b.isEmpty()) {
            b = sp.getString("base", "http://127.0.0.1:5050/");
        } else {
            sp.edit().putString("base", b).apply();
        }
        if (!b.endsWith("/")) {
            b = b + "/";
        }
        if (!b.equals(base)) {
            desde = -1;
        }
        base = b;
        crearCanales();
        ponerPrimerPlano();
        if (!corriendo) {
            corriendo = true;
            ht = new HandlerThread("smclips-avisos");
            ht.start();
            h = new Handler(ht.getLooper());
            h.post(tic);
        }
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        corriendo = false;
        if (h != null) {
            h.removeCallbacksAndMessages(null);
        }
        if (ht != null) {
            ht.quitSafely();
        }
        super.onDestroy();
    }

    private final Runnable tic = new Runnable() {
        @Override
        public void run() {
            if (!corriendo) {
                return;
            }
            try {
                preguntar();
            } catch (Exception e) {
                // sin servidor o sin red: se intenta de nuevo
            }
            if (corriendo && h != null) {
                h.postDelayed(this, CADA_MS);
            }
        }
    };

    private void preguntar() throws Exception {
        String q = base + "api/notifications?since=" + (desde < 0 ? 0 : desde);
        HttpURLConnection c = (HttpURLConnection) new URL(q).openConnection();
        c.setConnectTimeout(3000);
        c.setReadTimeout(6000);
        c.setRequestProperty("X-Lico-App", "1");
        try {
            String ck = android.webkit.CookieManager.getInstance().getCookie(base);      // la misma sesión/clave que usa la app
            if (ck != null && !ck.isEmpty()) {
                c.setRequestProperty("Cookie", ck);
            }
        } catch (Exception e) {
            // sin cookies: se intenta igual
        }
        try {
            if (c.getResponseCode() != 200) {
                return;
            }
            BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), "UTF-8"));
            StringBuilder sb = new StringBuilder();
            String ln;
            while ((ln = r.readLine()) != null) {
                sb.append(ln);
            }
            r.close();
            JSONObject o = new JSONObject(sb.toString());
            double ahora = o.optDouble("now", 0);
            JSONArray items = o.optJSONArray("items");
            if (desde < 0) {
                desde = ahora;           // primera vez: solo se marca «hasta aquí», no se repiten avisos viejos
                return;
            }
            double ultimo = desde;
            if (items != null) {
                for (int i = 0; i < items.length(); i++) {
                    JSONObject n = items.getJSONObject(i);
                    double ts = n.optDouble("ts", 0);
                    if (ts <= desde) {
                        continue;
                    }
                    if (ts > ultimo) {
                        ultimo = ts;
                    }
                    if (!MainActivity.visible) {
                        avisar(n.optString("title", "SmClips"), n.optString("text", ""));
                    }
                }
            }
            desde = Math.max(ultimo, desde);
        } finally {
            c.disconnect();
        }
    }

    private void crearCanales() {
        if (Build.VERSION.SDK_INT < 26) {
            return;
        }
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        NotificationChannel f = new NotificationChannel(CH_FONDO, "SmClips activo", NotificationManager.IMPORTANCE_MIN);
        f.setShowBadge(false);
        nm.createNotificationChannel(f);
        nm.createNotificationChannel(new NotificationChannel(CH_AVISOS, "Avisos de SmClips", NotificationManager.IMPORTANCE_HIGH));
    }

    private PendingIntent abrir() {
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        int fl = Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT : PendingIntent.FLAG_UPDATE_CURRENT;
        return PendingIntent.getActivity(this, 0, open, fl);
    }

    private Notification.Builder constructor(String canal) {
        if (Build.VERSION.SDK_INT >= 26) {
            return new Notification.Builder(this, canal);
        }
        return new Notification.Builder(this);
    }

    private void ponerPrimerPlano() {
        try {
            Notification.Builder nb = constructor(CH_FONDO);
            nb.setContentTitle("SmClips").setContentText("Te aviso cuando terminen tus clips")
                    .setSmallIcon(getApplicationInfo().icon).setOngoing(true).setContentIntent(abrir());
            if (Build.VERSION.SDK_INT < 26) {
                nb.setPriority(Notification.PRIORITY_MIN);
            }
            if (Build.VERSION.SDK_INT >= 29) {
                startForeground(ID_FONDO, nb.build(), ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
            } else {
                startForeground(ID_FONDO, nb.build());
            }
        } catch (Exception e) {
            // si el sistema no deja, igual se intenta avisar
        }
    }

    private void avisar(String titulo, String texto) {
        try {
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                return;
            }
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            Notification.Builder nb = constructor(CH_AVISOS);
            nb.setContentTitle(titulo == null || titulo.isEmpty() ? "SmClips" : titulo).setContentText(texto == null ? "" : texto)
                    .setStyle(new Notification.BigTextStyle().bigText(texto == null ? "" : texto))
                    .setSmallIcon(getApplicationInfo().icon).setAutoCancel(true).setContentIntent(abrir());
            if (Build.VERSION.SDK_INT < 26) {
                nb.setPriority(Notification.PRIORITY_HIGH).setDefaults(Notification.DEFAULT_ALL);
            }
            nm.notify(notiId++, nb.build());
        } catch (Exception e) {
            // nada
        }
    }
}
