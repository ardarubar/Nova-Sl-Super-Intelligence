# Nova Sl: Super Intelligence

<p align="center"><img src="motor/arayuz/mobil/ikon-192.png" width="96" alt="Nova Sl"></p>

<p align="center"><b>Bir isteği yapay zekâ ekibine böler, ürünü bilgisayarında gerçek araçlarla kendisi inşa eder.</b><br>
Açık kaynak · ücretsiz · masaüstü uygulaması: Windows, macOS ve Linux · Android uygulamasıyla telefondan yönetilir</p>

<p align="center">
<a href="https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases/latest">⬇️ Son sürüm (v0.12.1)</a> ·
<a href="https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk">📱 Android APK</a> ·
<a href="https://ardarubar.github.io/Nova-Sl-Super-Intelligence/">🌐 Web sitesi</a>
</p>

<p align="center"><img src="docs/ekran/masaustu.png" alt="Nova Sl masaüstü uygulaması: solda ISA ve 12 havari, ortada sohbet, sağda canlı proje paneli" width="100%"></p>
<p align="center">
<img src="docs/ekran/telefon-baglanti.png" alt="Telefon: bağlantı ekranı, dönen ISA halkası" width="23%">
<img src="docs/ekran/telefon-sohbet.png" alt="Telefon: ISA ile sohbet" width="23%">
<img src="docs/ekran/telefon-cekmece.png" alt="Telefon: menü, ISA ve 12 havari" width="23%">
<img src="docs/ekran/telefon-proje.png" alt="Telefon: proje paneli" width="23%">
</p>

---

## Hızlı kurulum (mağaza yok, tek satır)

| Sistem | Yapıştır, Enter | Sonra |
|---|---|---|
| **Windows 10/11** (PowerShell) | `irm https://raw.githubusercontent.com/ardarubar/Nova-Sl-Super-Intelligence/main/kur.ps1 \| iex` | Masaüstünde ve Başlat menüsünde **Nova Sl** |
| **macOS** (Terminal) | `curl -fsSL https://github.com/ardarubar/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz \| tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh` | **Launchpad**'de ve **Uygulamalar**'da **Nova Sl** |
| **Linux** (terminal) | aynı `curl … \| tar xz && cd … && ./kur.sh` satırı | Uygulama menüsünde **Nova Sl** |
| **Android** | [NovaSl.apk](https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk) | **QR ile bağlan**, bilgisayardaki QR'ı okut |

Ayrıntılar aşağıda ve [KURULUM.md](KURULUM.md)'de.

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
| Kurulan | motor + llama.cpp + menüden seçilen model | sadece motor |

Sonradan değiştirmek: uygulamada **Ayarlar → Çalışma modu**, telefonda **Ayarlar**, ya da `superzeka mod yerel` / `superzeka mod api`.

## Kurulum

### Windows 10 / 11
Başlat menüsünde **PowerShell** aç, bu satırı yapıştır, Enter:

```powershell
irm https://raw.githubusercontent.com/ardarubar/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex
```

Kurulum önce modu sorar:
- **1) Lokal**: Python (yoksa kendisi kurar) → motor → **model menüsü** → llama motoru → model indirilir (ilerleme çubuğuyla). Seçtiğin model hem ISA hem 12 havari olur.
- **2) API**: Python → motor. Lokal model kurulmaz, kurulum hemen biter; uygulamada **OpenRouter ile bağlan**, ISA'ya ve havarilere model seçilir.

Bitince **Kurulum tamamlandi** yazar; masaüstüne ve Başlat menüsüne **Nova Sl** kısayolu gelir. Tıklayınca uygulama **kendi penceresinde** açılır (konsol penceresi yok). Lokal model kurulamazsa kurulum kendiliğinden API moduna geçer.
Tek satır istemezsen: yeşil **Code → Download ZIP**, ardından aşağıdaki 2. maddeye bak.

### Model menüsü (Lokal)
Kurulum bilgisayarının RAM'ini (Windows'ta işlemcinin AVX2 desteğini, Mac'te Apple Silicon'u) okur ve uygun modeli **ÖNERİLEN** diye işaretler; numarasını yazman yeter.

| No | Model | İndirme | En az RAM |
|---|---|---|---|
| 1 | Qwen3 1.7B · hızlı, zayıf bilgisayar | 1,8 GB | 4 GB |
| 2 | Qwen3 4B · en dengeli | 2,5 GB | 8 GB |
| 3 | Qwen3 8B · daha akıllı | 5,0 GB | 16 GB |
| 4 | Qwen2.5 Coder 7B · kod yazmada güçlü | 4,7 GB | 16 GB |
| 5 | Qwen3 14B · en akıllı | 9,0 GB | 32 GB |

İndirme yarıda kalırsa aynı komut kaldığı yerden devam eder: `superzeka model indir orta`. Sonradan değiştirmek: uygulamada **Ayarlar → Lokal model** ya da `superzeka model`.

### Windows uyarıları
1. **Önerilen yol yukarıdaki PowerShell satırıdır**: hiçbir dosya indirmen gerekmez, aşağıdaki uyarılar çoğu zaman hiç çıkmaz.
2. **ZIP ile kuruyorsan** ve Windows "Bu dosyalar açılamıyor" / "İnternet güvenlik ayarlarınız…" derse: ZIP dosyasına sağ tıkla → **Özellikler** → alttaki **Engellemeyi kaldır** kutusunu işaretle → **Tamam**. Sonra ZIP'e sağ tıkla → **Tümünü ayıkla**, açılan klasörde **kur.bat**'a çift tıkla.
3. **SmartScreen** "Windows bilgisayarınızı korudu" derse: **Ek bilgi** → **Yine de çalıştır**.
4. **Antivirüs**: Nova Sl'nin dosyaları GitHub'a her gönderimde Microsoft Defender ile otomatik taranır ve temiz çıkar ([tarama sonuçları](https://github.com/ardarubar/Nova-Sl-Super-Intelligence/actions/workflows/defender.yml)).

### macOS (Apple Silicon ve Intel)
**Terminal**'i aç, yapıştır, Enter:
```bash
curl -fsSL https://github.com/ardarubar/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz | tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh
```
Python 3.10+ yoksa kurulum (yönetici şifresi istemeden) kendi Python'unu indirir. Apple Silicon'da lokal model **Metal** ile hızlanır; derleme gerekirse önce `xcode-select --install`. Bitince **Launchpad**'de ve `~/Applications` klasöründe **Nova Sl** uygulaması olur.

### Linux
```bash
curl -fsSL https://github.com/ardarubar/Nova-Sl-Super-Intelligence/archive/refs/heads/main.tar.gz | tar xz && cd Nova-Sl-Super-Intelligence-main && ./kur.sh
```
Gerekenler: curl (Python 3.10+ yoksa kurulum kendisi indirir). Bitince uygulama menüsünde **Nova Sl** olur (`~/.local/share/applications/nova-sl.desktop`). `superzeka` bulunamazsa: `export PATH="$HOME/.local/bin:$PATH"`

Soru sormadan kurmak: `./kur.sh --mod yerel --model orta` ya da `./kur.sh --mod api` (Windows'ta `-Mod yerel -Model orta` ya da `NOVASL_MOD` / `NOVASL_MODEL` ortam değişkenleri).

## Kullanım
1. **Nova Sl**'ye tıkla (Windows: masaüstü / Başlat, macOS: Launchpad, Linux: uygulama menüsü) ya da `superzeka uygulama` yaz. Uygulama kendi penceresinde açılır; ikinci kez tıklarsan açık olan öne gelir. Pencere bileşeni yoksa uygulama kısa bir notla tarayıcıda açılır.
2. İlk açılışta giriş ekranı: büyük **OpenRouter ile bağlan** düğmesi (tek tık, anahtar kopyalamak yok), altında **Google ile devam et** ve **Apple ile devam et** (bu ikisi uygulama sahibinin kimlik bilgisi eklemesini ister, aşağıya bak). Lokal modda giriş gerekmez: **Atla / lokal kullan**.

   <img src="docs/ekran/masaustu-giris.png" alt="Giriş ekranı" width="420">
3. API modunda **Hızlı kurulum** ISA'ya ve 12 havariye önerilen modelleri atar.
4. Ortada ISA ile sohbet et: "Bana top oyunu yap". Solda ISA ve 12 havari (son mesajları ve saatleriyle), sağda **canlı proje paneli**: dosya ağacı, ana dosyanın ya da HTML sayfasının önizlemesi, plan haritası ve havarilerin görevleri (bitti / çalışıyor / sırada).
5. Proje `~/SuperZeka/isler/<id>` klasörüne düşer; uygulamadan **Klasörü aç** ile ya da telefondan açılır.
6. Ayarlar (sol altta adının yanındaki ⚙): hesap, çalışma modu, **lokal model menüsü** (her model için boyut ve en az RAM, önerilen işaretli; **İndir** deyince ilerleme çubuğu yüzde ve inen/toplam boyutla görünür, sonra **Seç**), ISA ve havarilerin modeli/rolü, telefon eşleştirme, güvenlik ve onaylar.

Komut satırı:
```bash
superzeka uygulama        # masaüstü uygulaması (--tarayici: tarayıcıda)
superzeka panel           # eski yol: tarayıcıda panel (http://localhost:8765)
superzeka yap "notlar.txt adında bir dosyaya merhaba yaz"
superzeka mod             # şu anki mod; superzeka mod yerel | api
superzeka model           # lokal model menüsü (liste, indir AD, oneri, dene)
superzeka dugumler        # motorun araçları
```

## Telefon uygulaması (Android)
Sade, saf siyah bir uygulama (Grok benzeri). Açılışta **ISA halkası** döner; bilgisayar bulunana kadar bağlantı ekranı çıkar:
**QR ile bağlan**, **Adresi elle gir**, **kayıtlı bilgisayarlar** ve bağlantı durumu (bağlanıyor / bağlı / PC kapalı + Tekrar dene).
Ana ekran **ISA ile sohbet**: hap biçimli yazma kutusu (dosya ekle, sesle yaz, gönder / durdur), çalışırken akan ilerleme.
Soldaki **menü**: yeni sohbet, ISA, son projeler ve **12 havari** (son görevi ve durumu). Sağ üstteki ekran simgesi **proje panelini** açar:
canlı önizleme, görevlerin ilerlemesi, dosya ağacı. Tehlikeli bir adımda **Onay gerekiyor** kartı çıkar: İzin ver / Hepsine izin / Reddet.
**Ayarlar**: çalışma modu (Lokal / API), lokal model indirme, OpenRouter bağlantısı, ISA ve havarilerin modeli, tema, bilgisayar değiştirme, eşleşmeyi kaldırma.
Uygulama şimdilik APK olarak dağıtılır; ileride Google Play'de de olacak. [Gizlilik politikası](https://ardarubar.github.io/Nova-Sl-Super-Intelligence/gizlilik.html)

1. Telefonda **[NovaSl.apk](https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk)** bağlantısını aç, inen dosyaya dokun, **Yükle** (bilinmeyen kaynak izni sorarsa ver).
2. Bilgisayarda: uygulamada **Ayarlar → Telefon → Telefon erişimini aç** ya da `superzeka panel --telefon`.
3. Telefonda Nova Sl'yi aç → **QR ile bağlan** → ekrandaki QR'ı okut.

> Telefonunda v0.12.0 ya da daha eski Nova Sl varsa yeni APK'dan önce eskisini **bir kez kaldır** (uygulamanın imza anahtarı yenilendi; Android imzası değişen uygulamayı üstüne kurmaz). Ayrıntı: [TELEFON.md](TELEFON.md)

**Her yerden çalışır** (evde, işte, 4G'de): bilgisayar sana özel şifreli bir tünel açar, yalnız eşleşmiş telefonun girebilir. Modem ayarı gerekmez. Ayrıntılar: [TELEFON.md](TELEFON.md)

## Güvenlik
- **Makine koruması**: `rm -rf /`, disk biçimlendirme, `C:\Windows` silme, bilgisayarı kapatma gibi komutlar reddedilir.
- **İzin kartı**: internete çıkmak, program kurmak, dosya silmek senin onayını bekler.
- **İzole havariler**: modeller ayrı süreçte çalışır, motora dokunamaz; motoru yalnızca çark sürer.
- **Anahtar sende**: OpenRouter anahtarı yalnız bilgisayarında, kilitli dosyada (`~/.superzeka/anahtarlar.json`) durur; telefona gitmez.
- Telefon anahtarları özet (sha256) olarak saklanır, uygulamadan tek tıkla iptal edilir.
- Proje önizlemesi kum havuzlu (sandbox) bir çerçevede açılır; üretilen kod uygulamanın ayarlarına dokunamaz.

## Bilinen sınırlar
- Lokal mod işlemciye yüklenir: 4 çekirdekli bir bilgisayarda küçük bir oyun 10 ila 15 dakika sürebilir. Ekran kartı ya da API modu çok daha hızlıdır.
- Telefondan erişim için bilgisayar açık kalmalı.
- **Google / Apple ile giriş** uygulama sahibinin kimlik bilgisi eklemesini gerektirir (`NOVASL_GOOGLE_CLIENT_ID`; Apple için Apple geliştirici hesabı ve `NOVASL_APPLE_CLIENT_ID`). Eklenmemişse düğme kısa bir not gösterir; OpenRouter ve lokal kullanım etkilenmez.
- Uygulama imzasız: Windows SmartScreen bir kez uyarabilir; macOS'ta kurulumun oluşturduğu uygulama yerelde yapıldığı için Gatekeeper uyarısı çıkmaz.
- Erken sürüm: hata görürsen [issue aç](https://github.com/ardarubar/Nova-Sl-Super-Intelligence/issues/new/choose) (hata ve öneri şablonları hazır). Güvenlik açıkları için: [SECURITY.md](SECURITY.md).

## Geliştiriciler
```bash
pip install -e ".[gelistirme]" && python -m pytest motor/tests -q
```
Katkı vermek için: [CONTRIBUTING.md](CONTRIBUTING.md). Sürüm notları: [Releases](https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases).

Belgeler: [KURULUM.md](KURULUM.md) · [TELEFON.md](TELEFON.md) · [PLAN.md](PLAN.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)

## English
Nova Sl is an open-source AI orchestration engine with a native desktop app for Windows, macOS and Linux. A planner model, **ISA**, draws one file map and shared rules for the whole project and splits the request into up to 12 ordered tasks. **12 worker models** (the wheel) write into the same project folder, each seeing the map and the files already written, while a tool engine applies every output immediately behind a safety gate and approval prompts. ISA then reads the whole project, links and fixes it, and hands you one working result. Choose **Local** mode (one local llama.cpp model plays ISA and all 12 workers, offline) or **API** mode (OpenRouter models, nothing heavy installed). Installers ask Local vs API; Local shows a model menu (1.7B to 14B GGUF) with the RAM-based recommendation marked and a resumable download progress bar. The desktop app (pywebview) shows ISA and the 12 workers on the left, the chat in the middle and a live project panel (file tree, preview, plan, task progress) on the right; first start offers "Connect with OpenRouter" (OAuth PKCE). Also includes an Android app in the same visual language (ISA + 12 workers list, chat, worker detail, live project panel, approvals, settings) that reaches the PC from anywhere through a private tunnel. Windows: `irm https://raw.githubusercontent.com/ardarubar/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex`. UI is in Turkish.

## Lisans
MIT. `motor/_ucuncu/qrcode` BSD lisanslıdır.
