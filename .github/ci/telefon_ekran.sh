#!/usr/bin/env bash
# Android emülatöründe Nova Sl telefon uygulamasının ekran görüntüleri (telefon-ekran.yml).
set -x
OUT="$RUNNER_TEMP/ekran-telefon"; mkdir -p "$OUT"
APK=android/app/build/outputs/apk/debug/app-debug.apk
UYG=com.novasl.app/.AnaEkran
adb wait-for-device
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard || true
adb shell svc power stayon true || true
adb shell settings put system screen_off_timeout 1800000 || true
adb shell cmd uimode night yes || true
adb shell settings put global hide_error_dialogs 1 || true      # emülatörün kendi "yanıt vermiyor" pencereleri görüntüye girmesin
adb install -r "$APK" || exit 1
KOD=$(curl -s localhost:8765/api/telefon | python3 -c "import json,sys;print(json.load(sys.stdin)['eslesme_adresi'].split('#e=')[1])")
PORT=$(curl -s localhost:8765/api/telefon | python3 -c "import json,sys;print(json.load(sys.stdin)['port'])")
TABAN="http://10.0.2.2:$PORT/m/"
cek() { adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS > /dev/null 2>&1 || true; sleep 0.5
  adb exec-out screencap -p > "$OUT/$1.png"; ls -la "$OUT/$1.png"; }
ac() { adb shell am start -W --activity-single-top -n $UYG -a android.intent.action.VIEW -d "'$1'"; }
# 0) açılış ekranı (debug: acilis_ms kadar ekranda tutulur) ve 1) bağlantı ekranı (henüz bilgisayar yok)
adb shell am start -n $UYG --ei acilis_ms 6000
sleep 2; cek 0-acilis
sleep 7; cek 1-baglanti
# 2) eşleş (debug APK adb'den gelen adresi kabul eder): ISA sohbeti
ac "${TABAN}#e=${KOD}"
sleep 14; cek 2-sohbet
# 3) çekmece, havari, proje, ayarlar
for e in menu h2 proje ayar; do
  ac "${TABAN}#${e}"
  sleep 7; cek "3-$e"
done
adb shell input keyevent KEYCODE_BACK; sleep 3; cek 4-geri
# 5) ulaşılamayan bilgisayar: bağlantı ekranında hata + kayıtlı bilgisayarlar listesi
ac "http://10.0.2.2:9/m/"
sleep 10; cek 5-baglanti-hata
adb logcat -d -b crash > "$OUT/cokme.txt" || true
adb logcat -d | grep -iE "chromium|console|novasl|AndroidRuntime|FATAL|libc|DEBUG" | grep -v "AppsFilter" | tail -600 > "$OUT/logcat.txt" || true
cp /tmp/panel.log "$OUT/" || true
ls -la "$OUT"
