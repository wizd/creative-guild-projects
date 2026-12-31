#!/usr/bin/env python3
"""由 parts.py 生成 KiCad 9 原理图、工程文件与 ESP32-C3-MINI-1 符号库。

用法：gen_sch.py <hardware 目录>；需要环境变量 KICAD9_SYMBOL_DIR。
"""
import copy
import json
import os
import sys
import uuid
from pathlib import Path

from parts import CIRCUIT, PARTS, N, led_net
from sexpr import Q, dumps, find, findall, loads

HW = Path(sys.argv[1]).resolve()
SYMDIR = Path(os.environ["KICAD9_SYMBOL_DIR"])
NS = uuid.UUID("6de9f715-2026-4231-8000-000000000001")
ROOT = str(uuid.uuid5(NS, "root"))


def uid(*key):
    return ["uuid", Q(uuid.uuid5(NS, "/".join(map(str, key))))]


def font(size=1.27, hide=False, justify=None):
    e = ["effects", ["font", ["size", str(size), str(size)]]]
    if justify:
        e.append(["justify", justify])
    if hide:
        e.append(["hide", "yes"])
    return e


def esp_symbol():
    """官方引脚表（ESP32-C3-MINI-1 datasheet v2.3 图 3-1）。"""
    left = [("3V3", 3, "power_in"), ("EN", 8, "input"), None, ("IO2", 5, "bidirectional"), ("IO3", 6, "bidirectional"),
            ("IO0", 12, "bidirectional"), ("IO1", 13, "bidirectional"), ("IO10", 16, "bidirectional")]
    right = [("IO4", 18, "bidirectional"), ("IO5", 19, "bidirectional"), ("IO6", 20, "bidirectional"), ("IO7", 21, "bidirectional"),
             ("IO8", 22, "bidirectional"), ("IO9", 23, "bidirectional"), ("IO18/USB_D-", 26, "bidirectional"),
             ("IO19/USB_D+", 27, "bidirectional"), ("IO20/RXD0", 30, "bidirectional"), ("IO21/TXD0", 31, "bidirectional")]
    gnd = [1, 2, 11, 14, *range(36, 54)]
    nc = [4, 7, 9, 10, 15, 17, 24, 25, 28, 29, 32, 33, 34, 35]

    def pin(name, num, typ, x, y, a, length=2.54, hide=False):
        p = ["pin", typ, "line", ["at", str(x), str(y), str(a)], ["length", str(length)]]
        if hide:
            p.append(["hide", "yes"])
        return p + [["name", Q(name), font()], ["number", Q(num), font()]]

    pins = [pin(*t, -20.32, 15.24 - 2.54 * i, 0) for i, t in enumerate(left) if t]
    pins += [pin(*t, 20.32, 15.24 - 2.54 * i, 180) for i, t in enumerate(right)]
    pins += [pin("GND", g, "power_in" if i == 0 else "passive", 0, -20.32, 90, hide=i > 0) for i, g in enumerate(gnd)]
    pins += [pin("NC", n, "no_connect", -17.78 + 2.54 * i, 17.78, 270, 0, True) for i, n in enumerate(nc)]
    name = "ESP32-C3-MINI-1"
    rect = ["rectangle", ["start", "-17.78", "17.78"], ["end", "17.78", "-17.78"],
            ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]]
    props = [("Reference", "U", 19.05, False), ("Value", name, -22.86, False), ("Footprint", "badge:" + name, 0, True),
             ("Datasheet", "https://www.espressif.com/sites/default/files/documentation/esp32-c3-mini-1_datasheet_en.pdf", 0, True),
             ("Description", "ESP32-C3 WiFi+BLE5 module, PCB antenna", 0, True)]
    return ["symbol", Q(name), ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            *[["property", Q(k), Q(v), ["at", "-17.78" if not h else "0", str(y), "0"], font(hide=h, justify=None if h else "left")]
              for k, v, y, h in props],
            ["symbol", Q(name + "_0_1"), rect], ["symbol", Q(name + "_1_1"), *pins]]


_libs = {}


def load_symbol(lib, name):
    """返回展平（消除 extends）后的符号定义。"""
    if lib == "badge":
        return esp_symbol()
    if lib not in _libs:
        tree = loads((SYMDIR / f"{lib}.kicad_sym").read_text())
        _libs[lib] = {s[1]: s for s in findall(tree, "symbol")}
    sym = copy.deepcopy(_libs[lib][name])
    ext = find(sym, "extends")
    if not ext:
        return sym
    base = load_symbol(lib, ext[1])
    own = {p[1]: p for p in findall(sym, "property")}
    out = ["symbol", Q(name)]
    for c in base[2:]:
        if isinstance(c, list) and c[0] == "property":
            c = own.pop(c[1], c)
        elif isinstance(c, list) and c[0] == "symbol":
            c[1] = Q(c[1].replace(ext[1], name, 1))
        out.append(c)
    return out[:2] + list(own.values()) + out[2:]


def pins_of(sym):
    for unit in findall(sym, "symbol"):
        for p in findall(unit, "pin"):
            at = find(p, "at")
            yield find(p, "number")[1], p[1], float(at[1]), float(at[2]), int(float(at[3]))


body, lib_symbols = [], {}


def place(ref, part, xy):
    lib, name, fp, value, lcsc, mpn, *_ = PARTS[part]
    key = f"{lib}:{name}"
    if key not in lib_symbols:
        s = load_symbol(lib, name)
        s[1] = Q(key)
        lib_symbols[key] = s
    sym = lib_symbols[key]
    x, y = xy
    assert all(abs(v / 1.27 - round(v / 1.27)) < 1e-6 for v in xy), f"{ref} 不在 1.27mm 网格上"
    onbom = "no" if lcsc is None else "yes"
    libp = {p[1]: p for p in findall(sym, "property")}
    s = ["symbol", ["lib_id", Q(key)], ["at", f"{x:g}", f"{y:g}", "0"], ["unit", "1"], ["exclude_from_sim", "no"],
         ["in_bom", onbom], ["on_board", "yes"], ["dnp", "no"], uid("sym", ref)]
    for k in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
        src = libp.get(k)
        val = {"Reference": ref, "Value": value, "Footprint": fp}.get(k, src[2] if src else "")
        at = find(src, "at") if src else ["at", "0", "0", "0"]
        eff = copy.deepcopy(find(src, "effects")) if src else font(hide=True)
        if k in ("Footprint", "Datasheet", "Description"):
            eff = font(hide=True)
        s.append(["property", Q(k), Q(val), ["at", f"{x + float(at[1]):g}", f"{y - float(at[2]):g}", at[3]], eff])
    if lcsc:
        for k, v in (("LCSC", lcsc), ("MPN", mpn)):
            s.append(["property", Q(k), Q(v), ["at", f"{x:g}", f"{y:g}", "0"], font(hide=True)])
    pins = list(pins_of(sym))
    s += [["pin", Q(n), uid("pin", ref, n)] for n, *_ in pins]
    s.append(["instances", ["project", Q("led-badge"), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", "1"]]]])
    body.append(s)
    return {n: (round(x + px, 4), round(y - py, 4), a, t) for n, t, px, py, a in pins}


def label(net, x, y, pin_angle):
    ang = {0: 180, 180: 0, 270: 90, 90: 270}[pin_angle]
    body.append(["global_label", Q(net), ["shape", "passive"], ["at", f"{x:g}", f"{y:g}", str(ang)],
                 font(1.0, justify="right" if ang in (180, 270) else "left"), uid("lbl", net, x, y)])


def wire(x1, y1, x2, y2):
    body.append(["wire", ["pts", ["xy", f"{x1:g}", f"{y1:g}"], ["xy", f"{x2:g}", f"{y2:g}"]],
                 ["stroke", ["width", "0"], ["type", "default"]], uid("wire", x1, y1, x2, y2)])


def junction(x, y):
    body.append(["junction", ["at", f"{x:g}", f"{y:g}"], ["diameter", "0"], ["color", "0", "0", "0", "0"], uid("junc", x, y)])


def text(t, x, y, size=2.5):
    body.append(["text", Q(t), ["exclude_from_sim", "no"], ["at", f"{x:g}", f"{y:g}", "0"], font(size, justify="left"), uid("txt", t)])


for ref, part, nets, xy in CIRCUIT:
    done = {}
    for num, (x, y, a, typ) in place(ref, part, xy).items():
        net = nets.get(num)
        if (x, y) in done:
            assert done[(x, y)] == net, f"{ref}.{num}: 重叠引脚的网络不一致"
            continue
        done[(x, y)] = net
        if net:
            label(net, x, y, a)
        elif typ != "no_connect":
            body.append(["no_connect", ["at", f"{x:g}", f"{y:g}"], uid("nc", ref, num)])
    assert set(nets) <= {n for n, *_ in pins_of(lib_symbols[":".join(PARTS[part][:2])])}, f"{ref}: 引脚号写错"

# LED 矩阵：每行 8 颗，按灯链顺序从左到右；电源轨与地轨用整行导线。
X0, Y0, DX, DY = 38.1, 50.8, 30.48, 35.56
prev = None
for i in range(N * N):
    k, c = divmod(i, N)
    p = place(f"D{i + 1}", "LED", (X0 + DX * c, Y0 + DY * k))
    if c == 0:
        label(led_net(i), *p["3"][:3])
        label("VLED", p["4"][0], p["4"][1], 270)
        label("GND", p["2"][0], p["2"][1], 90)
    else:
        wire(prev["1"][0], prev["1"][1], p["3"][0], p["3"][1])
        for pin in ("4", "2"):
            wire(prev[pin][0], prev[pin][1], p[pin][0], p[pin][1])
            junction(prev[pin][0], prev[pin][1])
    if c == N - 1:
        x, y, a, _ = p["1"]
        if i < N * N - 1:
            label(led_net(i + 1), x, y, a)
        else:
            body.append(["no_connect", ["at", f"{x:g}", f"{y:g}"], uid("nc", "last")])
    prev = p

# PWR_FLAG：告诉 ERC 这些网络由连接器 / 二极管 / MOS 供电
PARTS["FLAG"] = ("power", "PWR_FLAG", "", "PWR_FLAG", None, None, 0, False, 0)
for j, net in enumerate(["VBUS", "GND", "SYS", "VLED"]):
    x, y, a, _ = place(f"#FLG0{j + 1}", "FLAG", (490.22 + 15.24 * j, 353.06))["1"]
    label(net, x, y, 90)

for t, x, y in [("LED 矩阵 8×8（灯链 D1→D64，D1 在正面左下角，蛇形向上）", 30, 25), ("USB-C 输入 / ESD", 315, 25),
                ("充电 120 mA（R3=10k）与电池", 432, 25), ("电源路径：有 USB 走 D66，无 USB 走 Q1；3.3 V LDO", 325, 104),
                ("灯板供电开关（LED_EN=1 开灯，缓启动）", 325, 139), ("MCU / 按键 / 电量检测", 325, 190),
                ("重力传感器 (I2C 0x68)", 325, 277), ("测试点 / 别针孔 / 电源标志", 325, 340), ("LED 去耦", 30, 340)]:
    text(t, x, y)

title = ["title_block", ["title", Q("LED Matrix Badge 8x8")], ["date", Q("2026-12-31")], ["rev", Q("1.0")], ["company", Q("MIT License")]]
sch = ["kicad_sch", ["version", "20250114"], ["generator", Q("led_badge_gen")], ["generator_version", Q("9.0")], uid("root"),
       ["paper", Q("A2")], title, ["lib_symbols", *lib_symbols.values()], *body,
       ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]
K = HW / "kicad"
(K / "led-badge.kicad_sch").write_text(dumps(sch) + "\n")
esp = esp_symbol()
(HW / "lib/badge.kicad_sym").write_text(dumps(["kicad_symbol_lib", ["version", "20241209"], ["generator", Q("led_badge_gen")],
                                               ["generator_version", Q("9.0")], esp]) + "\n")
(K / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "badge")(type "KiCad")(uri "${KIPRJMOD}/../lib/badge.kicad_sym")(options "")(descr ""))\n)\n')
(K / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "badge")(type "KiCad")(uri "${KIPRJMOD}/../lib/badge.pretty")(options "")(descr ""))\n)\n')

# min_resolved_spokes 取 1：每个焊盘都有实体走线相连，铺铜散热辐条只是额外加粗
# 设计规则取嘉立创 2 层板常规能力并留余量
rules = {"min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.3,
         "min_via_annular_width": 0.1, "min_hole_to_hole": 0.25, "min_hole_clearance": 0.2, "min_copper_edge_clearance": 0.25,
         "min_silk_clearance": 0.0, "min_resolved_spokes": 1, "min_text_height": 0.7, "min_text_thickness": 0.1}


def netclass(name, clr, w, prio):
    return {"name": name, "clearance": clr, "track_width": w, "via_diameter": 0.6, "via_drill": 0.3, "priority": prio,
            "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.15, "wire_width": 6,
            "bus_width": 12, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}


pro = {"board": {"design_settings": {"rules": rules, "defaults": {}, "rule_severities": {}}},
       "erc": {"rule_severities": {}}, "meta": {"filename": "led-badge.kicad_pro", "version": 3},
       "net_settings": {"classes": [netclass("Default", 0.13, 0.15, 2147483647), netclass("Power", 0.13, 0.3, 0)],
                        "meta": {"version": 4},
                        "netclass_patterns": [{"netclass": "Power", "pattern": n} for n in ("VBUS", "VBAT", "SYS", "VLED", "+3V3")]},
       "sheets": [[ROOT, "Root"]], "schematic": {}, "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []}}
(K / "led-badge.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n")
print(f"原理图：{len(CIRCUIT) + N * N} 个器件")
