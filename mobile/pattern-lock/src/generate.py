#!/usr/bin/env python3
"""
Pattern Lock - challenge generator (Mobile Forensics, Easy)

Builds dist/phone_extract.zip: a partial logical extraction of an Android phone.
  data/system/gesture.key   SHA-1 of the lock pattern (unsalted, as on Android <= 5)
  data/system/locksettings.db, device_policies.xml   realistic lock-screen settings
  sdcard/Android/data/com.securevault.app/files/vault.zip   AES-256 zip with the flag
  sdcard/Android/data/com.securevault.app/shared_prefs/...  explains the vault password

The vault password is the lock pattern written as dots 1-9 (top-left to
bottom-right). gesture.key stores the same pattern as bytes 0-8.

Requirements: pip install pyzipper
Usage:        python3 generate.py
"""
import hashlib
import io
import sqlite3
import tempfile
import zipfile
from pathlib import Path

import pyzipper

FLAG = "flag{p4tt3rn_l0ck5_4r3_ju5t_sh41_w1th_9_d0ts}"
PATTERN = [2, 4, 6, 7, 8, 5, 1]   # 0-8 grid indices; a valid 7-dot Android pattern
VAULT_PASSWORD = "".join(str(d + 1) for d in PATTERN)   # "3578962"

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dist" / "phone_extract.zip"
STAMP = (2026, 11, 3, 21, 14, 0)


def valid_pattern(p):
    """Android rule: you can't jump over an unvisited dot."""
    if len(set(p)) != len(p) or not 4 <= len(p) <= 9:
        return False
    seen = set()
    for a, b in zip(p, p[1:]):
        seen.add(a)
        ra, ca, rb, cb = a // 3, a % 3, b // 3, b % 3
        if (ra + rb) % 2 == 0 and (ca + cb) % 2 == 0:
            mid = ((ra + rb) // 2) * 3 + (ca + cb) // 2
            if mid not in seen:
                return False
    return True


def locksettings_db() -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".db") as f:
        con = sqlite3.connect(f.name)
        con.execute("CREATE TABLE android_metadata (locale TEXT)")
        con.execute("INSERT INTO android_metadata VALUES ('en_US')")
        con.execute("CREATE TABLE locksettings (_id INTEGER PRIMARY KEY AUTOINCREMENT,"
                    " name TEXT, user INTEGER, value TEXT)")
        rows = [
            ("migrated", 0, "true"),
            ("migrated_user_specific", 0, "true"),
            ("lockscreen.password_salt", 0, "-3920386421739120754"),
            ("lockscreen.patterneverchosen", 0, "1"),
            ("lockscreen.password_type", 0, "65536"),         # PASSWORD_QUALITY_SOMETHING
            ("lockscreen.password_type_alternate", 0, "0"),
            ("lock_pattern_autolock", 0, "1"),
            ("lock_pattern_visible_pattern", 0, "1"),
            ("lock_pattern_tactile_feedback_enabled", 0, "1"),
            ("lockscreen.disabled", 0, "0"),
            ("lockscreen.options", 0, "enable_facelock"),
        ]
        con.executemany("INSERT INTO locksettings (name, user, value) VALUES (?,?,?)", rows)
        con.commit()
        con.close()
        return Path(f.name).read_bytes()


def vault_zip() -> bytes:
    buf = io.BytesIO()
    with pyzipper.AESZipFile(buf, "w", compression=pyzipper.ZIP_DEFLATED,
                             encryption=pyzipper.WZ_AES) as z:
        z.setpassword(VAULT_PASSWORD.encode())
        z.writestr("flag.txt", FLAG + "\n")
        z.writestr("contacts_backup.vcf",
                   "BEGIN:VCARD\nVERSION:3.0\nFN:K. Odhiambo\nTEL:+254700000000\nEND:VCARD\n")
    return buf.getvalue()


FILES = {
    "data/system/gesture.key": lambda: hashlib.sha1(bytes(PATTERN)).digest(),
    "data/system/locksettings.db": locksettings_db,
    "data/system/device_policies.xml": lambda: (
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n"
        "<policies setup-complete=\"true\">\n"
        f"<active-password quality=\"65536\" length=\"{len(PATTERN)}\" uppercase=\"0\" lowercase=\"0\" "
        "letters=\"0\" numeric=\"0\" symbols=\"0\" nonletter=\"0\" />\n"
        "</policies>\n").encode(),
    "data/system/packages.list": lambda: (
        "com.android.chrome 10071 0 /data/data/com.android.chrome default 3002,3003\n"
        "com.whatsapp 10102 0 /data/data/com.whatsapp default 3002,3003\n"
        "com.securevault.app 10144 0 /data/data/com.securevault.app default 3003\n"
        "com.google.android.gm 10058 0 /data/data/com.google.android.gm default 3002,3003\n"
    ).encode(),
    "sdcard/Android/data/com.securevault.app/files/vault.zip": vault_zip,
    "sdcard/Android/data/com.securevault.app/shared_prefs/settings.xml": lambda: (
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <boolean name=\"first_run\" value=\"false\" />\n"
        "    <string name=\"vault_file\">files/vault.zip</string>\n"
        "    <string name=\"unlock_mode\">reuse_device_pattern</string>\n"
        "    <string name=\"pattern_format\">dots_1_to_9_row_major</string>\n"
        "    <int name=\"failed_attempts\" value=\"0\" />\n"
        "</map>\n").encode(),
    "sdcard/Download/boarding_pass_NBO_MBA.pdf.txt": lambda:
        b"(placeholder) KQ 0612 NBO -> MBA  03 NOV 2026  SEAT 14C\n",
    "sdcard/Notes/todo.txt": lambda:
        b"- renew passport\n- move backups off the phone\n- change the lock pattern?? everyone saw it\n",
}


def main():
    assert valid_pattern(PATTERN), "pattern is not drawable on Android"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(FILES):
            info = zipfile.ZipInfo("phone_extract/" + path, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, FILES[path]())
    print(f"[+] wrote {OUT}  (pattern {VAULT_PASSWORD}, flag {FLAG})")


if __name__ == "__main__":
    main()
