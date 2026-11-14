package com.smclips.movil;

import android.app.Activity;
import android.app.DownloadManager;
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
 * y puede encender el servidor de Termux con un toque.
 */
public class MainActivity extends Activity {

    // SmClips Móvil usa el puerto 5050 para no chocar con la app de keys (puerto 5000).
    private static final int PORT = 5050;
    private static final String BASE = "http://127.0.0.1:" + PORT + "/";
    private static final String TERMUX_PERM = "com.termux.permission.RUN_COMMAND";
    private static final int REQ_PERM = 71;
    private static final int REQ_FILE = 72;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private FrameLayout root;
    private WebView web;
    private LinearLayout panel;
    private TextView msg;
    private Button bStart;
    private Button bTermux;

    private boolean serverUp = false;
    private boolean pageLoaded = false;
    private boolean autoTried = false;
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

        web.setDownloadListener((url, ua, cd, mime, len) -> {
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
        });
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

        bStart = makeButton("Encender SmClips", "#2f9bff", Color.WHITE);
        bStart.setOnClickListener(v -> startTermux(true));
        panel.addView(bStart);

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
        boolean termuxInstalled = termuxInstalled();
        if (!termuxInstalled) {
            showPanel("No encuentro Termux. Instálalo desde F-Droid y sigue la guía de SmClips Móvil.");
        } else if (!autoTried) {
            autoTried = true;
            showPanel("Encendiendo SmClips en Termux…");
            startTermux(false);
        } else if (secs < 40) {
            showPanel("Encendiendo SmClips… (" + secs + " s)");
        } else {
            showPanel("SmClips no responde.\nToca «Encender SmClips». Si nunca lo instalaste, abre Termux y corre:  bash instalar.sh");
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

    private void startTermux(boolean manual) {
        if (!termuxInstalled()) {
            Toast.makeText(this, "Termux no está instalado (bájalo de F-Droid).", Toast.LENGTH_LONG).show();
            return;
        }
        try {
            if (Build.VERSION.SDK_INT >= 23 && checkSelfPermission(TERMUX_PERM) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{TERMUX_PERM}, REQ_PERM);
                return;
            }
            Intent i = new Intent("com.termux.RUN_COMMAND");
            i.setClassName("com.termux", "com.termux.app.RunCommandService");
            i.putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/usr/bin/smclipsm");
            i.putExtra("com.termux.RUN_COMMAND_ARGUMENTS", new String[]{"servidor"});
            i.putExtra("com.termux.RUN_COMMAND_WORKDIR", "/data/data/com.termux/files/home");
            i.putExtra("com.termux.RUN_COMMAND_BACKGROUND", true);
            if (Build.VERSION.SDK_INT >= 26) {
                startForegroundService(i);
            } else {
                startService(i);
            }
            since = System.currentTimeMillis();
            showPanel("Encendiendo SmClips en Termux…");
        } catch (SecurityException e) {
            showPanel("Falta un permiso. Abre Termux y corre:\nbash instalar.sh\n(activa «allow-external-apps») y vuelve a abrir esta app.");
        } catch (Exception e) {
            showPanel("No pude encender Termux solo. Ábrelo y escribe:  smclipsm");
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        super.onRequestPermissionsResult(code, perms, res);
        if (code == REQ_PERM) {
            if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) {
                startTermux(true);
            } else {
                showPanel("Sin ese permiso no puedo encender Termux solo. Ábrelo y escribe:  smclipsm");
            }
        }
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
