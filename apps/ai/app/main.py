import hmac
import os
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .analyze import analyze
from .providers import Provider, get_provider
from .schemas import AnalyzeRequest, AnalyzeResponse

VERSION = "0.1.0"
app = FastAPI(title="scam-check AI service", version=VERSION)


def require_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = os.getenv("AI_SERVICE_TOKEN", "")
    given = authorization.removeprefix("Bearer ")
    # No token configured means nobody gets in, rather than everybody.
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(401, "Missing or wrong token")


@app.exception_handler(RequestValidationError)
async def invalid_input(_: Request, __: RequestValidationError) -> JSONResponse:
    error = {"code": "INVALID_INPUT", "message": "The message is empty or too long."}
    return JSONResponse({"error": error}, 400)


@app.exception_handler(HTTPException)
async def http_error(_: Request, error: HTTPException) -> JSONResponse:
    code = "UNAUTHORIZED" if error.status_code == 401 else "ERROR"
    return JSONResponse({"error": {"code": code, "message": error.detail}}, error.status_code)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": VERSION}


@app.post("/analyze", dependencies=[Depends(require_token)])
async def post_analyze(
    body: AnalyzeRequest, provider: Annotated[Provider | None, Depends(get_provider)]
) -> AnalyzeResponse:
    return await analyze(body, provider)
