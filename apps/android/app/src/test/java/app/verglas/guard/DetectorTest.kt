package app.verglas.guard

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DetectorTest {
    @Test
    fun `gives the same answer as the server`() {
        for (case in sharedCases) {
            val verdict = Detector.check(case.text)
            assertEquals(case.text, case.flags, verdict.flags.map { "${it.type}|${it.severity}|${it.evidence}" }.toSet())
            assertEquals(case.text, case.score, verdict.score)
            assertEquals(case.text, case.level, verdict.level.name.lowercase())
        }
    }

    @Test
    fun `explains itself in both languages`() {
        val flag = Detector.check("Sila masukkan TAC").flags.single()
        assertTrue(flag.explanation("en").contains("Banks never ask"))
        assertTrue(flag.explanation("ms").contains("Bank tidak akan"))
    }
}

class ConversationsTest {
    private var time = 1_000_000_000L
    private val chats = Conversations { time }
    private val scam = "Sila masukkan TAC anda"

    @Test
    fun `warns once per chat`() {
        assertNotNull(chats.receive("a", listOf(scam), unknownSender = false))
        assertNull(chats.receive("a", listOf(scam), unknownSender = false))
        assertNull(chats.receive("a", listOf("Cepat, masukkan TAC sekarang"), unknownSender = false))
        assertNotNull(chats.receive("b", listOf(scam), unknownSender = false))
    }

    @Test
    fun `warns again after half an hour`() {
        chats.receive("a", listOf(scam), unknownSender = false)
        time += 31 * 60 * 1000
        assertNotNull(chats.receive("a", listOf(scam), unknownSender = false))
    }

    @Test
    fun `joins several messages that look harmless alone`() {
        val parts = listOf("Saya pegawai dari bank", "Akaun anda telah digantung", "Sila bayar RM200 segera")
        assertTrue(parts.all { Detector.check(it).level != Level.HIGH })
        val warnings = parts.mapNotNull { chats.receive("a", listOf(it), unknownSender = false) }
        assertEquals(Level.HIGH, warnings.last().verdict.level)
    }

    @Test
    fun `stays quiet about a medium risk from a contact`() {
        val medium = "Tolong transfer RM800 segera ke akaun ini"
        assertEquals(Level.MEDIUM, Detector.check(medium).level)
        assertNull(chats.receive("a", listOf(medium), unknownSender = false))
        assertNotNull(chats.receive("b", listOf(medium), unknownSender = true))
    }

    @Test
    fun `stays quiet about ordinary chats and real bank messages`() {
        sharedCases.filter { it.level == "low" }.forEachIndexed { i, case ->
            assertNull(case.text, chats.receive("chat$i", listOf(case.text), unknownSender = true))
        }
    }

    @Test
    fun `knows a number from a name`() {
        assertTrue(Conversations.looksUnknown("+60 11-2345 6789"))
        assertFalse(Conversations.looksUnknown("Mak"))
        assertFalse(Conversations.looksUnknown("Kelas 3B 2026"))
    }
}
