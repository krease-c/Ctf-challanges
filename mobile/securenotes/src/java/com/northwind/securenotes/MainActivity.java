package com.northwind.securenotes;

import android.app.Activity;
import android.os.Bundle;
import android.provider.Settings;
import android.widget.TextView;

import java.io.File;
import java.io.FileInputStream;

/**
 * Loads the encrypted notes vault from the app's private files dir and
 * decrypts it using a key tied to this device's ANDROID_ID.
 */
public class MainActivity extends Activity {

    private static final String VAULT_FILE = "vault.bin";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        TextView tv = new TextView(this);
        setContentView(tv);

        try {
            String androidId = Settings.Secure.getString(
                    getContentResolver(), Settings.Secure.ANDROID_ID);

            File f = new File(getFilesDir(), VAULT_FILE);
            byte[] vault = new byte[(int) f.length()];
            FileInputStream in = new FileInputStream(f);
            in.read(vault);
            in.close();

            byte[] plain = CryptoManager.decrypt(vault, androidId);
            tv.setText(new String(plain, "UTF-8"));
        } catch (Exception e) {
            tv.setText("Vault locked: " + e.getMessage());
        }
    }
}
