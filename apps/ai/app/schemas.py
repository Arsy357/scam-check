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
    "app_file",
]

# Things found by looking inside a page or a file, on top of the message flags.
FindingType = (
    FlagType
    | Literal[
        "fake_login_page",
        "asks_secret",
        "asks_login",
        "app_download",
        "dangerous_file",
        "disguised_file",
        "reads_messages",
        "hidden_risk",
        "locked_file",
        "archive_bomb",
        "unchecked_file",
        "known_malware",
    ]
)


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


class LinkRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=64)
    url: str = Field(min_length=4, max_length=2000)
    response_language: Language = "en"


class FileMeta(BaseModel):
    """Travels in a header, so the request body is nothing but the untouched file."""

    request_id: str = Field(min_length=1, max_length=64)
    filename: str = Field(min_length=1, max_length=255)
    size: int = Field(ge=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    response_language: Language = "en"


class Finding(BaseModel):
    type: FindingType
    severity: Severity
    evidence: str
    explanation: str
    source: Literal["rule", "model"]


class InspectResponse(BaseModel):
    request_id: str
    risk_score: int
    risk_level: Severity
    red_flags: list[Finding]
    looked_inside: bool
    screenshot: str | None = None
    page_title: str | None = None
    ai_used: bool = False


class ImageText(BaseModel):
    text: str
