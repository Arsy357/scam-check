"""Turn red flags into a score. Plain code, so the same flags always score the same."""

from collections.abc import Sequence

from .schemas import Finding, RedFlag, Severity

WEIGHTS: dict[Severity, int] = {"high": 35, "medium": 20, "low": 10}
MEDIUM_FROM = 30
HIGH_FROM = 60

# Some signs are enough on their own, whatever else was found. Only rules can
# trigger a floor, so a model can never push a result to High by itself.
FLOORS: dict[str, int] = {
    "credential_request": HIGH_FROM,  # nobody legitimate asks for a TAC in a message
    "app_file": HIGH_FROM,  # invitations and bills are never apps
    "fake_login_page": 85,
    "app_download": HIGH_FROM,
    "dangerous_file": HIGH_FROM,
    "disguised_file": 85,
    "reads_messages": 85,
    "archive_bomb": HIGH_FROM,
    "known_malware": 95,
    # We could not look inside, so we must not say it looks fine.
    "locked_file": MEDIUM_FROM,
    "unchecked_file": MEDIUM_FROM,
}


def score(flags: Sequence[RedFlag | Finding]) -> int:
    total = min(100, sum(WEIGHTS[f.severity] for f in flags))
    floors = [FLOORS.get(f.type, 0) for f in flags if f.source == "rule"]
    return max([total, *floors])


def level(points: int) -> Severity:
    if points >= HIGH_FROM:
        return "high"
    return "medium" if points >= MEDIUM_FROM else "low"
