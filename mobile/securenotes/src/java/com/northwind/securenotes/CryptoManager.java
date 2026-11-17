package com.northwind.securenotes;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import javax.crypto.Cipher;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * Encrypts/decrypts the user's notes vault.
 *
 * The AES-256 key is derived from the device's ANDROID_ID so that a vault
 * copied off the device is useless without the originating device's id:
 *
 *     key = SHA-256( ANDROID_ID + SALT )
 *
 * The vault file is  IV(16 bytes) || AES/CBC/PKCS5(ciphertext).
 *
 * (This is the exact scheme players recover from the decompiled app.)
 */
public final class CryptoManager {

    // hardcoded application salt (shipped inside the APK)
    private static final String SALT = "nw_securenotes_v3";

    private static byte[] deriveKey(String androidId) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        return md.digest((androidId + SALT).getBytes(StandardCharsets.UTF_8));
    }

    public static byte[] decrypt(byte[] vault, String androidId) throws Exception {
        byte[] iv = new byte[16];
        System.arraycopy(vault, 0, iv, 0, 16);
        byte[] ct = new byte[vault.length - 16];
        System.arraycopy(vault, 16, ct, 0, ct.length);

        SecretKeySpec key = new SecretKeySpec(deriveKey(androidId), "AES");
        Cipher c = Cipher.getInstance("AES/CBC/PKCS5Padding");
        c.init(Cipher.DECRYPT_MODE, key, new IvParameterSpec(iv));
        return c.doFinal(ct);
    }

    public static byte[] encrypt(byte[] plain, String androidId, byte[] iv) throws Exception {
        SecretKeySpec key = new SecretKeySpec(deriveKey(androidId), "AES");
        Cipher c = Cipher.getInstance("AES/CBC/PKCS5Padding");
        c.init(Cipher.ENCRYPT_MODE, key, new IvParameterSpec(iv));
        byte[] ct = c.doFinal(plain);
        byte[] out = new byte[16 + ct.length];
        System.arraycopy(iv, 0, out, 0, 16);
        System.arraycopy(ct, 0, out, 16, ct.length);
        return out;
    }
}
