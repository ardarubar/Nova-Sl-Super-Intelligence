"""Sistem düğümleri: kabuk, python, paket, süreç, sistem bilgisi."""
import os
import platform
import re
import shlex
import shutil
import sys

from ..core import Dugum, Param, Risk, dugum
from ..sandbox import calistir

YIKICI_ARACLAR = {"rm", "rmdir", "shred", "dd", "mkfs", "kill", "pkill", "killall", "truncate", "chmod", "chown",
                  "chgrp", "unlink", "wipefs"}
AG_ARACLARI = {"curl", "wget", "ssh", "scp", "rsync", "nc", "ncat", "ftp", "sftp", "git", "telnet"}
# Windows (PowerShell / cmd) araçları — küçük harfle, .exe'siz karşılaştırılır
YIKICI_ARACLAR |= {"del", "erase", "rd", "remove-item", "ri", "rm", "rmdir", "format", "format-volume",
                   "clear-disk", "remove-partition", "diskpart", "cipher", "stop-process", "spps", "taskkill",
                   "clear-content", "clc", "takeown", "icacls", "attrib", "vssadmin", "wbadmin", "bcdedit"}
AG_ARACLARI |= {"invoke-webrequest", "iwr", "invoke-restmethod", "irm", "curl.exe", "start-bitstransfer",
                "bitsadmin", "certutil", "test-netconnection", "new-object"}
SISTEM_WIN = {"winget", "choco", "scoop", "msiexec", "reg", "set-itemproperty", "new-itemproperty", "sc",
              "set-service", "new-service", "schtasks", "register-scheduledtask", "set-executionpolicy",
              "start-process", "runas", "netsh", "new-netfirewallrule", "install-module", "install-package",
              "add-appxpackage", "dism", "powershell", "pwsh", "cmd", "setx", "net",
              # metni komut olarak çalıştıranlar: içerikleri görünmez, en az SISTEM (onay)
              "iex", "invoke-expression", "icm", "invoke-command", "start-job", "sajb", "invoke-item", "ii",
              "wsl", "start"}
# -c / -e / -Command ile satır içi kod çalıştıran yorumlayıcılar
YORUMLAYICILAR = {"python", "python3", "py", "pythonw", "node", "deno", "ruby", "perl", "php",
                  "bash", "sh", "zsh", "dash", "powershell", "pwsh", "cmd", "wsl"}
KOD_BAYRAKLARI = {"-c", "-e", "--eval", "-command", "/c", "/k", "-encodedcommand", "-enc", "-ec", "-r"}
KABUKLAR = {"bash", "sh", "zsh", "dash", "powershell", "pwsh", "cmd"}
SISTEM_ARACLARI = {"sudo", "su", "doas", "apt", "apt-get", "dpkg", "dnf", "yum", "rpm", "pacman", "zypper", "snap",
                   "flatpak", "brew", "pip", "pip3", "pipx", "npm", "npx", "yarn", "pnpm", "gem", "cargo",
                   "systemctl", "service", "launchctl", "crontab", "docker", "podman", "mount", "umount",
                   "useradd", "userdel", "usermod", "passwd", "iptables", "ufw", "sysctl", "modprobe"} | SISTEM_WIN
WINDOWS = os.name == "nt"


DIS_YOL = r"""(?:/(?!tmp/|dev/null)|~|\$HOME|\$\{HOME\}|\.\./|\.\.\\|[A-Za-z]:[\\/]|\\\\|\$env:|%[A-Za-z]+%)"""


def _arac_adi(t0: str) -> str:
    ad = os.path.basename(t0.replace("\\", "/")).lower()
    return ad[:-4] if ad.endswith((".exe", ".com", ".bat", ".cmd")) and ad != "curl.exe" else ad


def komut_riski(komut: str) -> Risk:
    # çalışma alanı dışına yazma / taşıma / yerinde düzenleme → onay
    if re.search(r"(^|[^2&])>{1,2}\s*[\"']?" + DIS_YOL, komut) or \
       re.search(r"\btee\s+(-a\s+)?[\"']?" + DIS_YOL, komut) or \
       re.search(r"\b(mv|cp|ln|install|rsync|copy|move|xcopy|robocopy|copy-item|move-item|set-content|out-file|add-content|new-item|rename-item|ren)\b[^|;&\n]*\s[\"']?" + DIS_YOL, komut, re.I) or \
       re.search(r"\bsed\s+(-[^\s]*\s+)*-i[^|;&\n]*\s[\"']?" + DIS_YOL, komut):
        return Risk.YIKICI
    if re.search(r"\bfind\b[^|;&\n]*-(delete|exec\s+rm)\b|\bgit\s+(clean|reset\s+--hard)\b|\bxargs\s+rm\b", komut):
        return Risk.YIKICI
    # .NET çağrıları ([IO.Directory]::Delete, [IO.File]::WriteAllText ...) her zaman onay ister
    if re.search(r"\[[\w.]+\]::\s*(Delete|Remove\w*|Move|Replace|Format|WriteAll\w*|Truncate|SetAttributes|Kill)\b", komut, re.I):
        return Risk.YIKICI
    if re.search(r"\[[\w.]+\]::", komut):
        return Risk.SISTEM
    # Python/Node satır içi kod: silme çağrıları YIKICI
    if re.search(r"\b(rmtree|os\.remove|os\.unlink|os\.rmdir|removedirs|\.unlink\(|unlinkSync|rmSync|rmdirSync|fs\.rm\b)", komut):
        return Risk.YIKICI
    if re.search(r"(?i)(^|[\s;|&(])(iex|invoke-expression)\b", komut):
        ic = re.split(r"(?i)\b(?:iex|invoke-expression)\b", komut, maxsplit=1)[-1].strip().strip("\"'")
        return max(Risk.SISTEM, komut_riski(ic) if ic and ic != komut else Risk.SISTEM)
    araclar = set()
    for parca in re.split(r"[|;&]+|\$\(|`", komut):
        try:
            t = shlex.split(parca.replace("\\", "/"))      # Windows yolları (C:\\...\\arac.exe) shlex ile bozulmasın
        except ValueError:
            t = parca.split()
        while t and (re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", t[0]) or t[0] in ("env", "nohup", "time", "nice", "exec", "command", "builtin")):
            t = t[1:]      # FOO=1 rm ..., env rm ..., nohup rm ... gizlemesin
        if t:
            arac = _arac_adi(t[0])
            araclar.add(arac)
            if arac in YORUMLAYICILAR:
                bay = [i for i, x in enumerate(t) if x.lower() in KOD_BAYRAKLARI]
                if bay:
                    i = bay[0]
                    ic = " ".join(t[i + 1:]) if arac in ("cmd", "powershell", "pwsh") else (t[i + 1] if len(t) > i + 1 else "")
                    if arac in KABUKLAR and ic:
                        return max(Risk.SISTEM, komut_riski(ic))
                    return Risk.SISTEM
    if araclar & YIKICI_ARACLAR:
        return Risk.YIKICI
    if araclar & SISTEM_ARACLARI:
        return Risk.SISTEM
    if araclar & AG_ARACLARI:
        return Risk.AG
    if araclar & YORUMLAYICILAR:       # python app.py, node x.js: python.run gibi YAZMA
        return Risk.YAZMA
    if araclar & {"cp", "mv", "mkdir", "touch", "tee", "ln", "install", "tar", "unzip", "zip", "patch",
                  "copy", "move", "md", "ni", "new-item", "set-content", "sc", "out-file", "add-content",
                  "copy-item", "move-item", "rename-item", "ren", "expand-archive", "compress-archive", "xcopy",
                  "robocopy", "mkdir"} or \
       re.search(r"(^|[^2])>{1,2}", komut) or re.search(r"\bsed\s+(-[^\s]*\s+)*-i", komut):
        return Risk.YAZMA
    return Risk.OKUMA


def kabuk_argv(komut: str) -> list[str]:
    """Linux/macOS: bash. Windows: PowerShell (yoksa cmd); Git Bash varsa ve komut bash ise yine bash."""
    if not WINDOWS:
        return ["bash", "-lc", komut]
    ps = shutil.which("pwsh") or shutil.which("powershell")
    if ps:
        on = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; "
        return [ps, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", on + komut]
    return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", komut]


@dugum
class Kabuk(Dugum):
    ad = "shell.run"
    kategori = "sistem"
    aciklama = ("PowerShell komutu çalıştırır (Windows araçları). Risk komuttan otomatik hesaplanır." if WINDOWS else
                "Bash komutu çalıştırır (tüm Linux araçları). Risk komuttan otomatik hesaplanır.")
    parametreler = [Param("komut"), Param("zaman_asimi", "int", False, 120),
                    Param("girdi", "str", False, None), Param("docker_imaj", "str", False, None)]

    def risk_hesapla(self, p):
        return komut_riski(p["komut"])

    def calistir(self, b, p):
        r = calistir(kabuk_argv(p["komut"]), b.calisma_dizini, p["zaman_asimi"],
                     girdi=p["girdi"], docker_imaj=p["docker_imaj"])
        if r.kod != 0:
            raise RuntimeError(f"çıkış kodu {r.kod}: {r.stderr.strip()[-500:]}")
        return {"stdout": r.stdout, "stderr": r.stderr, "kod": r.kod,
                "satirlar": [s for s in r.stdout.splitlines() if s.strip()]}


@dugum
class PythonKod(Dugum):
    ad = "python.run"
    kategori = "kod"
    aciklama = "Python kodunu ayrı, sınırlı bir süreçte çalıştırır; stdout/stderr döner."
    risk = Risk.YAZMA
    parametreler = [Param("kod"), Param("zaman_asimi", "int", False, 120)]

    def calistir(self, b, p):
        r = calistir([sys.executable, "-c", p["kod"]], b.calisma_dizini, p["zaman_asimi"], girdi=None)
        if r.kod != 0:
            raise RuntimeError(r.stderr.strip()[-1000:])
        return {"stdout": r.stdout, "stderr": r.stderr}


@dugum
class AracVarMi(Dugum):
    ad = "sistem.arac"
    kategori = "sistem"
    aciklama = "Bir aracın kurulu olup olmadığını ve yolunu döner."
    parametreler = [Param("ad")]

    def calistir(self, b, p):
        yol = shutil.which(p["ad"])
        return {"var": bool(yol), "yol": yol}


@dugum
class AraclariKesfet(Dugum):
    ad = "sistem.kesfet"
    kategori = "sistem"
    aciklama = "PATH'teki tüm çalıştırılabilir araçları listeler (yerleşik modelin alet çantası)."
    parametreler = [Param("filtre", "str", False, "")]

    def calistir(self, b, p):
        bulunan = set()
        uzantilar = {u.lower() for u in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";") if u} if WINDOWS else None
        for k in os.environ.get("PATH", "").split(os.pathsep):
            if not k or not os.path.isdir(k):
                continue
            try:
                adlar = os.listdir(k)
            except OSError:          # okunamayan PATH klasörü düğümü durdurmasın
                continue
            for ad in adlar:
                if p["filtre"] not in ad:
                    continue
                if WINDOWS:          # Windows'ta X_OK hep doğru: uzantıya bak (DLL'ler listelenmesin)
                    if os.path.splitext(ad)[1].lower() in uzantilar:
                        bulunan.add(ad)
                elif os.access(os.path.join(k, ad), os.X_OK):
                    bulunan.add(ad)
        return {"sayi": len(bulunan), "araclar": sorted(bulunan)}


@dugum
class SistemBilgi(Dugum):
    ad = "sistem.bilgi"
    kategori = "sistem"
    aciklama = "İşletim sistemi, çekirdek, CPU, bellek ve disk bilgisi."

    def calistir(self, b, p):
        bilgi = {"os": platform.system(), "cekirdek": platform.release(),
                 "makine": platform.machine(), "python": platform.python_version(),
                 "cpu": os.cpu_count()}
        try:
            with open("/proc/meminfo") as f:
                m = dict(l.split(":", 1) for l in f.read().splitlines() if ":" in l)
            bilgi["bellek_mb"] = int(m["MemTotal"].split()[0]) // 1024
        except Exception:
            if WINDOWS:
                try:
                    import ctypes

                    class _M(ctypes.Structure):
                        _fields_ = [("l", ctypes.c_ulong), ("y", ctypes.c_ulong), ("t", ctypes.c_ulonglong),
                                    ("a", ctypes.c_ulonglong), ("x", ctypes.c_ulonglong * 5)]
                    m = _M(); m.l = ctypes.sizeof(_M)
                    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
                    bilgi["bellek_mb"] = m.t // 2**20
                except Exception:
                    pass
        d = shutil.disk_usage(b.calisma_dizini)
        bilgi["disk_bos_gb"] = round(d.free / 2**30, 1)
        return bilgi


@dugum
class PaketKur(Dugum):
    ad = "paket.kur"
    kategori = "sistem"
    aciklama = "Paket kurar: yonetici = pip | npm | apt (Linux) | winget (Windows)."
    risk = Risk.SISTEM
    parametreler = [Param("paketler", "list"), Param("yonetici", "str", False, "pip")]

    def calistir(self, b, p):
        paket = [x for x in p["paketler"] if re.fullmatch(r"[A-Za-z0-9._+\-=<>@/]+", x)]
        if len(paket) != len(p["paketler"]):
            raise ValueError("geçersiz paket adı")
        if p["yonetici"] not in ("pip", "apt", "npm", "winget") or any(x.startswith("-") for x in paket):
            raise ValueError("yonetici pip | apt | npm | winget olmalı, paket adı '-' ile başlayamaz")
        if p["yonetici"] == "winget":       # winget --id tek paket alır: her paket ayrı
            for x in paket:
                r = calistir([shutil.which("winget") or "winget", "install", "-e", "--silent", "--accept-package-agreements",
                              "--accept-source-agreements", "--id", x], b.calisma_dizini, 600)
                if r.kod != 0:
                    raise RuntimeError(f"{x}: " + (r.stderr or r.stdout)[-800:])
            return {"kuruldu": paket}
        argv = {"pip": [sys.executable, "-m", "pip", "install", "-q"],
                "apt": ["apt-get", "install", "-y", "-q"],
                "npm": [shutil.which("npm") or "npm", "install", "--silent"]}[p["yonetici"]] + paket
        r = calistir(argv, b.calisma_dizini, 600)
        if r.kod != 0:
            raise RuntimeError(r.stderr[-800:])
        return {"kuruldu": paket}
