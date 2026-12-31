"""ZeroVault USB — Air-Gapped Offline Backup & Flash Image CLI."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import sys
from pathlib import Path

from .crypto import (
    FLAG_AUTO_WIPE,
    KDF_ARGON2ID,
    Vault,
    build_flash_partition_image,
    open_vault,
    parse_header,
    seal_vault,
)
from .importers import export_csv_text, import_csv_file
from .recovery import generate_recovery_phrase, verify_recovery_phrase
from .totp import generate_totp


def _resolve_pin(args: argparse.Namespace) -> str:
    if getattr(args, "pin_env", None):
        val = os.environ.get(args.pin_env, "")
        if not val:
            raise SystemExit(f"Error: environment variable {args.pin_env} is empty or unset")
        return val
    if getattr(args, "pin_file", None):
        return Path(args.pin_file).read_text(encoding="utf-8").strip()
    if getattr(args, "pin", None):
        return str(args.pin)
    return getpass.getpass("Enter ZeroVault master PIN: ")


def _write_secure(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    os.replace(tmp, path)


def cmd_init(args: argparse.Namespace) -> int:
    pin = _resolve_pin(args)
    vault = Vault(entries=[])
    blob = seal_vault(vault, pin, kdf=args.kdf, auto_wipe=not args.no_auto_wipe)
    out = Path(args.output)
    _write_secure(out, blob)
    result = {
        "ok": True,
        "output": str(out),
        "bytes": len(blob),
        "kdf": args.kdf,
        "auto_wipe": not args.no_auto_wipe,
    }
    if args.with_recovery:
        result["recovery_phrase"] = generate_recovery_phrase(12)
    print(json.dumps(result, indent=2))
    return 0


def cmd_import_csv(args: argparse.Namespace) -> int:
    pin = _resolve_pin(args)
    vault = import_csv_file(Path(args.csv), fmt=args.format)
    blob = seal_vault(
        vault,
        pin,
        kdf=args.kdf,
        auto_wipe=not args.no_auto_wipe,
        pbkdf2_iterations=args.pbkdf2_iters,
        argon2_time=args.argon2_time,
        argon2_memory_kib=args.argon2_mem_kib,
    )
    out = Path(args.output)
    _write_secure(out, blob)
    print(
        json.dumps(
            {
                "ok": True,
                "source_csv": str(args.csv),
                "output": str(out),
                "entries_imported": len(vault.entries),
                "kdf": args.kdf,
                "bytes": len(blob),
                "sha256": hashlib.sha256(blob).hexdigest(),
            },
            indent=2,
        )
    )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    if not args.reveal_secrets:
        print("Refusing to export plaintext secrets without --reveal-secrets flag.", file=sys.stderr)
        return 2
    pin = _resolve_pin(args)
    _, vault = open_vault(Path(args.vault).read_bytes(), pin)
    out_text = export_csv_text(vault, fmt=args.format)
    out = Path(args.output)
    _write_secure(out, out_text.encode("utf-8"))
    print(json.dumps({"ok": True, "output": str(out), "entries_exported": len(vault.entries), "format": args.format}))
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    blob = Path(args.vault).read_bytes()
    hdr = parse_header(blob)
    info = {
        "ok": True,
        "version": hdr.version,
        "kdf": "argon2id" if hdr.kdf_id == KDF_ARGON2ID else "pbkdf2-hmac-sha256",
        "kdf_params": [hdr.kdf_param1, hdr.kdf_param2, hdr.kdf_param3],
        "auto_wipe": bool(hdr.flags & FLAG_AUTO_WIPE),
        "entry_count": hdr.entry_count,
        "ciphertext_bytes": hdr.ciphertext_len,
        "total_bytes": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest(),
    }
    print(json.dumps(info, indent=2))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    pin = _resolve_pin(args)
    _, vault = open_vault(Path(args.vault).read_bytes(), pin)
    items = [
        {
            "index": i,
            "label": e.label,
            "username": e.username,
            "has_totp": bool(e.totp_secret),
            "totp_digits": e.totp_digits if e.totp_secret else None,
        }
        for i, e in enumerate(vault.entries)
    ]
    print(json.dumps({"ok": True, "count": len(items), "entries": items}, indent=2))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    pin = _resolve_pin(args)
    try:
        hdr, vault = open_vault(Path(args.vault).read_bytes(), pin)
    except (OSError, ValueError, PermissionError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    print(
        json.dumps(
            {
                "ok": True,
                "kdf": "argon2id" if hdr.kdf_id == KDF_ARGON2ID else "pbkdf2-hmac-sha256",
                "entries": len(vault.entries),
            }
        )
    )
    return 0


def cmd_totp(args: argparse.Namespace) -> int:
    pin = _resolve_pin(args)
    _, vault = open_vault(Path(args.vault).read_bytes(), pin)
    matches = [e for e in vault.entries if e.label.lower() == args.label.lower()]
    if not matches:
        print(json.dumps({"ok": False, "error": f"Entry '{args.label}' not found"}))
        return 1
    entry = matches[0]
    if not entry.totp_secret:
        print(json.dumps({"ok": False, "error": f"Entry '{entry.label}' has no TOTP secret"}))
        return 1
    code = generate_totp(
        entry.totp_secret,
        unix_time=args.timestamp,
        period=entry.totp_period,
        digits=entry.totp_digits,
        algo=entry.totp_algo,
    )
    print(json.dumps({"ok": True, "label": entry.label, "totp": code, "period": entry.totp_period}))
    return 0


def cmd_recovery_gen(args: argparse.Namespace) -> int:
    phrase = generate_recovery_phrase(args.words)
    print(json.dumps({"ok": True, "words": args.words, "recovery_phrase": phrase}))
    return 0


def cmd_recovery_verify(args: argparse.Namespace) -> int:
    ok, msg = verify_recovery_phrase(args.phrase)
    print(json.dumps({"ok": ok, "message": msg}))
    return 0 if ok else 1


def cmd_flash_image(args: argparse.Namespace) -> int:
    vault_blob = Path(args.vault).read_bytes()
    parse_header(vault_blob)  # Validate header before generating flash image
    padded = build_flash_partition_image(vault_blob)
    out = Path(args.output)
    _write_secure(out, padded)
    print(
        json.dumps(
            {
                "ok": True,
                "output": str(out),
                "flash_offset": "0x10100000",
                "partition_bytes": len(padded),
                "vault_bytes": len(vault_blob),
                "sha256": hashlib.sha256(padded).hexdigest(),
            },
            indent=2,
        )
    )
    return 0


def _add_pin_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--pin", help="Master PIN (prefer --pin-env or --pin-file in production)")
    p.add_argument("--pin-env", help="Read master PIN from named environment variable")
    p.add_argument("--pin-file", help="Read master PIN from local file (mode 0600)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="zerovault", description="ZeroVault USB Offline Vault & Backup CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create an empty encrypted ZeroVault v1 binary image")
    p_init.add_argument("-o", "--output", required=True)
    p_init.add_argument("--kdf", choices=["argon2id", "pbkdf2"], default="argon2id")
    p_init.add_argument("--no-auto-wipe", action="store_true")
    p_init.add_argument("--with-recovery", action="store_true")
    _add_pin_args(p_init)
    p_init.set_defaults(func=cmd_init)

    p_imp = sub.add_parser("import-csv", help="Import KeePass/Bitwarden CSV into encrypted .zvault image")
    p_imp.add_argument("--csv", required=True)
    p_imp.add_argument("-o", "--output", required=True)
    p_imp.add_argument("--format", choices=["auto", "keepass", "bitwarden"], default="auto")
    p_imp.add_argument("--kdf", choices=["argon2id", "pbkdf2"], default="argon2id")
    p_imp.add_argument("--no-auto-wipe", action="store_true")
    p_imp.add_argument("--pbkdf2-iters", type=int, default=100_000)
    p_imp.add_argument("--argon2-time", type=int, default=3)
    p_imp.add_argument("--argon2-mem-kib", type=int, default=64)
    _add_pin_args(p_imp)
    p_imp.set_defaults(func=cmd_import_csv)

    p_exp = sub.add_parser("export", help="Export encrypted .zvault to KeePass/Bitwarden CSV")
    p_exp.add_argument("--vault", required=True)
    p_exp.add_argument("-o", "--output", required=True)
    p_exp.add_argument("--format", choices=["bitwarden", "keepass"], default="bitwarden")
    p_exp.add_argument("--reveal-secrets", action="store_true", help="Explicitly confirm plaintext export")
    _add_pin_args(p_exp)
    p_exp.set_defaults(func=cmd_export)

    p_insp = sub.add_parser("inspect", help="Inspect unencrypted vault header metadata (no PIN required)")
    p_insp.add_argument("--vault", required=True)
    p_insp.set_defaults(func=cmd_inspect)

    p_list = sub.add_parser("list", help="List entry labels/usernames without revealing passwords")
    p_list.add_argument("--vault", required=True)
    _add_pin_args(p_list)
    p_list.set_defaults(func=cmd_list)

    p_ver = sub.add_parser("verify", help="Verify vault AES-256-GCM integrity and master PIN")
    p_ver.add_argument("--vault", required=True)
    _add_pin_args(p_ver)
    p_ver.set_defaults(func=cmd_verify)

    p_totp = sub.add_parser("totp", help="Compute offline RFC 6238 TOTP code for an entry")
    p_totp.add_argument("--vault", required=True)
    p_totp.add_argument("--label", required=True)
    p_totp.add_argument("--timestamp", type=int, default=None)
    _add_pin_args(p_totp)
    p_totp.set_defaults(func=cmd_totp)

    p_rgen = sub.add_parser("recovery-gen", help="Generate checksummed offline recovery phrase")
    p_rgen.add_argument("--words", type=int, choices=[12, 16], default=12)
    p_rgen.set_defaults(func=cmd_recovery_gen)

    p_rver = sub.add_parser("recovery-verify", help="Verify checksummed offline recovery phrase")
    p_rver.add_argument("--phrase", required=True)
    p_rver.set_defaults(func=cmd_recovery_verify)

    p_fl = sub.add_parser("flash-image", help="Build 128 KiB padded RP2040 QSPI flash partition image")
    p_fl.add_argument("--vault", required=True)
    p_fl.add_argument("-o", "--output", required=True)
    p_fl.set_defaults(func=cmd_flash_image)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
