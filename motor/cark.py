"""ÇARK: ISA (beyin, ortada) + 12 havari (çark) motoru TEK BİR PROJE olarak çalıştırır.

  KULLANICI ─► ISA: isteği incele, TEK proje haritası + ortak sözleşmeler, ≤12 göreve böl, sırala
           ─► ÇARK DÖNER: havariler görevleri sırayla yapar; her biri haritayı ve projenin o anki
              dosyalarını görür, AYNI klasöre yazar, motor her çıktıyı hemen uygular
           ─► ISA bütün projeyi okur, parçaları bağlar, eksik/yanlışı düzeltir (en çok N tur)
           ─► ISA kullanıcıya tek parça ürünü sunar

İki mod (kurulumda seçilir, motor/mod.py):
  yerel : lokal model hem ISA hem 12 havari; havariler tek tek sırayla.
  api   : ISA ve havariler API modelleri; izole süreçte (python -I), bağımsız görevler aynı anda.
Odacık motora erişemez. Motoru SADECE çark çalıştırır; her adım makine koruma kapısından geçer."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time

from .core import Baglam
from .odacik.ayar import Kadro

ISCI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "odacik", "calisan.py")
ORTAM_IZINLI = {"PATH", "LANG", "SSL_CERT_FILE", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
                "https_proxy", "http_proxy", "no_proxy",
                # Windows: bunlar olmadan Python ağ/SSL/rastgele sayı üretemez
                "SYSTEMROOT", "SystemRoot", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT", "SYSTEMDRIVE"}


def odaciga_danis(kip: str, yuk: dict, kadro: Kadro, zaman_asimi: int = 3600, router=None, iptal=None) -> dict:
    """Odacığı ayrı, izole bir süreçte çalıştırır. Sadece JSON gider, sadece JSON gelir."""
    ortam = {k: os.environ[k] for k in kadro.anahtar_degiskenleri() | ORTAM_IZINLI if k in os.environ}
    ortam["PYTHONUTF8"] = "1"
    ortam["PYTHONIOENCODING"] = "utf-8"
    from .odacik.router import ORTAM_ADI, OpenRouter
    if ORTAM_ADI in kadro.anahtar_degiskenleri() and ORTAM_ADI not in ortam:
        anahtar = (router or OpenRouter()).anahtar()
        if anahtar:
            ortam[ORTAM_ADI] = anahtar
    girdi = json.dumps({"kip": kip, **yuk, **kadro.paket(), "zaman_asimi": 180}, ensure_ascii=False)
    try:
        with tempfile.TemporaryDirectory(prefix="odacik_", ignore_cleanup_errors=True) as bos:
            p = subprocess.Popen([sys.executable, "-I", "-S", "-X", "utf8", ISCI], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                                 cwd=bos, env=ortam, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            t0, ilk = time.time(), girdi
            while True:          # durdur düğmesi ve zaman aşımı için kısa aralıklarla bekle
                try:
                    out, err = p.communicate(input=ilk, timeout=1)
                    break
                except subprocess.TimeoutExpired:
                    ilk = None
                    if (iptal is not None and iptal.is_set()) or time.time() - t0 > zaman_asimi:
                        p.kill()
                        p.communicate()
                        return {"ok": False, "hata": "durduruldu" if iptal is not None and iptal.is_set()
                                else f"odacık {zaman_asimi} sn içinde cevap vermedi"}
    except OSError as e:
        return {"ok": False, "hata": f"odacık başlatılamadı: {e}"}
    try:
        d = json.loads(out)
        return d if isinstance(d, dict) else {"ok": False, "hata": "odacık geçersiz cevap verdi"}
    except json.JSONDecodeError:
        return {"ok": False, "hata": (err or out or "odacık boş cevap verdi")[-500:]}


def _dosyalari_temizle(dosyalar) -> list[dict]:
    temiz = []
    for f in dosyalar if isinstance(dosyalar, list) else []:
        if isinstance(f, dict) and isinstance(f.get("yol"), str) and f["yol"].strip():
            ic = f.get("icerik", "")
            temiz.append({"yol": f["yol"].strip(), "icerik": ic if isinstance(ic, str) else json.dumps(ic, ensure_ascii=False, indent=2)})
    return temiz[:50]


def _yerel_isci():
    """calisan.py'yi (stdlib) lokal modda modül olarak yükler."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("novasl_calisan", ISCI)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def yol_duzelt(yol: str, harita: list[str]) -> str | None:
    """Havarinin yazdığı yolu tek proje klasörüne oturtur. Dışarı kaçan yol → None."""
    y = str(yol).strip().replace("\\", "/")
    while y.startswith("./"):
        y = y[2:]
    if not y or y.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", y) or ".." in y.split("/"):
        return None
    for parca in y.split("/"):      # Windows'ta geçersiz adlar (con.js, a:b → NTFS akışı, sondaki nokta/boşluk)
        if parca and (re.search(r'[<>:"|?*\x00-\x1f]', parca) or parca[-1] in ". " and parca not in (".",)
                      or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", parca)):
            return None
    if y in harita:
        return y
    sonu = [h for h in harita if y.endswith("/" + h)]           # "oyunum/js/oyun.js" → "js/oyun.js"
    if len(sonu) == 1:
        return sonu[0]
    ayni_ad = [h for h in harita if h.rsplit("/", 1)[-1] == y.rsplit("/", 1)[-1]]
    if len(ayni_ad) == 1 and "/" not in y:                       # "oyuncu.svg" → "assets/oyuncu.svg"
        return ayni_ad[0]
    return y


ATLA = {".git", "node_modules", "__pycache__", ".venv", "venv", ".superzeka"}


def proje_durumu(dizin: str, sinir: int = 40000, oncelik: list[str] | None = None) -> dict:
    """Projenin o anki hali: dosya ağacı + metin dosyalarının içeriği (ISA ve havariler görsün diye)."""
    agac = []
    for kok, dizinler, dosyalar in os.walk(dizin):
        dizinler[:] = sorted(d for d in dizinler if d not in ATLA)
        for d in sorted(dosyalar):
            agac.append(os.path.relpath(os.path.join(kok, d), dizin).replace(os.sep, "/"))
    agac = agac[:300]
    sira = [y for y in (oncelik or []) if y in agac] + [y for y in agac if y not in (oncelik or [])]
    icerik, toplam = {}, 0
    for y in sira:
        if toplam >= sinir:
            break
        tam = os.path.join(dizin, y)
        try:
            boy = os.path.getsize(tam)
            with open(tam, "rb") as f:
                ham = f.read(min(boy, 30000))
            metin = ham.decode("utf-8")
            if boy > 30000:
                metin += "\n…(dosya uzun, kısaltıldı)"
        except UnicodeDecodeError:
            metin = f"(ikili dosya, {boy} bayt)"
        except OSError:
            continue
        icerik[y] = metin
        toplam += len(metin)
    return {"agac": agac, "icerik": icerik}


class Cark:
    def __init__(self, kontrolcu=None, kadro: Kadro | None = None, hafiza=None, danis=None,
                 max_tamamlama: int = 2, olay=None, iptal=None, mod: str | None = None, motor=None, router=None):
        import threading
        from . import mod as modlar
        self.kontrolcu = kontrolcu          # lokal mod: lokal model (+ eski motor_istegi için kontrolcü)
        self.motor = motor or getattr(kontrolcu, "motor", None)
        if self.motor is None:
            from .workflow import Motor
            self.motor = Motor()
        self.kadro = kadro or Kadro()
        self.hafiza, self.max_tamamlama = hafiza, max_tamamlama
        self.olay = olay or (lambda m: None)   # canlı ilerleme bildirimi (CLI yazar, sunucu kaydeder)
        self.iptal = iptal or getattr(self.motor, "iptal", None) or threading.Event()
        self.mod = mod or modlar.etkin(self.kadro) or ("yerel" if kontrolcu is not None else "api")
        self.router = router
        self._ozel_danis = danis
        self._isci = None
        self.canli: dict = {}                  # arayüz için canlı durum: aşama, plan haritası, görevlerin durumu

    def _canli_gorev(self, sira, durum: str, **ek):
        for g in self.canli.get("gorevler", []):
            if g.get("sira") == sira:
                g.update(durum=durum, **ek)

    # ------------------------------------------------------------ beyin: API ya da lokal
    def _danis(self, kip: str, yuk: dict) -> dict:
        if self._ozel_danis is not None:
            r = self._ozel_danis(kip, yuk, self.kadro)
        elif self.mod == "yerel":
            r = self._yerel_danis(kip, yuk)
        else:
            r = odaciga_danis(kip, yuk, self.kadro, router=self.router, iptal=self.iptal)
        return r if isinstance(r, dict) else {"ok": False, "hata": "odacık geçersiz cevap verdi"}

    def _yerel_model(self):
        return getattr(self.kontrolcu, "model", None)

    def _yerel_danis(self, kip: str, yuk: dict) -> dict:
        model = self._yerel_model()
        if self._isci is None:
            self._isci = _yerel_isci()
        roller = {s: self.kadro.slotlar[s].get("rol") for s in self.kadro.slotlar}
        paket = {"sef": {"slot": "sef", "model": "yerel", "rol": roller["sef"]},
                 "havariler": [{"slot": s, "model": "yerel", "rol": roller[s]} for s in roller if s != "sef"]}

        def cagir(slot, sistem, kullanici, zaman, json_mod):
            if self.iptal.is_set():
                raise RuntimeError("durduruldu")
            return model.sohbet(sistem, kullanici, json_mod=json_mod)
        return self._isci.calistir({"kip": kip, **yuk, **paket, "sirali": True, "zaman_asimi": 1800}, cagir)

    def _hazir_degil(self) -> str | None:
        if self._ozel_danis is not None:
            return None
        if self.mod == "yerel":
            m = self._yerel_model()
            if m is None or not hasattr(m, "sohbet"):
                return "Lokal mod seçili ama lokal model yok: Ayarlar → Lokal AI modeli'nden indir (terminal: superzeka model)"
            return None
        if not self.kadro.hazir_mi():
            return "API modu seçili ama ISA'ya model atanmamış: OpenRouter'a bağlan ve ISA'ya model seç"
        return None

    # ------------------------------------------------------------ bir çıktıyı motorla uygula
    def _uygula(self, is_: dict, b: Baglam, harita: list[str]) -> dict:
        sonuc = {"sira": is_.get("sira"), "baslik": is_.get("baslik", ""), "havari": is_.get("havari", "")}
        if is_.get("ok") is False:
            return {**sonuc, "durum": "atlandi", "neden": str(is_.get("hata", "havari çözüm üretemedi"))[:300]}
        adimlar = {}
        dosyalar, reddedilen = [], []
        for f in _dosyalari_temizle(is_.get("dosyalar")):
            y = yol_duzelt(f["yol"], harita)
            if y is None:
                reddedilen.append(f["yol"])
            else:
                dosyalar.append({"yol": y, "icerik": f["icerik"]})
        if dosyalar or reddedilen:
            hatalar = {f"red{i + 1}": f"proje klasörü dışına yazamaz: {y}" for i, y in enumerate(reddedilen)}
            yazilan = []
            if dosyalar:   # içerik değişken olarak verilir: dosyadaki {{ }} şablon diye çözülmez
                akis = {"degiskenler": {f"icerik_{i + 1}": f["icerik"] for i, f in enumerate(dosyalar)},
                        "adimlar": [{"id": f"d{i + 1}", "dugum": "fs.yaz",
                                     "params": {"yol": f["yol"], "icerik": f"{{{{ var.icerik_{i + 1} }}}}"}}
                                    for i, f in enumerate(dosyalar)]}
                r = self.motor.akis_calistir(akis, b)
                yazilan = [f["yol"] for i, f in enumerate(dosyalar) if r["adimlar"].get(f"d{i + 1}", {}).get("ok")]
                hatalar.update({k: v["hata"] for k, v in r["adimlar"].items() if not v["ok"]})
                for y in yazilan:
                    if y not in harita:
                        harita.append(y)
            durum = "basarili" if not hatalar else ("iptal" if self.iptal.is_set() else "basarisiz")
            if not hatalar and dosyalar and r["durum"] != "basarili":
                durum = r["durum"]
            adimlar["dosyalar"] = {"durum": durum, "yazilan": yazilan, "hatalar": hatalar}
        plan = []
        for a in is_.get("adimlar") if isinstance(is_.get("adimlar"), list) else []:
            if isinstance(a, dict) and isinstance(a.get("dugum"), str):
                plan.append({"id": str(a.get("id") or f"s{len(plan) + 1}"), "dugum": a["dugum"],
                             "params": a.get("params") if isinstance(a.get("params"), dict) else {},
                             "bagimli": [x for x in a.get("bagimli") or [] if isinstance(x, str)]
                             if isinstance(a.get("bagimli"), list) else []})
        plan = plan[:10]
        if plan:
            from .beyin import MODELE_KAPALI, Kontrolcu
            plan = [a for a in plan if a.get("dugum") not in MODELE_KAPALI]
            try:
                hatalar = Kontrolcu.dogrula({"adimlar": plan}) if plan else ["izin verilmeyen düğüm"]
            except Exception as e:
                hatalar = [f"plan bozuk: {type(e).__name__}: {e}"]
            if hatalar:
                adimlar["motor"] = {"durum": "basarisiz", "plan": plan, "hatalar": {"plan": "; ".join(hatalar)[:500]}}
            else:
                try:
                    s = self.motor.akis_calistir({"adimlar": plan}, Baglam(b.calisma_dizini))
                except Exception as e:
                    s = {"durum": "basarisiz", "adimlar": {"motor": {"ok": False, "hata": f"{type(e).__name__}: {e}"}}}
                adimlar["motor"] = {"durum": s["durum"], "plan": plan,
                                    "ciktilar": {k: str(v.get("veri"))[:800] for k, v in s.get("adimlar", {}).items()},
                                    "hatalar": {k: v.get("hata") for k, v in s.get("adimlar", {}).items() if not v.get("ok")}}
        mi = str(is_.get("motor_istegi") or "").strip()
        if mi and self.kontrolcu is not None and hasattr(self.kontrolcu, "yap"):   # eski biçim
            try:
                r = self.kontrolcu.yap(mi, Baglam(b.calisma_dizini))
            except Exception as e:
                r = {"plan": {"plan": {"adimlar": []}}, "sonuc": {"durum": "basarisiz", "adimlar": {
                    "kontrolcu": {"ok": False, "hata": f"{type(e).__name__}: {e}"}}}}
            s = r["sonuc"]
            adimlar["istek"] = {"durum": s["durum"], "plan": r["plan"]["plan"].get("adimlar", []),
                                "hatalar": {k: v.get("hata") for k, v in s.get("adimlar", {}).items() if not v.get("ok")}}
        durumlar = [a["durum"] for a in adimlar.values()]
        durum = ("basarili" if all(d == "basarili" for d in durumlar) else
                 "onay_bekliyor" if "onay_bekliyor" in durumlar else "iptal" if "iptal" in durumlar else "basarisiz")
        return {**sonuc, "durum": durum if adimlar else "bos", **adimlar}

    # ------------------------------------------------------------ çark sırası
    def _dalgalar(self, gorevler: list[dict]) -> list[list[dict]]:
        """Sırayla: lokal modda her görev tek başına; API modunda birbirini beklemeyen
        görevler aynı turda (hepsi yine aynı haritaya ve aynı klasöre yazar)."""
        if self.mod == "yerel":
            return [[g] for g in gorevler]
        seviye = {}
        for g in gorevler:
            seviye[g["sira"]] = 1 + max([seviye.get(b, 0) for b in g.get("bagimli") or []] or [0])
        dalgalar: dict[int, list] = {}
        for g in gorevler:
            dalgalar.setdefault(seviye[g["sira"]], []).append(g)
        return [dalgalar[k] for k in sorted(dalgalar)]

    @staticmethod
    def _ozet(r: dict) -> dict:
        o = {k: r.get(k) for k in ("sira", "havari", "baslik", "durum", "neden")}
        for k in ("dosyalar", "motor", "istek"):
            if k in r:
                o[k] = {"durum": r[k]["durum"], "yazilan": r[k].get("yazilan"), "hatalar": r[k].get("hatalar"),
                        "ciktilar": {a: str(v)[:300] for a, v in (r[k].get("ciktilar") or {}).items()}}
        return o

    # ------------------------------------------------------------ ana döngü
    def yap(self, istek: str, calisma_dizini: str) -> dict:
        t0 = time.time()
        os.makedirs(calisma_dizini, exist_ok=True)
        b = Baglam(os.path.abspath(calisma_dizini))
        sonuc: dict = {"istek": istek, "mod": self.mod, "turlar": [], "calisma_dizini": b.calisma_dizini}
        eksik = self._hazir_degil()
        if eksik:
            self.olay(eksik)
            sonuc.update(durum="hata", uyari=eksik, kullaniciya=eksik)
            return self._bitir(sonuc, t0)
        from .beyin import katalog
        sinir = 9000 if self.mod == "yerel" else 40000
        from .odacik.calisan import sistem_metni
        ortak = {"gorev": istek, "katalog": katalog(), "durum_sinir": sinir, "sistem": sistem_metni(),
                 "azami_gorev": 6 if self.mod == "yerel" else 12}

        # 1) ISA: tek proje haritası + görevler
        self.canli.update(asama="plan", gorevler=[], harita=[])
        self.olay("ISA isteği inceliyor: proje haritası, ortak kurallar, görevler")
        plan = self._danis("planla", ortak)
        if not plan.get("ok") or not isinstance(plan.get("gorevler"), list) or not plan["gorevler"]:
            neden = str(plan.get("hata") or "plan boş")[:300]
            self.olay(f"ISA plan veremedi: {neden}")
            sonuc.update(durum="hata", uyari=f"ISA plan veremedi ({neden})", kullaniciya="")
            return self._bitir(sonuc, t0)
        plan = {k: plan.get(k) for k in ("analiz", "proje", "yapi", "sozlesmeler", "gorevler")}
        sonuc["plan"] = plan
        harita = [d["yol"] for d in plan.get("yapi") or [] if isinstance(d, dict) and d.get("yol")]
        self.canli.update(asama="cark", proje=plan.get("proje") or "", analiz=plan.get("analiz") or "",
                          harita=[{"yol": d.get("yol"), "aciklama": str(d.get("aciklama") or d.get("amac") or "")[:160]}
                                  for d in plan.get("yapi") or [] if isinstance(d, dict) and d.get("yol")],
                          gorevler=[{"sira": g.get("sira"), "havari": g.get("havari"), "baslik": g.get("baslik"),
                                     "dosyalar": g.get("dosyalar") or [], "durum": "bekliyor"} for g in plan["gorevler"]])
        self.olay(f"ISA {len(plan['gorevler'])} göreve böldü · {plan.get('proje') or ''}".rstrip(" ·"))

        # 2) Çark döner: havariler sırayla, aynı klasörde
        rapor = []
        for dalga in self._dalgalar(plan["gorevler"]):
            if self.iptal.is_set():
                rapor += [{"sira": g["sira"], "havari": g["havari"], "baslik": g["baslik"], "durum": "iptal"} for g in dalga]
                continue
            for g in dalga:
                self._canli_gorev(g.get("sira"), "calisiyor")
                self.olay(f"çark · görev {g['sira']}/{len(plan['gorevler'])} · {g['havari']} · {g['baslik']}")
            r = self._danis("dalga", {**ortak, "plan": plan, "isler": dalga,
                                       "durum": proje_durumu(b.calisma_dizini, sinir, harita)})
            cikti = r.get("sonuclar") if r.get("ok") and isinstance(r.get("sonuclar"), list) else \
                [{**g, "ok": False, "hata": r.get("hata", "havari cevap vermedi")} for g in dalga]
            for c in sorted((c for c in cikti if isinstance(c, dict)), key=lambda c: c.get("sira") or 0):
                if self.iptal.is_set():
                    rapor.append({"sira": c.get("sira"), "havari": c.get("havari"), "baslik": c.get("baslik"), "durum": "iptal"})
                    continue
                u = self._uygula(c, b, harita)
                self._canli_gorev(c.get("sira"), "bitti" if u.get("durum") in ("basarili", "bos") else "hata",
                                  yazilan=(u.get("dosyalar") or {}).get("yazilan") or [])
                if c.get("ok") is False:
                    self.olay(f"   {c.get('havari', '?')} yapamadı: {str(c.get('hata', ''))[:200]}")
                else:
                    self.olay(f"   → {u['durum']}" + (f" · {', '.join(u['dosyalar']['yazilan'])}" if u.get("dosyalar", {}).get("yazilan") else ""))
                rapor.append(u)
        sonuc["turlar"].append({"tur": 1, "asama": "havariler", "rapor": rapor})

        # 3) ISA birleştirir, eksikleri tamamlar
        son: dict = {}
        for tur in range(1, self.max_tamamlama + 2):
            if self.iptal.is_set():
                break
            self.canli["asama"] = "birlestir"
            self.olay("ISA projeyi birleştiriyor, eksikleri arıyor" if tur == 1 else f"ISA tekrar denetliyor ({tur}. tur)")
            son = self._danis("birlestir", {**ortak, "plan": plan, "rapor": [self._ozet(x) for x in rapor][-30:],
                                            "durum": proje_durumu(b.calisma_dizini, sinir * 3 // 2, harita)})
            if not son.get("ok"):
                self.olay(f"ISA birleştiremedi: {str(son.get('hata', ''))[:200]}")
                break
            duzeltme = son.get("dosyalar") or son.get("adimlar")
            kayit = {"tur": tur + 1, "asama": "isa", "isa": {k: son.get(k) for k in ("tamam", "degerlendirme")}, "rapor": []}
            if duzeltme:
                self.olay(f"ISA {len(son.get('dosyalar') or [])} dosyayı düzeltiyor/bağlıyor")
                u = self._uygula({"sira": "ISA", "havari": "ISA", "baslik": f"birleştirme {tur}",
                                  "dosyalar": son.get("dosyalar"), "adimlar": son.get("adimlar")}, b, harita)
                kayit["rapor"].append(u)
                rapor.append(u)
            sonuc["turlar"].append(kayit)
            if son.get("tamam") or not duzeltme:
                break

        tamam_ = lambda r: r["durum"] in ("basarili", "bos")
        isa_rapor = [r for t in sonuc["turlar"][1:] for r in t["rapor"]]
        # havarinin yapamadığını ISA birleştirmede düzelttiyse sayılmaz
        son_ok = all(map(tamam_, isa_rapor)) and (all(map(tamam_, sonuc["turlar"][0]["rapor"])) or bool(isa_rapor))
        sonuc["durum"] = ("iptal" if self.iptal.is_set() else
                          "basarili" if son.get("ok") and son.get("tamam") and son_ok else "kismi")
        sonuc["kullaniciya"] = son.get("kullaniciya", "")
        sonuc["degerlendirme"] = son.get("degerlendirme", "")
        return self._bitir(sonuc, t0)

    @staticmethod
    def _dosya_listesi(b: Baglam) -> list[str]:
        return proje_durumu(b.calisma_dizini, 0)["agac"]

    def _bitir(self, sonuc: dict, t0: float) -> dict:
        sonuc["dosyalar"] = sorted(self._dosya_listesi(Baglam(sonuc["calisma_dizini"])))
        self.canli["asama"] = "bitti"
        for g in self.canli.get("gorevler", []):
            if g.get("durum") in ("bekliyor", "calisiyor"):
                g["durum"] = "iptal" if self.iptal.is_set() else "atlandi"
        sonuc["sure_sn"] = round(time.time() - t0, 1)
        if self.hafiza:
            gorevler = [{"yetenek": g.get("havari", ""), "istem": g.get("baslik", "")}
                        for g in ((sonuc.get("plan") or {}).get("gorevler") or [])]
            try:
                self.hafiza.kaydet(sonuc["istek"], {"gorevler": gorevler}, {"durum": sonuc["durum"]}, sonuc["durum"])
            except Exception as e:      # hafıza hatası işi bozmaz
                self.olay(f"hafıza yazılamadı: {e}")
        self.olay(f"bitti: {sonuc['durum']} · {sonuc['sure_sn']} sn")
        return sonuc
