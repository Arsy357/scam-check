package app.verglas.guard

import android.app.NotificationManager
import android.content.Intent
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Runs on a real or virtual phone, where Android's own text matching engine is used. */
@RunWith(AndroidJUnit4::class)
class PhoneTest {
    private val tools = InstrumentationRegistry.getInstrumentation()
    private val context = tools.targetContext
    private val notifications = context.getSystemService(NotificationManager::class.java)

    private fun shell(command: String): String =
        ParcelFileDescriptor.AutoCloseInputStream(tools.uiAutomation.executeShellCommand(command)).bufferedReader().readText()

    @Before
    fun allowEverything() {
        shell("pm grant ${context.packageName} android.permission.POST_NOTIFICATIONS")
        shell("cmd notification allow_listener ${MessageListener.component(context).flattenToString()}")
        notifications.cancelAll()
        SystemClock.sleep(3000)
    }

    @Test
    fun givesTheSameAnswerAsTheServer() {
        for (case in sharedCases) {
            val verdict = Detector.check(case.text)
            assertEquals(case.text, case.score, verdict.score)
            assertEquals(case.text, case.flags, verdict.flags.map { "${it.type}|${it.severity}|${it.evidence}" }.toSet())
        }
    }

    @Test
    fun warnsAboutAScamMessageAndStaysQuietAboutANormalOne() {
        post("normal", "Mak", "Jom_lunch_esok")
        SystemClock.sleep(3000)
        assertEquals(0, notifications.activeNotifications.size)

        post("scam", "+60110000000", "Sila_masukkan_TAC:_http://maybank2u-verify.top".replace("_", " "))
        val warning = waitForWarning()
        assertTrue(warning, warning.contains(context.getString(R.string.warning_high)))
        screenshot("warning")

        context.startActivity(
            Intent(context, MainActivity::class.java)
                .putExtra(MainActivity.SENDER, "+60 11-0000 0000")
                .putExtra(MainActivity.TEXT, context.getString(R.string.practice_message))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
        )
        SystemClock.sleep(4000)
        screenshot("why")
        shell("input keyevent KEYCODE_BACK")
        SystemClock.sleep(1500)
        screenshot("home")
    }

    /** executeShellCommand splits on spaces and ignores quotes, so write a small script instead. */
    private fun post(tag: String, sender: String, text: String) {
        val script = "cmd notification post -S bigtext -t '$sender' $tag '$text'"
        val pipes = tools.uiAutomation.executeShellCommandRw("sh")
        ParcelFileDescriptor.AutoCloseOutputStream(pipes[1]).use { it.write("$script\n".toByteArray()) }
        ParcelFileDescriptor.AutoCloseInputStream(pipes[0]).use { it.readBytes() }
    }

    private fun waitForWarning(): String {
        repeat(20) {
            notifications.activeNotifications.firstOrNull()?.let { return it.notification.extras.toString() }
            SystemClock.sleep(500)
        }
        return "no warning appeared. Listener allowed: ${MessageListener.isAllowed(context)}"
    }

    private fun screenshot(name: String) {
        shell("mkdir -p /sdcard/verglas")
        shell("screencap -p /sdcard/verglas/$name.png")
    }
}
