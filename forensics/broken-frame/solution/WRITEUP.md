# Broken Frame: Writeup (Forensics, Easy)

**Flag:** `flag{m4g1c_byt3s_4nd_h1dd3n_tr41l3rs}`
**Skills:** file signatures, PNG chunk structure, finding appended data, AES zip extraction

## Solution path

1. **Identify the file.** `file snapshot.dat` reports a zip with "extra data prepended". Opening the zip needs a password, so the prepended data is the next step.
2. **Look at the header.** `xxd snapshot.dat | head` shows `00 00 00 00 0D 0A 1A 0A`, the tail of a PNG signature. Restore the start to `89 50 4E 47 0D 0A 1A 0A`.
3. **Fix the IHDR chunk.** The image still won't open. `pngcheck` reports an invalid chunk name: bytes 12–15 read `IHDX`. Change them to `IHDR`. The stored CRC now matches, which confirms the fix.
4. **View the image.** It shows a plain sheet of paper with one line written on it: `Kestr3l-0942`.
5. **Extract the trailer.** Everything after the `IEND` chunk is a zip. Use `binwalk -e`, `dd`, or just open `snapshot.dat` with 7-Zip.
   It is AES-encrypted, so plain `unzip` may fail; use `7z x` with the password.
6. `flag.txt` contains the flag.

Reference solver: `python3 solve.py ../dist/snapshot.dat Kestr3l-0942`

## Design notes (for organisers)

- **Not greppable:** neither the flag nor the password appears as text in the file. The flag is AES-256 encrypted, and the password exists only as pixels.
- **Can't skip the repair:** the zip is visible straight away, but the password can only be read by repairing and viewing the image.
- **Brute force doesn't help:** the password isn't in rockyou-style wordlists, and AES zips resist the known-plaintext attacks that break ZipCrypto.
- **Second fix:** the IHDR corruption means "just fix the magic bytes" isn't enough. The untouched CRC lets players confirm their repair.
- **Tickets to expect:** players who use `unzip` (no AES support), and confusion between `l` and `1` in `Kestr3l`. The last character before the dash is a lowercase L.

## Rebuilding

```
docker build -t ctf-broken-frame . && docker run --rm -v "$PWD/dist:/chal/dist" ctf-broken-frame
```
To change the flag or password, edit the constants at the top of `src/generate.py` and rebuild. The build is deterministic.
