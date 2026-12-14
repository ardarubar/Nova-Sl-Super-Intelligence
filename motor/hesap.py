"""Hesap / giriş: OpenRouter, Google ve Apple ile bağlanma (OAuth 2.0 + PKCE, ağsız yardımcılar test edilir).

- OpenRouter: asıl bağlantı. Kullanıcı OpenRouter'da giriş yapar, onaylar; OpenRouter
  http://localhost:<port>/geri?code=... adresine döner, kod + code_verifier ile
  POST https://openrouter.ai/api/v1/auth/keys yapılır ve gelen API anahtarı
  ~/.superzeka/anahtarlar.json'a (yalnız kullanıcı okur) yazılır. (motor/odacik/router.py)
- Google: "yüklü uygulama" akışı (PKCE + loopback yönlendirme, RFC 8252). İstemci kimliği
  NOVASL_GOOGLE_CLIENT_ID (ya da ~/.superzeka/hesap_ayar.json "google_client_id"). Google masaüstü
  istemcileri bir "client secret" de verir (gizli sayılmaz): NOVASL_GOOGLE_CLIENT_SECRET.
- Apple: "Sign in with Apple" (web). NOVASL_APPLE_CLIENT_ID (Services ID) gerekir; Apple yalnız
  kayıtlı https dönüş adreslerine izin verir (NOVASL_APPLE_REDIRECT_URI) ve kod takası için
  imzalı bir client_secret (JWT) ister (NOVASL_APPLE_CLIENT_SECRET). Bunlar Apple geliştirici
  hesabı gerektirir.

Google/Apple girişi yalnız kimliği (ad, e-posta) uygulamada göstermek içindir; model erişimi
OpenRouter (API modu) ya da lokal modelle olur. Lokal modda giriş isteğe bağlıdır.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.parse
import urllib.request


GOOGLE_YETKI = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
APPLE_YETKI = "https://appleid.apple.com/auth/authorize"
APPLE_TOKEN = "https://appleid.apple.com/auth/token"
SAGLAYICILAR = ("google", "apple")
NOTLAR = {
    "google": "Google ile giriş için uygulama sahibinin bir Google istemci kimliği eklemesi gerekiyor "
              "(NOVASL_GOOGLE_CLIENT_ID). Şimdilik OpenRouter ile bağlanabilir ya da lokal kullanabilirsin.",
    "apple": "Apple ile giriş için uygulama sahibinin Apple geliştirici hesabıyla bir kimlik eklemesi gerekiyor "
             "(NOVASL_APPLE_CLIENT_ID). Şimdilik OpenRouter ile bağlanabilir ya da lokal kullanabilirsin.",
}


# ------------------------------------------------------------------ PKCE (RFC 7636)
def b64url(ham: bytes) -> str:
    return base64.urlsafe_b64encode(ham).rstrip(b"=").decode("ascii")


def pkce_dogrulayici(uzunluk: int = 64) -> str:
    """43..128 karakterlik code_verifier (yalnız [A-Za-z0-9-._~])."""
    if not 43 <= uzunluk <= 128:
        raise ValueError("code_verifier 43..128 karakter olmalı")
    return secrets.token_urlsafe(uzunluk)[:uzunluk]


def pkce_meydan(dogrulayici: str) -> str:
    """S256 code_challenge = base64url(sha256(verifier)), dolgu (=) yok."""
    return b64url(hashlib.sha256(dogrulayici.encode("ascii")).digest())


def pkce_cifti() -> tuple[str, str]:
    d = pkce_dogrulayici()
    return d, pkce_meydan(d)


def jwt_govde(jeton: str) -> dict:
    """id_token'ın gövdesini (imzayı denetlemeden) çözer. Jeton doğrudan Google/Apple'dan TLS ile
    alındığı için (OpenID Connect Core 3.1.3.7) yalnız ad/e-posta göstermek amacıyla yeterlidir."""
    try:
        govde = jeton.split(".")[1]
        govde += "=" * (-len(govde) % 4)
        return json.loads(base64.urlsafe_b64decode(govde))
    except Exception:
        return {}


# ------------------------------------------------------------------ ayarlar
def _ev() -> str:
    return os.path.expanduser(os.environ.get("SUPERZEKA_EV", "~/.superzeka"))


def _ayar_yolu() -> str:
    return os.path.join(_ev(), "hesap_ayar.json")


def _hesap_yolu() -> str:
    return os.path.join(_ev(), "hesap.json")


def _oku(yol: str) -> dict:
    try:
        with open(yol, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _yaz(yol: str, d: dict):
    os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
    fd = os.open(yol, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    try:
        os.chmod(yol, 0o600)
    except OSError:
        pass


def istemci_kimligi(saglayici: str) -> str:
    return (os.environ.get(f"NOVASL_{saglayici.upper()}_CLIENT_ID") or
            _oku(_ayar_yolu()).get(f"{saglayici}_client_id") or "").strip()


def _ortam(saglayici: str, alan: str) -> str:
    return (os.environ.get(f"NOVASL_{saglayici.upper()}_{alan.upper()}") or
            _oku(_ayar_yolu()).get(f"{saglayici}_{alan.lower()}") or "").strip()


def hazir_mi(saglayici: str) -> bool:
    return bool(istemci_kimligi(saglayici))


# ------------------------------------------------------------------ hesap
class Hesap:
    """Giriş durumu (~/.superzeka/hesap.json) ve Google/Apple OAuth akışları."""

    def __init__(self, istek=None):
        self._bekleyen: dict[str, dict] = {}       # state -> {saglayici, dogrulayici, donus, zaman}
        self._istek = istek or _http_form

    # ---- durum
    def durum(self, openrouter_bagli: bool = False) -> dict:
        h = _oku(_hesap_yolu())
        return {"kullanici": h.get("kullanici"), "atlandi": bool(h.get("atlandi")),
                "giris_gerekli": not (openrouter_bagli or h.get("kullanici") or h.get("atlandi")),
                "openrouter": openrouter_bagli,
                "saglayicilar": {s: {"hazir": hazir_mi(s), "not": "" if hazir_mi(s) else NOTLAR[s]}
                                 for s in SAGLAYICILAR}}

    def atla(self) -> dict:
        h = _oku(_hesap_yolu()); h["atlandi"] = True; _yaz(_hesap_yolu(), h)
        return h

    def cikis(self):
        h = _oku(_hesap_yolu()); h.pop("kullanici", None); h.pop("atlandi", None); _yaz(_hesap_yolu(), h)

    def kullanici_kaydet(self, k: dict):
        h = _oku(_hesap_yolu()); h["kullanici"] = k; _yaz(_hesap_yolu(), h)

    # ---- akış
    def baslat(self, saglayici: str, donus: str) -> str:
        """Yetki adresini döndürür (tarayıcıda açılır). donus: http://127.0.0.1:<port>/hesap/<s>/geri"""
        if saglayici not in SAGLAYICILAR:
            raise ValueError(f"bilinmeyen sağlayıcı: {saglayici}")
        kimlik = istemci_kimligi(saglayici)
        if not kimlik:
            raise LookupError(NOTLAR[saglayici])
        if saglayici == "apple":
            donus = _ortam("apple", "redirect_uri") or donus
        dogrulayici, meydan = pkce_cifti()
        durum = secrets.token_urlsafe(24)
        self._bekleyen = {k: v for k, v in self._bekleyen.items() if time.time() - v["zaman"] < 900}
        self._bekleyen[durum] = {"saglayici": saglayici, "dogrulayici": dogrulayici, "donus": donus,
                                 "zaman": time.time(), "nonce": secrets.token_urlsafe(16)}
        return yetki_adresi(saglayici, kimlik, donus, meydan, durum, self._bekleyen[durum]["nonce"])

    def tamamla(self, saglayici: str, kod: str, durum: str, kullanici_json: str | None = None) -> dict:
        b = self._bekleyen.pop(durum, None)
        if not b or b["saglayici"] != saglayici:
            raise PermissionError("giriş isteği bulunamadı ya da süresi doldu, tekrar dene")
        alanlar = {"client_id": istemci_kimligi(saglayici), "code": kod, "code_verifier": b["dogrulayici"],
                   "grant_type": "authorization_code", "redirect_uri": b["donus"]}
        gizli = _ortam(saglayici, "client_secret")
        if gizli:
            alanlar["client_secret"] = gizli
        elif saglayici == "apple":
            raise LookupError("Apple kod takası için NOVASL_APPLE_CLIENT_SECRET (imzalı JWT) gerekli")
        cevap = self._istek(GOOGLE_TOKEN if saglayici == "google" else APPLE_TOKEN, alanlar)
        bilgi = jwt_govde(cevap.get("id_token", ""))
        if bilgi.get("nonce") and bilgi["nonce"] != b["nonce"]:
            raise PermissionError("kimlik jetonu bu girişe ait değil")
        ad = bilgi.get("name") or bilgi.get("given_name") or ""
        if not ad and kullanici_json:                  # Apple adı yalnız ilk girişte form ile yollar
            try:
                n = json.loads(kullanici_json).get("name") or {}
                ad = " ".join(x for x in (n.get("firstName"), n.get("lastName")) if x)
            except ValueError:
                pass
        k = {"saglayici": saglayici, "ad": ad or (bilgi.get("email") or "").split("@")[0] or "Kullanıcı",
             "eposta": bilgi.get("email", ""), "resim": bilgi.get("picture", "")}
        self.kullanici_kaydet(k)
        return k


def yetki_adresi(saglayici: str, kimlik: str, donus: str, meydan: str, durum: str, nonce: str = "") -> str:
    if saglayici == "google":
        q = {"client_id": kimlik, "redirect_uri": donus, "response_type": "code", "scope": "openid email profile",
             "code_challenge": meydan, "code_challenge_method": "S256", "state": durum, "prompt": "select_account"}
        if nonce:
            q["nonce"] = nonce
        return GOOGLE_YETKI + "?" + urllib.parse.urlencode(q)
    q = {"client_id": kimlik, "redirect_uri": donus, "response_type": "code id_token", "scope": "name email",
         "response_mode": "form_post", "state": durum, "code_challenge": meydan, "code_challenge_method": "S256"}
    if nonce:
        q["nonce"] = nonce
    return APPLE_YETKI + "?" + urllib.parse.urlencode(q)


def _http_form(url: str, alanlar: dict) -> dict:
    veri = urllib.parse.urlencode(alanlar).encode()
    req = urllib.request.Request(url, data=veri, headers={"Content-Type": "application/x-www-form-urlencoded",
                                                          "Accept": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


DIS_ADRESLER = ("https://openrouter.ai/", "https://accounts.google.com/", "https://appleid.apple.com/",
                "https://github.com/ardarubar-debug/", "https://ardarubar-debug.github.io/")


def dis_adres_izinli(url: str) -> bool:
    """Uygulamanın sistem tarayıcısında açmasına izin verilen adresler (giriş sayfaları, proje sayfası)."""
    return isinstance(url, str) and url.startswith(DIS_ADRESLER)
