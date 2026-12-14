#!/usr/bin/env bash
# Android emülatöründe Nova Sl telefon uygulamasının ekran görüntüleri (telefon-ekran.yml).
set -x
OUT="$RUNNER_TEMP/ekran-telefon"; mkdir -p "$OUT"
APK=android/app/build/outputs/apk/debug/app-debug.apk
adb wait-for-device
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard || true
adb shell svc power stayon true || true
adb shell settings put system screen_off_timeout 1800000 || true
adb install -r "$APK" || exit 1
KOD=$(curl -s localhost:8765/api/telefon | python3 -c "import json,sys;print(json.load(sys.stdin)['eslesme_adresi'].split('#e=')[1])")
PORT=$(curl -s localhost:8765/api/telefon | python3 -c "import json,sys;print(json.load(sys.stdin)['port'])")
TABAN="http://10.0.2.2:$PORT/m/"
cek() { adb exec-out screencap -p > "$OUT/$1.png"; ls -la "$OUT/$1.png"; }
# ilk açılış (eşleşmemiş): başlangıç ekranı
adb shell am start -W -n com.novasl.app/.AnaEkran
sleep 6; cek 0-baslangic
# eşleş (debug APK adb'den gelen adresi kabul eder) ve ana ekran
adb shell am start -W --activity-single-top -n com.novasl.app/.AnaEkran -a android.intent.action.VIEW -d "'${TABAN}#e=${KOD}'"
sleep 12; cek 1-ana
for e in isa h2 proje ayar; do
  adb shell am start -W --activity-single-top -n com.novasl.app/.AnaEkran -a android.intent.action.VIEW -d "'${TABAN}#${e}'"
  sleep 7; cek "2-$e"
done
adb shell input keyevent KEYCODE_BACK; sleep 3; cek 3-geri
adb logcat -d | grep -iE "chromium|console|novasl|AndroidRuntime" | tail -200 > "$OUT/logcat.txt" || true
cp /tmp/panel.log "$OUT/" || true
ls -la "$OUT"
