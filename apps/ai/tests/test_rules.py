import pytest

from app.rules import find_flags
from app.scoring import level, score


def types(text: str) -> set[str]:
    return {f.type for f in find_flags(text, "en")}


def risk(text: str) -> str:
    return level(score(find_flags(text, "en")))


SCAMS = [
    "Akaun anda telah dibekukan. Sila klik http://secure-bnk-verify.top/login dalam 24 jam dan masukkan TAC.",
    "Hi, I accidentally sent my code to you. Can you send me the OTP?",
    "Saya pegawai PDRM. Waran tangkap telah dikeluarkan. Sila transfer RM5000 segera.",
    "Tahniah! Anda telah memenangi RM10,000. Sila bayar yuran proses RM50 dulu.",
    "Kerja part time dari rumah RM300 sehari! WhatsApp saya di 011-23456789",
    "Pelaburan untung 30% seminggu dijamin. Telegram admin sekarang",
    "Maybank: verify your account at https://maybank2u-secure.com/login within 2 hours",
    "Do not ignore this and enter your password to keep your account",
    "Jangan risau, masukkan kata laluan anda di sini",
    "Jemput ke majlis kami. Buka kad: Kad_Kahwin.apk",
    "Buy 5 gift cards and send me the codes now",
]

LEGITIMATE = [
    "RM0.00 Maybank: Your TAC is 482913. Never share your TAC with anyone.",
    "Jangan sesekali kongsi TAC atau kata laluan anda dengan sesiapa.",
    "CIMB will never ask you to share your OTP or password.",
    "Your parcel arrives today between 2pm and 4pm. Track it at https://www.pos.com.my",
    "Transfer of RM50.00 to Ali was successful on 12 Dec.",
    "Jom lunch esok? Aku belanja.",
    "Enter the promo code RAYA20 at checkout for 20% off.",
    "Don't send me the code, keep it private.",
    "Login to https://www.maybank2u.com.my to view your statement.",
    "Sila semak status anda di https://mytax.hasil.gov.my",
]


@pytest.mark.parametrize("text", SCAMS)
def test_scams_are_medium_or_high(text):
    assert risk(text) in {"medium", "high"}


@pytest.mark.parametrize("text", LEGITIMATE)
def test_legitimate_messages_are_low(text):
    assert risk(text) == "low"


@pytest.mark.parametrize(
    "url",
    [
        "https://maybank2u.com.my@evil.example/login",
        "http://192.168.10.5/login",
        "https://rnaybank.xyz",
        "https://bit.ly/abc",
        "https://cimb-verify.com",
    ],
)
def test_bad_links(url):
    assert "suspicious_link" in types(f"Tekan {url} sekarang")


def test_evidence_is_always_quoted_from_the_message():
    for text in SCAMS:
        for flag in find_flags(text, "ms"):
            assert flag.evidence in text
