#!/usr/bin/env python3
"""Pack GNU Unifont .hex glyphs into the blob read by components/core/canvas.c.

usage: make_font.py unifont-XX.hex[.gz] assets/font.bin
"""
import gzip
import struct
import sys

RANGES = [  # first, last, glyph width
    (0x20, 0x7E, 8), (0xA0, 0xFF, 8), (0x2010, 0x2027, 16), (0x25A1, 0x25A1, 16), (0x266A, 0x266B, 16),
    (0x3000, 0x30FF, 16), (0x4E00, 0x9FFF, 16), (0xFF01, 0xFF5E, 16),
]


def main(src, dst):
    op = gzip.open if src.endswith(".gz") else open
    glyphs = {}
    with op(src, "rt") as f:
        for row in f:
            cp, _, bits = row.strip().partition(":")
            glyphs[int(cp, 16)] = bytes.fromhex(bits)
    table, body = b"", b""
    base = 8 + 12 * len(RANGES)
    for first, last, width in RANGES:
        table += struct.pack("<HHHHI", first, last, width, 0, base + len(body))
        for cp in range(first, last + 1):
            g = glyphs.get(cp, bytes(16))
            gw = len(g) // 2  # 16 rows of 1 or 2 bytes -> 8 or 16 px wide
            stride = gw // 8
            cols = bytearray(width * 2)
            shift = (width - gw) // 2
            for y in range(16):
                for x in range(min(gw, width)):
                    if g[y * stride + x // 8] >> (7 - x % 8) & 1:
                        cols[(y // 8) * width + x + max(shift, 0)] |= 1 << (y % 8)
            body += bytes(cols)
    blob = b"BFN1" + struct.pack("<HH", len(RANGES), 0) + table + body
    with open(dst, "wb") as f:
        f.write(blob)
    print(f"{dst}: {len(blob)} bytes, {sum(b - a + 1 for a, b, _ in RANGES)} glyphs")


if __name__ == "__main__":
    main(*sys.argv[1:3])
