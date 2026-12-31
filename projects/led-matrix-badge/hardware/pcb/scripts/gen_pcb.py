#!/usr/bin/env python3
"""由网表生成 PCB。两步：

  gen_pcb.py place  <hardware> <网表> <router 输入>   布局 + 灯链与电源预布线，写出 router.cpp 的输入
  gen_pcb.py finish <hardware> <router 输出>          导入布线结果、缝合过孔、铺铜并保存

坐标系：正面看，板左上角为 (0,0)，x 向右，y 向下，单位 mm。
"""
import os
import sys
from itertools import pairwise
from pathlib import Path

import pcbnew
from parts import led_chain
from pcbnew import VECTOR2I, B_Cu, F_Cu, FromMM
from sexpr import find, findall, loads

SIZE, OX, OY = 50.0, 100.0, 80.0
PITCH, LX, LY = 5.0, 7.5, 5.8          # LED 间距与左上角第一颗的位置
ANT = (0.0, 44.45, 19.6, SIZE)         # 天线禁布区（所有层）

# 位号: (x, y, 角度, 面)。LED 与其去耦电容由公式给出。
PLACE = {
    "U1": (11.55, 41.4, 180, "B"),
    "C9": (3.6, 41.6, 270, "B"), "C8": (2.0, 41.4, 270, "B"), "R11": (3.6, 38.9, 90, "B"), "R14": (10.9, 31.9, 90, "B"),
    "R10": (3.6, 36.2, 90, "B"), "C10": (2.4, 35.4, 90, "B"),
    "R15": (5.2, 31.9, 90, "B"), "R16": (6.4, 31.9, 270, "B"), "C11": (7.6, 31.9, 270, "B"),
    "R17": (13.3, 31.9, 90, "B"), "R18": (12.1, 31.9, 90, "B"), "R9": (4.4, 40.25, 0, "F"),
    "R12": (14.5, 31.9, 90, "B"), "R13": (15.7, 31.9, 90, "B"),
    "U2": (22.6, 34.4, 0, "B"),
    "C12": (23.0, 38.0, 180, "B"), "C14": (19.0, 36.0, 270, "B"), "C13": (22.0, 30.9, 0, "B"), "C15": (25.2, 38.0, 180, "B"),
    "U3": (31.2, 34.4, 180, "B"),
    "R3": (28.6, 38.1, 0, "B"), "C1": (26.4, 32.4, 270, "B"), "C2": (36.2, 32.4, 90, "B"),
    "Q1": (38.6, 36.0, 90, "B"), "D66": (33.6, 41.0, 0, "B"), "R5": (36.0, 35.2, 90, "B"),
    "U5": (32.6, 44.4, 0, "B"), "R1": (35.4, 43.6, 90, "B"), "R2": (35.4, 46.0, 90, "B"),
    "U4": (22.3, 45.2, 0, "B"), "C3": (25.3, 45.2, 90, "B"), "C4": (21.6, 47.75, 0, "B"),
    "Q2": (28.6, 42.6, 90, "B"), "C5": (27.5, 46.9, 0, "B"), "R6": (29.5, 46.9, 0, "B"),
    "Q3": (21.4, 41.0, 0, "B"), "R7": (25.2, 39.4, 0, "B"), "R8": (18.9, 42.0, 90, "B"),
    "C6": (25.1, 41.3, 0, "B"), "C7": (28.6, 45.7, 0, "B"),
    "J1": (41.5, 46.35, 0, "B"), "J2": (45.4, 35.8, 180, "B"),
    "SW1": (24.5, 46.5, 0, "F"), "SW2": (32.6, 46.5, 0, "F"),
    "D65": (48.3, 45.6, 90, "F"), "R4": (48.3, 42.4, 90, "F"),
    "H1": (15.0, 2.0, 0, "F"), "H2": (35.0, 2.0, 0, "F"),
    "TP1": (24.4, 48.7, 0, "B"), "TP2": (26.5, 48.7, 0, "B"), "TP3": (2.6, 32.9, 0, "B"),
}
for i, (r, c, a) in enumerate(led_chain()):
    PLACE[f"D{i + 1}"] = (LX + PITCH * c, LY + PITCH * r, a, "F")
for i in range(16):
    PLACE[f"C{16 + i}"] = (LX + PITCH / 2 + 2 * PITCH * (i % 4), LY + PITCH / 2 + 2 * PITCH * (i // 4), 0, "F")


def pt(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


def track(b, net, layer, w, *pts):
    for p, q in pairwise(pts):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pt(*p)), t.SetEnd(pt(*q)), t.SetWidth(FromMM(w)), t.SetLayer(layer), t.SetNet(net)
        b.Add(t)


def via(b, net, x, y, d=0.6, h=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pt(x, y)), v.SetWidth(FromMM(d)), v.SetDrill(FromMM(h)), v.SetNet(net)
    b.Add(v)


def polygon(z, pts):
    o = z.Outline()
    o.NewOutline()
    for p in pts:
        o.Append(pt(*p))


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def zone(b, net, layer, pts, prio, clr=0.2):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer), z.SetNet(net), polygon(z, pts)
    z.SetAssignedPriority(prio), z.SetLocalClearance(FromMM(clr)), z.SetMinThickness(FromMM(0.2))
    z.SetThermalReliefGap(FromMM(0.2)), z.SetThermalReliefSpokeWidth(FromMM(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)


def keepout(b, name, pts, tracks):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True), z.SetZoneName(name), z.SetLayerSet(pcbnew.LSET.AllCuMask()), polygon(z, pts)
    z.SetDoNotAllowCopperPour(True), z.SetDoNotAllowTracks(tracks), z.SetDoNotAllowVias(tracks)
    z.SetDoNotAllowPads(False), z.SetDoNotAllowFootprints(False)
    b.Add(z)


def outline(b, r=3.0):
    def shape(kind):
        s = pcbnew.PCB_SHAPE(b, kind)
        s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(FromMM(0.1))
        b.Add(s)
        return s
    m = SIZE
    for p, q in [((r, 0), (m - r, 0)), ((m, r), (m, m - r)), ((m - r, m), (r, m)), ((0, m - r), (0, r))]:
        s = shape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*p)), s.SetEnd(pt(*q))
    k = r * (1 - 2 ** -0.5)
    for a, mid, c in [((0, r), (k, k), (r, 0)), ((m - r, 0), (m - k, k), (m, r)),
                      ((m, m - r), (m - k, m - k), (m - r, m)), ((r, m), (k, m - k), (0, m - r))]:
        shape(pcbnew.SHAPE_T_ARC).SetArcGeometry(pt(*a), pt(*mid), pt(*c))


def text(b, s, x, y, layer, size=1.0, angle=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s), t.SetPosition(pt(x, y)), t.SetLayer(layer), t.SetMirrored(layer == pcbnew.B_SilkS)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))), t.SetTextThickness(FromMM(size * 0.15))
    t.SetTextAngleDegrees(angle)
    b.Add(t)


def dump(b, out):
    """把固定几何写给 router.cpp。"""
    mm = lambda v, o: round(pcbnew.ToMM(v) - o, 4)
    rows = [f"NET {n.GetNetCode()} {pcbnew.ToMM(n.GetNetClassSlow().GetTrackWidth()) / 2:.4f}"
            for n in b.GetNetInfo().NetsByNetcode().values() if n.GetNetCode() > 0]
    zones = list(b.Zones())
    for f in b.GetFootprints():
        zones += list(f.Zones())
        for p in f.Pads():
            q = p.GetPosition()
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                rows.append(f"HOLE {mm(q.x, OX)} {mm(q.y, OY)} {pcbnew.ToMM(p.GetDrillSizeX()) / 2}")
                continue
            mask = (1 if p.IsOnLayer(F_Cu) else 0) | (2 if p.IsOnLayer(B_Cu) else 0)
            r = p.GetBoundingBox()
            if mask:
                rows.append(f"PAD {p.GetNetCode()} {mask} {mm(r.GetLeft(), OX)} {mm(r.GetTop(), OY)} {mm(r.GetRight(), OX)} {mm(r.GetBottom(), OY)}")
    for t in b.GetTracks():
        s, e = t.GetStart(), t.GetEnd()
        if t.Type() == pcbnew.PCB_VIA_T:
            rows.append(f"VIA {t.GetNetCode()} {mm(s.x, OX)} {mm(s.y, OY)}")
        else:
            rows.append(f"SEG {t.GetNetCode()} {0 if t.GetLayer() == F_Cu else 1} {mm(s.x, OX)} {mm(s.y, OY)} {mm(e.x, OX)} {mm(e.y, OY)} {pcbnew.ToMM(t.GetWidth()) / 2}")
    for z in zones:
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
            r = z.GetBoundingBox()
            mask = (1 if z.IsOnLayer(F_Cu) else 0) | (2 if z.IsOnLayer(B_Cu) else 0)
            rows.append(f"KEEP {mask} {mm(r.GetLeft(), OX)} {mm(r.GetTop(), OY)} {mm(r.GetRight(), OX)} {mm(r.GetBottom(), OY)}")
    out.write_text("\n".join(rows) + "\n")


def place(hw, netlist, out):
    fpdir, tree = Path(os.environ["KICAD9_FOOTPRINT_DIR"]), loads(Path(netlist).read_text())
    path = hw / "kicad/led-badge.kicad_pcb"
    path.unlink(missing_ok=True)
    comps = []
    for c in findall(find(tree, "components"), "comp"):
        lib, name = find(c, "footprint")[1].split(":")
        base = hw / "lib" if lib == "badge" else fpdir
        comps.append((c, pcbnew.FootprintLoad(str(base / f"{lib}.pretty"), name)))
    b = pcbnew.CreateEmptyBoard()
    b.SetCopperLayerCount(2)
    tb = b.GetTitleBlock()
    tb.SetTitle("LED Matrix Badge 8x8"), tb.SetRevision("1.0"), tb.SetDate("2026-12-31"), tb.SetCompany("MIT License")
    b.GetDesignSettings().SetAuxOrigin(pt(0, SIZE))
    outline(b)

    nets, pinnet = {}, {}
    for n in findall(find(tree, "nets"), "net"):
        name = find(n, "name")[1]
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
        nets[name] = ni
        for node in findall(n, "node"):
            pinnet[find(node, "ref")[1], find(node, "pin")[1]] = ni

    for c, fp in comps:
        ref, fpid = find(c, "ref")[1], find(c, "footprint")[1]
        fp.SetFPIDAsString(fpid), fp.SetReference(ref), fp.SetValue(find(c, "value")[1])
        fp.SetPath(pcbnew.KIID_PATH("/" + find(c, "tstamps")[1]))
        fields = {f[1][1]: (f[2] if len(f) > 2 else "") for f in findall(find(c, "fields") or [], "field")}
        fields["Datasheet"] = (find(c, "datasheet") or ["", ""])[1]
        fields["Description"] = (find(c, "description") or ["", ""])[1]
        for k, v in fields.items():
            if k not in ("Footprint", "Reference", "Value"):
                fp.SetField(k, v)
                fp.GetFieldByName(k).SetVisible(False)
        x, y, a, side = PLACE[ref]
        b.Add(fp)
        fp.SetPosition(pt(x, y))
        if side == "B":
            fp.Flip(pt(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        # KiCad 背面封装以上下镜像为 0°；PLACE 里的角度按「左右翻面后」书写，故加 180°
        fp.SetOrientationDegrees(a + 180 if side == "B" else a)
        if any(find(p, "name")[1] == "exclude_from_bom" for p in findall(c, "property")):
            fp.SetExcludedFromBOM(True)
        for p in fp.Pads():
            if (ref, p.GetNumber()) in pinnet:
                p.SetNet(pinnet[ref, p.GetNumber()])
        # 位号丝印太密且正面影响观感：放到 Fab 层，装配靠 CPL 与装配图
        fp.Reference().SetLayer(pcbnew.B_Fab if side == "B" else pcbnew.F_Fab)
        fp.Value().SetVisible(False)

    gnd, vled = nets["GND"], nets["VLED"]
    # 灯链预布线（正面）：同行斜线直连，行末从外侧绕上去
    chain = led_chain()
    for i, (r, c, a) in enumerate(chain):
        x, y, s = LX + PITCH * c, LY + PITCH * r, 1 if a else -1
        via(b, gnd, x + s * 0.92, y - s * 1.5)
        track(b, gnd, F_Cu, 0.3, (x + s * 0.92, y - s * 0.55), (x + s * 0.92, y - s * 1.5))
        if i + 1 == len(chain):
            break
        net, (r2, *_), xo, yo = nets[f"LED_D{i + 1}"] if f"LED_D{i + 1}" in nets else pinnet[f"D{i + 1}", "1"], chain[i + 1], x + s * 0.92, y + s * 0.55
        if r2 == r:
            track(b, net, F_Cu, 0.2, (xo, yo), (x + s * 1.95, yo), (x + s * 3.05, y - s * 0.55), (x + s * 4.08, y - s * 0.55))
        else:
            # 上一行角度相反，DIN 与本颗 DOUT 同 x，在正上方 5 mm
            track(b, net, F_Cu, 0.2, (xo, yo), (x + s * 1.9, yo), (x + s * 1.9, yo - PITCH), (xo, yo - PITCH))
    for i in range(16):
        x, y, *_ = PLACE[f"C{16 + i}"]
        track(b, gnd, F_Cu, 0.3, (x + 0.48, y), (x + 1.3, y))
        via(b, gnd, x + 1.3, y)

    # VLED 梳状电源轨：奇数行 → 偶数行的间隙朝右开口，两侧 LED 的 VDD 都面向它；右侧竖母线汇总。
    # 最下面几行要给信号线留路，交给 router.cpp。
    bus = 46.4
    rails = [LY - 1.4] + [LY + PITCH * r + PITCH / 2 for r in (1, 3)]
    track(b, vled, F_Cu, 0.8, (bus, rails[0]), (bus, rails[-1]))
    for y in rails:
        track(b, vled, F_Cu, 0.5, (LX + 0.92, y), (bus, y))
    for r, c, a in chain:
        x, y, s = LX + PITCH * c, LY + PITCH * r, 1 if a else -1
        rail = min(rails, key=lambda v: abs(v - (y + s * PITCH / 2)))
        if r < 5:
            track(b, vled, F_Cu, 0.4, (x - s * 0.92, y + s * 0.55), (x - s * 0.92, rail))
    for i in range(12):                    # 去耦电容经 LED 本体下方的通道接到相邻电源轨
        x, y, *_ = PLACE[f"C{16 + i}"]
        rail = min(rails, key=lambda v: (abs(v - y), v))
        track(b, vled, F_Cu, 0.4, (x - 0.48, y), (x - 2.5, y), (x - 2.5, rail))

    # VLED 源头：Q2 漏极两侧各一个、上方一个换层过孔，经最下一行的电源轨和 x=27.5 的竖线并入上面的梳状轨
    for x, y in ((27.7, 43.2), (29.5, 43.2), (28.6, 42.25)):
        via(b, vled, x, y)
        track(b, vled, B_Cu, 0.5, (28.6, 43.5), (x, y))
        track(b, vled, F_Cu, 0.5, (x, y), (x, 42.4))
    track(b, vled, F_Cu, 0.5, (LX - 0.92, 42.4), (35.0, 42.4))
    track(b, vled, F_Cu, 0.5, (27.5, 42.4), (27.5, rails[-1]))
    for c in range(6):
        track(b, vled, F_Cu, 0.4, (LX + PITCH * c - 0.92, LY + PITCH * 7 + 0.55), (LX + PITCH * c - 0.92, 42.4))

    # 背面 GND 网格（上部三条行间隙 + 两侧竖母线），与铺铜重叠，只为减少布线器的工作量
    mids = [LY + PITCH * r + PITCH / 2 for r in (0, 2, 4)]
    for y in mids:
        track(b, gnd, B_Cu, 0.4, (4.0, y), (46.0, y))
    for x in (4.0, 46.0):
        track(b, gnd, B_Cu, 0.4, (x, mids[0]), (x, mids[-1]))
    for r, c, a in chain:
        x, y, s = LX + PITCH * c, LY + PITCH * r, 1 if a else -1
        if r < 6:
            track(b, gnd, B_Cu, 0.3, (x + s * 0.92, y - s * 1.5), (x + s * 0.92, y - s * PITCH / 2))

    x, y, *_ = PLACE["U3"]                 # TP4056 散热焊盘过孔
    for dx in (-0.7, 0, 0.7):
        for dy in (-1.1, 0):                # 下排避开正面 D11 的焊盘
            via(b, gnd, x + dx, y + dy)

    keepout(b, "ANTENNA", rect(*ANT), True)
    for ref in ("H1", "H2"):   # 别针是金属件，孔周约 1.2 mm 内不铺铜
        x, y, *_ = PLACE[ref]
        keepout(b, ref, rect(x - 2.3, 0, x + 2.3, y + 2.1), True)
    e = 0.4
    for i, r in enumerate((rect(0, 0, SIZE, 0.3), rect(0, SIZE - 0.3, SIZE, SIZE), rect(0, 0, 0.3, SIZE), rect(SIZE - 0.3, 0, SIZE, SIZE))):
        keepout(b, f"EDGE{i}", r, True)

    S = pcbnew.B_SilkS
    text(b, "LED BADGE v1.0  MIT", 25, 8.0, S, 1.4)
    text(b, "LiPo 3.7V 400mAh  max 36x25x5", 20, 14.0, S, 1.1)
    text(b, "BATTERY AREA - insulate with foam tape", 20, 17.0, S, 0.8)
    text(b, "CHECK POLARITY", 44.6, 26.4, S, 0.8)
    text(b, "+", 44.35, 28.6, S, 1.8), text(b, "-", 46.35, 28.6, S, 1.8)
    text(b, "GND/3V3", 30.4, 48.7, S, 0.8), text(b, "EN", 2.6, 31.1, S, 0.8)
    text(b, "MODE", 17.8, 46.5, pcbnew.F_SilkS, 1.0), text(b, "LIGHT", 40.6, 46.5, pcbnew.F_SilkS, 1.0)
    frame = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
    frame.SetStart(pt(2, 5)), frame.SetEnd(pt(38, 30)), frame.SetLayer(S), frame.SetWidth(FromMM(0.15))
    b.Add(frame)

    pcbnew.SaveBoard(str(path), b, True)  # True：不要用默认值覆盖 .kicad_pro
    b = pcbnew.LoadBoard(str(path))      # 重新载入以带上工程里的网络类
    dump(b, Path(out))
    # 铺铜最后才加，连通性全部由走线保证，铺铜只负责加粗
    gnd, vled, e = b.FindNet("GND"), b.FindNet("VLED"), 0.4
    zone(b, vled, F_Cu, rect(e, 4.1, SIZE - e, 42.75), 1)
    zone(b, vled, F_Cu, rect(26.5, 42.5, 30.7, 43.7), 2)
    zone(b, vled, B_Cu, rect(23.6, 39.9, 30.4, 46.4), 1)   # Q2 漏极 / C6 / C7 周围的换层铜皮
    for layer in (F_Cu, B_Cu):
        zone(b, gnd, layer, rect(e, e, SIZE - e, SIZE - e), 0)
    pcbnew.SaveBoard(str(path), b)
    print("布局完成，未布线连接数：", b.GetConnectivity().GetUnconnectedCount(False))


def stitch(b, net, step, limit):
    """在两层同网铺铜都完整覆盖的位置打过孔（不进焊盘、不靠近已有孔）。"""
    fills = {la: [z for z in b.Zones() if z.GetNetCode() == net.GetNetCode() and z.IsOnLayer(la)] for la in (F_Cu, B_Cu)}
    holes = [(t.GetPosition(), t.GetDrillValue() / 2) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    ring = [(0, 0)] + [(0.34 * i, 0.34 * j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
    added, n = 0, int(SIZE / step)
    for gx, gy in ((i, j) for i in range(1, n) for j in range(1, n)):
        x, y = gx * step, gy * step
        p = pt(x, y)
        if not all(any(z.HitTestFilledArea(la, pt(x + dx, y + dy), 0) for z in fills[la]) for la in fills for dx, dy in ring):
            continue
        if any((q - p).EuclideanNorm() < r + FromMM(0.15 + 0.35) for q, r in holes) or any(q.HitTest(p, FromMM(0.4)) for q in pads):
            continue
        via(b, net, x, y)
        holes.append((p, FromMM(0.15)))
        added += 1
        if added == limit:
            break
    return added


def finish(hw, routes):
    path = hw / "kicad/led-badge.kicad_pcb"
    b = pcbnew.LoadBoard(str(path))
    for row in Path(routes).read_text().splitlines():
        kind, net, *v = row.split()
        net, v = b.FindNet(int(net)), [float(x) for x in v]
        if kind == "VIA":
            via(b, net, *v)
        else:
            track(b, net, F_Cu if v[0] == 0 else B_Cu, v[5] * 2, (v[1], v[2]), (v[3], v[4]))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    count = {n: stitch(b, b.FindNet(n), step, limit) for n, step, limit in (("VLED", 0.7, 12), ("GND", 1.25, 400))}
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    pcbnew.SaveBoard(str(path), b)
    print("缝合过孔", count, "未连接", b.GetConnectivity().GetUnconnectedCount(False))


if __name__ == "__main__":
    hw = Path(sys.argv[2]).resolve()
    place(hw, sys.argv[3], sys.argv[4]) if sys.argv[1] == "place" else finish(hw, sys.argv[3])
