#!/usr/bin/env python3
"""Reference solver for Broken Frame. Usage: python3 solve.py ../dist/snapshot.dat PASSWORD"""
import io
import sys
import zlib

import pyzipper

data = bytearray(open(sys.argv[1], "rb").read())

# 1. repair signature + IHDR chunk type
data[0:8] = b"\x89PNG\r\n\x1a\n"
data[12:16] = b"IHDR"
crc = int.from_bytes(data[29:33], "big")
assert zlib.crc32(bytes(data[12:29])) & 0xFFFFFFFF == crc, "IHDR CRC mismatch"

# 2. split at IEND
iend = data.find(b"IEND") + 8  # type(4) + crc(4)
open("fixed.png", "wb").write(data[:iend])
print("[+] wrote fixed.png - open it and read the password")

# 3. extract trailer zip
if len(sys.argv) > 2:
    with pyzipper.AESZipFile(io.BytesIO(bytes(data[iend:]))) as z:
        z.setpassword(sys.argv[2].encode())
        print(z.read("flag.txt").decode().strip())
