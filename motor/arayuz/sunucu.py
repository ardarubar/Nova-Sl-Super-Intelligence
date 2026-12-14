"""SÜPERZEKA paneli: teknik bilgi gerektirmeyen yerel arayüz.
OpenRouter'a tek tıkla bağlan, ISA ve 12 havariye tıklayarak model seç, isteğini yaz, canlı izle."""
from __future__ import annotations

import json
import mimetypes
import os
import platform
import socket
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote as urllib_quote, unquote, urlparse

from .. import __version__
from ..hesap import Hesap, dis_adres_izinli
from ..odacik.ayar import SLOTLAR, Kadro
from ..odacik.router import OpenRouter
from .telefon import Telefon, ev_agi_adresleri, qr_svg
from .uzak import Uzak

# Testlerde ve kapalı ağlarda tüneli kapatmak için: SUPERZEKA_UZAK=0
UZAK_VARSAYILAN = os.environ.get("SUPERZEKA_UZAK", "1") != "0"

BURASI = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.join(BURASI, "panel.html")
MOBIL = os.path.join(BURASI, "mobil")
MOBIL_ACIK = {"/m/", "/m/index.html", "/manifest.webmanifest", "/sw.js", "/ikon-192.png", "/ikon-512.png", "/ikon.svg"}


class Sunucu(ThreadingHTTPServer):
    """Windows'ta SO_REUSEADDR ikinci bir sürecin aynı portu almasına izin verir (iki panel, rastgele cevap).
    Orada kapalı ve SO_EXCLUSIVEADDRUSE açık: ikinci açılış OSError alır."""
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            try:
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            except OSError:
                pass
        super().server_bind()


def kacis_html(m: str) -> str:
    return str(m).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _kullanici_adi() -> str:
    try:
        import getpass
        return getpass.getuser()
    except Exception:
        return ""


def _klasor_ac(yol: str):
    import subprocess
    import sys
    if os.name == "nt":
        os.startfile(yol)  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", yol])
    else:
        subprocess.Popen(["xdg-open", yol])


KURULUM_KOMUTU = ("PowerShell: irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex" if os.name == "nt" else "bash kur.sh")


def _yerel_secili():
    from .. import modeller
    return modeller.secili()


class Uygulama:
    def __init__(self, kontrolcu_yap, kadro: Kadro, router: OpenRouter, isler_dizini: str, hafiza=None, cark_sinifi=None,
                 telefon: Telefon | None = None, motor_yap=None, hesap: Hesap | None = None):
        self.hesap = hesap or Hesap()
        self.pencere_goster = None                  # masaüstü uygulaması: pencereyi öne getirir
        self.uygulama_modu = False                  # True: arayüz kendi penceresinde (pywebview)
        self.dis_akislar: set[str] = set()          # sistem tarayıcısında başlatılan giriş akışları (state)
        self.dis_ac = webbrowser.open               # testlerde değiştirilir
        self.son_istek = time.time()                # tarayıcı yedeğinde boşta kapanmak için
        self.telefon = telefon or Telefon()
        self.uzak = Uzak(self.telefon)
        self.kontrolcu_yap = kontrolcu_yap          # tembel: ilk işte lokal modeli yükler (sadece lokal mod)
        self.motor_yap = motor_yap
        self._motor = None                          # API modu: modelsiz motor
        self._kontrolcu = None
        self.kadro, self.router, self.hafiza = kadro, router, hafiza
        self.isler_dizini = isler_dizini
        self.isler: dict[str, dict] = {}
        self.kilit = threading.Lock()               # lokal model aynı anda tek iş
        if cark_sinifi is None:
            from ..cark import Cark
            cark_sinifi = Cark
        self.Cark = cark_sinifi
        self.gecmis_dizini = os.path.join(isler_dizini, ".gecmis")
        self.onizleme_anahtarlari: dict[str, float] = {}     # telefon önizlemesi: kısa ömürlü anahtar -> bitiş zamanı
        self._gecmisi_yukle()

    # ------------------------------------------------------------ telefon önizlemesi
    ONIZLEME_SURE = 2 * 3600

    def onizleme_anahtari(self) -> dict:
        """Telefondaki önizleme iframe'i başlık gönderemez; alt kaynakları (oyun.js, görseller) da göreli yolla ister.
        Bu yüzden yol içinde taşınan, kısa ömürlü ve yalnız /onizleme-a/ için geçerli bir anahtar verilir
        (cihaz anahtarı URL'ye girmez)."""
        simdi = time.time()
        for a, bitis in list(self.onizleme_anahtarlari.items()):
            if bitis < simdi:
                self.onizleme_anahtarlari.pop(a, None)
        a = uuid.uuid4().hex + uuid.uuid4().hex
        self.onizleme_anahtarlari[a] = simdi + self.ONIZLEME_SURE
        return {"anahtar": a, "sure": self.ONIZLEME_SURE, "onek": f"/onizleme-a/{a}/"}

    def onizleme_gecerli(self, a: str) -> bool:
        bitis = self.onizleme_anahtarlari.get(a or "")
        return bool(bitis and bitis > time.time())

    # ------------------------------------------------------------ iş geçmişi (uygulama yeniden açılınca sohbet kalsın)
    def _gecmisi_yukle(self):
        try:
            adlar = sorted(os.listdir(self.gecmis_dizini))[-50:]
        except OSError:
            return
        for ad in adlar:
            try:
                with open(os.path.join(self.gecmis_dizini, ad), encoding="utf-8") as f:
                    d = json.load(f)
                d.update({"onay": None, "_cevap": threading.Event(), "_karar": None, "_hepsi": False,
                          "_iptal": threading.Event()})
                d.setdefault("canli", {})
                self.isler[d["id"]] = d
            except Exception:
                continue

    def _gecmise_yaz(self, is_: dict):
        try:
            os.makedirs(self.gecmis_dizini, exist_ok=True)
            d = {k: v for k, v in is_.items() if not k.startswith("_") and k != "onay"}
            with open(os.path.join(self.gecmis_dizini, is_["id"] + ".json"), "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, default=str)
        except Exception:
            pass

    def is_ozet(self, i: dict) -> dict:
        s = i.get("sonuc") or {}
        son = s.get("kullaniciya") or s.get("uyari") or (i["olaylar"][-1]["m"] if i.get("olaylar") else "")
        return {"id": i["id"], "istek": i["istek"], "durum": i["durum"], "baslangic": i.get("baslangic"),
                "son": str(son)[:160], "dosya_sayisi": len(s.get("dosyalar") or [])}

    def model_degisti(self):
        """Yeni lokal model seçildi/indi: boştaysa bir sonraki işte yeniden yüklenir."""
        if self.kilit.acquire(blocking=False):
            try:
                self._kontrolcu = None
            finally:
                self.kilit.release()

    def kontrolcu(self):
        if self._kontrolcu is None:
            self._kontrolcu = self.kontrolcu_yap()
        return self._kontrolcu

    def mod(self) -> str:
        from .. import mod as M
        return M.etkin(self.kadro) or "yerel"

    def api_motoru(self):
        if self._motor is None:
            if self.motor_yap is None:
                from ..workflow import Motor
                self.motor_yap = Motor
            self._motor = self.motor_yap()
        return self._motor

    def is_baslat(self, istek: str) -> str:
        if not istek.strip():
            raise ValueError("istek boş")
        kimlik = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        is_ = {"id": kimlik, "istek": istek, "durum": "sirada", "olaylar": [], "sonuc": None, "onay": None, "canli": {},
               "baslangic": time.time(), "dizin": os.path.join(self.isler_dizini, kimlik),
               "_cevap": threading.Event(), "_karar": None, "_hepsi": False, "_iptal": threading.Event()}
        self.isler[kimlik] = is_
        for eski in sorted(self.isler.values(), key=lambda x: x["baslangic"])[:-50]:   # bellek sınırlı
            if eski["durum"] not in ("sirada", "calisiyor"):
                self.isler.pop(eski["id"], None)

        def calis():
            olay = lambda m: is_["olaylar"].append({"t": round(time.time() - is_["baslangic"], 1), "m": m})
            def onay_sor(bilgi):
                if is_["_hepsi"]:
                    return True
                if is_["_iptal"].is_set():
                    return False
                ozet = {"dugum": bilgi["dugum"], "risk": bilgi["risk"],
                        "ayrinti": json.dumps(bilgi["params"], ensure_ascii=False, default=str)[:600]}
                is_["_cevap"].clear(); is_["onay"] = ozet
                olay(f"onay bekleniyor: {bilgi['dugum']} ({bilgi['risk']})")
                is_["_cevap"].wait(900)            # 15 dk cevap yoksa reddedilir
                karar, is_["onay"] = is_["_karar"], None
                is_["_karar"] = None
                if karar == "hepsi":
                    is_["_hepsi"] = True
                olay("   onaylandı" if karar in ("evet", "hepsi") else "   reddedildi")
                return karar in ("evet", "hepsi")

            with self.kilit:
                if is_["_iptal"].is_set():
                    is_["durum"] = "iptal"; return
                is_["durum"] = "calisiyor"
                k = motor = None
                try:
                    mod = self.mod()
                    if mod == "yerel":
                        if self._kontrolcu is None:
                            olay("lokal AI (ISA + 12 havari) yükleniyor")
                        k = self.kontrolcu()
                        motor = k.motor
                    else:
                        motor = self.api_motoru()
                    motor.iptal = is_["_iptal"]
                    motor.kapi.onay_sor = onay_sor
                    cark = self.Cark(k, self.kadro, self.hafiza, olay=olay, iptal=is_["_iptal"],
                                     mod=mod, motor=motor, router=self.router)
                    try:
                        cark.canli = is_["canli"]
                    except Exception:
                        pass
                    is_["sonuc"] = cark.yap(istek, is_["dizin"])
                    is_["durum"] = is_["sonuc"]["durum"]
                except Exception as e:
                    olay(f"hata: {type(e).__name__}: {e}")
                    is_["durum"] = "hata"
                finally:
                    is_["onay"] = None
                    if motor is not None:
                        motor.kapi.onay_sor = None
                    self._gecmise_yaz(is_)
        threading.Thread(target=calis, daemon=True).start()
        return kimlik

    def onayla(self, kimlik: str, karar: str):
        i = self.isler[kimlik]
        if karar not in ("evet", "hayir", "hepsi"):
            raise ValueError("karar: evet | hayir | hepsi")
        i["_karar"] = karar
        i["_cevap"].set()

    # ------------------------------------------------------------ telefon
    def telefon_ac(self, port: int | None = None) -> dict:
        t = self.telefon
        if t.sunucu is None:
            if port is not None:
                t.port = port
            t.sunucu = Sunucu(("0.0.0.0", t.port), _isleyici(self, t.port, ag=True))
            t.port = t.sunucu.server_port
            threading.Thread(target=t.sunucu.serve_forever, daemon=True).start()
            t.ayar_yaz(acik=True, port=t.port)
        if t.ayar().get("uzak", UZAK_VARSAYILAN):
            self.uzak.baslat(t.port)
        return self.telefon_durum()

    def uzak_ayarla(self, acik: bool) -> dict:
        self.telefon.ayar_yaz(uzak=acik)
        if not acik:
            self.uzak.durdur()
        elif self.telefon.sunucu is not None:
            self.uzak.baslat(self.telefon.port)
        return self.telefon_durum()

    def telefon_kapat(self) -> dict:
        t = self.telefon
        if t.sunucu is not None:
            t.sunucu.shutdown(); t.sunucu.server_close(); t.sunucu = None
        self.uzak.durdur()
        t.ayar_yaz(acik=False)
        return self.telefon_durum()

    def telefon_durum(self) -> dict:
        t = self.telefon
        acik = t.sunucu is not None
        uzak = self.uzak.durum()
        return {"acik": acik, "port": t.port, "adresler": ev_agi_adresleri(),
                "uzak": {**uzak, "istenen": t.ayar().get("uzak", UZAK_VARSAYILAN)},
                "eslesme_adresi": t.eslesme_adresi(uzak=uzak["adres"] or None) if acik else "",
                "cihazlar": t.cihazlar()}

    def durdur(self, kimlik: str):
        i = self.isler[kimlik]
        i["_iptal"].set()
        i["_karar"] = "hayir"
        i["_cevap"].set()


TAMAM_SAYFASI = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Nova Sl</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#f4f5f7;display:grid;place-items:center;height:100vh;margin:0}
div{background:#fff;padding:36px 44px;border-radius:20px;box-shadow:0 8px 30px #0001;text-align:center;max-width:420px}
h1{font-size:22px;margin:0 0 8px}p{color:#666;line-height:1.5}</style></head>
<body><div><h1>%s</h1><p>%s</p></div><script>setTimeout(function(){window.close()},2500)</script></body></html>"""

ONIZLEME_TURLERI = {".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                    ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
                    ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp", ".ico": "image/x-icon",
                    ".wav": "audio/wav", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".txt": "text/plain; charset=utf-8",
                    ".md": "text/plain; charset=utf-8", ".py": "text/plain; charset=utf-8"}


def _is_dosyasi(i: dict, goreli: str) -> str | None:
    kok = os.path.realpath(i["dizin"]); yol = os.path.realpath(os.path.join(kok, goreli))
    if not os.path.normcase(yol).startswith(os.path.normcase(kok) + os.sep) or not os.path.isfile(yol):
        return None
    return yol


def _agac(dizin: str, sinir: int = 400) -> list[dict]:
    cikti = []
    for kok, klasorler, dosyalar in os.walk(dizin):
        klasorler[:] = sorted(k for k in klasorler if not k.startswith(".") and k not in ("node_modules", "__pycache__", "venv", ".venv"))
        for d in sorted(dosyalar):
            y = os.path.join(kok, d)
            try:
                cikti.append({"yol": os.path.relpath(y, dizin).replace(os.sep, "/"), "boyut": os.path.getsize(y),
                              "degisti": os.path.getmtime(y)})
            except OSError:
                continue
            if len(cikti) >= sinir:
                return cikti
    return cikti


def _isleyici(uyg: Uygulama, port: int, ag: bool = False):
    """ag=False: sadece bu bilgisayar (127.0.0.1). ag=True: ev ağı, her istek cihaz anahtarı ister."""
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, kod, veri):
            ham = json.dumps(veri, ensure_ascii=False, default=str).encode()
            self.send_response(kod)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(ham)))
            self.end_headers()
            self.wfile.write(ham)

        def _html(self, kod, metin):
            ham = metin.encode()
            self.send_response(kod); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(ham))); self.end_headers(); self.wfile.write(ham)

        def _giris_bitti(self, durum: str, basarili: bool, ayrinti: str = ""):
            """Giriş sistem tarayıcısında yapıldıysa küçük bir 'tamam' sayfası göster, uygulamayı öne getir."""
            if durum in uyg.dis_akislar or (uyg.uygulama_modu and durum):
                uyg.dis_akislar.discard(durum)
                if uyg.pencere_goster:
                    try:
                        uyg.pencere_goster()
                    except Exception:
                        pass
                if basarili:
                    return self._html(200, TAMAM_SAYFASI % ("Bağlandı ✓", "Nova Sl uygulamasına dönebilirsin. Bu sekme kapanacak."))
                return self._html(400, TAMAM_SAYFASI % ("Bağlanamadı", kacis_html(ayrinti) + " Uygulamaya dönüp tekrar dene."))
            return self._yonlendir("/?baglandi=1" if basarili else "/?hata=" + urllib_quote(ayrinti or "baglanti"))

        def _yonlendir(self, yer):
            self.send_response(302); self.send_header("Location", yer); self.end_headers()

        def _govde(self):
            return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")

        def _guvenli(self):
            if ag:      # ev ağı: cihaz anahtarı başlıkta gelir, tarayıcı bunu başka siteye kendiliğinden eklemez
                return self._yetkili()
            # başka sitelerin tarayıcıdan bu panele istek atmasını engelle
            koken = self.headers.get("Origin")
            return koken is None or urlparse(koken).hostname in ("127.0.0.1", "localhost")

        def _yetkili(self, q=None):
            if not ag:
                return True
            bas = self.headers.get("Authorization", "")
            anahtar = bas[7:] if bas.startswith("Bearer ") else (q or {}).get("t")
            return uyg.telefon.dogrula(anahtar)

        def _dosya_gonder(self, yol, tur, onbellek="no-cache"):
            with open(yol, "rb") as f:
                ham = f.read()
            self.send_response(200); self.send_header("Content-Type", tur)
            self.send_header("Cache-Control", onbellek)
            self.send_header("Content-Length", str(len(ham))); self.end_headers(); self.wfile.write(ham)

        def _mobil(self, yol):
            ad = {"/m/": "index.html", "/m/index.html": "index.html"}.get(yol, yol.lstrip("/"))
            tur = {"html": "text/html; charset=utf-8", "webmanifest": "application/manifest+json",
                   "js": "text/javascript; charset=utf-8", "png": "image/png", "svg": "image/svg+xml"}[ad.rsplit(".", 1)[1]]
            return self._dosya_gonder(os.path.join(MOBIL, ad), tur)

        def _onizleme(self, parca):
            """parca: [is_id, göreli yol]"""
            i = uyg.isler.get(parca[0]) if parca else None
            yol = _is_dosyasi(i, unquote(parca[1]) if len(parca) > 1 and parca[1] else "index.html") if i else None
            if not yol:
                return self._json(404, {"hata": "dosya yok"})
            tur = ONIZLEME_TURLERI.get(os.path.splitext(yol)[1].lower(), "application/octet-stream")
            with open(yol, "rb") as f:
                ham = f.read()
            self.send_response(200); self.send_header("Content-Type", tur)
            self.send_header("Cache-Control", "no-store")
            # önizleme sandbox'lı iframe'de açılır; ayrıca kendi içeriği panel API'sine dokunamasın
            self.send_header("Content-Security-Policy", "sandbox allow-scripts allow-forms allow-modals allow-pointer-lock")
            self.send_header("Content-Length", str(len(ham))); self.end_headers(); return self.wfile.write(ham)

        def do_GET(self):
            u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
            uyg.son_istek = time.time()
            try:
                if u.path in MOBIL_ACIK:
                    return self._mobil(u.path)
                if u.path.startswith("/onizleme-a/"):      # /onizleme-a/<kısa anahtar>/<iş>/<yol>
                    parca = u.path.split("/", 4)
                    if len(parca) < 4 or not uyg.onizleme_gecerli(parca[2]):
                        return self._json(401, {"hata": "önizleme anahtarı geçersiz"})
                    return self._onizleme(parca[3:])
                if ag and u.path in ("/", "/m"):
                    return self._yonlendir("/m/")
                if ag and not self._yetkili(q):
                    return self._json(401, {"hata": "eşleşme gerekli", "eslesme": True})
                if not ag and u.path.startswith("/api/telefon"):
                    if u.path == "/api/telefon/qr.svg":
                        ham = qr_svg(uyg.telefon.eslesme_adresi(q.get("ip"), uyg.uzak.adres)).encode()
                        self.send_response(200); self.send_header("Content-Type", "image/svg+xml")
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("Content-Length", str(len(ham))); self.end_headers(); return self.wfile.write(ham)
                    return self._json(200, uyg.telefon_durum())
                if u.path == "/api/ben":
                    return self._json(200, {"bilgisayar": platform.node() or "bilgisayar", "ag": ag,
                                            "uygulama": uyg.uygulama_modu, "surum": __version__,
                                            "kullanici_adi": _kullanici_adi(), "nova": True})
                if u.path == "/api/hesap" and not ag:
                    return self._json(200, uyg.hesap.durum(uyg.router.bagli_mi()))
                if u.path == "/hesap/google/geri" and not ag:
                    if "code" not in q:
                        return self._giris_bitti(q.get("state", ""), False, q.get("error", "iptal"))
                    try:
                        uyg.hesap.tamamla("google", q["code"], q.get("state", ""))
                        return self._giris_bitti(q.get("state", ""), True)
                    except Exception as e:
                        return self._giris_bitti(q.get("state", ""), False, str(e))
                if u.path == "/api/eklentiler":
                    from ..core import KAYIT
                    return self._json(200, KAYIT.liste())
                if u.path.startswith("/api/is/") and u.path.endswith("/agac"):
                    i = uyg.isler.get(u.path.split("/")[3])
                    if not i:
                        return self._json(404, {"hata": "iş yok"})
                    return self._json(200, {"dosyalar": _agac(i["dizin"]) if os.path.isdir(i["dizin"]) else [],
                                            "dizin": i["dizin"]})
                if u.path.startswith("/onizleme/"):
                    return self._onizleme(u.path.split("/", 3)[2:])
                if u.path == "/api/onizleme/anahtar":
                    return self._json(200, uyg.onizleme_anahtari())
                if u.path == "/api/openrouter/baslat":
                    return self._json(200, uyg.router.basliksiz_baglanti())
                if u.path == "/":
                    with open(PANEL, "rb") as f:
                        ham = f.read()
                    self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(ham))); self.end_headers(); return self.wfile.write(ham)
                if u.path == "/baglan" and not ag:
                    host = self.headers.get("Host", f"localhost:{port}")
                    return self._yonlendir(uyg.router.baglanti_adresi(f"http://{host}/geri"))
                if u.path == "/geri" and not ag:
                    if "code" not in q:
                        return self._giris_bitti(q.get("state", ""), False, "baglanti_iptal")
                    try:
                        uyg.router.kodu_degistir(q["code"], q.get("state", ""))
                    except Exception as e:
                        return self._giris_bitti(q.get("state", ""), False, f"{type(e).__name__}: {e}")
                    return self._giris_bitti(q.get("state", ""), True)
                if u.path == "/api/durum":
                    return self._json(200, {"bagli": uyg.router.bagli_mi(), "kadro": uyg.kadro.liste(),
                                            "lokal_hazir": uyg._kontrolcu is not None,
                                            "yerel_model": _yerel_secili(), "mod": uyg.mod()})
                if u.path == "/api/yerel":
                    from .. import modeller
                    return self._json(200, {**modeller.durum(), "yuklu": uyg._kontrolcu is not None,
                                            "windows": os.name == "nt", "kurulum": KURULUM_KOMUTU})
                if u.path == "/api/modeller":
                    liste = uyg.router.modeller(q.get("ara", ""), q.get("ucretsiz") == "1")
                    return self._json(200, {"toplam": len(liste), "modeller": liste if q.get("hepsi") else liste[:80]})
                if u.path == "/api/isler":
                    return self._json(200, [uyg.is_ozet(i) for i in
                                            sorted(uyg.isler.values(), key=lambda x: -x["baslangic"])][:50])
                if u.path.startswith("/api/is/"):
                    i = uyg.isler.get(u.path.split("/")[3])
                    if not i:
                        return self._json(404, {"hata": "iş yok"})
                    return self._json(200, {**{k: i.get(k) for k in ("id", "istek", "durum", "olaylar", "sonuc", "onay", "canli")},
                                            "baslangic": i.get("baslangic")})
                if u.path == "/api/dosya":
                    i = uyg.isler.get(q.get("is", ""))
                    if not i:
                        return self._json(404, {"hata": "iş yok"})
                    kok = os.path.realpath(i["dizin"]); yol = os.path.realpath(os.path.join(kok, q.get("yol", "")))
                    if not os.path.normcase(yol).startswith(os.path.normcase(kok) + os.sep) or not os.path.isfile(yol):
                        return self._json(404, {"hata": "dosya yok"})
                    with open(yol, "rb") as f:
                        ham = f.read()
                    tur = mimetypes.guess_type(yol)[0] or "text/plain"
                    if tur.startswith("text/") or tur in ("application/json", "application/javascript"):
                        tur = "text/plain; charset=utf-8"
                    self.send_response(200); self.send_header("Content-Type", tur)
                    self.send_header("Content-Length", str(len(ham))); self.end_headers(); return self.wfile.write(ham)
                self._json(404, {"hata": "yok"})
            except Exception as e:
                if u.path == "/geri" and not ag:
                    return self._yonlendir("/?hata=" + type(e).__name__)
                self._json(400, {"hata": f"{type(e).__name__}: {e}"})

        def do_POST(self):
            u = urlparse(self.path)
            if ag and u.path == "/api/esle":
                try:
                    g = self._govde()
                    return self._json(200, uyg.telefon.esle(g.get("kod", ""), g.get("ad", "")))
                except PermissionError as e:
                    return self._json(403, {"hata": str(e)})
                except Exception as e:
                    return self._json(400, {"hata": f"{type(e).__name__}: {e}"})
            if not ag and u.path == "/hesap/apple/geri":      # Apple form_post ile döner (Origin: appleid.apple.com)
                try:
                    uz = int(self.headers.get("Content-Length", 0))
                    f = {k: v[0] for k, v in parse_qs(self.rfile.read(uz).decode()).items()}
                except Exception:
                    f = {}
                if "code" not in f:
                    return self._giris_bitti(f.get("state", ""), False, f.get("error", "iptal"))
                try:
                    uyg.hesap.tamamla("apple", f["code"], f.get("state", ""), f.get("user"))
                    return self._giris_bitti(f.get("state", ""), True)
                except Exception as e:
                    return self._giris_bitti(f.get("state", ""), False, str(e))
            if not self._guvenli():
                return self._json(401 if ag else 403, {"hata": "eşleşme gerekli" if ag else "izin yok", "eslesme": ag})
            try:
                if not ag and u.path == "/api/hesap/baslat":
                    g = self._govde(); sag = g.get("saglayici", "")
                    host = self.headers.get("Host", f"localhost:{port}")
                    if sag == "openrouter":
                        adres = uyg.router.baglanti_adresi(f"http://{host}/geri")
                    else:
                        h = host.split(":")[-1]
                        try:
                            adres = uyg.hesap.baslat(sag, f"http://127.0.0.1:{h}/hesap/{sag}/geri")
                        except LookupError as e:
                            return self._json(200, {"hazir": False, "not": str(e)})
                    durum = parse_qs(urlparse(adres).query).get("state", [""])[0]
                    if g.get("ac"):
                        uyg.dis_akislar.add(durum)
                        uyg.dis_ac(adres)
                    return self._json(200, {"hazir": True, "adres": adres})
                if not ag and u.path == "/api/hesap/atla":
                    return self._json(200, {"ok": True, **uyg.hesap.atla()})
                if not ag and u.path == "/api/hesap/cikis":
                    uyg.hesap.cikis(); return self._json(200, uyg.hesap.durum(uyg.router.bagli_mi()))
                if not ag and u.path == "/api/disari_ac":
                    adres = self._govde().get("adres", "")
                    if not dis_adres_izinli(adres):
                        return self._json(400, {"hata": "bu adres açılamaz"})
                    uyg.dis_ac(adres); return self._json(200, {"ok": True})
                if not ag and u.path == "/api/klasor_ac":
                    i = uyg.isler.get(self._govde().get("is", ""))
                    if not i or not os.path.isdir(i["dizin"]):
                        return self._json(404, {"hata": "klasör yok"})
                    _klasor_ac(i["dizin"]); return self._json(200, {"ok": True})
                if not ag and u.path == "/api/uygulama/goster":
                    if uyg.pencere_goster:
                        uyg.pencere_goster()
                    return self._json(200, {"ok": True, "uygulama": uyg.uygulama_modu})
                if not ag and u.path == "/api/telefon/ac":
                    return self._json(200, uyg.telefon_ac())
                if not ag and u.path == "/api/telefon/kapat":
                    return self._json(200, uyg.telefon_kapat())
                if not ag and u.path == "/api/telefon/uzak":
                    return self._json(200, uyg.uzak_ayarla(bool(self._govde().get("acik", True))))
                if not ag and u.path == "/api/telefon/yenile":
                    uyg.telefon.eslesme_kodu(yenile=True); return self._json(200, uyg.telefon_durum())
                if u.path == "/api/openrouter/kod":
                    g = self._govde()
                    uyg.router.kodu_degistir(g.get("kod", ""), g.get("durum", "")); return self._json(200, {"bagli": True})
                if u.path == "/api/is":
                    return self._json(200, {"id": uyg.is_baslat(self._govde().get("istek", ""))})
                if u.path.startswith("/api/is/") and u.path.endswith("/onay"):
                    uyg.onayla(u.path.split("/")[3], self._govde().get("karar", "")); return self._json(200, {"ok": True})
                if u.path.startswith("/api/is/") and u.path.endswith("/durdur"):
                    uyg.durdur(u.path.split("/")[3]); return self._json(200, {"ok": True})
                if u.path == "/api/mod":
                    from .. import mod as M
                    return self._json(200, {"mod": M.kaydet(self._govde().get("mod", ""))})
                if u.path.startswith("/api/yerel/"):
                    from .. import modeller
                    eylem, ad = u.path.rsplit("/", 1)[1], self._govde().get("ad", "")
                    if eylem == "indir":
                        return self._json(200, modeller.arka_planda_indir(ad, bitince=lambda _a: uyg.model_degisti()))
                    if eylem == "sec":
                        d = modeller.sec(ad); uyg.model_degisti(); return self._json(200, d)
                    if eylem == "sil":
                        d = modeller.sil(ad); uyg.model_degisti(); return self._json(200, d)
                    return self._json(404, {"hata": "yok"})
                if u.path == "/api/baglanti/kes":
                    uyg.router.baglantiyi_kes(); return self._json(200, {"bagli": False})
                if u.path == "/api/anahtar":        # isteyen anahtarı elle de yapıştırabilir
                    uyg.router.anahtar_kaydet(self._govde()["anahtar"]); return self._json(200, {"bagli": True})
                self._json(404, {"hata": "yok"})
            except Exception as e:
                self._json(400, {"hata": f"{type(e).__name__}: {e}"})

        def do_PUT(self):     # /api/slot/<slot>  {"model_id": ...}   |   /api/slot/<slot>/rol {"rol": ...}
            if not self._guvenli():
                return self._json(403, {"hata": "izin yok"})
            p = urlparse(self.path).path.split("/")
            try:
                if len(p) >= 4 and p[1:3] == ["api", "slot"] and p[3] in SLOTLAR:
                    g = self._govde()
                    if len(p) == 5 and p[4] == "rol":
                        uyg.kadro.rol_degistir(p[3], g.get("rol", "")); return self._json(200, uyg.kadro.liste())
                    bilgi = uyg.router.model(g["model_id"])
                    if bilgi is None:
                        return self._json(400, {"hata": "OpenRouter'da böyle bir model yok"})
                    uyg.kadro.ata_router(p[3], g["model_id"], json_destegi=bilgi["json"])
                    return self._json(200, uyg.kadro.liste())
                self._json(404, {"hata": "yok"})
            except Exception as e:
                self._json(400, {"hata": f"{type(e).__name__}: {e}"})

        def do_DELETE(self):
            if not self._guvenli():
                return self._json(401 if ag else 403, {"hata": "izin yok"})
            p = urlparse(self.path).path.split("/")
            if not ag and len(p) == 4 and p[1:3] == ["api", "cihaz"]:
                uyg.telefon.cihaz_sil(p[3]); return self._json(200, uyg.telefon_durum())
            if len(p) == 4 and p[1:3] == ["api", "slot"] and p[3] in SLOTLAR:
                uyg.kadro.bosalt(p[3]); return self._json(200, uyg.kadro.liste())
            self._json(404, {"hata": "yok"})

    return H


def calistir(uyg: Uygulama, port: int = 8765, tarayici_ac: bool = True, adres: str = "127.0.0.1"):
    srv = Sunucu((adres, port), _isleyici(uyg, port, ag=False))
    url = f"http://localhost:{srv.server_port}/"
    print(f"Nova Sl paneli: {url}   (kapatmak için Ctrl+C)", flush=True)
    if uyg.telefon.ayar().get("acik"):          # telefon erişimi daha önce açıldıysa yine aç
        try:
            d = uyg.telefon_ac(uyg.telefon.ayar().get("port"))
            print(f"Telefon erişimi açık: http://{d['adresler'][0]}:{d['port']}/m/", flush=True)
        except OSError as e:
            print(f"Telefon erişimi açılamadı: {e}", flush=True)
    if tarayici_ac:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    return srv
