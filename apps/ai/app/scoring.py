"""Turn red flags into a score. Plain code, so the same flags always score the same."""

from .schemas import RedFlag, Severity

WEIGHTS: dict[Severity, int] = {"high": 35, "medium": 20, "low": 10}
MEDIUM_FROM = 30
HIGH_FROM = 60


def score(flags: list[RedFlag]) -> int:
    total = min(100, sum(WEIGHTS[f.severity] for f in flags))
    # Nobody legitimate asks for a TAC or password in a message, so this one
    # flag is enough for High on its own.
    if any(f.type == "credential_request" and f.source == "rule" for f in flags):
        total = max(total, HIGH_FROM)
    return total


def level(points: int) -> Severity:
    if points >= HIGH_FROM:
        return "high"
    return "medium" if points >= MEDIUM_FROM else "low"
