#!/usr/bin/env python3
"""Build bt-speaker.kicad_pcb from design.py (run with KiCad 7's python).

  gen_pcb.py place    -> placed, unrouted board + route/bt-speaker.dsn
  gen_pcb.py finish   -> import route/bt-speaker.ses, pour copper, save
"""
import itertools
import json
import os
import sys
import uuid

import kisym as K
import pcbnew
from design import BOARD_H, BOARD_W, P
from gen_sch import NAME, NS, ROOT
from pcbnew import VECTOR2I, B_Cu, Edge_Cuts, F_Cu, F_SilkS

OX, OY = 100.0, 60.0
PCB = os.path.join(K.HW, NAME + ".kicad_pcb")
ROUTE = os.path.join(K.HW, "route")

# ref -> (x, y, rotation) in board millimetres, origin = top-left corner
PLACE = {
    "U1": (37.8, 15.8, 0),
    # USB / UART
    "J1": (3.65, 14, 270), "U9": (12.5, 14, 0), "R1": (12, 10.4, 0), "R2": (12, 17.6, 0),
    "U8": (22, 14, 0), "C11": (22, 7.7, 0),
    "Q4": (18.6, 22.2, 0), "Q5": (23.2, 22.2, 0), "R14": (18.6, 24.8, 0), "R15": (23.2, 24.8, 0),
    "C7": (26.8, 8.1, 90), "C8": (26.8, 11.6, 90), "C9": (26.8, 15.0, 90), "R12": (26.8, 18.1, 90),
    # charger / protection / power path
    "SW1": (2.6, 24, 90), "U5": (11.5, 23.5, 0), "C1": (11.5, 19.6, 0), "R4": (6.4, 23.5, 90), "C2": (11.5, 27.4, 0),
    "J2": (9.0, 31.8, 270), "D1": (17.2, 28.3, 180), "U6": (15, 32, 0), "Q6": (15, 36.3, 0),
    "R5": (19.6, 31.4, 0), "C3": (19.6, 33.0, 0), "R6": (19.6, 36.3, 0),
    "Q1": (24.2, 28.4, 0), "R3": (19.6, 34.6, 0), "U7": (28.4, 30.2, 0), "C5": (28.4, 32.7, 0), "C6": (28.4, 34.8, 0),
    "R8": (24.0, 31.2, 0), "R9": (24.0, 32.8, 0), "C10": (24.0, 34.4, 0), "R10": (24.0, 36.0, 0), "R11": (24.0, 37.6, 0),
    "C4": (51, 31, 0),
    # UI
    "SW2": (15, 45.2, 0), "SW3": (26.5, 45.2, 0), "SW4": (38, 45.2, 0), "SW5": (49.5, 45.2, 0), "SW6": (61, 45.2, 0),
    "D4": (3.2, 39.0, 180), "R25": (7.0, 39.0, 180), "D5": (3.2, 41.0, 180), "R7": (7.0, 41.0, 180),
    "Q3": (12.0, 40.0, 0), "R24": (16.0, 39.4, 0), "D3": (20.4, 40.0, 0), "R26": (24.6, 39.4, 0),
    "BZ1": (34.2, 34, 0), "D2": (46.4, 36.8, 90), "Q2": (50.6, 37.6, 0), "R23": (50.6, 40.2, 0),
    "J6": (64.0, 2.5, 90), "R16": (51.2, 8.0, 0), "R17": (51.2, 9.6, 0), "R13": (51.2, 24.6, 0),
    # DAC
    "U2": (58, 13, 180), "R20": (51.2, 13.6, 0), "C19": (51.2, 15.2, 0), "C12": (51.2, 16.8, 0), "C13": (51.2, 18.4, 0),
    "C15": (64.3, 7.4, 0), "C14": (64.3, 9.0, 0), "R22": (64.3, 10.6, 0), "R21": (64.3, 12.2, 0),
    "C18": (64.3, 13.8, 0), "C17": (64.3, 15.4, 0), "C16": (64.3, 17.0, 0), "FB1": (64.3, 18.6, 0),
    "J3": (73.8, 14, 180), "C20": (69.6, 20.4, 0), "C21": (73.6, 20.4, 0),
    # amplifiers
    "U3": (62, 25, 0), "C23": (62.5, 28.1, 0), "C22": (62.5, 29.7, 0), "R18": (57.6, 26.0, 0),
    "U4": (62, 35, 0), "C25": (62.5, 38.1, 0), "C24": (62.5, 39.7, 0), "R19": (57.6, 36.0, 0),
    "J4": (73.75, 27.2, 90), "J5": (73.75, 36.2, 90),
    # misc
    "TP1": (68, 41.0, 0), "TP2": (70.5, 41.0, 0), "TP3": (73, 41.0, 0), "TP4": (68, 44.0, 0), "TP5": (70.5, 44.0, 0),
    "H1": (3, 3, 0), "H2": (77, 3, 0), "H3": (3, 47, 0), "H4": (77, 47, 0),
}

CLASSES = {  # name -> (clearance, track, via, drill, nets)
    "Default": (0.15, 0.2, 0.6, 0.3, []),
    "Power": (0.15, 0.6, 0.7, 0.3, ["VBUS", "VBAT", "VSYS", "BATN", "BAT_D"]),
    "Rail": (0.15, 0.4, 0.6, 0.3, ["+3V3", "+3V3A", "GND"]),
    "Speaker": (0.15, 0.5, 0.6, 0.3, ["SPK_L+", "SPK_L-", "SPK_R+", "SPK_R-"]),
}


def mm(x, y):
    return VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


def write_project():
    base = {"bus_width": 12, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
            "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    classes = [dict(base, name=n, clearance=c[0], track_width=c[1], via_diameter=c[2], via_drill=c[3])
               for n, c in CLASSES.items()]
    pats = [{"netclass": n, "pattern": net if net in ("GND", "VBUS", "VSYS", "VBAT", "+3V3", "+3V3A") else "/" + net}
            for n, c in CLASSES.items() for net in c[4]]
    pro = {
        "board": {"design_settings": {
            "rules": {"min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.5, "min_via_annular_width": 0.13,
                      "min_through_hole_diameter": 0.3, "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25,
                      "min_copper_edge_clearance": 0.3, "min_silk_clearance": 0.0, "min_text_height": 0.7, "min_text_thickness": 0.1,
                      "solder_mask_to_copper_clearance": 0.0, "min_resolved_spokes": 1},
            "rule_severities": {"courtyards_overlap": "error", "silk_over_copper": "ignore", "silk_overlap": "warning",
                                "silk_edge_clearance": "ignore", "lib_footprint_mismatch": "ignore",
                                "lib_footprint_issues": "ignore"},
            "track_widths": [0.0, 0.2, 0.4, 0.6, 1.0], "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}]}},
        "meta": {"filename": NAME + ".kicad_pro", "version": 1},
        "net_settings": {"classes": classes, "meta": {"version": 3}, "net_colors": None,
                         "netclass_assignments": None, "netclass_patterns": pats},
        "schematic": {"meta": {"version": 1}, "page_layout_descr_file": ""},
        "sheets": [[ROOT, ""]], "text_variables": {},
    }
    with open(os.path.join(K.HW, NAME + ".kicad_pro"), "w") as f:
        json.dump(pro, f, indent=2)
        f.write("\n")


def netname(net):
    """Local labels carry the sheet path, power symbols do not."""
    return net if net in ("GND", "VBUS", "VSYS", "VBAT", "+3V3", "+3V3A") else "/" + net


def line(board, layer, w, pts):
    for a, b in itertools.pairwise(pts):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(layer)
        s.SetWidth(pcbnew.FromMM(w))
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        board.Add(s)


def text(board, t, x, y, size=1.0, rot=0, layer=F_SilkS, just=0):
    o = pcbnew.PCB_TEXT(board)
    o.SetText(t)
    o.SetPosition(mm(x, y))
    o.SetLayer(layer)
    o.SetTextSize(VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    o.SetTextThickness(pcbnew.FromMM(max(0.12, size * 0.15)))
    o.SetTextAngleDegrees(rot)
    if just:
        o.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just < 0 else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if layer == pcbnew.B_SilkS:
        o.SetMirrored(True)
    board.Add(o)


def via(board, x, y, net, d=0.6, h=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(mm(x, y))
    v.SetWidth(pcbnew.FromMM(d))
    v.SetDrill(pcbnew.FromMM(h))
    v.SetNet(board.FindNet(net))
    v.SetLocked(True)
    board.Add(v)


def zone(board, layer, net, pts, prio=0, clearance=0.2, solid=False, name=""):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(board.FindNet(net))
    z.SetZoneName(name or f"{net}_{board.GetLayerName(layer)}")
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(pcbnew.FromMM(clearance))
    z.SetMinThickness(pcbnew.FromMM(0.2))
    z.SetThermalReliefGap(pcbnew.FromMM(0.25))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        p = mm(x, y)
        o.Append(p.x, p.y)
    board.Add(z)
    return z


def rect(m):
    return [(m, m), (BOARD_W - m, m), (BOARD_W - m, BOARD_H - m), (m, BOARD_H - m)]


def track(board, net, w, pts, layer=F_Cu):
    for a, b in itertools.pairwise(pts):
        s = pcbnew.PCB_TRACK(board)
        s.SetLayer(layer)
        s.SetWidth(pcbnew.FromMM(w))
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        s.SetNet(board.FindNet(netname(net)))
        s.SetLocked(True)
        board.Add(s)


def amp_fanout(board):
    """Hand-made escape for the 0.5 mm pitch amplifiers; locked before autorouting."""
    for ref, side, jy in (("U3", "L", PLACE["J4"][1]), ("U4", "R", PLACE["J5"][1])):
        x, y, _ = PLACE[ref]

        def at(*pts, x=x, y=y):
            return [(x + a, y + b) for a, b in pts]

        # ground pins straight into the exposed pad
        track(board, "GND", 0.25, at((-1.4375, 0.25), (-0.4, 0.25)))
        track(board, "GND", 0.25, at((1.4375, -0.25), (0.4, -0.25)))
        track(board, "GND", 0.25, at((-0.25, -1.4375), (-0.25, -0.4)))
        # GAIN_SLOT = VDD through the bottom layer
        track(board, "VSYS", 0.2, at((-1.4375, -0.25), (-2.1, -0.25), (-2.5, -0.05)))
        via(board, x - 2.5, y - 0.05, "VSYS")
        track(board, "VSYS", 0.3, at((-2.5, -0.05), (-2.5, 2.9), (-1.5, 3.9)), B_Cu)
        via(board, x - 1.5, y + 3.9, "VSYS")
        # supply island joining VDD, both capacitors and the feed via
        zone(board, F_Cu, "VSYS", at((0.05, 1.2), (0.95, 1.2), (0.95, 2.4), (0.3, 2.4), (0.3, 5.3), (-2.1, 5.3),
                                     (-2.1, 2.4), (0.05, 2.4)), prio=2, clearance=0.15, solid=True, name=f"VSYS_{ref}")
        # speaker outputs
        track(board, f"SPK_{side}-", 0.25, at((1.4375, 0.25), (2.0, 0.25), (2.6, -0.35)))
        track(board, f"SPK_{side}-", 0.7, [(x + 2.6, y - 0.35), (x + 2.6 + abs(jy - 2 - y + 0.35), jy - 2), (73.75, jy - 2)])
        track(board, f"SPK_{side}+", 0.25, at((1.4375, 0.75), (2.0, 0.75), (2.6, 1.35)))
        track(board, f"SPK_{side}+", 0.7, [(x + 2.6, y + 1.35), (x + 2.6 + abs(jy - y - 1.35), jy), (73.75, jy)])


def supply_trunk(board):
    """1 mm top-layer VSYS trunk: D1/Q1 -> LDO -> bulk capacitor -> both amplifiers."""
    track(board, "VSYS", 0.8, [(19.2, 28.3), (20.25, 29.35), (26.4, 29.35)])
    track(board, "VSYS", 1.0, [(26.4, 29.2), (27.6, 28.0), (46.2, 28.0), (48.2, 30.0), (48.2, 33.2), (49.2, 34.2),
                               (56.2, 34.2), (57.9, 32.5), (57.9, 30.8), (58.9, 29.8), (60.4, 29.8)])
    track(board, "VSYS", 1.0, [(55.5, 34.2), (55.5, 38.5), (56.8, 39.8), (60.4, 39.8)])


def thermal_keepouts(board):
    """Reserve the bottom layer below the exposed pads; the vias follow after routing,
    because Freerouting allows vias in every pad as soon as it finds one there."""
    for ref, hx, hy in (("U5", 1.1, 1.5), ("U3", 0.7, 0.7), ("U4", 0.7, 0.7)):
        x, y, _ = PLACE[ref]
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetLayer(B_Cu)
        z.SetZoneName(f"thermal_{ref}")
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowFootprints(False)
        z.Outline().NewOutline()
        for a, b in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            q = mm(x + a, y + b)
            z.Outline().Append(q.x, q.y)
        board.Add(z)


def thermal_vias(board):
    x, y, _ = PLACE["U5"]
    for dx in (-0.7, 0.7):
        for dy in (-1.1, 0, 1.1):
            via(board, x + dx, y + dy, "GND")
    for r in ("U3", "U4"):
        x, y, _ = PLACE[r]
        via(board, x - 0.3, y - 0.3, "GND")
        via(board, x + 0.3, y + 0.3, "GND")


def place():
    write_project()
    os.makedirs(ROUTE, exist_ok=True)
    if os.path.exists(PCB):
        os.remove(PCB)
    board = pcbnew.NewBoard(PCB)
    nets = {}
    for p in P.values():
        for n in p.nets.values():
            if n and n not in nets:
                nets[n] = pcbnew.NETINFO_ITEM(board, netname(n))
                board.Add(nets[n])
    for ref, p in P.items():
        lib, name = p.fp.split(":")
        d = os.path.join(K.HW, "lib", "BTSpeaker.pretty") if lib == "BTSpeaker" else os.path.join(K.FPDIR, lib + ".pretty")
        fp = pcbnew.FootprintLoad(d, name)
        pin_names = {k: v[4] for k, v in K.pins(K.load(p.sym)).items()}
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        x, y, r = PLACE[ref]
        fp.SetReference(ref)
        fp.SetValue(p.value)
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(r)
        fp.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(NS, "sym/" + ref))))
        attrs = fp.GetAttributes()
        if ref.startswith(("TP", "H")):
            attrs |= pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM
        fp.SetAttributes(attrs)
        for pad in fp.Pads():
            n = p.nets.get(pad.GetNumber())
            if n:
                pad.SetNet(nets[n])
            elif pad.GetNumber() in p.nets:  # KiCad names every open pin
                pin = pin_names[pad.GetNumber()].replace("/", "{slash}")
                ni = pcbnew.NETINFO_ITEM(board, f"unconnected-({ref}-{pin}-Pad{pad.GetNumber()})")
                board.Add(ni)
                pad.SetNet(ni)
        rt = fp.Reference()
        rt.SetTextSize(VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
        rt.SetTextThickness(pcbnew.FromMM(0.12))
        if ref.startswith("H"):
            rt.SetVisible(False)
        fp.Value().SetVisible(False)
        board.Add(fp)

    line(board, Edge_Cuts, 0.1, rect(0) + [(0, 0)])
    zone(board, B_Cu, "GND", rect(0.4))
    thermal_keepouts(board)
    amp_fanout(board)
    supply_trunk(board)
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    board.SetFileName(PCB)
    pcbnew.SaveBoard(PCB, board)
    board = pcbnew.LoadBoard(PCB)
    dsn = os.path.join(ROUTE, NAME + ".dsn")
    ok = pcbnew.ExportSpecctraDSN(board, dsn)
    with open(dsn, encoding="utf-8") as f:
        src = f.read()
    with open(dsn, "w", encoding="utf-8") as f:  # no via holes in solder pads
        f.write(src.replace("  (structure\n", "  (structure\n    (control (via_at_smd off))\n", 1))
    print("placed", len(P), "footprints; DSN export:", ok)


if __name__ == "__main__":
    if sys.argv[1] == "place":
        place()
    else:
        from finish_pcb import finish
        finish()
