package app.verglas.guard

/** Finds warning signs on the phone itself. The same rules as the server, in the same order. */

data class Flag(val type: String, val severity: String, val evidence: String, val reason: String) {
    fun explanation(language: String): String =
        (if (language == "ms") RulesData.ms else RulesData.en)[reason] ?: reason
}

enum class Level { LOW, MEDIUM, HIGH }

data class Verdict(val score: Int, val flags: List<Flag>) {
    val level = when {
        score >= 60 -> Level.HIGH
        score >= 30 -> Level.MEDIUM
        else -> Level.LOW
    }
}

object Detector {
    private fun regex(pattern: String) = Regex(pattern, RegexOption.IGNORE_CASE)

    private val credential = listOf(regex(RulesData.CREDENTIAL), regex(RulesData.SEND_ME_CODE))
    private val negated = regex(RulesData.NEGATED)
    private val notReallyNegated = regex(RulesData.NOT_REALLY_NEGATED)
    private val url = regex(RulesData.URL)
    private val patterns = RulesData.patterns.map { (type, severity, pattern) -> Triple(type, severity, regex(pattern)) }
    private val clauseEnds = charArrayOf('.', ',', ';', '!', '?', '\n')

    fun check(message: String): Verdict {
        val text = message.take(MAX_LENGTH)
        val found = LinkedHashMap<String, Flag>()
        fun add(type: String, severity: String, evidence: String, reason: String = type) {
            if (type !in found) found[type] = Flag(type, severity, evidence.trim(), reason)
        }

        credentialRequest(text)?.let { add("credential_request", "high", it) }

        val links = url.findAll(text).map { it.value.trimEnd('.', ',', ';', ':', '!', '?', ')') }
        val bad = links.mapNotNull { link -> checkLink(link)?.let { link to it } }.toList()
        (bad.firstOrNull { it.second.first == "high" } ?: bad.firstOrNull())?.let { (link, verdict) ->
            add("suspicious_link", verdict.first, link, verdict.second)
        }

        for ((type, severity, pattern) in patterns) {
            pattern.find(text)?.let { add(type, severity, it.value) }
        }
        return Verdict(score(found.values), found.values.toList())
    }

    private fun score(flags: Collection<Flag>): Int {
        val total = flags.sumOf { RulesData.weights.getValue(it.severity) }.coerceAtMost(100)
        return maxOf(total, flags.maxOfOrNull { RulesData.floors[it.type] ?: 0 } ?: 0)
    }

    /** "Masukkan TAC" counts. "Never share your TAC" does not, because real banks say that too. */
    private fun credentialRequest(text: String): String? {
        for (match in credential.flatMap { it.findAll(text) }) {
            val clause = text.substring(0, match.range.first).let { it.substring(it.lastIndexOfAny(clauseEnds) + 1) }
            val no = negated.find(clause)
            if (no == null || notReallyNegated.containsMatchIn(no.groupValues[1])) return match.value
        }
        return null
    }

    private fun belongsTo(host: String, domain: String) = host == domain || host.endsWith(".$domain")

    /** Judges the address only. Nothing here opens it. */
    private fun checkLink(link: String): Pair<String, String>? {
        val address = link.substringAfter("://", link).takeWhile { it != '/' && it != '?' && it != '#' }
        val user = address.substringBeforeLast('@', "")
        // https://maybank2u.com.my@evil.example opens evil.example
        if (user.substringBefore(':').isNotEmpty()) return "high" to "link_lookalike"

        val hostAndPort = address.substringAfterLast('@').lowercase()
        if (hostAndPort.startsWith("[")) return "high" to "link_odd"
        val host = hostAndPort.substringBefore(':')
        if (host.isEmpty() || belongsTo(host, "gov.my") || host == "wa.me" || host == "t.me") return null
        if (IPV4.matches(host)) return "high" to "link_odd"

        val squashed = host.replace("-", "")
        for ((brand, official) in RulesData.brands) {
            if (brand in squashed && official.none { belongsTo(host, it) }) return "high" to "link_lookalike"
        }
        if ("xn--" in host || host.substringAfterLast('.') in RulesData.oddEndings) return "high" to "link_odd"
        if (RulesData.shorteners.any { belongsTo(host, it) }) return "medium" to "link_short"
        if (link.startsWith("http://", ignoreCase = true)) return "medium" to "link_http"
        return null
    }

    private const val MAX_LENGTH = 4000
    private val IPV4 = Regex("""(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?:\.(?!$)|$)){4}""")
}
