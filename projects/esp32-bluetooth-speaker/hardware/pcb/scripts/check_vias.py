#!/usr/bin/env python3
"""List vias that touch an SMD pad (solder would wick away). Thermal pads are exempt."""
import sys

import pcbnew

THERMAL = {("U1", "39"), ("U3", "17"), ("U4", "17"), ("U5", "9")}


def main(path):
    board = pcbnew.LoadBoard(path)
    pads = [(f.GetReference(), p) for f in board.GetFootprints() for p in f.Pads()
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and (f.GetReference(), p.GetNumber()) not in THERMAL
            and p.IsOnLayer(pcbnew.F_Mask)]
    bad = []
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            for ref, p in pads:
                if p.GetEffectiveShape().Collide(t.GetPosition(), t.GetDrillValue() // 2):
                    bad.append(f"{ref}.{p.GetNumber()}")
    print(f"{len(bad)} via holes in SMD pads: {sorted(bad)}")
    return len(bad)


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
