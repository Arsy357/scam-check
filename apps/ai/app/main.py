import base64
import binascii
import hmac
import os
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from .analyze import analyze
from .files import MAX_FILE, FileSandbox, VirusTotal, get_sandbox, get_scanner
from .inspect import inspect_file, inspect_link
from .limits import DAY, MINUTE, Limiter
from .links import RemoteBrowser, UnsafeUrl, get_browser
from .providers import Provider, ProviderError, get_provider
from .schemas import AnalyzeRequest, AnalyzeResponse, FileMeta, ImageText, InspectResponse, LinkRequest

VERSION = "0.2.0"
app = FastAPI(title="Verglas AI service", version=VERSION)
limiter = Limiter()

# Per visitor per minute, then for everyone per day. Sized for free plans.
CHECKS_PER_MINUTE = 20
INSPECTIONS_PER_MINUTE = 5
INSPECTIONS_PER_DAY = 100
MODEL_CALLS_PER_DAY = 400

ModelDep = Annotated[Provider | None, Depends(get_provider)]


def problem(status: int, code: str, message: str, retry_after: int | None = None) -> HTTPException:
    return HTTPException(status, {"code": code, "message": message, "retry_after_s": retry_after})


def require_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = os.getenv("AI_SERVICE_TOKEN", "")
    given = authorization.removeprefix("Bearer ")
    # No token configured means nobody gets in, rather than everybody.
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        raise problem(401, "UNAUTHORIZED", "Missing or wrong token")


def limit(name: str, key: str, allowed: int, window: int) -> None:
    if wait := limiter.wait(f"{name}:{key}", allowed, window):
        raise problem(429, "RATE_LIMITED", "Too many checks. Try again soon.", wait)


def limit_checks(x_client_key: Annotated[str, Header(max_length=64)] = "unknown") -> None:
    limit("check", x_client_key, CHECKS_PER_MINUTE, MINUTE)


def limit_inspections(x_client_key: Annotated[str, Header(max_length=64)] = "unknown") -> None:
    limit("inspect", x_client_key, INSPECTIONS_PER_MINUTE, MINUTE)
    limit("inspect-day", "all", INSPECTIONS_PER_DAY, DAY)


def within_model_quota(provider: Provider | None) -> Provider | None:
    """Past the daily quota the rules carry on alone."""
    if provider and limiter.wait("model-day:all", MODEL_CALLS_PER_DAY, DAY):
        return None
    return provider


def read_meta(x_file_meta: Annotated[str, Header(max_length=2000)]) -> FileMeta:
    try:
        return FileMeta.model_validate_json(base64.urlsafe_b64decode(x_file_meta + "=="))
    except (binascii.Error, ValueError, ValidationError) as error:
        raise problem(400, "INVALID_INPUT", "The file details are missing or wrong.") from error


async def read_body(request: Request) -> bytes:
    """Stop reading as soon as the limit is passed, whatever the headers claim."""
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_FILE:
            raise problem(413, "INPUT_TOO_LARGE", "The file is too large.")
    return bytes(data)


@app.exception_handler(RequestValidationError)
async def invalid_input(_: Request, __: RequestValidationError) -> JSONResponse:
    error = {"code": "INVALID_INPUT", "message": "The input is empty, too long or not valid."}
    return JSONResponse({"error": error}, 400)


@app.exception_handler(HTTPException)
async def http_error(_: Request, error: HTTPException) -> JSONResponse:
    return JSONResponse({"error": error.detail}, error.status_code)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": VERSION}


@app.post("/analyze", dependencies=[Depends(require_token), Depends(limit_checks)])
async def post_analyze(body: AnalyzeRequest, provider: ModelDep) -> AnalyzeResponse:
    return await analyze(body, within_model_quota(provider))


@app.post("/inspect-link", dependencies=[Depends(require_token), Depends(limit_inspections)])
async def post_inspect_link(
    body: LinkRequest, provider: ModelDep, browser: Annotated[RemoteBrowser | None, Depends(get_browser)]
) -> InspectResponse:
    try:
        return await inspect_link(body, browser, within_model_quota(provider))
    except UnsafeUrl as error:
        raise problem(400, "INVALID_INPUT", "That isn't a public web address.") from error


@app.post("/inspect-file", dependencies=[Depends(require_token), Depends(limit_inspections)])
async def post_inspect_file(
    request: Request,
    meta: Annotated[FileMeta, Depends(read_meta)],
    sandbox: Annotated[FileSandbox | None, Depends(get_sandbox)],
    scanner: Annotated[VirusTotal | None, Depends(get_scanner)],
) -> InspectResponse:
    return await inspect_file(meta, await read_body(request), sandbox, scanner)


@app.post("/read-image", dependencies=[Depends(require_token), Depends(limit_checks)])
async def post_read_image(request: Request, provider: ModelDep) -> ImageText:
    data = await read_body(request)
    if data.startswith(b"\x89PNG"):
        mime = "image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        raise problem(400, "INVALID_INPUT", "Use a PNG, JPEG or WebP screenshot.")
    provider = within_model_quota(provider)
    if provider is None:
        raise problem(503, "UPSTREAM_UNAVAILABLE", "Screenshots can't be read right now.")
    try:
        text = await provider.read_image(base64.b64encode(data).decode(), mime)
    except ProviderError as error:
        raise problem(503, "UPSTREAM_UNAVAILABLE", "Screenshots can't be read right now.") from error
    if not text:
        raise problem(422, "UNREADABLE_IMAGE", "No message found in the picture.")
    return ImageText(text=text[:4000])
