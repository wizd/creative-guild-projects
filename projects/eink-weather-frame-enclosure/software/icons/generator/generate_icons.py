#!/usr/bin/env python3
"""
Daybreak-296 (晨光 296) Tri-Color (Black/White/Red) E-Ink Pixel Icon Generator

Generates crisp 1-bit dual-plane (black + red) icons for 296x128 Waveshare 2.9" B/W/R e-ink:
  - 12 weather icons in 48x48 (main) and 20x20 (3-day forecast)
  - Battery icons (24x12 x 6 states: 100%, 75%, 50%, 25%, low_red, charging)
  - Large critical low-battery icon (48x26, red)
  - WiFi AP portal icon (36x36) & small offline icon (12x12)

Outputs:
  - ../png/<name>.png             : Tri-color editable source PNGs (white/black/red)
  - ../header/weather_icons.h     : Compact C PROGMEM dual-plane bitmap header
  - ../preview/icons_sheet.png    : 3x-scaled visual review sheet
  - Synced copy to ../../firmware/include/assets/weather_icons.h
"""

from __future__ import annotations

import argparse
import math
from collections.abc import Sequence
from pathlib import Path

from PIL import Image, ImageDraw

# Tri-color palette for source PNGs & visual preview
WHITE = (255, 255, 255)
BLACK = (18, 18, 18)
RED = (205, 32, 32)


def new_canvas(w: int, h: int) -> Image.Image:
    return Image.new("RGB", (w, h), WHITE)


def draw_thick_line(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, color, width: int = 2):
    draw.line((x0, y0, x1, y1), fill=color, width=width)


def draw_cloud(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, stroke: int = 3):
    """Draw a clean bold outlined cloud (white interior, thick black border) inspired by Phase 1 render."""
    def s(v: float) -> int:
        return round(v * scale)

    # Outer black silhouettes (union of circles + base rect)
    circles = [
        (cx - s(10), cy + s(3), s(9)),   # left lobe
        (cx + s(0), cy - s(4), s(11)),   # center high lobe
        (cx + s(11), cy + s(3), s(8)),   # right lobe
    ]
    for x, y, r in circles:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=BLACK)
    draw.rectangle((cx - s(10), cy + s(2), cx + s(11), cy + s(12)), fill=BLACK)

    # Inner white punch-out to form crisp uniform outline (bridge lobe seams cleanly)
    for x, y, r in circles:
        ri = max(1, r - stroke)
        draw.ellipse((x - ri, y - ri, x + ri, y + ri), fill=WHITE)
    draw.rectangle((cx - s(10), cy + s(1), cx + s(11), cy + s(12) - stroke), fill=WHITE)
    draw.rectangle((cx - s(8), cy - s(1), cx + s(8), cy + s(4)), fill=WHITE)


def draw_sun_rays(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    r_core: int,
    r_in: int,
    r_out: int,
    color=RED,
    ray_width: int = 2,
    hollow: bool = False,
    angles_deg: Sequence[int] = (0, 45, 90, 135, 180, 225, 270, 315),
):
    if hollow:
        draw.ellipse((cx - r_core, cy - r_core, cx + r_core, cy + r_core), fill=color)
        if r_core > 3:
            draw.ellipse((cx - r_core + 3, cy - r_core + 3, cx + r_core - 3, cy + r_core - 3), fill=WHITE)
    else:
        draw.ellipse((cx - r_core, cy - r_core, cx + r_core, cy + r_core), fill=color)

    for deg in angles_deg:
        rad = math.radians(deg)
        x0 = round(cx + math.cos(rad) * r_in)
        y0 = round(cy + math.sin(rad) * r_in)
        x1 = round(cx + math.cos(rad) * r_out)
        y1 = round(cy + math.sin(rad) * r_out)
        draw.line((x0, y0, x1, y1), fill=color, width=ray_width)


def make_weather_48(kind: str) -> Image.Image:
    im = new_canvas(48, 48)
    d = ImageDraw.Draw(im)

    if kind == "sunny":
        draw_sun_rays(d, 24, 24, r_core=10, r_in=14, r_out=21, color=RED, ray_width=3, hollow=False)

    elif kind == "partly_cloudy":
        # Red sun peeking from top-right behind crisp black cloud (matches Daybreak-296 vibe!)
        draw_sun_rays(
            d, 31, 16, r_core=7, r_in=10, r_out=15, color=RED, ray_width=2, hollow=False,
            angles_deg=(-120, -75, -35, 5, 45),
        )
        draw_cloud(d, 21, 27, scale=0.95, stroke=3)

    elif kind == "cloudy":
        # Back subtle cloud + front main cloud
        draw_cloud(d, 28, 20, scale=0.72, stroke=2)
        draw_cloud(d, 20, 28, scale=0.92, stroke=3)

    elif kind == "light_rain":
        draw_cloud(d, 24, 19, scale=0.88, stroke=3)
        for rx in (15, 24, 33):
            d.line((rx + 1, 34, rx - 2, 42), fill=BLACK, width=2)

    elif kind == "heavy_rain":
        draw_cloud(d, 24, 17, scale=0.88, stroke=3)
        drops = [(12, 32, 40, BLACK), (18, 33, 44, RED), (24, 32, 42, BLACK), (30, 33, 44, RED), (36, 32, 40, BLACK)]
        for rx, y0, y1, col in drops:
            d.line((rx + 1, y0, rx - 2, y1), fill=col, width=2)

    elif kind == "thunderstorm":
        draw_cloud(d, 24, 16, scale=0.88, stroke=3)
        # Bold red lightning bolt
        bolt = [(25, 27), (19, 36), (25, 36), (21, 45), (30, 34), (24, 34), (28, 27)]
        d.polygon(bolt, fill=RED)
        # Side rain dashes
        d.line((13, 33, 11, 39), fill=BLACK, width=2)
        d.line((35, 33, 33, 39), fill=BLACK, width=2)

    elif kind == "snow":
        draw_cloud(d, 24, 17, scale=0.86, stroke=3)
        for sx, sy in [(14, 36), (24, 40), (34, 36)]:
            d.line((sx - 3, sy, sx + 3, sy), fill=BLACK, width=1)
            d.line((sx, sy - 3, sx, sy + 3), fill=BLACK, width=1)
            d.point((sx - 2, sy - 2), fill=BLACK)
            d.point((sx + 2, sy - 2), fill=BLACK)
            d.point((sx - 2, sy + 2), fill=BLACK)
            d.point((sx + 2, sy + 2), fill=BLACK)

    elif kind == "sleet":
        draw_cloud(d, 24, 17, scale=0.86, stroke=3)
        # Left rain, center snow, right rain
        d.line((14, 33, 12, 41), fill=BLACK, width=2)
        d.line((35, 33, 33, 41), fill=BLACK, width=2)
        sx, sy = 24, 38
        d.line((sx - 3, sy, sx + 3, sy), fill=RED, width=1)
        d.line((sx, sy - 3, sx, sy + 3), fill=RED, width=1)
        d.point((sx - 2, sy - 2), fill=RED)
        d.point((sx + 2, sy - 2), fill=RED)
        d.point((sx - 2, sy + 2), fill=RED)
        d.point((sx + 2, sy + 2), fill=RED)

    elif kind == "fog":
        draw_cloud(d, 24, 17, scale=0.82, stroke=3)
        d.line((8, 32, 38, 32), fill=BLACK, width=2)
        d.line((12, 38, 42, 38), fill=BLACK, width=2)
        d.line((9, 44, 35, 44), fill=RED, width=2)

    elif kind == "wind":
        # Three sweeping wind lines with curls
        d.line((6, 16, 31, 16), fill=BLACK, width=3)
        d.arc((26, 8, 36, 17), start=220, end=90, fill=BLACK, width=3)
        d.line((4, 25, 39, 25), fill=RED, width=3)
        d.arc((34, 17, 44, 26), start=220, end=90, fill=RED, width=3)
        d.line((10, 34, 33, 34), fill=BLACK, width=3)
        d.arc((28, 33, 38, 42), start=270, end=140, fill=BLACK, width=3)

    elif kind == "night_clear":
        # Crescent moon + red accent star
        d.ellipse((10, 10, 36, 36), fill=BLACK)
        d.ellipse((17, 7, 41, 31), fill=WHITE)
        # 4-point red star
        sx, sy = 35, 14
        d.line((sx - 4, sy, sx + 4, sy), fill=RED, width=2)
        d.line((sx, sy - 4, sx, sy + 4), fill=RED, width=2)
        # Tiny secondary star
        d.rectangle((38, 25, 40, 27), fill=BLACK)

    else:  # unknown
        draw_cloud(d, 24, 22, scale=0.88, stroke=3)
        # Crisp red '?' inside cloud
        d.arc((20, 14, 28, 22), start=180, end=45, fill=RED, width=2)
        d.line((24, 22, 24, 25), fill=RED, width=2)
        d.rectangle((23, 27, 25, 29), fill=RED)

    return im


def make_weather_20(kind: str) -> Image.Image:
    """Hand-tuned 20x20 crisp icons for the 3-day forecast column."""
    im = new_canvas(20, 20)
    d = ImageDraw.Draw(im)

    def mini_cloud(cx: int, cy: int):
        d.ellipse((cx - 7, cy - 1, cx - 1, cy + 5), fill=BLACK)
        d.ellipse((cx - 4, cy - 5, cx + 4, cy + 3), fill=BLACK)
        d.ellipse((cx + 1, cy - 1, cx + 7, cy + 5), fill=BLACK)
        d.rectangle((cx - 4, cy + 1, cx + 4, cy + 5), fill=BLACK)
        # Inner white
        d.ellipse((cx - 5, cy + 1, cx - 2, cy + 3), fill=WHITE)
        d.ellipse((cx - 2, cy - 3, cx + 2, cy + 2), fill=WHITE)
        d.ellipse((cx + 2, cy + 1, cx + 5, cy + 3), fill=WHITE)
        d.rectangle((cx - 4, cy + 1, cx + 4, cy + 3), fill=WHITE)

    if kind == "sunny":
        draw_sun_rays(d, 10, 10, r_core=4, r_in=6, r_out=9, color=RED, ray_width=1)

    elif kind == "partly_cloudy":
        draw_sun_rays(
            d, 13, 6, r_core=3, r_in=5, r_out=7, color=RED, ray_width=1,
            angles_deg=(-120, -60, 0, 45),
        )
        mini_cloud(8, 12)

    elif kind == "cloudy":
        mini_cloud(11, 8)
        mini_cloud(8, 12)

    elif kind == "light_rain":
        mini_cloud(10, 7)
        for rx in (6, 10, 14):
            d.line((rx, 14, rx - 1, 18), fill=BLACK, width=1)

    elif kind == "heavy_rain":
        mini_cloud(10, 6)
        for idx, rx in enumerate((5, 8, 11, 14)):
            col = RED if idx % 2 == 1 else BLACK
            d.line((rx, 13, rx - 1, 18), fill=col, width=1)

    elif kind == "thunderstorm":
        mini_cloud(10, 6)
        d.polygon([(11, 11), (8, 15), (10, 15), (9, 19), (13, 14), (11, 14)], fill=RED)
        d.line((5, 14, 4, 17), fill=BLACK, width=1)
        d.line((15, 14, 14, 17), fill=BLACK, width=1)

    elif kind == "snow":
        mini_cloud(10, 6)
        for sx, sy in [(6, 15), (10, 17), (14, 15)]:
            d.line((sx - 1, sy, sx + 1, sy), fill=BLACK, width=1)
            d.line((sx, sy - 1, sx, sy + 1), fill=BLACK, width=1)

    elif kind == "sleet":
        mini_cloud(10, 6)
        d.line((6, 13, 5, 17), fill=BLACK, width=1)
        d.line((14, 13, 13, 17), fill=BLACK, width=1)
        d.line((9, 16, 11, 16), fill=RED, width=1)
        d.line((10, 15, 10, 17), fill=RED, width=1)

    elif kind == "fog":
        mini_cloud(10, 6)
        d.line((3, 13, 16, 13), fill=BLACK, width=1)
        d.line((5, 16, 18, 16), fill=BLACK, width=1)
        d.line((4, 19, 14, 19), fill=RED, width=1)

    elif kind == "wind":
        d.line((2, 6, 14, 6), fill=BLACK, width=1)
        d.rectangle((14, 4, 15, 5), fill=BLACK)
        d.line((2, 10, 17, 10), fill=RED, width=2)
        d.line((4, 15, 15, 15), fill=BLACK, width=1)
        d.rectangle((15, 16, 16, 17), fill=BLACK)

    elif kind == "night_clear":
        d.ellipse((4, 4, 15, 15), fill=BLACK)
        d.ellipse((7, 2, 17, 12), fill=WHITE)
        d.line((14, 5, 16, 5), fill=RED, width=1)
        d.line((15, 4, 15, 6), fill=RED, width=1)

    else:  # unknown
        mini_cloud(10, 10)
        d.rectangle((9, 8, 11, 10), fill=RED)
        d.point((10, 12), fill=RED)

    return im


def make_battery_icon(bars: int, low_red: bool = False, charging: bool = False) -> Image.Image:
    """24x12 crisp battery status icon for top-right header."""
    im = new_canvas(24, 12)
    d = ImageDraw.Draw(im)
    border_col = RED if low_red else BLACK
    # Battery body: x=0..20, y=1..10; terminal nub: x=21..22, y=4..7
    d.rectangle((0, 1, 20, 10), outline=border_col, width=1)
    d.rectangle((21, 3, 22, 8), fill=border_col)

    if charging:
        # Red lightning bolt inside battery
        bolt = [(11, 2), (7, 6), (10, 6), (9, 9), (14, 5), (11, 5)]
        d.polygon(bolt, fill=RED)
    elif low_red:
        # Single red bar + bold red exclamation mark inside
        d.rectangle((2, 3, 4, 8), fill=RED)
        d.rectangle((10, 3, 11, 6), fill=RED)
        d.rectangle((10, 8, 11, 8), fill=RED)
    else:
        for i in range(bars):
            x0 = 2 + i * 4
            d.rectangle((x0, 3, x0 + 2, 8), fill=BLACK)
    return im


def make_battery_critical_large() -> Image.Image:
    """48x26 large red low-battery warning icon for critical-battery screen."""
    im = new_canvas(48, 26)
    d = ImageDraw.Draw(im)
    d.rectangle((1, 2, 41, 23), outline=RED, width=3)
    d.rectangle((42, 8, 46, 17), fill=RED)
    # Red low bar on left
    d.rectangle((6, 7, 10, 18), fill=RED)
    # Bold red exclamation mark in center
    d.rectangle((20, 6, 23, 14), fill=RED)
    d.rectangle((20, 17, 23, 19), fill=RED)
    return im


def make_wifi_ap_icon() -> Image.Image:
    """36x36 crisp WiFi AP icon for Captive Portal setup screen."""
    im = new_canvas(36, 36)
    d = ImageDraw.Draw(im)
    d.arc((2, 6, 34, 38), start=225, end=315, fill=BLACK, width=3)
    d.arc((8, 13, 28, 33), start=225, end=315, fill=BLACK, width=3)
    d.arc((13, 19, 23, 29), start=225, end=315, fill=RED, width=3)
    d.ellipse((15, 25, 20, 30), fill=RED)
    return im


def make_offline_icon() -> Image.Image:
    """12x12 tiny offline indicator (WiFi crossed out in red)."""
    im = new_canvas(12, 12)
    d = ImageDraw.Draw(im)
    d.arc((1, 2, 11, 12), start=225, end=315, fill=BLACK, width=1)
    d.arc((3, 5, 9, 11), start=225, end=315, fill=BLACK, width=1)
    d.rectangle((5, 9, 6, 10), fill=BLACK)
    d.line((1, 1, 10, 10), fill=RED, width=2)
    return im


def image_to_dual_planes(im: Image.Image) -> tuple[list[int], list[int]]:
    """Convert RGB tri-color image into (black_plane, red_plane) MSB-first 1-bit packed bytes."""
    w, h = im.size
    row_bytes = (w + 7) // 8
    black_bytes: list[int] = []
    red_bytes: list[int] = []
    px = im.load()

    for y in range(h):
        for bx in range(row_bytes):
            b_val = 0
            r_val = 0
            for bit in range(8):
                x = bx * 8 + bit
                if x < w:
                    r, g, b = px[x, y]
                    # Classify pixel: red if R dominates G & B; black if dark; else white
                    if r > 150 and g < 100 and b < 100:
                        r_val |= 1 << (7 - bit)
                    elif r < 128 and g < 128 and b < 128:
                        b_val |= 1 << (7 - bit)
            black_bytes.append(b_val)
            red_bytes.append(r_val)
    return black_bytes, red_bytes


def fmt_bytes(data: Sequence[int], indent: str = "  ") -> str:
    lines = []
    for i in range(0, len(data), 16):
        lines.append(indent + ", ".join(f"0x{b:02X}" for b in data[i : i + 16]) + ",")
    return "\n".join(lines)


WEATHER_KINDS = [
    ("sunny", "WX_SUNNY", "晴 / Clear"),
    ("partly_cloudy", "WX_PARTLY_CLOUDY", "多云 / Partly Cloudy"),
    ("cloudy", "WX_CLOUDY", "阴 / Overcast"),
    ("light_rain", "WX_LIGHT_RAIN", "小雨 / Light Rain"),
    ("heavy_rain", "WX_HEAVY_RAIN", "大雨 / Heavy Rain"),
    ("thunderstorm", "WX_THUNDERSTORM", "雷阵雨 / Thunderstorm"),
    ("snow", "WX_SNOW", "雪 / Snow"),
    ("sleet", "WX_SLEET", "雨夹雪 / Sleet"),
    ("fog", "WX_FOG", "雾霾 / Fog & Haze"),
    ("wind", "WX_WIND", "大风 / Wind"),
    ("night_clear", "WX_NIGHT_CLEAR", "晴夜 / Clear Night"),
    ("unknown", "WX_UNKNOWN", "未知 / Unknown"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Daybreak-296 tri-color weather & UI pixel icons.")
    parser.add_argument("--no-sync-firmware", action="store_true")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    icons_root = script_dir.parent
    repo_root = icons_root.parent
    png_dir = icons_root / "png"
    header_dir = icons_root / "header"
    preview_dir = icons_root / "preview"
    fw_assets_dir = repo_root / "firmware" / "include" / "assets"

    png_dir.mkdir(parents=True, exist_ok=True)
    header_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    weather48_imgs: dict[str, Image.Image] = {}
    weather20_imgs: dict[str, Image.Image] = {}
    for slug, _, _ in WEATHER_KINDS:
        im48 = make_weather_48(slug)
        im20 = make_weather_20(slug)
        im48.save(png_dir / f"weather_48_{slug}.png")
        im20.save(png_dir / f"weather_20_{slug}.png")
        weather48_imgs[slug] = im48
        weather20_imgs[slug] = im20

    ui_icons: list[tuple[str, Image.Image]] = [
        ("ICON_BATT_100", make_battery_icon(4)),
        ("ICON_BATT_75", make_battery_icon(3)),
        ("ICON_BATT_50", make_battery_icon(2)),
        ("ICON_BATT_25", make_battery_icon(1)),
        ("ICON_BATT_LOW", make_battery_icon(1, low_red=True)),
        ("ICON_BATT_CHARGING", make_battery_icon(0, charging=True)),
        ("ICON_BATT_CRITICAL_LG", make_battery_critical_large()),
        ("ICON_WIFI_AP_LG", make_wifi_ap_icon()),
        ("ICON_OFFLINE_SM", make_offline_icon()),
    ]
    for name, im in ui_icons:
        im.save(png_dir / f"{name.lower()}.png")

    # Emit C header
    parts: list[str] = [
        "#ifndef DAYBREAK_WEATHER_ICONS_H",
        "#define DAYBREAK_WEATHER_ICONS_H",
        "",
        "#include <stdint.h>",
        "#ifdef ARDUINO",
        "#include <pgmspace.h>",
        "#else",
        "#ifndef PROGMEM",
        "#define PROGMEM",
        "#endif",
        "#endif",
        "",
        "// Auto-generated by icons/generator/generate_icons.py (MIT License)",
        "// Dual-plane 1-bit icons (black plane + red plane, MSB-first per row)",
        "",
        "enum WeatherCondition : uint8_t {",
    ]
    for idx, (_, enum_name, desc) in enumerate(WEATHER_KINDS):
        parts.append(f"  {enum_name} = {idx}, // {desc}")
    parts.append(f"  WX_COUNT = {len(WEATHER_KINDS)}")
    parts.append("};")
    parts.append("")
    parts.append("struct TriColorIcon {")
    parts.append("  uint8_t width;")
    parts.append("  uint8_t height;")
    parts.append("  const uint8_t* black;")
    parts.append("  const uint8_t* red;")
    parts.append("};")
    parts.append("")

    total_bytes = 0

    # Weather 48x48 arrays
    for slug, enum_name, _ in WEATHER_KINDS:
        b, r = image_to_dual_planes(weather48_imgs[slug])
        total_bytes += len(b) + len(r)
        parts.append(f"static const uint8_t ICON_WX48_{slug.upper()}_B[{len(b)}] PROGMEM = {{\n{fmt_bytes(b)}\n}};")
        parts.append(f"static const uint8_t ICON_WX48_{slug.upper()}_R[{len(r)}] PROGMEM = {{\n{fmt_bytes(r)}\n}};")

    parts.append("\nstatic const TriColorIcon WEATHER_ICONS_48[WX_COUNT] = {")
    for slug, _, _ in WEATHER_KINDS:
        parts.append(f"  {{ 48, 48, ICON_WX48_{slug.upper()}_B, ICON_WX48_{slug.upper()}_R }},")
    parts.append("};\n")

    # Weather 20x20 arrays
    for slug, enum_name, _ in WEATHER_KINDS:
        b, r = image_to_dual_planes(weather20_imgs[slug])
        total_bytes += len(b) + len(r)
        parts.append(f"static const uint8_t ICON_WX20_{slug.upper()}_B[{len(b)}] PROGMEM = {{\n{fmt_bytes(b)}\n}};")
        parts.append(f"static const uint8_t ICON_WX20_{slug.upper()}_R[{len(r)}] PROGMEM = {{\n{fmt_bytes(r)}\n}};")

    parts.append("\nstatic const TriColorIcon WEATHER_ICONS_20[WX_COUNT] = {")
    for slug, _, _ in WEATHER_KINDS:
        parts.append(f"  {{ 20, 20, ICON_WX20_{slug.upper()}_B, ICON_WX20_{slug.upper()}_R }},")
    parts.append("};\n")

    # UI icons
    for name, im in ui_icons:
        w, h = im.size
        b, r = image_to_dual_planes(im)
        total_bytes += len(b) + len(r)
        parts.append(f"static const uint8_t {name}_B[{len(b)}] PROGMEM = {{\n{fmt_bytes(b)}\n}};")
        parts.append(f"static const uint8_t {name}_R[{len(r)}] PROGMEM = {{\n{fmt_bytes(r)}\n}};")
        parts.append(f"static const TriColorIcon {name} = {{ {w}, {h}, {name}_B, {name}_R }};")

    parts.append("")
    parts.append("#endif // DAYBREAK_WEATHER_ICONS_H")
    header_text = "\n".join(parts) + "\n"
    (header_dir / "weather_icons.h").write_text(header_text, encoding="utf-8")

    if not args.no_sync_firmware:
        fw_assets_dir.mkdir(parents=True, exist_ok=True)
        (fw_assets_dir / "weather_icons.h").write_text(header_text, encoding="utf-8")

    # Build visual review sheet (3x scale)
    scale = 3
    sheet = Image.new("RGB", (960, 610), (245, 244, 238))
    sd = ImageDraw.Draw(sheet)
    sd.text((16, 10), "Daybreak-296 Tri-Color (Black / White / Red) E-Ink Pixel Icons (3x preview)", fill=RED)

    for idx, (slug, _, desc) in enumerate(WEATHER_KINDS):
        col = idx % 6
        row = idx // 6
        x = 20 + col * 148
        y = 40 + row * 195
        # 48x48 framed
        sd.rectangle((x - 1, y - 1, x + 48 * scale, y + 48 * scale), outline=(200, 200, 195))
        im48_s = weather48_imgs[slug].resize((48 * scale, 48 * scale), Image.Resampling.NEAREST)
        sheet.paste(im48_s, (x, y))
        # 20x20 next to caption
        im20_s = weather20_imgs[slug].resize((20 * 2, 20 * 2), Image.Resampling.NEAREST)
        sheet.paste(im20_s, (x, y + 48 * scale + 6))
        sd.text((x + 46, y + 48 * scale + 18), slug, fill=BLACK)

    # Bottom row: UI & Battery icons
    sd.text((16, 435), "System / Battery / AP Portal Icons (3x preview)", fill=RED)
    ux = 20
    for name, im in ui_icons:
        w, h = im.size
        im_s = im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
        sd.rectangle((ux - 1, 460 - 1, ux + w * scale, 460 + h * scale), outline=(200, 200, 195))
        sheet.paste(im_s, (ux, 460))
        sd.text((ux, 460 + h * scale + 4), name.replace("ICON_", ""), fill=BLACK)
        ux += max(w * scale + 18, 86)

    sheet.save(preview_dir / "icons_sheet.png")
    print(f"Generated icons OK: {len(WEATHER_KINDS)}x2 weather + {len(ui_icons)} UI icons, total PROGMEM = {total_bytes} bytes ({total_bytes / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
