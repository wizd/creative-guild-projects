"""RFC 6238 official TOTP test vectors & otpauth:// URI parser tests."""

from __future__ import annotations

import pytest

from zerovault_cli.totp import (
    TOTP_ALGO_SHA1,
    TOTP_ALGO_SHA256,
    TOTP_ALGO_SHA512,
    decode_base32,
    generate_totp,
    parse_totp_field,
)

KEY_SHA1 = b"12345678901234567890"
KEY_SHA256 = b"12345678901234567890123456789012"
KEY_SHA512 = b"1234567890123456789012345678901234567890123456789012345678901234"

RFC6238_VECTORS = [
    (59, "94287082", "46119246", "90693936"),
    (1111111109, "07081804", "68084774", "25091201"),
    (1111111111, "14050471", "67062674", "99943326"),
    (1234567890, "89005924", "91819424", "93441116"),
    (2000000000, "69279037", "90698825", "38618901"),
    (20000000000, "65353130", "77737706", "47863826"),
]


@pytest.mark.parametrize("ts,exp_sha1,exp_sha256,exp_sha512", RFC6238_VECTORS)
def test_rfc6238_vectors(ts: int, exp_sha1: str, exp_sha256: str, exp_sha512: str) -> None:
    assert generate_totp(KEY_SHA1, unix_time=ts, period=30, digits=8, algo=TOTP_ALGO_SHA1) == exp_sha1
    assert generate_totp(KEY_SHA256, unix_time=ts, period=30, digits=8, algo=TOTP_ALGO_SHA256) == exp_sha256
    assert generate_totp(KEY_SHA512, unix_time=ts, period=30, digits=8, algo=TOTP_ALGO_SHA512) == exp_sha512


def test_parse_otpauth_uri_and_base32() -> None:
    uri = "otpauth://totp/CreativeGuild:maker@example.com?secret=JBSWY3DPEHPK3PXP&issuer=CreativeGuild&algorithm=SHA256&digits=8&period=30"
    cfg = parse_totp_field(uri)
    assert cfg is not None
    assert cfg.secret_raw == b"Hello!\xde\xad\xbe\xef"
    assert cfg.digits == 8
    assert cfg.period == 30
    assert cfg.algo == TOTP_ALGO_SHA256

    raw_cfg = parse_totp_field("jbsw y3dp-ehpk 3pxp")
    assert raw_cfg is not None
    assert raw_cfg.secret_raw == b"Hello!\xde\xad\xbe\xef"
    assert raw_cfg.digits == 6


def test_invalid_totp_inputs_rejected() -> None:
    with pytest.raises(ValueError):
        decode_base32("NOT!VALID@BASE32")
    with pytest.raises(ValueError):
        parse_totp_field("otpauth://hotp/Test?secret=JBSWY3DPEHPK3PXP")
