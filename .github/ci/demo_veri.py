"""CI/ekran görüntüsü için örnek geçmiş: ISA'nın bitirdiği bir oyun projesi ve çalışan bir iş.
Kullanım: python .github/ci/demo_veri.py <calisma_klasoru>   (SUPERZEKA_EV ayarlıysa oraya da yazar)"""
import json
import os
import sys
import time

calisma = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/SuperZeka"))
ev = os.path.expanduser(os.environ.get("SUPERZEKA_EV", "~/.superzeka"))
isler = os.path.join(calisma, "isler")
gecmis = os.path.join(isler, ".gecmis")
os.makedirs(gecmis, exist_ok=True)
os.makedirs(ev, exist_ok=True)

simdi = time.time()
OYUN = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Top Oyunu</title>
<style>body{margin:0;font-family:system-ui;background:linear-gradient(160deg,#1e3a8a,#7c3aed);color:#fff;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center}
h1{margin:0 0 6px;font-size:44px}p{opacity:.85}#alan{position:relative;width:640px;height:360px;background:#ffffff18;border-radius:24px;overflow:hidden;box-shadow:0 20px 50px #0004}
#top{position:absolute;width:64px;height:64px;left:300px;top:140px;cursor:pointer}#skor{font-size:28px;font-weight:800;margin-top:14px}</style></head>
<body><h1>Topu Yakala!</h1><p>Topa tıkla, puan topla.</p><div id="alan"><img id="top" src="gorseller/top.svg" alt="top"></div>
<div id="skor">Puan: 12</div><script src="oyun.js"></script></body></html>"""
TOP = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="30" fill="#f59e0b"/>
<path d="M8 24c14 6 34 6 48 0M8 40c14-6 34-6 48 0" stroke="#fff" stroke-width="4" fill="none"/></svg>"""
JS = "let puan=12;const topEl=document.getElementById('top');topEl.onclick=()=>{puan++;document.getElementById('skor').textContent='Puan: '+puan;" \
     "topEl.style.left=Math.random()*560+'px';topEl.style.top=Math.random()*280+'px';};\n"

def is_yaz(kimlik, istek, dakika_once, durum, dosyalar, gorevler, harita, mesaj, asama="bitti", olaylar=None):
    d = os.path.join(isler, kimlik)
    for yol, icerik in dosyalar.items():
        tam = os.path.join(d, yol)
        os.makedirs(os.path.dirname(tam), exist_ok=True)
        with open(tam, "w", encoding="utf-8") as f:
            f.write(icerik)
    bas = simdi - dakika_once * 60
    kayit = {"id": kimlik, "istek": istek, "durum": durum, "baslangic": bas, "dizin": d,
             "olaylar": olaylar or [{"t": 1.0, "m": "ISA isteği inceliyor"}, {"t": 80.0, "m": f"bitti: {durum}"}],
             "sonuc": {"durum": durum, "kullaniciya": mesaj, "dosyalar": sorted(dosyalar), "calisma_dizini": d} if durum not in ("calisiyor",) else None,
             "canli": {"asama": asama, "proje": "Topu Yakala", "gorevler": gorevler, "harita": harita}}
    with open(os.path.join(gecmis, kimlik + ".json"), "w", encoding="utf-8") as f:
        json.dump(kayit, f, ensure_ascii=False)

harita = [{"yol": "index.html", "aciklama": "oyun sayfası ve skor tablosu"}, {"yol": "oyun.js", "aciklama": "tıklama, puan, topun yer değiştirmesi"},
          {"yol": "gorseller/top.svg", "aciklama": "turuncu top görseli"}, {"yol": "README.md", "aciklama": "nasıl oynanır"}]
gorevler = [{"sira": 1, "havari": "h1", "baslik": "Proje yapısını kur", "durum": "bitti"},
            {"sira": 2, "havari": "h8", "baslik": "Top görselini çiz (SVG)", "durum": "bitti"},
            {"sira": 3, "havari": "h2", "baslik": "Oyun mantığını yaz", "durum": "bitti"},
            {"sira": 4, "havari": "h3", "baslik": "Tıklama ve skoru test et", "durum": "bitti"},
            {"sira": 5, "havari": "h5", "baslik": "README yaz", "durum": "bitti"}]
is_yaz("20261214-091500-demo", "Bana basit bir top oyunu yap: index.html, oyun.js ve gorseller/top.svg", 95, "basarili",
       {"index.html": OYUN, "oyun.js": JS, "gorseller/top.svg": TOP, "README.md": "# Topu Yakala\n\nindex.html dosyasını aç, topa tıkla.\n"},
       gorevler, harita, "Oyun hazır! index.html dosyasını açıp topa tıklayarak puan toplayabilirsin. Top her tıklamada yeni bir yere zıplıyor.")
g2 = [{"sira": 1, "havari": "h1", "baslik": "Skor tablosu için yapı", "durum": "bitti"},
      {"sira": 2, "havari": "h2", "baslik": "En yüksek skoru kaydet (localStorage)", "durum": "calisiyor"},
      {"sira": 3, "havari": "h8", "baslik": "Skor ekranını tasarla", "durum": "bekliyor"},
      {"sira": 4, "havari": "h12", "baslik": "Sonucu gözden geçir", "durum": "bekliyor"}]
is_yaz("20261214-094000-demo", "Oyuna en yüksek skor tablosu ekle", 3, "basarili",
       {"index.html": OYUN, "oyun.js": JS, "gorseller/top.svg": TOP, "README.md": "# Topu Yakala\n", "skor.js": "// en yüksek skor\n"},
       g2, harita + [{"yol": "skor.js", "aciklama": "en yüksek skoru saklar"}],
       "Skor tablosunu ekledim: en yüksek puanın tarayıcıda saklanıyor ve oyun bitince gösteriliyor.", asama="bitti")
# ISA ve havarilere örnek modeller (API modu görünümü)
kadro = {"sef": {"model": "anthropic/claude-sonnet-4.5", "taban_url": "https://openrouter.ai/api/v1", "anahtar_env": "SUPERZEKA_OPENROUTER", "kaynak": "openrouter"}}
for i, m in enumerate(["deepseek/deepseek-chat", "qwen/qwen3-coder", "google/gemini-2.5-flash", "google/gemini-2.5-pro", "deepseek/deepseek-chat",
                       "qwen/qwen3-235b", "google/gemini-2.5-flash", "anthropic/claude-sonnet-4.5", "openai/gpt-5", "deepseek/deepseek-chat",
                       "qwen/qwen3-235b", "google/gemini-2.5-flash"], 1):
    kadro[f"h{i}"] = {"model": m, "taban_url": "https://openrouter.ai/api/v1", "anahtar_env": "SUPERZEKA_OPENROUTER", "kaynak": "openrouter"}
with open(os.path.join(ev, "odacik.json"), "w", encoding="utf-8") as f:
    json.dump(kadro, f, ensure_ascii=False, indent=1)
with open(os.path.join(ev, "anahtarlar.json"), "w", encoding="utf-8") as f:
    json.dump({"openrouter": "sk-or-demo-anahtar"}, f)
with open(os.path.join(ev, "mod.json"), "w", encoding="utf-8") as f:
    json.dump({"mod": "api"}, f)
print("demo veri hazır:", calisma, ev)
