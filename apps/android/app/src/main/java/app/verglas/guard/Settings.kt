package app.verglas.guard

import android.content.Context
import androidx.core.content.edit
import java.security.MessageDigest

/** Everything we keep on the phone: two counters, a switch, and scrambled names of trusted chats. No messages. */
class Settings(context: Context) {
    private val store = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    var paused: Boolean
        get() = store.getBoolean("paused", false)
        set(value) = store.edit { putBoolean("paused", value) }

    val checked get() = store.getInt("checked", 0)
    val warned get() = store.getInt("warned", 0)
    val hasTrusted get() = trusted.isNotEmpty()

    fun countChecked() = store.edit { putInt("checked", checked + 1) }
    fun countWarned() = store.edit { putInt("warned", warned + 1) }

    private val trusted: Set<String> get() = store.getStringSet("trusted", null).orEmpty()

    fun isTrusted(chatId: String) = scramble(chatId) in trusted
    fun trust(chatId: String) = store.edit { putStringSet("trusted", trusted + scramble(chatId)) }
    fun forgetTrusted() = store.edit { remove("trusted") }

    private fun scramble(chatId: String) =
        MessageDigest.getInstance("SHA-256").digest(chatId.toByteArray()).joinToString("") { "%02x".format(it) }
}
