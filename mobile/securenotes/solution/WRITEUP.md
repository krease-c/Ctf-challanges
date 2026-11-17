# SecureNotes: Writeup (Mobile Forensics, Hard)

**Flag:** `flag{r3v3rs3_th3_k3y_fr0m_4ndr01d_1d}`
**Skills:** APK decompilation (jadx), reading Android key-derivation code, locating `ANDROID_ID` in a data extraction, reproducing AES decryption

This challenge combines **static APK reversing** with **forensics**: the decryption scheme is in the app, but the key material is in the data.

## Solution path

1. **Unzip** `securenotes_challenge.zip`. You get `SecureNotes.apk` and an `extraction/` tree.
2. **Decompile the APK** with jadx (`jadx-gui SecureNotes.apk` or `jadx SecureNotes.apk`). Two classes matter:
   - `MainActivity.onCreate` reads `Settings.Secure.ANDROID_ID`, loads `vault.bin` from the app's files dir, and calls `CryptoManager.decrypt(vault, androidId)`.
   - `CryptoManager` holds the scheme:
     ```java
     private static final String SALT = "nw_securenotes_v3";
     // key = SHA-256( ANDROID_ID + SALT )
     // vault.bin = IV(16) || AES/CBC/PKCS5(ciphertext)
     ```
   So the AES-256 key is `SHA-256(ANDROID_ID + "nw_securenotes_v3")`, the first 16 bytes of `vault.bin` are the IV, and the rest is AES/CBC/PKCS5 ciphertext.
3. **Find this device's ANDROID_ID.** Android stores each app's SSAID in `data/system/users/0/settings_ssaid.xml`. There are several rows; the one for **`com.northwind.securenotes`** has `value="c1f93a0b7d4e2856"`. (The other rows are decoys for Chrome, WhatsApp, Gmail.)
4. **Reproduce the decryption** (any language). The key is `SHA-256("c1f93a0b7d4e2856" + "nw_securenotes_v3")`. Split `vault.bin` into IV + ciphertext and AES/CBC decrypt.
5. The notes contain `[Vault recovery] flag{r3v3rs3_th3_k3y_fr0m_4ndr01d_1d}`.

Reference solver (uses only the zip): `python3 solve.py ../dist/securenotes_challenge.zip`

Quick manual version:
```python
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
key = hashlib.sha256(("c1f93a0b7d4e2856"+"nw_securenotes_v3").encode()).digest()
v = open("extraction/data/data/com.northwind.securenotes/files/vault.bin","rb").read()
print(unpad(AES.new(key, AES.MODE_CBC, v[:16]).decrypt(v[16:]),16).decode())
```
