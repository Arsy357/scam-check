"""All samples are harmless files built here. No real malware is used."""

import base64
import hashlib
import io
import json
import subprocess
import sys
import zipfile

import pytest

from app.files import INSPECTOR, Report, SandboxError, get_sandbox, get_scanner, parse_report
from app.main import app

AUTH = {"Authorization": "Bearer test-token"}


def make_zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def manifest(*permissions: str) -> bytes:
    return "".join(f"android.permission.{p}\0" for p in permissions).encode("utf-16-le")


APK = make_zip({"AndroidManifest.xml": manifest("RECEIVE_SMS", "INTERNET"), "classes.dex": b"x"})


class LocalInspector:
    """Runs the real inspector script the way the sandbox does, on our own harmless samples."""

    async def inspect(self, data: bytes) -> Report:
        import tempfile

        with tempfile.NamedTemporaryFile() as sample:
            sample.write(data)
            sample.flush()
            run = subprocess.run(
                [sys.executable, "-I", str(INSPECTOR), sample.name],
                capture_output=True,
                text=True,
                timeout=20,
            )
        return parse_report(run.stdout)


class BrokenSandbox:
    async def inspect(self, data):
        raise SandboxError("down")


class Scanner:
    async def scanners_against(self, sha256):
        return 40


def check(client, name, data=b"", sandbox=LocalInspector, scanner=None, **meta):
    app.dependency_overrides[get_sandbox] = lambda: sandbox() if sandbox else None
    app.dependency_overrides[get_scanner] = lambda: scanner
    details = {
        "request_id": "r",
        "filename": name,
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        **meta,
    }
    header = base64.urlsafe_b64encode(json.dumps(details).encode()).decode().rstrip("=")
    return client.post("/inspect-file", content=data, headers={**AUTH, "X-File-Meta": header})


def kinds(reply):
    return {f["type"] for f in reply.json()["red_flags"]}


def test_wedding_invitation_apk(client):
    reply = check(client, "Kad Jemputan.pdf.apk", APK)
    assert reply.json()["risk_level"] == "high"
    assert kinds(reply) == {"disguised_file", "reads_messages"}


def test_app_renamed_as_a_photo(client):
    assert "disguised_file" in kinds(check(client, "photo.jpg", APK))


def test_apk_too_big_to_upload_is_still_high(client):
    reply = check(client, "invite.apk", b"", size=30_000_000)
    assert reply.json()["risk_level"] == "high"
    assert reply.json()["looked_inside"] is False


def test_zip_hiding_an_app(client):
    data = make_zip({"readme.txt": b"hi", "kad.apk": b"x"})
    assert kinds(check(client, "gambar.zip", data)) == {"hidden_risk"}


def test_zip_that_escapes_its_folder(client):
    assert kinds(check(client, "a.zip", make_zip({"../../etc/cron.d/x": b"x"}))) == {"hidden_risk"}


def test_zip_bomb(client):
    data = make_zip({"big.txt": b"0" * 60_000_000})
    assert len(data) < 100_000
    assert "archive_bomb" in kinds(check(client, "a.zip", data))


def test_locked_zip_is_never_called_fine(client):
    data = bytearray(make_zip({"a.txt": b"hello"}))
    data[6] |= 1  # mark as encrypted in the file header and in the index
    data[data.index(b"PK\x01\x02") + 8] |= 1
    reply = check(client, "a.zip", bytes(data))
    assert kinds(reply) == {"locked_file"}
    assert reply.json()["risk_level"] == "medium"


@pytest.mark.parametrize("sandbox", [None, BrokenSandbox])
def test_file_we_could_not_check_is_never_called_fine(client, sandbox):
    reply = check(client, "invoice.pdf", b"%PDF-1.7", sandbox=sandbox)
    assert kinds(reply) == {"unchecked_file"}
    assert reply.json()["risk_level"] == "medium"


def test_plain_files_are_low(client):
    assert check(client, "menu.pdf", b"%PDF-1.7 hello").json()["risk_level"] == "low"
    assert check(client, "photos.zip", make_zip({"a.jpg": b"x"})).json()["risk_level"] == "low"


def test_pdf_with_a_script(client):
    assert kinds(check(client, "bill.pdf", b"%PDF-1.7 /OpenAction /JavaScript (x)")) == {"hidden_risk"}


def test_known_malware(client):
    reply = check(client, "menu.pdf", b"%PDF-1.7", scanner=Scanner())
    assert reply.json()["risk_score"] >= 95


def test_rejects_files_over_the_limit(client):
    assert check(client, "a.zip", b"x" * 4_000_001).status_code == 413


@pytest.mark.parametrize(
    "output",
    ["", "not json", '{"kind":"safe"}', '{"kind":"pdf","locked":"no"}', '{"kind":"pdf"}' + " " * 6000],
)
def test_refuses_a_strange_report(output):
    with pytest.raises(SandboxError):
        parse_report(output)


def test_broken_zip_does_not_crash(client):
    assert check(client, "a.zip", b"PK\x03\x04garbage").status_code == 200
