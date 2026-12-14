"""Masaüstü uygulaması, hesap (OAuth PKCE) ve yeni panel uçları — ağsız."""
import base64
import hashlib
import json
import os
import threading
import urllib.parse
import urllib.request

import pytest

from motor import hesap as H
from motor.arayuz import uygulama as U
from motor.arayuz.sunucu import Uygulama, calistir
from motor.odacik.ayar import Kadro
from motor.odacik.router import OpenRouter


@pytest.fixture(autouse=True)
def ev(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPERZEKA_EV", str(tmp_path / "ev"))
    for v in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    for s in ("GOOGLE", "APPLE"):
        for a in ("CLIENT_ID", "CLIENT_SECRET", "REDIRECT_URI"):
            monkeypatch.delenv(f"NOVASL_{s}_{a}", raising=False)
    return tmp_path / "ev"


# ------------------------------------------------------------------ PKCE
def test_pkce_rfc7636_ornegi():
    # RFC 7636 Ek B'deki örnek
    assert H.pkce_meydan("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk") == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_pkce_cifti():
    d, m = H.pkce_cifti()
    assert 43 <= len(d) <= 128 and all(c.isalnum() or c in "-._~" for c in d)
    assert m == base64.urlsafe_b64encode(hashlib.sha256(d.encode()).digest()).rstrip(b"=").decode()
    assert "=" not in m and H.pkce_cifti()[0] != d
    with pytest.raises(ValueError):
        H.pkce_dogrulayici(20)


def test_jwt_govde():
    govde = base64.urlsafe_b64encode(json.dumps({"email": "a@b.c", "name": "Arda"}).encode()).rstrip(b"=").decode()
    assert H.jwt_govde(f"x.{govde}.y") == {"email": "a@b.c", "name": "Arda"}
    assert H.jwt_govde("bozuk") == {}


def test_google_adresi_ve_tamamlama(monkeypatch):
    monkeypatch.setenv("NOVASL_GOOGLE_CLIENT_ID", "kimlik.apps.googleusercontent.com")
    cagri = []
    nonce = {}

    def istek(url, alanlar):
        cagri.append((url, alanlar))
        govde = base64.urlsafe_b64encode(json.dumps({"email": "arda@ornek.com", "name": "Rubar Arda",
                                                      "nonce": nonce["n"]}).encode()).decode().rstrip("=")
        return {"id_token": f"h.{govde}.s", "access_token": "x"}
    h = H.Hesap(istek=istek)
    adres = h.baslat("google", "http://127.0.0.1:5000/hesap/google/geri")
    u = urllib.parse.urlparse(adres); q = dict(urllib.parse.parse_qsl(u.query))
    assert adres.startswith(H.GOOGLE_YETKI)
    assert q["client_id"] == "kimlik.apps.googleusercontent.com" and q["response_type"] == "code"
    assert q["code_challenge_method"] == "S256" and q["redirect_uri"] == "http://127.0.0.1:5000/hesap/google/geri"
    assert "openid" in q["scope"] and q["state"]
    nonce["n"] = q["nonce"]
    k = h.tamamla("google", "KOD", q["state"])
    url, alanlar = cagri[0]
    assert url == H.GOOGLE_TOKEN and alanlar["code"] == "KOD" and alanlar["grant_type"] == "authorization_code"
    assert H.pkce_meydan(alanlar["code_verifier"]) == q["code_challenge"]
    assert k["ad"] == "Rubar Arda" and k["eposta"] == "arda@ornek.com"
    assert h.durum()["kullanici"]["eposta"] == "arda@ornek.com" and not h.durum()["giris_gerekli"]
    with pytest.raises(PermissionError):                 # aynı state iki kez kullanılamaz
        h.tamamla("google", "KOD", q["state"])


def test_google_apple_kimlik_yoksa_not():
    h = H.Hesap(istek=lambda *a: {})
    d = h.durum()
    assert d["giris_gerekli"] and not d["saglayicilar"]["google"]["hazir"]
    assert "NOVASL_GOOGLE_CLIENT_ID" in d["saglayicilar"]["google"]["not"]
    assert "Apple geliştirici" in d["saglayicilar"]["apple"]["not"]
    with pytest.raises(LookupError):
        h.baslat("google", "http://127.0.0.1:1/x")
    with pytest.raises(LookupError):
        h.baslat("apple", "http://127.0.0.1:1/x")


def test_apple_adresi_ve_gizli_anahtar_gerekli(monkeypatch):
    monkeypatch.setenv("NOVASL_APPLE_CLIENT_ID", "com.ornek.novasl")
    monkeypatch.setenv("NOVASL_APPLE_REDIRECT_URI", "https://ornek.com/apple")
    h = H.Hesap(istek=lambda *a: {})
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(h.baslat("apple", "http://127.0.0.1:1/x")).query))
    assert q["redirect_uri"] == "https://ornek.com/apple" and q["response_mode"] == "form_post"
    with pytest.raises(LookupError):
        h.tamamla("apple", "kod", q["state"])


def test_atla_ve_cikis():
    h = H.Hesap()
    assert h.durum()["giris_gerekli"]
    h.atla()
    assert not h.durum()["giris_gerekli"] and h.durum()["atlandi"]
    h.cikis()
    assert h.durum()["giris_gerekli"]
    assert not h.durum(openrouter_bagli=True)["giris_gerekli"]


def test_dis_adres_izinli():
    assert H.dis_adres_izinli("https://openrouter.ai/auth?x=1")
    assert H.dis_adres_izinli("https://accounts.google.com/o/oauth2/v2/auth")
    assert not H.dis_adres_izinli("https://kotu.example/")
    assert not H.dis_adres_izinli("file:///etc/passwd") and not H.dis_adres_izinli(None)


# ------------------------------------------------------------------ panel uçları
def _kur(tmp_path):
    def istek(yontem, url, govde):
        if url.endswith("/auth/keys"):
            return {"key": "sk-or-uyg"}
        return {"data": []}
    router = OpenRouter(str(tmp_path / "anahtar.json"), istek=istek)
    uyg = Uygulama(lambda: None, Kadro(str(tmp_path / "o.json")), router, str(tmp_path / "isler"))
    acilan = []
    uyg.dis_ac = acilan.append
    srv = calistir(uyg, 0, tarayici_ac=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_port}", uyg, srv, acilan


def _iste(url, yontem="GET", govde=None, basliklar=None, ham=None):
    req = urllib.request.Request(url, data=ham if ham is not None else (json.dumps(govde).encode() if govde is not None else None),
                                 headers={"Content-Type": "application/json", **(basliklar or {})}, method=yontem)

    class Yonlendirmesiz(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        with urllib.request.build_opener(Yonlendirmesiz).open(req, timeout=10) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def test_uygulamada_openrouter_sistem_tarayicisinda(tmp_path):
    adres, uyg, srv, acilan = _kur(tmp_path)
    try:
        k, _, g = _iste(adres + "/api/hesap")
        d = json.loads(g)
        assert d["giris_gerekli"] and not d["openrouter"]
        k, _, g = _iste(adres + "/api/hesap/baslat", "POST", {"saglayici": "openrouter", "ac": True})
        r = json.loads(g)
        assert r["hazir"] and acilan == [r["adres"]]
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(r["adres"]).query))
        assert q["callback_url"].endswith("/geri") and q["code_challenge_method"] == "S256"
        # OpenRouter sistem tarayıcısında geri döner: uygulamaya yönlendirme yerine "tamam" sayfası
        k, h, g = _iste(adres + "/geri?" + urllib.parse.urlencode({"code": "abc", "state": q["state"]}))
        assert k == 200 and "Bağlandı" in g.decode()
        assert json.loads(_iste(adres + "/api/hesap")[2])["openrouter"] is True
        # tarayıcı modunda (ac yok) aynı sekmede yönlendirme
        r = json.loads(_iste(adres + "/api/hesap/baslat", "POST", {"saglayici": "openrouter"})[2])
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(r["adres"]).query))
        k, h, _ = _iste(adres + "/geri?" + urllib.parse.urlencode({"code": "abc", "state": q["state"]}))
        assert k == 302 and h["Location"] == "/?baglandi=1"
    finally:
        srv.shutdown()


def test_google_dugmesi_kimlik_yoksa_not_doner(tmp_path):
    adres, uyg, srv, acilan = _kur(tmp_path)
    try:
        r = json.loads(_iste(adres + "/api/hesap/baslat", "POST", {"saglayici": "google", "ac": True})[2])
        assert r["hazir"] is False and "Google" in r["not"] and acilan == []
        assert json.loads(_iste(adres + "/api/hesap/atla", "POST", {})[2])["ok"]
        assert json.loads(_iste(adres + "/api/hesap")[2])["giris_gerekli"] is False
        k, _, _ = _iste(adres + "/api/disari_ac", "POST", {"adres": "https://kotu.example/"})
        assert k == 400 and acilan == []
        k, _, _ = _iste(adres + "/api/disari_ac", "POST", {"adres": "https://openrouter.ai/"})
        assert k == 200 and acilan == ["https://openrouter.ai/"]
        k, _, _ = _iste(adres + "/api/hesap/atla", "POST", {}, {"Origin": "https://kotu.example"})
        assert k == 403                                    # başka siteden istek reddedilir
    finally:
        srv.shutdown()


def test_canli_agac_onizleme_ve_gecmis(tmp_path):
    adres, uyg, srv, _ = _kur(tmp_path)
    try:
        d = os.path.join(str(tmp_path / "isler"), "x1")
        os.makedirs(os.path.join(d, "js"))
        open(os.path.join(d, "index.html"), "w").write("<h1>merhaba</h1>")
        open(os.path.join(d, "js", "a.js"), "w").write("1")
        import threading as t, time
        uyg.isler["x1"] = {"id": "x1", "istek": "oyun", "durum": "basarili", "olaylar": [], "onay": None, "baslangic": time.time(),
                           "dizin": d, "sonuc": {"kullaniciya": "bitti", "dosyalar": ["index.html", "js/a.js"]},
                           "canli": {"asama": "bitti", "gorevler": [{"sira": 1, "havari": "h2", "baslik": "kod", "durum": "bitti"}]},
                           "_cevap": t.Event(), "_karar": None, "_hepsi": False, "_iptal": t.Event()}
        agac = json.loads(_iste(adres + "/api/is/x1/agac")[2])["dosyalar"]
        assert [x["yol"] for x in agac] == ["index.html", "js/a.js"]
        k, h, g = _iste(adres + "/onizleme/x1/index.html")
        assert k == 200 and g == b"<h1>merhaba</h1>" and "text/html" in h["Content-Type"]
        assert "sandbox" in h["Content-Security-Policy"]
        assert _iste(adres + "/onizleme/x1/../../etc/passwd")[0] == 404
        is_ = json.loads(_iste(adres + "/api/is/x1")[2])
        assert is_["canli"]["gorevler"][0]["havari"] == "h2"
        ozet = json.loads(_iste(adres + "/api/isler")[2])[0]
        assert ozet["son"] == "bitti" and ozet["dosya_sayisi"] == 2
        uyg._gecmise_yaz(uyg.isler["x1"])
        yeni = Uygulama(lambda: None, Kadro(str(tmp_path / "o2.json")), uyg.router, str(tmp_path / "isler"))
        assert yeni.isler["x1"]["istek"] == "oyun" and yeni.isler["x1"]["canli"]["asama"] == "bitti"
        ben = json.loads(_iste(adres + "/api/ben")[2])
        assert ben["nova"] and ben["uygulama"] is False and "surum" in ben
        html = _iste(adres + "/")[2].decode()
        assert "ISA'ya yaz..." in html and "OpenRouter ile bağlan" in html and "Google ile devam et" in html
        assert "Apple ile devam et" in html and "Atla / lokal kullan" in html and "Şef" not in html
    finally:
        srv.shutdown()


# ------------------------------------------------------------------ masaüstü başlatıcı
class _SahteSunucuUyg:
    def __init__(self, tmp_path):
        self.router = OpenRouter(str(tmp_path / "a.json"), istek=lambda *a: {"data": []})
        self.u = Uygulama(lambda: None, Kadro(str(tmp_path / "o.json")), self.router, str(tmp_path / "isler"))


def test_webview_yoksa_tarayiciya_duser(tmp_path, monkeypatch):
    monkeypatch.setattr(U, "not_goster", lambda *a: notlar.append(a))
    notlar, acilan = [], []

    def yok():
        raise ImportError("webview yok")
    s = U.baslat(lambda: _SahteSunucuUyg(tmp_path).u, webview_yukleyici=yok, tarayici_ac=acilan.append,
                 bekle_fn=lambda uyg, sure: None)
    assert s == "tarayici" and acilan and acilan[0].startswith("http://127.0.0.1:")
    assert notlar and "pywebview" in notlar[0][1] and "tarayıcında" in notlar[0][1]
    assert not os.path.exists(U.kilit_yolu())               # kapanınca kilit silinir


def test_webview_hata_verirse_tarayiciya_duser(tmp_path, monkeypatch):
    monkeypatch.setattr(U, "not_goster", lambda *a: None)
    acilan = []

    class Bozuk:
        def create_window(self, *a, **k):
            raise RuntimeError("WebView2 yok")
    s = U.baslat(lambda: _SahteSunucuUyg(tmp_path).u, webview_yukleyici=Bozuk, tarayici_ac=acilan.append,
                 bekle_fn=lambda uyg, sure: None)
    assert s == "tarayici" and len(acilan) == 1


def test_pencere_acilir_sunucu_calisir_ve_kapanir(tmp_path):
    goruldu = {}

    class Pencere:
        def __init__(self):
            self.events = None
        def restore(self): pass
        def show(self): goruldu["goster"] = True

    class SahteWebview:
        def create_window(self, baslik, url, **k):
            goruldu["baslik"], goruldu["url"] = baslik, url
            return Pencere()

        def start(self, func=None, **k):
            goruldu["gui"] = k.get("gui")
            # pencere açıkken sunucu cevap verir ve tek örnek kilidi yazılmıştır
            goruldu["ben"] = U._istek(goruldu["url"] + "api/ben")
            goruldu["acik"] = U.calisan_ornek()
    uyg = _SahteSunucuUyg(tmp_path).u
    s = U.baslat(lambda: uyg, webview_yukleyici=SahteWebview, tarayici_ac=lambda u: None)
    assert s == "pencere" and goruldu["baslik"] == "Nova Sl"
    assert goruldu["ben"]["nova"] and goruldu["ben"]["uygulama"] is True
    assert goruldu["acik"] == goruldu["url"]
    assert uyg.pencere_goster is not None
    assert U.calisan_ornek() is None                          # pencere kapandı: sunucu ve kilit gitti


def test_tek_ornek_ikinci_acilista_one_getirir(tmp_path):
    uyg = _SahteSunucuUyg(tmp_path).u
    one = []
    uyg.pencere_goster = lambda: one.append(1)
    srv = calistir(uyg, 0, tarayici_ac=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        U.kilit_yaz(srv.server_port)
        s = U.baslat(lambda: pytest.fail("ikinci örnek kurulmamalı"), webview_yukleyici=lambda: pytest.fail("pencere açılmamalı"))
        assert s == "zaten_acik" and one == [1]
    finally:
        srv.shutdown()
        U.kilit_sil()


def test_bayat_kilit_yok_sayilir(tmp_path):
    U.kilit_yaz(1)                                            # kapanmış eski uygulama
    assert U.calisan_ornek() is None


def test_cli_uygulama_komutu(monkeypatch, tmp_path):
    from motor import __main__ as M
    gelen = {}
    import motor.arayuz.uygulama as UM
    monkeypatch.setattr(UM, "baslat", lambda uyg_yap, port, tarayici, **k: gelen.update(port=port, tarayici=tarayici) or "tarayici")
    assert M.main(["uygulama", "--tarayici", "--calisma", str(tmp_path / "c")]) == 0
    assert gelen == {"port": 0, "tarayici": True}
