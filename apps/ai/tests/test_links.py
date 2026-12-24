import httpx
import pytest

from app.links import BrowserError, CloudflareBrowser, Page, UnsafeUrl, get_browser, public_url
from app.main import app
from app.providers import get_provider
from app.schemas import ModelFlag, ModelResult

AUTH = {"Authorization": "Bearer test-token"}
FAKE_BANK = """<title>Maybank2u Login</title><h1>Secure login</h1>
<form><input name="user"><input type="password"><input placeholder="Enter TAC"></form>"""


class FakeBrowser:
    def __init__(self, html=None):
        self.html = html

    async def open(self, url):
        if self.html is None:
            raise BrowserError("down")
        return Page(html=self.html, screenshot="cGljdHVyZQ==")


class FakeEyes:
    name, model = "fake", "fake"

    def __init__(self, flags):
        self.flags = flags

    async def look_at_page(self, png, host, language):
        return ModelResult(flags=self.flags)


def inspect(client, url, html=None, flags=None):
    app.dependency_overrides[get_browser] = lambda: FakeBrowser(html)
    app.dependency_overrides[get_provider] = lambda: FakeEyes(flags) if flags is not None else None
    body = {"request_id": "r", "url": url}
    return client.post("/inspect-link", json=body, headers=AUTH)


def kinds(reply):
    return {f["type"] for f in reply.json()["red_flags"]}


def test_fake_bank_page_is_high(client):
    data = inspect(client, "https://m2u-secure.example.com", FAKE_BANK)
    assert data.json()["risk_level"] == "high"
    assert {"fake_login_page", "asks_secret"} <= kinds(data)
    assert data.json()["screenshot"]


def test_real_bank_page_is_low(client):
    reply = inspect(client, "https://www.maybank2u.com.my/login", FAKE_BANK)
    assert reply.json()["risk_level"] == "low"


def test_a_password_box_is_not_called_a_tac(client):
    html = "<title>Forum</title><input type=password placeholder=Password>"
    assert kinds(inspect(client, "https://forum.example.com", html)) == {"asks_login"}


def test_ordinary_page_is_low(client):
    reply = inspect(client, "https://example.com", "<title>Recipes</title><input name=search>")
    assert reply.json()["red_flags"] == []


def test_text_inside_scripts_is_ignored(client):
    html = "<script>var a='maybank'</script><title>Forum</title><input type=password>"
    assert kinds(inspect(client, "https://forum.example.com", html)) == {"asks_login"}


def test_brand_names_must_be_whole_words(client):
    html = "<title>Watch over HBO</title><input type=password>"
    assert kinds(inspect(client, "https://tv.example.com", html)) == {"asks_login"}


def test_app_download_is_high(client):
    html = '<a href="/kad-jemputan.apk?x=1">Buka kad</a>'
    assert inspect(client, "https://kad.example.com", html).json()["risk_level"] == "high"


def test_still_answers_when_the_page_cannot_open(client):
    data = inspect(client, "http://maybank2u-verify.top").json()
    assert data["looked_inside"] is False
    assert data["risk_level"] == "medium"


def test_model_alone_cannot_reach_high(client):
    flag = ModelFlag(type="credential_request", severity="high", evidence="x", explanation="y")
    reply = inspect(client, "https://example.com", "<p>hi</p>", [flag])
    assert reply.json()["risk_level"] == "medium"
    assert reply.json()["ai_used"] is True


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/admin",
        "http://127.0.0.1",
        "http://127.1",
        "http://0x7f.0.0.1",
        "http://2130706433",
        "http://[::1]/",
        "http://10.0.0.5",
        "http://169.254.169.254/latest/meta-data",
        "http://db.internal",
        "http://example.com:22",
        "file:///etc/passwd",
        "javascript://example.com/%0aalert(1)",
        "http://",
    ],
)
def test_refuses_addresses_that_are_not_public(client, url):
    with pytest.raises(UnsafeUrl):
        public_url(url)
    assert inspect(client, url, "<p>hi</p>").status_code == 400


async def _open(handler):
    return await CloudflareBrowser("acc", "tok", httpx.MockTransport(handler)).open("https://a.com")


def test_cloudflare_request_and_reply():
    import asyncio

    seen = {}

    def ok(request):
        seen.update(url=str(request.url), auth=request.headers["authorization"])
        return httpx.Response(200, json={"success": True, "result": {"content": "<p>", "screenshot": "aa"}})

    page = asyncio.run(_open(ok))
    assert page.html == "<p>" and page.screenshot == "aa"
    assert seen["url"].endswith("/accounts/acc/browser-run/snapshot")
    assert seen["auth"] == "Bearer tok"
    with pytest.raises(BrowserError):
        asyncio.run(_open(lambda _: httpx.Response(429)))
