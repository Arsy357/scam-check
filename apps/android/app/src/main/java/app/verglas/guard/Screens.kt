package app.verglas.guard

import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp

private val Light = lightColorScheme(
    primary = Color(0xFF171717), onPrimary = Color.White,
    background = Color(0xFFFAFAFA), onBackground = Color(0xFF171717),
    surface = Color(0xFFFAFAFA), onSurface = Color(0xFF171717), onSurfaceVariant = Color(0xFF5C5C5C),
    outline = Color(0xFFC9C9C9), outlineVariant = Color(0xFFE5E5E5),
    errorContainer = Color(0xFFFDECEC), onErrorContainer = Color(0xFFB91C1C),
    tertiaryContainer = Color(0xFFFFF4DC), onTertiaryContainer = Color(0xFF8A4B00),
)
private val Dark = darkColorScheme(
    primary = Color(0xFFEDEDED), onPrimary = Color(0xFF171717),
    background = Color(0xFF101010), onBackground = Color(0xFFEDEDED),
    surface = Color(0xFF101010), onSurface = Color(0xFFEDEDED), onSurfaceVariant = Color(0xFFA8A8A8),
    outline = Color(0xFF4A4A4A), outlineVariant = Color(0xFF2C2C2C),
    errorContainer = Color(0xFF3B1212), onErrorContainer = Color(0xFFFFB4AB),
    tertiaryContainer = Color(0xFF382600), onTertiaryContainer = Color(0xFFFFCF7D),
)

@Composable
fun VerglasTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = if (isSystemInDarkTheme()) Dark else Light) {
        Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background, content = content)
    }
}

data class HomeState(
    val canWarn: Boolean,
    val canRead: Boolean,
    val paused: Boolean,
    val checked: Int,
    val warned: Int,
    val hasTrusted: Boolean,
)

interface HomeActions {
    fun allowWarnings()
    fun allowReading()
    fun setPaused(paused: Boolean)
    fun forgetTrusted()
    fun practice()
}

@Composable
private fun Page(content: @Composable () -> Unit) {
    Column(
        Modifier.fillMaxSize().safeDrawingPadding().verticalScroll(rememberScrollState()).padding(horizontal = 24.dp, vertical = 32.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) { content() }
}

@Composable
private fun Heading(text: String) =
    Text(text, Modifier.semantics { heading() }, style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.SemiBold)

@Composable
private fun Subheading(text: String) = Text(
    text,
    Modifier.padding(top = 8.dp).semantics { heading() },
    style = MaterialTheme.typography.titleMedium,
    fontWeight = FontWeight.SemiBold,
)

@Composable
private fun Muted(text: String) =
    Text(text, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)

private val Wide = Modifier.fillMaxWidth().heightIn(min = 52.dp)
private val Corners = RoundedCornerShape(8.dp)

@Composable
fun HomeScreen(state: HomeState, actions: HomeActions) = Page {
    if (!state.canWarn || !state.canRead) {
        Heading(stringResource(R.string.intro_title))
        Text(stringResource(R.string.intro_body))
        Text(stringResource(R.string.intro_privacy), fontWeight = FontWeight.Medium)
        Text(stringResource(R.string.intro_limits))
        // One question at a time.
        if (!state.canWarn) {
            Button(actions::allowWarnings, Wide, shape = Corners) { Text(stringResource(R.string.allow_notifications)) }
        } else {
            Button(actions::allowReading, Wide, shape = Corners) { Text(stringResource(R.string.allow_access)) }
            Muted(stringResource(R.string.access_help))
        }
        return@Page
    }

    Heading(stringResource(if (state.paused) R.string.paused_title else R.string.on_title))
    Text(stringResource(if (state.paused) R.string.paused_body else R.string.on_body))
    Column(Modifier.padding(vertical = 8.dp)) {
        Count(stringResource(R.string.checked), state.checked)
        HorizontalDivider()
        Count(stringResource(R.string.warned), state.warned)
    }
    if (state.paused) {
        Button({ actions.setPaused(false) }, Wide, shape = Corners) { Text(stringResource(R.string.resume)) }
    } else {
        Button(actions::practice, Wide, shape = Corners) { Text(stringResource(R.string.practice)) }
        OutlinedButton({ actions.setPaused(true) }, Wide, shape = Corners) { Text(stringResource(R.string.pause)) }
    }
    if (state.hasTrusted) TextButton(actions::forgetTrusted) { Text(stringResource(R.string.forget_trusted)) }
    Muted(stringResource(R.string.intro_privacy))
}

@Composable
private fun Count(label: String, value: Int) {
    Row(Modifier.fillMaxWidth().padding(vertical = 14.dp), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label)
        Text(value.toString(), fontWeight = FontWeight.SemiBold)
    }
}

/** Same order as the website: the verdict, what to do, then why. */
@Composable
fun WarningScreen(sender: String, text: String, onCall: () -> Unit, onCheckOnline: (() -> Unit)?, onDone: () -> Unit) = Page {
    val verdict = Detector.check(text)
    val high = verdict.level == Level.HIGH
    val colors = MaterialTheme.colorScheme
    val language = stringResource(R.string.language)

    Column(
        Modifier.fillMaxWidth().background(if (high) colors.errorContainer else colors.tertiaryContainer, Corners).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(
            stringResource(if (high) R.string.high_title else R.string.medium_title),
            Modifier.semantics { heading() },
            color = if (high) colors.onErrorContainer else colors.onTertiaryContainer,
            style = MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.SemiBold,
        )
        Text(stringResource(if (high) R.string.high_body else R.string.medium_body))
    }

    Subheading(stringResource(R.string.what_to_do))
    listOf(R.string.step_link, R.string.step_secret, R.string.step_verify, R.string.step_997).forEachIndexed { i, step ->
        Text("${i + 1}.  ${stringResource(step)}")
    }
    Button(onCall, Wide, shape = Corners) { Text(stringResource(R.string.call_997)) }

    Subheading(stringResource(R.string.why))
    Muted(stringResource(R.string.from, sender))
    Text(marked(text, verdict.flags.map { it.evidence }))
    verdict.flags.forEach { flag ->
        HorizontalDivider()
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text("“${flag.evidence}”", fontWeight = FontWeight.Medium)
            Muted(flag.explanation(language))
        }
    }

    if (onCheckOnline != null) {
        OutlinedButton(onCheckOnline, Wide, shape = Corners) { Text(stringResource(R.string.check_online)) }
        Muted(stringResource(R.string.check_online_note))
    }
    OutlinedButton(onDone, Wide, shape = Corners) { Text(stringResource(R.string.done)) }
}

/** Plain text on purpose, with the suspicious words underlined. Links here can never be tapped. */
private fun marked(text: String, quotes: List<String>) = buildAnnotatedString {
    val hit = BooleanArray(text.length)
    for (quote in quotes) {
        val start = text.indexOf(quote)
        if (start >= 0) for (i in start until start + quote.length) hit[i] = true
    }
    text.forEachIndexed { i, char ->
        if (hit[i]) withStyle(SpanStyle(fontWeight = FontWeight.SemiBold, textDecoration = TextDecoration.Underline)) { append(char) } else append(char)
    }
}
