import http.server, importlib, os, threading
import pytest


@pytest.fixture
def M(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPERZEKA_EV", str(tmp_path))
    from motor import modeller
    return importlib.reload(modeller)


def _sunucu(veri):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            bas = 0
            r = self.headers.get("Range")
            if r: bas = int(r.split("=")[1].split("-")[0])
            self.send_response(206 if r else 200)
            self.send_header("Content-Length", str(len(veri) - bas)); self.end_headers()
            self.wfile.write(veri[bas:])
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def test_katalog_ve_bos_durum(M):
    d = M.durum()
    assert {m["ad"] for m in d["modeller"]} == {"mini", "kucuk", "orta", "buyuk", "kodcu", "dev"}
    assert d["aktif"] is None and M.aktif_yol() is None
    with pytest.raises(ValueError):
        M.sec("orta")
    with pytest.raises(ValueError):
        M.indir("yok-boyle")


def test_indir_devam_et_ve_sec(M):
    veri = b"GGUF" + os.urandom(3_000_000)
    s = _sunucu(veri)
    a, dosya, _u, b, r = M.KATALOG["mini"]
    M.KATALOG["mini"] = (a, dosya, f"http://127.0.0.1:{s.server_port}/m.gguf", b, r)
    os.makedirs(M.DIZIN, exist_ok=True)
    with open(os.path.join(M.DIZIN, dosya) + ".part", "wb") as f:   # yarıda kalmış indirme
        f.write(veri[:1_000_000])
    goruldu = []
    yol = M.indir("mini", lambda i, t: goruldu.append((i, t)))
    assert open(yol, "rb").read() == veri
    assert goruldu[-1][0] == len(veri)
    assert M.secili() == "mini" and M.aktif_yol() == yol
    M.sil("mini")
    assert M.aktif_yol() is None
    s.shutdown()


def test_gguf_olmayan_reddedilir(M):
    s = _sunucu(b"<html>hata</html>")
    a, dosya, _u, b, r = M.KATALOG["kucuk"]
    M.KATALOG["kucuk"] = (a, dosya, f"http://127.0.0.1:{s.server_port}/x", b, r)
    with pytest.raises(ValueError):
        M.indir("kucuk")
    assert not os.path.exists(os.path.join(M.DIZIN, dosya))
    s.shutdown()


def test_menu(M):
    sus = lambda *_: None
    assert M.etkilesimli_sec(lambda _: "", sus, onerilen="orta") == "orta"
    assert M.etkilesimli_sec(lambda _: "", sus, onerilen="buyuk") == "buyuk"
    assert M.etkilesimli_sec(lambda _: "1", sus, onerilen="orta") == "kucuk"
    assert M.etkilesimli_sec(lambda _: "4", sus, onerilen="orta") == "kodcu"
    assert M.etkilesimli_sec(lambda _: "5", sus, onerilen="orta") == "dev"
    assert M.etkilesimli_sec(lambda _: "mini", sus, onerilen="orta") == "mini"
    assert M.etkilesimli_sec(lambda _: "0", sus, onerilen="orta") is None
    cevaplar = iter(["9", "abc", "2"])                      # yanlış cevapta yeniden sorar
    assert M.etkilesimli_sec(lambda _: next(cevaplar), sus, onerilen="orta") == "orta"
    def eof(_):
        raise EOFError
    assert M.etkilesimli_sec(eof, sus, onerilen="kucuk") == "kucuk"   # girdi yoksa öneri


def test_menu_satirlari_boyut_ram_ve_oneri(M):
    yazilan = []
    M.etkilesimli_sec(lambda _: "0", yazilan.append, onerilen="buyuk", bilgi="16 GB RAM")
    metin = "\n".join(yazilan)
    assert "16 GB RAM" in metin
    satirlar = M.menu_satirlari("buyuk")
    assert len(satirlar) == len(M.MENU) == 5
    assert sum("ÖNERİLEN" in s for s in satirlar) == 1 and "ÖNERİLEN" in satirlar[2]
    assert "2.5 GB" in satirlar[1] and "en az 8 GB RAM" in satirlar[1]
    assert "en az 32 GB RAM" in satirlar[4]


def test_katalog_menusu_istenen_modeller(M):
    k = M.KATALOG
    assert [k[a][4] for a in ("kucuk", "orta", "buyuk", "dev")] == [4, 8, 16, 32]
    assert "1.7B" in k["kucuk"][0] and "4B" in k["orta"][0] and "8B" in k["buyuk"][0] and "14B" in k["dev"][0]
    assert "Coder" in k["kodcu"][0] and "7B" in k["kodcu"][0]
    for ad, (_a, dosya, url, bayt, _r) in k.items():
        assert url.startswith("https://huggingface.co/") and url.endswith("/" + dosya) and bayt > 1e8


@pytest.mark.parametrize("ram,beklenen", [(None, "orta"), (2, "kucuk"), (4, "kucuk"), (6, "kucuk"), (7.4, "orta"),
                                          (8, "orta"), (12, "orta"), (15.6, "buyuk"), (16, "buyuk"), (31.5, "dev"),
                                          (64, "dev")])
def test_ram_onerisi(M, ram, beklenen):
    assert M.oner(ram)[0] == beklenen


def test_oneri_islemci(M):
    assert M.oner(16, avx2=False, isletim="windows")[0] == "kucuk"          # AVX2 yok: hazır paket yavaş/çalışmaz
    assert "AVX2" in M.oner(16, avx2=False, isletim="windows")[1]
    assert M.oner(16, avx2=False, isletim="linux")[0] == "buyuk"            # Linux'ta kaynaktan derlenir
    ad, neden = M.oner(16, apple=True, isletim="macos")
    assert ad == "buyuk" and "Apple Silicon" in neden


def test_ram_ortamdan_ve_durum(M, monkeypatch):
    monkeypatch.setenv("NOVASL_RAM_GB", "32")
    monkeypatch.setenv("NOVASL_AVX2", "1")
    assert M.ram_gb() == 32 and M.avx2_var() is True
    d = M.durum()
    assert d["oneri"]["ad"] == "dev" and d["donanim"]["ram_gb"] == 32
    assert [m["ad"] for m in d["modeller"] if m["onerilen"]] == ["dev"]
    monkeypatch.delenv("NOVASL_RAM_GB")
    gercek = M.ram_gb()
    assert gercek is None or gercek > 0.5


def test_cubuk_bicimi(M):
    s = M.cubuk_yaz(1_130_000_000, 2_497_280_256, 12.4e6, genislik=20)
    assert s.startswith("[#########-----------]") and " 45.2%" in s
    assert "1130/2497 MB" in s and "12.4 MB/s" in s and "kalan 1 dk 50 sn" in s
    assert s.isascii()
    assert M.cubuk_yaz(0, 0).startswith("[" + "-" * 28 + "]")               # toplam bilinmiyor: çökmez
    bitti = M.cubuk_yaz(500, 500, 1e6, genislik=10)
    assert "100.0%" in bitti and "#" * 10 in bitti and "kalan" not in bitti
    assert M.sure_yaz(3725) == "1 sa 2 dk" and M.sure_yaz(59) == "59 sn"


def test_ilerleme_hiz_olcer(M):
    zaman = iter([0.0, 1.0, 2.0, 10.0])
    yazilan = []
    i = M.Ilerleme(yaz=yazilan.append, saat=lambda: next(zaman), genislik=10)
    i(0, 100_000_000)
    assert "MB/s" not in yazilan[-1]
    i(10_000_000, 100_000_000)
    assert "10.0 MB/s" in yazilan[-1] and " 10.0%" in yazilan[-1]
    i(20_000_000, 100_000_000)
    i(100_000_000, 100_000_000)                                          # eski örnekler (5 sn'den eski) atılır
    assert "100.0%" in yazilan[-1] and "10.0 MB/s" in yazilan[-1]


def test_indir_kopan_baglantida_devam_eder(M, monkeypatch):
    veri = b"GGUF" + os.urandom(2_500_000)
    durum = {"n": 0}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            durum["n"] += 1
            bas = int(self.headers.get("Range", "bytes=0-").split("=")[1].split("-")[0])
            self.send_response(206 if bas else 200)
            self.send_header("Content-Length", str(len(veri) - bas)); self.end_headers()
            if durum["n"] == 1:                   # ilk bağlantı yarıda kopar
                self.wfile.write(veri[bas:bas + 1_000_000]); self.wfile.flush()
                self.connection.shutdown(2); return
            self.wfile.write(veri[bas:])
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setattr(M.time, "sleep", lambda *_: None)
    a, dosya, _u, b, r = M.KATALOG["mini"]
    M.KATALOG["mini"] = (a, dosya, f"http://127.0.0.1:{s.server_port}/m.gguf", b, r)
    yol = M.indir("mini", lambda *_: None)
    assert open(yol, "rb").read() == veri and durum["n"] >= 2
    s.shutdown()


def test_cli_model_menu_cikti_dosyasi(M, tmp_path, monkeypatch, capsys):
    from motor import __main__ as ana
    import builtins
    monkeypatch.setenv("NOVASL_RAM_GB", "16")
    monkeypatch.setattr(builtins, "input", lambda _="": "")          # Enter: önerilen
    cikti = tmp_path / "secim.txt"
    assert ana.main(["model", "menu", "--cikti", str(cikti)]) == 0
    assert cikti.read_text() == "buyuk"
    yazi = capsys.readouterr().out
    assert "ÖNERİLEN" in yazi and "16 GB RAM" in yazi and "llama motoru" not in yazi
    monkeypatch.setattr(builtins, "input", lambda _="": "0")
    assert ana.main(["model", "menu", "--cikti", str(cikti)]) == 0
    assert cikti.read_text() == "yok"
    capsys.readouterr()
    assert ana.main(["model", "oneri", "--sade"]) == 0
    assert capsys.readouterr().out.strip() == "buyuk"


def test_surum_0_12():
    from motor import __version__
    assert __version__ == "0.12.0"
