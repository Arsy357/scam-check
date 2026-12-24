package app.verglas.guard

import android.Manifest
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.provider.Settings as SystemSettings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.compose.BackHandler
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.net.toUri

class MainActivity : ComponentActivity() {
    private var warning by mutableStateOf<Pair<String, String>?>(null)
    private var refresh by mutableIntStateOf(0)
    private val askToWarn = registerForActivityResult(ActivityResultContracts.RequestPermission()) { refresh++ }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        readWarning(intent)
        setContent {
            VerglasTheme {
                val current = warning
                if (current != null) {
                    BackHandler { warning = null }
                    WarningScreen(
                        sender = current.first,
                        text = current.second,
                        onCall = { open(Intent(Intent.ACTION_DIAL, "tel:997".toUri())) },
                        onCheckOnline = if (BuildConfig.SITE_URL.isEmpty()) null else ({ checkOnline(current.second) }),
                        onDone = { warning = null },
                    )
                } else {
                    HomeScreen(state = homeState(refresh), actions = homeActions)
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        readWarning(intent)
    }

    override fun onResume() {
        super.onResume()
        refresh++ // the person may have just changed a setting
    }

    private fun readWarning(intent: Intent) {
        val text = intent.getStringExtra(TEXT) ?: return
        warning = intent.getStringExtra(SENDER).orEmpty() to text
    }

    private fun homeState(@Suppress("UNUSED_PARAMETER") refresh: Int): HomeState {
        val settings = Settings(this)
        return HomeState(
            canWarn = Guard.canWarn(this),
            canRead = MessageListener.isAllowed(this),
            paused = settings.paused,
            checked = settings.checked,
            warned = settings.warned,
            hasTrusted = settings.hasTrusted,
        )
    }

    private val homeActions = object : HomeActions {
        override fun allowWarnings() {
            if (Build.VERSION.SDK_INT >= 33 && !shouldOpenSettings()) {
                askedToWarn = true
                askToWarn.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else {
                open(Intent(SystemSettings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(SystemSettings.EXTRA_APP_PACKAGE, packageName))
            }
        }

        override fun allowReading() {
            if (Build.VERSION.SDK_INT >= 30) {
                val name = MessageListener.component(this@MainActivity).flattenToString()
                val direct = Intent(SystemSettings.ACTION_NOTIFICATION_LISTENER_DETAIL_SETTINGS)
                    .putExtra(SystemSettings.EXTRA_NOTIFICATION_LISTENER_COMPONENT_NAME, name)
                if (open(direct)) return
            }
            open(Intent(SystemSettings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
        }

        override fun setPaused(paused: Boolean) = change { it.paused = paused }
        override fun forgetTrusted() = change { it.forgetTrusted() }
        override fun practice() = Guard.practice(this@MainActivity)
    }

    // Android stops showing its question after a refusal, so the second tap goes to settings.
    private var askedToWarn = false
    private fun shouldOpenSettings() = askedToWarn && !Guard.canWarn(this)

    private fun change(edit: (Settings) -> Unit) {
        edit(Settings(this))
        refresh++
    }

    /** We cannot go online ourselves. The person pastes the message into the website. */
    private fun checkOnline(text: String) {
        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText("Verglas", text))
        open(Intent(Intent.ACTION_VIEW, BuildConfig.SITE_URL.toUri()))
    }

    private fun open(intent: Intent): Boolean = try {
        startActivity(intent)
        true
    } catch (_: ActivityNotFoundException) {
        false
    }

    companion object {
        const val SENDER = "sender"
        const val TEXT = "text"
    }
}
