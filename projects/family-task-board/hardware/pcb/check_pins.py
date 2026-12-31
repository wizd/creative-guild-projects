#!/usr/bin/env python3
"""核对原理图与固件的引脚：从原理图导出网表，和 Kconfig 默认值逐个比较。

用法：python3 check_pins.py   （需要 kicad-cli；可用环境变量 KICAD_CLI 指定路径）
"""
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
KCONFIG = HERE.parent / "firmware/main/Kconfig.projbuild"

# 固件选项 → 该网络上除开发板外还必须接到的（元件, 引脚名）
EXPECTED = {
    "SCK": {("DS1", "SCK"), ("DS1", "T_CLK")},
    "MOSI": {("DS1", "SDI(MOSI)"), ("DS1", "T_DIN")},
    "MISO": {("DS1", "T_DO")},
    "LCD_CS": {("DS1", "CS")},
    "LCD_DC": {("DS1", "DC/RS")},
    "LCD_RST": {("DS1", "RESET")},
    "LCD_BL": {("Q1", "G"), ("R1", "2")},
    "TOUCH_CS": {("DS1", "T_CS")},
    "TOUCH_IRQ": {("DS1", "T_IRQ"), ("R2", "2")},
}
# 不经过 GPIO 的连接
POWER = [
    {("DS1", "VCC"), ("U1", "5V"), ("C1", "1")},
    {("DS1", "GND"), ("U1", "GND"), ("C1", "2")},
    {("DS1", "LED"), ("Q1", "D")},
    {("U1", "3V3"), ("Q1", "S"), ("R1", "1"), ("R2", "1")},
]


def nets() -> list[set[tuple[str, str]]]:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "net.xml"
        cli = os.environ.get("KICAD_CLI", "kicad-cli")
        command = [cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", out, HERE / "family_board.kicad_sch"]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        root = ET.parse(out).getroot()
    result = []
    for net in root.iter("net"):
        nodes = set()
        for node in net.iter("node"):
            name = node.get("pinfunction") or node.get("pin")
            # 同名引脚有多个时，KiCad 会加上 _引脚号 后缀
            nodes.add((node.get("ref"), re.sub(r"_(J\d-)?\d+$", "", name)))
        result.append(nodes)
    return result


def main() -> int:
    pins = dict(re.findall(r"config BOARD_PIN_(\w+)\n(?:.*\n)*?\s+default (\d+)", KCONFIG.read_text()))
    all_nets = nets()
    errors = []
    if len(set(pins.values())) != len(pins):
        errors.append(f"有引脚重复使用：{pins}")
    for name, others in EXPECTED.items():
        want = others | {("U1", f"GPIO{pins[name]}")}
        if want not in all_nets:
            actual = next((n for n in all_nets if ("U1", f"GPIO{pins[name]}") in n), "未连接")
            errors.append(f"{name}：固件用 GPIO{pins[name]}，应接 {sorted(others)}，原理图是 {actual}")
    if pins["BUTTON"] != "0":
        errors.append("BOOT 键在开发板上固定接 GPIO0")
    errors += [f"电源/背光连接不对：{sorted(want)}" for want in POWER if want not in all_nets]
    if any(("DS1", "SDO(MISO)") in n and len(n) > 1 for n in all_nets):
        errors.append("屏幕 SDO 不应连接")
    for e in errors:
        print("错误：" + e)
    print(f"{len(EXPECTED) + len(POWER) + 2} 项连接，{len(errors)} 个问题")
    return bool(errors)


sys.exit(main())
