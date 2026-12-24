"""Check a file that we assume is hostile.

Our server never opens, unpacks or saves it. The bytes go straight to a
throwaway machine with no internet and no secrets. Only a short report comes
back, and even that is checked before we believe it.
"""

import logging
import os
from pathlib import Path
from typing import Literal, Protocol

import httpx
from pydantic import BaseModel, Field, ValidationError

from .schemas import Finding, FindingType, Language, Severity

log = logging.getLogger("verglas")
MAX_FILE = 4_000_000
INSPECTOR = Path(__file__).with_name("sandbox_inspect.py")

PROGRAMS = {"apk", "xapk", "apks", "exe", "scr", "bat", "cmd", "js", "vbs", "msi", "jar", "lnk", "hta", "ps1"}
HARMLESS_LOOKING = {"pdf", "jpg", "jpeg", "png", "gif", "doc", "docx", "xls", "xlsx", "mp4", "txt"}
READS_MESSAGES = {
    "READ_SMS",
    "RECEIVE_SMS",
    "BIND_NOTIFICATION_LISTENER_SERVICE",
    "BIND_ACCESSIBILITY_SERVICE",
}

EXPLANATIONS: dict[str, dict[Language, str]] = {
    "dangerous_file": {
        "en": "This is an app or program, not a document or photo. Invitations, parcels and bills never need one.",
        "ms": "Ini ialah aplikasi atau program, bukan dokumen atau gambar. "
        "Jemputan, bungkusan dan bil tidak memerlukannya.",
    },
    "disguised_file": {
        "en": "The file pretends to be a document or photo, but it is really a program.",
        "ms": "Fail ini menyamar sebagai dokumen atau gambar, tetapi sebenarnya ialah program.",
    },
    "reads_messages": {
        "en": "The app wants to read your messages or control your screen. That is how scammers steal TAC codes.",
        "ms": "Aplikasi ini mahu membaca mesej atau mengawal skrin anda. Begitulah cara penipu mencuri kod TAC.",
    },
    "hidden_risk": {
        "en": "There is something inside that can run on your device.",
        "ms": "Ada sesuatu di dalamnya yang boleh berjalan pada peranti anda.",
    },
    "locked_file": {
        "en": "It is locked or can't be read, so we couldn't check inside. "
        "Scammers use passwords to avoid being scanned.",
        "ms": "Fail ini dikunci atau tidak boleh dibaca, jadi kami tidak dapat menyemak isinya. "
        "Penipu menggunakan kata laluan untuk mengelak imbasan.",
    },
    "archive_bomb": {
        "en": "It is built to unpack into a huge amount of data and crash your device.",
        "ms": "Fail ini direka untuk mengembang menjadi data yang sangat besar dan merosakkan peranti anda.",
    },
    "unchecked_file": {
        "en": "We couldn't look inside this file. Don't open it unless you're sure who sent it and why.",
        "ms": "Kami tidak dapat melihat isi fail ini. "
        "Jangan buka melainkan anda pasti siapa penghantarnya dan sebabnya.",
    },
    "known_malware": {
        "en": "Security scanners already know this file as harmful.",
        "ms": "Pengimbas keselamatan sudah mengenali fail ini sebagai berbahaya.",
    },
}


class SandboxError(Exception):
    """The file could not be inspected."""


class Report(BaseModel):
    """The only thing we accept back. Anything longer or different is refused."""

    kind: Literal["android_app", "program", "pdf", "document", "archive", "image", "other", "unreadable"]
    locked: bool = False
    bomb: bool = False
    active_content: bool = False
    risky_names: list[str] = Field(default=[], max_length=5)
    permissions: list[str] = Field(default=[], max_length=10)


class FileSandbox(Protocol):
    async def inspect(self, data: bytes) -> Report: ...


class E2BSandbox:
    def __init__(self, api_key: str):
        self._api_key = api_key

    async def inspect(self, data: bytes) -> Report:
        from e2b import AsyncSandbox

        machine = None
        try:
            machine = await AsyncSandbox.create(timeout=60, allow_internet_access=False, api_key=self._api_key)
            await machine.files.write("/tmp/inspect.py", INSPECTOR.read_bytes())
            await machine.files.write("/tmp/sample", data)
            result = await machine.commands.run("python3 -I /tmp/inspect.py /tmp/sample", timeout=20)
            return parse_report(result.stdout)
        except SandboxError:
            raise
        except Exception as error:  # the SDK raises many types; all mean "not inspected"
            raise SandboxError(f"e2b failed: {type(error).__name__}") from error
        finally:
            if machine is not None:
                try:
                    await machine.kill()
                except Exception:
                    log.warning("could not stop a sandbox early; it ends by itself within 60 seconds")


def parse_report(output: str) -> Report:
    if len(output) > 5_000:
        raise SandboxError("report too long")
    try:
        return Report.model_validate_json(output, strict=True)
    except ValidationError as error:
        raise SandboxError("report has the wrong shape") from error


class VirusTotal:
    """Looks up a fingerprint. The file itself is never sent."""

    def __init__(self, api_key: str, transport: httpx.AsyncBaseTransport | None = None):
        self._api_key = api_key
        self._transport = transport

    async def scanners_against(self, sha256: str) -> int:
        try:
            async with httpx.AsyncClient(timeout=8, transport=self._transport) as client:
                reply = await client.get(
                    f"https://www.virustotal.com/api/v3/files/{sha256}", headers={"x-apikey": self._api_key}
                )
                if reply.status_code != 200:  # 404 only means nobody has seen it yet
                    return 0
                return int(reply.json()["data"]["attributes"]["last_analysis_stats"]["malicious"])
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return 0


def file_findings(filename: str, report: Report | None, scanners: int, language: Language) -> list[Finding]:
    found: list[Finding] = []

    def add(kind: FindingType, severity: Severity, evidence: str) -> None:
        found.append(
            Finding(
                type=kind,
                severity=severity,
                evidence=evidence[:200],
                explanation=EXPLANATIONS[kind][language],
                source="rule",
            )
        )

    parts = filename.lower().strip().split(".")
    ending = parts[-1] if len(parts) > 1 else ""
    is_program = ending in PROGRAMS or (report is not None and report.kind in {"android_app", "program"})
    # "jemputan.pdf.apk", or a file called photo.jpg that is really an app
    disguised = is_program and (ending in HARMLESS_LOOKING or any(p in HARMLESS_LOOKING for p in parts[1:-1]))

    if scanners >= 3:
        add("known_malware", "high", filename)
    if disguised:
        add("disguised_file", "high", filename)
    elif is_program:
        add("dangerous_file", "high", filename)
    if report is None:
        if not is_program:
            add("unchecked_file", "medium", filename)
        return found
    if wanted := sorted(READS_MESSAGES.intersection(report.permissions)):
        add("reads_messages", "high", ", ".join(wanted))
    if report.bomb:
        add("archive_bomb", "high", filename)
    if report.locked or report.kind == "unreadable":
        add("locked_file", "medium", filename)
    if report.risky_names or report.active_content:
        add("hidden_risk", "high", ", ".join(report.risky_names) or filename)
    return found


def get_sandbox() -> FileSandbox | None:
    key = os.getenv("E2B_API_KEY")
    return E2BSandbox(key) if key else None


def get_scanner() -> VirusTotal | None:
    key = os.getenv("VIRUSTOTAL_API_KEY")
    return VirusTotal(key) if key else None
