"""RFC 4648 Base32, RFC 6238 TOTP (SHA-1/256/512), and otpauth:// URI parser."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import struct
import time
from dataclasses import dataclass
from urllib.parse import parse_qs, unquote, urlparse

TOTP_ALGO_SHA1 = 0
TOTP_ALGO_SHA256 = 1
TOTP_ALGO_SHA512 = 2

_ALGO_MAP = {
    "SHA1": TOTP_ALGO_SHA1,
    "SHA-1": TOTP_ALGO_SHA1,
    "SHA256": TOTP_ALGO_SHA256,
    "SHA-256": TOTP_ALGO_SHA256,
    "SHA512": TOTP_ALGO_SHA512,
    "SHA-512": TOTP_ALGO_SHA512,
}

_HASHLIB_MAP = {
    TOTP_ALGO_SHA1: hashlib.sha1,
    TOTP_ALGO_SHA256: hashlib.sha256,
    TOTP_ALGO_SHA512: hashlib.sha512,
}


@dataclass(frozen=True)
class TotpConfig:
    secret_raw: bytes
    digits: int = 6
    period: int = 30
    algo: int = TOTP_ALGO_SHA1


def decode_base32(secret: str) -> bytes:
    """Decode RFC 4648 Base32 string (case-insensitive, ignores spaces/hyphens/padding)."""
    cleaned = re.sub(r"[\s\-=]+", "", secret).upper()
    if not cleaned:
        raise ValueError("Empty Base32 TOTP secret")
    pad = (-len(cleaned)) % 8
    try:
        return base64.b32decode(cleaned + ("=" * pad), casefold=True)
    except Exception as exc:
        raise ValueError(f"Invalid Base32 TOTP secret: {exc}") from exc


def encode_base32(raw: bytes) -> str:
    return base64.b32encode(raw).decode("ascii").rstrip("=")


def parse_totp_field(value: str) -> TotpConfig | None:
    """Parse either an otpauth://totp/... URI or a raw Base32 secret string."""
    val = (value or "").strip()
    if not val:
        return None

    if val.lower().startswith("otpauth://"):
        parsed = urlparse(val)
        if parsed.netloc.lower() != "totp":
            raise ValueError(f"Unsupported otpauth type '{parsed.netloc}' (only totp supported)")
        qs = parse_qs(parsed.query)
        secret_list = qs.get("secret")
        if not secret_list or not secret_list[0].strip():
            raise ValueError("otpauth://totp URI missing 'secret' parameter")
        secret_raw = decode_base32(unquote(secret_list[0]))
        digits = int(qs.get("digits", ["6"])[0])
        if digits not in (6, 8):
            raise ValueError(f"Unsupported TOTP digits={digits} (must be 6 or 8)")
        period = int(qs.get("period", ["30"])[0])
        if period <= 0 or period > 255:
            raise ValueError(f"Invalid TOTP period={period}")
        algo_str = qs.get("algorithm", ["SHA1"])[0].upper()
        if algo_str not in _ALGO_MAP:
            raise ValueError(f"Unsupported TOTP algorithm '{algo_str}'")
        return TotpConfig(secret_raw=secret_raw, digits=digits, period=period, algo=_ALGO_MAP[algo_str])

    return TotpConfig(secret_raw=decode_base32(val), digits=6, period=30, algo=TOTP_ALGO_SHA1)


def generate_totp(
    secret_raw: bytes,
    unix_time: int | None = None,
    period: int = 30,
    digits: int = 6,
    algo: int = TOTP_ALGO_SHA1,
) -> str:
    """Compute RFC 6238 TOTP code as a zero-padded string."""
    if not secret_raw:
        raise ValueError("Empty TOTP secret")
    if period <= 0:
        raise ValueError("TOTP period must be > 0")
    if digits not in (6, 8):
        raise ValueError("TOTP digits must be 6 or 8")
    if algo not in _HASHLIB_MAP:
        raise ValueError(f"Unsupported TOTP algorithm id: {algo}")

    now = int(time.time()) if unix_time is None else int(unix_time)
    counter = now // period
    msg = struct.pack(">Q", counter)
    digest = hmac.new(secret_raw, msg, _HASHLIB_MAP[algo]).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{code_int % (10 ** digits):0{digits}d}"
