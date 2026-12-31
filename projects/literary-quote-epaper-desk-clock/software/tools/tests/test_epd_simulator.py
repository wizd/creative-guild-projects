from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools" / "quote_pipeline"))

from epd_simulator import EPD_H, EPD_W, render_quote_epd


def test_render_en_1bit_400x300_with_highlight(tmp_path: Path) -> None:
    out = tmp_path / "en_1200.png"
    img, meta = render_quote_epd(
        hour=12,
        minute=0,
        quote="It was precisely twelve o'clock; twelve by Big Ben;",
        time_phrase="twelve o'clock",
        title="Mrs. Dalloway",
        author="Virginia Woolf",
        lang="en",
        font_size="large",
        out_png=out,
    )
    assert out.exists()
    assert img.size == (EPD_W, EPD_H)
    assert img.mode == "1"
    assert meta["highlighted_tokens"] >= 1
    assert meta["clipped"] is False
    # Verify actual ink pixels exist (neither all-white nor all-black)
    reloaded = Image.open(out)
    colors = {pixel: count for count, pixel in (reloaded.getcolors() or [])}
    assert 0 in colors and 255 in colors
    assert 500 < colors[0] < (EPD_W * EPD_H // 2)


def test_render_zh_and_long_quote_adaptive_autoshrink(tmp_path: Path) -> None:
    out_zh = tmp_path / "zh_0000.png"
    img, meta = render_quote_epd(
        hour=0,
        minute=0,
        quote="姑苏城外寒山寺，夜半钟声到客船。",
        time_phrase="夜半",
        title="枫桥夜泊",
        author="张继（唐）",
        lang="zh",
        font_size="large",
        out_png=out_zh,
    )
    assert img.mode == "1"
    assert meta["highlighted_tokens"] == 2
    assert meta["clipped"] is False

    # Stress test adaptive downscaling on a very long English quote
    long_quote = (
        "At half-past eleven Phileas Fogg left his house in Savile Row, placing his right foot "
        "five hundred and seventy-five times before his left, and his left foot five hundred "
        "and seventy-six times before his right, marching steadily toward the Reform Club."
    )
    _, meta_long = render_quote_epd(
        hour=11,
        minute=30,
        quote=long_quote,
        time_phrase="half-past eleven",
        title="Around the World in Eighty Days",
        author="Jules Verne",
        lang="en",
        font_size="large",
        out_png=tmp_path / "en_long.png",
    )
    assert meta_long["clipped"] is False
    assert meta_long["resolved_pt"] < 24  # auto-shrank to avoid clipping
    assert meta_long["highlighted_tokens"] >= 1
