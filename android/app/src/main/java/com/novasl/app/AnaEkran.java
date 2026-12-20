package com.novasl.app;

import android.annotation.SuppressLint;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.os.Message;
import android.os.SystemClock;
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.graphics.Insets;
import androidx.core.splashscreen.SplashScreen;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

import com.journeyapps.barcodescanner.ScanContract;
import com.journeyapps.barcodescanner.ScanOptions;

/** Nova Sl: bilgisayardaki Nova Sl motoruna bağlanan Android uygulaması.
 *  Açılış: dönen halka (Android 12+ sistem açılış ekranı), sonra yerel bağlantı ekranı (BaglantiEkrani);
 *  bilgisayara ulaşılınca telefon arayüzü (/m/) WebView'de açılır.
 *  Uzaktan erişim: motor tünel adresini kullanıcıya özel buluşma kanalına İMZALI bırakır; uygulama adres
 *  değişince imzayı doğrulayıp yeni adrese geçer. İmzası tutmayan adrese asla gitmez. */
public class AnaEkran extends AppCompatActivity implements BaglantiEkrani.Dinleyici {
    private static final String VARSAYILAN_BULUSMA = "https://ntfy.sh";
    private static final String YARDIM = "https://github.com/ardarubar/Nova-Sl-Super-Intelligence/blob/main/TELEFON.md";
    private static final int ACIK_ZEMIN = Color.parseColor("#FFFFFF");
    private static final int KOYU_ZEMIN = Color.parseColor("#000000");
    private static final int EN_COK_KAYIT = 8;

    private volatile boolean kesifte = false;
    private FrameLayout kok;
    private WebView web;
    private BaglantiEkrani baslangic;
    private SharedPreferences ayar;
    private ValueCallback<Uri[]> dosyaGeri;
    private boolean sayfaHatasi = false;
    private boolean sayfaYuklu = false;      // WebView'de çalışan bir Nova Sl sayfası var mı
    private int deneme = 0;                  // bağlanma girişimi sayacı: eski girişimlerin sonucu yok sayılır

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
        SplashScreen acilis = SplashScreen.installSplashScreen(this);
        super.onCreate(kayit);
        // Yalnız debug (CI ekran görüntüsü): açılış ekranını verilen süre kadar tut.
        int tut = BuildConfig.DEBUG && getIntent() != null ? getIntent().getIntExtra("acilis_ms", 0) : 0;
        if (tut > 0) {
            long bitis = SystemClock.uptimeMillis() + Math.min(tut, 15000);
            acilis.setKeepOnScreenCondition(() -> SystemClock.uptimeMillis() < bitis);
        }
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        ayar = getSharedPreferences("nova", MODE_PRIVATE);

        kok = new FrameLayout(this);
        kok.setBackgroundColor(KOYU_ZEMIN);
        web = new WebView(this);
        web.setBackgroundColor(KOYU_ZEMIN);
        kok.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        baslangic = new BaglantiEkrani(this, this);
        baslangic.surum(BuildConfig.VERSION_NAME);
        kok.addView(baslangic, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(kok);

        // Kenardan kenara: sistem çubukları ve klavye kadar iç boşluk (yazma kutusu klavyenin altında kalmaz).
        ViewCompat.setOnApplyWindowInsetsListener(kok, (v, ic) -> {
            Insets s = ic.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
            Insets k = ic.getInsets(WindowInsetsCompat.Type.ime());
            v.setPadding(s.left, s.top, s.right, Math.max(s.bottom, k.bottom));
            return WindowInsetsCompat.CONSUMED;
        });
        temaUygula(ayar.getBoolean("koyu", true));
        cubukRengi(true);   // bağlantı ekranı her zaman koyu

        webKur();

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override public void handleOnBackPressed() {
                if (baslangic.getVisibility() == View.VISIBLE) {
                    if (baslangic.elleAcik()) baslangic.elleAc(false);
                    else if (sayfaYuklu) baslangicGizle();          // "Başka bilgisayar" açıldıysa sohbete dön
                    else finish();
                } else if (web.canGoBack()) web.goBack();
                else moveTaskToBack(true);
            }
        });

        kayitlilariCiz();
        String adres = ayar.getString("adres", "");
        if (gelistiriciAdresi(getIntent())) return;
        if (kayit != null && !adres.isEmpty()) { web.restoreState(kayit); baglan(null); }
        else if (!adres.isEmpty()) baglan(adres);
        else baslangic.durumAyarla(BaglantiEkrani.Durum.BOS, null);
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    private void webKur() {
        WebSettings w = web.getSettings();
        w.setJavaScriptEnabled(true);
        w.setDomStorageEnabled(true);
        w.setSupportMultipleWindows(true);
        w.setJavaScriptCanOpenWindowsAutomatically(true);
        w.setMediaPlaybackRequiresUserGesture(true);
        w.setAllowFileAccess(false);
        w.setTextZoom(100);
        w.setUserAgentString(w.getUserAgentString() + " NovaSlApp/2");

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
            public void onPageStarted(WebView v, String url, Bitmap ikon) {
                if (url != null && url.startsWith("http")) sayfaHatasi = false;
            }
            @Override
            public void onPageFinished(WebView v, String url) {
                if (url == null || !url.startsWith("http") || sayfaHatasi) return;
                sayfaYuklu = true;
                kayitGuncelle();
                baslangic.durumAyarla(BaglantiEkrani.Durum.BAGLI, null);
                baslangicGizle();
            }
            @Override
            public void onReceivedError(WebView v, WebResourceRequest istek, WebResourceError hata) {
                if (!istek.isForMainFrame() || !istek.getUrl().toString().startsWith("http")) return;
                sayfaHatasi = true; sayfaYuklu = false;
                kesfet(false);
            }
            @Override
            public boolean onRenderProcessGone(WebView v, android.webkit.RenderProcessGoneDetail ayrinti) {
                // WebView'in çizim süreci çöktü ya da sistem kapattı: uygulama kapanmasın, WebView'i yeniden kur.
                android.util.Log.w("NovaSl", "WebView süreci bitti, çöktü=" + ayrinti.didCrash());
                webYenidenKur();
                return true;
            }
            @Override
            public void onReceivedHttpError(WebView v, WebResourceRequest istek, WebResourceResponse yanit) {
                // eski tünel adresi Cloudflare'de 502/530 döner: yeni adresi bul
                if (istek.isForMainFrame() && yanit.getStatusCode() >= 500) { sayfaHatasi = true; sayfaYuklu = false; kesfet(false); }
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

    }

    /** Çöken WebView'i atıp yenisini kurar ve bilgisayara yeniden bağlanır. */
    private void webYenidenKur() {
        try { kok.removeView(web); web.destroy(); } catch (Exception ignored) { }
        web = new WebView(this);
        web.setBackgroundColor(ayar.getBoolean("koyu", true) ? KOYU_ZEMIN : ACIK_ZEMIN);
        kok.addView(web, 0, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        webKur();
        sayfaYuklu = false;
        String a = ayar.getString("adres", "");
        if (a.isEmpty()) { baslangicGoster(); baslangic.durumAyarla(BaglantiEkrani.Durum.BOS, null); }
        else baglan(a);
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
        if (parca != null && !parca.startsWith("e=") && a.getHost() != null && a.getHost().equals(u.getHost())) {
            if (sayfaYuklu) web.loadUrl(d); else baglan(d);
        } else adresiKullan(d);
        return true;
    }

    // ---------------- bağlantı ----------------

    /** Önce bilgisayara kısa bir yoklama (5 sn), ulaşılırsa sayfayı aç; ulaşılamazsa uzak adresi keşfet. */
    private void baglan(String acilacak) {
        String taban = ayar.getString("adres", "");
        if (taban.isEmpty()) { baslangicGoster(); baslangic.durumAyarla(BaglantiEkrani.Durum.BOS, null); return; }
        final int no = ++deneme;
        baslangicGoster();
        baslangic.durumAyarla(BaglantiEkrani.Durum.BAGLANIYOR, "Bağlanıyor…");
        new Thread(() -> {
            boolean ulasti = yokla(taban);
            runOnUiThread(() -> {
                if (no != deneme || isFinishing()) return;
                if (ulasti) {
                    if (acilacak != null) web.loadUrl(acilacak);
                    else if (sayfaYuklu) { baslangic.durumAyarla(BaglantiEkrani.Durum.BAGLI, null); baslangicGizle(); }
                    else web.loadUrl(taban);
                } else kesfet(false);
            });
        }).start();
    }

    private static boolean yokla(String taban) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(taban).openConnection();
            c.setConnectTimeout(5000); c.setReadTimeout(6000);
            c.setInstanceFollowRedirects(true);
            return c.getResponseCode() < 500;
        } catch (Exception e) {
            return false;
        } finally { if (c != null) c.disconnect(); }
    }

    private void hataGoster() {
        boolean uzak = !ayar.getString("ag", "").isEmpty();
        sayfaYuklu = false;
        baslangicGoster();
        baslangic.durumAyarla(BaglantiEkrani.Durum.HATA, uzak
                ? "PC kapalı veya erişilemiyor"
                : "PC kapalı veya erişilemiyor · aynı Wi-Fi'da mısın?");
    }

    private void baslangicGoster() {
        if (baslangic.getVisibility() != View.VISIBLE) {
            baslangic.setAlpha(0f);
            baslangic.setVisibility(View.VISIBLE);
            baslangic.animate().alpha(1f).setDuration(180).start();
        }
        kayitlilariCiz();
        cubukRengi(true);
    }

    private void baslangicGizle() {
        if (baslangic.getVisibility() != View.VISIBLE) return;
        baslangic.elleAc(false);
        baslangic.animate().alpha(0f).setDuration(260).withEndAction(() -> {
            baslangic.setVisibility(View.GONE);
            baslangic.setAlpha(1f);
        }).start();
        cubukRengi(ayar.getBoolean("koyu", true));
    }

    private void temaUygula(boolean koyu) {
        int renk = koyu ? KOYU_ZEMIN : ACIK_ZEMIN;
        web.setBackgroundColor(renk);
        if (baslangic.getVisibility() != View.VISIBLE) { kok.setBackgroundColor(renk); cubukRengi(koyu); }
    }

    /** Durum ve gezinme çubuğu: koyu zeminde açık simgeler. */
    @SuppressWarnings("deprecation")
    private void cubukRengi(boolean koyu) {
        kok.setBackgroundColor(koyu ? KOYU_ZEMIN : ACIK_ZEMIN);
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        if (android.os.Build.VERSION.SDK_INT >= 29) getWindow().setNavigationBarContrastEnforced(false);
        WindowInsetsControllerCompat c = new WindowInsetsControllerCompat(getWindow(), getWindow().getDecorView());
        c.setAppearanceLightStatusBars(!koyu);
        c.setAppearanceLightNavigationBars(!koyu);
    }

    @Override
    protected void onSaveInstanceState(Bundle d) { super.onSaveInstanceState(d); web.saveState(d); }

    private boolean bizim(Uri u) {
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
            baslangicGoster();
            baslangic.durumAyarla(BaglantiEkrani.Durum.HATA, "Adres anlaşılamadı");
            return;
        }
        String taban = u.getScheme() + "://" + u.getHost();
        if (u.getPort() > 0) taban += ":" + u.getPort();
        else if ("http".equals(u.getScheme())) taban += ":8766";
        taban += "/m/";
        String parca = u.getFragment();
        String n = null, k = null, b = null;
        if (parca != null) {
            Uri p = Uri.parse("x://y/?" + parca);
            n = p.getQueryParameter("n"); k = p.getQueryParameter("k"); b = p.getQueryParameter("b");
        }
        String yeniAnahtar = n != null && k != null ? "ag:" + n : "adres:" + taban;
        SharedPreferences.Editor e = ayar.edit();
        if (!yeniAnahtar.equals(kayitAnahtari())) {
            // başka bir bilgisayar: öncekinin oturumu kayıtlı listede kalır, bu bilgisayar için temiz başla
            kayitGuncelle();
            e.remove("anahtar").remove("ad").remove("ag").remove("sir").remove("bulusma");
            JSONObject eski = kayitBul(yeniAnahtar);
            if (eski != null && n == null) {
                e.putString("anahtar", eski.optString("anahtar")).putString("ad", eski.optString("ad"));
            }
        }
        e.putString("adres", taban);
        if (n != null && k != null) e.putString("ag", n).putString("sir", k)
                .putString("bulusma", b != null && b.startsWith("https://") ? b : VARSAYILAN_BULUSMA);
        e.apply();
        sayfaYuklu = false;
        baglan(parca != null && (parca.startsWith("e=") || parca.startsWith("ekran=")) ? taban + "#" + parca : taban);
    }

    /** Bağlantı koptu: buluşma kanalındaki en yeni geçerli imzalı adrese geç; yoksa bağlantı ekranında hata. */
    private void kesfet(boolean sayfadan) {
        String ag = ayar.getString("ag", ""), sir = ayar.getString("sir", "");
        if (ag.isEmpty() || sir.isEmpty()) {
            runOnUiThread(() -> {
                if (sayfadan && sayfaYuklu) web.evaluateJavascript("kesifte=false;hata('Bilgisayara ulaşılamadı. Bilgisayar açık ve Nova Sl çalışıyor mu?')", null);
                else hataGoster();
            });
            return;
        }
        if (kesifte) return;
        kesifte = true;
        if (!sayfadan) runOnUiThread(() -> baslangic.durumAyarla(BaglantiEkrani.Durum.BAGLANIYOR, "Yeni adres aranıyor…"));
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
                    sayfaYuklu = false;
                    baglan(bulunan + "/m/");
                } else if (sayfadan && sayfaYuklu) {      // adres aynı: sayfada kal, sadece uyar
                    web.evaluateJavascript("kesifte=false;hata('Bilgisayara ulaşılamadı. Bilgisayar açık ve Nova Sl çalışıyor mu?')", null);
                } else {
                    hataGoster();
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

    // ---------------- kayıtlı bilgisayarlar ----------------

    /** Bu bilgisayarın kalıcı kimliği: uzak erişimde buluşma kanalı (tünel adresi değişse de aynı), ev ağında adres. */
    private String kayitAnahtari() {
        String ag = ayar.getString("ag", ""), adres = ayar.getString("adres", "");
        if (!ag.isEmpty()) return "ag:" + ag;
        return adres.isEmpty() ? "" : "adres:" + adres;
    }

    private List<JSONObject> kayitlar() {
        List<JSONObject> l = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(ayar.getString("pcler", "[]"));
            for (int i = 0; i < a.length(); i++) l.add(a.getJSONObject(i));
        } catch (Exception ignored) { }
        return l;
    }

    private JSONObject kayitBul(String k) {
        for (JSONObject o : kayitlar()) if (o.optString("k").equals(k)) return o;
        return null;
    }

    private void kayitlariYaz(List<JSONObject> l) {
        Collections.sort(l, (x, y) -> Long.compare(y.optLong("son"), x.optLong("son")));
        JSONArray a = new JSONArray();
        for (int i = 0; i < Math.min(l.size(), EN_COK_KAYIT); i++) a.put(l.get(i));
        ayar.edit().putString("pcler", a.toString()).apply();
    }

    /** Şu anki bilgisayarı (adres, uzak erişim bilgisi, oturum) kayıtlı listeye yazar / günceller. */
    private void kayitGuncelle() {
        String k = kayitAnahtari();
        if (k.isEmpty()) return;
        List<JSONObject> l = kayitlar();
        JSONObject o = null;
        for (JSONObject x : l) if (x.optString("k").equals(k)) o = x;
        if (o == null) { o = new JSONObject(); l.add(o); }
        try {
            o.put("k", k);
            o.put("adres", ayar.getString("adres", ""));
            o.put("ag", ayar.getString("ag", ""));
            o.put("sir", ayar.getString("sir", ""));
            o.put("bulusma", ayar.getString("bulusma", ""));
            o.put("anahtar", ayar.getString("anahtar", ""));
            String ad = ayar.getString("ad", "");
            if (!ad.isEmpty() || !o.has("ad")) o.put("ad", ad);
            o.put("son", System.currentTimeMillis());
        } catch (Exception ignored) { }
        kayitlariYaz(l);
    }

    private void kayitlilariCiz() {
        if (baslangic != null) baslangic.kayitlilar(kayitlar(), kayitAnahtari());
    }

    // ---------------- BaglantiEkrani.Dinleyici ----------------

    @Override public void qrOku() {
        ScanOptions o = new ScanOptions();
        o.setDesiredBarcodeFormats(ScanOptions.QR_CODE);
        o.setPrompt("Bilgisayardaki QR kodu okut");
        o.setBeepEnabled(false);
        o.setOrientationLocked(false);
        qrOkuyucu.launch(o);
    }

    @Override public void adresGir(String adres) { adresiKullan(adres); }

    @Override public void kayitliyaBaglan(JSONObject pc) {
        if (!pc.optString("k").equals(kayitAnahtari())) kayitGuncelle();
        SharedPreferences.Editor e = ayar.edit()
                .putString("adres", pc.optString("adres"))
                .putString("ag", pc.optString("ag"))
                .putString("sir", pc.optString("sir"))
                .putString("bulusma", pc.optString("bulusma"))
                .putString("anahtar", pc.optString("anahtar"))
                .putString("ad", pc.optString("ad"));
        e.apply();
        sayfaYuklu = false;
        web.loadUrl("about:blank");
        web.clearHistory();
        baglan(pc.optString("adres"));
    }

    @Override public void kayitliyiSil(JSONObject pc) {
        String ad = pc.optString("ad");
        new AlertDialog.Builder(this)
                .setTitle("Listeden kaldırılsın mı?")
                .setMessage((ad.isEmpty() ? "Bu bilgisayar" : ad) + " kayıtlı bilgisayarlardan kaldırılır. Yeniden bağlanmak için QR'ı tekrar okutman gerekir.")
                .setNegativeButton("Vazgeç", null)
                .setPositiveButton("Kaldır", (dlg, w) -> {
                    List<JSONObject> l = kayitlar();
                    List<JSONObject> kalan = new ArrayList<>();
                    for (JSONObject o : l) if (!o.optString("k").equals(pc.optString("k"))) kalan.add(o);
                    kayitlariYaz(kalan);
                    if (pc.optString("k").equals(kayitAnahtari())) suankiniUnut();
                    kayitlilariCiz();
                })
                .show();
    }

    @Override public void tekrarDene() {
        String a = ayar.getString("adres", "");
        sayfaYuklu = false;
        baglan(a.isEmpty() ? null : a);
    }

    @Override public void yardim() { disariAc(Uri.parse(YARDIM)); }

    private void suankiniUnut() {
        ayar.edit().remove("adres").remove("anahtar").remove("ag").remove("sir").remove("bulusma").remove("ad").apply();
        sayfaYuklu = false;
        deneme++;
        web.loadUrl("about:blank");
        web.clearHistory();
        baslangicGoster();
        baslangic.durumAyarla(BaglantiEkrani.Durum.BOS, null);
    }

    // ---------------- sayfa köprüsü (window.NovaApp) ----------------

    private class Kopru {
        @JavascriptInterface public void qrOku() { runOnUiThread(AnaEkran.this::qrOku); }
        @JavascriptInterface public void adresGir(String adres) { runOnUiThread(() -> adresiKullan(adres)); }
        @JavascriptInterface public void tekrarDene() { runOnUiThread(AnaEkran.this::tekrarDene); }
        @JavascriptInterface public boolean uzakVar() { return !ayar.getString("ag", "").isEmpty(); }
        @JavascriptInterface public String anahtar() { return ayar.getString("anahtar", ""); }
        @JavascriptInterface public void anahtarKaydet(String a) {
            if (a == null || a.isEmpty()) ayar.edit().remove("anahtar").apply();
            else ayar.edit().putString("anahtar", a).apply();
            runOnUiThread(AnaEkran.this::kayitGuncelle);
        }
        /** Sayfa bilgisayarın adını bildirir (kayıtlı bilgisayarlar listesinde görünür). */
        @JavascriptInterface public void pcAdi(String ad) {
            if (ad == null) return;
            ayar.edit().putString("ad", ad.length() > 40 ? ad.substring(0, 40) : ad).apply();
            runOnUiThread(AnaEkran.this::kayitGuncelle);
        }
        @JavascriptInterface public void kesfet() { runOnUiThread(() -> AnaEkran.this.kesfet(true)); }
        @JavascriptInterface public void sifirla() {
            runOnUiThread(() -> {
                String k = kayitAnahtari();
                List<JSONObject> kalan = new ArrayList<>();
                for (JSONObject o : kayitlar()) if (!o.optString("k").equals(k)) kalan.add(o);
                kayitlariYaz(kalan);
                suankiniUnut();
            });
        }
        /** Ayarlar → "Bilgisayar değiştir": bağlantı ekranını aç (geri tuşu sohbete döner). */
        @JavascriptInterface public void pcDegistir() {
            runOnUiThread(() -> { kayitGuncelle(); baslangicGoster(); baslangic.durumAyarla(BaglantiEkrani.Durum.BAGLI, null); });
        }
        @JavascriptInterface public String surum() { return BuildConfig.VERSION_NAME; }
        @JavascriptInterface public void tema(boolean koyu) {
            ayar.edit().putBoolean("koyu", koyu).apply();
            runOnUiThread(() -> temaUygula(koyu));
        }
        /** Dokunsal geri bildirim: "hafif" (dokunuş), "onay" (gönderildi), "uyari" (hata / onay isteği). */
        @JavascriptInterface public void dokunus(String tur) {
            runOnUiThread(() -> {
                int t = HapticFeedbackConstants.VIRTUAL_KEY;
                if ("onay".equals(tur)) t = android.os.Build.VERSION.SDK_INT >= 30 ? HapticFeedbackConstants.CONFIRM : HapticFeedbackConstants.CONTEXT_CLICK;
                else if ("uyari".equals(tur)) t = android.os.Build.VERSION.SDK_INT >= 30 ? HapticFeedbackConstants.REJECT : HapticFeedbackConstants.LONG_PRESS;
                web.performHapticFeedback(t);
            });
        }
    }
}
