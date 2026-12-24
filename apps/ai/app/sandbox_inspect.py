"""Runs INSIDE the throwaway sandbox, never on our server.

Uses only Python's standard library. It reads the file's structure and never
unpacks it to disk, opens it with another program, or runs it.
"""

import json
import re
import sys
import zipfile

MAX_ENTRIES = 5_000
MAX_UNPACKED = 1_000_000_000
MAX_RATIO = 200
MAX_MANIFEST = 3_000_000
RISKY = (
    ".apk",
    ".xapk",
    ".exe",
    ".scr",
    ".bat",
    ".cmd",
    ".js",
    ".vbs",
    ".msi",
    ".jar",
    ".lnk",
    ".hta",
    ".ps1",
)
PERMISSIONS = [
    "READ_SMS",
    "RECEIVE_SMS",
    "SEND_SMS",
    "BIND_NOTIFICATION_LISTENER_SERVICE",
    "BIND_ACCESSIBILITY_SERVICE",
    "SYSTEM_ALERT_WINDOW",
    "REQUEST_INSTALL_PACKAGES",
    "READ_CONTACTS",
]


def inspect(path):
    report = {
        "kind": "other",
        "locked": False,
        "bomb": False,
        "risky_names": [],
        "permissions": [],
        "active_content": False,
    }
    with open(path, "rb") as handle:
        head = handle.read(8)
    if head.startswith(b"MZ"):
        report["kind"] = "program"
    elif head.startswith(b"%PDF"):
        report["kind"] = "pdf"
        with open(path, "rb") as handle:
            data = handle.read(20_000_000)
        report["active_content"] = bool(re.search(rb"/(JavaScript|JS|Launch|EmbeddedFile)\b", data))
    elif head.startswith((b"\x89PNG", b"\xff\xd8\xff", b"GIF8")):
        report["kind"] = "image"
    elif head.startswith((b"Rar!", b"7z\xbc\xaf")):
        report["kind"] = "archive"
        report["locked"] = True  # we cannot list these, so treat them as unchecked
    elif zipfile.is_zipfile(path):
        inspect_zip(path, report)
    return report


def inspect_zip(path, report):
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        names = [e.filename for e in entries[:MAX_ENTRIES]]
        unpacked = sum(e.file_size for e in entries)
        packed = sum(e.compress_size for e in entries) or 1
        report["bomb"] = (
            len(entries) > 50_000
            or unpacked > MAX_UNPACKED
            or (unpacked > 50_000_000 and unpacked / packed > MAX_RATIO)
        )
        report["locked"] = any(e.flag_bits & 1 for e in entries)
        if "AndroidManifest.xml" in names:
            report["kind"] = "android_app"
            with archive.open("AndroidManifest.xml") as handle:
                manifest = handle.read(MAX_MANIFEST).replace(b"\x00", b"")
            report["permissions"] = [p for p in PERMISSIONS if p.encode() in manifest]
            return
        report["kind"] = "document" if "[Content_Types].xml" in names else "archive"
        report["active_content"] = any(n.endswith("vbaProject.bin") for n in names)
        escapes = [n for n in names if n.startswith("/") or ".." in n.replace("\\", "/").split("/")]
        risky = [n for n in names if n.lower().endswith(RISKY)]
        report["risky_names"] = [n[:120] for n in (risky + escapes)[:5]]


if __name__ == "__main__":
    try:
        print(json.dumps(inspect(sys.argv[1])))
    except Exception:  # a broken or hostile file must still give a clear answer
        print(json.dumps({"kind": "unreadable"}))
