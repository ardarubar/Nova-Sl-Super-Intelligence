package com.novasl.app;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.text.InputType;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONObject;

import java.util.List;

/** Yerel başlangıç / bağlantı ekranı (Grok benzeri, saf siyah): büyük dönen halka, "Nova Sl",
 *  bağlantı durumu ve altta bağlantı denetimleri: QR ile bağlan, adresi elle gir, kayıtlı bilgisayarlar, yardım. */
public class BaglantiEkrani extends FrameLayout {

    public interface Dinleyici {
        void qrOku();
        void adresGir(String adres);
        void kayitliyaBaglan(JSONObject pc);
        void kayitliyiSil(JSONObject pc);
        void tekrarDene();
        void yardim();
    }

    public enum Durum { BOS, BAGLANIYOR, BAGLI, HATA }

    static final int ZEMIN = Color.BLACK;
    static final int YUZEY = Color.parseColor("#141416");
    static final int YUZEY2 = Color.parseColor("#1C1C1F");
    static final int CIZGI = Color.parseColor("#2A2A2E");
    static final int YAZI = Color.parseColor("#F4F4F5");
    static final int SOLUK = Color.parseColor("#A1A1AA");
    static final int SOLUK2 = Color.parseColor("#8B8B94");
    static final int YESIL = Color.parseColor("#34D399");
    static final int KIRMIZI = Color.parseColor("#F87171");
    static final int MOR = Color.parseColor("#C4B5FD");

    private final Dinleyici d;
    private final HalkaView halka;
    private final LinearLayout durumKutu;
    private final View durumNokta;
    private final TextView durumYazi;
    private final TextView tekrar;
    private final TextView kayitBaslik;
    private final LinearLayout kayitListe;
    private final LinearLayout elleKutu;
    private final TextView elleDugme;
    private final EditText adresKutu;
    private final TextView surumYazi;
    private final TextView altYazi;
    private Durum durum = Durum.BOS;

    public BaglantiEkrani(Context c, Dinleyici dinleyici) {
        super(c);
        d = dinleyici;
        setBackgroundColor(ZEMIN);
        setClickable(true);   // alttaki WebView'e dokunuş geçmesin

        ScrollView kaydir = new ScrollView(c);
        kaydir.setFillViewport(true);
        kaydir.setVerticalScrollBarEnabled(false);
        kaydir.setOverScrollMode(OVER_SCROLL_NEVER);
        addView(kaydir, new LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT));

        FrameLayout ortala = new FrameLayout(c);
        kaydir.addView(ortala, new ViewGroup.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.WRAP_CONTENT));

        LinearLayout ic = new LinearLayout(c) {
            @Override protected void onMeasure(int ws, int hs) {   // tablette ortada, en çok 460dp
                int enCok = dp(460);
                if (MeasureSpec.getSize(ws) > enCok) ws = MeasureSpec.makeMeasureSpec(enCok, MeasureSpec.EXACTLY);
                super.onMeasure(ws, hs);
            }
        };
        ic.setOrientation(LinearLayout.VERTICAL);
        ic.setGravity(Gravity.CENTER_HORIZONTAL);
        ic.setPadding(dp(24), dp(20), dp(24), dp(20));
        FrameLayout.LayoutParams icP = new FrameLayout.LayoutParams(LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT);
        icP.gravity = Gravity.CENTER_HORIZONTAL;
        ortala.addView(ic, icP);

        ic.addView(bosluk(c), new LinearLayout.LayoutParams(1, 0, 1f));

        halka = new HalkaView(c);
        int halkaBoy = Math.min(dp(260), (int) (getResources().getDisplayMetrics().heightPixels * 0.30f));
        ic.addView(halka, new LinearLayout.LayoutParams(halkaBoy, halkaBoy));

        TextView baslik = yazi(c, "Nova Sl", 34, YAZI, true);
        baslik.setLetterSpacing(-0.02f);
        baslik.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams bp = sarP(); bp.topMargin = dp(4);
        ic.addView(baslik, bp);

        altYazi = yazi(c, "Bilgisayarındaki ISA ve 12 havari, cebinde.", 16, SOLUK, false);
        altYazi.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams ap = sarP(); ap.topMargin = dp(6);
        ic.addView(altYazi, ap);

        // durum hapı
        durumKutu = new LinearLayout(c);
        durumKutu.setOrientation(LinearLayout.HORIZONTAL);
        durumKutu.setGravity(Gravity.CENTER_VERTICAL);
        durumKutu.setPadding(dp(14), dp(8), dp(16), dp(8));
        durumKutu.setBackground(yuvarlak(YUZEY, CIZGI, 999));
        durumKutu.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        durumNokta = new View(c);
        durumNokta.setBackground(yuvarlak(SOLUK, 0, 999));
        durumKutu.addView(durumNokta, new LinearLayout.LayoutParams(dp(8), dp(8)));
        durumYazi = yazi(c, "", 14, YAZI, false);
        LinearLayout.LayoutParams dy = sarP(); dy.leftMargin = dp(10);
        durumKutu.addView(durumYazi, dy);
        LinearLayout.LayoutParams dk = sarP(); dk.topMargin = dp(20);
        ic.addView(durumKutu, dk);

        tekrar = dugme(c, "Tekrar dene", false);
        LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, dp(48));
        tp.topMargin = dp(12);
        tekrar.setPadding(dp(28), 0, dp(28), 0);
        tekrar.setOnClickListener(v -> { dokun(v); d.tekrarDene(); });
        ic.addView(tekrar, tp);

        ic.addView(bosluk(c), new LinearLayout.LayoutParams(1, 0, 1f));

        kayitBaslik = yazi(c, "Kayıtlı bilgisayarlar", 13, SOLUK2, true);
        kayitBaslik.setAllCaps(true);
        kayitBaslik.setLetterSpacing(0.06f);
        LinearLayout.LayoutParams kb = tamP(LayoutParams.WRAP_CONTENT); kb.topMargin = dp(24); kb.bottomMargin = dp(8);
        kayitBaslik.setPadding(dp(4), 0, 0, 0);
        ic.addView(kayitBaslik, kb);
        kayitListe = new LinearLayout(c);
        kayitListe.setOrientation(LinearLayout.VERTICAL);
        ic.addView(kayitListe, tamP(LayoutParams.WRAP_CONTENT));

        TextView qr = dugme(c, "QR ile bağlan", true);
        qr.setOnClickListener(v -> { dokun(v); d.qrOku(); });
        LinearLayout.LayoutParams qp = tamP(dp(56)); qp.topMargin = dp(18);
        ic.addView(qr, qp);

        elleDugme = dugme(c, "Adresi elle gir", false);
        LinearLayout.LayoutParams ep = tamP(dp(56)); ep.topMargin = dp(10);
        ic.addView(elleDugme, ep);

        elleKutu = new LinearLayout(c);
        elleKutu.setOrientation(LinearLayout.VERTICAL);
        elleKutu.setVisibility(GONE);
        adresKutu = new EditText(c);
        adresKutu.setHint("192.168.1.20:8766 ya da bağlantı adresi");
        adresKutu.setHintTextColor(SOLUK2);
        adresKutu.setTextColor(YAZI);
        adresKutu.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        adresKutu.setSingleLine(true);
        adresKutu.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        adresKutu.setImeOptions(EditorInfo.IME_ACTION_GO);
        adresKutu.setPadding(dp(20), 0, dp(20), 0);
        adresKutu.setBackground(yuvarlak(YUZEY, CIZGI, 999));
        adresKutu.setContentDescription("Bilgisayarın adresi");
        adresKutu.setOnEditorActionListener((v, eylem, olay) -> {
            if (eylem == EditorInfo.IME_ACTION_GO || (olay != null && olay.getKeyCode() == KeyEvent.KEYCODE_ENTER)) { elleBaglan(); return true; }
            return false;
        });
        LinearLayout.LayoutParams akp = tamP(dp(56)); akp.topMargin = dp(10);
        elleKutu.addView(adresKutu, akp);
        TextView baglan = dugme(c, "Bağlan", false);
        baglan.setOnClickListener(v -> { dokun(v); elleBaglan(); });
        LinearLayout.LayoutParams bgp = tamP(dp(52)); bgp.topMargin = dp(10);
        elleKutu.addView(baglan, bgp);
        ic.addView(elleKutu, tamP(LayoutParams.WRAP_CONTENT));
        elleDugme.setOnClickListener(v -> { dokun(v); elleAc(true); });

        TextView yardim = yazi(c, "Nasıl bağlanırım?", 15, SOLUK, false);
        yardim.setGravity(Gravity.CENTER);
        yardim.setMinHeight(dp(48));
        yardim.setPaintFlags(yardim.getPaintFlags() | android.graphics.Paint.UNDERLINE_TEXT_FLAG);
        yardim.setBackground(dalga(Color.TRANSPARENT, 12));
        yardim.setPadding(dp(16), 0, dp(16), 0);
        yardim.setOnClickListener(v -> d.yardim());
        LinearLayout.LayoutParams yp = sarP(); yp.topMargin = dp(10);
        ic.addView(yardim, yp);

        surumYazi = yazi(c, "", 12, SOLUK2, false);
        surumYazi.setGravity(Gravity.CENTER);
        ic.addView(surumYazi, sarP());

        durumAyarla(Durum.BOS, null);
    }

    // ---------- dışarıya açık ----------

    public void surum(String s) { surumYazi.setText("Sürüm " + s); }

    public void durumAyarla(Durum yeni, String mesaj) {
        durum = yeni;
        halka.setHizli(yeni == Durum.BAGLANIYOR);
        tekrar.setVisibility(yeni == Durum.HATA ? VISIBLE : GONE);
        if (yeni == Durum.BOS) { durumKutu.setVisibility(GONE); return; }
        durumKutu.setVisibility(VISIBLE);
        int renk = yeni == Durum.BAGLI ? YESIL : yeni == Durum.HATA ? KIRMIZI : MOR;
        ((GradientDrawable) durumNokta.getBackground()).setColor(renk);
        durumYazi.setText(mesaj != null ? mesaj : yeni == Durum.BAGLI ? "Bağlı" : yeni == Durum.HATA ? "PC kapalı veya erişilemiyor" : "Bağlanıyor…");
        if (yeni == Durum.HATA) durumKutu.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
    }

    public Durum durum() { return durum; }

    public boolean elleAcik() { return elleKutu.getVisibility() == VISIBLE; }

    public void elleAc(boolean ac) {
        elleKutu.setVisibility(ac ? VISIBLE : GONE);
        elleDugme.setVisibility(ac ? GONE : VISIBLE);
        InputMethodManager imm = (InputMethodManager) getContext().getSystemService(Context.INPUT_METHOD_SERVICE);
        if (ac) {
            adresKutu.requestFocus();
            adresKutu.post(() -> { if (imm != null) imm.showSoftInput(adresKutu, InputMethodManager.SHOW_IMPLICIT); });
        } else if (imm != null) imm.hideSoftInputFromWindow(adresKutu.getWindowToken(), 0);
    }

    public void kayitlilar(List<JSONObject> pcler, String suankiAnahtar) {
        kayitListe.removeAllViews();
        kayitBaslik.setVisibility(pcler.isEmpty() ? GONE : VISIBLE);
        for (JSONObject pc : pcler) kayitListe.addView(satir(pc, pc.optString("k").equals(suankiAnahtar)));
    }

    // ---------- iç ----------

    private void elleBaglan() {
        String a = adresKutu.getText().toString().trim();
        if (a.isEmpty()) { adresKutu.setError("Adres gerekli"); return; }
        elleAc(false);
        d.adresGir(a);
    }

    private View satir(JSONObject pc, boolean suanki) {
        Context c = getContext();
        LinearLayout s = new LinearLayout(c);
        s.setOrientation(LinearLayout.HORIZONTAL);
        s.setGravity(Gravity.CENTER_VERTICAL);
        s.setMinimumHeight(dp(68));
        s.setPadding(dp(14), dp(10), dp(16), dp(10));
        s.setBackground(dalga(YUZEY, 20));
        String ad = pc.optString("ad", "");
        String adres = pc.optString("adres", "");
        boolean uzak = !pc.optString("ag", "").isEmpty();
        if (ad.isEmpty()) ad = android.net.Uri.parse(adres).getHost() != null ? android.net.Uri.parse(adres).getHost() : "Bilgisayar";

        TextView harf = yazi(c, ad.substring(0, 1).toUpperCase(new java.util.Locale("tr")), 16, Color.BLACK, true);
        harf.setGravity(Gravity.CENTER);
        harf.setBackground(yuvarlak(MOR, 0, 999));
        s.addView(harf, new LinearLayout.LayoutParams(dp(40), dp(40)));

        LinearLayout orta = new LinearLayout(c);
        orta.setOrientation(LinearLayout.VERTICAL);
        TextView adY = yazi(c, ad, 16, YAZI, true);
        adY.setSingleLine(true); adY.setEllipsize(TextUtils.TruncateAt.END);
        orta.addView(adY);
        long son = pc.optLong("son", 0);
        String alt = (uzak ? "Her yerden · şifreli tünel" : "Ev ağı · " + hostPort(adres)) + (son > 0 ? " · " + zaman(son) : "");
        TextView altY = yazi(c, alt, 13, SOLUK, false);
        altY.setSingleLine(true); altY.setEllipsize(TextUtils.TruncateAt.END);
        orta.addView(altY);
        LinearLayout.LayoutParams op = new LinearLayout.LayoutParams(0, LayoutParams.WRAP_CONTENT, 1f);
        op.leftMargin = dp(14); op.rightMargin = dp(10);
        s.addView(orta, op);

        TextView sag = yazi(c, suanki ? "Son" : "Bağlan", 14, suanki ? Color.BLACK : YAZI, true);
        sag.setGravity(Gravity.CENTER);
        sag.setPadding(dp(14), 0, dp(14), 0);
        sag.setBackground(yuvarlak(suanki ? Color.WHITE : YUZEY2, 0, 999));
        s.addView(sag, new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, dp(34)));

        s.setContentDescription(ad + ", " + alt + ". Bağlanmak için dokun, kaldırmak için basılı tut.");
        s.setOnClickListener(v -> { dokun(v); d.kayitliyaBaglan(pc); });
        s.setOnLongClickListener(v -> { v.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS); d.kayitliyiSil(pc); return true; });
        LinearLayout.LayoutParams sp = tamP(LayoutParams.WRAP_CONTENT); sp.bottomMargin = dp(8);
        s.setLayoutParams(sp);
        return s;
    }

    private static String hostPort(String adres) {
        android.net.Uri u = android.net.Uri.parse(adres);
        if (u.getHost() == null) return adres;
        return u.getHost() + (u.getPort() > 0 ? ":" + u.getPort() : "");
    }

    private static String zaman(long ms) {
        long fark = Math.max(0, System.currentTimeMillis() - ms) / 60000;
        if (fark < 1) return "az önce";
        if (fark < 60) return fark + " dk önce";
        if (fark < 60 * 24) return (fark / 60) + " sa önce";
        return (fark / (60 * 24)) + " gün önce";
    }

    private static void dokun(View v) { v.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY); }

    private View bosluk(Context c) { return new View(c); }

    private LinearLayout.LayoutParams sarP() { return new LinearLayout.LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT); }
    private LinearLayout.LayoutParams tamP(int y) { return new LinearLayout.LayoutParams(LayoutParams.MATCH_PARENT, y); }

    private TextView yazi(Context c, String metin, int sp, int renk, boolean kalin) {
        TextView t = new TextView(c);
        t.setText(metin);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        t.setTextColor(renk);
        t.setTypeface(Typeface.create("sans-serif", kalin ? Typeface.BOLD : Typeface.NORMAL));
        t.setIncludeFontPadding(true);
        return t;
    }

    private TextView dugme(Context c, String metin, boolean birincil) {
        TextView b = yazi(c, metin, 16, birincil ? Color.BLACK : YAZI, true);
        b.setGravity(Gravity.CENTER);
        b.setBackground(birincil ? dalga(Color.WHITE, 999) : dalgaCizgili(YUZEY2, CIZGI, 999));
        b.setClickable(true);
        b.setFocusable(true);
        b.setMinHeight(dp(48));
        b.setContentDescription(metin);
        return b;
    }

    private GradientDrawable yuvarlak(int renk, int cizgi, int yaricap) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(renk);
        g.setCornerRadius(dp(yaricap));
        if (cizgi != 0) g.setStroke(dp(1), cizgi);
        return g;
    }

    private Drawable dalga(int renk, int yaricap) { return dalgaCizgili(renk, 0, yaricap); }

    private Drawable dalgaCizgili(int renk, int cizgi, int yaricap) {
        GradientDrawable maske = yuvarlak(Color.WHITE, 0, yaricap);
        int dalgaRenk = renk == Color.WHITE ? Color.argb(40, 0, 0, 0) : Color.argb(40, 255, 255, 255);
        return new RippleDrawable(ColorStateList.valueOf(dalgaRenk), yuvarlak(renk, cizgi, yaricap), maske);
    }

    private int dp(float v) { return Math.round(v * getResources().getDisplayMetrics().density); }
}
