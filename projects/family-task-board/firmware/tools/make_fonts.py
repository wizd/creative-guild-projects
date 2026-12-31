#!/usr/bin/env python3
"""把 Noto Sans CJK SC 转成固件直接从 flash 读取的点阵字库。

用法：python3 make_fonts.py NotoSansCJK-Regular.ttc   （需要 Pillow）
格式见 components/board_ui/flash_font.c。
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "components/board_ui/assets"
# GB2312 之外、名字里常见的字
EXTRA = "堃喆淼婳祎昇珺琇玥珮翀赟頔玟珅垚犇燊炘烜煊瑄璟曈暐晞昀旸翊羿嫣妤妍妘媞嬅甯叡濬"


def charset() -> str:
    chars = {chr(c) for c in range(0x20, 0x7F)} | set("°·×…—–‘’“”•～￥" + EXTRA)
    for row in (0xA1, 0xA3, *range(0xB0, 0xF8)):
        for col in range(0xA1, 0xFF):
            try:
                chars.add(bytes((row, col)).decode("gb2312"))
            except UnicodeDecodeError:
                pass
    return "".join(sorted(chars))


def build(source: str, size: int, chars: str) -> bytes:
    font = ImageFont.truetype(source, size, index=2)
    assert "SC" in font.getname()[0], font.getname()
    line_height = round(size * 1.3)
    base_line = round(size * 0.3)
    records, bitmaps = [], bytearray()
    for ch in chars:
        left, top, right, bottom = font.getbbox(ch, anchor="ls")
        w, h = right - left, bottom - top
        offset = len(bitmaps)
        if w and h:
            image = Image.new("L", (w, h))
            ImageDraw.Draw(image).text((-left, -top), ch, font=font, fill=255, anchor="ls")
            px = [min(15, (v + 8) // 17) for v in image.tobytes()]
            if len(px) % 2:
                px.append(0)
            bitmaps += bytes(px[i] << 4 | px[i + 1] for i in range(0, len(px), 2))
        records.append(struct.pack("<IBBBbbxxx", offset, round(font.getlength(ch)), w, h, left, -bottom))
    codes = b"".join(struct.pack("<H", ord(c)) for c in chars)
    codes += b"\0" * (-len(codes) % 4)
    return struct.pack("<4sHBB", b"FBF1", len(chars), line_height, base_line) + codes + b"".join(records) + bitmaps


def main() -> None:
    source = sys.argv[1]
    full = charset()
    for size, chars in ((12, full), (16, full), (20, full), (48, "".join(sorted("0123456789-°")))):
        data = build(source, size, chars)
        (OUT / f"font{size}.bin").write_bytes(data)
        print(f"font{size}.bin: {len(chars)} 字，{len(data) / 1024:.0f} KB")


main()
