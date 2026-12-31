"""KeePass 2.x CSV and Bitwarden CSV offline importers & exporters."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .crypto import (
    MAX_LABEL_LEN,
    MAX_NOTES_LEN,
    MAX_PASS_LEN,
    MAX_USER_LEN,
    Vault,
    VaultEntry,
)
from .totp import encode_base32, parse_totp_field


def _truncate_utf8(s: str, max_bytes: int) -> str:
    raw = s.encode("utf-8")
    if len(raw) <= max_bytes:
        return s
    return raw[:max_bytes].decode("utf-8", errors="ignore")


def detect_csv_format(headers: list[str]) -> str:
    lower = {h.strip().lower() for h in headers}
    if "login_password" in lower or "login_username" in lower:
        return "bitwarden"
    if {"account", "login name", "password"} <= lower or {"title", "username", "password"} <= lower:
        return "keepass"
    raise ValueError(f"Unable to auto-detect CSV format from columns: {headers}")


def import_csv_text(csv_text: str, fmt: str = "auto") -> Vault:
    """Parse KeePass 2.x or Bitwarden CSV text into a ZeroVault Vault object."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("CSV file has no header row")

    resolved = detect_csv_format(list(reader.fieldnames)) if fmt == "auto" else fmt.lower()
    entries: list[VaultEntry] = []

    for row in reader:
        norm = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k is not None}

        if resolved == "bitwarden":
            item_type = norm.get("type", "login").lower()
            if item_type and item_type != "login":
                continue
            label = norm.get("name", "") or norm.get("login_uri", "") or "Untitled"
            username = norm.get("login_username", "")
            password = norm.get("login_password", "")
            totp_raw = norm.get("login_totp", "")
            notes = norm.get("notes", "")
        elif resolved == "keepass":
            label = norm.get("account", "") or norm.get("title", "") or "Untitled"
            username = norm.get("login name", "") or norm.get("username", "")
            password = norm.get("password", "")
            totp_raw = norm.get("totp", "") or norm.get("otp", "")
            notes = norm.get("comments", "") or norm.get("notes", "")
        else:
            raise ValueError(f"Unsupported CSV format '{resolved}' (use auto, keepass, or bitwarden)")

        if not password and not totp_raw:
            continue

        totp_cfg = parse_totp_field(totp_raw) if totp_raw else None
        entries.append(
            VaultEntry(
                label=_truncate_utf8(label, MAX_LABEL_LEN),
                username=_truncate_utf8(username, MAX_USER_LEN),
                password=_truncate_utf8(password, MAX_PASS_LEN),
                totp_secret=totp_cfg.secret_raw if totp_cfg else b"",
                totp_digits=totp_cfg.digits if totp_cfg else 6,
                totp_period=totp_cfg.period if totp_cfg else 30,
                totp_algo=totp_cfg.algo if totp_cfg else 0,
                flags=0,
                notes=_truncate_utf8(notes, MAX_NOTES_LEN),
            )
        )

    return Vault(entries=entries)


def import_csv_file(path: Path, fmt: str = "auto") -> Vault:
    return import_csv_text(path.read_text(encoding="utf-8-sig"), fmt=fmt)


def export_csv_text(vault: Vault, fmt: str = "bitwarden") -> str:
    """Export Vault entries to KeePass 2.x or Bitwarden CSV text."""
    buf = io.StringIO()
    f_low = fmt.lower()
    if f_low == "bitwarden":
        cols = ["folder", "favorite", "type", "name", "notes", "fields", "reprompt", "login_uri", "login_username", "login_password", "login_totp"]
        w = csv.DictWriter(buf, fieldnames=cols)
        w.writeheader()
        for e in vault.entries:
            w.writerow(
                {
                    "folder": "",
                    "favorite": "",
                    "type": "login",
                    "name": e.label,
                    "notes": e.notes,
                    "fields": "",
                    "reprompt": "",
                    "login_uri": "",
                    "login_username": e.username,
                    "login_password": e.password,
                    "login_totp": encode_base32(e.totp_secret) if e.totp_secret else "",
                }
            )
    elif f_low == "keepass":
        cols = ["Title", "Username", "Password", "URL", "Notes", "TOTP"]
        w = csv.DictWriter(buf, fieldnames=cols)
        w.writeheader()
        for e in vault.entries:
            w.writerow(
                {
                    "Title": e.label,
                    "Username": e.username,
                    "Password": e.password,
                    "URL": "",
                    "Notes": e.notes,
                    "TOTP": encode_base32(e.totp_secret) if e.totp_secret else "",
                }
            )
    else:
        raise ValueError(f"Unsupported export format '{fmt}' (use bitwarden or keepass)")
    return buf.getvalue()
