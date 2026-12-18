# Nova Sl telefon uygulaması (Android)

<p>
<img src="docs/ekran/telefon-ana.png" alt="ISA ve 12 havari" width="24%">
<img src="docs/ekran/telefon-sohbet.png" alt="ISA ile sohbet" width="24%">
<img src="docs/ekran/telefon-havari.png" alt="Havari görevleri" width="24%">
<img src="docs/ekran/telefon-proje.png" alt="Proje paneli" width="24%">
</p>

Telefon, bilgisayarındaki Nova Sl motoruna **her yerden** bağlanır: evde, işte, 4G'de. Modem ayarı, port açma,
sabit IP gerekmez. Motor her zaman bilgisayarda çalışır; telefon ona uzaktan talimat verir.

## Bir kez kurulum (2 dakika)
1. Telefona APK'yı kur: https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk (Android "bilinmeyen kaynak" izni sorarsa izin ver).
2. Bilgisayarda: Nova Sl uygulamasında **Ayarlar → Telefon → Telefon erişimini aç** (ya da terminalde `superzeka panel --telefon`).
   İlk seferde uzaktan erişim aracı (cloudflared, ~40 MB) kendiliğinden iner. Ekranda QR çıkar.
3. Telefonda Nova Sl'yi aç → **QR kodu okut** → bilgisayardaki QR'ı okut. Bitti.

> **Eski uygulaman varsa (v0.12.0 ve öncesi) bir kez sil, sonra yeniden kur.** Bir sonraki sürümden itibaren uygulama
> yeni, gizli bir imza anahtarıyla imzalanıyor (eski anahtar herkese açıktı). Android imzası değişen uygulamayı
> üstüne kurmaz ("Uygulama yüklenmedi" / "paket çakışıyor" der). Telefonda Nova Sl'ye uzun bas → **Kaldır**, sonra
> yukarıdaki bağlantıdan yeni APK'yı kur ve bilgisayardaki QR'ı **bir kez yeniden okut**. Bu yalnız bir kez gerekir;
> sonraki güncellemeler yine üstüne kurulur.

## Uzaktan erişim nasıl çalışır (sana özel ağ)
- Bilgisayar Cloudflare'e **dışarı doğru şifreli bir tünel** açar (HTTPS). Dışarıdan bilgisayarına kapı açılmaz;
  tünel sadece telefon kapısına bağlıdır, panelin yerel kapısı dışarı açılmaz.
- Tünelden gelen her istek **cihaz anahtarı** ister. Sadece QR'ı okutmuş telefonun anahtarı vardır.
- Tünel adresi motor her yeniden başladığında değişir. Motor yeni adresi **sana özel gizli bir kanala imzalı** bırakır;
  telefon bağlantı koparsa bu kanala bakar, **imzayı doğrular** ve kendiliğinden yeni adrese geçer. İmzası tutmayan
  adrese asla gitmez (kimse telefonunu sahte bir adrese yönlendiremez). İmza sırrı yalnız bilgisayarda ve telefonunda durur.
- Buluşma kanalı varsayılan olarak ntfy.sh'tir; kendi sunucunu kullanmak için `SUPERZEKA_BULUSMA=https://...`.
- Kendi alan adın varsa sabit adresli tünel de olur: Cloudflare Zero Trust'ta tünel oluştur, `~/.superzeka/cihazlar.json`
  içindeki `ayar` bölümüne `tunel_token` ve `tunel_adres` yaz.
- Sadece ev Wi-Fi'ı istiyorsan: `superzeka panel --telefon --sadece-ev` (geri açmak için `--her-yerden`), ya da paneldeki düğme.

## Kullanım
Görünüm masaüstü uygulamasıyla aynıdır (açık tema; Ayarlar'dan koyu ya da sistem teması seçilebilir).
- **Ana ekran**: sol üstte senin harfin (Ayarlar), sağ üstte **ara** ve **+** (yeni sohbet). Altında büyük yuvarlak simgeler: **ISA** ve sabitlediğin 3 havari
  (Ayarlar → Üst sıradaki havariler). Onun altında **12 havari**: renkli simge, ad, son görevi ya da durumu, saat. Çalışan havarinin simgesinde mavi nokta,
  biteninde yeşil nokta görünür. ISA bir adım için onay bekliyorsa en üstte sarı **onay** kartı çıkar.
- **ISA sohbeti** (ISA'ya dokun): isteğini yaz ("ISA'ya yaz..."), **+** ile metin dosyası ekle, mikrofonla sesle yaz (klavyenin mikrofonu). Senin mesajların sağda koyu,
  ISA'nınkiler solda açık gri balonda; üretilen dosyalar dosya kartı olarak gelir. Çalışırken ilerleme çubuğu, **Canlı izle** ve **Durdur** görünür.
  İnternete bağlanma, program kurma, silme gibi işlerde **Onay gerekiyor** kartı çıkar: **İzin ver** / **Hepsine izin** / **Reddet**.
- **Havari** (listeden birine dokun): ISA'nın ona verdiği görevler, her görevin durumu (bitti / çalışıyor / sırada) ve yazdığı dosyalar. API modunda modelini ve görevini buradan değiştirirsin.
- **Proje paneli** (sohbetin sağ üstündeki ekran simgesi ya da bir dosya kartı): projenin canlı önizlemesi (HTML sayfası çalışır hâlde, **büyüt** ile tam ekran),
  görevlerin ilerlemesi, dosya ağacı (dokun, önizle), plan haritası. Üstteki çiplerle önceki projelere geçilir.
- **Ayarlar**: çalışma modu (**Lokal** / **API**), lokal model menüsü (İndir → ilerleme çubuğu → Seç), **OpenRouter'a bağlan** (açılan sayfada giriş yap, **Authorize**, çıkan kodu yapıştır),
  ISA ve 12 havarinin modeli ve görevi, **⚡ Hepsine önerilen modelleri ata**, tema, **eşleşmeyi kaldır**.

## Güvenlik
- Telefon erişimi kapalı başlar: masaüstü kısayolu yalnız paneli açar. Sen açınca (panelde **📱 Telefonu bağla** ya da
  `superzeka panel --telefon`) açılır ve sen **Erişimi kapat** diyene kadar sonraki açılışlarda da açık kalır.
  **Erişimi kapat** tüneli de kapatır.
- Windows'ta telefon erişimini ilk açışında **Windows Defender Güvenlik Duvarı** Python için izin sorabilir:
  **Özel ağlar**'a izin ver ki telefon ev Wi-Fi'ından bağlanabilsin (tünel için gerekmez).
- QR tek kullanımlık ve 10 dakika geçerli. Her telefon kendi anahtarını alır; anahtar bilgisayarda sadece özet (sha256) olarak durur.
- Panelde **Bağlı telefonlar** listesinden her telefonu tek tıkla çıkarabilirsin.
- OpenRouter anahtarı telefona gitmez, bilgisayarda kalır.
- Tehlikeli işler (silme, program kurma, internete çıkma) her zaman senin onayını ister.

## Bağlanamıyorsan
- Bilgisayar açık ve `superzeka` çalışıyor mu? Bilgisayar uykuya geçerse telefon ulaşamaz.
- Paneldeki telefon penceresinde "Uzaktan erişim açık" yazıyor mu? Hata yazıyorsa bilgisayarın internetini kontrol et.
- Eski bir QR ile eşleştiysen (uzaktan erişimden önce), QR'ı bir kez yeniden okut.
- Yeni APK "Uygulama yüklenmedi" diyorsa: telefondaki eski Nova Sl'yi kaldır, sonra yeniden kur (imza değişti, bir kez gerekir).
