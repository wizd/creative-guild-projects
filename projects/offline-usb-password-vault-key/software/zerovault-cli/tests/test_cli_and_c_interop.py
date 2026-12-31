"""End-to-end CLI, zero-leakage security, and Python<->C firmware binary interop tests."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

import pytest

from zerovault_cli.cli import main as cli_main

REPO_ROOT = Path(__file__).resolve().parents[3]
C_VERIFIER_BIN = REPO_ROOT / "firmware" / "build" / "zv_verify_vault"

SAMPLE_BITWARDEN_CSV = """folder,favorite,type,name,notes,fields,reprompt,login_uri,login_username,login_password,login_totp
Core,,login,GitHub,Primary key,,,https://github.com,maker@guild.vcorp.ai,SuperSecret!Pass#99,otpauth://totp/GitHub?secret=GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ&digits=6&period=30
Core,,login,AWS-Root,Airgapped,,,https://aws.amazon.com,root@guild.vcorp.ai,AWS_ZeroTrust_2026!,
"""


def test_cli_full_lifecycle_and_zero_secret_leak(tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    csv_path = tmp_path / "bitwarden.csv"
    csv_path.write_text(SAMPLE_BITWARDEN_CSV, encoding="utf-8")
    vault_path = tmp_path / "vault.zvault"
    flash_path = tmp_path / "vault_slot_a.bin"
    export_path = tmp_path / "export.csv"

    monkeypatch.setenv("ZV_TEST_PIN", "739154")

    # 1. Import Bitwarden CSV -> encrypted .zvault
    rc = cli_main([
        "import-csv",
        "--csv", str(csv_path),
        "-o", str(vault_path),
        "--kdf", "argon2id",
        "--argon2-time", "2",
        "--argon2-mem-kib", "64",
        "--pin-env", "ZV_TEST_PIN",
    ])
    assert rc == 0
    out_imp = capsys.readouterr().out
    data_imp = json.loads(out_imp)
    assert data_imp["ok"] is True and data_imp["entries_imported"] == 2
    assert "SuperSecret!Pass#99" not in out_imp
    assert "739154" not in out_imp

    # Verify secure file mode 0o600
    assert stat.S_IMODE(os.stat(vault_path).st_mode) == 0o600

    # 2. Inspect header without PIN
    assert cli_main(["inspect", "--vault", str(vault_path)]) == 0
    insp = json.loads(capsys.readouterr().out)
    assert insp["kdf"] == "argon2id" and insp["entry_count"] == 2 and insp["auto_wipe"] is True

    # 3. List entries -> MUST NOT leak plaintext passwords
    assert cli_main(["list", "--vault", str(vault_path), "--pin-env", "ZV_TEST_PIN"]) == 0
    list_out = capsys.readouterr().out
    assert "SuperSecret!Pass#99" not in list_out
    assert "AWS_ZeroTrust_2026!" not in list_out
    entries = json.loads(list_out)["entries"]
    assert entries[0]["label"] == "GitHub" and entries[0]["has_totp"] is True

    # 4. Verify with right & wrong PIN
    assert cli_main(["verify", "--vault", str(vault_path), "--pin-env", "ZV_TEST_PIN"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True

    monkeypatch.setenv("ZV_WRONG_PIN", "000000")
    assert cli_main(["verify", "--vault", str(vault_path), "--pin-env", "ZV_WRONG_PIN"]) == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False

    # 5. Offline RFC 6238 TOTP at timestamp=59 -> 287082
    assert cli_main(["totp", "--vault", str(vault_path), "--label", "GitHub", "--timestamp", "59", "--pin-env", "ZV_TEST_PIN"]) == 0
    assert json.loads(capsys.readouterr().out)["totp"] == "287082"

    # 6. Export refuses without --reveal-secrets
    assert cli_main(["export", "--vault", str(vault_path), "-o", str(export_path), "--pin-env", "ZV_TEST_PIN"]) == 2
    _ = capsys.readouterr()
    assert not export_path.exists()

    # Export succeeds with --reveal-secrets
    assert cli_main(["export", "--vault", str(vault_path), "-o", str(export_path), "--reveal-secrets", "--pin-env", "ZV_TEST_PIN"]) == 0
    _ = capsys.readouterr()
    assert "SuperSecret!Pass#99" in export_path.read_text(encoding="utf-8")

    # 7. Recovery phrase CLI gen + verify
    assert cli_main(["recovery-gen", "--words", "12"]) == 0
    phrase = json.loads(capsys.readouterr().out)["recovery_phrase"]
    assert cli_main(["recovery-verify", "--phrase", phrase]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True

    # 8. Build 128 KiB RP2040 Flash Partition Image
    assert cli_main(["flash-image", "--vault", str(vault_path), "-o", str(flash_path)]) == 0
    fl = json.loads(capsys.readouterr().out)
    assert fl["partition_bytes"] == 131072 and flash_path.stat().st_size == 131072


@pytest.mark.parametrize("kdf_mode", ["argon2id", "pbkdf2"])
def test_python_cli_to_c_firmware_binary_interop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kdf_mode: str) -> None:
    """Prove Python-encrypted .zvault (Argon2id & PBKDF2) decrypts bit-for-bit identically in C firmware!"""
    if not C_VERIFIER_BIN.exists():
        pytest.skip("C firmware verifier binary not built")

    csv_path = tmp_path / "in.csv"
    csv_path.write_text(SAMPLE_BITWARDEN_CSV, encoding="utf-8")
    vault_path = tmp_path / f"interop_{kdf_mode}.zvault"
    pin = "518294"
    monkeypatch.setenv("ZV_INTEROP_PIN", pin)

    rc = cli_main([
        "import-csv",
        "--csv", str(csv_path),
        "-o", str(vault_path),
        "--kdf", kdf_mode,
        "--pbkdf2-iters", "2000",
        "--argon2-time", "2",
        "--argon2-mem-kib", "64",
        "--pin-env", "ZV_INTEROP_PIN",
    ])
    assert rc == 0

    proc = subprocess.run(
        [str(C_VERIFIER_BIN), str(vault_path), pin, "59"],
        capture_output=True,
        text=True,
        check=True,
    )
    res = json.loads(proc.stdout)
    assert res["ok"] is True
    assert res["count"] == 2
    assert res["entries"][0]["label"] == "GitHub"
    assert res["entries"][0]["totp"] == "287082"
    exp_fp = hashlib.sha256(b"SuperSecret!Pass#99").hexdigest()[:8]
    assert res["entries"][0]["pw_sha256_8"] == exp_fp
    assert res["entries"][1]["label"] == "AWS-Root"
