"""Tests for KeePass 2.x CSV and Bitwarden CSV import/export."""

from __future__ import annotations

import pytest

from zerovault_cli.importers import export_csv_text, import_csv_text

BITWARDEN_CSV = """folder,favorite,type,name,notes,fields,reprompt,login_uri,login_username,login_password,login_totp
Work,,login,GitHub,Hardware key backup,,,https://github.com,maker@guild.vcorp.ai,G!tHub_P@ss_2026,otpauth://totp/GitHub:maker?secret=GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ&digits=6&period=30
Personal,,note,WiFi Note,Not a login,,,,,,
Work,,login,Cloudflare,DNS admin,,,https://dash.cloudflare.com,admin@guild.vcorp.ai,CF#ZeroTrust99,JBSWY3DPEHPK3PXP
"""

KEEPASS_CSV = """Account,Login Name,Password,Web Site,Comments,TOTP
GitLab,dev@guild.vcorp.ai,Lab$Secr3t!,https://gitlab.com,Self-hosted,GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ
Router,admin,R0uter#Pass,http://192.168.1.1,LAN only,
"""


def test_bitwarden_csv_import_and_roundtrip() -> None:
    vault = import_csv_text(BITWARDEN_CSV, fmt="auto")
    assert len(vault.entries) == 2
    assert vault.entries[0].label == "GitHub"
    assert vault.entries[0].totp_secret == b"12345678901234567890"
    assert vault.entries[1].label == "Cloudflare"
    assert vault.entries[1].totp_secret == b"Hello!\xde\xad\xbe\xef"

    exported = export_csv_text(vault, fmt="bitwarden")
    reimported = import_csv_text(exported, fmt="bitwarden")
    assert len(reimported.entries) == 2
    assert reimported.entries[0].password == "G!tHub_P@ss_2026"
    assert reimported.entries[1].totp_secret == b"Hello!\xde\xad\xbe\xef"


def test_keepass_csv_import_and_roundtrip() -> None:
    vault = import_csv_text(KEEPASS_CSV, fmt="auto")
    assert len(vault.entries) == 2
    assert vault.entries[0].label == "GitLab"
    assert vault.entries[0].username == "dev@guild.vcorp.ai"
    assert vault.entries[0].totp_secret == b"12345678901234567890"
    assert vault.entries[1].totp_secret == b""

    exported = export_csv_text(vault, fmt="keepass")
    reimported = import_csv_text(exported, fmt="keepass")
    assert len(reimported.entries) == 2
    assert reimported.entries[1].password == "R0uter#Pass"


def test_unknown_csv_rejected() -> None:
    with pytest.raises(ValueError):
        import_csv_text("col_a,col_b\n1,2\n", fmt="auto")
