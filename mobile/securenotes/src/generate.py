#!/usr/bin/env python3
"""
SecureNotes - challenge generator (Mobile Forensics, Hard)

Builds dist/securenotes_challenge.zip containing:
  SecureNotes.apk                     the app to reverse (prebuilt, signed)
  extraction/                         a logical pull of the device
    data/data/com.northwind.securenotes/files/vault.bin   AES vault (flag inside)
    data/system/users/0/settings_ssaid.xml                holds every app's ANDROID_ID
    ... realistic noise ...

The vault key (recovered by reversing the APK) is:
    key = SHA-256( ANDROID_ID + "nw_securenotes_v3" )     # AES-256
    vault.bin = IV(16) || AES/CBC/PKCS5(notes)
ANDROID_ID lives in settings_ssaid.xml, under the app's own package row (not
the decoy rows for other apps).

Requirements: pip install pycryptodome
Usage:        python3 generate.py     (SecureNotes.apk must exist in src/prebuilt/)
"""
import hashlib
import shutil
import zipfile
from pathlib import Path

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

FLAG = "flag{r3v3rs3_th3_k3y_fr0m_4ndr01d_1d}"
ANDROID_ID = "c1f93a0b7d4e2856"           # the suspect device's SSAID (16 hex)
SALT = "nw_securenotes_v3"                 # hardcoded in the APK
IV = bytes.fromhex("9f2c4a7e10b85d36c0e1a2f30418d7bb")  # fixed for reproducible builds

HERE = Path(__file__).resolve().parent
APK = HERE / "prebuilt" / "SecureNotes.apk"
OUT = HERE.parent / "dist" / "securenotes_challenge.zip"
STAMP = (2026, 11, 4, 20, 9, 0)

NOTES = (
    "=== SecureNotes vault ===\n"
    "[Wifi] office-guest / Welcome2Northwind\n"
    "[Bank OTP pin] 4471\n"
    "[Vault recovery] " + FLAG + "\n"
    "[Reminder] rotate the signing key before the v3.2 release\n"
    "[Personal] mum's birthday 14 Feb\n"
)


def vault_bin() -> bytes:
    key = hashlib.sha256((ANDROID_ID + SALT).encode()).digest()
    ct = AES.new(key, AES.MODE_CBC, IV).encrypt(pad(NOTES.encode(), 16))
    return IV + ct


def ssaid_xml() -> bytes:
    # settings_ssaid.xml maps each app (by its uid 'name') to that app's ANDROID_ID.
    rows = [
        ("1000", "系统", "aa11bb22cc33dd44", "android"),
        ("10087", "com.android.chrome", "4d2e7f09a1c6b385", "com.android.chrome"),
        ("10102", "com.whatsapp", "e6b0319c7a2d4f81", "com.whatsapp"),
        ("10144", "com.northwind.securenotes", ANDROID_ID, "com.northwind.securenotes"),
        ("10058", "com.google.android.gm", "77c1aa9340ef2b6d", "com.google.android.gm"),
    ]
    out = ["<?xml version='1.0' encoding='utf-8' standalone='yes' ?>",
           "<settings version=\"1\">",
           "  <setting id=\"1\" name=\"Key\" value=\"\" package=\"android\" defaultValue=\"\" />"]
    for i, (name, _disp, val, pkg) in enumerate(rows, start=2):
        out.append(f"  <setting id=\"{i}\" name=\"{name}\" value=\"{val}\" "
                   f"package=\"{pkg}\" defaultValue=\"{val}\" defaultSysSet=\"false\" />")
    out.append("</settings>")
    return ("\n".join(out) + "\n").encode()


FILES = {
    "extraction/data/data/com.northwind.securenotes/files/vault.bin": vault_bin,
    "extraction/data/data/com.northwind.securenotes/shared_prefs/SecureNotes.xml": lambda: (
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"onboarded\" value=\"true\" />\n"
        "    <long name=\"last_unlock\" value=\"1762283330000\" />\n"
        "    <string name=\"vault_file\">vault.bin</string>\n</map>\n").encode(),
    "extraction/data/system/users/0/settings_ssaid.xml": ssaid_xml,
    "extraction/data/system/packages.list": lambda: (
        "com.android.chrome 10087 0 /data/user/0/com.android.chrome default none\n"
        "com.whatsapp 10102 0 /data/user/0/com.whatsapp default none\n"
        "com.northwind.securenotes 10144 0 /data/user/0/com.northwind.securenotes default none\n"
        "com.google.android.gm 10058 0 /data/user/0/com.google.android.gm default none\n").encode(),
    "extraction/EXTRACTION_INFO.txt": lambda: (
        "Logical extraction - case INS-2026-1109\n"
        "Device: Northwind-issued handset. Android 11.\n"
        "Target app: com.northwind.securenotes (\"SecureNotes\").\n"
        "The APK pulled from the device is included alongside this extraction.\n").encode(),
}


def main():
    if not APK.exists():
        raise SystemExit(f"missing {APK} - run build_apk.sh first")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        ai = zipfile.ZipInfo("SecureNotes.apk", STAMP)
        ai.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(ai, APK.read_bytes())
        for path in sorted(FILES):
            info = zipfile.ZipInfo(path, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, FILES[path]())
    print(f"[+] wrote {OUT}  (ANDROID_ID {ANDROID_ID}, flag {FLAG})")


if __name__ == "__main__":
    main()
