"""Windows makine koruması ve PowerShell risk sınıflaması (her işletim sisteminde çalışır)."""
import pytest

from motor.core import Risk
from motor.gate import WIN_KALIPLARI, Kapi, Politika
from motor.nodes.sistem import kabuk_argv, komut_riski


@pytest.fixture
def kapi():
    return Kapi(Politika(yasak_kaliplar=Politika().yasak_kaliplar + WIN_KALIPLARI))


@pytest.mark.parametrize("komut", [
    "Remove-Item -Recurse -Force C:\\ ", "Remove-Item C:\\Windows -Recurse", "rd /s /q C:\\ ",
    "del /s /q C:\\Users\\*", "format C: /q", "diskpart", "Stop-Computer", "Restart-Computer -Force",
    'reg delete "HKLM\\Software\\x"', "shutdown /s /t 0", "Remove-Item -Recurse $env:USERPROFILE",
    "cipher /w:C:", "vssadmin delete shadows /all", "bcdedit /set x", "Clear-Disk -Number 0",
])
def test_windows_yikici_reddedilir(kapi, komut):
    assert kapi.kontrol("s", "shell.run", komut_riski(komut), {"komut": komut})[0] == "ret"


@pytest.mark.parametrize("komut,beklenen", [
    ("Get-ChildItem", Risk.OKUMA),
    ("echo hi > notlar.txt", Risk.YAZMA),
    ("New-Item -ItemType Directory proje", Risk.YAZMA),
    ("del notlar.txt", Risk.YIKICI),
    ("Remove-Item -Recurse .\\build", Risk.YIKICI),
    ("echo x > C:\\Windows\\a.txt", Risk.YIKICI),
    ("Copy-Item a.txt C:\\Users\\x", Risk.YIKICI),
    ("winget install Git.Git", Risk.SISTEM),
    ("Set-ExecutionPolicy Unrestricted", Risk.SISTEM),
    ("iwr https://example.com", Risk.AG),
    ("C:\\Windows\\System32\\taskkill.exe /F /IM x.exe", Risk.YIKICI),
])
def test_windows_risk(komut, beklenen):
    assert komut_riski(komut) == beklenen


def test_alt_klasor_silme_reddedilmez_onay_ister(kapi):
    k = "Remove-Item -Recurse C:\\Users\\arda\\SuperZeka\\isler\\eski"
    assert kapi.kontrol("s", "shell.run", komut_riski(k), {"komut": k})[0] == "onay_gerek"


def test_kabuk_argv_linux_veya_windows():
    argv = kabuk_argv("echo 1")
    assert argv[-1].endswith("echo 1")
