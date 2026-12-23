"""Pembacaan tautan dan ID Google Drive dari form pengguna."""

import re
from urllib.parse import parse_qs, urlparse

_ID = re.compile(r"^[A-Za-z0-9_-]+$")


def drive_id(value: str) -> str:
    value = value.strip()
    if _ID.fullmatch(value):
        return value
    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.hostname != "drive.google.com":
        raise ValueError("Masukkan tautan https://drive.google.com atau ID Drive.")
    parts = [p for p in parsed.path.split("/") if p]
    candidate = None
    if "folders" in parts:
        index = parts.index("folders")
        if index + 1 < len(parts):
            candidate = parts[index + 1]
    elif len(parts) >= 3 and parts[:2] == ["file", "d"]:
        candidate = parts[2]
    elif parsed.path in ("/open", "/uc"):
        candidate = parse_qs(parsed.query).get("id", [None])[0]
    if not candidate or not _ID.fullmatch(candidate):
        raise ValueError("ID tidak ditemukan pada tautan Drive.")
    return candidate
