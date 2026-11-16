#!/usr/bin/env python3
"""
Broken Frame - challenge generator (Forensics, Easy)

Builds dist/snapshot.dat:
  1. A PNG of a plain sheet of paper with the zip password written on it.
     The password exists ONLY as pixels (never as text in the file).
  2. The PNG signature is wiped and the IHDR chunk type is corrupted
     (CRC left as the original, so it only validates once repaired).
  3. An AES-256 encrypted zip containing flag.txt is appended after IEND.

Requirements: pip install pillow pyzipper
Usage:        python3 generate.py   (run from this folder)
"""
import io
import struct
import zlib
from pathlib import Path

import pyzipper
from PIL import Image, ImageDraw, ImageFont

FLAG = "flag{m4g1c_byt3s_4nd_h1dd3n_tr41l3rs}"
ZIP_PASSWORD = "Kestr3l-0942"  # not in any wordlist; only visible in the image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dist" / "snapshot.dat"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")



def font(name, size):
    try:
        return ImageFont.truetype(str(FONT_DIR / name), size)
    except OSError:
        return ImageFont.load_default()


def build_image() -> bytes:
    # a plain sheet of paper with only the password written on it
    W, H = 800, 1000
    img = Image.new("RGB", (W, H), (250, 250, 247))
    d = ImageDraw.Draw(img)
    f = font("DejaVuSerif-Bold.ttf", 56)
    tw = d.textlength(ZIP_PASSWORD, font=f)
    d.text(((W - tw) / 2, H / 2 - 40), ZIP_PASSWORD, fill=(30, 30, 40), font=f)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def add_text_chunk(png: bytes, key: str, value: str) -> bytes:
    """Insert a tEXt chunk right after IHDR (harmless metadata / flavour)."""
    data = key.encode() + b"\x00" + value.encode()
    chunk = struct.pack(">I", len(data)) + b"tEXt" + data
    chunk += struct.pack(">I", zlib.crc32(b"tEXt" + data) & 0xFFFFFFFF)
    ihdr_end = 8 + 4 + 4 + 13 + 4
    return png[:ihdr_end] + chunk + png[ihdr_end:]


def corrupt(png: bytes) -> bytes:
    b = bytearray(png)
    assert b[:8] == b"\x89PNG\r\n\x1a\n" and b[12:16] == b"IHDR"
    b[0:8] = b"\x00\x00\x00\x00\x0d\x0a\x1a\x0a"  # wipe the first 4 magic bytes
    b[12:16] = b"IHDX"                           # break chunk type, CRC untouched
    return bytes(b)


def build_zip() -> bytes:
    buf = io.BytesIO()
    with pyzipper.AESZipFile(buf, "w", compression=pyzipper.ZIP_DEFLATED,
                             encryption=pyzipper.WZ_AES) as z:
        z.setpassword(ZIP_PASSWORD.encode())
        z.writestr("flag.txt", FLAG + "\n")
    return buf.getvalue()


def main():
    png = build_image()
    png = add_text_chunk(png, "Source", "SCANNER-02")
    png = add_text_chunk(png, "Comment", "scan 0042 - 02:16:51")
    blob = corrupt(png) + build_zip()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(blob)
    print(f"[+] wrote {OUT} ({len(blob)} bytes)")


if __name__ == "__main__":
    main()
