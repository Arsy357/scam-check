"""Join the pieces: look, collect findings, score."""

import hashlib
import logging
from urllib.parse import urlsplit

from .files import FileSandbox, SandboxError, VirusTotal, file_findings
from .links import BrowserError, RemoteBrowser, link_findings, public_url
from .providers import Provider, ProviderError
from .schemas import FileMeta, Finding, InspectResponse, LinkRequest
from .scoring import level, score

log = logging.getLogger("verglas")


async def inspect_link(
    request: LinkRequest, browser: RemoteBrowser | None, provider: Provider | None
) -> InspectResponse:
    url = public_url(request.url)
    host = urlsplit(url).hostname or ""
    page = None
    if browser:
        try:
            page = await browser.open(url)
        except BrowserError as error:
            log.warning("request %s: %s", request.request_id, error)

    found, facts = link_findings(url, page, request.response_language)
    ai_used = False
    if provider and page and page.screenshot:
        try:
            seen = await provider.look_at_page(page.screenshot, host, request.response_language)
            types = {f.type for f in found}
            found += [Finding(**f.model_dump(), source="model") for f in seen.flags if f.type not in types]
            ai_used = True
        except ProviderError as error:
            log.warning("request %s: %s", request.request_id, error)

    points = score(found)
    return InspectResponse(
        request_id=request.request_id,
        risk_score=points,
        risk_level=level(points),
        red_flags=found,
        looked_inside=page is not None,
        screenshot=page.screenshot if page else None,
        page_title=facts.title or None if facts else None,
        ai_used=ai_used,
    )


async def inspect_file(
    meta: FileMeta, data: bytes, sandbox: FileSandbox | None, scanner: VirusTotal | None
) -> InspectResponse:
    # Trust our own fingerprint when we have the bytes, and the browser's when we don't.
    sha256 = hashlib.sha256(data).hexdigest() if data else meta.sha256
    scanners = await scanner.scanners_against(sha256) if scanner else 0
    report = None
    if data and sandbox:
        try:
            report = await sandbox.inspect(data)
        except SandboxError as error:
            log.warning("request %s: %s", meta.request_id, error)

    found = file_findings(meta.filename, report, scanners, meta.response_language)
    points = score(found)
    return InspectResponse(
        request_id=meta.request_id,
        risk_score=points,
        risk_level=level(points),
        red_flags=found,
        looked_inside=report is not None,
    )
