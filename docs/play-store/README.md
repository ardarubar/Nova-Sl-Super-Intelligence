# Google Play hazırlığı (taslak — henüz yükleme yok)

Uygulama şimdilik GitHub sürümlerinden **APK** olarak dağıtılıyor. Bu klasör, ileride Google Play'e çıkmak için
gerekenleri bir arada tutar. Hiçbir şey Play Console'a yüklenmedi; yükleme kararı ve hesabı sahibindedir.

## Hazır olanlar

| Gereken | Durum | Nerede |
|---|---|---|
| Uygulama kimliği | `com.novasl.app` (değişmedi, değişmemeli) | `android/app/build.gradle` |
| Hedef API | `targetSdk 35` (Android 15), `compileSdk 35`, `minSdk 24` | `android/app/build.gradle` |
| Paket | **AAB** (`bundleRelease`); her derlemede `NovaSl-aab` eseri, sürümlerde `NovaSl.aab` | `.github/workflows/apk.yml` |
| İmza | Yayın anahtarı yalnız GitHub gizli değişkenlerinde (`NOVA_KEYSTORE`, `NOVA_KS_SIFRE`) | depoda anahtar yok |
| versionCode | `1000 + android-apk çalışma numarası`: her derlemede artar, hiç geri gitmez | `android/app/build.gradle` |
| versionName | sürüm etiketi (ör. `0.12.1`) | `apk.yml` → `NOVA_SURUM` |
| Simge 512×512 | `ikon-512.png` (32 bit PNG, kare; Play köşeleri kendisi yuvarlar) | bu klasör |
| Tanıtım görseli 1024×500 | `tanitim-1024x500.png` | bu klasör |
| Ekran görüntüleri | `ekran/*.png` (1080×1920, telefon) | bu klasör |
| Mağaza metni (TR) | kısa + uzun açıklama | `listeleme-tr.md` |
| Gizlilik politikası | https://ardarubar.github.io/Nova-Sl-Super-Intelligence/gizlilik.html | `site/gizlilik.html` |

Simge ve tanıtım görseli `araclar/ikon/uret.py` ile üretilir (tek kaynak: sitedeki halka + ortada ISA).

## İmza: Play App Signing
Play'e ilk yüklemede **Play App Signing** açılır. Önerilen yol: mevcut yayın anahtarını (**nova**) *yükleme anahtarı*
olarak kullanmak. Böylece GitHub'daki APK ile Play'deki uygulama farklı imzalı olur (Play kendi uygulama imzalama
anahtarıyla imzalar): kullanıcı APK'dan Play sürümüne geçerken uygulamayı **bir kez kaldırıp** Play'den kurar.
İki kanalın aynı imzayı taşıması istenirse ilk yüklemede "kendi anahtarını yükle" seçeneğiyle mevcut anahtar
Play'e verilir (PEPK aracıyla şifreli dışa aktarma). Karar sahibinindir; anahtar hiçbir zaman depoya girmez.

## Veri güvenliği formu (Data safety) — önerilen cevaplar
- Uygulama kullanıcı verisi **topluyor mu / paylaşıyor mu?** Hayır. (Veri yalnız kullanıcının kendi bilgisayarına gider;
  geliştiriciye ya da üçüncü tarafa gitmez. Google'ın tanımında kullanıcının kendi sunucusuna giden veri "toplama" sayılmaz.)
- Aktarımda şifreleme: uzaktan erişimde HTTPS (Cloudflare tüneli); ev ağında yerel HTTP (aynı Wi-Fi).
  Formda "veriler aktarımda şifrelenir" sorusuna dürüst cevap: **Evet, uzaktan erişimde**; ev ağı modu açıklamada belirtilir.
- Veri silme: uygulamayı kaldırmak ya da Ayarlar → "Bu telefonun eşleşmesini kaldır" her şeyi siler; hesap yoktur.
- İzinler: `CAMERA` (yalnız QR okutma), `INTERNET`.

## İçerik derecelendirmesi ve hedef kitle
- Kategori: **Verimlilik** (Productivity). Hedef kitle: 18+. Reklam yok. Uygulama içi satın alma yok.
- Yapay zekâ içeriği üreten uygulamalar için Play politikası: üretilen içerik kullanıcının kendi bilgisayarındaki
  modellerden gelir; uygulamada **içerik bildirme** yolu olarak GitHub konu sayfası gösterilebilir (gerekirse Ayarlar'a eklenir).

## Ön koşullar (sahibinin yapacakları)
1. Google Play geliştirici hesabı (tek seferlik ücret) ve kimlik doğrulama.
2. Yeni kişisel hesaplar için **kapalı test**: en az 12 test kullanıcısı, 14 gün (Play'in güncel kuralı; başvuru anında kontrol edin).
3. Play Console'da uygulama oluştur → `com.novasl.app` → `NovaSl.aab` yükle → bu klasördeki metin ve görselleri gir.

## Not
Daha önce mağaza dağıtımı ertelenmişti; sahibi şimdi Google Play'i ileriye planlıyor. Bu klasör yalnız hazırlıktır.
