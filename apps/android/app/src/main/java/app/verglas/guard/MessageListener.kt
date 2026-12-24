package app.verglas.guard

import android.app.Notification
import android.content.ComponentName
import android.content.Context
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat

/** Android calls this for each new notification, once the person has allowed it. */
class MessageListener : NotificationListenerService() {

    override fun onNotificationPosted(posted: StatusBarNotification) {
        if (posted.packageName !in WATCHED) return
        val notification = posted.notification
        if (notification.flags and (Notification.FLAG_GROUP_SUMMARY or Notification.FLAG_ONGOING_EVENT) != 0) return

        val extras = notification.extras
        val chat = NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(notification)
        // A message with no person is one you sent yourself.
        val received = chat?.messages?.filter { it.person != null }.orEmpty()
        val sender = received.lastOrNull()?.person?.name?.toString()
            ?: extras.getCharSequence(Notification.EXTRA_TITLE)?.toString()
            ?: return
        val texts = if (chat != null) {
            received.takeLast(5).mapNotNull { it.text?.toString() }
        } else {
            val text = extras.getCharSequence(Notification.EXTRA_BIG_TEXT) ?: extras.getCharSequence(Notification.EXTRA_TEXT)
            listOfNotNull(text?.toString())
        }
        if (texts.isEmpty()) return

        val chatName = chat?.conversationTitle?.toString() ?: sender
        Guard.receive(this, "${posted.packageName}|$chatName", sender, texts)
    }

    companion object {
        private val WATCHED = buildSet {
            add("com.whatsapp")
            add("com.whatsapp.w4b")
            add("org.telegram.messenger")
            add("com.google.android.apps.messaging")
            add("com.samsung.android.messaging")
            // Lets the automated test on a virtual phone pretend to be a messaging app.
            if (BuildConfig.DEBUG) add("com.android.shell")
        }

        fun component(context: Context) = ComponentName(context, MessageListener::class.java)

        fun isAllowed(context: Context) =
            context.packageName in NotificationManagerCompat.getEnabledListenerPackages(context)
    }
}
