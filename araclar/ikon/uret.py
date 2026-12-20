"""Nova Sl uygulama simgesi üreticisi: sitedeki dönen halka + ortada ISA.

Tek kaynak bu dosya. Çıktılar:
  android/app/src/main/res/drawable/ic_launcher_on.xml        (uyarlanabilir simge ön katman, 108dp)
  android/app/src/main/res/drawable/ic_launcher_arka.xml      (arka katman: siyah + hafif mor parıltı)
  android/app/src/main/res/drawable/ic_launcher_tek.xml       (Android 13 temalı simge, tek renk)
  android/app/src/main/res/drawable/acilis_halka.xml          (açılış ekranı: dönen halka, AnimatedVectorDrawable)
  android/app/src/main/res/mipmap-*/ic_launcher(_round).png   (Android 7.x için eski tip simgeler)
  motor/arayuz/mobil/ikon.svg, ikon-192.png, ikon-512.png      (telefon web arayüzü)
  site/logo.png, site/favicon.png, docs/play-store/ikon-512.png, docs/play-store/tanitim-1024x500.png

Çalıştırma (geliştirici makinesinde, bir kez):  pip install cairosvg pillow  ;  python araclar/ikon/uret.py
"ISA" harfleri Inter Display Bold'dan (SIL OFL) çıkarılmış yol verisidir; yazı tipi gerekmez.
"""
import io
import math
import os

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- geometri (108 birimlik uyarlanabilir simge tuvali; güvenli bölge merkezden 33 birim) ----
M = 54.0          # merkez
R = 25.0          # halka yarıçapı
CIZGI = 2.0       # halka kalınlığı
NOKTA = 2.7       # havari noktası yarıçapı
BOSLUK = 1.3      # nokta ile halka arasındaki boşluk
MOR = "#C4B5FD"   # sitedeki havari noktası rengi
BEYAZ = "#FFFFFF"


def _isa_yolu():
    p = os.path.join(HERE, "isa_yol.txt")
    with open(p, encoding="utf-8") as f:
        return f.read().strip()


def yaylar():
    """Halkayı 12 yaya böler (noktaların çevresinde boşluk): her yay ayrı bir dolu yol (kalın yay)."""
    yol = []
    yari = (NOKTA + BOSLUK) / R            # radyan: noktanın çevresinde bırakılan boşluğun yarısı
    ri, rd = R - CIZGI / 2, R + CIZGI / 2
    for i in range(12):
        a0 = math.radians(i * 30) + yari
        a1 = math.radians((i + 1) * 30) - yari
        def n(r, a):
            return M + r * math.sin(a), M - r * math.cos(a)
        x0, y0 = n(rd, a0); x1, y1 = n(rd, a1); x2, y2 = n(ri, a1); x3, y3 = n(ri, a0)
        yol.append(f"M{x0:.3f},{y0:.3f}A{rd},{rd} 0 0,1 {x1:.3f},{y1:.3f}L{x2:.3f},{y2:.3f}A{ri},{ri} 0 0,0 {x3:.3f},{y3:.3f}Z")
    return "".join(yol)


def noktalar():
    yol = []
    for i in range(12):
        a = math.radians(i * 30)
        x, y = M + R * math.sin(a), M - R * math.cos(a)
        yol.append(f"M{x - NOKTA:.3f},{y:.3f}a{NOKTA},{NOKTA} 0 1,0 {2 * NOKTA},0a{NOKTA},{NOKTA} 0 1,0 {-2 * NOKTA},0Z")
    return "".join(yol)


def isa_svg_g():
    return f'<path fill="{BEYAZ}" d="{_isa_yolu()}"/>'


def svg(boy=512, arka="kare", parilti=True, olcek=1.0):
    """arka: kare (Play / site), yuvarlak (eski round), koseli (eski kare simge), yok (şeffaf)."""
    v = 108
    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{boy}" height="{boy}" viewBox="0 0 {v} {v}">')
    s.append('<defs><radialGradient id="p" cx="54" cy="54" r="40" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#7C5CFF" stop-opacity="0.55"/><stop offset="0.55" stop-color="#4C2FB8" stop-opacity="0.18"/>'
             '<stop offset="1" stop-color="#000000" stop-opacity="0"/></radialGradient></defs>')
    if arka == "kare":
        s.append(f'<rect width="{v}" height="{v}" fill="#000"/>')
    elif arka == "koseli":
        s.append(f'<rect x="6" y="6" width="96" height="96" rx="22" fill="#000"/>')
    elif arka == "yuvarlak":
        s.append(f'<circle cx="54" cy="54" r="48" fill="#000"/>')
    if parilti and arka != "yok":
        s.append(f'<circle cx="54" cy="54" r="40" fill="url(#p)"/>')
    s.append(f'<g transform="translate(54 54) scale({olcek}) translate(-54 -54)">')
    s.append(f'<path fill="{BEYAZ}" d="{yaylar()}"/><path fill="{MOR}" d="{noktalar()}"/>{isa_svg_g()}</g></svg>')
    return "".join(s)


def png(svg_metni, boy):
    import cairosvg
    return cairosvg.svg2png(bytestring=svg_metni.encode(), output_width=boy, output_height=boy)


def yaz(yol, veri, ikili=False):
    tam = os.path.join(KOK, yol)
    os.makedirs(os.path.dirname(tam), exist_ok=True)
    with open(tam, "wb" if ikili else "w", **({} if ikili else {"encoding": "utf-8", "newline": "\n"})) as f:
        f.write(veri)


VD_BAS = ('<?xml version="1.0" encoding="utf-8"?>\n'
          '<!-- araclar/ikon/uret.py ile üretildi: elle düzenleme -->\n')


def vektor_on():
    return (VD_BAS + '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
            f'    <path android:fillColor="{BEYAZ}" android:pathData="{yaylar()}"/>\n'
            f'    <path android:fillColor="{MOR}" android:pathData="{noktalar()}"/>\n'
            f'    <path android:fillColor="{BEYAZ}" android:pathData="{_isa_yolu()}"/>\n'
            '</vector>\n')


def vektor_tek():
    return (VD_BAS + '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
            f'    <path android:fillColor="#FFFFFFFF" android:pathData="{yaylar()}{noktalar()}{_isa_yolu()}"/>\n'
            '</vector>\n')


def vektor_arka():
    return (VD_BAS + '<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    xmlns:aapt="http://schemas.android.com/aapt"\n'
            '    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
            '    <path android:fillColor="#000000" android:pathData="M0,0h108v108h-108z"/>\n'
            '    <path android:pathData="M0,0h108v108h-108z">\n'
            '        <aapt:attr name="android:fillColor">\n'
            '            <gradient android:type="radial" android:centerX="54" android:centerY="54" android:gradientRadius="40">\n'
            '                <item android:offset="0" android:color="#8C7C5CFF"/>\n'
            '                <item android:offset="0.55" android:color="#2E4C2FB8"/>\n'
            '                <item android:offset="1" android:color="#00000000"/>\n'
            '            </gradient>\n'
            '        </aapt:attr>\n'
            '    </path>\n'
            '</vector>\n')


def acilis_avd():
    """Açılış ekranı simgesi (Android 12+: 288dp tuval, içerik 192dp çemberin içinde). Halka ve noktalar döner, ISA sabit."""
    k = 288 / 108  # 108 birimlik çizimi 288dp tuvale aynen koy: halka çapı ~133dp
    return (VD_BAS + '<animated-vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
            '    xmlns:aapt="http://schemas.android.com/aapt">\n'
            '    <aapt:attr name="android:drawable">\n'
            '        <vector android:width="288dp" android:height="288dp" android:viewportWidth="108" android:viewportHeight="108">\n'
            '            <path android:pathData="M54,18a36,36 0 1,0 0.001,0z">\n'
            '                <aapt:attr name="android:fillColor">\n'
            '                    <gradient android:type="radial" android:centerX="54" android:centerY="54" android:gradientRadius="36">\n'
            '                        <item android:offset="0" android:color="#807C5CFF"/>\n'
            '                        <item android:offset="0.6" android:color="#264C2FB8"/>\n'
            '                        <item android:offset="1" android:color="#00000000"/>\n'
            '                    </gradient>\n'
            '                </aapt:attr>\n'
            '            </path>\n'
            '            <group android:name="halka" android:pivotX="54" android:pivotY="54">\n'
            f'                <path android:fillColor="{BEYAZ}" android:pathData="{yaylar()}"/>\n'
            f'                <path android:fillColor="{MOR}" android:pathData="{noktalar()}"/>\n'
            '            </group>\n'
            f'            <path android:fillColor="{BEYAZ}" android:pathData="{_isa_yolu()}"/>\n'
            '        </vector>\n'
            '    </aapt:attr>\n'
            '    <target android:name="halka">\n'
            '        <aapt:attr name="android:animation">\n'
            '            <objectAnimator android:propertyName="rotation" android:valueFrom="0" android:valueTo="360"\n'
            '                android:duration="2400" android:repeatCount="infinite" android:interpolator="@android:anim/linear_interpolator"/>\n'
            '        </aapt:attr>\n'
            '    </target>\n'
            '</animated-vector>\n')


def tanitim():
    """Google Play tanıtım görseli 1024x500: siyah zemin, solda halka, sağda yazı."""
    from PIL import Image, ImageDraw, ImageFont
    g = Image.new("RGB", (1024, 500), "#000000")
    # mor parıltı
    parilti = Image.open(io.BytesIO(png(
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="720" viewBox="0 0 108 108"><defs><radialGradient id="p" cx="54" cy="54" r="54" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#7C5CFF" stop-opacity="0.45"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient></defs>'
        '<circle cx="54" cy="54" r="54" fill="url(#p)"/></svg>', 720))).convert("RGBA")
    g.paste(parilti, (-80, -110), parilti)
    simge = Image.open(io.BytesIO(png(svg(420, arka="yok", parilti=False), 420))).convert("RGBA")
    g.paste(simge, (70, 40), simge)
    d = ImageDraw.Draw(g)
    yt = os.environ.get("NOVA_YAZITIPI_KALIN", "/tmp/ad/fonts/InterDisplay-Bold.ttf")
    yi = os.environ.get("NOVA_YAZITIPI", "/tmp/ad/fonts/InterDisplay-SemiBold.ttf")
    d.text((520, 150), "Nova Sl", font=ImageFont.truetype(yt, 84), fill="#FFFFFF")
    d.text((524, 262), "ISA ve 12 havari,", font=ImageFont.truetype(yi, 36), fill="#C9C9D1")
    d.text((524, 308), "bilgisayarındaki yapay zekâ ekibin", font=ImageFont.truetype(yi, 28), fill="#8E8E99")
    d.text((524, 346), "artık cebinde.", font=ImageFont.truetype(yi, 28), fill="#8E8E99")
    b = io.BytesIO(); g.save(b, "PNG"); return b.getvalue()


def main():
    res = "android/app/src/main/res/"
    yaz(res + "drawable/ic_launcher_on.xml", vektor_on())
    yaz(res + "drawable/ic_launcher_tek.xml", vektor_tek())
    yaz(res + "drawable/ic_launcher_arka.xml", vektor_arka())
    yaz(res + "drawable/acilis_halka.xml", acilis_avd())
    for klasor, boy in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
        yaz(res + f"mipmap-{klasor}/ic_launcher.png", png(svg(boy, arka="koseli", olcek=1.28), boy), True)
        yaz(res + f"mipmap-{klasor}/ic_launcher_round.png", png(svg(boy, arka="yuvarlak", olcek=1.28), boy), True)
    tam = svg(512, arka="kare", olcek=1.18)
    yaz("motor/arayuz/mobil/ikon.svg", tam)
    yaz("motor/arayuz/mobil/ikon-512.png", png(tam, 512), True)
    yaz("motor/arayuz/mobil/ikon-192.png", png(tam, 192), True)
    yaz("site/logo.png", png(tam, 512), True)
    yaz("site/favicon.png", png(svg(64, arka="kare", olcek=1.3), 64), True)
    yaz("docs/play-store/ikon-512.png", png(tam, 512), True)
    try:
        yaz("docs/play-store/tanitim-1024x500.png", tanitim(), True)
    except Exception as e:  # yazı tipi yoksa tanıtım görselini atla
        print("tanıtım görseli atlandı:", e)
    print("tamam")


if __name__ == "__main__":
    main()
