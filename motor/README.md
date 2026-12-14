# Nova Sl motoru (geliştirici notu)

Kurulum, kullanım ve güvenlik için ana belge: [../README.md](../README.md) ve [../KURULUM.md](../KURULUM.md).
Bu dosya yalnız motorun iç yapısını anlatır. Linux, macOS ve Windows 10/11'de çalışır.

## Mimari: ISA + 12 havari + motor

```
KULLANICI ─istek─► ISA  (isteği inceler, TEK proje haritası + ortak sözleşmeler, ≤12 göreve böler, sıralar)
                   12 HAVARİ (her biri kendi görevini AYNI proje klasörüne, haritadaki yollara yazar)
               ─► ÇARK (görevleri sırayla motora uygular: dosya yazma, komut, test)
               ─► ISA birleştirir (parçaları bağlar, eksik/yanlışı düzeltir) ─► kullanıcıya geri bildirim
```

İki mod (kurulumda seçilir, sonra `superzeka mod yerel|api`):
- **yerel (Lokal)**: bilgisayardaki tek GGUF modeli (llama.cpp) hem ISA hem 12 havaridir.
- **api**: ISA ve havariler OpenAI uyumlu API'lerden (çoğunlukla OpenRouter); lokal model kurulmaz.

## Dosyalar
    core.py        Dugum, Param, Risk, Baglam, Kayit (+ eklenti yükleyici)
    workflow.py    DAG iş akışı: paralel katmanlar, {{ şablon }}, kosul, her_biri, tekrar
    gate.py        Makine koruma kapısı: yasak kalıplar (yalnız komut/kod parametrelerinde), risk eşiği, onay, JSONL günlük
    sandbox.py     Süreç sınırları: zaman aşımı, bellek/CPU (Linux/macOS), anahtar gizleme, UTF-8 ortam
    beyin.py       Gömülü (llama.cpp) ve uzak model arka uçları, düğüm planlayıcı
    cark.py        ISA / havari / birleştir döngüsü; dosyaları tek proje klasörüne oturtur
    odacik/        calisan.py: ISA + havari istemleri (API modunda izole `python -I` sürecinde çalışır)
    arayuz/        uygulama.py (masaüstü penceresi, pywebview; tek örnek; olmazsa tarayıcı), panel.html (üç bölmeli arayüz),
                   sunucu.py (yerel API, önizleme, giriş geri dönüşleri), telefon PWA ve tünel
    hesap.py       OpenRouter/Google/Apple girişi: OAuth 2.0 + PKCE yardımcıları, hesap durumu
    modeller.py    lokal model kataloğu, RAM/AVX2/Apple Silicon algılama + öneri, devam eden indirme, ilerleme çubuğu
    nodes/         sistem, dosya, web, veri/kontrol, geliştirme/medya/ai düğümleri
    plugins/       buraya atılan .py dosyası otomatik yeni düğüm olur

## Risk seviyeleri
OKUMA < YAZMA (otomatik izinli) < AG < SISTEM < YIKICI (onay ister).
Silme, metni komut olarak çalıştırma (`iex`, `Invoke-Expression`, `python -c`, `cmd /c` ...) ve .NET çağrıları
(`[IO.Directory]::Delete` ...) onay ister. Yasak kalıplar (kök/sistem klasörünü silmek, diski biçimlendirmek,
bilgisayarı kapatmak) her durumda reddedilir; dosya içeriğinde geçmeleri sorun değildir.

## Komut satırı
    superzeka                    # masaüstü uygulaması (= superzeka uygulama)
    superzeka uygulama [--tarayici] [--port N]
    superzeka panel              # tarayıcıda panel (eski yol, 127.0.0.1:8765)
    superzeka --version
    superzeka yap "istek"        # ISA + havariler terminalde
    superzeka mod [yerel|api]
    superzeka model [liste|menu|oneri|indir AD|sec AD|sil AD|dene]   # menu --cikti F: kurulum betikleri için
    superzeka odacik liste       # kadro: isa (iç adı sef), h1..h12
    superzeka odacik ata h2 --url https://openrouter.ai/api/v1 --model-id <model> --anahtar-env OPENROUTER_API_KEY
    superzeka dugumler
    python -m pytest motor/tests -q

Ayar klasörü `~/.superzeka` (değiştirmek için `SUPERZEKA_EV`).

## Yeni düğüm eklemek
    from motor.core import Dugum, Param, Risk, dugum
    @dugum
    class Benim(Dugum):
        ad = "benim.isim"; kategori = "eklenti"; risk = Risk.OKUMA
        parametreler = [Param("girdi")]
        def calistir(self, b, p): return {"sonuc": p["girdi"]}

Eski sürüm notları git geçmişindedir.
