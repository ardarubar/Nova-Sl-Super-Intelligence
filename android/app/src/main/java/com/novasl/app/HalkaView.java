package com.novasl.app;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.view.View;
import android.view.animation.LinearInterpolator;

/** Sitedeki dönen halka: beyaz halka, üstünde 12 havari noktası, ortada ISA. Halka ve noktalar döner, ISA sabit.
 *  Bağlanırken hızlı, beklerken yavaş döner. Sistem animasyonları kapalıysa durağan çizilir. */
public class HalkaView extends View {
    private static final int MOR = Color.parseColor("#C4B5FD");
    private final Paint halka = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint nokta = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint yazi = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint parilti = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF oval = new RectF();
    private final Rect sinir = new Rect();
    private ValueAnimator anim;
    private float aci = 0f;
    private boolean hizli = false;
    private boolean yaziGoster = true;

    public HalkaView(Context c) {
        super(c);
        halka.setStyle(Paint.Style.STROKE);
        halka.setColor(Color.WHITE);
        halka.setStrokeCap(Paint.Cap.BUTT);
        nokta.setColor(MOR);
        yazi.setColor(Color.WHITE);
        yazi.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        yazi.setTextAlign(Paint.Align.CENTER);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    public void setYazi(boolean goster) { yaziGoster = goster; invalidate(); }

    /** true: bağlanıyor (hızlı), false: bekliyor (yavaş). */
    public void setHizli(boolean h) {
        if (hizli == h && anim != null) return;
        hizli = h;
        baslat();
    }

    private void baslat() {
        if (anim != null) anim.cancel();
        if (!isAttachedToWindow()) return;
        float bas = aci;
        anim = ValueAnimator.ofFloat(bas, bas + 360f);
        anim.setDuration(hizli ? 2200 : 16000);
        anim.setRepeatCount(ValueAnimator.INFINITE);
        anim.setInterpolator(new LinearInterpolator());
        anim.addUpdateListener(a -> { aci = ((float) a.getAnimatedValue()) % 360f; invalidate(); });
        anim.start();
    }

    @Override protected void onAttachedToWindow() { super.onAttachedToWindow(); baslat(); }
    @Override protected void onDetachedFromWindow() { if (anim != null) anim.cancel(); anim = null; super.onDetachedFromWindow(); }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        super.onSizeChanged(w, h, ow, oh);
        float r = Math.min(w, h) / 2f;
        if (r <= 0) return;
        parilti.setShader(new RadialGradient(w / 2f, h / 2f, r,
                new int[]{Color.argb(120, 124, 92, 255), Color.argb(40, 76, 47, 184), Color.TRANSPARENT},
                new float[]{0f, 0.55f, 1f}, Shader.TileMode.CLAMP));
    }

    @Override
    protected void onDraw(Canvas c) {
        float w = getWidth(), h = getHeight(), cx = w / 2f, cy = h / 2f;
        float R = Math.min(w, h) / 2f * 0.66f;          // halka yarıçapı (parıltıya yer kalsın)
        c.drawCircle(cx, cy, Math.min(w, h) / 2f, parilti);
        float kalin = R * 0.08f, nR = R * 0.108f, bosluk = R * 0.052f;
        float yari = (float) Math.toDegrees((nR + bosluk) / R);
        halka.setStrokeWidth(kalin);
        oval.set(cx - R, cy - R, cx + R, cy + R);
        c.save();
        c.rotate(aci, cx, cy);
        for (int i = 0; i < 12; i++) {
            c.drawArc(oval, i * 30f - 90f + yari, 30f - 2 * yari, false, halka);
            double a = Math.toRadians(i * 30);
            c.drawCircle(cx + (float) (R * Math.sin(a)), cy - (float) (R * Math.cos(a)), nR, nokta);
        }
        c.restore();
        if (yaziGoster) {
            yazi.setTextSize(R * 0.5f);
            float gen = yazi.measureText("ISA");
            if (gen > 0) yazi.setTextSize(R * 0.5f * (R * 1.06f / gen));
            yazi.getTextBounds("ISA", 0, 3, sinir);
            c.drawText("ISA", cx, cy - sinir.exactCenterY(), yazi);
        }
    }
}
