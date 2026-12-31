#!/usr/bin/env python3
"""把 test_ui 输出的 PPM 转成 PNG。用法：ppm_to_png.py <PPM 目录> <输出目录>（需要 Pillow）"""
import sys
from pathlib import Path

from PIL import Image

out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for ppm in sorted(Path(sys.argv[1]).glob("*.ppm")):
    Image.open(ppm).save(out / f"device-{ppm.stem}.png")
