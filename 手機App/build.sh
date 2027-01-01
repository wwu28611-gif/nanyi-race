#!/bin/bash
# 打包 APK。需要：aapt zipalign apksigner dalvik-exchange android-sdk-platform-23（apt 都有）
# 用法：KEY=簽章檔.p12 PASS=密碼 ./build.sh 網頁成品資料夾 輸出.apk
set -e
export LC_ALL=C.UTF-8
H="$(cd "$(dirname "$0")" && pwd)"; G="$1"; O="$2"; B="$(mktemp -d)"; J=/usr/lib/android-sdk/platforms/android-23/android.jar
mkdir -p "$B/a/game" "$B/stub" "$B/cls"
cp -r "$G/." "$B/a/game/"
# 舊瀏覽器備用檔：App 裡用不到，少 17 MB
rm -f "$B/a/game/"{mesh0.js,mesh1.js,car.js,data.js,meshopt.js} "$B/a/game/"music_*.js
javac -nowarn -encoding UTF-8 -source 8 -target 8 -bootclasspath "$J" -d "$B/stub" "$H"/stub/android/webkit/*.java 2>&1 | grep -v "warning\|JAVA_TOOL" || true
javac -nowarn -encoding UTF-8 -source 8 -target 8 -bootclasspath "$J" -cp "$B/stub" -d "$B/cls" "$H"/src/tw/nanyirace/app/*.java
(cd "$B/cls" && dalvik-exchange --dex --min-sdk-version=24 --output="$B/classes.dex" .)
aapt package -f -M "$H/AndroidManifest.xml" -S "$H/res" -A "$B/a" -I "$J" -F "$B/u.apk" -0 webp -0 jpg -0 bin -0 png
(cd "$B" && zip -q u.apk classes.dex)
zipalign -f -p 4 "$B/u.apk" "$B/z.apk"
apksigner sign --ks "$KEY" --ks-pass "pass:$PASS" --min-sdk-version 24 --out "$O" "$B/z.apk"
apksigner verify --verbose --min-sdk-version 24 "$O" | head -5
rm -rf "$B"
