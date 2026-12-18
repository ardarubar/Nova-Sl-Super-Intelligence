import ast, json, os, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from motor.__main__ import hazirla, motor_olustur
from motor.cark import ISCI, Cark, odaciga_danis
from motor.odacik.ayar import SLOTLAR, Kadro
from motor.odacik.calisan import ISA_PLAN_ISARETI

hazirla()
STDLIB = set(sys.stdlib_module_names)


def test_isci_sadece_standart_kutuphane():
    agac = ast.parse(open(ISCI, encoding="utf-8").read())
    modul = set()
    for n in ast.walk(agac):
        if isinstance(n, ast.Import):
            modul |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0, "göreli import yasak"
            modul.add(n.module.split(".")[0])
    assert modul <= STDLIB, modul - STDLIB


def test_kadro_13_slot_ve_atama(tmp_path):
    k = Kadro(str(tmp_path / "o.json"))
    assert SLOTLAR[0] == "sef" and len(SLOTLAR) == 13
    k.ata("h5", taban_url="http://x/v1", model="m", anahtar_env="X_KEY")
    assert Kadro(str(tmp_path / "o.json")).slotlar["h5"]["model"] == "m"
    with pytest.raises(KeyError):
        k.ata("h13", taban_url="u", model="m")
    k.bosalt("h5")
    assert not Kadro(str(tmp_path / "o.json")).slotlar["h5"].get("model")


@pytest.fixture
def sahte_api():
    gorulen = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            g = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            sistem, kul = g["messages"][0]["content"], g["messages"][1]["content"]
            gorulen.append({"model": g["model"], "auth": self.headers.get("Authorization"), "kul": kul})
            if ISA_PLAN_ISARETI in sistem:
                c = {"analiz": "oyun", "proje": "Top oyunu",
                     "yapi": [{"yol": "index.html", "amac": "giriş", "gorev": 1},
                              {"yol": "assets/top.svg", "amac": "top görseli", "gorev": 2}],
                     "sozlesmeler": "index.html assets/top.svg dosyasını <img id=top> ile kullanır",
                     "gorevler": [{"sira": 2, "havari": "h8", "baslik": "görsel", "tarif": "top.svg çiz", "dosyalar": ["assets/top.svg"], "bagimli": []},
                                  {"sira": 1, "havari": "h2", "baslik": "kod", "tarif": "index.html yaz", "dosyalar": ["index.html"], "bagimli": []}]}
            elif "havarisin" in sistem:
                gorev = kul.split("SENİN GÖREVİN")[1]
                if "index.html" in gorev:
                    c = {"cozum": "kod", "dosyalar": [{"yol": "index.html", "icerik": "<img id=top src='assets/top.svg'>"}], "adimlar": []}
                else:   # havari yolu yanlış yazar (klasörsüz): çark haritaya oturtur
                    c = {"cozum": "görsel", "dosyalar": [{"yol": "top.svg", "icerik": "<svg/>"}],
                         "adimlar": [{"id": "s1", "dugum": "fs.listele", "params": {"yol": "."}, "bagimli": []}]}
            elif "Havariler görevlerini aynı proje klasörüne yaptı" in sistem:
                assert "===== index.html =====" in kul and "assets/top.svg" in kul   # ISA bütün projeyi görür
                c = {"tamam": True, "degerlendirme": "bağlı", "kullaniciya": "Oyun hazır: index.html'yi aç.",
                     "dosyalar": [{"yol": "README.md", "icerik": "# Top oyunu"}], "adimlar": []}
            else:
                c = {}
            ham = json.dumps({"choices": [{"message": {"content": json.dumps(c)}}]}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(ham))); self.end_headers()
            self.wfile.write(ham)

        def log_message(self, *a): pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/v1", gorulen
    s.shutdown()


def _proxy_temizle(mp):
    for v in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy", "ALL_PROXY", "all_proxy"):
        mp.delenv(v, raising=False)


def test_isa_izole_surecte_planlar(tmp_path, sahte_api, monkeypatch):
    url, gorulen = sahte_api
    _proxy_temizle(monkeypatch)
    monkeypatch.setenv("SEF_KEY", "s1")
    k = Kadro(str(tmp_path / "o.json"))
    k.ata("sef", taban_url=url, model="sef-model", anahtar_env="SEF_KEY")
    k.ata("h2", taban_url=url, model="kod-model")
    k.ata("h8", taban_url=url, model="gorsel-model")
    r = odaciga_danis("planla", {"gorev": "top oyunu"}, k)
    assert r["ok"], r
    assert [(g["sira"], g["havari"]) for g in r["gorevler"]] == [(1, "h2"), (2, "h8")]     # ISA'nın sırası
    assert [d["yol"] for d in r["yapi"]] == ["index.html", "assets/top.svg"]
    assert "Bearer s1" in {g["auth"] for g in gorulen}


def test_uctan_uca_tek_proje_api(tmp_path, sahte_api, monkeypatch):
    url, gorulen = sahte_api
    _proxy_temizle(monkeypatch)
    k = Kadro(str(tmp_path / "o.json"))
    for s_ in ("sef", "h2", "h8"):
        k.ata(s_, taban_url=url, model="m")
    olaylar = []
    r = Cark(None, k, olay=olaylar.append, mod="api", motor=motor_olustur(set(), str(tmp_path / "d.jsonl"))).yap(
        "top oyunu", str(tmp_path / "w"))
    assert r["durum"] == "basarili", r
    assert (tmp_path / "w/index.html").exists() and (tmp_path / "w/assets/top.svg").exists()   # aynı klasör, haritadaki yol
    assert not (tmp_path / "w/top.svg").exists()
    assert (tmp_path / "w/README.md").read_text() == "# Top oyunu"                              # ISA birleştirdi
    assert r["kullaniciya"].startswith("Oyun hazır") and r["plan"]["proje"] == "Top oyunu"
    assert any("ISA projeyi birleştiriyor" in o for o in olaylar)


class SahteModel:
    """Lokal model: ISA da 12 havari de bu."""
    def __init__(self): self.cagri = []
    def sohbet(self, sistem, kullanici, json_mod=True, max_tokens=3000):
        self.cagri.append(sistem[:40])
        if ISA_PLAN_ISARETI in sistem:
            return json.dumps({"proje": "not", "yapi": [{"yol": "a/not.txt", "amac": "not", "gorev": 1},
                                                         {"yol": "a/oku.py", "amac": "okur", "gorev": 2}],
                               "gorevler": [{"sira": 1, "havari": "h5", "baslik": "not", "tarif": "yaz", "dosyalar": ["a/not.txt"]},
                                            {"sira": 2, "havari": "h2", "baslik": "kod", "tarif": "oku", "dosyalar": ["a/oku.py"], "bagimli": [1]}]})
        if "havarisin" in sistem:
            if "SENİN GÖREVİN (1." in kullanici:
                return json.dumps({"cozum": "", "dosyalar": [{"yol": "a/not.txt", "icerik": "merhaba"}]})
            assert "===== a/not.txt =====\nmerhaba" in kullanici       # sıradaki havari öncekinin dosyasını görür
            return json.dumps({"cozum": "", "dosyalar": [{"yol": "a/oku.py", "icerik": "print(open('a/not.txt').read())"}]})
        return json.dumps({"tamam": True, "kullaniciya": "Hazır.", "degerlendirme": "ok"})


class SahteKontrolcu:
    def __init__(self, motor, model=None): self.motor, self.gelen, self.model = motor, [], model
    def yap(self, istek, b):
        self.gelen.append(istek)
        return {"plan": {"plan": {"adimlar": []}}, "sonuc": {"durum": "basarili", "adimlar": {}}}


def test_lokal_mod_tek_model_isa_ve_havariler(tmp_path):
    m = SahteModel()
    kon = SahteKontrolcu(motor_olustur(set(), str(tmp_path / "d.jsonl")), m)
    r = Cark(kon, Kadro(str(tmp_path / "o.json")), mod="yerel").yap("not", str(tmp_path / "w"))
    assert r["durum"] == "basarili", r
    assert (tmp_path / "w/a/not.txt").read_text() == "merhaba" and (tmp_path / "w/a/oku.py").exists()
    assert len(m.cagri) == 4          # ISA plan + 2 havari sırayla + ISA birleştirme, hepsi aynı model


def test_lokal_mod_model_yoksa_acik_hata(tmp_path):
    r = Cark(None, Kadro(str(tmp_path / "o.json")), mod="yerel").yap("x", str(tmp_path / "w"))
    assert r["durum"] == "hata" and "lokal model yok" in r["uyari"]


def test_api_modu_isa_yoksa_acik_hata(tmp_path):
    r = Cark(None, Kadro(str(tmp_path / "o.json")), mod="api").yap("x", str(tmp_path / "w"))
    assert r["durum"] == "hata" and "ISA" in r["uyari"]


def test_isci_ortami_temiz(tmp_path):
    """İşçi motor paketini göremez ve başka sırları almaz."""
    import subprocess
    kod = "import sys,os,json;\ntry:\n import motor; m=True\nexcept ImportError: m=False\nprint(json.dumps({'motor':m,'gizli':'GIZLI_BASKA' in os.environ}))"
    p = subprocess.run([sys.executable, "-I", "-S", "-c", kod], capture_output=True, text=True, cwd=str(tmp_path),
                       env={"PATH": os.environ["PATH"]})
    assert json.loads(p.stdout) == {"motor": False, "gizli": False}


def _kadro(tmp_path):
    k = Kadro(str(tmp_path / "o.json")); k.ata("sef", taban_url="http://x/v1", model="m"); return k


def _plan(*gorevler, yapi=()):
    return {"ok": True, "proje": "p", "yapi": [{"yol": y} for y in yapi],
            "gorevler": [{"sira": i + 1, "havari": "h1", "baslik": g, "tarif": g, "bagimli": []} for i, g in enumerate(gorevler)]}


def _sahte(cikti, birlestir):
    cagri = []
    def danis(kip, yuk, kd):
        cagri.append(kip)
        if kip == "planla":
            return _plan(*[c["baslik"] for c in cikti], yapi=["a.txt", "b.txt"])
        if kip == "dalga":
            return {"ok": True, "sonuclar": [{**g, "ok": True, **next(c for c in cikti if c["baslik"] == g["baslik"])}
                                             for g in yuk["isler"]]}
        return birlestir(cagri.count("birlestir"))
    return danis, cagri


def test_isa_eksik_bulursa_tamamlar(tmp_path):
    danis, cagri = _sahte([{"baslik": "a", "dosyalar": [{"yol": "a.txt", "icerik": "merhaba {{ ad }}"}]}],
                          lambda n: {"ok": True, "tamam": False, "dosyalar": [{"yol": "b.txt", "icerik": "b"}]} if n == 1
                          else {"ok": True, "tamam": True, "kullaniciya": "Tamamlandı."})
    r = Cark(None, _kadro(tmp_path), danis=danis, motor=motor_olustur(set(), str(tmp_path / "d.jsonl"))).yap("x", str(tmp_path / "w"))
    assert cagri == ["planla", "dalga", "birlestir", "birlestir"]
    assert r["durum"] == "basarili" and r["kullaniciya"] == "Tamamlandı."
    assert (tmp_path / "w/a.txt").read_text() == "merhaba {{ ad }}" and (tmp_path / "w/b.txt").exists()


def test_birlestirme_turu_sinirli(tmp_path):
    danis, cagri = _sahte([{"baslik": "a", "dosyalar": [{"yol": "a.txt", "icerik": "a"}]}],
                          lambda n: {"ok": True, "tamam": False, "dosyalar": [{"yol": "b.txt", "icerik": str(n)}]})
    r = Cark(None, _kadro(tmp_path), danis=danis, max_tamamlama=2).yap("x", str(tmp_path / "w"))
    assert cagri.count("birlestir") == 3 and r["durum"] == "kismi"


def test_cark_kacis_yolunu_engeller(tmp_path):
    danis, _ = _sahte([{"baslik": "a", "dosyalar": [{"yol": "../../disari.txt", "icerik": "x"}]}],
                      lambda n: {"ok": True, "tamam": True})
    r = Cark(None, _kadro(tmp_path), danis=danis).yap("x", str(tmp_path / "w"))
    assert r["durum"] == "kismi" and not (tmp_path / "disari.txt").exists()
    assert r["turlar"][0]["rapor"][0]["durum"] == "basarisiz"


def test_isa_plan_veremezse_acik_hata(tmp_path):
    r = Cark(None, _kadro(tmp_path), danis=lambda *a: {"ok": False, "hata": "hesapta kredi yetersiz"}).yap("x", str(tmp_path / "w"))
    assert r["durum"] == "hata" and "kredi yetersiz" in r["uyari"]


def test_motor_hatasi_donguyu_oldurmez(tmp_path):
    danis, _ = _sahte([{"baslik": "a", "adimlar": [{"id": "s1", "dugum": "yok.dugum", "params": {}, "bagimli": []}]},
                       {"baslik": "b", "dosyalar": [{"yol": "b.txt", "icerik": "b"}]}],
                      lambda n: {"ok": True, "tamam": False, "kullaniciya": "1. iş olmadı"})
    r = Cark(None, _kadro(tmp_path), danis=danis).yap("x", str(tmp_path / "w"))
    assert [x["durum"] for x in r["turlar"][0]["rapor"]] == ["basarisiz", "basarili"]
    assert (tmp_path / "w/b.txt").exists() and r["kullaniciya"] == "1. iş olmadı"


def test_api_modunda_bagimsiz_gorevler_ayni_turda(tmp_path):
    gorevler = [{"sira": 1, "bagimli": []}, {"sira": 2, "bagimli": []}, {"sira": 3, "bagimli": [1, 2]}, {"sira": 4, "bagimli": [3]}]
    api = Cark(None, _kadro(tmp_path), mod="api")._dalgalar(gorevler)
    assert [[g["sira"] for g in d] for d in api] == [[1, 2], [3], [4]]
    assert len(Cark(None, _kadro(tmp_path), mod="yerel")._dalgalar(gorevler)) == 4     # lokal: tek tek


def test_yol_haritaya_oturur():
    from motor.cark import yol_duzelt
    h = ["index.html", "assets/top.svg", "js/oyun.js"]
    assert yol_duzelt("top.svg", h) == "assets/top.svg"
    assert yol_duzelt("oyunum/js/oyun.js", h) == "js/oyun.js"
    assert yol_duzelt("./index.html", h) == "index.html"
    assert yol_duzelt("css/stil.css", h) == "css/stil.css"
    for kotu in ("../x", "/etc/passwd", "C:/Windows/x", "a/../../b", "~/x"):
        assert yol_duzelt(kotu, h) is None


def test_isa_bagimliliklari_duzeltir():
    import importlib.util
    spec = importlib.util.spec_from_file_location("c", ISCI); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
    cevap = {"gorevler": [{"sira": 5, "havari": "h2", "tarif": "b", "bagimli": [3, 9, "x"]},
                          {"sira": 3, "havari": "yok", "tarif": "a", "bagimli": [5]}]}
    r = c.planla({"gorev": "x", "sef": {"slot": "sef", "model": "m"}, "havariler": [{"slot": "h2", "model": "m"}]},
                 lambda *a: json.dumps(cevap))
    assert [(g["sira"], g["havari"], g["bagimli"]) for g in r["gorevler"]] == [(1, "h2", []), (2, "h2", [1])]


def test_istemlerde_sef_kelimesi_yok():
    """Kullanıcıya ve modele görünen adı ISA; "şef" kelimesi hiçbir istemde geçmez."""
    from motor.odacik import calisan
    assert calisan.ISA_PLANLA.startswith(ISA_PLAN_ISARETI)
    for ad in ("ISA_PLANLA", "HAVARI", "ISA_BIRLESTIR"):
        assert "şef" not in getattr(calisan, ad).lower(), ad
