# Güvenlik politikası

## Desteklenen sürümler
Güvenlik düzeltmeleri yalnız **son sürüme** gelir. Son sürüm: [releases/latest](https://github.com/ardarubar/Nova-Sl-Super-Intelligence/releases/latest) (şu an v0.12.1).

| Sürüm | Destek |
|---|---|
| 0.12.x | ✅ |
| 0.11.x ve öncesi | ❌ (lütfen güncelle) |

## Açık bildirmek
Bir güvenlik açığı bulduysan **herkese açık konu (issue) açma**.
- GitHub'da depo sayfasında **Security → Report a vulnerability** ile özel olarak bildir:
  https://github.com/ardarubar/Nova-Sl-Super-Intelligence/security/advisories/new
- Bildirimde şunlar olsun: etkilenen sürüm ve işletim sistemi, açığı yeniden üretme adımları, olası etki.

Bildirimi aldığımızda en kısa sürede yanıt verir, düzeltme yayımlanana kadar ayrıntıları gizli tutarız. Düzeltme çıkınca sürüm notlarında (istersen adınla) teşekkür ederiz.

## Kapsam
Özellikle şunlarla ilgili bildirimler önemlidir:
- Motorun güvenlik kapısını (makine koruması, izin kartları) aşan komutlar
- Telefon eşleştirmesi, cihaz anahtarları ve şifreli tünel
- OpenRouter anahtarlarının (`~/.superzeka/anahtarlar.json`) sızması
- Proje önizlemesinin kum havuzundan (sandbox) çıkması

## Kullanıcılar için öneriler
- Nova Sl'yi ve APK'yı yalnız bu GitHub deposundan ya da https://ardarubar.github.io/Nova-Sl-Super-Intelligence/ adresinden indir.
- Anahtarlarını kimseyle paylaşma; telefon eşleşmesini kaybettiğin cihaz için uygulamadan hemen iptal et.
