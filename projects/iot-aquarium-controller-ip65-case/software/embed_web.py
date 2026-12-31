#!/usr/bin/env python3
"""Embed firmware/components/web_server/web/index.html into a C11 string literal header."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "firmware/components/web_server/web/index.html"
DST = ROOT / "firmware/components/web_server/include/web_dashboard_html.h"


def main() -> int:
    html = SRC.read_text(encoding="utf-8")
    # Split into safe C11 byte array (avoids ISO C99/C11 4095-byte string literal limit with -Woverlength-strings)
    raw = html.encode("utf-8") + b"\x00"
    lines = [
        "#ifndef WEB_DASHBOARD_HTML_H",
        "#define WEB_DASHBOARD_HTML_H",
        "",
        "/* Auto-generated from firmware/components/web_server/web/index.html by scripts/embed_web.py */",
        f"static const unsigned char AQUA_WEB_DASHBOARD_HTML_BYTES[{len(raw)}] = {{",
    ]
    for i in range(0, len(raw), 24):
        chunk = ", ".join(str(b) for b in raw[i : i + 24])
        lines.append(f"    {chunk},")
    lines.extend([
        "};",
        "#define AQUA_WEB_DASHBOARD_HTML ((const char *)AQUA_WEB_DASHBOARD_HTML_BYTES)",
        "",
        "#endif /* WEB_DASHBOARD_HTML_H */",
        "",
    ])
    DST.write_text("\n".join(lines), encoding="utf-8")
    print(f"Embedded {SRC.name} ({len(raw) - 1} bytes) -> {DST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
