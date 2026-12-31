"""Draws docs/images/wiring.svg: how to build the clock from modules on a breadboard."""
from pathlib import Path

RED, BLACK = "#c8391f", "#333"
MCU = (420, 60, 200, 520)
pin_y = {}
out = []


def text(x, y, s, size=15, anchor="start", weight=400, fill="#22201d"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>')


def box(x, y, w, h, title, sub=""):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="#8a8177" stroke-width="1.5"/>')
    text(x + w / 2, y + 24, title, 16, "middle", 700)
    if sub:
        text(x + w / 2, y + 42, sub, 12, "middle", fill="#6f6860")


def pad(x, y):
    out.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#d9b45b" stroke="#8a6d1f"/>')


def link(x0, y0, x1, y1, lane, color):
    out.append(f'<path d="M{x0} {y0}H{lane}V{y1}H{x1}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>')


x, y, w, h = MCU
box(x, y, w, h, "ESP32-C3 开发板", "或本项目 PCB 上的模组")
left = ["GND", "3V3", "IO7", "IO6", "IO3", "IO4", "IO5"]
right = ["5V", "IO20", "GND ", "IO10", "IO0"]
for i, name in enumerate(left):
    pin_y[name] = y + 110 + i * 60
    pad(x, pin_y[name]); text(x + 14, pin_y[name] + 5, name)
for i, name in enumerate(right):
    pin_y[name] = y + 90 + i * 90
    pad(x + w, pin_y[name]); text(x + w - 14, pin_y[name] + 5, name.strip(), anchor="end")

box(40, 60, 190, 220, "0.96 寸 OLED", "SSD1306 / I2C 0x3C")
for i, (name, pin, lane, color) in enumerate([("GND", "GND", 330, BLACK), ("VCC", "3V3", 310, RED),
                                              ("SCL", "IO7", 290, "#2b6cb0"), ("SDA", "IO6", 270, "#2f855a")]):
    py = 60 + 80 + i * 38
    pad(230, py); text(216, py + 5, name, anchor="end"); link(230, py, x, pin_y[pin], lane, color)
box(40, 330, 190, 250, "EC11 编码器", "A / B / SW 均低电平有效")
for i, (name, pin, lane, color) in enumerate([("C、SW- 接 GND", "GND", 370, BLACK), ("A (CLK)", "IO3", 310, "#b7791f"),
                                              ("B (DT)", "IO4", 330, "#805ad5"), ("SW+", "IO5", 350, "#00838f")]):
    py = 330 + 85 + i * 42
    pad(230, py); text(216, py + 5, name, 14, "end"); link(230, py, x, pin_y[pin], lane, color)

box(810, 60, 210, 210, "WS2812B ×4", "DOUT 依次串到下一颗 DIN")
for i, (name, pin, lane, color) in enumerate([("5V", "5V", 700, RED), ("DIN（串 100Ω）", "IO20", 720, "#2f855a"),
                                              ("GND", "GND ", 740, BLACK)]):
    py = 60 + 85 + i * 45
    pad(810, py); text(824, py + 5, name); link(x + w, pin_y[pin], 810, py, lane, color)
box(810, 310, 210, 130, "无源蜂鸣器", "经 NMOS / S8050 低端驱动")
pad(810, 385); text(824, 390, "栅极 / 基极（1kΩ）", 14); link(x + w, pin_y["IO10"], 810, 385, 720, "#b7791f")
text(824, 418, "蜂鸣器另一端接 5V", 13, fill="#6f6860")
box(810, 480, 210, 100, "锂电池采样（可选）", "BAT+ 经 1M / 1M 分压")
pad(810, 550); text(824, 555, "中点"); link(x + w, pin_y["IO0"], 810, 550, 700, "#2b6cb0")

svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 640" width="1060" height="640" '
       'font-family="Noto Sans CJK SC,Microsoft YaHei,WenQuanYi Zen Hei,sans-serif"><rect width="1060" height="640" fill="#f4f1ec"/>'
       + "\n".join(out) + '</svg>\n')
(Path(__file__).parent / "images/wiring.svg").write_text(svg, encoding="utf-8")
