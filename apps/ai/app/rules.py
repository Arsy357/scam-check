"""Red flags that plain code can find.

Rules look for requests ("masukkan TAC"), not mentions, because a real bank SMS
also mentions a TAC when it says "never share your TAC".
"""

import ipaddress
import re
from urllib.parse import urlsplit

from .schemas import FlagType, Language, RedFlag, Severity

RULES_VERSION = "v1"

EXPLANATIONS: dict[str, dict[Language, str]] = {
    "credential_request": {
        "en": "It asks for a code, password or card detail. Banks never ask for these in a message.",
        "ms": "Mesej ini meminta kod, kata laluan atau butiran kad. Bank tidak akan memintanya melalui mesej.",
    },
    "link_lookalike": {
        "en": "The link uses a known name but is not that organisation's website.",
        "ms": "Pautan ini menggunakan nama yang dikenali tetapi bukan laman web rasminya.",
    },
    "link_odd": {
        "en": "The web address is a type scammers often use.",
        "ms": "Alamat web ini jenis yang sering digunakan oleh penipu.",
    },
    "link_short": {
        "en": "A shortened link hides where it really goes.",
        "ms": "Pautan pendek menyembunyikan destinasi sebenar.",
    },
    "link_http": {
        "en": "The link is not secure (no https).",
        "ms": "Pautan ini tidak selamat (tiada https).",
    },
    "urgency": {
        "en": "It rushes you so you act before you think.",
        "ms": "Mesej ini mendesak supaya anda bertindak tanpa berfikir.",
    },
    "impersonation": {
        "en": "The sender claims to be an official. Check by calling the organisation yourself.",
        "ms": "Penghantar mengaku sebagai pegawai. Semak dengan menelefon organisasi itu sendiri.",
    },
    "payment_request": {
        "en": "It asks you to pay or transfer money.",
        "ms": "Mesej ini meminta anda membayar atau memindahkan wang.",
    },
    "too_good_to_be_true": {
        "en": "It promises easy money or a prize.",
        "ms": "Mesej ini menjanjikan wang mudah atau hadiah.",
    },
    "threat": {
        "en": "It uses fear of arrest, legal action or a blocked account.",
        "ms": "Mesej ini menakutkan anda dengan tangkapan, tindakan undang-undang atau akaun disekat.",
    },
    "app_file": {
        "en": "It wants you to open an app file (.apk). Installing it can let scammers read your messages.",
        "ms": "Mesej ini mahu anda membuka fail aplikasi (.apk). Jika dipasang, penipu boleh membaca mesej anda.",
    },
    "off_platform": {
        "en": "It moves the chat to a private number or another app.",
        "ms": "Mesej ini mengalihkan perbualan ke nombor peribadi atau aplikasi lain.",
    },
}

SECRET = (
    r"(?:tac|otp|pin|cvv|password|passcode|kata ?laluan|verification code|kod pengesahan"
    r"|card number|(?:no\.?|nombor) kad|ic number|(?:no\.?|nombor) (?:ic|kad pengenalan))"
)
ASK = (
    r"(?:masukkan|hantar|berikan|beri|bagi|kongsi|isi|sahkan|kemas ?kini|enter|send|share|give"
    r"|provide|key in|type|submit|confirm|verify|update|reply with)"
)
SECRET_WORDS = re.compile(rf"\b{SECRET}\b", re.I)
CREDENTIAL = re.compile(rf"\b{ASK}\b[^.,;!?\n]{{0,40}}?\b{SECRET}\b", re.I)
# "forward me the code": a stolen WhatsApp login, or gift cards. "Enter the promo code" is fine.
SEND_ME_CODE = re.compile(
    r"\b(?:forward|send|give|hantar|bagi|beri|share)(?:\s+\w+)?\s+(?:me|us|saya|kami)\b[^.,;!?\n]{0,20}\b(?:codes?|kod)\b",
    re.I,
)
# "never share", "jangan sesekali kongsi", "will never ask you to give"
NEGATED = re.compile(r"\b(?:never|not|don'?t|won'?t|jangan|tidak|tak|elak(?:kan)?)\b((?:\s+\w+){0,4})\s*$", re.I)
# "do not ignore this and enter your TAC" is still a request.
NOT_REALLY_NEGATED = re.compile(r"\b(?:ignore|delay|wait|worry|abai\w*|tangguh\w*|risau)\b", re.I)

MONEY = r"(?:rm|myr)\s?\d[\d,.]*"

PATTERNS: list[tuple[FlagType, Severity, re.Pattern[str]]] = [
    ("app_file", "high", re.compile(r"\S*\.x?apks?\b", re.I)),
    (
        "threat",
        "high",
        re.compile(r"\b(?:waran tangkap|arrest warrant|warrant (?:of|for) (?:your )?arrest)\b", re.I),
    ),
    (
        "threat",
        "medium",
        re.compile(
            r"\b(?:(?:akaun|account|kad|card)\b[^.\n]{0,30}\b(?:dibekukan|digantung|disekat"
            r"|suspended|frozen|blocked|deactivated)|tindakan undang-undang|legal action"
            r"|senarai hitam|disenarai hitam|blacklisted)\b",
            re.I,
        ),
    ),
    (
        "urgency",
        "medium",
        re.compile(
            r"\b(?:(?:dalam(?: masa| tempoh)?|within)\s+\d+\s*(?:jam|minit|hours?|hrs?|minutes?|mins?)"
            r"|segera|immediately|urgent|hari ini juga|final notice|notis terakhir"
            r"|(?:last|final) (?:chance|warning)|peluang terakhir|amaran terakhir)\b",
            re.I,
        ),
    ),
    (
        "impersonation",
        "medium",
        re.compile(
            r"\b(?:pegawai|officer|inspektor|inspector|sarjan|sergeant)\b[^.\n]{0,25}"
            r"\b(?:pdrm|bnm|lhdn|sprm|macc|polis|police|mahkamah|court|bank|kastam|customs)\b",
            re.I,
        ),
    ),
    (
        "payment_request",
        "medium",
        re.compile(
            r"\b(?:sila|please|pls|perlu|kena|need to|must|have to|tolong|just)\b[^.\n]{0,20}"
            rf"\b(?:transfer|bank ?in|bayar|pay|deposit)\b[^.\n]{{0,25}}?{MONEY}"
            rf"|\b(?:transfer|bank ?in|bayar|pay)\s+{MONEY}[^.\n]{{0,25}}?\b(?:dulu|dahulu|first)\b"
            r"|\b(?:yuran (?:proses|pemprosesan)|processing fee|release fee)\b",
            re.I,
        ),
    ),
    (
        "too_good_to_be_true",
        "high",
        re.compile(
            r"\b(?:untung|pulangan|profit|returns?)\b[^.\n]{0,20}\d+\s?%[^.\n]{0,20}"
            r"\b(?:sehari|seminggu|daily|weekly|a day|a week|per day|per week|dijamin|guaranteed)\b"
            r"|\b(?:dijamin untung|untung dijamin|guaranteed (?:profit|returns?))\b"
            r"|\b(?:tahniah|congrat\w*)\b[^.\n]{0,40}\b(?:menang|memenangi|terpilih|won|selected|winner)\b"
            rf"|\b(?:part[- ]?time|kerja|job)\b[^.\n]{{0,40}}{MONEY}"
            r"[^.\n]{0,25}\b(?:sehari|per day|a day|daily)\b",
            re.I,
        ),
    ),
    (
        "off_platform",
        "low",
        re.compile(
            r"\b(?:whats ?app|wasap|telegram)\s+(?:saya|kami|me|us|admin|di|at|ke|to)\b[^.,\n]{0,25}"
            r"|\b(?:wa|t)\.me/\S+",
            re.I,
        ),
    ),
]

URL = re.compile(r"\bhttps?://[^\s<>\"']+|\b(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s<>\"']*)?", re.I)
SHORTENERS = {"bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "s.id", "rb.gy", "shorturl.at", "t.ly"}
ODD_TLDS = {"top", "xyz", "click", "vip", "icu", "cc", "buzz", "cyou", "rest", "sbs", "cfd", "live"}
# Name that appears in a fake address -> the domains it is allowed to appear in.
BRANDS: dict[str, tuple[str, ...]] = {
    "maybank": ("maybank2u.com.my", "maybank.com", "maybank.com.my", "maybank2e.net"),
    "cimb": ("cimb.com", "cimb.com.my", "cimbclicks.com.my"),
    "rhb": ("rhbgroup.com",),
    "touchngo": ("touchngo.com.my",),
    "tngdigital": ("tngdigital.com.my",),
    "lhdn": ("hasil.gov.my",),
    "pdrm": ("rmp.gov.my",),
    "poslaju": ("pos.com.my", "poslaju.com.my"),
}


def belongs_to(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def check_link(url: str) -> tuple[Severity, str] | None:
    has_scheme = "://" in url
    try:
        parts = urlsplit(url if has_scheme else "//" + url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return "high", "link_odd"
    if not parts.username and (not host or belongs_to(host, "gov.my") or host in {"wa.me", "t.me"}):
        return None
    if parts.username:  # https://maybank2u.com.my@evil.example opens evil.example
        return "high", "link_lookalike"
    try:
        ipaddress.ip_address(host)
        return "high", "link_odd"
    except ValueError:
        pass
    for brand, official in BRANDS.items():
        if brand in host.replace("-", "") and not any(belongs_to(host, d) for d in official):
            return "high", "link_lookalike"
    if "xn--" in host or host.rsplit(".", 1)[-1] in ODD_TLDS:
        return "high", "link_odd"
    if any(belongs_to(host, s) for s in SHORTENERS):
        return "medium", "link_short"
    if url.lower().startswith("http://"):
        return "medium", "link_http"
    return None


def _credential(text: str) -> str | None:
    for match in [*CREDENTIAL.finditer(text), *SEND_ME_CODE.finditer(text)]:
        clause = re.split(r"[.,;!?\n]", text[: match.start()])[-1]
        negated = NEGATED.search(clause)
        if negated and not NOT_REALLY_NEGATED.search(negated.group(1)):
            continue
        return match.group()
    return None


def find_flags(text: str, language: Language) -> list[RedFlag]:
    """Return at most one flag per type, so repeating a trick does not inflate the score."""
    found: dict[FlagType, RedFlag] = {}

    def add(kind: FlagType, severity: Severity, evidence: str, reason: str) -> None:
        found.setdefault(
            kind,
            RedFlag(
                type=kind,
                severity=severity,
                evidence=evidence.strip(),
                explanation=EXPLANATIONS[reason][language],
                source="rule",
            ),
        )

    if secret := _credential(text):
        add("credential_request", "high", secret, "credential_request")

    links = []
    for match in URL.finditer(text):
        url = match.group().rstrip(".,;:!?)")
        if verdict := check_link(url):
            links.append((verdict[0] != "high", url, verdict))
    if links:
        _, url, (severity, reason) = min(links, key=lambda item: item[0])
        add("suspicious_link", severity, url, reason)

    for kind, severity, pattern in PATTERNS:
        if match := pattern.search(text):
            add(kind, severity, match.group(), kind)
    return list(found.values())
