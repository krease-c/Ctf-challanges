#!/usr/bin/env bash
# Rebuild SecureNotes.apk from source (smali + manifest). Produces prebuilt/SecureNotes.apk.
# Needs: openjdk, apktool/smali, aapt, apksigner, keytool, and an android.jar.
#
#   apt-get install -y apktool apksigner aapt default-jdk-headless
#   ANDROID_JAR=/path/to/android.jar ./build_apk.sh
#
# android.jar (any API 21+ stub) e.g.:
#   curl -L -o android.jar https://raw.githubusercontent.com/Sable/android-platforms/master/android-30/android.jar
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ANDROID_JAR="${ANDROID_JAR:-$HERE/../build/android.jar}"
WORK="$(mktemp -d)"
cp -r "$HERE/../build/smali" "$WORK/smali"
cp "$HERE/../build/AndroidManifest.xml" "$WORK/"

# 1. (optional) sanity-compile the Java the smali mirrors
if [ -f "$ANDROID_JAR" ]; then
  mkdir -p "$WORK/classes"
  javac -cp "$ANDROID_JAR" -d "$WORK/classes" "$HERE"/java/com/northwind/securenotes/*.java
fi

# 2. assemble smali -> classes.dex
smali assemble "$WORK/smali" -o "$WORK/classes.dex"

# 3. package manifest -> apk, add the dex
aapt package -f -M "$WORK/AndroidManifest.xml" -I "$ANDROID_JAR" -F "$WORK/base.apk"
( cd "$WORK" && aapt add base.apk classes.dex )

# 4. sign (fresh debug key)
keytool -genkeypair -keystore "$WORK/debug.ks" -storepass android -keypass android \
  -alias ctf -dname "CN=SecureNotes CI, O=Northwind Devices" -keyalg RSA -keysize 2048 -validity 10000
apksigner sign --ks "$WORK/debug.ks" --ks-pass pass:android --key-pass pass:android \
  --out "$HERE/prebuilt/SecureNotes.apk" "$WORK/base.apk"
apksigner verify "$HERE/prebuilt/SecureNotes.apk"
echo "[+] built $HERE/prebuilt/SecureNotes.apk"
rm -rf "$WORK"
