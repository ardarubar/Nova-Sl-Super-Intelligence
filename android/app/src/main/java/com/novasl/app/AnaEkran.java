package com.novasl.app;

import android.annotation.SuppressLint;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Message;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.core.view.WindowInsetsControllerCompat;
import androidx.appcompat.app.AppCompatActivity;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

import com.journeyapps.barcodescanner.ScanContract;
import com.journeyapps.barcodescanner.ScanOptions;

/** Nova Sl: bilgisayardaki Nova Sl motoruna bağlanan Android kabuğu.
 *  Uzaktan erişim: motor tünel adresini kullanıcıya özel buluşma kanalına İMZALI bırakır; uygulama adres
 *  değişince imzayı doğrulayıp yeni adrese geçer. İmzası tutmayan adrese asla gitmez. */
public class AnaEkran extends AppCompatActivity {
    private static final String BASLANGIC = "file:///android_asset/baslangic.html";
    private static final String VARSAYILAN_BULUSMA = "https://ntfy.sh";
    private volatile boolean kesifte = false;
    private static final int ACIK_ZEMIN = Color.parseColor("#FFFFFF");
    private static final int KOYU_ZEMIN = Color.parseColor("#0F1012");
    private WebView web;
    private SharedPreferences ayar;
    private ValueCallback<Uri[]> dosyaGeri;

    /** Sohbetteki "+" (dosya ekle): WebView'in dosya seçicisi Android'in kendi seçicisini açar. */
    private final ActivityResultLauncher<String> dosyaSecici =
            registerForActivityResult(new ActivityResultContracts.GetMultipleContents(), uris -> {
                if (dosyaGeri != null) {
                    dosyaGeri.onReceiveValue(uris == null || uris.isEmpty() ? null : uris.toArray(new Uri[0]));
                    dosyaGeri = null;
                }
            });

    private final ActivityResultLauncher<ScanOptions> qrOkuyucu =
            registerForActivityResult(new ScanContract(), sonuc -> {
                if (sonuc.getContents() != null) adresiKullan(sonuc.getContents().trim());
            });

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle kayit) {
        super.onCreate(kayit);
        ayar = getSharedPreferences("nova", MODE_PRIVATE);
        web = new WebView(this);
        setContentView(web);
        temaUygula(ayar.getBoolean("koyu", false));

        WebSettings w = web.getSettings();
        w.setJavaScriptEnabled(true);
        w.setDomStorageEnabled(true);
        w.setSupportMultipleWindows(true);
        w.setJavaScriptCanOpenWindowsAutomatically(true);
        w.setMediaPlaybackRequiresUserGesture(true);
        w.setAllowFileAccess(false);
        w.setUserAgentString(w.getUserAgentString() + " NovaSlApp/1");

        web.addJavascriptInterface(new Kopru(), "NovaApp");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest istek) {
                Uri u = istek.getUrl();
                if (bizim(u)) return false;
                disariAc(u);
                return true;
            }
            @Override
            public void onReceivedError(WebView v, WebResourceRequest istek, WebResourceError hata) {
                if (istek.isForMainFrame() && !istek.getUrl().toString().startsWith("file:")) kesfet(false);
            }
            @Override
            public void onReceivedHttpError(WebView v, WebResourceRequest istek, WebResourceResponse yanit) {
                // eski tünel adresi Cloudflare'de 502/530 döner: yeni adresi bul
                if (istek.isForMainFrame() && yanit.getStatusCode() >= 500) kesfet(false);
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> geri, FileChooserParams p) {
                if (dosyaGeri != null) dosyaGeri.onReceiveValue(null);
                dosyaGeri = geri;
                try { dosyaSecici.launch("*/*"); } catch (Exception e) { dosyaGeri = null; return false; }
                return true;
            }
            @Override
            public boolean onCreateWindow(WebView v, boolean dialog, boolean kullanici, Message sonuc) {
                WebView gecici = new WebView(AnaEkran.this);
                gecici.setWebViewClient(new WebViewClient() {
                    @Override
                    public boolean shouldOverrideUrlLoading(WebView g, WebResourceRequest istek) {
                        disariAc(istek.getUrl());
                        g.destroy();
                        return true;
                    }
                });
                ((WebView.WebViewTransport) sonuc.obj).setWebView(gecici);
                sonuc.sendToTarget();
                return true;
            }
        });
        web.setDownloadListener((url, ua, cd, tip, boy) -> disariAc(Uri.parse(url)));

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override public void handleOnBackPressed() {
                if (web.canGoBack()) web.goBack(); else finish();
            }
        });

        String adres = ayar.getString("adres", "");
        if (kayit != null) web.restoreState(kayit);
        else if (!gelistiriciAdresi(getIntent())) web.loadUrl(adres.isEmpty() ? BASLANGIC : adres);
    }

    @Override
    protected void onNewIntent(Intent i) { super.onNewIntent(i); gelistiriciAdresi(i); }

    /** Yalnız debug derlemesi (CI ekran görüntüleri): adb ile verilen eşleşme/ekran adresini açar.
     *  Yayın APK'sında başka bir uygulama telefonu sahte bir adrese yönlendiremesin diye kapalıdır. */
    private boolean gelistiriciAdresi(Intent i) {
        if (!BuildConfig.DEBUG || i == null || i.getData() == null) return false;
        String d = i.getData().toString();
        if (!d.startsWith("http://") && !d.startsWith("https://")) return false;
        Uri u = i.getData(), a = Uri.parse(ayar.getString("adres", ""));
        String parca = u.getFragment();
        if (parca != null && !parca.startsWith("e=") && a.getHost() != null && a.getHost().equals(u.getHost()))
            web.loadUrl(d);
        else adresiKullan(d);
        return true;
    }

    private void temaUygula(boolean koyu) {
        int renk = koyu ? KOYU_ZEMIN : ACIK_ZEMIN;
        web.setBackgroundColor(renk);
        getWindow().setStatusBarColor(renk);
        getWindow().setNavigationBarColor(renk);
        WindowInsetsControllerCompat c = new WindowInsetsControllerCompat(getWindow(), getWindow().getDecorView());
        c.setAppearanceLightStatusBars(!koyu);
        c.setAppearanceLightNavigationBars(!koyu);
    }

    @Override
    protected void onSaveInstanceState(Bundle d) { super.onSaveInstanceState(d); web.saveState(d); }

    private boolean bizim(Uri u) {
        if (u.toString().startsWith(BASLANGIC)) return true;
        Uri a = Uri.parse(ayar.getString("adres", ""));
        return a.getHost() != null && a.getHost().equals(u.getHost()) && a.getPort() == u.getPort();
    }

    private void disariAc(Uri u) {
        try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
    }

    /** QR içeriği ya da elle girilen adres:
     *  https://xxx.trycloudflare.com/m/#e=KOD&n=AG&k=SIR  (her yerden)  ya da  http://IP:8766/m/#e=KOD  (ev ağı) */
    private void adresiKullan(String metin) {
        String s = metin;
        if (!s.startsWith("http://") && !s.startsWith("https://")) s = "http://" + s;
        Uri u = Uri.parse(s);
        if (u.getHost() == null || u.getHost().isEmpty()) {
            web.loadUrl(BASLANGIC + "?hata=2");
            return;
        }
        String taban = u.getScheme() + "://" + u.getHost();
        if (u.getPort() > 0) taban += ":" + u.getPort();
        else if ("http".equals(u.getScheme())) taban += ":8766";
        taban += "/m/";
        SharedPreferences.Editor e = ayar.edit().putString("adres", taban);
        String parca = u.getFragment();
        if (parca != null) {
            Uri p = Uri.parse("x://y/?" + parca);
            String n = p.getQueryParameter("n"), k = p.getQueryParameter("k"), b = p.getQueryParameter("b");
            if (n != null && k != null) e.putString("ag", n).putString("sir", k)
                    .putString("bulusma", b != null && b.startsWith("https://") ? b : VARSAYILAN_BULUSMA);
        }
        e.apply();
        web.loadUrl(parca != null && (parca.startsWith("e=") || parca.startsWith("ekran=")) ? taban + "#" + parca : taban);
    }

    /** Bağlantı koptu: buluşma kanalındaki en yeni geçerli imzalı adrese geç; yoksa hata sayfası. */
    private void kesfet(boolean sayfadan) {
        String ag = ayar.getString("ag", ""), sir = ayar.getString("sir", "");
        if (ag.isEmpty() || sir.isEmpty()) { runOnUiThread(() -> web.loadUrl(BASLANGIC + "?hata=1")); return; }
        if (kesifte) return;
        kesifte = true;
        String bulusma = ayar.getString("bulusma", VARSAYILAN_BULUSMA);
        new Thread(() -> {
            String yeni = null;
            try { yeni = sonAdres(bulusma, ag, sir); } catch (Exception ignored) { }
            final String bulunan = yeni;
            runOnUiThread(() -> {
                kesifte = false;
                String eski = ayar.getString("adres", "");
                if (bulunan != null && !(bulunan + "/m/").equals(eski)) {
                    ayar.edit().putString("adres", bulunan + "/m/").apply();
                    web.loadUrl(bulunan + "/m/");
                } else if (sayfadan) {      // adres aynı: sayfada kal, sadece uyar
                    web.evaluateJavascript("kesifte=false;hata('Bilgisayara ulaşılamadı. Bilgisayar açık ve Nova Sl çalışıyor mu?')", null);
                } else {
                    web.loadUrl(BASLANGIC + "?hata=1");
                }
            });
        }).start();
    }

    private static String sonAdres(String bulusma, String ag, String sir) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(bulusma + "/" + ag + "/json?poll=1&since=all").openConnection();
        c.setConnectTimeout(10000); c.setReadTimeout(15000);
        String enIyi = null; long enYeni = -1;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(c.getInputStream(), StandardCharsets.UTF_8))) {
            for (String satir; (satir = r.readLine()) != null; ) {
                try {
                    JSONObject m = new JSONObject(new JSONObject(satir).optString("message", ""));
                    String u = m.getString("u"); long t = m.getLong("t"); String imza = m.getString("s");
                    if (u.startsWith("https://") && imzaDogru(sir, u + "|" + t, imza) && t > enYeni) { enYeni = t; enIyi = u; }
                } catch (Exception ignored) { }
            }
        } finally { c.disconnect(); }
        return enIyi;
    }

    private static boolean imzaDogru(String sir, String veri, String imza) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(sir.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        byte[] h = mac.doFinal(veri.getBytes(StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder();
        for (byte x : h) sb.append(String.format("%02x", x));
        return MessageDigest.isEqual(sb.toString().getBytes(StandardCharsets.UTF_8), imza.getBytes(StandardCharsets.UTF_8));
    }

    private class Kopru {
        @JavascriptInterface public void qrOku() {
            runOnUiThread(() -> {
                ScanOptions o = new ScanOptions();
                o.setDesiredBarcodeFormats(ScanOptions.QR_CODE);
                o.setPrompt("Bilgisayardaki QR kodu okut");
                o.setBeepEnabled(false);
                o.setOrientationLocked(false);
                qrOkuyucu.launch(o);
            });
        }
        @JavascriptInterface public void adresGir(String adres) {
            runOnUiThread(() -> adresiKullan(adres));
        }
        @JavascriptInterface public void tekrarDene() {
            runOnUiThread(() -> {
                String a = ayar.getString("adres", "");
                web.loadUrl(a.isEmpty() ? BASLANGIC : a);
            });
        }
        @JavascriptInterface public boolean uzakVar() { return !ayar.getString("ag", "").isEmpty(); }
        @JavascriptInterface public String anahtar() { return ayar.getString("anahtar", ""); }
        @JavascriptInterface public void anahtarKaydet(String a) {
            if (a == null || a.isEmpty()) ayar.edit().remove("anahtar").apply();
            else ayar.edit().putString("anahtar", a).apply();
        }
        @JavascriptInterface public void kesfet() { runOnUiThread(() -> AnaEkran.this.kesfet(true)); }
        @JavascriptInterface public void sifirla() {
            runOnUiThread(() -> {
                ayar.edit().remove("adres").remove("anahtar").remove("ag").remove("sir").remove("bulusma").apply();
                web.clearHistory();
                web.loadUrl(BASLANGIC);
            });
        }
        @JavascriptInterface public String surum() { return BuildConfig.VERSION_NAME; }
        @JavascriptInterface public void tema(boolean koyu) {
            ayar.edit().putBoolean("koyu", koyu).apply();
            runOnUiThread(() -> temaUygula(koyu));
        }
    }
}
