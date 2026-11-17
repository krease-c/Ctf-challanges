#!/usr/bin/env python3
"""
Reference solver for SecureNotes - uses ONLY dist/securenotes_challenge.zip.
Usage: python3 solve.py ../dist/securenotes_challenge.zip

Mirrors what a player does after reversing the APK with jadx:
  scheme recovered from CryptoManager:
      key   = SHA-256( ANDROID_ID + "nw_securenotes_v3" )
      vault = IV(16) || AES/CBC/PKCS5(plaintext)
  ANDROID_ID for this app's package is read from settings_ssaid.xml.
"""
import hashlib
import re
import sys
import zipfile

from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

SALT = "nw_securenotes_v3"
PKG = "com.northwind.securenotes"
z = zipfile.ZipFile(sys.argv[1])


def read(suffix):
    name = next(n for n in z.namelist() if n.endswith(suffix))
    return z.read(name)


# 1. pull this app's ANDROID_ID out of settings_ssaid.xml (ignore decoy rows)
ssaid = read("settings_ssaid.xml").decode()
m = re.search(r'value="([0-9a-f]+)"[^>]*package="%s"' % re.escape(PKG), ssaid)
android_id = m.group(1)
print(f"[*] ANDROID_ID for {PKG}: {android_id}")

# 2. derive the key exactly as the decompiled CryptoManager does
key = hashlib.sha256((android_id + SALT).encode()).digest()

# 3. decrypt the vault
vault = read("files/vault.bin")
iv, ct = vault[:16], vault[16:]
plain = unpad(AES.new(key, AES.MODE_CBC, iv).decrypt(ct), 16).decode()
print("[*] decrypted vault:\n" + plain)
print([line for line in plain.splitlines() if line.strip().startswith("[Vault recovery]")][0].split("] ", 1)[1])
