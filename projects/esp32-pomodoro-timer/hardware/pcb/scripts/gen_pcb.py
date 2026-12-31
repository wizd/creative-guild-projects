"""Place the board from the schematic netlist; route.sh then autoroutes it.

Run with KiCad 7's python:
    python3 gen_pcb.py place  <netlist> <kicad footprint dir>   -> pomodoro.kicad_pcb
    python3 gen_pcb.py dsn                              -> pomodoro.dsn for freerouting
    python3 gen_pcb.py finish <file.ses>                -> imports routing, pours copper, silkscreen
All positions are board coordinates in mm: x 0..50, y 0..40, origin top-left.
"""
import itertools
import re
import sys
from pathlib import Path

import pcbnew
from pcbnew import VECTOR2I, FromMM

HW = Path(__file__).resolve().parent.parent
PCB = str(HW / "pomodoro.kicad_pcb")
W, H, OX, OY = 50, 40, 100, 80
ENC = (38.7, 27.6)  # knob centre, also the centre of the LED ring

PLACE = {
    # RF module: antenna flush with the right edge
    "U1": (41.7, 8.6, 270), "C8": (38.0, 1.05, 0), "C7": (41.2, 1.05, 0), "C9": (34.8, 1.05, 0),
    # knob and LED ring, clockwise from the top right
    "SW1": (ENC[0] - 2.5, ENC[1] + 7.5, 90),
    "D5": (47.25, 18.9, 90), "D6": (47.25, 36.3, 90), "D7": (30.15, 36.3, 270), "D8": (30.15, 18.9, 270),
    "C12": (47.8, 23.3, 0), "C13": (42.4, 38.9, 0), "C14": (30.0, 32.0, 0), "C15": (31.2, 14.68, 0), "C11": (30.0, 23.3, 0),
    "R16": (38.7, 16.3, 0), "C18": (42.0, 16.3, 0),
    "R14": (35.2, 37.3, 0), "R15": (42.2, 37.3, 0), "C16": (35.2, 38.9, 0), "C17": (38.7, 38.9, 0),
    "TP1": (48.2, 26.5, 0), "TP2": (48.2, 30.0, 0),
    # USB, charger and power path, hidden under the OLED
    "J1": (3.65, 17.5, 270), "U5": (12.3, 17.5, 0), "R1": (10.4, 13.9, 90), "R2": (10.4, 21.2, 90),
    "J3": (10.24, 2.3, 90), "C19": (21.4, 2.5, 0),
    "U2": (13.6, 8.4, 0), "C1": (8.0, 10.1, 90), "R3": (8.0, 6.7, 90), "C2": (18.9, 9.0, 90),
    "D1": (14.6, 13.2, 0), "Q1": (19.6, 13.0, 0), "R8": (19.4, 15.9, 0), "C4": (23.8, 11.2, 0),
    "U4": (23.6, 8.0, 0), "C5": (24.0, 4.9, 0),
    "C6": (28.1, 5.8, 0), "R19": (28.1, 7.28, 0), "R20": (28.1, 8.76, 0), "R17": (28.1, 10.24, 0),
    "R18": (28.1, 11.72, 0), "R21": (28.1, 13.2, 0), "R23": (28.1, 14.68, 0),
    "C10": (31.2, 5.8, 0), "R10": (31.2, 7.28, 0), "R9": (31.2, 8.76, 0), "R11": (31.2, 10.24, 0),
    "R12": (31.2, 11.72, 0), "R13": (31.2, 13.2, 0),
    "Q2": (24.2, 14.9, 0), "Q3": (25.0, 30.4, 0),
    "LS1": (22.3, 22.6, 0), "Q4": (14.6, 22.2, 0), "D2": (14.7, 24.95, 0), "R22": (25.0, 33.2, 0),
    # battery and protection
    "J2": (9.5, 33.5, 0), "U3": (8.6, 29.4, 0), "Q5": (12.8, 29.4, 0),
    "R6": (7.9, 26.4, 0), "C3": (10.9, 26.4, 0), "R7": (14.0, 26.85, 0),
    # user facing strip below the OLED
    "D3": (1.95, 30.3, 0), "R4": (4.95, 30.3, 0), "D4": (1.95, 33.4, 0), "R5": (4.95, 33.4, 0),
    "SW3": (18.65, 31.4, 0), "SW2": (18.65, 37.1, 0),
    "H1": (2.5, 2.5, 0), "H2": (2.5, 37.5, 0), "H3": (30.3, 2.6, 0), "H4": (24.9, 37.4, 0),
}
# Vias dropped by hand before routing: thermal vias under U1 / U2 exposed pads.
THERMAL = [(41.7 - dx, 8.6 + dy) for dx in (1.7, 3.69) for dy in (-0.99, 0.99)] + \
          [(13.6 + dx, 8.4 + dy) for dx in (-0.7, 0.7) for dy in (-1.1, 0, 1.1)]

# Pads that join the pour solidly: exposed pads for heat, USB GND because thermal spokes do not fit
SOLID = {("U1", "49"), ("U2", "9"), ("J1", "A1"), ("J1", "A12"), ("J1", "B1"), ("J1", "B12"), ("J1", "S1")}


def at(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


def poly_zone(board, layer, pts, net=None, name=""):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer) if isinstance(layer, int) else z.SetLayerSet(layer)
    for x, y in pts:
        z.AppendCorner(at(x, y), -1)
    if net:
        z.SetNet(net)
    z.SetZoneName(name)
    board.Add(z)
    return z


def via(board, x, y, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(at(x, y))
    v.SetWidth(FromMM(0.6))
    v.SetDrill(FromMM(0.3))
    v.SetNet(net)
    v.SetLocked(True)
    board.Add(v)


def load(lib_id, fpdir):
    lib, name = lib_id.split(":")
    path = HW / "lib/pomodoro.pretty" if lib == "pomodoro" else Path(fpdir) / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(path), name)
    assert fp, lib_id
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def place(netlist, fpdir):
    text = Path(netlist).read_text()
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().SetAuxOrigin(at(0, H))
    re.search(r"/([0-9a-f-]{36})", text)
    components = {}
    for chunk in text[text.index("(components"):text.index("(libparts")].split("(comp ")[1:]:
        ref = re.search(r'\(ref "([^"]+)"', chunk)[1]
        components[ref] = (re.search(r'\(value "([^"]*)"', chunk)[1], re.search(r'\(footprint "([^"]*)"', chunk)[1],
                           re.findall(r'\(tstamps "([^"]+)"', chunk)[-1])
    assert set(components) == set(PLACE), set(components) ^ set(PLACE)
    pads = {}
    for chunk in text[text.index("(nets"):].split("(net (code")[1:]:
        net = pcbnew.NETINFO_ITEM(board, re.search(r'\(name "([^"]*)"', chunk)[1])
        board.Add(net)
        for ref, pin in re.findall(r'\(ref "([^"]+)"\) \(pin "([^"]+)"', chunk):
            pads[ref, pin] = net
    for ref, (value, lib_id, stamp) in components.items():
        fp = load(lib_id, fpdir)
        x, y, rot = PLACE[ref]
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPath(pcbnew.KIID_PATH(f"/{stamp}"))
        board.Add(fp)
        fp.SetPosition(at(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            if (ref, pad.GetNumber()) in pads:
                pad.SetNet(pads[ref, pad.GetNumber()])
            if (ref, pad.GetNumber()) in SOLID:
                pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    edge = [(0, 0), (W, 0), (W, H), (0, H)]
    radius = 1.0
    for (x0, y0), (x1, y1) in zip(edge, edge[1:] + edge[:1]):
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        line = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        line.SetStart(at(x0 + dx * radius, y0 + dy * radius))
        line.SetEnd(at(x1 - dx * radius, y1 - dy * radius))
        arc = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        cx, cy = x1 - dx * radius - dy * radius, y1 - dy * radius + dx * radius
        k = radius * 0.5 ** 0.5
        arc.SetArcGeometry(at(x1 - dx * radius, y1 - dy * radius), at(cx + (dx + dy) * k, cy + (dy - dx) * k),
                           at(x1 + (-dy) * radius, y1 + dx * radius))
        for s in (line, arc):
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(FromMM(0.1))
            board.Add(s)
    gnd = board.FindNet("GND")
    for x, y in THERMAL:
        via(board, x, y, gnd)
    # the back plane exists before routing so the router drops vias to it instead of drawing GND tracks
    zone(board, pcbnew.B_Cu, gnd)
    pcbnew.SaveBoard(PCB, board)


def zone(board, layer, gnd):
    z = poly_zone(board, layer, [(0.4, 0.4), (W - 0.4, 0.4), (W - 0.4, H - 0.4), (0.4, H - 0.4)], gnd,
                  f"GND_{'top' if layer == pcbnew.F_Cu else 'bottom'}")
    z.SetLocalClearance(FromMM(0.2))
    z.SetMinThickness(FromMM(0.2))
    z.SetThermalReliefGap(FromMM(0.2))
    z.SetThermalReliefSpokeWidth(FromMM(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)


def dsn():
    board = pcbnew.LoadBoard(PCB)
    path = HW / "pomodoro.dsn"
    assert pcbnew.ExportSpecctraDSN(board, str(path))
    # pull the routing boundary in so tracks honour the 0.3 mm copper-to-edge rule
    e = 0.2
    corners = [(e, e), (W - e, e), (W - e, H - e), (e, H - e), (e, e)]
    ring = " ".join(f"{(OX + x) * 1000:.0f} {-(OY + y) * 1000:.0f}" for x, y in corners)
    text, n = re.subn(r"\(boundary\s*\(path pcb 0[^)]*\)\s*\)", f"(boundary (path pcb 0 {ring}))", path.read_text())
    assert n == 1
    path.write_text(text)



KEEP_REF = {"U1", "J1", "J2", "J3", "SW1", "D5", "D6", "D7", "D8"}
FRONT = [  # text, x, y, size
    ("RST", 18.65, 28.0, 0.8), ("BOOT", 23.9, 35.2, 0.8), ("CHG", 1.95, 28.9, 0.8), ("FULL", 2.2, 31.85, 0.8),
    ("+", 8.2, 31.2, 1.2), ("-", 12.9, 31.6, 1.2),
    ("GND", 8.1, 4.6, 0.8), ("VCC", 12.0, 4.6, 0.8), ("SCL", 15.3, 4.6, 0.8), ("SDA", 18.4, 4.6, 0.8),
    ("GND", 48.2, 25.05, 0.8), ("TX", 46.4, 30.0, 0.8),
]
BACK = [
    ("POMODORO C3", 25, 14.2, 2.0), ("rev 1.0  2026-12  MIT License", 25, 17.0, 1.0),
    ("IO0 VBAT  IO1 LED_EN  IO3 ENC_A", 19, 22.8, 0.8), ("IO4 ENC_B  IO5 KEY  IO6 SDA  IO7 SCL", 19, 24.4, 0.8),
    ("IO9 BOOT  IO10 BUZZER  IO20 WS2812", 19, 26.0, 0.8),
    ("BAT: 1S Li-ion ONLY, check +/- !", 19, 30.4, 1.0),
]


def label(board, text, x, y, size, layer):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(at(x, y))
    t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(max(0.12, size * 0.15)))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    board.Add(t)


def stitch(board, gnd):
    """Tie both GND pours together wherever a via fits with 0.25 mm to spare."""
    zones = [z for z in board.Zones() if z.GetNetname() == "GND"]
    probe = [(0, 0)] + [(dx * r, dy * r) for r in (0.3, 0.55) for dx, dy in
                        ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (.7, -.7), (-.7, .7), (-.7, -.7))]
    pads = [(p.GetPosition(), max(p.GetSize().x, p.GetSize().y) / 2) for p in board.GetPads()]
    drilled = [v.GetPosition() for v in board.GetTracks() if v.GetClass() == "PCB_VIA"]
    count = 0
    for i in range(1, 50):
        for j in range(1, 40):
            if (i + j) % 2 or not (1 <= i <= 49 and 1 <= j <= 39):
                continue
            pos = at(i, j)
            if any((pos - d).EuclideanNorm() < FromMM(1.8) for d in drilled):
                continue
            if any((pos - c).EuclideanNorm() < r + FromMM(0.45) for c, r in pads):
                continue
            if all(z.HitTestFilledArea(z.GetLayer(), at(i + dx, j + dy)) for z in zones for dx, dy in probe):
                via(board, i, j, gnd)
                drilled.append(pos)
                count += 1
    print(count, "stitching vias")


def import_ses(board, path):
    """KiCad 7 can only import Specctra sessions from its GUI, so read the routes directly."""
    stack = [[]]
    for quoted, paren, atom in re.findall(r'"([^"]*)"|([()])|([^\s()"]+)', Path(path).read_text()):
        if paren == "(":
            stack.append([])
        elif paren == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(quoted or atom)
    def find(node, key):
        return next(n for n in node if isinstance(n, list) and n and n[0] == key)
    routes = find(stack[0][0], "routes")
    _, unit, per_unit = find(routes, "resolution")
    assert unit == "um"
    scale = 1000 / float(per_unit)  # session units -> nm
    point = lambda x, y: VECTOR2I(round(float(x) * scale), round(-float(y) * scale))
    for net_node in find(routes, "network_out")[1:]:
        net = board.FindNet(net_node[1])
        assert net, net_node[1]
        for item in net_node[2:]:
            if item[0] == "wire":
                _, layer, width, *xy = find(item, "path")
                pts = [point(x, y) for x, y in zip(xy[::2], xy[1::2])]
                for a, b in itertools.pairwise(pts):
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(a)
                    t.SetEnd(b)
                    t.SetWidth(max(round(float(width) * scale), FromMM(0.15)))  # router may neck down to 0.12
                    t.SetLayer(board.GetLayerID(layer))
                    t.SetNet(net)
                    board.Add(t)
            elif item[0] == "via":
                pos = point(*item[2:4])
                if not any(v.GetPosition() == pos for v in board.GetTracks() if v.GetClass() == "PCB_VIA"):
                    via(board, pos.x / 1e6 - OX, pos.y / 1e6 - OY, net)


def finish(ses):
    board = pcbnew.LoadBoard(PCB)
    import_ses(board, ses)
    gnd = board.FindNet("GND")
    zone(board, pcbnew.F_Cu, gnd)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    stitch(board, gnd)
    for fp in board.GetFootprints():
        ref = fp.Reference()
        fp.Value().SetVisible(False)
        if fp.GetReference() not in KEEP_REF:
            ref.SetVisible(False)  # too dense for silkscreen; docs/images/assembly.png shows every reference
        else:
            ref.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8)))
            ref.SetTextThickness(FromMM(0.12))
    for ref, x, y in (("U1", 38.5, 10.5), ("J1", 5, 23.5), ("J2", 10.5, 36.5), ("J3", 6.9, 2.3), ("SW1", 38.7, 27.6),
                      ("D5", 47.25, 18.9), ("D6", 47.25, 36.3), ("D7", 30.15, 36.3), ("D8", 30.15, 18.9)):
        board.FindFootprintByReference(ref).Reference().SetPosition(at(x, y))
    for item in FRONT:
        label(board, *item, pcbnew.F_SilkS)
    for item in BACK:
        label(board, *item, pcbnew.B_SilkS)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)


if __name__ == "__main__":
    {"place": place, "dsn": dsn, "finish": finish}[sys.argv[1]](*sys.argv[2:])
