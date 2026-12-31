#!/usr/bin/env python3
"""
Compile and execute the Daybreak-296 native C++ unit test suite & 296x128 e-ink pixel simulator.
Converts simulated PPM framebuffers into 1x & 3x crisp PNG screenshots plus a combined contact sheet.
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

SCENARIOS = [
    ("01_weather_zh_shanghai", "1. 主天气页 (中文·上海 23° 多云 · 86%电量)"),
    ("02_weather_zh_low_batt", "2. 低电量红标+低温红显 (北京 -6° · 14%红告警)"),
    ("03_weather_en_owm", "3. 英文 OWM 模式 + 充电图标 (Tokyo 18° Rain)"),
    ("04_weather_offline_cache", "4. 离线缓存角标 + 高温红显 (杭州 36° 晴)"),
    ("05_critical_low_battery", "5. 极低电量保护休眠全屏页 (3.36V / 2%)"),
    ("06_captive_portal_setup", "6. 首次配网 / 双击复位 AP 引导页"),
    ("07_phase1_alignment", "7. Phase 1 壳体装机四边红框对位测试页"),
]


def find_arduinojson_include(repo_root: Path) -> Path:
    candidates = [
        repo_root / "firmware" / ".pio" / "libdeps" / "esp32c3_v2" / "ArduinoJson" / "src",
        repo_root / "firmware" / ".pio" / "libdeps" / "esp32c3_v1" / "ArduinoJson" / "src",
        Path("/workspace/.dev-cache/ArduinoJson/src"),
    ]
    for p in candidates:
        if (p / "ArduinoJson.h").exists():
            return p
    raise FileNotFoundError("ArduinoJson.h not found. Run `pio run` first or install ArduinoJson into cache.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-screenshots", default="", help="Optional extra directory to save PNG screenshots.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    fw_dir = repo_root / "firmware"
    docs_previews = repo_root / "docs" / "previews"
    docs_previews.mkdir(parents=True, exist_ok=True)

    aj_inc = find_arduinojson_include(repo_root)

    with tempfile.TemporaryDirectory(prefix="daybreak_sim_") as tmp:
        tmp_path = Path(tmp)
        bin_path = tmp_path / "test_suite"

        cmd = [
            "g++",
            "-std=c++17",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            f"-I{fw_dir / 'include'}",
            f"-I{aj_inc}",
            str(fw_dir / "test" / "test_suite.cpp"),
            str(fw_dir / "src" / "battery.cpp"),
            str(fw_dir / "src" / "config_store.cpp"),
            str(fw_dir / "src" / "gzip_util.cpp"),
            str(fw_dir / "src" / "weather_parser.cpp"),
            str(fw_dir / "src" / "canvas.cpp"),
            str(fw_dir / "src" / "ui_renderer.cpp"),
            "-lz",
            "-o",
            str(bin_path),
        ]
        subprocess.run(cmd, check=True)
        subprocess.run([str(bin_path), str(tmp_path)], check=True)

        # Convert PPMs to 1x and 3x crisp PNGs + a combined visual review sheet
        scale = 3
        card_w, card_h = 296 * scale, 128 * scale
        pad = 24
        label_h = 26
        cols = 2
        rows = (len(SCENARIOS) + 1) // 2
        sheet_w = pad + cols * (card_w + pad)
        sheet_h = 56 + rows * (card_h + label_h + pad)
        sheet = Image.new("RGB", (sheet_w, sheet_h), (233, 229, 219))
        sd = ImageDraw.Draw(sheet)
        sd.text((pad, 18), "Daybreak-296 (296x128 B/W/R E-Ink) Firmware Pixel-Exact Simulation — 7 UI States (3x)", fill=(24, 71, 79))

        extra_dir = Path(args.out_screenshots) if args.out_screenshots else None
        if extra_dir:
            extra_dir.mkdir(parents=True, exist_ok=True)

        for idx, (slug, title) in enumerate(SCENARIOS):
            ppm_path = tmp_path / f"{slug}.ppm"
            im1x = Image.open(ppm_path).convert("RGB")
            im3x = im1x.resize((card_w, card_h), Image.Resampling.NEAREST)

            # Save 3x PNG into docs/previews/ and optional output/screenshots/
            im3x.save(docs_previews / f"{slug}.png")
            if extra_dir:
                im3x.save(extra_dir / f"{slug}.png")

            col = idx % cols
            row = idx // cols
            x = pad + col * (card_w + pad)
            y = 54 + row * (card_h + label_h + pad)
            # Draw warm cream bezel border mimicking Phase 1 enclosure
            sd.rectangle((x - 4, y - 4, x + card_w + 3, y + card_h + 3), outline=(60, 75, 78), width=2)
            sheet.paste(im3x, (x, y))
            sd.text((x, y + card_h + 6), f"{slug}", fill=(24, 71, 79))

        sheet.save(docs_previews / "ui_all_screens.png")
        if extra_dir:
            sheet.save(extra_dir / "ui_all_screens.png")
        print(f"Exported {len(SCENARIOS)} crisp e-ink PNG previews + ui_all_screens.png")


if __name__ == "__main__":
    main()
