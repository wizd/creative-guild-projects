#!/usr/bin/env python3
"""Compress web/index.html with gzip and emit firmware/include/web_ui.h."""
from __future__ import annotations

import gzip
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    src = root / "web" / "index.html"
    dst = root / "firmware" / "include" / "web_ui.h"
    dst.parent.mkdir(parents=True, exist_ok=True)

    raw = src.read_bytes()
    gz = gzip.compress(raw, compresslevel=9, mtime=0)

    lines: list[str] = [
        "#pragma once",
        "",
        "// Auto-generated from web/index.html by web/build_header.py",
        f"// Raw size: {len(raw)} bytes | Gzip size: {len(gz)} bytes",
        "#include <cstddef>",
        "#include <cstdint>",
        "#ifdef ARDUINO",
        "#include <pgmspace.h>",
        "#else",
        "#ifndef PROGMEM",
        "#define PROGMEM",
        "#endif",
        "#endif",
        "",
        "namespace sprout {",
        "",
        f"static constexpr size_t kWebUiGzipLen = {len(gz)};",
        "static const uint8_t kWebUiGzip[] PROGMEM = {",
    ]

    for i in range(0, len(gz), 16):
        chunk = ", ".join(f"0x{b:02x}" for b in gz[i : i + 16])
        lines.append(f"  {chunk},")

    lines.extend(["};", "", "}  // namespace sprout", ""])
    dst.write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated {dst} ({len(raw)} -> {len(gz)} bytes gzip)")


if __name__ == "__main__":
    main()
