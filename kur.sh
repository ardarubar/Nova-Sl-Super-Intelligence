#!/usr/bin/env bash
# Nova Sl kurulumu (Linux / macOS).
#   ./kur.sh                → önce mod sorulur: Lokal (model hem ISA hem 12 havari) ya da API
#   ./kur.sh --mod api      → lokal model kurmadan, ISA + 12 havari API'den (zayıf bilgisayar)
#   ./kur.sh --mod yerel    → gömülü llama motoru + model menüsü (güçlü bilgisayar)
#   ./kur.sh --model orta   → menü sormadan modeli indirir (mini | kucuk | orta | buyuk)
#   ./kur.sh --model yok    → model indirmeden bitir (sonra: superzeka model)
#   ./kur.sh cekirdek       → llama motoru olmadan, sadece motor
set -e
cd "$(dirname "$0")"
MODEL="${NOVASL_MODEL:-}"; MOD="${NOVASL_MOD:-}"; CEKIRDEK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --model) MODEL="$2"; shift 2 ;;
    --model=*) MODEL="${1#*=}"; shift ;;
    --mod) MOD="$2"; shift 2 ;;
    --mod=*) MOD="${1#*=}"; shift ;;
    cekirdek) CEKIRDEK=1; shift ;;
    yerel) shift ;;                       # eski kullanım: artık varsayılan
    *) echo "bilinmeyen seçenek: $1"; exit 2 ;;
  esac
done
if [ -z "$MOD" ]; then
  if [ -n "$MODEL" ] || [ "$CEKIRDEK" = 1 ]; then MOD=yerel
  elif [ -r /dev/tty ] && { : < /dev/tty; } 2>/dev/null; then
    echo "Nova Sl nasıl çalışsın?"
    echo "  1) Lokal: bilgisayardaki model hem ISA (beyin) hem 12 havari (çark) — güçlü bilgisayar, internetsiz"
    echo "  2) API:   ISA ve 12 havari internetteki modeller — zayıf bilgisayar, lokal model kurulmaz"
    read -r -p "Seçim [1/2] (varsayılan 1): " c < /dev/tty || c=1
    case "$c" in 2|api|a) MOD=api ;; *) MOD=yerel ;; esac
  else MOD=yerel; fi
fi
case "$MOD" in lokal) MOD=yerel ;; yerel|api) ;; *) echo "--mod yerel | api"; exit 2 ;; esac
[ "$MOD" = api ] && CEKIRDEK=1
V=~/.superzeka/venv
echo "▸ 1/3 Motor kuruluyor…"
python3 -m venv "$V"
"$V/bin/pip" install -q --upgrade pip
"$V/bin/pip" install -q .
mkdir -p ~/.local/bin && ln -sf "$V/bin/superzeka" ~/.local/bin/superzeka
"$V/bin/superzeka" mod "$MOD" >/dev/null

if [ "$CEKIRDEK" = 0 ]; then
  echo "▸ 2/3 Gömülü llama motoru kuruluyor (llama.cpp)…"
  if "$V/bin/pip" install -q --prefer-binary --only-binary=llama-cpp-python \
       --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu "llama-cpp-python>=0.3.0,<0.4" 2>/dev/null; then
    echo "  ✓ hazır paket kuruldu"
  else
    echo "  hazır paket yok, kaynaktan derleniyor (birkaç dakika sürebilir; cmake ve C++ derleyici gerekir)…"
    if ! "$V/bin/pip" install -q "llama-cpp-python>=0.3.0,<0.4"; then
      echo "  ✗ llama motoru kurulamadı. Ubuntu/Debian: sudo apt install -y build-essential cmake  → sonra tekrar: bash kur.sh"
      CEKIRDEK=2
    fi
  fi
  "$V/bin/python" -c "import llama_cpp; print('  ✓ llama motoru çalışıyor, sürüm', llama_cpp.__version__)" 2>/dev/null || CEKIRDEK=2
fi

if [ "$CEKIRDEK" = 0 ]; then
  echo "▸ 3/3 Lokal AI modeli"
  if [ -n "$MODEL" ]; then
    [ "$MODEL" = "yok" ] || "$V/bin/superzeka" model indir "$MODEL"
  elif [ -r /dev/tty ] && { : < /dev/tty; } 2>/dev/null; then
    "$V/bin/superzeka" model kur < /dev/tty
  else
    echo "  Model seçmek için: superzeka model   (ya da panelde: Lokal AI modeli → İndir)"
  fi
fi
echo
if [ "$MOD" = api ]; then
  echo "▸ API modu: lokal model kurulmadı. Panelde OpenRouter'a bağlan, ISA'ya ve havarilere model seç."
fi
echo "✓ Nova Sl kuruldu ($MOD modu, değiştirmek için: superzeka mod yerel|api)."
echo "  Başlat: superzeka   ·   Telefon: superzeka panel --telefon   ·   Model: superzeka model"
