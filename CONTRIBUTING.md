# Katkı rehberi

Nova Sl'ye katkı vermek istediğin için teşekkürler! Bu sayfa hata bildirmeyi, öneri sunmayı ve kod göndermeyi anlatır.

## Hata ya da öneri
- Önce [açık konulara](https://github.com/ardarubar/Nova-Sl-Super-Intelligence/issues) bak; aynı konu varsa oraya ekle.
- Yeni konu açarken **Hata bildirimi** ya da **Özellik önerisi** şablonunu seç.
- Hata bildirirken şunları yaz: işletim sistemi, Nova Sl sürümü (`superzeka --version`), çalışma modu (Lokal / API), ne yaptın, ne bekledin, ne oldu.
- Güvenlik açıklarını herkese açık konu olarak **açma**; [SECURITY.md](SECURITY.md)'deki yolu izle.

## Geliştirme ortamı
```bash
git clone https://github.com/ardarubar/Nova-Sl-Super-Intelligence.git
cd Nova-Sl-Super-Intelligence
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[gelistirme]"
python -m pytest motor/tests -q
```
Python 3.10 ya da üstü gerekir. Lokal model ile denemek için `pip install -e ".[yerel]"`, masaüstü penceresi için `".[uygulama]"`.

## Kod gönderme (pull request)
1. Depoyu çatalla (fork), `main`'den yeni bir dal aç: `git checkout -b duzeltme/kisa-aciklama`.
2. Değişikliği küçük ve tek konulu tut. Yeni davranış için `motor/tests` altına test ekle.
3. Göndermeden önce testleri çalıştır: `python -m pytest motor/tests -q`.
4. Pull request'i `main` dalına aç; ne değiştiğini ve nasıl denediğini Türkçe yaz.
5. `main`'e birleştirme depo sahibinin onayıyla yapılır.

## Kurallar
- Kullanıcının gördüğü metinler **Türkçe** olur.
- Planlayıcı model her yerde **ISA** diye anılır; 12 çalışan model **havari**, ikisinin birlikte dönüşü **çark**.
- Model dosyalarını (`*.gguf`), anahtarları ya da `.env` dosyalarını depoya ekleme.
- Bağlantılarda yalnız GitHub adreslerini kullan: depo `https://github.com/ardarubar/Nova-Sl-Super-Intelligence`, site `https://ardarubar.github.io/Nova-Sl-Super-Intelligence/`.

## Lisans
Gönderdiğin katkılar projenin [MIT lisansı](LICENSE) altında yayımlanır.
