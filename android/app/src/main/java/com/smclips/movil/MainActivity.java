package com.smclips.movil;

import android.app.Activity;
import android.app.DownloadManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.ContentValues;
import android.content.Context;
import android.os.Vibrator;
import android.provider.MediaStore;
import android.graphics.Typeface;
import java.io.InputStream;
import java.io.OutputStream;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.view.animation.AccelerateDecelerateInterpolator;
import android.view.animation.Animation;
import android.view.animation.ScaleAnimation;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.net.HttpURLConnection;
import java.net.URL;

/**
 * SmClips Móvil: muestra la interfaz de SmClips (que corre dentro de Termux, en este mismo celular)
 * Ya NO enciende Termux solo: igual que la app vieja, tú escribes «smclipsm» en Termux.
 * Esta app solo espera a que el servidor esté encendido y entonces muestra la interfaz.
 */
public class MainActivity extends Activity {

    // SmClips Móvil usa el puerto 5050 para no chocar con la app de keys (puerto 5000).
    private static final int PORT = 5050;
    private static final String BASE = "http://127.0.0.1:" + PORT + "/";
    private static final String CMD = "smclipsm";
    private static final String CH_ID = "smclips_avisos";
    private static final int REQ_NOTI = 73;
    private int notiId = 100;
    private static final int REQ_FILE = 72;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private FrameLayout root;
    private WebView web;
    private LinearLayout panel;
    private TextView msg;
    private Button bCopy;
    private Button bTermux;

    private boolean serverUp = false;
    private boolean pageLoaded = false;
    private boolean checking = false;
    private boolean destroyed = false;
    private int downCount = 0;
    private long since = System.currentTimeMillis();

    private ValueCallback<Uri[]> fileCb;
    private View customView;
    private WebChromeClient.CustomViewCallback customCb;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#070a14"));
        setContentView(root);

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#070a14"));
        root.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setupWeb();
        buildPanel();

        showPanel("Buscando SmClips…");
        tick();
    }

    // ------------------------------------------------------------------ WebView
    private void setupWeb() {
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        s.setLoadWithOverviewMode(false);
        s.setUseWideViewPort(true);
        s.setBuiltInZoomControls(false);
        CookieManager cm = CookieManager.getInstance();
        cm.setAcceptCookie(true);
        cm.setAcceptThirdPartyCookies(web, true); // el reproductor de Kick/Twitch es un iframe de otro sitio
        web.addJavascriptInterface(new Bridge(), "SMAndroid");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, android.webkit.WebResourceRequest r) {
                Uri u = r.getUrl();
                String h = u.getHost() == null ? "" : u.getHost();
                if (h.equals("127.0.0.1") || h.equals("localhost")) {
                    return false;
                }
                // enlaces a otras páginas (WhatsApp, etc.) se abren fuera de la app
                if (r.isForMainFrame()) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, u));
                    } catch (ActivityNotFoundException e) {
                        // nada
                    }
                    return true;
                }
                return false;
            }

            @Override
            public void onReceivedError(WebView v, android.webkit.WebResourceRequest r, android.webkit.WebResourceError e) {
                if (r.isForMainFrame()) {
                    pageLoaded = false;
                    serverUp = false;
                    showPanel("No pude abrir SmClips. Reintentando…");
                }
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) {
                    fileCb.onReceiveValue(null);
                }
                fileCb = cb;
                try {
                    Intent i = p.createIntent();
                    startActivityForResult(i, REQ_FILE);
                } catch (Exception e) {
                    fileCb = null;
                    Toast.makeText(MainActivity.this, "No pude abrir el selector de archivos.", Toast.LENGTH_LONG).show();
                    return false;
                }
                return true;
            }

            @Override
            public void onShowCustomView(View view, CustomViewCallback cb) {
                // pantalla completa del video (reproductor de Kick)
                if (customView != null) {
                    cb.onCustomViewHidden();
                    return;
                }
                customView = view;
                customCb = cb;
                root.addView(view, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
                web.setVisibility(View.GONE);
                getWindow().getDecorView().setSystemUiVisibility(
                        View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
            }

            @Override
            public void onHideCustomView() {
                if (customView == null) {
                    return;
                }
                root.removeView(customView);
                customView = null;
                web.setVisibility(View.VISIBLE);
                getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
                if (customCb != null) {
                    customCb.onCustomViewHidden();
                    customCb = null;
                }
            }
        });

        web.setDownloadListener((url, ua, cd, mime, len) -> startDownload(url, cd, mime));
    }

    private void startDownload(String url, String cd, String mime) {
            try {
                String name = URLUtil.guessFileName(url, cd, mime);
                DownloadManager.Request r = new DownloadManager.Request(Uri.parse(url));
                r.setTitle(name);
                r.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                r.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name);
                ((DownloadManager) getSystemService(DOWNLOAD_SERVICE)).enqueue(r);
                Toast.makeText(this, "Descargando " + name + " en Descargas…", Toast.LENGTH_LONG).show();
            } catch (Exception e) {
                // plan B: abrir en el navegador del celular
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                } catch (Exception e2) {
                    Toast.makeText(this, "No pude descargar el archivo.", Toast.LENGTH_LONG).show();
                }
            }
            }

    /** Funciones que la página de SmClips puede llamar (window.SMAndroid). */
    public class Bridge {
        @JavascriptInterface
        public void keepAwake(final boolean on) {
            ui.post(() -> {
                if (on) {
                    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                } else {
                    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                }
            });
        }

        /** Aviso del sistema (cuando termina un análisis o un render con la app en segundo plano). */
        @JavascriptInterface
        public void notifyUser(final String title, final String text) {
            ui.post(() -> showNoti(title, text));
        }

        @JavascriptInterface
        public void vibrate(final long ms) {
            ui.post(() -> {
                try {
                    Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                    if (v != null) {
                        v.vibrate(Math.max(10, Math.min(ms, 400)));
                    }
                } catch (Exception e) {
                    // nada
                }
            });
        }

        /** Descarga el clip, lo guarda en Movies/SmClips y abre el menú de compartir. */
        @JavascriptInterface
        public void shareFile(final String url, final String title, final String caption) {
            new Thread(() -> doShare(url, title, caption)).start();
        }

        @JavascriptInterface
        public void copyText(final String text) {
            ui.post(() -> copyToClipboard(text));
        }

        @JavascriptInterface
        public void openExternal(final String url) {
            ui.post(() -> {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                } catch (Exception e) {
                    // nada
                }
            });
        }
    }

    // ------------------------------------------------------------------ pantalla de arranque
    private void buildPanel() {
        panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER);
        panel.setBackgroundColor(Color.parseColor("#070a14"));
        int pad = dp(28);
        panel.setPadding(pad, pad, pad, pad);

        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.logo_glyph);
        logo.setAdjustViewBounds(true);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(150), dp(150));
        lp.bottomMargin = dp(6);
        panel.addView(logo, lp);
        ScaleAnimation pulse = new ScaleAnimation(1f, 1.07f, 1f, 1.07f,
                Animation.RELATIVE_TO_SELF, 0.5f, Animation.RELATIVE_TO_SELF, 0.5f);
        pulse.setDuration(1100);
        pulse.setRepeatCount(Animation.INFINITE);
        pulse.setRepeatMode(Animation.REVERSE);
        pulse.setInterpolator(new AccelerateDecelerateInterpolator());
        logo.startAnimation(pulse);

        TextView title = new TextView(this);
        title.setText("SmClips");
        title.setTextColor(Color.WHITE);
        title.setTextSize(30);
        title.setGravity(Gravity.CENTER);
        panel.addView(title);

        msg = new TextView(this);
        msg.setTextColor(Color.parseColor("#b9c1d9"));
        msg.setTextSize(15);
        msg.setGravity(Gravity.CENTER);
        msg.setPadding(0, dp(14), 0, dp(20));
        panel.addView(msg);

        TextView cmd = new TextView(this);
        cmd.setText(CMD);
        cmd.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        cmd.setTextColor(Color.parseColor("#5cc8ff"));
        cmd.setTextSize(22);
        cmd.setGravity(Gravity.CENTER);
        cmd.setBackgroundColor(Color.parseColor("#0e1325"));
        cmd.setPadding(dp(12), dp(14), dp(12), dp(14));
        panel.addView(cmd, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        bCopy = makeButton("Copiar comando", "#2f9bff", Color.WHITE);
        bCopy.setOnClickListener(v -> {
            copyToClipboard(CMD);
            Toast.makeText(this, "Copiado. Pégalo en Termux y dale Enter.", Toast.LENGTH_LONG).show();
        });
        panel.addView(bCopy);

        bTermux = makeButton("Abrir Termux", "#131a30", Color.WHITE);
        bTermux.setOnClickListener(v -> openTermux());
        panel.addView(bTermux);

        Button retry = makeButton("Reintentar", "#131a30", Color.WHITE);
        retry.setOnClickListener(v -> {
            since = System.currentTimeMillis();
            showPanel("Buscando SmClips…");
            check();
        });
        panel.addView(retry);

        root.addView(panel, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    private Button makeButton(String text, String bg, int fg) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(fg);
        b.setBackgroundColor(Color.parseColor(bg));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(52));
        lp.topMargin = dp(10);
        b.setLayoutParams(lp);
        return b;
    }

    private int dp(int v) {
        return (int) (v * getResources().getDisplayMetrics().density + 0.5f);
    }

    private void showPanel(String text) {
        msg.setText(text);
        panel.setVisibility(View.VISIBLE);
        panel.bringToFront();
    }

    // ------------------------------------------------------------------ servidor en Termux
    private void tick() {
        if (destroyed) {
            return;
        }
        check();
        ui.postDelayed(this::tick, 1500);
    }

    private void check() {
        if (checking) {
            return;
        }
        checking = true;
        new Thread(() -> {
            boolean ok = false;
            try {
                HttpURLConnection c = (HttpURLConnection) new URL(BASE + "ping").openConnection();
                c.setConnectTimeout(700);
                c.setReadTimeout(900);
                ok = c.getResponseCode() == 200;
                c.disconnect();
            } catch (Exception e) {
                ok = false;
            }
            final boolean up = ok;
            ui.post(() -> {
                checking = false;
                onCheck(up);
            });
        }).start();
    }

    private void onCheck(boolean up) {
        if (up) {
            downCount = 0;
            if (!pageLoaded) {
                pageLoaded = true;
                web.loadUrl(BASE);
            }
            if (!serverUp || panel.getVisibility() == View.VISIBLE) {
                // el panel se esconde cuando la página ya cargó
                ui.postDelayed(() -> {
                    if (serverUp) {
                        panel.setVisibility(View.GONE);
                    }
                }, 700);
            }
            serverUp = true;
            return;
        }
        downCount++;
        if (serverUp && downCount < 4) {
            return; // un fallo suelto (el celular está ocupado) no tira la pantalla
        }
        serverUp = false;
        long secs = (System.currentTimeMillis() - since) / 1000;
        if (!termuxInstalled()) {
            showPanel("No encuentro Termux. Instálalo desde F-Droid y sigue la guía de SmClips Móvil.");
        } else {
            showPanel("SmClips está apagado.\nAbre Termux y escribe el comando de abajo para encenderlo. Cuando esté listo, esta pantalla se abre sola.");
        }
        if (pageLoaded && !serverUp) {
            pageLoaded = false; // cuando vuelva el servidor, se carga la página otra vez
        }
    }

    private boolean termuxInstalled() {
        try {
            getPackageManager().getPackageInfo("com.termux", 0);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private void openTermux() {
        Intent i = getPackageManager().getLaunchIntentForPackage("com.termux");
        if (i == null) {
            Toast.makeText(this, "Termux no está instalado (bájalo de F-Droid).", Toast.LENGTH_LONG).show();
            return;
        }
        startActivity(i);
    }

    private void copyToClipboard(String t) {
        try {
            ClipboardManager cb = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            cb.setPrimaryClip(ClipData.newPlainText("SmClips", t));
        } catch (Exception e) {
            // nada
        }
    }

    // ------------------------------------------------------------------ avisos y compartir
    private void showNoti(String title, String text) {
        try {
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTI);
                return;
            }
            Notification.Builder nb;
            if (Build.VERSION.SDK_INT >= 26) {
                nm.createNotificationChannel(new NotificationChannel(CH_ID, "Avisos de SmClips", NotificationManager.IMPORTANCE_DEFAULT));
                nb = new Notification.Builder(this, CH_ID);
            } else {
                nb = new Notification.Builder(this);
            }
            Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            int fl = Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT : PendingIntent.FLAG_UPDATE_CURRENT;
            nb.setContentTitle(title == null ? "SmClips" : title).setContentText(text == null ? "" : text)
                    .setSmallIcon(getApplicationInfo().icon).setAutoCancel(true)
                    .setContentIntent(PendingIntent.getActivity(this, 0, open, fl));
            nm.notify(notiId++, nb.build());
        } catch (Exception e) {
            // nada
        }
    }

    private void toastUi(final String t) {
        ui.post(() -> Toast.makeText(MainActivity.this, t, Toast.LENGTH_LONG).show());
    }

    private void doShare(String url, String title, String caption) {
        try {
            if (Build.VERSION.SDK_INT < 29) {
                // Android 9 o menos: se descarga a Descargas y se abre desde ahí
                final String u = url;
                ui.post(() -> startDownload(u, "", "video/mp4"));
                return;
            }
            toastUi("Preparando el clip…");
            HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(4000);
            c.setReadTimeout(60000);
            String name = (title == null || title.trim().isEmpty() ? "clip" : title.replaceAll("[^A-Za-z0-9 _-]", "").trim());
            if (name.isEmpty()) {
                name = "clip";
            }
            name = name + "-" + System.currentTimeMillis() + ".mp4";
            ContentValues cv = new ContentValues();
            cv.put(MediaStore.Video.Media.DISPLAY_NAME, name);
            cv.put(MediaStore.Video.Media.MIME_TYPE, "video/mp4");
            cv.put(MediaStore.Video.Media.RELATIVE_PATH, "Movies/SmClips");
            Uri uri = getContentResolver().insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, cv);
            if (uri == null) {
                throw new Exception("sin destino");
            }
            try (InputStream in = c.getInputStream(); OutputStream out = getContentResolver().openOutputStream(uri)) {
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) {
                    out.write(buf, 0, n);
                }
            }
            c.disconnect();
            final Uri fu = uri;
            final String cap = caption == null ? "" : caption;
            ui.post(() -> {
                copyToClipboard(cap);
                Intent it = new Intent(Intent.ACTION_SEND);
                it.setType("video/mp4");
                it.putExtra(Intent.EXTRA_STREAM, fu);
                it.putExtra(Intent.EXTRA_TEXT, cap);
                it.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivity(Intent.createChooser(it, "Compartir clip"));
                Toast.makeText(MainActivity.this, "Guardado en Películas/SmClips. El texto ya está copiado.", Toast.LENGTH_LONG).show();
            });
        } catch (Exception e) {
            toastUi("No pude compartir el clip: " + e.getMessage());
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == REQ_FILE && fileCb != null) {
            Uri[] r = null;
            if (res == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    int n = data.getClipData().getItemCount();
                    r = new Uri[n];
                    for (int k = 0; k < n; k++) {
                        r[k] = data.getClipData().getItemAt(k).getUri();
                    }
                } else if (data.getData() != null) {
                    r = new Uri[]{data.getData()};
                }
            }
            fileCb.onReceiveValue(r);
            fileCb = null;
        }
    }

    // ------------------------------------------------------------------ ciclo de vida
    @Override
    public void onBackPressed() {
        if (customView != null) {
            web.getWebChromeClient().onHideCustomView();
        } else if (panel.getVisibility() != View.VISIBLE && web.canGoBack()) {
            web.goBack();
        } else {
            moveTaskToBack(true); // no se cierra: SmClips sigue trabajando en Termux
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onPause() {
        web.onPause();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        destroyed = true;
        ui.removeCallbacksAndMessages(null);
        web.destroy();
        super.onDestroy();
    }
}
