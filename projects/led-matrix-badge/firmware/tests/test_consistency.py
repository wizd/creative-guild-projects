#!/usr/bin/env python3
"""硬件文件 ↔ 固件的一致性检查，只用标准库：python3 tests/test_consistency.py"""
import csv
import math
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hardware/scripts"))
from parts import CIRCUIT, PARTS
from sexpr import find, findall, loads

# ESP32-C3-MINI-1 模组引脚号 → GPIO（datasheet v2.3 图 3-1）
GPIO = {"12": 0, "13": 1, "5": 2, "6": 3, "18": 4, "19": 5, "20": 6, "21": 7, "22": 8, "23": 9, "16": 10, "26": 18, "27": 19, "30": 20, "31": 21}
PIN_NETS = {"PIN_BAT": "BAT_ADC", "PIN_LED": "LED_DATA", "PIN_BTN_MODE": "BTN_MODE", "PIN_SCL": "SCL", "PIN_SDA": "SDA",
            "PIN_BTN_BRT": "BTN_BRT", "PIN_LED_EN": "LED_EN"}


def read(name):
    with open(ROOT / "hardware/fab" / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


class Consistency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pcb = loads((ROOT / "hardware/kicad/led-badge.kicad_pcb").read_text())
        cls.fps = {next(p[2] for p in findall(f, "property") if p[1] == "Reference"): f for f in findall(cls.pcb, "footprint")}
        cls.x0, cls.y0 = 100.0, 80.0

    def test_firmware_pins_match_pcb(self):
        src = (ROOT / "firmware/src/main.cpp").read_text()
        pins = dict(re.findall(r"(PIN_\w+) = (\d+)", src))
        self.assertEqual(set(pins), set(PIN_NETS))
        nets = {GPIO[p[1]]: find(p, "net")[2].lstrip("/") for p in findall(self.fps["U1"], "pad") if p[1] in GPIO and find(p, "net")}
        for name, net in PIN_NETS.items():
            self.assertEqual(nets[int(pins[name])], net, name)
        self.assertLessEqual(int(pins["PIN_BTN_MODE"]), 5, "深睡唤醒只支持 GPIO0–5")

    def test_led_chain_matches_firmware(self):
        code = '#include "frame.h"\n#include <cstdio>\nint main(){for(int i=0;i<64;i++)printf("%d ",badge::chainToPixel(i));}'
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.cpp").write_text(code)
            subprocess.run(["g++", "-std=c++17", "-I", ROOT / "firmware/lib/badge_core/src", f"{d}/a.cpp", "-o", f"{d}/a"], check=True)
            order = [int(v) for v in subprocess.check_output([f"{d}/a"]).split()]
        pads = {}
        for i, px in enumerate(order):
            fp = self.fps[f"D{i + 1}"]
            at = find(fp, "at")
            self.assertAlmostEqual(float(at[1]) - self.x0, 7.5 + 5 * (px % 8), msg=f"D{i + 1}")
            self.assertAlmostEqual(float(at[2]) - self.y0, 5.8 + 5 * (px // 8), msg=f"D{i + 1}")
            self.assertEqual(find(fp, "layer")[1], "F.Cu")
            pads[i] = {p[1]: find(p, "net")[2] for p in findall(fp, "pad") if find(p, "net")}
        for i in range(63):   # 每颗 DOUT（1）接下一颗 DIN（3）
            self.assertEqual(pads[i]["1"], pads[i + 1]["3"], f"D{i + 1} → D{i + 2}")
        self.assertEqual({(p["2"], p["4"]) for p in pads.values()}, {(pads[0]["2"], pads[0]["4"])})

    def test_imu_axes_match_firmware(self):
        """固件假定：正面看 IMU 的 +X 朝左、+Y 朝上（1 脚在封装 -X/+Y 角，18 脚在 +X 侧，6 脚在 -Y 侧）。"""
        fp = self.fps["U2"]
        a = math.radians(float((find(fp, "at") + ["0"])[3]))
        pos = {}
        for p in findall(fp, "pad"):
            x, y = float(find(p, "at")[1]), float(find(p, "at")[2])
            pos[p[1]] = (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))
        self.assertLess(pos["18"][0], pos["1"][0])
        self.assertLess(pos["1"][1], pos["6"][1])
        self.assertIn("gx = ax, gy = ay;", (ROOT / "firmware/src/main.cpp").read_text())

    def test_board_is_50mm_square(self):
        pts = []
        for kind in ("gr_line", "gr_arc"):
            for g in findall(self.pcb, kind):
                if find(g, "layer")[1] == "Edge.Cuts":
                    pts += [tuple(map(float, find(g, k)[1:3])) for k in ("start", "end")]
        for axis in (0, 1):
            v = [p[axis] for p in pts]
            self.assertAlmostEqual(max(v) - min(v), 50.0)

    def test_bom_and_cpl_agree(self):
        bom, cpl = read("bom.csv"), {r["Designator"]: r for r in read("cpl.csv")}
        refs = [r for row in bom for r in row["Designator"].split(",")]
        self.assertEqual(len(refs), len(set(refs)))
        self.assertEqual(set(refs), set(cpl))
        want = {r for r, k, *_ in CIRCUIT if PARTS[k][4]} | {f"D{i + 1}" for i in range(64)}
        self.assertEqual(set(refs), want)
        for row in bom:
            self.assertRegex(row["LCSC Part #"], r"^C\d+$")
        for ref, row in cpl.items():
            layer = "Top" if find(self.fps[ref], "layer")[1] == "F.Cu" else "Bottom"
            self.assertEqual(row["Layer"], layer, ref)
            self.assertTrue(0 < float(row["Mid X"][:-2]) < 50 and 0 < float(row["Mid Y"][:-2]) < 50, ref)

    def test_gerber_archive_complete(self):
        names = zipfile.ZipFile(ROOT / "hardware/fab/gerber.zip").namelist()
        for ext in ("gtl", "gbl", "gts", "gbs", "gtp", "gbp", "gto", "gbo", "gm1", "PTH.drl", "NPTH.drl"):
            self.assertTrue(any(n.endswith(ext) for n in names), ext)


if __name__ == "__main__":
    unittest.main()
