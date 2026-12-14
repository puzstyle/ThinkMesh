package com.example.thinkmesh

import io.flutter.embedding.android.FlutterActivity
import android.app.Activity
import android.content.Intent
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : FlutterActivity() {
    private var pending: MethodChannel.Result? = null
    private val alias = "thinkmesh.workspace"
    private val prefs by lazy { getSharedPreferences(alias, MODE_PRIVATE) }

    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(alias, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance("AES", "AndroidKeyStore")
        generator.init(KeyGenParameterSpec.Builder(alias,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
        return generator.generateKey()
    }

    private fun credential(action: String, origin: String, value: String?): String? {
        if (action == "clear") {
            check(prefs.edit().remove(origin).commit())
            return null
        }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        if (action == "save") {
            cipher.init(Cipher.ENCRYPT_MODE, key())
            cipher.updateAAD(origin.toByteArray())
            val encrypted = cipher.iv + cipher.doFinal(requireNotNull(value).toByteArray())
            check(prefs.edit().putString(origin, Base64.encodeToString(encrypted, Base64.NO_WRAP)).commit())
            return null
        }
        val data = Base64.decode(prefs.getString(origin, null) ?: return null, Base64.NO_WRAP)
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, data, 0, 12))
        cipher.updateAAD(origin.toByteArray())
        return String(cipher.doFinal(data, 12, data.size - 12), Charsets.UTF_8)
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "thinkmesh/device")
            .setMethodCallHandler { call, result ->
                try {
                    when (call.method) {
                        "vpn" -> {
                            val cm = getSystemService(ConnectivityManager::class.java)
                            val vpn = cm.activeNetwork?.let { cm.getNetworkCapabilities(it) }
                            result.success(vpn?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == true)
                        }
                        "save", "read", "clear" -> result.success(credential(call.method,
                            requireNotNull(call.argument<String>("origin")), call.argument<String>("value")))
                        "pick" -> {
                            check(pending == null)
                            startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                                addCategory(Intent.CATEGORY_OPENABLE)
                                type = "*/*"
                                putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("text/*",
                                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))
                            }, 70)
                            pending = result
                        }
                        else -> result.notImplemented()
                    }
                } catch (_: Exception) {
                    result.error("unavailable", "Device operation unavailable", null)
                }
            }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != 70) return
        val result = pending ?: return
        pending = null
        val uri = data?.data
        if (resultCode != Activity.RESULT_OK || uri == null) {
            result.success(null)
            return
        }
        Thread {
            try {
                require(uri.scheme == "content")
                val bytes = requireNotNull(contentResolver.openInputStream(uri)).use { stream ->
                    val buffer = ByteArray(128001)
                    var count = 0
                    while (count < buffer.size) {
                        val n = stream.read(buffer, count, buffer.size - count)
                        if (n <= 0) break
                        count += n
                    }
                    require(count < buffer.size)
                    buffer.copyOf(count)
                }
                runOnUiThread { result.success(bytes) }
            } catch (_: Exception) {
                runOnUiThread { result.error("attachment", "Cannot read text", null) }
            }
        }.start()
    }
}
