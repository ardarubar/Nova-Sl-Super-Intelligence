# Nova Sl: Super Intelligence

<p align="center"><img src="motor/arayuz/mobil/ikon-192.png" width="96" alt="Nova Sl"></p>

<p align="center"><b>Bir isteği yapay zekâ ekibine böler, ürünü bilgisayarında gerçek araçlarla kendisi inşa eder.</b><br>
Açık kaynak · ücretsiz · Windows ve Linux · Android uygulamasıyla telefondan yönetilir</p>

<p align="center">
<a href="https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/releases/latest">⬇️ Son sürüm</a> ·
<a href="https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk">📱 Android APK</a> ·
<a href="https://ardarubar-debug.github.io/Nova-Sl-Super-Intelligence/">🌐 Web sitesi</a>
</p>

---

## Nasıl çalışır

Nova Sl'nin ortasında **ISA** (beyin) durur, etrafında **12 havari** (çark) döner. Sonuç dağınık parçalar değil, **tek klasörde tek parça, çalışan bir projedir.**

1. **ISA planlar.** İsteğini okur, projenin **tek dosya haritasını** (hangi dosya nerede, ne işe yarar) ve **ortak kurallarını** (isimler, arayüzler, stil) çizer. İşi en çok 12 göreve böler, sıralar, hangisinin hangisini beklediğini yazar.
2. **Çark döner.** Havariler görevleri sırayla yapar. Hepsi **aynı proje klasörüne**, haritadaki yollara yazar ve kendinden öncekilerin dosyalarını görür. Haritanın dışına düşen bir yol haritaya oturtulur ya da reddedilir. **Motor** her çıktıyı anında uygular.
3. **ISA birleştirir.** Bütün projeyi okur, parçaları birbirine bağlar, eksik ya da yanlışı düzeltir (en çok 3 tur). Sana çalışır ürün teslim edilir.

![Nova Sl ISA mimarisi](docs/sema.png)

### İki çalışma modu (kurulumda seçilir)

| | **Lokal** | **API** |
|---|---|---|
| Kimin için | güçlü bilgisayar | zayıf bilgisayar |
| ISA (beyin) | bilgisayardaki model | OpenRouter vb. API modeli |
| 12 havari (çark) | aynı lokal model, sırayla | her slota istediğin API modeli |
| İnternet | gerekmez | gerekir |
| Kurulan | motor + llama.cpp + model | sadece motor |

Sonradan değiştirmek: panelde **Çalışma modu**, telefonda **Ayarlar**, ya da `superzeka mod yerel` / `superzeka mod api`.

## Kurulum

### Windows 10 / 11
Başlat menüsünde **PowerShell** aç, bu satırı yapıştır, Enter:

```powershell
irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex
```

Kurulum önce modu sorar:
- **1) Lokal**: Python (yoksa kendisi kurar) → motor → llama motoru → model menüsü. Önerilen **orta** (Qwen3 4B, ~2,5 GB); çok güçlü bilgisayarda **buyuk** (8B).
- **2) API**: Python → motor. Lokal model kurulmaz; panelde OpenRouter'a bağlanıp ISA'ya ve havarilere model seçersin.

Bitince masaüstüne ve Başlat menüsüne **Nova Sl** kısayolu gelir; panel tarayıcıda açılır (telefon erişimi kapalı başlar, istersen panelden açarsın). Lokal model kurulamazsa kurulum kendiliğinden API moduna geçer.
Tek satır istemezsen: yeşil **Code → Download ZIP**, ardından aşağıdaki 2. maddeye bak.

### Windows uyarıları
1. **Önerilen yol yukarıdaki PowerShell satırıdır**: hiçbir dosya indirmen gerekmez, aşağıdaki uyarılar çoğu zaman hiç çıkmaz.
2. **ZIP ile kuruyorsan** ve Windows "Bu dosyalar açılamıyor" / "İnternet güvenlik ayarlarınız…" derse: ZIP dosyasına sağ tıkla → **Özellikler** → alttaki **Engellemeyi kaldır** kutusunu işaretle → **Tamam**. Sonra ZIP'e sağ tıkla → **Tümünü ayıkla**, açılan klasörde **kur.bat**'a çift tıkla.
3. **SmartScreen** "Windows bilgisayarınızı korudu" derse: **Ek bilgi** → **Yine de çalıştır**.
4. **Antivirüs**: Nova Sl'nin dosyaları GitHub'a her gönderimde Microsoft Defender ile otomatik taranır ve temiz çıkar ([tarama sonuçları](https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/actions/workflows/defender.yml)).

### Linux
```bash
curl -fsSL https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz | tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh
```
Gerekenler: curl, Python 3.10+, `python3-venv`. `superzeka` bulunamazsa: `export PATH="$HOME/.local/bin:$PATH"`

Soru sormadan kurmak: `./kur.sh --mod yerel --model orta` ya da `./kur.sh --mod api` (Windows'ta `-Mod yerel -Model orta`).

## Kullanım
1. Masaüstündeki **Nova Sl**'ye tıkla ya da `superzeka` yaz: panel tarayıcıda açılır (`http://localhost:8765`).
2. **Lokal** modda hemen yazabilirsin. **API** modunda önce **OpenRouter'a bağlan** (tek tık, anahtar kopyalamak yok), sonra **Hızlı kurulum** ISA'ya ve 12 havariye önerilen modelleri atar.
3. İsteğini yaz: "Bana top oyunu yap". ISA'nın planını ve havarileri canlı izlersin.
4. Proje `~/SuperZeka/isler/<id>` klasörüne düşer; panelden ve telefondan açılır.

Komut satırı:
```bash
superzeka yap "notlar.txt adında bir dosyaya merhaba yaz"
superzeka mod             # şu anki mod; superzeka mod yerel | api
superzeka model           # lokal model menüsü (liste, indir, dene)
superzeka dugumler        # motorun araçları
```

## Telefon uygulaması (Android)
1. Telefonda **[NovaSl.apk](https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk)** bağlantısını aç, inen dosyaya dokun, **Yükle** (bilinmeyen kaynak izni sorarsa ver).
2. Bilgisayarda: `superzeka panel --telefon` ya da panelde **📱 Telefonu bağla**.
3. Telefonda **QR kodu okut** → ekrandaki QR'ı okut.

**Her yerden çalışır** (evde, işte, 4G'de): bilgisayar sana özel şifreli bir tünel açar, yalnız eşleşmiş telefonun girebilir. Modem ayarı gerekmez. Ayrıntılar: [TELEFON.md](TELEFON.md)

## Güvenlik
- **Makine koruması**: `rm -rf /`, disk biçimlendirme, `C:\Windows` silme, bilgisayarı kapatma gibi komutlar reddedilir.
- **İzin kartı**: internete çıkmak, program kurmak, dosya silmek senin onayını bekler.
- **İzole havariler**: modeller ayrı süreçte çalışır, motora dokunamaz; motoru yalnızca çark sürer.
- **Anahtar sende**: OpenRouter anahtarı yalnız bilgisayarında, kilitli dosyada (`~/.superzeka/anahtarlar.json`) durur; telefona gitmez.
- Telefon anahtarları özet (sha256) olarak saklanır, panelden tek tıkla iptal edilir.

## Bilinen sınırlar
- Lokal mod işlemciye yüklenir: 4 çekirdekli bir bilgisayarda küçük bir oyun 10 ila 15 dakika sürebilir. Ekran kartı ya da API modu çok daha hızlıdır.
- Telefondan erişim için bilgisayar açık kalmalı.
- macOS henüz yok.
- Erken sürüm: hata görürsen [issue aç](https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence/issues).

## Geliştiriciler
```bash
pip install pytest . && python -m pytest motor/tests -q
```
Belgeler: [KURULUM.md](KURULUM.md) · [TELEFON.md](TELEFON.md) · [PLAN.md](PLAN.md)

## English
Nova Sl is an open-source AI orchestration engine for Windows and Linux. A planner model, **ISA**, draws one file map and shared rules for the whole project and splits the request into up to 12 ordered tasks. **12 worker models** (the wheel) write into the same project folder, each seeing the map and the files already written, while a tool engine applies every output immediately behind a safety gate and approval prompts. ISA then reads the whole project, links and fixes it, and hands you one working result. Choose **Local** mode (one local llama.cpp model plays ISA and all 12 workers, offline) or **API** mode (OpenRouter models, nothing heavy installed). Includes a web panel and an Android app that works from anywhere. Windows: `irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex`. UI is in Turkish.

## Lisans
MIT. `motor/_ucuncu/qrcode` BSD lisanslıdır.
