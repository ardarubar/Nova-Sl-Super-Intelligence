# Nova Sl kurulumu (Windows 10 / 11)
#
# Tek satir (PowerShell'e yapistir):
#   irm https://raw.githubusercontent.com/ardarubar-debug/Nova-Sl-Super-Intelligence/main/kur.ps1 | iex
# Indirdigin klasorden: kur.bat dosyasina cift tikla
# Secenekler:  -Mod yerel|api   -Model kucuk|orta|buyuk|kodcu|dev|mini|yok    -Cekirdek  (llama motoru olmadan)
# Ortam degiskenleri: NOVASL_MOD, NOVASL_MODEL, NOVASL_CEKIRDEK=1, NOVASL_PENCERE=0 (pencere bileseni kurma),
#   NOVASL_REF (indirilecek dal/etiket/commit, varsayilan main), NOVASL_ZIP (tam zip adresi)
# Lokal secilince ikinci menu: modeller, boyutlari ve en az RAM; bilgisayarin RAM'i (ve AVX2) okunur, onerilen isaretlenir.
#   yerel (Lokal): bilgisayardaki model hem ISA (beyin) hem 12 havari (cark) - guclu bilgisayar
#   api          : ISA ve 12 havari internetteki modeller, lokal model kurulmaz - zayif bilgisayar
# Not: param() blogu yok; "irm | iex" ile calisinca dosya basindaki BOM param()'i bozuyordu.
$Mod = $env:NOVASL_MOD; $Model = $env:NOVASL_MODEL; $Pencere = ("$env:NOVASL_PENCERE".Trim() -ne "0"); $Cekirdek = ("$env:NOVASL_CEKIRDEK".Trim().ToLower() -in @("1", "true", "evet", "yes"))
for ($i = 0; $i -lt $args.Count; $i++) {
    switch -regex ("$($args[$i])") {
        '^-{1,2}mod$'      { $i++; $Mod = "$($args[$i])" }
        '^-{1,2}mod[=:]'   { $Mod = ("$($args[$i])" -split '[=:]', 2)[1] }
        '^-{1,2}model$'    { $i++; $Model = "$($args[$i])" }
        '^-{1,2}model[=:]' { $Model = ("$($args[$i])" -split '[=:]', 2)[1] }
        '^-{1,2}cekirdek$' { $Cekirdek = $true }
    }
}
$Mod = "$Mod".Trim().ToLower(); $Model = "$Model".Trim().ToLower()

$ErrorActionPreference = "Continue"   # yerel programlarin stderr ciktisi kurulumu durdurmasin
$ProgressPreference = "SilentlyContinue"
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Depo   = "https://github.com/ardarubar-debug/Nova-Sl-Super-Intelligence"
$Ev     = Join-Path $env:USERPROFILE ".superzeka"
$Venv   = Join-Path $Ev "venv"
$VPy    = Join-Path $Venv "Scripts\python.exe"
$Bin    = Join-Path $Ev "bin"

function Adim($m) { Write-Host "> $m" -ForegroundColor Cyan }
function Tamam($m) { Write-Host "  + $m" -ForegroundColor Green }
function Uyari($m) { Write-Host "  ! $m" -ForegroundColor Yellow }
function Dur($m) { Write-Host "  x $m" -ForegroundColor Red; Read-Host "Kapatmak icin Enter"; exit 1 }

# ---------------------------------------------------------------- 0) kaynak
$Kaynak = $null
if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot "pyproject.toml"))) { $Kaynak = $PSScriptRoot }
if (-not $Kaynak) {
    Adim "Nova Sl indiriliyor (GitHub)..."
    $Hedef = Join-Path $env:USERPROFILE "Nova-Sl"
    $Zip = Join-Path $env:TEMP "nova-sl.zip"
    $Ref = "$env:NOVASL_REF".Trim(); if (-not $Ref) { $Ref = "main" }
    $ZipUrl = "$env:NOVASL_ZIP".Trim(); if (-not $ZipUrl) { $ZipUrl = "$Depo/archive/$Ref.zip" }
    try { Invoke-WebRequest $ZipUrl -OutFile $Zip -UseBasicParsing -ErrorAction Stop }
    catch { Dur "GitHub'dan indirilemedi: $_" }
    # Eski klasoru temizle; silinemeyen dosya olursa (or. antivirus kilidi) uzerine yazarak devam et.
    if (Test-Path $Hedef) { Remove-Item $Hedef -Recurse -Force -ErrorAction SilentlyContinue }
    New-Item -ItemType Directory -Force $Hedef | Out-Null
    # Dosya dosya ac: antivirus tek bir dosyayi (or. kur.ps1) engellerse kurulum durmasin.
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $atlanan = @()
    $arsiv = [IO.Compression.ZipFile]::OpenRead($Zip)
    try {
        foreach ($g in $arsiv.Entries) {
            $ic = $g.FullName.Substring($g.FullName.IndexOf('/') + 1)
            if (-not $ic) { continue }
            $yol = Join-Path $Hedef ($ic -replace '/', '\')
            if ($g.FullName.EndsWith('/')) { New-Item -ItemType Directory -Force $yol | Out-Null; continue }
            New-Item -ItemType Directory -Force (Split-Path $yol) | Out-Null
            try { [IO.Compression.ZipFileExtensions]::ExtractToFile($g, $yol, $true) } catch { $atlanan += $ic }
        }
    } finally { $arsiv.Dispose() }
    Remove-Item $Zip -Force -ErrorAction SilentlyContinue
    if (-not (Test-Path (Join-Path $Hedef "pyproject.toml"))) { Dur "Dosyalar acilamadi (antivirus engellemis olabilir): $Hedef" }
    $onemli = @($atlanan | Where-Object { $_ -notmatch '^(kur\.(ps1|bat|sh)|modeli_indir\.sh)$' })
    if ($onemli) { Uyari ("acilamayan dosyalar: " + ($onemli -join ", ")) }
    $Kaynak = $Hedef
    Tamam "indirildi: $Hedef"
}
Set-Location $Kaynak

# ---------------------------------------------------------------- mod secimi
if (-not $Mod) {
    if ($Model -or $Cekirdek -or $env:CI) { $Mod = "yerel" }
    else {
        Write-Host ""
        Write-Host "Nova Sl nasil calissin?" -ForegroundColor Cyan
        Write-Host "  1) Lokal: bilgisayardaki model hem ISA (beyin) hem 12 havari (cark) - guclu bilgisayar, internetsiz"
        Write-Host "  2) API:   ISA ve 12 havari internetteki modeller - zayif bilgisayar, lokal model kurulmaz"
        $c = $null
        try { $c = Read-Host "Secim [1/2] (varsayilan 1)" } catch {}
        $Mod = if ("$c".Trim() -in @("2", "api", "a")) { "api" } else { "yerel" }
    }
}
if ($Mod -eq "lokal") { $Mod = "yerel" }
if ($Mod -notin @("yerel", "api")) { Uyari "bilinmeyen mod '$Mod', Lokal (yerel) secildi"; $Mod = "yerel" }
if ($Mod -eq "api") { $Cekirdek = $true }
Tamam "mod: $Mod"

# ---------------------------------------------------------------- 1) Python
function Python-Bul {
    $adaylar = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($s in "3.12", "3.11", "3.13", "3.10") { $adaylar += ,@("py", "-$s") }
    }
    $adaylar += ,@("python")
    foreach ($a in $adaylar) {
        try {
            $exe = $a[0]; $arg = @($a | Select-Object -Skip 1)
            $yol = & $exe @arg -c "import sys; print(sys.executable) if sys.version_info >= (3,10) else sys.exit(1)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $yol -and ($yol -notmatch "WindowsApps")) { return $yol.Trim() }
        } catch {}
    }
    return $null
}

Adim "1/5 Python kontrol ediliyor..."
$Py = Python-Bul
if (-not $Py) {
    Uyari "Python 3.10+ bulunamadi, kuruluyor (yalnizca senin kullanicin icin)..."
    $kuruldu = $false
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        & winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
        $kuruldu = $true
        # winget kullanici PATH'ine yazar; bu oturumda gorunsun ki Python ikinci kez kurulmasin
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
    }
    if (-not $kuruldu -or -not (Python-Bul)) {
        $kurucu = Join-Path $env:TEMP "python-3.12-kurulum.exe"
        $mim = if ([Environment]::Is64BitOperatingSystem) { "-amd64" } else { "" }
        try { Invoke-WebRequest "https://www.python.org/ftp/python/3.12.8/python-3.12.8$mim.exe" -OutFile $kurucu -UseBasicParsing -ErrorAction Stop }
        catch { Dur "Python indirilemedi: $_" }
        Start-Process $kurucu -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_test=0" -Wait
        Remove-Item $kurucu -ErrorAction SilentlyContinue
    }
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
    $Py = Python-Bul
    if (-not $Py) {
        foreach ($k in (Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue)) { $Py = $k.FullName }
    }
    if (-not $Py) { Dur "Python kurulamadi. python.org'dan Python 3.12 kurup tekrar dene." }
}
Tamam "Python: $Py"

# ---------------------------------------------------------------- 2) motor
Adim "2/5 Motor kuruluyor..."
# Eski sanal ortam bozuksa (Python kaldirilmis/guncellenmis) sil, yeniden kur
if (Test-Path $VPy) {
    & $VPy -c "import sys" 2>$null
    if ($LASTEXITCODE -ne 0) { Uyari "eski sanal ortam bozuk, yeniden kuruluyor"; Remove-Item $Venv -Recurse -Force -ErrorAction SilentlyContinue }
}
if (-not (Test-Path $VPy)) { & $Py -m venv $Venv; if ($LASTEXITCODE -ne 0) { Dur "sanal ortam olusturulamadi" } }
& $VPy -m pip install -q --disable-pip-version-check --upgrade pip | Out-Null
Remove-Item (Join-Path $Kaynak "build") -Recurse -Force -ErrorAction SilentlyContinue
& $VPy -m pip install -q --disable-pip-version-check . ; if ($LASTEXITCODE -ne 0) { Dur "motor kurulamadi" }
New-Item -ItemType Directory -Force $Bin | Out-Null
# %USERPROFILE% ile yaz: kullanici adinda Turkce harf (S, C, G, I, O, U) olsa da .cmd bozulmasin
Set-Content -Encoding ASCII (Join-Path $Bin "superzeka.cmd") "@echo off`r`nset PYTHONUTF8=1`r`nset PYTHONIOENCODING=utf-8`r`n`"%USERPROFILE%\.superzeka\venv\Scripts\superzeka.exe`" %*"
$kp = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $kp) { $kp = "" }
if (($kp -split ";") -notcontains $Bin) {
    [Environment]::SetEnvironmentVariable("Path", ($kp.TrimEnd(";") + ";" + $Bin).TrimStart(";"), "User")
}
$env:Path = "$Bin;$env:Path"
Tamam "superzeka komutu eklendi"
& (Join-Path $Venv "Scripts\superzeka.exe") mod $Mod | Out-Null

$SZ = Join-Path $Venv "Scripts\superzeka.exe"

# Pencere bileseni (pywebview + WebView2): uygulama tarayici sekmesi yerine kendi penceresinde acilir
if ($Pencere) {
    & $VPy -m pip install -q --disable-pip-version-check "pywebview>=5" 2>$null | Out-Null
    & $VPy -c "import webview" 2>$null
    if ($LASTEXITCODE -eq 0) { Tamam "uygulama penceresi hazir (WebView2)" }
    else { Uyari "pencere bileseni kurulamadi; Nova Sl tarayicida acilir" }
}

# ---------------------------------------------------------------- Lokal: model menusu (ikinci soru)
if (($Mod -eq "yerel") -and (-not $Cekirdek) -and (-not $Model)) {
    if ($env:CI) { $Model = "yok" }
    else {
        $secimDosyasi = Join-Path $env:TEMP "novasl-model.txt"
        Remove-Item $secimDosyasi -Force -ErrorAction SilentlyContinue
        & $SZ model menu --cikti $secimDosyasi
        if (Test-Path $secimDosyasi) { $Model = (Get-Content $secimDosyasi -Raw).Trim() }
        if (-not $Model) { $Model = "yok" }
    }
}
if ($Mod -eq "yerel") { Tamam "model: $Model" }

# ---------------------------------------------------------------- 3) llama motoru
$Llama = $false
if (-not $Cekirdek) {
    Adim "3/5 Gomulu llama motoru kuruluyor (llama.cpp)..."
    # Hazir paketler AVX2 ister; AVX2'siz islemcide (eski / bazi Celeron, Pentium) 0xc000001d ile cokerler.
    # Deneme ayri bir surecte yapildigi icin cokme kurulumu durdurmaz; sonraki yola gecilir.
    $Avx2 = $true
    try {
        $kt = Add-Type -MemberDefinition '[DllImport("kernel32.dll")] public static extern bool IsProcessorFeaturePresent(uint f);' -Name NovaCpu -Namespace NovaSl -PassThru
        $Avx2 = [bool]$kt::IsProcessorFeaturePresent(40)
    } catch {}
    $Dene = "import llama_cpp; llama_cpp.llama_backend_init(); print('  + llama motoru calisiyor, surum', llama_cpp.__version__)"
    $calisti = $false
    if (-not $Avx2) { Uyari "islemci AVX2 bildirmiyor; hazir paket calismazsa kaynaktan derleme denenecek" }
    if ($true) {
        # 1) Nova Sl'nin kendi paketi (AVX2 ister), Visual C++ kitapligi icinde
        & $VPy -m pip install -q --disable-pip-version-check --force-reinstall --no-deps --only-binary=llama-cpp-python `
            --find-links "$Depo/releases/expanded_assets/llama-win" "llama-cpp-python==0.3.38" 2>$null
        if ($LASTEXITCODE -eq 0) { & $VPy -m pip install -q --disable-pip-version-check "llama-cpp-python==0.3.38" 2>$null | Out-Null }
        & $VPy -c $Dene 2>$null
        $calisti = ($LASTEXITCODE -eq 0)
        if (-not $calisti) {
            # 2) llama-cpp-python'un hazir paketi
            & $VPy -m pip install -q --disable-pip-version-check --force-reinstall --prefer-binary --only-binary=llama-cpp-python `
                --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu "llama-cpp-python>=0.3.0,<0.4" 2>$null
            & $VPy -c $Dene 2>$null
            $calisti = ($LASTEXITCODE -eq 0)
        }
    }
    if (-not $calisti) {
        # 3) kaynaktan derleme, bu islemciye gore (Visual Studio Build Tools + CMake varsa)
        Uyari "hazir paket bu islemcide calismadi, kaynaktan derleme deneniyor (Visual Studio Build Tools gerekir)..."
        $env:CMAKE_ARGS = "-DGGML_NATIVE=ON -DGGML_OPENMP=OFF -DLLAMA_CURL=OFF"
        & $VPy -m pip install -q --disable-pip-version-check --force-reinstall --no-binary llama-cpp-python "llama-cpp-python>=0.3.0,<0.4"
        & $VPy -c $Dene 2>$null
        $calisti = ($LASTEXITCODE -eq 0)
    }
    if ($calisti) { $Llama = $true }
    else {
        # Bozuk/cokebilen paketi birakma; API moduna gec ki panel calissin
        & $VPy -m pip uninstall -y -q llama-cpp-python 2>$null | Out-Null
        & (Join-Path $Venv "Scripts\superzeka.exe") mod api | Out-Null
        $Mod = "api"
        Uyari "llama motoru kurulamadi; API moduna gecildi. Panelde OpenRouter'a baglan. Lokal icin sonra kurulumu tekrar calistir."
    }
}

# ---------------------------------------------------------------- 4) model (ilerleme cubugu ile, yarida kalirsa devam eder)
if ($Llama) {
    Adim "4/5 Lokal AI modeli indiriliyor"
    $env:PYTHONUTF8 = "1"
    if ($Model -and ($Model -ne "yok")) {
        $deneme = 0
        do {
            $deneme++
            & $SZ model indir $Model
            $indi = ($LASTEXITCODE -eq 0)
            if (-not $indi -and $deneme -lt 3) { Uyari "indirme yarida kaldi, kaldigi yerden devam ediliyor..."; Start-Sleep 3 }
        } while (-not $indi -and $deneme -lt 3)
        if ($indi) { Tamam "model hazir: $Model (ISA ve 12 havarinin tek beyni)" }
        else { Uyari "model inmedi. Sonra: superzeka model indir $Model (kaldigi yerden devam eder)" }
    } else { Uyari "model secilmedi. Sonra: superzeka model  (ya da uygulamada Ayarlar > Lokal model)" }
}

# ---------------------------------------------------------------- 5) kisayollar (konsolsuz uygulama)
Adim "5/5 Masaustu ve Baslat menusu kisayolu"
# pythonw: konsol penceresi acilmaz; uygulama kendi penceresinde acilir (olmazsa tarayicida)
$ikon = Join-Path $Ev "ikon.ico"
$ikonKaynak = Join-Path $Kaynak "motor\arayuz\mobil\ikon.ico"
if (Test-Path $ikonKaynak) { Copy-Item $ikonKaynak $ikon -Force -ErrorAction SilentlyContinue }
$PyW = Join-Path $Venv "Scripts\pythonw.exe"
if (-not (Test-Path $PyW)) { $PyW = $VPy }
$kisayol = 0
foreach ($yer in @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("Programs"))) {
    if (-not $yer) { continue }
    try {
        if (-not (Test-Path $yer)) { New-Item -ItemType Directory -Force $yer | Out-Null }
        $sh = New-Object -ComObject WScript.Shell
        $k = $sh.CreateShortcut((Join-Path $yer "Nova Sl.lnk"))
        $k.TargetPath = $PyW
        $k.Arguments = "-m motor uygulama"
        $k.WorkingDirectory = $env:USERPROFILE
        if (Test-Path $ikon) { $k.IconLocation = $ikon }
        $k.Description = "Nova Sl uygulamasi"
        $k.Save()
        $kisayol++
    } catch { Uyari "kisayol olusturulamadi ($yer): $_" }
}
if ($kisayol -gt 0) { Tamam "masaustune ve Baslat menusune 'Nova Sl' kisayolu kondu" }

Write-Host ""
if ($Mod -eq "api") { Write-Host "> API modu: lokal model kurulmadi. Uygulamada 'OpenRouter ile baglan', sonra Hizli kurulum." -ForegroundColor Cyan }
Write-Host "+ Kurulum tamamlandi ($Mod modu; degistirmek icin: superzeka mod yerel|api)." -ForegroundColor Green
Write-Host "  Baslat: masaustundeki 'Nova Sl' kisayolu  ya da yeni bir terminalde:  superzeka uygulama"
Write-Host "  Telefon: superzeka panel --telefon   |   Model: superzeka model"
