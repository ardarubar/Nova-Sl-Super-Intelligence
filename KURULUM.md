# Nova Sl kurulum

Mağaza gerekmez: her sistemde **tek terminal satırı**, sonra **Nova Sl** simgesi gelir (Windows: masaüstü ve Başlat menüsü, macOS: Launchpad ve Uygulamalar, Linux: uygulama menüsü). Tıklayınca uygulama kendi penceresinde açılır.

![Nova Sl masaüstü uygulaması](docs/ekran/masaustu.png)

## Windows 10 / 11
1. Başlat menüsünde **PowerShell** yaz, aç.
2. Bu satırı yapıştır, Enter:
   `irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex`
3. Kurulum önce sorar: **1) Lokal** (güçlü bilgisayar: bilgisayardaki model hem ISA hem 12 havari olur) ya da **2) API** (zayıf bilgisayar: lokal model kurulmaz, ISA ve havariler internetteki modeller).
   Lokal seçersen: Python → motor → **ikinci menü: model** → llama motoru → model indirilir. Menüde modeller boyutu ve en az RAM ile yazar; bilgisayarının RAM'ine göre uygun olan **ÖNERİLEN** diye işaretlidir (1.7B / 4B / 8B / Coder 7B / 14B). Numarasını yaz, Enter. İndirme ilerleme çubuğuyla görünür (yüzde, MB/s, inen/toplam MB), yarıda kalırsa devam eder.
   API seçersen: Python → motor, kurulum hemen biter. Sonra uygulamada **OpenRouter ile bağlan**.
4. **Kurulum tamamlandi** yazınca masaüstündeki (ya da Başlat menüsündeki) **Nova Sl**'ye çift tıkla: uygulama kendi penceresinde açılır (konsol penceresi yok).
   İlk açılışta: **OpenRouter ile bağlan** (API modu), Google / Apple ile devam et ya da **Atla / lokal kullan**.
   Telefon erişimi kapalı başlar; açmak için uygulamada **Ayarlar → Telefon** ya da terminalde `superzeka panel --telefon`.
   Lokal model kurulamazsa (eski işlemci vb.) kurulum kendiliğinden **API** moduna geçer.

İnternetten tek satır istemezsen: GitHub sayfasında **Code → Download ZIP**, sonra aşağıdaki 2. madde.

## Windows uyarıları
1. **Önerilen yol yukarıdaki PowerShell satırıdır**: hiçbir dosya indirmen gerekmez, aşağıdaki uyarılar çoğu zaman hiç çıkmaz.
2. **ZIP ile kuruyorsan** ve Windows "Bu dosyalar açılamıyor" / "İnternet güvenlik ayarlarınız…" derse: ZIP dosyasına sağ tıkla → **Özellikler** → alttaki **Engellemeyi kaldır** kutusunu işaretle → **Tamam**. Sonra ZIP'e sağ tıkla → **Tümünü ayıkla**, açılan klasörde **kur.bat**'a çift tıkla.
3. **SmartScreen** "Windows bilgisayarınızı korudu" derse: **Ek bilgi** → **Yine de çalıştır**.
4. **Antivirüs**: Nova Sl'nin dosyaları GitHub'a her gönderimde Microsoft Defender ile otomatik taranır ve temiz çıkar ([tarama sonuçları](https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/actions/workflows/defender.yml)).

## macOS
**Terminal**'de: `curl -fsSL https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz | tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh`
Aynı iki soru (mod, sonra Lokal'de model). Python yoksa kurulum kendisi indirir. Apple Silicon'da lokal model Metal ile hızlanır (derleme gerekirse önce `xcode-select --install`). Bitince **Launchpad**'de **Nova Sl**.

## Linux
`curl -fsSL https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz | tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh`
(Gerekenler: curl. Python 3.10+ yoksa kurulum kendisi indirir.) Bitince uygulama menüsünde **Nova Sl**.
Soru sormadan: `./kur.sh --mod yerel --model orta` ya da `./kur.sh --mod api` (Windows: `NOVASL_MOD=api`, `NOVASL_MODEL=orta`).

## Sonra
- Uygulama: `superzeka uygulama` (tarayıcıda: `superzeka uygulama --tarayici`)  ·  Telefon: `superzeka panel --telefon`  ·  Model: `superzeka model`
- Mod değiştirmek: `superzeka mod yerel` ya da `superzeka mod api` (uygulamada: Ayarlar → Çalışma modu).
- Lokal model menüsü uygulamada da var: **Ayarlar → Lokal model**. Her model boyutu ve en az RAM ile yazar, önerilen işaretlidir; **İndir** deyince ilerleme çubuğu (yüzde, inen/toplam) görünür, bitince **Seç**. Telefonda da Ayarlar'dan yapılır.
- API modu: uygulamada OpenRouter ile bağlan → Hızlı kurulum (ISA + 12 havariye model atanır).
- Google ile giriş için uygulama sahibi bir Google OAuth "masaüstü uygulaması" istemci kimliği ekler: `NOVASL_GOOGLE_CLIENT_ID` (ve varsa `NOVASL_GOOGLE_CLIENT_SECRET`) ortam değişkeni ya da `~/.superzeka/hesap_ayar.json` içinde `"google_client_id"`. Apple için Apple geliştirici hesabı: `NOVASL_APPLE_CLIENT_ID`, `NOVASL_APPLE_REDIRECT_URI` (kayıtlı https adres), `NOVASL_APPLE_CLIENT_SECRET` (imzalı JWT).
- Anahtarlar sadece senin bilgisayarında durur.

## Telefon
APK: https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk
Bilgisayarda **Ayarlar → Telefon → Telefon erişimini aç**, telefonda **QR kodu okut**. Telefon uygulaması masaüstüyle aynı görünümdedir: ISA ve 12 havari listesi, ISA ile sohbet, havari görevleri, proje paneli, onay kartları, ayarlar. Ayrıntılar: [TELEFON.md](TELEFON.md)
