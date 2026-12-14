"""Nova Sl masaüstü uygulaması: arayüz kendi penceresinde açılır (tarayıcı sekmesi değil).

  superzeka uygulama            # pencere (Windows: WebView2, macOS: WebKit, Linux: Qt ya da GTK)
  superzeka uygulama --tarayici # pencere yerine tarayıcıda

- Yerel sunucu boş bir portta, arka plandaki bir iş parçacığında çalışır; pencere kapanınca kapanır.
- Tek örnek: uygulama zaten açıksa yeni pencere açılmaz, açık olan öne gelir (~/.superzeka/uygulama.json).
- pywebview kurulu değilse ya da pencere açılamazsa uygulama tarayıcıda açılır ve kısa bir not gösterilir.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

BURASI = os.path.dirname(os.path.abspath(__file__))
IKON_PNG = os.path.join(BURASI, "mobil", "ikon-512.png")
IKON_ICO = os.path.join(BURASI, "mobil", "ikon.ico")
BASLIK = "Nova Sl"
UYGULAMA_KIMLIGI = "ArdaRubar.NovaSl.Uygulama"
BOSTA_KAPAN_SN = 180          # tarayıcı yedeğinde: sayfa kapandıktan bu kadar sonra sunucu kapanır


def _ev() -> str:
    return os.path.expanduser(os.environ.get("SUPERZEKA_EV", "~/.superzeka"))


def kilit_yolu() -> str:
    return os.path.join(_ev(), "uygulama.json")


# ------------------------------------------------------------------ tek örnek
def kilit_yaz(port: int):
    os.makedirs(_ev(), exist_ok=True)
    with open(kilit_yolu(), "w", encoding="utf-8") as f:
        json.dump({"port": port, "pid": os.getpid(), "zaman": time.time()}, f)


def kilit_sil(port: int | None = None):
    try:
        with open(kilit_yolu(), encoding="utf-8") as f:
            d = json.load(f)
        if port is None or d.get("port") == port:
            os.remove(kilit_yolu())
    except (OSError, ValueError):
        pass


def _istek(url: str, yontem: str = "GET", zaman: float = 1.5) -> dict | None:
    try:
        istek = urllib.request.Request(url, data=b"{}" if yontem == "POST" else None, method=yontem,
                                       headers={"Content-Type": "application/json"})
        acici = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # localhost'a proxy'siz
        with acici.open(istek, timeout=zaman) as r:
            return json.loads(r.read())
    except Exception:
        return None


def calisan_ornek() -> str | None:
    """Açık bir Nova Sl uygulaması varsa adresini döndürür."""
    try:
        with open(kilit_yolu(), encoding="utf-8") as f:
            port = int(json.load(f)["port"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    url = f"http://127.0.0.1:{port}/"
    d = _istek(url + "api/ben")
    return url if d and d.get("nova") else None


# ------------------------------------------------------------------ yardımcılar
def _gunluge_yonlendir():
    """pythonw (konsolsuz) altında print'ler kaybolmasın: ~/.superzeka/uygulama.log"""
    if sys.stdout is None or sys.stderr is None:
        try:
            os.makedirs(_ev(), exist_ok=True)
            f = open(os.path.join(_ev(), "uygulama.log"), "a", encoding="utf-8", buffering=1)
            sys.stdout = sys.stdout or f
            sys.stderr = sys.stderr or f
        except OSError:
            pass


def konsolsuz() -> bool:
    exe = os.path.basename(sys.executable or "").lower()
    return exe.startswith("pythonw") or not (sys.stdin and sys.stdin.isatty())


def not_goster(baslik: str, metin: str):
    """Kısa bir uyarı: konsola yazar; Windows'ta konsol yoksa ayrıca bir ileti kutusu açar."""
    print(f"{baslik}: {metin}", flush=True)
    if os.name == "nt" and konsolsuz():
        def kutu():
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, metin, baslik, 0x40)
            except Exception:
                pass
        threading.Thread(target=kutu, daemon=True).start()


def ekran_al(yol: str) -> bool:
    """(test/CI) Ekranın görüntüsünü PNG olarak kaydeder. Linux: ImageMagick import, macOS: screencapture,
    Windows: .NET CopyFromScreen."""
    os.makedirs(os.path.dirname(os.path.abspath(yol)) or ".", exist_ok=True)
    try:
        if os.name == "nt":
            ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
                  "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;"
                  "$i=New-Object System.Drawing.Bitmap $b.Width,$b.Height;"
                  "$g=[System.Drawing.Graphics]::FromImage($i);$g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size);"
                  f"$i.Save('{yol}',[System.Drawing.Imaging.ImageFormat]::Png)")
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], timeout=60, check=False,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        elif sys.platform == "darwin":
            subprocess.run(["screencapture", "-x", yol], timeout=60, check=False)
        else:
            subprocess.run(["import", "-window", "root", yol], timeout=60, check=False)
    except Exception as e:
        print(f"ekran görüntüsü alınamadı: {e}", flush=True)
    return os.path.exists(yol) and os.path.getsize(yol) > 0


def webview_yukle():
    if sys.platform.startswith("linux"):
        # Ubuntu 23.10+ ayrıcalıksız kullanıcı ad alanlarını kısıtlar; Qt WebEngine'in Chromium kum havuzu o zaman
        # hiç açılmaz ("No usable sandbox"). Yalnız bu durumda kum havuzunu kapat: içerik zaten yerel arayüz.
        try:
            with open("/proc/sys/kernel/apparmor_restrict_unprivileged_userns") as f:
                if f.read().strip() == "1":
                    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
        except OSError:
            pass
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            raise RuntimeError("ekran (DISPLAY) yok")
    if sys.platform == "darwin":
        try:                               # menü çubuğunda "Python" yerine "Nova Sl" yazsın
            from Foundation import NSBundle
            bilgi = NSBundle.mainBundle().localizedInfoDictionary() or NSBundle.mainBundle().infoDictionary()
            bilgi["CFBundleName"] = BASLIK
        except Exception:
            pass
    import webview          # pywebview
    return webview


def _gui_secimi(webview) -> str | None:
    if os.name == "nt":
        return "edgechromium"          # WebView2; yoksa hata verir ve tarayıcıya düşeriz (eski IE motoru değil)
    if sys.platform == "darwin":
        return "cocoa"
    for ad, modul in (("qt", "qtpy"), ("gtk", "gi")):
        try:
            __import__(modul)
            return ad
        except Exception:
            continue
    return None


def _windows_ikon(pencere):
    if os.name != "nt" or not os.path.exists(IKON_ICO):
        return
    try:
        from System.Drawing import Icon  # pythonnet (pywebview ile gelir)
        form = pencere.native
        if form is not None:
            form.Invoke(__import__("System").Action(lambda: setattr(form, "Icon", Icon(IKON_ICO))))
    except Exception:
        pass


def _mac_ikon():
    if sys.platform != "darwin" or not os.path.exists(IKON_PNG):
        return
    try:
        from AppKit import NSApplication, NSImage
        NSApplication.sharedApplication().setApplicationIconImage_(NSImage.alloc().initWithContentsOfFile_(IKON_PNG))
    except Exception:
        pass


def pencere_ac(webview, uyg, url: str, ekran_dizini: str | None = None, sure: float = 0):
    """pywebview penceresini açar ve kapanana kadar bekler (ana iş parçacığında çağrılmalı)."""
    gen, yuk = 1320, 860
    try:                                   # NOVASL_PENCERE_BOYUT=1440x900 (test/CI ya da isteğe göre)
        gen, yuk = (int(x) for x in os.environ.get("NOVASL_PENCERE_BOYUT", "").lower().split("x"))
    except ValueError:
        pass
    konum = {}
    try:                                   # pencere ekrana sığsın ve ortada açılsın
        ekran = webview.screens[0]
        gen, yuk = min(gen, int(ekran.width * 0.94)), min(yuk, int(ekran.height * 0.9))
        konum = {"x": max(int(getattr(ekran, "x", 0)) + (ekran.width - gen) // 2, 0),
                 "y": max(int(getattr(ekran, "y", 0)) + (ekran.height - yuk) // 3, 0)}
    except Exception:
        pass
    pencere = webview.create_window(BASLIK, url, width=gen, height=yuk, min_size=(900, 600),
                                    background_color="#EEF0F3", text_select=True, **konum)

    def goster():
        try:
            pencere.restore(); pencere.show()
            pencere.on_top = True; time.sleep(0.2); pencere.on_top = False
        except Exception:
            pass
    uyg.pencere_goster = goster
    uyg.uygulama_modu = True

    def basladi():
        _windows_ikon(pencere)
        _mac_ikon()
        if ekran_dizini:
            _test_ekranlari(pencere, ekran_dizini)
        elif sure:
            time.sleep(sure); pencere.destroy()

    kayit = os.path.join(_ev(), "webview")
    os.makedirs(kayit, exist_ok=True)
    secenek = {"func": basladi, "gui": _gui_secimi(webview), "private_mode": False, "storage_path": kayit}
    # pencere simgesi: Windows (WinForms) yalnız .ico kabul eder (PNG verilirse .NET süreci çökertir)
    ikon = IKON_ICO if os.name == "nt" else IKON_PNG
    if os.path.exists(ikon) and sys.platform != "darwin":
        secenek["icon"] = ikon
    try:
        webview.start(**secenek)
    except TypeError:                          # eski pywebview: bazı seçenekler yok
        for k in ("private_mode", "storage_path", "icon"):
            secenek.pop(k, None)
        webview.start(**secenek)


def _test_ekranlari(pencere, dizin: str):
    """CI: giriş ekranının ve ana ekranın görüntüsünü alır, sonra pencereyi kapatır."""
    try:
        for _ in range(60):
            try:
                if pencere.evaluate_js("document.readyState") == "complete":
                    break
            except Exception:
                pass
            time.sleep(0.5)
        time.sleep(4)
        ekran_al(os.path.join(dizin, "giris.png"))
        try:
            pencere.evaluate_js("window.novaGirisAtla && window.novaGirisAtla()")
        except Exception as e:
            print(f"giriş atlanamadı: {e}", flush=True)
        time.sleep(5)
        ekran_al(os.path.join(dizin, "ana.png"))
        try:
            pencere.evaluate_js("window.novaPanelAc && window.novaPanelAc()")
        except Exception:
            pass
        time.sleep(2)
        ekran_al(os.path.join(dizin, "ana-panel.png"))
        with open(os.path.join(dizin, "tamam.txt"), "w") as f:
            f.write("pencere acildi\n")
    finally:
        pencere.destroy()


# ------------------------------------------------------------------ giriş noktası
def baslat(uyg_yap, port: int = 0, tarayici: bool = False, webview_yukleyici=webview_yukle,
           tarayici_ac=webbrowser.open, ekran_dizini: str | None = None, sure: float = 0,
           bekle_fn=None) -> str:
    """Uygulamayı açar. Dönüş: "pencere" | "tarayici" | "zaten_acik"."""
    from .sunucu import calistir
    acik = calisan_ornek()
    if acik and not ekran_dizini:
        _istek(acik + "api/uygulama/goster", "POST")
        print(f"Nova Sl zaten açık: {acik}", flush=True)
        return "zaten_acik"
    uyg = uyg_yap()
    try:
        srv = calistir(uyg, port, tarayici_ac=False)
    except OSError:
        srv = calistir(uyg, 0, tarayici_ac=False)        # port doluysa boş port
    url = f"http://127.0.0.1:{srv.server_port}/"
    kilit_yaz(srv.server_port)
    is_ = threading.Thread(target=srv.serve_forever, daemon=True)
    is_.start()
    try:
        neden = "tarayıcıda açılması istendi" if tarayici else ""
        if not tarayici:
            try:
                webview = webview_yukleyici()
                pencere_ac(webview, uyg, url, ekran_dizini, sure)
                return "pencere"
            except ImportError:
                neden = "pencere bileşeni (pywebview) kurulu değil"
            except Exception as e:
                import traceback
                traceback.print_exc()
                neden = f"pencere açılamadı ({type(e).__name__}: {str(e)[:160]})"
        uyg.uygulama_modu = False
        uyg.pencere_goster = None
        if not tarayici:
            not_goster("Nova Sl", f"Uygulama penceresi açılamadı: {neden}. Nova Sl tarayıcında açılıyor. "
                                  "Pencere için kurulumu yeniden çalıştırabilirsin.")
        tarayici_ac(url)
        (bekle_fn or _tarayici_bekle)(uyg, sure)
        return "tarayici"
    finally:
        try:
            srv.shutdown(); srv.server_close()
        except Exception:
            pass
        kilit_sil(srv.server_port)


def _tarayici_bekle(uyg, sure: float = 0):
    """Tarayıcı yedeği: konsol varsa Ctrl+C'ye kadar; konsolsuzsa sayfa uzun süre istek atmayınca kapanır."""
    basla = time.time()
    try:
        while True:
            time.sleep(1)
            if sure and time.time() - basla > sure:
                return
            if konsolsuz() and time.time() - getattr(uyg, "son_istek", basla) > BOSTA_KAPAN_SN:
                return
    except KeyboardInterrupt:
        return


def main(a, uyg_yap) -> int:
    _gunluge_yonlendir()
    try:                                   # yerel bir çökme (WebView2/Qt) olursa günlükte iz kalsın
        import faulthandler
        faulthandler.enable(file=sys.stderr)
    except Exception:
        pass
    print(time.strftime("%Y-%m-%d %H:%M:%S") + f" uygulama başlıyor (Python {sys.version.split()[0]}, {sys.platform})", flush=True)
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(UYGULAMA_KIMLIGI)
        except Exception:
            pass
    sonuc = baslat(uyg_yap, a.port, a.tarayici, ekran_dizini=getattr(a, "ekran_goruntusu", None),
                   sure=getattr(a, "sure", 0) or 0)
    print(f"uygulama: {sonuc}", flush=True)
    return 0
