"""The API contract. The web app validates the same shapes with zod."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Language = Literal["en", "ms"]
Severity = Literal["low", "medium", "high"]
FlagType = Literal[
    "credential_request",
    "suspicious_link",
    "urgency",
    "impersonation",
    "payment_request",
    "too_good_to_be_true",
    "threat",
    "off_platform",
]


class TextInput(BaseModel):
    type: Literal["text"] = "text"
    text: str = Field(min_length=1, max_length=4000)

    @field_validator("text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text is blank")
        return value


class AnalyzeRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=64)
    input: TextInput
    response_language: Language = "en"


class RedFlag(BaseModel):
    type: FlagType
    severity: Severity
    evidence: str
    explanation: str
    source: Literal["rule", "model"]


class ModelFlag(BaseModel):
    """What a model may return. It never gets to set the score."""

    type: FlagType
    severity: Severity
    evidence: str = Field(min_length=1, max_length=300)
    explanation: str = Field(min_length=1, max_length=400)


class ModelResult(BaseModel):
    flags: list[ModelFlag] = Field(max_length=20)


class Meta(BaseModel):
    provider: str
    model: str | None
    prompt_version: str
    rules_version: str
    latency_ms: int
    ai_used: bool


class AnalyzeResponse(BaseModel):
    request_id: str
    risk_score: int
    risk_level: Severity
    red_flags: list[RedFlag]
    meta: Meta
