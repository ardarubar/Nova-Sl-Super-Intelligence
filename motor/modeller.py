"""Gömülü lokal AI (çark) için model yöneticisi.

llama.cpp motoru kurulumla gelir (llama-cpp-python). Model dosyası büyük olduğu için
kurulumdan sonra seçilip indirilir: terminalde `superzeka model`, panelde ve telefonda "Lokal model".
Dosyalar ~/.superzeka/modeller/ altında durur; seçili model ~/.superzeka/model.json'da yazar.
İndirme yarıda kalırsa .part dosyasından devam eder.
"""
from __future__ import annotations

import http.client
import json
import os
import platform
import sys
import threading
import time
import urllib.error
import urllib.request

KOK = os.path.expanduser(os.environ.get("SUPERZEKA_EV", "~/.superzeka"))   # = motor.EV (testler yeniden yükler)
DIZIN = os.path.join(KOK, "modeller")
SECIM = os.path.join(KOK, "model.json")

# ad: (açıklama, dosya adı, url, yaklaşık bayt, en az RAM GB)   (adresler HTTP HEAD ile denetlendi)
KATALOG = {
    "mini":  ("Qwen3 0.6B · en hızlı, sadece deneme için", "Qwen3-0.6B-Q8_0.gguf",
              "https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q8_0.gguf", 639_446_688, 2),
    "kucuk": ("Qwen3 1.7B · hızlı, zayıf bilgisayar", "Qwen3-1.7B-Q8_0.gguf",
              "https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q8_0.gguf", 1_834_426_016, 4),
    "orta":  ("Qwen3 4B · en dengeli", "Qwen3-4B-Q4_K_M.gguf",
              "https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf", 2_497_280_256, 8),
    "buyuk": ("Qwen3 8B · daha akıllı, güçlü bilgisayar", "Qwen3-8B-Q4_K_M.gguf",
              "https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf", 5_027_783_488, 16),
    "kodcu": ("Qwen2.5 Coder 7B · kod yazmada güçlü", "qwen2.5-coder-7b-instruct-q4_k_m.gguf",
              "https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/qwen2.5-coder-7b-instruct-q4_k_m.gguf",
              4_683_073_536, 16),
    "dev":   ("Qwen3 14B · en akıllı, çok güçlü bilgisayar", "Qwen3-14B-Q4_K_M.gguf",
              "https://huggingface.co/Qwen/Qwen3-14B-GGUF/resolve/main/Qwen3-14B-Q4_K_M.gguf", 9_001_752_960, 32),
}
ONERILEN = "orta"                                   # donanım bilinmiyorsa
MENU = ["kucuk", "orta", "buyuk", "kodcu", "dev"]    # kurulum menüsü (mini yalnız deneme/CI: superzeka model indir mini)
GENEL = ["kucuk", "orta", "buyuk", "dev"]            # RAM'e göre önerilebilenler (kodcu özel amaçlı)

_indirmeler: dict[str, dict] = {}     # ad -> {"inen", "toplam", "durum", "hata"}
_kilit = threading.Lock()


def llama_var() -> bool:
    """llama_cpp kurulu mu? İçe aktarmadan bakar: bozuk/uyumsuz bir DLL (0xc000001d) paneli çökertmesin."""
    try:
        import importlib.util
        return importlib.util.find_spec("llama_cpp") is not None
    except Exception:
        return False


def _yol(ad: str) -> str:
    return os.path.join(DIZIN, KATALOG[ad][1])


def secili() -> str | None:
    try:
        with open(SECIM) as f:
            ad = json.load(f).get("aktif")
    except Exception:
        ad = None
    if ad in KATALOG and os.path.exists(_yol(ad)):
        return ad
    for a in KATALOG:                    # seçim yoksa inmiş ilk model
        if os.path.exists(_yol(a)):
            return a
    return None


def aktif_yol() -> str | None:
    ad = secili()
    return _yol(ad) if ad else None


def sec(ad: str) -> dict:
    if ad not in KATALOG:
        raise ValueError(f"bilinmeyen model: {ad}")
    if not os.path.exists(_yol(ad)):
        raise ValueError(f"{ad} henüz indirilmedi")
    os.makedirs(KOK, exist_ok=True)
    with open(SECIM, "w") as f:
        json.dump({"aktif": ad}, f)
    return durum()


def sil(ad: str) -> dict:
    if ad not in KATALOG:
        raise ValueError(f"bilinmeyen model: {ad}")
    for y in (_yol(ad), _yol(ad) + ".part"):
        if os.path.exists(y):
            os.remove(y)
    return durum()


def durum() -> dict:
    aktif = secili()
    onerilen, neden = oneri()
    liste = []
    for ad, (aciklama, dosya, _url, boyut, ram) in KATALOG.items():
        y = _yol(ad)
        ind = _indirmeler.get(ad, {})
        liste.append({"ad": ad, "aciklama": aciklama, "dosya": dosya, "boyut": boyut, "ram_gb": ram,
                      "indi": os.path.exists(y), "aktif": ad == aktif, "onerilen": ad == onerilen, "menude": ad in MENU,
                      "indiriliyor": ind.get("durum") == "iniyor",
                      "inen": ind.get("inen", 0), "toplam": ind.get("toplam", boyut), "hata": ind.get("hata", "")})
    return {"llama": llama_var(), "aktif": aktif, "dizin": DIZIN, "modeller": liste,
            "oneri": {"ad": onerilen, "neden": neden}, "donanim": donanim()}


def indir(ad: str, ilerleme=None, iptal: threading.Event | None = None, deneme: int = 6) -> str:
    """Modeli indirir (devam ettirilebilir). ilerleme(inen, toplam) çağrılır. Dosya yolunu döndürür.
    Bağlantı koparsa .part dosyasından kaldığı yerden en çok `deneme` kez yeniden dener."""
    if ad not in KATALOG:
        raise ValueError(f"bilinmeyen model: {ad}")
    hedef = _yol(ad)
    if os.path.exists(hedef):
        return hedef
    os.makedirs(DIZIN, exist_ok=True)
    gecici = hedef + ".part"
    for kez in range(1, deneme + 1):
        try:
            inen, toplam = _parca_indir(ad, gecici, ilerleme, iptal)
            break
        except InterruptedError:
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError, http.client.HTTPException) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code != 429:
                raise
            if kez == deneme or (iptal is not None and iptal.is_set()):
                raise
            time.sleep(min(2 * kez, 10))
    if ilerleme:
        ilerleme(inen, toplam)
    with open(gecici, "rb") as f:
        sihir = f.read(4)
    if sihir != b"GGUF":
        os.remove(gecici)          # Windows: açık dosya silinemez, önce kapat
        raise ValueError("indirilen dosya GGUF değil")
    os.replace(gecici, hedef)
    if not os.path.exists(SECIM) or secili() == ad:
        sec(ad)
    return hedef


def _parca_indir(ad: str, gecici: str, ilerleme, iptal) -> tuple[int, int]:
    url = KATALOG[ad][2]
    basla = os.path.getsize(gecici) if os.path.exists(gecici) else 0
    istek = urllib.request.Request(url, headers={"User-Agent": "NovaSl"})
    if basla:
        istek.add_header("Range", f"bytes={basla}-")
    try:
        yanit = urllib.request.urlopen(istek, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code != 416 or not basla:
            raise
        return basla, basla      # .part zaten tamamı: aralık sunucuda yok (416), doğrudan denetle
    with yanit as c:
        if basla and c.status != 206:          # sunucu devamı desteklemedi: baştan
            basla = 0
        toplam = basla + int(c.headers.get("Content-Length") or 0) or KATALOG[ad][3]
        inen, son = basla, 0.0
        if ilerleme:
            ilerleme(inen, toplam)
        with open(gecici, "ab" if basla else "wb") as f:
            while True:
                if iptal is not None and iptal.is_set():
                    raise InterruptedError("indirme durduruldu")
                parca = c.read(1 << 20)
                if not parca:
                    break
                f.write(parca)
                inen += len(parca)
                if ilerleme and time.time() - son > 0.25:
                    ilerleme(inen, toplam); son = time.time()
    if c.headers.get("Content-Length") and inen < toplam:
        raise ConnectionError(f"bağlantı koptu ({inen}/{toplam} bayt)")      # .part kalır, yeniden denenir
    return inen, toplam


def arka_planda_indir(ad: str, bitince=None) -> dict:
    """Panel/telefon için: indirmeyi arka planda başlatır, ilerleme durum() içinde görünür."""
    if ad not in KATALOG:
        raise ValueError(f"bilinmeyen model: {ad}")
    with _kilit:
        if _indirmeler.get(ad, {}).get("durum") == "iniyor":
            return durum()
        kayit = {"durum": "iniyor", "inen": 0, "toplam": KATALOG[ad][3], "hata": ""}
        _indirmeler[ad] = kayit

    def is_():
        def ilerle(i, t):
            kayit["inen"], kayit["toplam"] = i, t
        try:
            indir(ad, ilerle)
            kayit["durum"] = "bitti"
            if bitince:
                bitince(ad)
        except Exception as e:
            kayit["durum"], kayit["hata"] = "hata", f"{type(e).__name__}: {e}"
    threading.Thread(target=is_, daemon=True).start()
    return durum()


def boyut_yaz(b: int) -> str:
    return f"{b / 1e9:.1f} GB" if b >= 1e9 else f"{b / 1e6:.0f} MB"


# ------------------------------------------------------------ donanım ve öneri
def ram_gb() -> float | None:
    """Toplam RAM (GB). NOVASL_RAM_GB ile elle verilebilir (test/CI)."""
    elle = os.environ.get("NOVASL_RAM_GB")
    if elle:
        try:
            return float(elle)
        except ValueError:
            pass
    try:
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMORYSTATUSEX(); m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return m.ullTotalPhys / 1024 ** 3
            return None
        if sys.platform == "darwin":
            import subprocess
            return int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], timeout=5)) / 1024 ** 3
        with open("/proc/meminfo") as f:
            for satir in f:
                if satir.startswith("MemTotal:"):
                    return int(satir.split()[1]) / 1024 ** 2
    except Exception:
        return None
    return None


def avx2_var() -> bool | None:
    """İşlemci AVX2 biliyor mu? (Windows hazır llama paketi AVX2 ister.) Bilinmiyorsa None."""
    elle = os.environ.get("NOVASL_AVX2")
    if elle:
        return elle.strip().lower() in ("1", "true", "evet", "yes")
    try:
        if os.name == "nt":
            import ctypes
            return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(40))   # PF_AVX2_INSTRUCTIONS_AVAILABLE
        if sys.platform == "darwin":
            if apple_silicon():
                return None
            import subprocess
            o = subprocess.run(["sysctl", "-n", "machdep.cpu.leaf7_features"], capture_output=True, text=True, timeout=5)
            return "AVX2" in o.stdout.upper()
        with open("/proc/cpuinfo") as f:
            return " avx2" in f.read()
    except Exception:
        return None


def apple_silicon() -> bool:
    if os.environ.get("NOVASL_APPLE_SILICON"):
        return os.environ["NOVASL_APPLE_SILICON"].strip().lower() in ("1", "true", "evet", "yes")
    if sys.platform != "darwin":
        return False
    if platform.machine().lower() in ("arm64", "aarch64"):
        return True
    try:                                  # Rosetta altında çalışan x86 Python
        import subprocess
        o = subprocess.run(["sysctl", "-n", "hw.optional.arm64"], capture_output=True, text=True, timeout=5)
        return o.stdout.strip() == "1"
    except Exception:
        return False


def donanim() -> dict:
    return {"ram_gb": ram_gb(), "avx2": avx2_var(), "apple_silicon": apple_silicon(),
            "isletim": "windows" if os.name == "nt" else ("macos" if sys.platform == "darwin" else "linux")}


def oner(ram: float | None, avx2: bool | None = None, apple: bool = False, isletim: str | None = None) -> tuple[str, str]:
    """RAM'e (ve işlemciye) göre önerilen model ve kısa Türkçe nedeni.
    RAM'in sığdırdığı en büyük genel model seçilir; işletim sistemi de RAM kullandığı için
    modelin "en az RAM" değeri tam RAM'e karşılaştırılır (küçük pay: 15.7 GB görünen 16 GB sayılır)."""
    if ram is None:
        return ONERILEN, "RAM okunamadı, dengeli model önerildi"
    yuvarla = ram + 0.6
    uygun = [ad for ad in GENEL if KATALOG[ad][4] <= yuvarla]
    ad = uygun[-1] if uygun else "kucuk"
    neden = f"{ram:.0f} GB RAM"
    if not uygun:
        neden += " (az; en küçük model bile yavaş olabilir, API modu daha iyi)"
    if isletim == "windows" and avx2 is False and GENEL.index(ad) > 0:
        ad, neden = "kucuk", neden + ", işlemci AVX2 bildirmiyor: küçük model önerildi"
    if apple:
        neden += ", Apple Silicon (Metal hızlandırma)"
    return ad, neden


def oneri() -> tuple[str, str]:
    d = donanim()
    return oner(d["ram_gb"], d["avx2"], d["apple_silicon"], d["isletim"])


# ------------------------------------------------------------ terminal ilerleme çubuğu
def sure_yaz(sn: float) -> str:
    sn = int(max(sn, 0))
    if sn >= 3600:
        return f"{sn // 3600} sa {sn % 3600 // 60} dk"
    if sn >= 60:
        return f"{sn // 60} dk {sn % 60} sn"
    return f"{sn} sn"


def cubuk_yaz(inen: int, toplam: int, hiz: float | None = None, genislik: int = 28) -> str:
    """[#############---------------]  45.2%  1130/2497 MB  12.4 MB/s  kalan 1 dk 50 sn   (yalnız ASCII)"""
    toplam = max(int(toplam or 0), 1)
    oran = min(max(inen / toplam, 0.0), 1.0)
    dolu = int(round(oran * genislik))
    s = f"[{'#' * dolu}{'-' * (genislik - dolu)}] {oran * 100:5.1f}%  {inen / 1e6:.0f}/{toplam / 1e6:.0f} MB"
    if hiz is not None:
        s += f"  {hiz / 1e6:.1f} MB/s"
        if hiz > 0 and inen < toplam:
            s += f"  kalan {sure_yaz((toplam - inen) / hiz)}"
    return s


class Ilerleme:
    """indir() için ilerleme(inen, toplam) geri çağrısı: hızı (son ~5 sn) ölçer, çubuğu aynı satıra yazar."""

    def __init__(self, yaz=None, saat=time.monotonic, genislik: int = 28):
        self.saat, self.genislik = saat, genislik
        self.yaz = yaz or (lambda m: (sys.stdout.write("\r" + m + "   "), sys.stdout.flush()))
        self.ornekler: list[tuple[float, int]] = []
        self.son = ""

    def hiz(self) -> float | None:
        if len(self.ornekler) < 2:
            return None
        (t0, b0), (t1, b1) = self.ornekler[0], self.ornekler[-1]
        return (b1 - b0) / (t1 - t0) if t1 > t0 else None

    def __call__(self, inen: int, toplam: int):
        t = self.saat()
        self.ornekler.append((t, inen))
        while len(self.ornekler) > 2 and t - self.ornekler[0][0] > 5:
            self.ornekler.pop(0)
        self.son = cubuk_yaz(inen, toplam, self.hiz(), self.genislik)
        self.yaz(self.son)


def menu_satirlari(onerilen: str | None = None, d: dict | None = None) -> list[str]:
    onerilen = onerilen or ONERILEN
    satirlar = []
    for i, ad in enumerate(MENU, 1):
        a, _d, _u, b, ram = KATALOG[ad]
        isaret = "  <- ÖNERİLEN" if ad == onerilen else ""
        satirlar.append(f"  {i}) {a:<44} {boyut_yaz(b):>7}  en az {ram} GB RAM{isaret}")
    return satirlar


def etkilesimli_sec(girdi=None, yaz=None, onerilen: str | None = None, bilgi: str | None = None) -> str | None:
    """Kurulumda (Lokal seçilince) ve `superzeka model` ile sorulan model menüsü."""
    girdi, yaz = girdi or input, yaz or print
    if onerilen is None:
        onerilen, bilgi = oneri()
    yaz("\nLokal AI modeli seç: bu model hem ISA (beyin) hem 12 havari olur, internetsiz çalışır.")
    if bilgi:
        yaz(f"  Bilgisayarın: {bilgi}")
    for s in menu_satirlari(onerilen):
        yaz(s)
    yaz("  0) Şimdi değil (sonra: superzeka model)")
    varsayilan = str(MENU.index(onerilen) + 1)
    while True:
        try:
            cevap = (girdi(f"Seçim [{varsayilan}]: ") or "").strip().lower()
        except EOFError:
            cevap = ""
        cevap = cevap or varsayilan
        if cevap == "0":
            return None
        if cevap in KATALOG:
            return cevap
        if cevap.isdigit() and 1 <= int(cevap) <= len(MENU):
            return MENU[int(cevap) - 1]
        yaz(f"0 ile {len(MENU)} arasında bir sayı yaz.")
