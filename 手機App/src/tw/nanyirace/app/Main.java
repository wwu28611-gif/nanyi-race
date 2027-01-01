package tw.nanyirace.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.DialogInterface;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** 把網頁版遊戲包成 App：檔案全在 App 裡，不用網路就能玩（聯機才要網路） */
public class Main extends Activity {
    static final String HOST = "appassets.androidplatform.net", HOME = "https://" + HOST + "/index.html";
    WebView web;
    int gone;
    long goneAt;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Window w = getWindow();
        w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 28) {
            /* 瀏海旁邊也用滿 */
            try {
                WindowManager.LayoutParams p = w.getAttributes();
                p.getClass().getField("layoutInDisplayCutoutMode").setInt(p, 1);
                w.setAttributes(p);
            } catch (Exception e) { /* 沒有就算了 */ }
        }
        make();
    }

    void make() {
        web = new WebView(this);
        web.setBackgroundColor(0xff1b1d20);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setTextZoom(100);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new Files());
        web.addJavascriptInterface(new Bridge(), "NYApp");
        setContentView(web, new ViewGroup.LayoutParams(-1, -1));
        full();
        Matcher m = Pattern.compile("Chrome/(\\d+)").matcher(s.getUserAgentString());
        if (m.find() && Integer.parseInt(m.group(1)) < 80) { old(); return; }
        web.loadUrl(HOME);
    }

    void old() {
        new AlertDialog.Builder(this).setMessage("這支手機的「Android System WebView」太舊，遊戲跑不起來。請到 Play 商店更新它，再重新打開遊戲。")
            .setPositiveButton("去更新", new DialogInterface.OnClickListener() {
                @Override public void onClick(DialogInterface d, int i) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=com.google.android.webview"))); } catch (Exception e) { /* 沒有瀏覽器 */ }
                    finish();
                }
            }).setNegativeButton("關閉", new DialogInterface.OnClickListener() {
                @Override public void onClick(DialogInterface d, int i) { finish(); }
            }).setCancelable(false).show();
    }

    void full() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) full(); }
    @Override protected void onPause() { super.onPause(); if (web != null) web.onPause(); }
    @Override protected void onResume() { super.onResume(); if (web != null) web.onResume(); full(); }

    @Override
    protected void onDestroy() {
        drop();
        super.onDestroy();
    }

    void drop() {
        if (web == null) return;
        ViewGroup p = (ViewGroup) web.getParent();
        if (p != null) p.removeView(web);
        web.destroy();
        web = null;
    }

    /** 比賽中按返回是暫停，選單按返回才離開 */
    @Override
    public void onBackPressed() {
        if (web == null) { finish(); return; }
        web.evaluateJavascript("window.__back?window.__back():0", new ValueCallback<String>() {
            @Override public void onReceiveValue(String v) { if (!"1".equals(v)) finish(); }
        });
    }

    class Files extends WebViewClient {
        final Map<String, String> mime = new HashMap<String, String>();

        Files() {
            String[] t = {"html", "text/html", "js", "text/javascript", "webp", "image/webp", "jpg", "image/jpeg", "png", "image/png", "bin", "application/octet-stream"};
            for (int i = 0; i < t.length; i += 2) mime.put(t[i], t[i + 1]);
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
            Uri u = q.getUrl();
            if (!HOST.equals(u.getHost())) return null;
            String p = u.getPath();
            p = p == null || p.length() < 2 ? "index.html" : p.substring(1);
            String e = p.substring(p.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT), m = mime.get(e);
            Map<String, String> h = new HashMap<String, String>();
            h.put("Cache-Control", "no-store");
            try {
                InputStream in = getAssets().open("game/" + p, 2);
                h.put("Content-Length", String.valueOf(in.available()));
                boolean text = m != null && m.startsWith("text/");
                return new WebResourceResponse(m == null ? "application/octet-stream" : m, text ? "utf-8" : null, 200, "OK", h, in);
            } catch (IOException x) {
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", h, new java.io.ByteArrayInputStream(new byte[0]));
            }
        }

        /* 遊戲以外的網址交給瀏覽器 */
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) { return go(q.getUrl()); }

        @Override
        public boolean shouldOverrideUrlLoading(WebView v, String u) { return go(Uri.parse(u)); }

        boolean go(Uri u) {
            if (HOST.equals(u.getHost())) return false;
            try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { /* 沒有能開的 App */ }
            return true;
        }

        /** 記憶體不夠時系統會殺掉畫面程序。不接住 App 會直接閃退；接住就重開一個，遊戲自己會降一級畫質 */
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            if (v != web) return true;
            drop();
            long now = SystemClock.elapsedRealtime();
            gone = now - goneAt < 120000 ? gone + 1 : 1;
            goneAt = now;
            if (gone > 4) { finish(); return true; }
            make();
            return true;
        }
    }

    class Bridge {
        @JavascriptInterface
        public void share(final String t) {
            runOnUiThread(new Runnable() {
                @Override public void run() {
                    Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, t);
                    startActivity(Intent.createChooser(i, "傳給朋友"));
                }
            });
        }

        /** 照片存進相簿；Android 10 以上不用另外要權限 */
        @JavascriptInterface
        public boolean save(String b64, String name) {
            if (Build.VERSION.SDK_INT < 29) return false;
            ContentResolver r = getContentResolver();
            Uri u = null;
            try {
                ContentValues c = new ContentValues();
                c.put("_display_name", name);
                c.put("mime_type", "image/jpeg");
                c.put("relative_path", "Pictures/南藝賽車大賽");
                u = r.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, c);
                OutputStream o = r.openOutputStream(u);
                try { o.write(Base64.decode(b64, Base64.DEFAULT)); } finally { o.close(); }
                return true;
            } catch (Exception e) {
                if (u != null) r.delete(u, null, null);
                return false;
            }
        }
    }
}
