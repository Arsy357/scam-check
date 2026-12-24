"""Look behind a link without opening it ourselves.

A remote browser loads the page on someone else's machine. We receive a picture
and the page's HTML, which we only read as text. Nothing from the page runs here.
"""

import ipaddress
import os
import re
from html.parser import HTMLParser
from typing import Protocol
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel

from .rules import BRANDS, SECRET_WORDS, belongs_to, check_link
from .rules import EXPLANATIONS as MESSAGE_EXPLANATIONS
from .schemas import Finding, FindingType, Language, Severity

MAX_HTML = 2_000_000
MAX_SCREENSHOT = 3_000_000
# Whole names only, so "over HBO" is not mistaken for RHB.
BRAND_NAMES = {
    brand: re.compile(r"\btouch\s?'?\s?n\s?'?\s?go" if brand == "touchngo" else rf"\b{brand}", re.I) for brand in BRANDS
}
PASSWORD_WORDS = re.compile(r"pass ?(?:word|code)|kata ?laluan", re.I)  # normal on any login page
PRIVATE_SUFFIXES = (".local", ".internal", ".localhost", ".lan", ".home", ".arpa")

EXPLANATIONS: dict[str, dict[Language, str]] = {
    "fake_login_page": {
        "en": "The page uses this name and asks you to log in, but it is not that organisation's website.",
        "ms": "Halaman ini menggunakan nama tersebut dan meminta anda log masuk, tetapi ia bukan laman web rasminya.",
    },
    "asks_secret": {
        "en": "The page asks for a TAC, card number or similar secret.",
        "ms": "Halaman ini meminta TAC, nombor kad atau maklumat rahsia lain.",
    },
    "asks_login": {
        "en": "The page asks for a password. Only log in on sites you opened yourself.",
        "ms": "Halaman ini meminta kata laluan. Log masuk hanya di laman yang anda buka sendiri.",
    },
    "app_download": {
        "en": "The page wants you to install an app from outside the Play Store.",
        "ms": "Halaman ini mahu anda memasang aplikasi dari luar Play Store.",
    },
}


class UnsafeUrl(ValueError):
    """Not a public web address."""


class BrowserError(Exception):
    """The remote browser could not show the page."""


class Page(BaseModel):
    html: str
    screenshot: str | None = None  # base64 PNG


class RemoteBrowser(Protocol):
    async def open(self, url: str) -> Page: ...


def public_url(raw: str) -> str:
    """Accept only ordinary public web addresses."""
    url = raw.strip()
    if "://" not in url:
        url = "http://" + url
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower().rstrip(".")
        port = parts.port
    except ValueError as error:
        raise UnsafeUrl("not a valid address") from error
    if parts.scheme not in {"http", "https"} or port not in {None, 80, 443, 8080, 8443}:
        raise UnsafeUrl("only web addresses are allowed")
    try:
        if not ipaddress.ip_address(host).is_global:
            raise UnsafeUrl("private address")
    except ValueError as error:
        if isinstance(error, UnsafeUrl):
            raise
        last = host.rsplit(".", 1)[-1]
        # The last part must be a real ending, which also refuses 0x7f.1 and 127.1
        if "." not in host or host.endswith(PRIVATE_SUFFIXES) or last[0].isdigit():
            raise UnsafeUrl("private address") from error
    return url


class CloudflareBrowser:
    def __init__(self, account: str, token: str, transport: httpx.AsyncBaseTransport | None = None):
        self._url = f"https://api.cloudflare.com/client/v4/accounts/{account}/browser-run/snapshot"
        self._token = token
        self._transport = transport

    async def open(self, url: str) -> Page:
        body = {
            "url": url,
            "formats": ["content", "screenshot"],
            "viewport": {"width": 412, "height": 915},
            "gotoOptions": {"waitUntil": "networkidle2", "timeout": 20_000},
        }
        try:
            async with httpx.AsyncClient(timeout=40, transport=self._transport) as client:
                reply = await client.post(self._url, json=body, headers={"Authorization": f"Bearer {self._token}"})
                reply.raise_for_status()
                result = reply.json()["result"]
                shot = result.get("screenshot")
                if not isinstance(shot, str) or len(shot) > MAX_SCREENSHOT:
                    shot = None
                return Page(html=str(result["content"])[:MAX_HTML], screenshot=shot)
        except httpx.HTTPStatusError as error:
            raise BrowserError(f"cloudflare returned {error.response.status_code}") from error
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise BrowserError(f"cloudflare failed: {type(error).__name__}") from error


class PageFacts(HTMLParser):
    """Collects the few facts we need. It reads tags as text and runs nothing."""

    def __init__(self, html: str):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.text = ""
        self.fields: list[str] = []
        self.has_password = False
        self.app_links: list[str] = []
        self._skip = 0
        self._in_title = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in {"script", "style"}:
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "input" and a.get("type", "text").lower() != "hidden":
            self.has_password |= a.get("type", "").lower() == "password"
            keys = ("name", "id", "placeholder", "aria-label")
            self.fields.append(" ".join(a.get(k, "") for k in keys).replace("_", " ").replace("-", " "))
        elif tag == "a" and urlsplit_path(a.get("href", "")).endswith((".apk", ".xapk")):
            self.app_links.append(a["href"][:200])

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self._skip = max(0, self._skip - 1)
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title = (self.title + data).strip()[:200]
        elif not self._skip and len(self.text) < 20_000 and data.strip():
            self.text += " " + " ".join(data.split())


def urlsplit_path(href: str) -> str:
    try:
        return urlsplit(href).path.lower()
    except ValueError:
        return ""


def link_findings(url: str, page: Page | None, language: Language) -> tuple[list[Finding], PageFacts | None]:
    found: dict[str, Finding] = {}

    def add(kind: FindingType, severity: Severity, evidence: str, explanation: str) -> None:
        found[kind] = Finding(
            type=kind, severity=severity, evidence=evidence[:200], explanation=explanation, source="rule"
        )

    if verdict := check_link(url):
        severity, reason = verdict
        add("suspicious_link", severity, url, MESSAGE_EXPLANATIONS[reason][language])
    if page is None:
        return list(found.values()), None

    facts = PageFacts(page.html)
    host = (urlsplit(url).hostname or "").lower()
    if any(belongs_to(host, d) for domains in BRANDS.values() for d in domains):
        return list(found.values()), facts  # the real bank is allowed to ask you to log in

    secret = next((f.strip() for f in facts.fields if SECRET_WORDS.search(PASSWORD_WORDS.sub("", f))), None)
    if secret or facts.has_password:
        brand = next((b for b, p in BRAND_NAMES.items() if p.search(f"{facts.title} {facts.text}")), None)
        if brand:
            add("fake_login_page", "high", brand.upper(), EXPLANATIONS["fake_login_page"][language])
    if secret:
        add("asks_secret", "high", secret, EXPLANATIONS["asks_secret"][language])
    elif facts.has_password:
        add("asks_login", "medium", facts.title or host, EXPLANATIONS["asks_login"][language])
    if facts.app_links:
        add("app_download", "high", facts.app_links[0], EXPLANATIONS["app_download"][language])
    return list(found.values()), facts


def get_browser() -> RemoteBrowser | None:
    account, token = os.getenv("CLOUDFLARE_ACCOUNT_ID"), os.getenv("CLOUDFLARE_API_TOKEN")
    return CloudflareBrowser(account, token) if account and token else None
