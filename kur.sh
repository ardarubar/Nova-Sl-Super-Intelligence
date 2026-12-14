#!/usr/bin/env bash
# Nova Sl kurulumu (Linux ve macOS).  bash 3.2 (macOS) ile de calisir.
#   ./kur.sh                -> once mod sorulur: 1) Lokal  2) API ; Lokal secilirse ikinci menu: model
#   ./kur.sh --mod api      -> lokal model kurmadan, ISA + 12 havari API'den (zayif bilgisayar)
#   ./kur.sh --mod yerel    -> gomulu llama motoru + model menusu (guclu bilgisayar)
#   ./kur.sh --model orta   -> menu sormadan modeli indirir (kucuk | orta | buyuk | kodcu | dev | mini)
#   ./kur.sh --model yok    -> model indirmeden bitir (sonra: superzeka model)
#   ./kur.sh cekirdek       -> llama motoru olmadan, sadece motor
# Ortam degiskenleri: NOVASL_MOD, NOVASL_MODEL, NOVASL_PENCERE=0 (pencere bileseni kurma), NOVASL_KISAYOL=0
set -e
cd "$(dirname "$0")"
KAYNAK="$(pwd)"
MODEL="${NOVASL_MODEL:-}"; MOD="${NOVASL_MOD:-}"; CEKIRDEK=0
PENCERE="${NOVASL_PENCERE:-1}"; KISAYOL="${NOVASL_KISAYOL:-1}"
while [ $# -gt 0 ]; do
  case "$1" in
    --model) MODEL="$2"; shift 2 ;;
    --model=*) MODEL="${1#*=}"; shift ;;
    --mod) MOD="$2"; shift 2 ;;
    --mod=*) MOD="${1#*=}"; shift ;;
    cekirdek) CEKIRDEK=1; shift ;;
    yerel) shift ;;                       # eski kullanim: artik varsayilan
    *) echo "bilinmeyen secenek: $1"; exit 2 ;;
  esac
done

EV="$HOME/.superzeka"
V="$EV/venv"
ISLETIM="linux"; [ "$(uname -s)" = "Darwin" ] && ISLETIM="macos"
APPLE=0
if [ "$ISLETIM" = macos ]; then
  if [ "$(uname -m)" = arm64 ] || [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ]; then APPLE=1; fi
fi

adim()  { printf '\033[36m> %s\033[0m\n' "$1"; }
tamam() { printf '\033[32m  + %s\033[0m\n' "$1"; }
uyari() { printf '\033[33m  ! %s\033[0m\n' "$1"; }
dur()   { printf '\033[31m  x %s\033[0m\n' "$1"; exit 1; }
tty_var() { [ -r /dev/tty ] && { : < /dev/tty; } 2>/dev/null; }

# ---------------------------------------------------------------- mod secimi
if [ -z "$MOD" ]; then
  if [ -n "$MODEL" ] || [ "$CEKIRDEK" = 1 ]; then MOD=yerel
  elif tty_var; then
    echo "Nova Sl nasil calissin?"
    echo "  1) Lokal: bilgisayardaki model hem ISA (beyin) hem 12 havari (cark) - guclu bilgisayar, internetsiz"
    echo "  2) API:   ISA ve 12 havari internetteki modeller - zayif bilgisayar, lokal model kurulmaz"
    c=1; read -r -p "Secim [1/2] (varsayilan 1): " c < /dev/tty || c=1
    case "$c" in 2|api|a) MOD=api ;; *) MOD=yerel ;; esac
  else MOD=yerel; fi
fi
case "$MOD" in lokal) MOD=yerel ;; yerel|api) ;; *) echo "--mod yerel | api"; exit 2 ;; esac
[ "$MOD" = api ] && CEKIRDEK=1
tamam "mod: $MOD ($ISLETIM$( [ $APPLE = 1 ] && echo ', Apple Silicon'))"

# ---------------------------------------------------------------- 1) Python 3.10+
adim "1/5 Python kontrol ediliyor..."
python_uygun() {   # $1 calisir ve 3.10+ ve venv modulu var mi
  "$1" -c 'import sys, venv, ensurepip; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1
}
PY=""
[ "${NOVASL_HAZIR_PYTHON:-0}" = 1 ] && PY_ATLA=1 || PY_ATLA=0      # test: hazir Python indirmeyi zorla
for aday in python3.13 python3.12 python3.11 python3.10 python3 \
            /opt/homebrew/bin/python3 /usr/local/bin/python3 "$EV/python/bin/python3"; do
  yol="$(command -v "$aday" 2>/dev/null || true)"
  [ -z "$yol" ] && [ -x "$aday" ] && yol="$aday"
  [ "$PY_ATLA" = 1 ] && break
  if [ -n "$yol" ] && python_uygun "$yol"; then PY="$yol"; break; fi
done
if [ -z "$PY" ] && [ "$PY_ATLA" = 0 ] && [ "$ISLETIM" = macos ] && command -v brew >/dev/null 2>&1; then
  uyari "Python 3.10+ yok, Homebrew ile kuruluyor..."
  brew install python@3.12 >/dev/null 2>&1 || true
  for aday in /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12; do
    if [ -x "$aday" ] && python_uygun "$aday"; then PY="$aday"; break; fi
  done
fi
if [ -z "$PY" ]; then
  # Sistem yonetici izni istemeyen hazir Python (python-build-standalone), yalniz bu kullanici icin
  case "$ISLETIM-$(uname -m)" in
    macos-arm64) HEDEF=aarch64-apple-darwin ;;
    macos-*)     HEDEF=x86_64-apple-darwin; [ $APPLE = 1 ] && HEDEF=aarch64-apple-darwin ;;
    linux-x86_64) HEDEF=x86_64-unknown-linux-gnu ;;
    linux-aarch64|linux-arm64) HEDEF=aarch64-unknown-linux-gnu ;;
    *) HEDEF="" ;;
  esac
  [ -z "$HEDEF" ] && dur "Python 3.10+ bulunamadi. python.org'dan Python 3.12 kurup tekrar dene."
  uyari "Python 3.10+ bulunamadi, sadece senin kullanicin icin indiriliyor (~30 MB)..."
  mkdir -p "$EV"
  URL="https://github.com/astral-sh/python-build-standalone/releases/download/20241206/cpython-3.12.8+20241206-$HEDEF-install_only.tar.gz"
  curl -fL --progress-bar "$URL" -o "$EV/python.tar.gz" || dur "Python indirilemedi. python.org'dan Python 3.12 kur."
  rm -rf "$EV/python"; tar -xzf "$EV/python.tar.gz" -C "$EV"; rm -f "$EV/python.tar.gz"
  PY="$EV/python/bin/python3"
  python_uygun "$PY" || dur "Python acilamadi: $PY"
fi
tamam "Python: $PY ($("$PY" -c 'import platform; print(platform.python_version())'))"

# ---------------------------------------------------------------- 2) motor
adim "2/5 Motor kuruluyor..."
if [ -x "$V/bin/python" ] && ! "$V/bin/python" -c 'import sys' >/dev/null 2>&1; then
  uyari "eski sanal ortam bozuk, yeniden kuruluyor"; rm -rf "$V"
fi
[ -x "$V/bin/python" ] || "$PY" -m venv "$V" || dur "sanal ortam olusturulamadi (Ubuntu/Debian: sudo apt install python3-venv)"
"$V/bin/python" -m pip install -q --disable-pip-version-check --upgrade pip >/dev/null
rm -rf "$KAYNAK/build" 2>/dev/null || true
"$V/bin/python" -m pip install -q --disable-pip-version-check . || dur "motor kurulamadi"
mkdir -p "$HOME/.local/bin" && ln -sf "$V/bin/superzeka" "$HOME/.local/bin/superzeka"
"$V/bin/superzeka" mod "$MOD" >/dev/null
tamam "superzeka komutu: $HOME/.local/bin/superzeka"
cp -f "$KAYNAK/motor/arayuz/mobil/ikon-512.png" "$EV/ikon.png" 2>/dev/null || true

# Pencere bileseni: macOS WebKit (pyobjc), Linux Qt WebEngine. Olmazsa uygulama tarayicida acilir.
if [ "$PENCERE" != 0 ]; then
  if [ "$ISLETIM" = macos ]; then PAKET="pywebview>=5"; else PAKET="pywebview[qt]>=5"; fi
  if "$V/bin/python" -m pip install -q --disable-pip-version-check "$PAKET" >/dev/null 2>&1 \
     && "$V/bin/python" -c 'import webview' >/dev/null 2>&1; then
    tamam "uygulama penceresi hazir"
  else
    uyari "pencere bileseni kurulamadi; Nova Sl tarayicida acilir"
  fi
fi

# ---------------------------------------------------------------- Lokal: model menusu (ikinci soru)
if [ "$MOD" = yerel ] && [ "$CEKIRDEK" = 0 ] && [ -z "$MODEL" ]; then
  if tty_var && [ -z "${CI:-}" ]; then
    SECIM="$(mktemp 2>/dev/null || echo "/tmp/novasl-model.$$")"
    "$V/bin/superzeka" model menu --cikti "$SECIM" < /dev/tty || true
    MODEL="$(cat "$SECIM" 2>/dev/null || true)"; rm -f "$SECIM"
  fi
  [ -n "$MODEL" ] || MODEL=yok
fi
[ "$MOD" = yerel ] && tamam "model: ${MODEL:-yok}"

# ---------------------------------------------------------------- 3) llama motoru
if [ "$CEKIRDEK" = 0 ]; then
  adim "3/5 Gomulu llama motoru kuruluyor (llama.cpp)..."
  if [ $APPLE = 1 ]; then
    ENDEKS="https://abetlen.github.io/llama-cpp-python/whl/metal"
    export CMAKE_ARGS="-DGGML_METAL=on"
  else
    ENDEKS="https://abetlen.github.io/llama-cpp-python/whl/cpu"
  fi
  if "$V/bin/python" -m pip install -q --disable-pip-version-check --prefer-binary --only-binary=llama-cpp-python \
       --extra-index-url "$ENDEKS" "llama-cpp-python>=0.3.0,<0.4" >/dev/null 2>&1; then
    tamam "hazir paket kuruldu"
  else
    echo "  hazir paket yok, kaynaktan derleniyor (birkac dakika surebilir)..."
    if ! "$V/bin/python" -m pip install -q --disable-pip-version-check "llama-cpp-python>=0.3.0,<0.4"; then
      if [ "$ISLETIM" = macos ]; then uyari "llama motoru kurulamadi. Once: xcode-select --install  sonra tekrar: ./kur.sh"
      else uyari "llama motoru kurulamadi. Ubuntu/Debian: sudo apt install -y build-essential cmake  sonra tekrar: ./kur.sh"; fi
      CEKIRDEK=2
    fi
  fi
  if [ "$CEKIRDEK" = 0 ] && ! "$V/bin/python" -c "import llama_cpp; print('  + llama motoru calisiyor, surum', llama_cpp.__version__)"; then
    CEKIRDEK=2
  fi
  if [ "$CEKIRDEK" = 2 ]; then
    "$V/bin/python" -m pip uninstall -y -q llama-cpp-python >/dev/null 2>&1 || true
    "$V/bin/superzeka" mod api >/dev/null; MOD=api
    uyari "API moduna gecildi. Uygulamada 'OpenRouter ile baglan'. Lokal icin sonra kurulumu tekrar calistir."
  fi
fi

# ---------------------------------------------------------------- 4) model (ilerleme cubugu, yarida kalirsa devam eder)
if [ "$CEKIRDEK" = 0 ]; then
  adim "4/5 Lokal AI modeli indiriliyor"
  if [ -n "$MODEL" ] && [ "$MODEL" != yok ]; then
    n=0
    until "$V/bin/superzeka" model indir "$MODEL"; do
      n=$((n + 1))
      if [ $n -ge 3 ]; then uyari "model inmedi. Sonra: superzeka model indir $MODEL (kaldigi yerden devam eder)"; break; fi
      uyari "indirme yarida kaldi, kaldigi yerden devam ediliyor..."; sleep 3
    done
  else
    uyari "model secilmedi. Sonra: superzeka model  (ya da uygulamada Ayarlar > Lokal model)"
  fi
fi

# ---------------------------------------------------------------- 5) uygulama kisayolu
if [ "$KISAYOL" != 0 ]; then
  adim "5/5 Uygulama kisayolu"
  if [ "$ISLETIM" = macos ]; then
    APP="$HOME/Applications/Nova Sl.app"
    rm -rf "$APP"; mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
    cat > "$APP/Contents/MacOS/NovaSl" <<EOF
#!/bin/bash
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
exec "$V/bin/python" -m motor uygulama >> "$EV/uygulama.log" 2>&1
EOF
    chmod +x "$APP/Contents/MacOS/NovaSl"
    SURUM="$("$V/bin/python" -c 'import motor; print(motor.__version__)')"
    cat > "$APP/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Nova Sl</string>
  <key>CFBundleDisplayName</key><string>Nova Sl</string>
  <key>CFBundleIdentifier</key><string>com.ardarubar.novasl</string>
  <key>CFBundleExecutable</key><string>NovaSl</string>
  <key>CFBundleIconFile</key><string>NovaSl</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>$SURUM</string>
  <key>LSMinimumSystemVersion</key><string>11.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict></plist>
EOF
    IS="$(mktemp -d 2>/dev/null || echo /tmp/novasl-ikon.$$)/NovaSl.iconset"; mkdir -p "$IS"
    if command -v sips >/dev/null 2>&1 && command -v iconutil >/dev/null 2>&1; then
      for s in 16 32 128 256 512; do
        sips -z $s $s "$EV/ikon.png" --out "$IS/icon_${s}x${s}.png" >/dev/null 2>&1 || true
        d=$((s * 2)); sips -z $d $d "$EV/ikon.png" --out "$IS/icon_${s}x${s}@2x.png" >/dev/null 2>&1 || true
      done
      iconutil -c icns "$IS" -o "$APP/Contents/Resources/NovaSl.icns" >/dev/null 2>&1 || uyari "simge olusturulamadi"
    fi
    touch "$APP"
    tamam "uygulama: ~/Applications/Nova Sl.app (Launchpad'de ve Spotlight'ta 'Nova Sl')"
  else
    UYG="$HOME/.local/share/applications"; mkdir -p "$UYG"
    cat > "$UYG/nova-sl.desktop" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Nova Sl
GenericName=AI proje ekibi
Comment=ISA ve 12 havari projeyi bilgisayarinda insa eder
Exec=$V/bin/superzeka uygulama
Icon=$EV/ikon.png
Terminal=false
Categories=Development;Utility;
StartupNotify=true
StartupWMClass=Nova Sl
EOF
    chmod +x "$UYG/nova-sl.desktop"
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$UYG" >/dev/null 2>&1 || true
    MASA="$(command -v xdg-user-dir >/dev/null 2>&1 && xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
    if [ -n "$MASA" ] && [ -d "$MASA" ]; then
      cp -f "$UYG/nova-sl.desktop" "$MASA/nova-sl.desktop" && chmod +x "$MASA/nova-sl.desktop"
      command -v gio >/dev/null 2>&1 && gio set "$MASA/nova-sl.desktop" metadata::trusted true >/dev/null 2>&1 || true
    fi
    tamam "uygulama menusune 'Nova Sl' eklendi"
  fi
fi

echo
if [ "$MOD" = api ]; then
  echo "> API modu: lokal model kurulmadi. Uygulamada 'OpenRouter ile baglan', sonra Hizli kurulum."
fi
printf '\033[32m+ Kurulum tamamlandi (%s modu; degistirmek icin: superzeka mod yerel|api).\033[0m\n' "$MOD"
if [ "$ISLETIM" = macos ]; then
  echo "  Baslat: Launchpad'de 'Nova Sl'  ya da terminalde: superzeka uygulama"
else
  echo "  Baslat: uygulama menusunde 'Nova Sl'  ya da terminalde: superzeka uygulama"
fi
echo "  Telefon: superzeka panel --telefon   |   Model: superzeka model"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "  (superzeka bulunamazsa: export PATH=\"\$HOME/.local/bin:\$PATH\")" ;; esac
