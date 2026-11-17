# Pattern Lock: Writeup (Mobile Forensics, Easy)

**Flag:** `flag{p4tt3rn_l0ck5_4r3_ju5t_sh41_w1th_9_d0ts}`
**Skills:** Android lock-screen artifacts, hash cracking, reading app preferences

## Solution path

1. Unzip `phone_extract.zip`. There are two areas of interest:
   - `data/system/` holds the lock-screen files.
   - `sdcard/Android/data/com.securevault.app/` holds the vault app's data.
2. **Find the lock type.** In `locksettings.db`, `lockscreen.password_type = 65536` means a pattern lock. `device_policies.xml` also shows `length="7"`, a free clue that the pattern has 7 dots.
3. **Crack `gesture.key`.** Android 5 and earlier store the pattern as the unsalted SHA-1 of the dot indices, one byte per dot. The dots are numbered 0–8, left to right and top to bottom.
   - There are only 389,112 valid patterns, so trying them all takes under a second.
   - Tools that do this: `androidpatternlock`, a hashcat mode, or a 20-line script.
   - The result is `[2, 4, 6, 7, 8, 5, 1]`.
4. **Convert the format.** The vault app's `shared_prefs/settings.xml` says `unlock_mode = reuse_device_pattern` and `pattern_format = dots_1_to_9_row_major`. Adding 1 to each dot gives the password `3578962`.
5. **Open the vault.** `vault.zip` is AES-encrypted, so use `7z x vault.zip` and enter `3578962`. `flag.txt` contains the flag.

Reference solver: `python3 solve.py ../dist/phone_extract.zip`
