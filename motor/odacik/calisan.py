"""Odacık işçisi: ISA + 12 havari. SADECE standart kütüphane, motora bağımlılığı yoktur.

İki çalışma şekli:
  API modu  : ayrı, izole süreçte (python -I) çalışır; stdin JSON → stdout JSON; modeller API'den.
  Lokal mod : motor bu dosyayı modül olarak yükler, `cagir` ile lokal modeli verir; ISA da
              12 havari de aynı lokal modeldir.

Kipler:
  planla    : ISA isteği inceler, TEK proje haritası (dosya yapısı + ortak sözleşmeler) çıkarır,
              en çok 12 göreve böler, sıralar, havarilere dağıtır, bağımlılıkları yazar.
  dalga     : bir grup görevi havarilere yaptırır. Her havari ortak haritayı ve projenin
              O ANKİ dosyalarını görür; dosyalarını haritadaki yollara yazar.
  birlestir : ISA bütün projeyi okur, parçaları birbirine bağlar, eksik/yanlışı düzeltir,
              kullanıcıya geri bildirim verir.
"""
import json
import os
import platform
import re
import sys
import time
import urllib.error
import urllib.request
import threading
from concurrent.futures import ThreadPoolExecutor

_KILITLER, _KK = {}, threading.Lock()


def sistem_metni() -> str:
    """ISA ve havariler komut yazarken işletim sistemini ve kabuğu bilsin."""
    if os.name == "nt":
        return f"Windows {platform.release()} · kabuk: Windows PowerShell 5.1 ('&&' YOK, komutları ';' ile ayır; df/ls -la/grep yerine Get-PSDrive, Get-ChildItem, Select-String)"
    return f"{platform.system()} · kabuk: bash"


def _sinir(slot):
    """Aynı sunucuya aynı anda en çok slot['paralel'] istek (yerel tek model için 1)."""
    with _KK:
        k = slot["taban_url"].rstrip("/")
        if k not in _KILITLER:
            _KILITLER[k] = threading.BoundedSemaphore(max(1, int(slot.get("paralel") or 8)))
        return _KILITLER[k]


def model_cagir(slot, sistem, kullanici, zaman_asimi=180, json_mod=False):
    zaman_asimi = int(slot.get("zaman_asimi") or zaman_asimi)
    anahtar = os.environ.get(slot.get("anahtar_env") or "", "")
    govde = {"model": slot["model"], "temperature": slot.get("sicaklik", 0.3),
             "messages": [{"role": "system", "content": sistem}, {"role": "user", "content": kullanici}]}
    if json_mod and slot.get("json_destegi", True):
        govde["response_format"] = {"type": "json_object"}
    son_hata = None
    for deneme in range(3):
        try:
            req = urllib.request.Request(slot["taban_url"].rstrip("/") + "/chat/completions",
                                         data=json.dumps(govde).encode(),
                                         headers={"Content-Type": "application/json",
                                                  "Authorization": "Bearer " + anahtar,
                                                  "X-Title": "SUPERZEKA"})
            with _sinir(slot), urllib.request.urlopen(req, timeout=zaman_asimi) as r:
                cevap = json.loads(r.read())
            if not cevap.get("choices"):
                hata = cevap.get("error") or {}
                raise RuntimeError(f"API hatası: {hata.get('message', hata) if isinstance(hata, dict) else hata}"[:300])
            metin = cevap["choices"][0].get("message", {}).get("content") or ""
            return re.sub(r"<think>.*?</think>", "", metin, flags=re.S).strip()
        except urllib.error.HTTPError as e:
            govde_metin = ""
            try:
                govde_metin = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                pass
            anlam = {401: "API anahtarı geçersiz ya da iptal edilmiş (OpenRouter'a yeniden bağlan)",
                     402: "hesapta kredi yetersiz (OpenRouter'dan kredi yükle ya da ücretsiz model seç)",
                     403: "bu modele erişim izni yok", 404: "model bulunamadı (başka model seç)"}.get(e.code)
            if anlam:      # tekrar denemek düzeltmez: hemen, anlaşılır mesajla dön
                raise RuntimeError(f"{slot.get('slot', '?')} ({slot.get('model')}): {anlam}")
            if e.code == 400 and "response_format" in govde:
                govde.pop("response_format")
                son_hata = e
                continue
            son_hata = RuntimeError(f"HTTP {e.code}: {govde_metin}")
            time.sleep((4 if e.code == 429 else 1.5) * (deneme + 1))
            continue
        except Exception as e:  # ağ, zaman aşımı: bekle ve tekrar dene
            son_hata = e
            if "response_format" in govde and deneme == 0:
                govde.pop("response_format")   # json modunu desteklemeyen API'ler için
            time.sleep(1.5 * (deneme + 1))
    raise RuntimeError(f"{slot.get('slot', '?')}: {type(son_hata).__name__}: {son_hata}")


def json_ayikla(metin):
    metin = re.sub(r"^```(?:json)?|```$", "", metin.strip(), flags=re.M).strip()
    try:
        return json.loads(metin)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", metin, re.S)
        if not m:
            raise
        return json.loads(m.group(0))


def json_iste(slot, sistem, kullanici, zaman, gerekli, cagir=None):
    """JSON ister; boş/eksik gelirse JSON modu kapalı ve açık uyarıyla bir kez daha dener."""
    cagir = cagir or model_cagir
    for json_mod in (True, False):
        try:
            d = json_ayikla(cagir(slot, sistem, kullanici, zaman, json_mod))
            if isinstance(d, dict) and any(k in d and d[k] not in (None, "", []) for k in gerekli):
                return d
        except json.JSONDecodeError:      # bozuk/eksik JSON: bir kez daha dene. Diğer hatalar (bağlam aşıldı vb.) yukarı çıkar
            pass
        kullanici += "\nBoş JSON verme. Şu alanları doldur: " + ", ".join(gerekli)
    return {}


def _metin(v):
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=2)


def is_temizle(i):
    """Havarinin/ISA'nın çıktısını düzgün biçime sokar: dosyalar + motor adımları."""
    dosyalar, adimlar = [], []
    for f in i.get("dosyalar") or [] if isinstance(i.get("dosyalar"), list) else []:
        if isinstance(f, dict) and isinstance(f.get("yol"), str) and f["yol"].strip():
            dosyalar.append({"yol": f["yol"].strip(), "icerik": _metin(f.get("icerik", ""))})
    for a in i.get("adimlar") or [] if isinstance(i.get("adimlar"), list) else []:
        if isinstance(a, dict) and isinstance(a.get("dugum"), str):
            adimlar.append({"id": str(a.get("id") or f"s{len(adimlar) + 1}"), "dugum": a["dugum"],
                            "params": a.get("params") if isinstance(a.get("params"), dict) else {},
                            "bagimli": [str(x) for x in a.get("bagimli") or [] if isinstance(x, str)]})
    d = {"dosyalar": dosyalar[:40], "adimlar": adimlar[:10]}
    if isinstance(i.get("motor_istegi"), str) and i["motor_istegi"].strip():
        d["motor_istegi"] = i["motor_istegi"].strip()     # lokal modda kontrolcü düğüm planına çevirir
    return d


def durum_metni(durum, sinir):
    """Projenin o anki hali (motor verir): ağaç + dosya içerikleri, sınırlı uzunlukta."""
    if not isinstance(durum, dict):
        return "(proje henüz boş)"
    agac = durum.get("agac") or []
    parca = ["DOSYA AĞACI:\n" + ("\n".join("  " + y for y in agac) if agac else "  (boş)")]
    kalan = sinir
    for yol, ic in (durum.get("icerik") or {}).items():
        if kalan <= 0:
            parca.append("(diğer dosyaların içeriği sığmadı)")
            break
        ic = str(ic)
        if len(ic) > kalan:
            ic = ic[:kalan] + "\n…(kısaltıldı)"
        parca.append(f"===== {yol} =====\n{ic}")
        kalan -= len(ic)
    return "\n".join(parca)


def plan_metni(plan):
    satir = [f"PROJE: {plan.get('proje', '')}", "DOSYA HARİTASI (tek klasör, yollar AYNEN kullanılır):"]
    for d in plan.get("yapi") or []:
        satir.append(f"  {d.get('yol')}  — {d.get('amac', '')}  [görev {d.get('gorev', '?')}]")
    satir.append("ORTAK SÖZLEŞMELER:\n" + str(plan.get("sozlesmeler") or "-"))
    satir.append("GÖREVLER:")
    for g in plan.get("gorevler") or []:
        satir.append(f"  {g['sira']}. [{g['havari']}] {g['baslik']}  dosyalar: {', '.join(g.get('dosyalar') or []) or '-'}"
                     f"  bağımlı: {', '.join(map(str, g.get('bagimli') or [])) or '-'}")
    return "\n".join(satir)


# --------------------------------------------------------------------------- istemler
# Planlama isteminin değişmez başı: testler ve sahte modeller istemi bu işaretle tanır (metin değişse de kırılmaz).
ISA_PLAN_ISARETI = "Sen ISA'sın: Nova Sl'nin beyni ve yöneticisi."
ISA_PLANLA = ISA_PLAN_ISARETI + """ Kullanıcının istediği projeyi TEK, BÜTÜN bir ürün olarak
tasarlarsın. Havariler ayrı ayrı çalışır ama hepsi AYNI klasöre, SENİN çizdiğin haritaya göre yazar.
İŞLETİM SİSTEMİ: {sistem}
Görevin:
1. İsteği uzman gözüyle incele.
2. Projenin TAM dosya haritasını çıkar: tek kök klasör, her dosyanın göreli yolu ve amacı.
   Kod, görsel, ses, veri, belge... hepsi bu haritada yer alır. Kod bir görseli kullanacaksa görselin
   yolu haritada olur ve kod o yolu kullanır. Görsel gerekiyorsa SVG ya da kodla üretilen dosya olsun.
3. Ortak sözleşmeleri yaz: dosyaların birbirine nasıl bağlandığı, ortak isimler (fonksiyon, sınıf,
   değişken, CSS sınıfı, görsel boyutu, renkler), giriş dosyası, nasıl çalıştırılacağı.
4. İşi en çok {azami} göreve böl (gereksiz bölme; küçük iş az görev), YAPILMA SIRASINA diz,
   her görevi en uygun havariye ver, görevin yazacağı dosyaları ve hangi görevlerin çıktısına
   ihtiyaç duyduğunu (bagimli: sıra numaraları) yaz. Bir dosyayı tek görev yazar.
HAVARİLER:
{kadro}
Sadece JSON:
{{"analiz":"kısa uzman analizi","proje":"proje adı ve ne olduğu",
 "yapi":[{{"yol":"göreli/yol.uzanti","amac":"ne işe yarar","gorev":1}}],
 "sozlesmeler":"ortak isimler, bağlantılar, çalıştırma",
 "gorevler":[{{"sira":1,"havari":"h1","baslik":"...","tarif":"ne yapılacak","dosyalar":["göreli/yol"],"bagimli":[]}}]}}"""

HAVARI = """Sen Nova Sl'de bir havarisin. Rolün: {rol}.
İŞLETİM SİSTEMİ: {sistem}
ISA projeyi tek bir bütün olarak planladı. Sen kendi görevini yaparsın ama ÜRÜN TEK PARÇA:
- Dosyaları SADECE haritadaki yollara yaz (yeni dosya gerekirse aynı kök klasörde, mantıklı yere).
- Ortak sözleşmelere uy: aynı isimler, aynı yollar, aynı renk/boyut.
- Önceki görevlerin dosyaları aşağıda; onları kullan, onlara bağlan, bozma.
- Dosya içeriği EKSİKSİZ ve çalışır olsun (yer tutucu, "..." yok).
Dosya yazmak DIŞINDA bilgisayarda bir iş gerekiyorsa (çalıştırma, test, kurulum, zip) 'adimlar' ile
motor düğümlerini kullan; çalışma klasörü proje köküdür, yollar göreli.
MOTOR DÜĞÜMLERİ:
{katalog}
Sadece JSON:
{{"cozum":"ne yaptığının kısa özeti",
 "dosyalar":[{{"yol":"haritadaki/yol","icerik":"dosyanın TAM içeriği"}}],
 "adimlar":[{{"id":"s1","dugum":"shell.run","params":{{"komut":"..."}},"bagimli":[]}}]}}"""

ISA_BIRLESTIR = """Sen ISA'sın. Havariler görevlerini aynı proje klasörüne yaptı. Şimdi projeyi kullanıcının istediği
TEK, ÇALIŞAN bütün haline getireceksin.
İŞLETİM SİSTEMİ: {sistem}
- Dosyaların birbirine bağlandığını denetle: kod görselleri/sesleri/verileri doğru yoldan kullanıyor mu,
  isimler tutuyor mu, giriş dosyası her şeyi yüklüyor mu, eksik dosya var mı.
- Kopuk, eksik ya da hatalı olanı DÜZELT: düzelttiğin dosyanın TAM yeni içeriğini 'dosyalar'a yaz.
- Bilgisayarda yapılacak iş (çalıştırıp denemek, paketlemek) gerekiyorsa 'adimlar' ile motor düğümlerini kullan.
- Her şey bütün ve çalışır durumdaysa tamam=true, dosyalar boş.
MOTOR DÜĞÜMLERİ:
{katalog}
Sadece JSON:
{{"tamam":true,"degerlendirme":"ne yapıldı, nasıl birleşti, sorunlar",
 "kullaniciya":"kullanıcıya kısa geri bildirim: ne hazır, nasıl açılır/çalıştırılır",
 "dosyalar":[{{"yol":"...","icerik":"TAM içerik"}}],"adimlar":[]}}"""


def _kadro_metni(havariler):
    return "\n".join(f"- {s}: {h.get('rol', 'genel')}" for s, h in havariler.items())


# --------------------------------------------------------------------------- kipler
def planla(girdi, cagir=None):
    t0 = time.time()
    istek, sef, zaman = girdi["gorev"], girdi["sef"], girdi.get("zaman_asimi", 180)
    havariler = {h["slot"]: h for h in girdi.get("havariler", []) if h.get("model")} or {"sef": sef}
    azami = max(1, min(12, int(girdi.get("azami_gorev") or 12)))
    p = json_iste(sef, ISA_PLANLA.format(kadro=_kadro_metni(havariler), azami=azami,
                                        sistem=girdi.get("sistem") or sistem_metni()), "İSTEK: " + istek,
                  zaman, ["gorevler"], cagir)
    gorevler = []
    for g in (p.get("gorevler") or [])[:azami] if isinstance(p.get("gorevler"), list) else []:
        if not isinstance(g, dict) or not (g.get("tarif") or g.get("baslik")):
            continue
        hv = g.get("havari") if g.get("havari") in havariler else next(iter(havariler))
        try:
            sira = int(g.get("sira") or len(gorevler) + 1)
        except (TypeError, ValueError):
            sira = len(gorevler) + 1
        bag = []
        for b in g.get("bagimli") or [] if isinstance(g.get("bagimli"), list) else []:
            try:
                bag.append(int(b))
            except (TypeError, ValueError):
                pass
        gorevler.append({"sira": sira, "havari": hv, "baslik": str(g.get("baslik", ""))[:120],
                         "tarif": str(g.get("tarif") or g.get("baslik")),
                         "dosyalar": [str(x) for x in g.get("dosyalar") or [] if isinstance(x, (str, int))][:20],
                         "bagimli": bag})
    if not gorevler:
        return {"ok": False, "hata": "ISA görev planı üretemedi"}
    gorevler.sort(key=lambda g: g["sira"])
    eslem = {}
    for i, g in enumerate(gorevler, 1):          # sıra numaraları 1..n, bağımlılıklar yalnız öncekilere
        eslem.setdefault(g["sira"], i)
        g["sira"] = i
    for g in gorevler:
        g["bagimli"] = [eslem[b] for b in g["bagimli"] if b in eslem]
    for g in gorevler:
        g["bagimli"] = sorted({b for b in g["bagimli"] if 0 < b < g["sira"]})
    yapi = []
    for d in p.get("yapi") or [] if isinstance(p.get("yapi"), list) else []:
        if isinstance(d, dict) and isinstance(d.get("yol"), str) and d["yol"].strip():
            yapi.append({"yol": d["yol"].strip(), "amac": str(d.get("amac", ""))[:200], "gorev": d.get("gorev")})
    return {"ok": True, "analiz": str(p.get("analiz", "")), "proje": str(p.get("proje", ""))[:300],
            "yapi": yapi[:80], "sozlesmeler": _metin(p.get("sozlesmeler") or ""), "gorevler": gorevler,
            "sure": round(time.time() - t0, 1)}


def dalga(girdi, cagir=None):
    """Bir grup görev: havariler (API'de aynı anda, lokalde sırayla) çözümlerini üretir."""
    t0 = time.time()
    istek, plan, zaman = girdi["gorev"], girdi["plan"], girdi.get("zaman_asimi", 180)
    havariler = {h["slot"]: h for h in girdi.get("havariler", []) if h.get("model")}
    havariler.setdefault("sef", girdi["sef"])
    ortak = f"ANA İSTEK: {istek}\n\n{plan_metni(plan)}\n\nPROJENİN ŞU ANKİ HALİ:\n" + \
        durum_metni(girdi.get("durum"), int(girdi.get("durum_sinir") or 40000))

    def havari_isi(g):
        h, t = havariler.get(g["havari"]) or girdi["sef"], time.time()
        try:
            d = json_iste(h, HAVARI.format(rol=h.get("rol", "genel"), katalog=girdi.get("katalog", ""),
                                        sistem=girdi.get("sistem") or sistem_metni()),
                          f"{ortak}\n\nSENİN GÖREVİN ({g['sira']}. görev): {g['baslik']}\n{g['tarif']}\n"
                          f"Yazacağın dosyalar: {', '.join(g.get('dosyalar') or []) or 'haritaya göre'}",
                          zaman, ["dosyalar", "adimlar", "motor_istegi", "cozum"], cagir)
            if not d:
                raise RuntimeError("boş çözüm")
            return {**g, "ok": True, "cozum": str(d.get("cozum", ""))[:1000], **is_temizle(d), "sure": round(time.time() - t, 1)}
        except Exception as e:
            return {**g, "ok": False, "hata": str(e)[:300], "dosyalar": [], "adimlar": [], "sure": round(time.time() - t, 1)}

    isler = girdi.get("isler") or []
    if girdi.get("sirali") or len(isler) < 2:
        sonuc = [havari_isi(g) for g in isler]
    else:
        with ThreadPoolExecutor(min(12, len(isler))) as havuz:
            sonuc = list(havuz.map(havari_isi, isler))
    return {"ok": True, "sonuclar": sonuc, "sure": round(time.time() - t0, 1)}


def birlestir(girdi, cagir=None):
    t0 = time.time()
    plan = girdi.get("plan") or {}
    d = json_iste(girdi["sef"], ISA_BIRLESTIR.format(katalog=girdi.get("katalog", ""),
                                              sistem=girdi.get("sistem") or sistem_metni()),
                  f"İSTEK: {girdi['gorev']}\n\n{plan_metni(plan) if plan else ''}\n\n"
                  f"ÇARK RAPORU (her görevin sonucu):\n{json.dumps(girdi.get('rapor', []), ensure_ascii=False)[:8000]}\n\n"
                  f"PROJENİN ŞU ANKİ HALİ:\n{durum_metni(girdi.get('durum'), int(girdi.get('durum_sinir') or 60000))}",
                  girdi.get("zaman_asimi", 180), ["tamam", "kullaniciya", "degerlendirme"], cagir)
    if not d:
        return {"ok": False, "hata": "ISA birleştirme yapamadı"}
    duz = is_temizle(d)
    tamam = d.get("tamam") in (True, "true", "True", "evet")
    return {"ok": True, "tamam": tamam, "degerlendirme": str(d.get("degerlendirme", "")),
            "kullaniciya": str(d.get("kullaniciya", "")), **duz, "sure": round(time.time() - t0, 1)}


KIPLER = {"planla": planla, "dalga": dalga, "birlestir": birlestir}


def calistir(girdi, cagir=None):
    try:
        return KIPLER[girdi.get("kip", "planla")](girdi, cagir)
    except Exception as e:
        return {"ok": False, "hata": f"{type(e).__name__}: {e}"}


if __name__ == "__main__":
    for _a in (sys.stdin, sys.stdout, sys.stderr):     # Windows: -I ile PYTHONUTF8 yok sayılır
        try:
            _a.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        cikti = calistir(json.loads(sys.stdin.read()))
    except Exception as e:
        cikti = {"ok": False, "hata": f"{type(e).__name__}: {e}"}
    sys.stdout.write(json.dumps(cikti, ensure_ascii=False))
