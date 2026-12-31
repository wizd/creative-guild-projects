"""Unit & security tests for ZeroVault v1 binary encryption & authentication."""

from __future__ import annotations

import pytest

from zerovault_cli.crypto import (
    HEADER_SIZE,
    KDF_ARGON2ID,
    KDF_PBKDF2_SHA256,
    RP2040_VAULT_PARTITION_SIZE,
    Vault,
    VaultEntry,
    build_flash_partition_image,
    open_vault,
    parse_header,
    seal_vault,
)


def _sample_vault() -> Vault:
    return Vault(
        entries=[
            VaultEntry(
                label="GitHub",
                username="maker@guild.vcorp.ai",
                password="S3cur3!Vault#2026",
                totp_secret=b"12345678901234567890",
                totp_digits=6,
                totp_period=30,
                totp_algo=0,
                notes="Primary repo account",
            ),
            VaultEntry(
                label="SSH Bastion",
                username="ops",
                password="Tr0ub4dor&3-AirGap",
                notes="Offline server",
            ),
        ]
    )


@pytest.mark.parametrize("kdf_mode,expected_id", [("argon2id", KDF_ARGON2ID), ("pbkdf2", KDF_PBKDF2_SHA256)])
def test_seal_open_roundtrip(kdf_mode: str, expected_id: int) -> None:
    v = _sample_vault()
    blob = seal_vault(v, "849201", kdf=kdf_mode, pbkdf2_iterations=2000, argon2_time=2, argon2_memory_kib=64)
    hdr = parse_header(blob)
    assert hdr.kdf_id == expected_id
    assert hdr.entry_count == 2

    hdr2, opened = open_vault(blob, "849201")
    assert hdr2.kdf_id == expected_id
    assert len(opened.entries) == 2
    assert opened.entries[0].password == "S3cur3!Vault#2026"
    assert opened.entries[0].totp_secret == b"12345678901234567890"
    assert opened.entries[1].label == "SSH Bastion"


def test_wrong_pin_rejected() -> None:
    blob = seal_vault(_sample_vault(), "849201", kdf="argon2id", argon2_time=2, argon2_memory_kib=64)
    with pytest.raises(PermissionError):
        open_vault(blob, "849202")


def test_tamper_aad_ciphertext_and_tag_rejected() -> None:
    blob = bytearray(seal_vault(_sample_vault(), "849201", kdf="pbkdf2", pbkdf2_iterations=1000))

    # Flip AAD header flags bit
    tampered_aad = bytearray(blob)
    tampered_aad[11] ^= 0x01
    with pytest.raises(PermissionError):
        open_vault(bytes(tampered_aad), "849201")

    # Flip ciphertext bit
    tampered_ct = bytearray(blob)
    tampered_ct[HEADER_SIZE + 5] ^= 0x80
    with pytest.raises(PermissionError):
        open_vault(bytes(tampered_ct), "849201")

    # Flip GCM tag bit
    tampered_tag = bytearray(blob)
    tampered_tag[-1] ^= 0x01
    with pytest.raises(PermissionError):
        open_vault(bytes(tampered_tag), "849201")


def test_plaintext_secrets_not_in_ciphertext() -> None:
    v = _sample_vault()
    blob = seal_vault(v, "849201", kdf="argon2id", argon2_time=2, argon2_memory_kib=64)
    assert b"S3cur3!Vault#2026" not in blob
    assert b"Tr0ub4dor&3-AirGap" not in blob
    assert b"12345678901234567890" not in blob
    assert b"GitHub" not in blob


def test_flash_partition_image_padding() -> None:
    blob = seal_vault(_sample_vault(), "849201", kdf="pbkdf2", pbkdf2_iterations=1000)
    padded = build_flash_partition_image(blob)
    assert len(padded) == RP2040_VAULT_PARTITION_SIZE
    assert padded[: len(blob)] == blob
    assert set(padded[len(blob) :]) == {0xFF}
