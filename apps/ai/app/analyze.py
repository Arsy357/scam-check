"""One check, start to finish: rules, then model, then score."""

import logging
import time

from .providers import PROMPT_VERSION, Provider, ProviderError
from .redact import redact
from .rules import RULES_VERSION, find_flags
from .schemas import AnalyzeRequest, AnalyzeResponse, Meta, ModelFlag, RedFlag
from .scoring import level, score

log = logging.getLogger("scam-check")


def merge(original: str, masked: str, flags: list[RedFlag], extra: list[ModelFlag]) -> list[RedFlag]:
    """The model may add a type the rules missed. It can never remove or change a rule's flag."""
    merged = {f.type: f for f in flags}
    for item in extra:
        start = masked.find(item.evidence)
        if item.type in merged or start < 0:  # start < 0: the model invented the quote
            continue
        merged[item.type] = RedFlag(
            type=item.type,
            severity=item.severity,
            evidence=original[start : start + len(item.evidence)],
            explanation=item.explanation,
            source="model",
        )
    return list(merged.values())


async def analyze(request: AnalyzeRequest, provider: Provider | None) -> AnalyzeResponse:
    started = time.perf_counter()
    text = request.input.text
    flags = find_flags(text, request.response_language)

    ai_used = False
    if provider:
        masked = redact(text)
        try:
            result = await provider.find_flags(masked, request.response_language)
            flags = merge(text, masked, flags, result.flags)
            ai_used = True
        except ProviderError as error:
            # Log the reason, never the message itself.
            log.warning("request %s: %s, using rules only", request.request_id, error)

    points = score(flags)
    return AnalyzeResponse(
        request_id=request.request_id,
        risk_score=points,
        risk_level=level(points),
        red_flags=flags,
        meta=Meta(
            provider=provider.name if provider and ai_used else "rules",
            model=provider.model if provider and ai_used else None,
            prompt_version=PROMPT_VERSION,
            rules_version=RULES_VERSION,
            latency_ms=round((time.perf_counter() - started) * 1000),
            ai_used=ai_used,
        ),
    )
