package app.verglas.guard

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat

/** Takes a message, decides whether to warn, and shows the warning. */
object Guard {
    const val CHANNEL = "warnings"
    private val conversations = Conversations()

    fun receive(context: Context, chatId: String, sender: String, messages: List<String>) {
        val settings = Settings(context)
        if (settings.paused || settings.isTrusted(chatId)) return
        settings.countChecked()
        val warning = conversations.receive(chatId, messages, Conversations.looksUnknown(sender)) ?: return
        warn(context, chatId, sender, warning)
        settings.countWarned()
    }

    /** Shows what a warning looks like, without waiting for a real scam. */
    fun practice(context: Context) {
        val text = context.getString(R.string.practice_message)
        warn(context, "practice", context.getString(R.string.practice_sender), Conversations.Warning(Detector.check(text), text))
    }

    private fun warn(context: Context, chatId: String, sender: String, warning: Conversations.Warning) {
        if (!canWarn(context)) return
        createChannel(context)
        val high = warning.verdict.level == Level.HIGH
        val reason = warning.verdict.flags.first().explanation(context.getString(R.string.language))
        val body = context.getString(R.string.warning_from, sender, reason)
        val id = chatId.hashCode()
        val flags = PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT

        val open = Intent(context, MainActivity::class.java)
            .putExtra(MainActivity.SENDER, sender)
            .putExtra(MainActivity.TEXT, warning.text)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        val trust = Intent(context, TrustReceiver::class.java).putExtra(TrustReceiver.CHAT, chatId)
        val seeWhy = PendingIntent.getActivity(context, id, open, flags)

        val notification = NotificationCompat.Builder(context, CHANNEL)
            .setSmallIcon(R.drawable.ic_warning)
            .setContentTitle(context.getString(if (high) R.string.warning_high else R.string.warning_medium))
            .setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setCategory(NotificationCompat.CATEGORY_STATUS)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setContentIntent(seeWhy)
            .setAutoCancel(true)
            .addAction(0, context.getString(R.string.see_why), seeWhy)
            .addAction(0, context.getString(R.string.trust_chat), PendingIntent.getBroadcast(context, id, trust, flags))
            .build()
        try {
            NotificationManagerCompat.from(context).notify(id, notification)
        } catch (_: SecurityException) {
            // Permission was taken away between the check and now. There is nothing to show.
        }
    }

    fun canWarn(context: Context) =
        (
            Build.VERSION.SDK_INT < 33 ||
                ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        ) && NotificationManagerCompat.from(context).areNotificationsEnabled()

    private fun createChannel(context: Context) {
        val channel = NotificationChannel(CHANNEL, context.getString(R.string.channel_name), NotificationManager.IMPORTANCE_HIGH)
        channel.description = context.getString(R.string.channel_description)
        context.getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
    }
}

/** "I trust this chat" on a warning. */
class TrustReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val chatId = intent.getStringExtra(CHAT) ?: return
        if (chatId != "practice") Settings(context).trust(chatId)
        NotificationManagerCompat.from(context).cancel(chatId.hashCode())
    }

    companion object {
        const val CHAT = "chat"
    }
}
