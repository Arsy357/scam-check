package app.verglas.guard

/**
 * Remembers the last few messages of each chat, because a scam often shows only after several.
 *
 * Held in memory only: at most 5 messages per chat for 30 minutes. Never written to storage.
 */
class Conversations(private val now: () -> Long = System::currentTimeMillis) {
    private class Chat {
        val messages = ArrayDeque<Pair<Long, String>>()
        var warnedAt = 0L
        var warnedLevel = Level.LOW
    }

    data class Warning(val verdict: Verdict, val text: String)

    private val chats = LinkedHashMap<String, Chat>()

    /**
     * Returns a warning, or null when it is better to stay quiet.
     * Medium only counts from someone not in the contacts, since false alarms make people switch us off.
     */
    @Synchronized
    fun receive(chatId: String, incoming: List<String>, unknownSender: Boolean): Warning? {
        val time = now()
        val chat = chats.getOrPut(chatId) { Chat() }
        chat.messages.removeAll { it.first < time - WINDOW }
        // Apps repeat earlier messages in each notification, so keep only the new ones.
        val fresh = incoming.map { it.trim() }.filter { text -> text.isNotEmpty() && chat.messages.none { it.second == text } }
        if (fresh.isEmpty()) return null
        fresh.forEach { chat.messages.addLast(time to it) }
        while (chat.messages.size > KEEP) chat.messages.removeFirst()
        while (chats.size > MAX_CHATS) chats.remove(chats.keys.first())

        val together = chat.messages.joinToString("\n") { it.second }
        val best = (fresh + together).map { Warning(Detector.check(it), it) }.maxBy { it.verdict.score }
        val level = best.verdict.level

        val worthIt = level == Level.HIGH || (level == Level.MEDIUM && unknownSender)
        val alreadyWarned = chat.warnedAt > time - WINDOW && level <= chat.warnedLevel
        if (!worthIt || alreadyWarned) return null
        chat.warnedAt = time
        chat.warnedLevel = level
        return best
    }

    companion object {
        private const val WINDOW = 30 * 60 * 1000L
        private const val KEEP = 5
        private const val MAX_CHATS = 100

        private val PHONE_NUMBER = Regex("""^[+~]?[\d\s()\-]{7,}$""")

        /** Phones show a number instead of a name when the sender is not in your contacts. */
        fun looksUnknown(sender: String) = PHONE_NUMBER.matches(sender.trim())
    }
}
