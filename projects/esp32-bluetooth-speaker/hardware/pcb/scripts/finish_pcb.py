"""Second half of gen_pcb.py: import the routing, pour copper, stitch, label."""
import itertools
import os
import re
from pathlib import Path

import kisym as K
import pcbnew
from design import BOARD_H, BOARD_W, P
from gen_pcb import NAME, PCB, ROUTE, mm, rect, text, thermal_vias, zone
from pcbnew import VECTOR2I, B_Cu, B_SilkS, F_Cu, F_Fab, F_SilkS

MM = pcbnew.FromMM

# text, x, y, size, rotation
LABELS = [
    ("VOL-", 15, 41.7, 1.0, 0), ("PREV", 26.5, 41.7, 1.0, 0), ("PLAY", 38, 41.7, 1.0, 0),
    ("NEXT", 49.5, 41.7, 1.0, 0), ("VOL+", 61, 41.7, 1.0, 0),
    ("GND", 64.0, 4.7, 0.8, 0), ("3V3", 66.54, 4.7, 0.8, 0), ("SCL", 69.08, 4.7, 0.8, 0), ("SDA", 71.62, 4.7, 0.8, 0),
    ("ON", 5.5, 27.3, 0.8, 0), ("OFF", 5.8, 20.6, 0.8, 0),
    ("BT", 1.0, 39.0, 0.8, 90), ("CHG", 1.0, 41.6, 0.8, 90),
    ("+", 8.6, 29.95, 0.8, 0), ("-", 8.6, 36.15, 0.8, 0),
    ("+", 71.7, 27.2, 1.0, 0), ("-", 71.7, 25.2, 1.0, 0), ("+", 71.7, 36.2, 1.0, 0), ("-", 71.7, 34.2, 1.0, 0),
]
BACK = [
    ("ESP32 Bluetooth Speaker  rev 1.0", 40, 22, 1.8), ("Open hardware - MIT License", 40, 25.5, 1.3),
    ("BAT: 1S Li-ion 3.7 V, check + / - before plugging in", 40, 29, 1.1),
    ("USB-C 5 V charges at 600 mA", 40, 38.0, 1.1), ("Speakers 4-8 ohm, never tie SPK- to GND", 40, 40.5, 1.1),
]


def import_ses(board, path):
    """KiCad 7 only imports sessions from the GUI, so read the few constructs we need."""
    routes = K.child(K.parse(Path(path).read_text(encoding="utf-8")), "routes")
    assert K.child(routes, "resolution")[1:] == ["um", "10"]
    layers = {"F.Cu": F_Cu, "B.Cu": B_Cu}

    def pt(x, y):  # 0.1 um units, y up -> KiCad nanometres, y down
        return VECTOR2I(round(float(x) * 100), -round(float(y) * 100))

    locked = {tuple(sorted(((t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)))) + (t.GetLayer(),)
              for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)}
    vias = {(t.GetPosition().x, t.GetPosition().y) for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)}
    for net in K.children(K.child(routes, "network_out"), "net"):
        ni = board.FindNet(net[1])
        assert ni, net[1]
        for wire in K.children(net, "wire"):
            path_ = K.child(wire, "path")
            pts = [pt(*path_[i:i + 2]) for i in range(3, len(path_), 2)]
            for a, b in itertools.pairwise(pts):
                key = tuple(sorted(((a.x, a.y), (b.x, b.y)))) + (layers[path_[1]],)
                if a == b or key in locked:
                    continue
                s = pcbnew.PCB_TRACK(board)
                s.SetLayer(layers[path_[1]])
                s.SetWidth(round(float(path_[2]) * 100))
                s.SetStart(a)
                s.SetEnd(b)
                s.SetNet(ni)
                board.Add(s)
        for v in K.children(net, "via"):
            size, drill = re.search(r"_(\d+):(\d+)_um", v[1]).groups()
            p = pt(v[2], v[3])
            if (p.x, p.y) in vias:
                continue
            o = pcbnew.PCB_VIA(board)
            o.SetPosition(p)
            o.SetWidth(int(size) * 1000)
            o.SetDrill(int(drill) * 1000)
            o.SetNet(ni)
            board.Add(o)


def obstacles(board):
    out = [(p.GetEffectiveShape(), p.GetNetCode(), p) for f in board.GetFootprints() for p in f.Pads()]
    out += [(t.GetEffectiveShape(), t.GetNetCode(), t) for t in board.GetTracks()]
    return out


def stitch(board, pitch=2.5):
    """GND vias on a grid wherever a 0.6 mm via clears everything on both layers."""
    gnd = board.FindNet("GND")
    r = MM(0.3)
    obs = obstacles(board)
    keep = [z for f in board.GetFootprints() for z in f.Zones()]
    islands = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() != "GND"]
    n = 0
    y = 1.5
    while y < BOARD_H - 1:
        x = 1.5
        while x < BOARD_W - 1:
            p = mm(x, y)
            ok = not any(z.Outline().Collide(p, r + MM(0.1)) for z in keep)
            ok = ok and not any(z.Outline().Collide(p, r + MM(0.25)) for z in islands)
            for shape, net, item in obs if ok else ():
                pad = isinstance(item, pcbnew.PAD)
                # stay off pads entirely, touch only foreign-net clearance on tracks
                if shape.Collide(p, r + MM(0.25 if pad or net != gnd.GetNetCode() else 0.1)):
                    ok = False
                    break
            if ok:
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(p)
                v.SetWidth(MM(0.6))
                v.SetDrill(MM(0.3))
                v.SetNet(gnd)
                board.Add(v)
                n += 1
            x += pitch
        y += pitch
    return n


def overlap(a, b):
    return a.Intersects(b)


def place_refs(board, labels):
    """Put each reference where it hits no pad, silkscreen or other text; else on F.Fab only."""
    taken = [p.GetBoundingBox() for f in board.GetFootprints() for p in f.Pads()]
    for f in board.GetFootprints():
        taken += [g.GetBoundingBox() for g in f.GraphicalItems()
                  if g.GetLayer() == F_SilkS and max(g.GetBoundingBox().GetWidth(), g.GetBoundingBox().GetHeight()) < MM(30)
                  and not (g.GetBoundingBox().GetWidth() > MM(6) and g.GetBoundingBox().GetHeight() > MM(6))]
    taken += labels
    board_box = pcbnew.BOX2I(mm(0.3, 0.3), VECTOR2I(MM(BOARD_W - 0.6), MM(BOARD_H - 0.6)))
    moved = []
    for ref in sorted(P, key=lambda r: (not r.startswith(("U", "J", "SW", "BZ", "Q", "D")), r)):
        if ref.startswith("H"):
            continue
        fp = board.FindFootprintByReference(ref)
        t = fp.Reference()
        t.SetTextSize(VECTOR2I(MM(0.8), MM(0.8)))
        t.SetTextThickness(MM(0.12))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        body = fp.GetBoundingBox(False, False)
        c = body.GetCenter()
        done = False
        for angle in (0, 90):
            t.SetTextAngleDegrees(angle)
            t.SetKeepUpright(True)
            t.SetPosition(c)
            tb = t.GetBoundingBox()
            tw, th = tb.GetWidth() // 2, tb.GetHeight() // 2
            hw, hh = body.GetWidth() // 2, body.GetHeight() // 2
            g = MM(0.05)
            cands = [(0, -hh - th - g), (0, hh + th + g), (-hw - tw - g, 0), (hw + tw + g, 0),
                     (-hw + tw, -hh - th - g), (hw - tw, -hh - th - g), (-hw + tw, hh + th + g), (hw - tw, hh + th + g)]
            if ref in ("U1", "BZ1", "C4", "U8", "U2"):
                cands.insert(0, (0, 0) if ref != "U1" else (MM(4), MM(4)))
            for dx, dy in cands:
                t.SetPosition(VECTOR2I(c.x + dx, c.y + dy))
                b = t.GetBoundingBox()
                if board_box.Contains(b) and not any(overlap(b, o) for o in taken):
                    taken.append(b)
                    done = True
                    break
            if done:
                break
        if not done:
            t.SetPosition(c)
            t.SetLayer(F_Fab)
            moved.append(ref)
    return moved


def finish():
    board = pcbnew.LoadBoard(PCB)
    if any(not t.IsLocked() for t in board.GetTracks()):
        raise SystemExit("board is already routed, run `gen_pcb.py place` first")
    import_ses(board, os.path.join(ROUTE, NAME + ".ses"))
    zone(board, F_Cu, "GND", rect(0.4))
    thermal_vias(board)
    vias = stitch(board)

    before = {t.m_Uuid.AsString() for t in board.GetDrawings()}
    for t, x, y, size, rot in LABELS:
        text(board, t, x, y, size, rot)
    labels = [t.GetBoundingBox() for t in board.GetDrawings() if t.m_Uuid.AsString() not in before]
    for t, x, y, size in BACK:
        text(board, t, x, y, size, layer=B_SilkS)
    hidden = place_refs(board, labels)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.GetTitleBlock().SetTitle("ESP32 Bluetooth Speaker")
    board.GetTitleBlock().SetRevision("1.0")
    pcbnew.SaveBoard(PCB, board)
    print(f"{len(board.GetTracks())} track items, {vias} stitching vias, refs on F.Fab only: {hidden}")
