# Nova Sl kurulum

## Windows 10 / 11
1. Başlat menüsünde **PowerShell** yaz, aç.
2. Bu satırı yapıştır, Enter:
   `irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex`
3. Kurulum önce sorar: **1) Lokal** (güçlü bilgisayar: bilgisayardaki model hem ISA hem 12 havari olur) ya da **2) API** (zayıf bilgisayar: lokal model kurulmaz, ISA ve havariler internetteki modeller).
   Lokal seçersen: Python → motor → llama motoru → model menüsü. Menüde **orta** (Qwen3 4B, 2.5 GB) önerilir; çok güçlü bilgisayarda **buyuk** (8B).
   API seçersen: Python → motor. Sonra panelde OpenRouter'a bağlanıp ISA'ya ve havarilere model seçersin.
4. Masaüstündeki (ya da Başlat menüsündeki) **Nova Sl** kısayoluna çift tıkla: panel tarayıcıda açılır.
   Telefon erişimi kapalı başlar; açmak için panelde **📱 Telefonu bağla** ya da terminalde `superzeka panel --telefon` (QR terminalde görünür).
   Lokal model kurulamazsa (eski işlemci vb.) kurulum kendiliğinden **API** moduna geçer.

İnternetten tek satır istemezsen: GitHub sayfasında **Code → Download ZIP**, sonra aşağıdaki 2. madde.

## Windows uyarıları
1. **Önerilen yol yukarıdaki PowerShell satırıdır**: hiçbir dosya indirmen gerekmez, aşağıdaki uyarılar çoğu zaman hiç çıkmaz.
2. **ZIP ile kuruyorsan** ve Windows "Bu dosyalar açılamıyor" / "İnternet güvenlik ayarlarınız…" derse: ZIP dosyasına sağ tıkla → **Özellikler** → alttaki **Engellemeyi kaldır** kutusunu işaretle → **Tamam**. Sonra ZIP'e sağ tıkla → **Tümünü ayıkla**, açılan klasörde **kur.bat**'a çift tıkla.
3. **SmartScreen** "Windows bilgisayarınızı korudu" derse: **Ek bilgi** → **Yine de çalıştır**.
4. **Antivirüs**: Nova Sl'nin dosyaları GitHub'a her gönderimde Microsoft Defender ile otomatik taranır ve temiz çıkar ([tarama sonuçları](https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/actions/workflows/defender.yml)).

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
