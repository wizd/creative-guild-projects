#!/usr/bin/env python3
"""Place the EnvMon board from the schematic netlist (KiCad 7 pcbnew).

gen_pcb.py place <netlist> <stock footprints dir> <out.kicad_pcb>   footprints, outline, zones
gen_pcb.py dsn   <board> <out.dsn>                                  export for freerouting
gen_pcb.py finish <board> <in.ses>                                  import routes, stitch, fill zones
"""
import math
import pathlib
import sys

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sexpr import find, findall, parse  # noqa: E402

W, H, OX, OY = 60.0, 45.0, 100.0, 60.0
MM = pcbnew.FromMM
F, B = pcbnew.F_Cu, pcbnew.B_Cu

# ref: (x, y, rotation) in board coordinates, origin top-left, y down
PLACE = {
    "U1": (52.3, 12.8, 0), "C5": (42.2, 8.9, 180), "C4": (41.9, 6.7, 180), "R4": (28.6, 36.9, 0),
    "R5": (40.6, 15.6, 180), "R6": (40.6, 17.3, 180),
    "J2": (3.6, 19.0, 270), "R8": (9.6, 20.4, 0), "R9": (9.6, 18.2, 0), "C16": (9.6, 22.7, 0), "C11": (9.9, 25.0, 0),
    "J3": (19.49, 4.0, 90), "JP1": (17.6, 7.8, 0), "JP2": (23.6, 7.8, 0), "C12": (28.6, 7.8, 0),
    "J1": (37.0, 41.35, 0), "U4": (37.0, 33.6, 90), "R1": (33.9, 34.6, 90), "R2": (40.1, 34.6, 90),
    "F1": (30.8, 34.2, 180), "C1": (31.6, 28.6, 0), "U2": (24.0, 30.6, 180), "C2": (18.0, 30.6, 270),
    "C3": (15.6, 30.6, 270),
    "SW1": (20.3, 41.2, 0), "SW2": (27.85, 41.2, 0), "R3": (22.4, 36.9, 0), "C6": (25.5, 36.9, 180),
    "U3": (8.2, 41.4, 180), "C7": (6.6, 38.4, 0), "C8": (9.7, 38.4, 180),
    "U5": (14.55, 41.6, 0), "C9": (15.0, 39.0, 0), "R7": (15.2, 36.9, 180), "C10": (18.4, 36.9, 0),
    "SW3": (43.9, 30.65, 0),
    "R11": (38.9, 22.0, 0), "C13": (38.9, 23.7, 0), "R12": (38.9, 25.4, 0), "C14": (38.9, 27.1, 0),
    "R13": (35.4, 22.0, 0), "C15": (35.4, 23.7, 0),
    "D1": (45.6, 24.4, 180), "R14": (45.6, 22.6, 0), "D2": (50.6, 24.4, 180), "R15": (50.6, 22.6, 0),
    "TP1": (12.0, 12.5, 0), "TP2": (15.5, 12.5, 0), "TP3": (19.0, 12.5, 0),
    "H1": (2.75, 2.75, 0), "H2": (57.25, 23.55, 0), "H3": (2.75, 42.25, 0), "H4": (57.4, 42.7, 0),
}
# milled slots that thermally decouple the BME280 corner from the rest of the board (x1, y1, x2, y2)
SLOTS = [(12.0, 37.2, 12.0, 43.6), (4.9, 36.4, 8.4, 36.4)]
SLOT_W = 1.0
OLED = (5.6, 2.0, 41.0, 35.5)


def pt(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


def line(board, x1, y1, x2, y2, layer, w=0.12):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1, y1))
    s.SetEnd(pt(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(MM(w))
    board.Add(s)


def arc(board, cx, cy, sx, sy, deg, layer, w):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetCenter(pt(cx, cy))
    s.SetStart(pt(sx, sy))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(deg, pcbnew.DEGREES_T))
    s.SetLayer(layer)
    s.SetWidth(MM(w))
    board.Add(s)


def text(board, s, x, y, size=0.8, layer=pcbnew.F_SilkS, rot=0, just=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pt(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(max(0.12, size * 0.15)))
    t.SetLayer(layer)
    t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
    t.SetHorizJustify([pcbnew.GR_TEXT_H_ALIGN_CENTER, pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT][just])
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)
    return t


def outline(board, r=2.0, r_ant=0.5):
    """Rounded rectangle; the top-right corner stays nearly square because the module antenna sits there."""
    e, w, q = pcbnew.Edge_Cuts, 0.1, r_ant
    line(board, r, 0, W - q, 0, e, w)
    line(board, W, q, W, H - r, e, w)
    line(board, W - r, H, r, H, e, w)
    line(board, 0, H - r, 0, r, e, w)
    arc(board, r, r, 0, r, 90, e, w)
    arc(board, W - q, q, W - q, 0, 90, e, w)
    arc(board, W - r, H - r, W, H - r, 90, e, w)
    arc(board, r, H - r, r, H, 90, e, w)
    h = SLOT_W / 2
    for x1, y1, x2, y2 in SLOTS:
        if x1 == x2:
            line(board, x1 - h, y1, x1 - h, y2, e, w)
            line(board, x1 + h, y1, x1 + h, y2, e, w)
            arc(board, x1, y1, x1 - h, y1, 180, e, w)
            arc(board, x1, y2, x1 + h, y2, 180, e, w)
        else:
            line(board, x1, y1 - h, x2, y1 - h, e, w)
            line(board, x1, y1 + h, x2, y1 + h, e, w)
            arc(board, x1, y1, x1, y1 + h, 180, e, w)
            arc(board, x2, y1, x2, y1 - h, 180, e, w)


def zone(board, net, layers, pts, prio=0, keepout=None, name=""):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()
    for la in layers:
        ls.AddLayer(la)
    z.SetLayerSet(ls)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        ch.Append(pt(x, y))
    ch.SetClosed(True)
    z.AddPolygon(ch)
    z.SetZoneName(name)
    if keepout is not None:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowTracks("tracks" in keepout)
        z.SetDoNotAllowVias("vias" in keepout)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(board.FindNet(net))
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(MM(0.2))
        z.SetMinThickness(MM(0.2))
        z.SetThermalReliefGap(MM(0.25))
        z.SetThermalReliefSpokeWidth(MM(0.35))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
    return z


def bbox(item, m=0.0):
    b = item.GetBoundingBox()
    return (pcbnew.ToMM(b.GetLeft()) - OX - m, pcbnew.ToMM(b.GetTop()) - OY - m,
            pcbnew.ToMM(b.GetRight()) - OX + m, pcbnew.ToMM(b.GetBottom()) - OY + m)


def hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def place_refs(board, fixed):
    """Greedy reference-designator placement that avoids pads, bodies, slots and other text."""
    busy = list(fixed)
    fps = sorted(board.GetFootprints(), key=lambda f: f.GetReference())
    for fp in fps:
        busy += [bbox(p, 0.1) for p in fp.Pads()]
    body = {}
    for fp in fps:
        c = fp.GetCourtyard(F).BBox()
        body[fp.GetReference()] = (pcbnew.ToMM(c.GetLeft()) - OX, pcbnew.ToMM(c.GetTop()) - OY,
                                   pcbnew.ToMM(c.GetRight()) - OX, pcbnew.ToMM(c.GetBottom()) - OY)
    skipped = []
    for fp in fps:
        ref = fp.GetReference()
        t = fp.Reference()
        t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        t.SetTextThickness(MM(0.13))
        if ref[0] == "H" or ref.startswith("TP"):
            t.SetVisible(False)
            continue
        x1, y1, x2, y2 = body[ref]
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        w = 0.72 * len(ref) + 0.1
        others = [b for r, b in body.items() if r != ref and not r.startswith("TP")]
        best = None
        cands = [(x2 + w / 2 + 0.1, cy, 0), (x1 - w / 2 - 0.1, cy, 0), (cx, y1 - 0.45, 0), (cx, y2 + 0.45, 0),
                 (x1 - 0.5, cy, 90), (x2 + 0.5, cy, 90)]
        cands += [(cx + dx, yy, 0) for dx in (-2, -1, 1, 2) for yy in (y1 - 0.45, y2 + 0.45)]
        if ref in ("U1", "U2", "SW1", "SW2", "SW3", "J1", "J2"):
            cands = [(cx, cy, 0), (cx, cy - 2, 0), (cx, cy + 2, 0)] + cands
        for px, py, rot in cands:
            t.SetPosition(pt(px, py))
            t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
            t.SetKeepUpright(True)
            bb = bbox(t)
            if bb[0] < 0.4 or bb[1] < 0.4 or bb[2] > W - 0.4 or bb[3] > H - 0.4:
                continue
            if any(hit(bb, o) for o in busy) or any(hit(bb, o) for o in others):
                continue
            best = bb
            break
        if best:
            busy.append(best)
        else:
            t.SetLayer(pcbnew.F_Fab)
            t.SetPosition(pt(cx, cy))
            skipped.append(ref)
    print("refs moved to F.Fab (no silk room):", skipped)


def do_place(netfile, stock, out):
    net = parse(open(netfile, encoding="utf-8").read())
    board = pcbnew.NewBoard(out)
    ds = board.GetDesignSettings()
    ds.SetAuxOrigin(pt(0, H))
    tb = board.GetTitleBlock()
    tb.SetTitle("EnvMon - ESP32-S3 environment monitor")
    tb.SetRevision("1.0")
    tb.SetDate("2026-12-31")
    tb.SetComment(0, "MIT License")

    pin_net = {}
    for n in findall(find(net, "nets"), "net"):
        name = str(find(n, "name")[1])
        board.Add(pcbnew.NETINFO_ITEM(board, name))
        for node in findall(n, "node"):
            pin_net[(str(find(node, "ref")[1]), str(find(node, "pin")[1]))] = name
    nets = board.GetNetsByName()

    for comp in findall(find(net, "components"), "comp"):
        ref = str(find(comp, "ref")[1])
        lib, name = str(find(comp, "footprint")[1]).split(":")
        libdir = HERE.parent / "lib/envmon.pretty" if lib == "envmon" else pathlib.Path(stock) / f"{lib}.pretty"
        fp = pcbnew.FootprintLoad(str(libdir), name)
        assert fp, f"{lib}:{name}"
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(str(find(comp, "value")[1]))
        fp.Value().SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH("/" + str(find(comp, "tstamps")[1])))
        for f_ in findall(find(comp, "fields") or [], "field"):
            fp.SetProperty(str(find(f_, "name")[1]), str(f_[2]))
        x, y, rot = PLACE[ref]
        board.Add(fp)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        for p in fp.Pads():
            n = pin_net.get((ref, p.GetNumber()))
            if n:
                p.SetNet(nets[n])
                if ref == "J1" and n == "GND" and p.GetNumber() != "S1":
                    p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)  # supply return current

    outline(board)
    zone(board, None, [F, B], [(41.2, 0), (60, 0), (60, 5.1), (41.2, 5.1)], keepout={"tracks", "vias"}, name="antenna")
    m = SLOT_W / 2 + 0.17  # plus the router's own 0.15 mm clearance = 0.3 mm to the milled edge
    for x1, y1, x2, y2 in SLOTS:
        zone(board, None, [F, B], [(x1 - m, y1 - m), (x2 + m, y1 - m), (x2 + m, y2 + m), (x1 - m, y2 + m)],
             keepout={"tracks", "vias"}, name="slot")
    # the notch at the bottom keeps the ground planes off the BME280 thermal island; GND is routed there
    full = [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (11.5, H - 0.3), (11.5, 36.9), (4.4, 36.9),
            (4.4, H - 0.3), (0.3, H - 0.3)]
    zone(board, "GND", [F], full, name="GND_F")
    zone(board, "GND", [B], full, name="GND_B")
    zone(board, "+3V3", [F], [(14.4, 27.2), (24.6, 27.2), (24.6, 33.9), (19.4, 33.9),
                                 (19.4, 30.7), (14.4, 30.7)], prio=2, name="3V3 heat spreader")

    # silkscreen
    x1, y1, x2, y2 = OLED
    for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        line(board, a, b, c, d, pcbnew.F_Fab, 0.1)
    for cx, cy, sx, sy in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1)):
        line(board, cx, cy, cx + 1.5 * sx, cy, pcbnew.F_SilkS)
        line(board, cx, cy, cx, cy + 1.5 * sy, pcbnew.F_SilkS)
    fixed = [text(board, "1.3in SH1106 module above", 24.5, 16.2, 1.0),
             text(board, "EnvMon v1.0", 24.5, 19.2, 1.8),
             text(board, "MIT License - open hardware", 24.5, 21.7, 0.8),
             text(board, "5V", 7.0, 24.7, 0.8), text(board, "PMS5003", 9.4, 16.2, 0.8),
             text(board, "RST", 20.3, 37.9, 0.8), text(board, "BOOT", 27.85, 37.9, 0.8),
             text(board, "PWR", 48.2, 24.4, 0.8), text(board, "STAT", 53.4, 24.4, 0.8),
             text(board, "LUX", 14.6, 43.6, 0.8), text(board, "T/RH/P", 8.2, 43.8, 0.8)]
    for i, s in enumerate(("1 GND", "2 VCC", "3 SCL", "4 SDA")):
        fixed.append(text(board, s[2:], 19.49 + 2.54 * i, 1.7, 0.8))
    for i, s in enumerate(("TX", "RX", "GND")):
        fixed.append(text(board, s, 12.0 + 3.5 * i, 10.8, 0.8))
    text(board, "EnvMon v1.0  60 x 45 mm", 24, 12, 1.4, pcbnew.B_SilkS)
    text(board, "USB-C 5V / 1A", 37.0, 40, 1.0, pcbnew.B_SilkS)
    text(board, "J2: 1 5V  2 GND  3 SET  4 RXD  5 TXD  6 RST  7,8 NC", 26, 15, 0.8, pcbnew.B_SilkS)
    text(board, "Check PMS5003 cable pin order with a meter first", 26, 17, 0.8, pcbnew.B_SilkS)
    text(board, "OLED VCC/GND swapped? Cut JP1+JP2 1-2, bridge 2-3", 26, 19, 0.8, pcbnew.B_SilkS)
    slot_boxes = [(min(a, c) - 0.7, min(b, d) - 0.7, max(a, c) + 0.7, max(b, d) + 0.7) for a, b, c, d in SLOTS]
    place_refs(board, [bbox(t, 0.1) for t in fixed] + slot_boxes)
    pcbnew.SaveBoard(out, board)
    print("placed", len(list(board.GetFootprints())), "footprints")


def import_ses(board, ses):
    """pcbnew.ImportSpecctraSES() only works inside the GUI in KiCad 7, so read the session file here."""
    routes = find(parse(open(ses, encoding="utf-8").read()), "routes")
    unit, div = find(routes, "resolution")[1:3]
    k = {"um": 1e3, "mil": 25400.0, "mm": 1e6}[unit] / float(div)  # -> nm
    nets = board.GetNetsByName()

    def xy(a, b):
        return pcbnew.VECTOR2I(round(float(a) * k), round(-float(b) * k))

    n_t = n_v = 0
    for net in findall(find(routes, "network_out"), "net"):
        code = nets[str(net[1])].GetNetCode()
        for w in findall(net, "wire"):
            path = find(w, "path")
            layer, width, c = board.GetLayerID(str(path[1])), round(float(path[2]) * k), path[3:]
            pts = [xy(c[i], c[i + 1]) for i in range(0, len(c), 2)]
            for a, b in zip(pts, pts[1:]):
                if a == b:
                    continue
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(a)
                t.SetEnd(b)
                t.SetLayer(layer)
                t.SetWidth(width)
                t.SetNetCode(code)
                board.Add(t)
                n_t += 1
        for v in findall(net, "via"):
            dia, drill = str(v[1]).split("_")[1].split(":")  # e.g. Via[0-1]_600:300_um
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(xy(v[2], v[3]))
            via.SetWidth(round(float(dia) * 1e3))
            via.SetDrill(round(float(drill) * 1e3))
            via.SetNetCode(code)
            board.Add(via)
            n_v += 1
    print(f"imported {n_t} track segments, {n_v} vias")


def join_gnd_islands(board, gnd, clear):
    """Add a via wherever the F.Cu and B.Cu GND pours overlap but are not yet connected to each other."""
    islands = []
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetNetCode() == gnd:
            layer = F if z.IsOnLayer(F) else B
            polys = z.GetFilledPolysList(layer)
            islands += [(layer, polys.Outline(i)) for i in range(polys.OutlineCount())]
    parent = list(range(len(islands)))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    def at(p):
        return [i for i, (_, o) in enumerate(islands) if o.PointInside(p)]

    links = [t.GetPosition() for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == gnd]
    links += [q.GetPosition() for f in board.GetFootprints() for q in f.Pads()
              if q.GetNetCode() == gnd and q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    for p in links:
        ids = at(p)
        for i in ids[1:]:
            parent[root(i)] = root(ids[0])
    added = 0
    for ix in range(int(W * 10)):
        for iy in range(int(H * 10)):
            x, y = ix / 10, iy / 10
            ids = at(pt(x, y))
            if len({root(i) for i in ids}) > 1 and clear(x, y, 0.16):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pt(x, y))
                v.SetWidth(MM(0.6))
                v.SetDrill(MM(0.3))
                v.SetNetCode(gnd)
                board.Add(v)
                for i in ids[1:]:
                    parent[root(i)] = root(ids[0])
                added += 1
    return added


def do_finish(path, ses):
    board = pcbnew.LoadBoard(path)
    import_ses(board, ses)
    gnd = board.FindNet("GND").GetNetCode()
    # The router ends the U4 (ESD) ground pin on a sliver of pour that is cut off after filling.
    # Tie it to R1's ground pad, next to a via; coordinates follow PLACE["U4"] and PLACE["R1"].
    (ux, uy, _), (rx, ry, _) = PLACE["U4"], PLACE["R1"]
    for a, b in (((ux, uy + 0.664), (ux, uy + 0.19)), ((ux, uy + 0.19), (rx, ry - 0.81))):
        tie = pcbnew.PCB_TRACK(board)
        tie.SetStart(pt(*a))
        tie.SetEnd(pt(*b))
        tie.SetWidth(MM(0.25))
        tie.SetLayer(F)
        tie.SetNetCode(gnd)
        board.Add(tie)
    # GND stitching vias on a 3 mm grid wherever nothing else is in the way
    obst = []
    for t in board.GetTracks():
        obst.append((t, t.GetNetCode()))
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    added = 0

    def clear(x, y, gap=0.25):
        p = pt(x, y)
        if not (1.0 < x < W - 1.0 and 1.0 < y < H - 1.0) or (x > 40.6 and y < 5.8):
            return False
        if 3.6 < x < 13.2 and y > 35.2:
            return False
        for t, code in obst:
            if t.HitTest(p, MM(0.3 + gap)):
                return False
        for q in pads:
            if q.HitTest(p, MM(0.3 + gap)):
                return False
        for f in board.GetFootprints():
            if f.GetReference().startswith("H") and math.hypot(x - PLACE[f.GetReference()][0], y - PLACE[f.GetReference()][1]) < 2.6:
                return False
        return True

    grid = [(2.0 + 3.0 * i, 2.0 + 3.0 * j) for i in range(20) for j in range(15)]
    grid += [(52.3 + dx, 12.8 + dy) for dx in (-0.825, 0.825) for dy in (-0.825, 0.825)]  # U1 thermal vias
    for x, y in grid:
        thermal = abs(x - 52.3) < 1 and abs(y - 12.8) < 1
        if thermal or clear(x, y):
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pt(x, y))
            v.SetWidth(MM(0.6))
            v.SetDrill(MM(0.3))
            v.SetNetCode(gnd)
            board.Add(v)
            added += 1
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    joined = join_gnd_islands(board, gnd, clear)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    print("extra vias joining GND islands:", joined)
    print("stitching vias:", added, " unrouted:", board.GetConnectivity().GetUnconnectedCount(False))
    pcbnew.SaveBoard(path, board)


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    if cmd == "place":
        do_place(*a)
    elif cmd == "dsn":
        b = pcbnew.LoadBoard(a[0])
        print("dsn:", pcbnew.ExportSpecctraDSN(b, a[1]))
    elif cmd == "finish":
        do_finish(*a)
