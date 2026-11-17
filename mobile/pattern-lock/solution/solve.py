#!/usr/bin/env python3
"""Reference solver for Pattern Lock. Usage: python3 solve.py ../dist/phone_extract.zip"""
import hashlib
import io
import sys
import zipfile
from itertools import permutations

import pyzipper

outer = zipfile.ZipFile(sys.argv[1])
target = outer.read("phone_extract/data/system/gesture.key")


def valid(p):
    seen = set()
    for a, b in zip(p, p[1:]):
        seen.add(a)
        ra, ca, rb, cb = a // 3, a % 3, b // 3, b % 3
        if (ra + rb) % 2 == 0 and (ca + cb) % 2 == 0 and ((ra + rb) // 2) * 3 + (ca + cb) // 2 not in seen:
            return False
    return True


tried = 0
for n in range(4, 10):
    for p in permutations(range(9), n):
        if not valid(p):
            continue
        tried += 1
        if hashlib.sha1(bytes(p)).digest() == target:
            pw = "".join(str(d + 1) for d in p)
            print(f"[+] pattern (0-8): {list(p)}  -> dots 1-9: {pw}   ({tried} valid patterns tried)")
            vault = outer.read("phone_extract/sdcard/Android/data/com.securevault.app/files/vault.zip")
            with pyzipper.AESZipFile(io.BytesIO(vault)) as z:
                z.setpassword(pw.encode())
                print(z.read("flag.txt").decode().strip())
            sys.exit()
print("not found")
