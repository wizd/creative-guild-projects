#!/usr/bin/env python3
"""
QuoteClock Phase 2 — 400×300 1-Bit Monochrome E-Paper Adaptive Typography Simulator.

Matches Phase 1 MECHANICAL_INTERFACE.json display spec:
  - 4.2 inch, 400 × 300 pixels, 84.8 × 63.6 mm active area (0.212 mm pitch)
  - Supports EN (Liberation Serif) and ZH (Noto Serif CJK)
  - Supports 3 user font sizes (small / medium / large) with automatic overflow shrink
  - Highlights the exact `time_phrase` span via bold stroke + crisp underline or ink badge
  - Outputs genuine 1-bit monochrome PNGs (PIL mode "1") for firmware visual verification
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools" / "quote_pipeline"))
from build_qbin import lookup_minute

EPD_W = 400
EPD_H = 300

FONT_PATHS = {
    "en_reg": "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "en_bold": "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "en_italic": "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
    "en_sans": "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "zh_reg": "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "zh_bold": "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
}

FONT_PRESETS = {
    "small": {"en": 16, "zh": 16},
    "medium": {"en": 20, "zh": 20},
    "large": {"en": 24, "zh": 24},
}


def load_font(key: str, size: int) -> ImageFont.FreeTypeFont:
    p = FONT_PATHS[key]
    if Path(p).exists():
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def is_cjk(ch: str) -> bool:
    cp = ord(ch)
    return (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF) or (0x3000 <= cp <= 0x303F) or (0xFF00 <= cp <= 0xFFEF)


def tokenize_with_highlight(quote: str, time_phrase: str) -> list[tuple[str, bool]]:
    """Split quote into render tokens preserving exact highlight span on time_phrase."""
    hl_start = quote.lower().find(time_phrase.lower()) if time_phrase else -1
    hl_end = hl_start + len(time_phrase) if hl_start >= 0 else -1

    # Mark each character as highlighted or normal
    chars = [(ch, hl_start <= i < hl_end) for i, ch in enumerate(quote)]
    tokens: list[tuple[str, bool]] = []
    buf = ""
    buf_hl = False

    def flush() -> None:
        nonlocal buf
        if buf:
            tokens.append((buf, buf_hl))
            buf = ""

    for ch, is_hl in chars:
        if is_cjk(ch):
            flush()
            tokens.append((ch, is_hl))
        elif ch == " ":
            flush()
            tokens.append((" ", is_hl))
        else:
            if buf and is_hl != buf_hl:
                flush()
            buf_hl = is_hl
            buf += ch
    flush()
    return tokens


def wrap_tokens(
    tokens: list[tuple[str, bool]],
    font_reg: ImageFont.FreeTypeFont,
    font_bold: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[list[tuple[str, bool, int]]]:
    """Greedy adaptive wrapper keeping CJK punctuation off line-start and measuring exact glyph width."""
    no_line_start = set("，。、！？；：）》」』.,!?;:")
    lines: list[list[tuple[str, bool, int]]] = []
    cur: list[tuple[str, bool, int]] = []
    cur_w = 0

    for text, is_hl in tokens:
        if text == " " and not cur:
            continue
        fnt = font_bold if is_hl else font_reg
        tw = round(fnt.getlength(text))
        if cur and cur_w + tw > max_width and text not in no_line_start:
            # Trim trailing space
            while cur and cur[-1][0] == " ":
                cur.pop()
            lines.append(cur)
            cur = []
            cur_w = 0
            if text == " ":
                continue
        cur.append((text, is_hl, tw))
        cur_w += tw

    if cur:
        while cur and cur[-1][0] == " ":
            cur.pop()
        if cur:
            lines.append(cur)

    # Orphan-prevention for CJK poetry/couplets: if last line has <= 2 chars and previous line has comma/period, split there
    if len(lines) >= 2 and len(lines[-1]) <= 2:
        prev = lines[-2]
        for idx in range(len(prev) - 1, 2, -1):
            if prev[idx][0] in ("，", "。", "；", "！", "？"):
                tail = prev[idx + 1 :]
                if tail:
                    lines[-2] = prev[: idx + 1]
                    lines[-1] = tail + lines[-1]
                break
    return lines


def render_quote_epd(
    hour: int,
    minute: int,
    quote: str,
    time_phrase: str,
    title: str,
    author: str,
    lang: str = "en",
    font_size: str = "medium",
    battery_pct: int = 86,
    wifi_ok: bool = True,
    out_png: Path | None = None,
) -> tuple[Image.Image, dict]:
    """Render a true 400×300 1-bit monochrome e-paper frame with adaptive typography & time highlight."""
    # Draw on grayscale then crisp threshold to 1-bit (0=black ink, 255=paper white)
    canvas = Image.new("L", (EPD_W, EPD_H), 255)
    draw = ImageDraw.Draw(canvas)

    # Outer book-page hairline margin (matches Phase 1 visual grammar)
    draw.rectangle([8, 8, EPD_W - 9, EPD_H - 9], outline=0, width=1)

    # Top-right micro status bar: WiFi wave + battery gauge
    bx, by = 360, 14
    draw.rectangle([bx, by, bx + 22, by + 10], outline=0, width=1)
    draw.rectangle([bx + 22, by + 3, bx + 24, by + 7], fill=0)
    fill_w = max(1, round(18 * max(0, min(100, battery_pct)) / 100.0))
    draw.rectangle([bx + 2, by + 2, bx + 2 + fill_w, by + 8], fill=0)
    if wifi_ok:
        draw.arc([342, 16, 354, 28], 225, 315, fill=0, width=1)
        draw.arc([345, 19, 351, 25], 225, 315, fill=0, width=1)
        draw.ellipse([347, 22, 349, 24], fill=0)

    # Top-left language badge
    f_micro = load_font("en_sans", 10)
    draw.text((16, 13), f"{lang.upper()} · {font_size[0].upper()}", fill=0, font=f_micro)

    # Centered Time Header (e.g. — 12:00 —) echoing Phase 1 hero render
    time_str = f"{hour:02d}:{minute:02d}"
    f_clock = load_font("en_reg", 54)
    tw = round(f_clock.getlength(time_str))
    tx = (EPD_W - tw) // 2
    draw.text((tx, 22), time_str, fill=0, font=f_clock)
    # Flanking hairlines + small diamonds
    draw.line([(tx - 38, 52), (tx - 12, 52)], fill=0, width=1)
    draw.line([(tx + tw + 12, 52), (tx + tw + 38, 52)], fill=0, width=1)

    # Ornamental divider rule under clock
    div_y = 88
    draw.line([(92, div_y), (192, div_y)], fill=0, width=1)
    draw.polygon([(200, div_y - 3), (203, div_y), (200, div_y + 3), (197, div_y)], fill=0)
    draw.line([(208, div_y), (308, div_y)], fill=0, width=1)

    # Adaptive quote layout inside body box y=[98..236], x=[26..374]
    max_body_w = 344
    body_top = 100
    body_bottom = 236
    avail_h = body_bottom - body_top

    tokens = tokenize_with_highlight(quote, time_phrase)
    base_pt = FONT_PRESETS.get(font_size, FONT_PRESETS["medium"])[lang]
    chosen_pt = base_pt
    chosen_lines: list[list[tuple[str, bool, int]]] = []
    line_h = int(base_pt * 1.45)

    for pt in range(base_pt, 11, -1):
        f_reg = load_font("zh_reg" if lang == "zh" else "en_reg", pt)
        f_bold = load_font("zh_bold" if lang == "zh" else "en_bold", pt)
        lines = wrap_tokens(tokens, f_reg, f_bold, max_body_w)
        lh = round(pt * (1.52 if lang == "zh" else 1.42))
        total_h = len(lines) * lh
        if total_h <= avail_h or pt == 12:
            chosen_pt = pt
            chosen_lines = lines
            line_h = lh
            break

    f_reg = load_font("zh_reg" if lang == "zh" else "en_reg", chosen_pt)
    f_bold = load_font("zh_bold" if lang == "zh" else "en_bold", chosen_pt)

    total_h = len(chosen_lines) * line_h
    start_y = body_top + max(0, (avail_h - total_h) // 2)
    highlighted_spans = 0

    for row_idx, line in enumerate(chosen_lines):
        row_w = sum(tok[2] for tok in line)
        cur_x = (EPD_W - row_w) // 2
        cur_y = start_y + row_idx * line_h
        # Compute exact ink vertical box across this line's glyphs so highlight pill aligns identically for EN & CJK
        sample_ref = "夜" if lang == "zh" else "Hg"
        bb = f_bold.getbbox(sample_ref)
        ink_top = cur_y + bb[1] - 3
        ink_bot = cur_y + bb[3] + 3
        for text, is_hl, tw_tok in line:
            if is_hl:
                highlighted_spans += 1
                # High-contrast ink-pill highlight for time phrase on 1-bit e-paper!
                draw.rectangle([cur_x - 2, ink_top, cur_x + tw_tok + 2, ink_bot], fill=0)
                draw.text((cur_x, cur_y), text, fill=255, font=f_bold)
            else:
                draw.text((cur_x, cur_y), text, fill=0, font=f_reg)
            cur_x += tw_tok

    # Footer: Author & Book Title
    f_author = load_font("zh_bold" if lang == "zh" else "en_sans", 13 if lang == "zh" else 12)
    f_title = load_font("zh_reg" if lang == "zh" else "en_italic", 14 if lang == "zh" else 13)
    author_disp = author if lang == "zh" else author.upper()
    title_disp = f"《{title}》" if lang == "zh" else title

    aw = round(f_author.getlength(author_disp))
    ttw = round(f_title.getlength(title_disp))
    draw.line([(160, 244), (240, 244)], fill=0, width=1)
    draw.text(((EPD_W - aw) // 2, 248), author_disp, fill=0, font=f_author)
    draw.text(((EPD_W - ttw) // 2, 267), title_disp, fill=0, font=f_title)

    # Convert to genuine 1-bit monochrome (no greyscale anti-aliasing, exact hardware EPD buffer)
    mono = canvas.point(lambda p: 255 if p >= 140 else 0, mode="1")
    if out_png is not None:
        out_png.parent.mkdir(parents=True, exist_ok=True)
        mono.save(out_png)

    meta = {
        "width": EPD_W,
        "height": EPD_H,
        "mode": mono.mode,
        "time": time_str,
        "lang": lang,
        "requested_font_size": font_size,
        "resolved_pt": chosen_pt,
        "line_count": len(chosen_lines),
        "highlighted_tokens": highlighted_spans,
        "clipped": (len(chosen_lines) * line_h) > avail_h,
    }
    return mono, meta


def generate_sample_gallery(qbin_path: Path, out_dir: Path) -> list[dict]:
    qbin_bytes = qbin_path.read_bytes()
    samples = [
        (12, 0, "en", "large", "epd_1200_en_large.png"),
        (0, 0, "zh", "large", "epd_0000_zh_large.png"),
        (7, 15, "en", "medium", "epd_0715_en_medium.png"),
        (18, 0, "zh", "medium", "epd_1800_zh_medium.png"),
        (23, 30, "en", "small", "epd_2330_en_small.png"),
    ]
    results: list[dict] = []
    for h, m, lang, fsz, fname in samples:
        rec = lookup_minute(qbin_bytes, lang, h, m)
        _, meta = render_quote_epd(
            hour=h,
            minute=m,
            quote=rec["quote"],
            time_phrase=rec["time_phrase"],
            title=rec["title"],
            author=rec["author"],
            lang=lang,
            font_size=fsz,
            out_png=out_dir / fname,
        )
        meta["file"] = fname
        results.append(meta)

    # Also render a composite 2x2 showcase sheet for quick visual inspection
    tiles = [Image.open(out_dir / fn).convert("RGB") for _, _, _, _, fn in samples[:4]]
    sheet = Image.new("RGB", (EPD_W * 2 + 36, EPD_H * 2 + 64), (36, 32, 28))
    draw = ImageDraw.Draw(sheet)
    f_hdr = load_font("en_sans", 16)
    draw.text((16, 12), "QuoteClock 4.2\" 400×300 1-Bit Monochrome E-Paper Render Samples (Adaptive Layout + Time Highlight)", fill=(238, 230, 214), font=f_hdr)
    positions = [(12, 42), (EPD_W + 24, 42), (12, EPD_H + 54), (EPD_W + 24, EPD_H + 54)]
    for tile, pos in zip(tiles, positions, strict=True):
        sheet.paste(tile, pos)
    sheet.save(out_dir / "epd_samples_sheet.png")
    return results


def main() -> None:
    qbin_path = REPO_ROOT / "data" / "built" / "quoteclock.qbin"
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (REPO_ROOT / "data" / "built" / "samples")
    res = generate_sample_gallery(qbin_path, out_dir)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
