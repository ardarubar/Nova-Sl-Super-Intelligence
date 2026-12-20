# Nova Sl telefon uygulaması (Android)

<p>
<img src="docs/ekran/telefon-baglanti.png" alt="Bağlantı ekranı: dönen ISA halkası, QR ile bağlan, kayıtlı bilgisayarlar" width="24%">
<img src="docs/ekran/telefon-sohbet.png" alt="ISA ile sohbet" width="24%">
<img src="docs/ekran/telefon-cekmece.png" alt="Menü: sohbetler, ISA ve 12 havari" width="24%">
<img src="docs/ekran/telefon-proje.png" alt="Proje paneli" width="24%">
</p>

Telefon, bilgisayarındaki Nova Sl motoruna **her yerden** bağlanır: evde, işte, 4G'de. Modem ayarı, port açma,
sabit IP gerekmez. Motor her zaman bilgisayarda çalışır; telefon ona uzaktan talimat verir.

## Bir kez kurulum (2 dakika)
1. Telefona APK'yı kur: https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases/latest/download/NovaSl.apk (Android "bilinmeyen kaynak" izni sorarsa izin ver).
2. Bilgisayarda: Nova Sl uygulamasında **Ayarlar → Telefon → Telefon erişimini aç** (ya da terminalde `superzeka panel --telefon`).
   İlk seferde uzaktan erişim aracı (cloudflared, ~40 MB) kendiliğinden iner. Ekranda QR çıkar.
3. Telefonda Nova Sl'yi aç (dönen ISA halkası) → **QR ile bağlan** → bilgisayardaki QR'ı okut. Bitti.
   Kamera yoksa **Adresi elle gir**: bilgisayarda görünen adresi (ör. `192.168.1.20:8766`) yaz.

> Google Play: uygulama ileride Google Play'de de olacak. O zamana kadar APK ile kur; Play sürümü aynı uygulamadır.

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
Görünüm sade ve saf siyahtır (Grok benzeri). Ayarlar → Görünüm'den açık ya da sistem teması seçilebilir.
- **Açılış ve bağlantı ekranı**: açılışta ISA halkası döner. Bilgisayar bulunana kadar bağlantı ekranı görünür:
  büyük halka, **Nova Sl**, bağlantı durumu (**Bağlanıyor…** / **Bağlı** / **PC kapalı veya erişilemiyor** + **Tekrar dene**),
  altta **Kayıtlı bilgisayarlar** (dokun: bağlan, basılı tut: listeden kaldır), **QR ile bağlan**, **Adresi elle gir** ve **Nasıl bağlanırım?**.
  Uygulama son bağlandığın bilgisayarı hatırlar ve açılışta kendiliğinden ona bağlanır.
- **ISA sohbeti (ana ekran)**: ortada ISA ile sohbet. Senin mesajların sağda gri balonda, ISA'nın cevapları solda düz metin.
  Altta hap biçimli yazma kutusu: **+** metin dosyası ekler, mikrofon klavyenin sesle yazmasına götürür, yazınca **gönder** (↑),
  ISA çalışırken **durdur** (■) olur. Boş sohbette öneriler çıkar. ISA çalışırken "Planlıyorum… / Havariler çalışıyor (3/5)"
  satırı parıldar, ilerleme çubuğu dolar, son adımlar akar; **Canlı izle** ve **Durdur** düğmeleri vardır.
  İnternete bağlanma, program kurma, silme gibi işlerde **Onay gerekiyor** kartı çıkar: **İzin ver** / **Hepsine izin** / **Reddet**.
  Üstte: sol **menü**, ortada **ISA** ve modeli (dokun: model değiştir), sağda **proje paneli** ve **yeni sohbet**.
- **Menü (soldan açılan çekmece)**: arama, **Yeni sohbet**, **ISA**, son **Projeler** ve **12 havari** (renkli simge, son görevi, durumu:
  mavi nokta çalışıyor, yeşil bitti). En altta bilgisayarın ve **Ayarlar**. Geri tuşu çekmeceyi kapatır.
- **Havari**: ISA'nın ona verdiği görevler, durumları ve yazdığı dosyalar. API modunda modelini ve görevini buradan değiştirirsin.
- **Proje paneli**: projenin canlı önizlemesi (HTML sayfası çalışır hâlde, **büyüt** ile tam ekran), görevlerin ilerlemesi,
  dosya ağacı (dokun, önizle), plan haritası. Üstteki çiplerle önceki projelere geçilir.
- **Ayarlar**: çalışma modu (**Lokal** / **API**), lokal model menüsü, **OpenRouter'a bağlan**, ISA ve 12 havarinin modeli ve görevi,
  **⚡ Hepsine önerilen modelleri ata**, sabitlenen havariler, tema, **Bilgisayar değiştir**, **eşleşmeyi kaldır**.
- Bilgisayara ulaşılamazsa sohbetin üstünde kırmızı şerit ve **Tekrar dene** çıkar; internet yoksa bunu söyler.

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
