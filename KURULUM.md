# Nova Sl kurulum

## Windows 10 / 11
1. Başlat menüsünde **PowerShell** yaz, aç.
2. Bu satırı yapıştır, Enter:
   `irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex`
3. Kurulum önce sorar: **1) Lokal** (güçlü bilgisayar: bilgisayardaki model hem ISA hem 12 havari olur) ya da **2) API** (zayıf bilgisayar: lokal model kurulmaz, ISA ve havariler internetteki modeller).
   Lokal seçersen: Python → motor → llama motoru → model menüsü. Menüde **orta** (Qwen3 4B, 2.5 GB) önerilir; çok güçlü bilgisayarda **buyuk** (8B).
   API seçersen: Python → motor. Sonra panelde OpenRouter'a bağlanıp ISA'ya ve havarilere model seçersin.
4. Masaüstündeki **Nova Sl** kısayoluna çift tıkla: panel tarayıcıda açılır, telefon QR'ı terminalde görünür.

İnternetten tek satır istemezsen: GitHub sayfasında **Code → Download ZIP**, klasörü aç, **kur.bat**'a çift tıkla.
Windows "bilinmeyen yayıncı" uyarısı verirse: **Ek bilgi → Yine de çalıştır**.

## Linux
`curl -fsSL https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz | tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh`
(Gerekenler: curl, Python 3.10+, python3-venv.)

## Sonra
- Panel: `superzeka`  ·  Telefon: `superzeka panel --telefon`  ·  Model: `superzeka model`
- Mod değiştirmek: `superzeka mod yerel` ya da `superzeka mod api` (panelde: Çalışma modu).
- API modu: panelde OpenRouter'a bağlan → Hızlı kurulum (ISA + 12 havariye model atanır).
- Anahtarlar sadece senin bilgisayarında durur.

## Telefon
APK: https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk · eşleştirme: [TELEFON.md](TELEFON.md)
