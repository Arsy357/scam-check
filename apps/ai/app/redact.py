"""Hide personal data before a message leaves our service.

Every masked character is replaced by exactly one character. Positions in the
masked text therefore match the original, so evidence quoted by the model can
be mapped back to the user's own words.
"""

import re

EMAIL = re.compile(r"[\w.+-]+(?=@[\w-]+\.\w)")
# 9+ digits, allowing spaces and dashes: phone, IC, account and card numbers.
LONG_NUMBER = re.compile(r"\+?\d(?:[ -]?\d){8,}")
# A standalone six-digit number is very likely a live TAC or OTP.
SIX_DIGITS = re.compile(r"(?<![\d.,])\d{6}(?![\d.,]\d|\d)")


def _mask_digits(match: re.Match[str]) -> str:
    return re.sub(r"\d", "X", match.group())


def redact(text: str) -> str:
    text = EMAIL.sub(lambda m: "x" * len(m.group()), text)
    text = LONG_NUMBER.sub(_mask_digits, text)
    return SIX_DIGITS.sub(_mask_digits, text)
