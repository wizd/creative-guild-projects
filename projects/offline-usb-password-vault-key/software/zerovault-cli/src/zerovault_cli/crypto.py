"""
ZeroVault USB — Bit-for-Bit Compatible ZeroVault v1 Binary Vault Codec & Crypto.

Produces and verifies `.zvault` binary images identical to `firmware/src/zv_vault.c`:
  - 64-byte header (`ZVAULT01`, version=1, KDF id/params, salt, nonce, ct_len, entry_count)
  - Authenticated Encryption: AES-256-GCM (AAD = 64-byte header)
  - KDFs:
      * 0x01: PBKDF2-HMAC-SHA256 (default 100,000 iterations)
      * 0x02: Argon2id v1.3 RFC 9106 (default t=3, m=64 KiB for RP2040 SRAM, p=1)
"""

from __future__ import annotations

import hashlib
import os
import struct
from dataclasses import dataclass, field

from argon2.low_level import Type as Argon2Type
from argon2.low_level import hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .totp import TOTP_ALGO_SHA1

VAULT_MAGIC = b"ZVAULT01"
VAULT_VERSION = 1
HEADER_SIZE = 64
SALT_SIZE = 16
NONCE_SIZE = 12
TAG_SIZE = 16
PAYLOAD_MAGIC = 0x5A565031  # "ZVP1"

KDF_PBKDF2_SHA256 = 0x01
KDF_ARGON2ID = 0x02

FLAG_AUTO_WIPE = 0x01

MAX_ENTRIES = 128
MAX_LABEL_LEN = 64
MAX_USER_LEN = 128
MAX_PASS_LEN = 128
MAX_TOTP_KEY_LEN = 64
MAX_NOTES_LEN = 256

RP2040_VAULT_PARTITION_SIZE = 128 * 1024  # 128 KiB QSPI Flash slot


@dataclass
class VaultEntry:
    label: str
    username: str
    password: str
    totp_secret: bytes = b""
    totp_digits: int = 6
    totp_period: int = 30
    totp_algo: int = TOTP_ALGO_SHA1
    flags: int = 0
    notes: str = ""


@dataclass
class VaultHeader:
    version: int
    kdf_id: int
    flags: int
    kdf_param1: int
    kdf_param2: int
    kdf_param3: int
    salt: bytes
    nonce: bytes
    ciphertext_len: int
    entry_count: int


@dataclass
class Vault:
    entries: list[VaultEntry] = field(default_factory=list)


def _derive_key(hdr: VaultHeader, pin: bytes) -> bytes:
    if hdr.kdf_id == KDF_PBKDF2_SHA256:
        if hdr.kdf_param1 <= 0:
            raise ValueError("Invalid PBKDF2 iteration count")
        return hashlib.pbkdf2_hmac("sha256", pin, hdr.salt, hdr.kdf_param1, dklen=32)
    if hdr.kdf_id == KDF_ARGON2ID:
        return hash_secret_raw(
            secret=pin,
            salt=hdr.salt,
            time_cost=hdr.kdf_param1,
            memory_cost=hdr.kdf_param2,
            parallelism=hdr.kdf_param3,
            hash_len=32,
            type=Argon2Type.ID,
            version=19,
        )
    raise ValueError(f"Unsupported KDF id: {hdr.kdf_id}")


def _encode_str(text: str, max_len: int, field_name: str) -> bytes:
    raw = text.encode("utf-8")
    if len(raw) > max_len:
        raise ValueError(f"Field '{field_name}' exceeds firmware limit ({len(raw)} > {max_len} bytes)")
    return struct.pack(">H", len(raw)) + raw


def _decode_str(buf: bytes, pos: int, max_len: int) -> tuple[str, int]:
    if pos + 2 > len(buf):
        raise ValueError("Truncated string length in vault payload")
    slen = struct.unpack_from(">H", buf, pos)[0]
    pos += 2
    if slen > max_len or pos + slen > len(buf):
        raise ValueError("Corrupt string field in vault payload")
    return buf[pos : pos + slen].decode("utf-8"), pos + slen


def serialize_payload(vault: Vault) -> bytes:
    if len(vault.entries) > MAX_ENTRIES:
        raise ValueError(f"Too many entries ({len(vault.entries)} > {MAX_ENTRIES})")
    parts = [struct.pack(">II", PAYLOAD_MAGIC, len(vault.entries))]
    for e in vault.entries:
        parts.append(_encode_str(e.label, MAX_LABEL_LEN, "label"))
        parts.append(_encode_str(e.username, MAX_USER_LEN, "username"))
        parts.append(_encode_str(e.password, MAX_PASS_LEN, "password"))
        if len(e.totp_secret) > MAX_TOTP_KEY_LEN:
            raise ValueError("TOTP secret exceeds 64-byte firmware limit")
        parts.append(struct.pack(">H", len(e.totp_secret)) + e.totp_secret)
        parts.append(struct.pack(">BBBB", e.totp_digits, e.totp_period, e.totp_algo, e.flags))
        parts.append(_encode_str(e.notes, MAX_NOTES_LEN, "notes"))
    return b"".join(parts)


def deserialize_payload(data: bytes, expected_count: int) -> Vault:
    if len(data) < 8:
        raise ValueError("Payload too short")
    pmagic, count = struct.unpack_from(">II", data, 0)
    if pmagic != PAYLOAD_MAGIC or count != expected_count or count > MAX_ENTRIES:
        raise ValueError("Payload magic or entry count mismatch")
    pos = 8
    entries: list[VaultEntry] = []
    for _ in range(count):
        label, pos = _decode_str(data, pos, MAX_LABEL_LEN)
        username, pos = _decode_str(data, pos, MAX_USER_LEN)
        password, pos = _decode_str(data, pos, MAX_PASS_LEN)
        if pos + 2 > len(data):
            raise ValueError("Truncated TOTP secret length")
        tlen = struct.unpack_from(">H", data, pos)[0]
        pos += 2
        if tlen > MAX_TOTP_KEY_LEN or pos + tlen + 4 > len(data):
            raise ValueError("Corrupt TOTP section")
        tsecret = data[pos : pos + tlen]
        pos += tlen
        tdigits, tperiod, talgo, flags = struct.unpack_from(">BBBB", data, pos)
        pos += 4
        notes, pos = _decode_str(data, pos, MAX_NOTES_LEN)
        entries.append(
            VaultEntry(
                label=label,
                username=username,
                password=password,
                totp_secret=tsecret,
                totp_digits=tdigits,
                totp_period=tperiod,
                totp_algo=talgo,
                flags=flags,
                notes=notes,
            )
        )
    if pos != len(data):
        raise ValueError("Unexpected trailing bytes in decrypted payload")
    return Vault(entries=entries)


def parse_header(blob: bytes) -> VaultHeader:
    if len(blob) < HEADER_SIZE + TAG_SIZE:
        raise ValueError("Vault image too small")
    magic, version, kdf_id, flags, p1, p2, p3, salt, nonce, ct_len, count, reserved = struct.unpack_from(
        ">8sHBBIII16s12sIII", blob, 0
    )
    if magic != VAULT_MAGIC:
        raise ValueError("Invalid vault magic (expected ZVAULT01)")
    if version != VAULT_VERSION:
        raise ValueError(f"Unsupported vault version: {version}")
    if kdf_id not in (KDF_PBKDF2_SHA256, KDF_ARGON2ID):
        raise ValueError(f"Unsupported KDF id: {kdf_id}")
    if reserved != 0:
        raise ValueError("Non-zero reserved header field")
    if len(blob) < HEADER_SIZE + ct_len + TAG_SIZE:
        raise ValueError("Truncated ciphertext or GCM tag")
    return VaultHeader(
        version=version,
        kdf_id=kdf_id,
        flags=flags,
        kdf_param1=p1,
        kdf_param2=p2,
        kdf_param3=p3,
        salt=salt,
        nonce=nonce,
        ciphertext_len=ct_len,
        entry_count=count,
    )


def seal_vault(
    vault: Vault,
    pin: str | bytes,
    *,
    kdf: str = "argon2id",
    auto_wipe: bool = True,
    pbkdf2_iterations: int = 100_000,
    argon2_time: int = 3,
    argon2_memory_kib: int = 64,
    argon2_parallelism: int = 1,
    salt: bytes | None = None,
    nonce: bytes | None = None,
) -> bytes:
    pin_bytes = pin.encode("utf-8") if isinstance(pin, str) else pin
    if not pin_bytes:
        raise ValueError("Master PIN cannot be empty")

    if kdf == "argon2id":
        kdf_id, p1, p2, p3 = KDF_ARGON2ID, argon2_time, argon2_memory_kib, argon2_parallelism
    elif kdf == "pbkdf2":
        kdf_id, p1, p2, p3 = KDF_PBKDF2_SHA256, pbkdf2_iterations, 0, 0
    else:
        raise ValueError(f"Unknown KDF '{kdf}' (use 'argon2id' or 'pbkdf2')")

    salt_b = os.urandom(SALT_SIZE) if salt is None else salt
    nonce_b = os.urandom(NONCE_SIZE) if nonce is None else nonce
    if len(salt_b) != SALT_SIZE or len(nonce_b) != NONCE_SIZE:
        raise ValueError("Invalid salt or nonce length")

    pt = serialize_payload(vault)
    flags = FLAG_AUTO_WIPE if auto_wipe else 0
    header = struct.pack(
        ">8sHBBIII16s12sIII",
        VAULT_MAGIC,
        VAULT_VERSION,
        kdf_id,
        flags,
        p1,
        p2,
        p3,
        salt_b,
        nonce_b,
        len(pt),
        len(vault.entries),
        0,
    )
    assert len(header) == HEADER_SIZE

    hdr_obj = VaultHeader(
        version=VAULT_VERSION,
        kdf_id=kdf_id,
        flags=flags,
        kdf_param1=p1,
        kdf_param2=p2,
        kdf_param3=p3,
        salt=salt_b,
        nonce=nonce_b,
        ciphertext_len=len(pt),
        entry_count=len(vault.entries),
    )
    key = _derive_key(hdr_obj, pin_bytes)
    ct_plus_tag = AESGCM(key).encrypt(nonce_b, pt, header)
    return header + ct_plus_tag


def open_vault(blob: bytes, pin: str | bytes) -> tuple[VaultHeader, Vault]:
    pin_bytes = pin.encode("utf-8") if isinstance(pin, str) else pin
    if not pin_bytes:
        raise ValueError("Master PIN cannot be empty")
    hdr = parse_header(blob)
    header_raw = blob[:HEADER_SIZE]
    ct_plus_tag = blob[HEADER_SIZE : HEADER_SIZE + hdr.ciphertext_len + TAG_SIZE]
    key = _derive_key(hdr, pin_bytes)
    try:
        pt = AESGCM(key).decrypt(hdr.nonce, ct_plus_tag, header_raw)
    except InvalidTag as exc:
        raise PermissionError("Authentication failed: wrong PIN or tampered vault image") from exc
    return hdr, deserialize_payload(pt, hdr.entry_count)


def build_flash_partition_image(vault_blob: bytes) -> bytes:
    """Pad a `.zvault` image to the 128 KiB RP2040 QSPI flash slot with 0xFF erased bytes."""
    if len(vault_blob) > RP2040_VAULT_PARTITION_SIZE:
        raise ValueError(f"Vault image ({len(vault_blob)} B) exceeds 128 KiB flash slot")
    return vault_blob + (b"\xff" * (RP2040_VAULT_PARTITION_SIZE - len(vault_blob)))
