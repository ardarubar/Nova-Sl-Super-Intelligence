# Nova Sl kurulum

## Windows 10 / 11
1. Başlat menüsünde **PowerShell** yaz, aç.
2. Bu satırı yapıştır, Enter:
   `irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex`
3. Kurulum şunları kendisi yapar: Python yoksa kurar → motoru kurar → llama motorunu kurar → model menüsünü açar.
   Menüde **orta** (Qwen3 4B, 2.5 GB) önerilir. Zayıf bilgisayarda **kucuk**.
4. Masaüstündeki **Nova Sl** kısayoluna çift tıkla: panel tarayıcıda açılır, telefon QR'ı terminalde görünür.

İnternetten tek satır istemezsen: GitHub sayfasında **Code → Download ZIP**, klasörü aç, **kur.bat**'a çift tıkla.
Windows "bilinmeyen yayıncı" uyarısı verirse: **Ek bilgi → Yine de çalıştır**.

## Linux
`curl -fsSL https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz | tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh`
(Gerekenler: curl, Python 3.10+, python3-venv.)

## Sonra
- Panel: `superzeka`  ·  Telefon: `superzeka panel --telefon`  ·  Model: `superzeka model`
- Şef ve havariler: panelde OpenRouter'a bağlan → Hızlı kurulum. Bağlamazsan lokal model tek başına çalışır.
- Anahtarlar sadece senin bilgisayarında durur.

## Not
`nova-sl.pages.dev` Türkiye'de erişime engelli (pages.dev'in tamamı). Türkiye'den GitHub adreslerini kullan.
