#!/usr/bin/env python3
"""Compare the netlist KiCad extracts from the schematic with design.py."""
import sys
from pathlib import Path

import kisym as K
from design import P, nets


def main(path):
    root = K.parse(Path(path).read_text(encoding="utf-8"))
    got = {}
    for n in K.children(K.child(root, "nets"), "net"):
        nodes = {(K.child(x, "ref")[1], K.child(x, "pin")[1]) for x in K.children(n, "node")}
        nodes = {x for x in nodes if not x[0].startswith("#")}
        name = K.child(n, "name")[1].lstrip("/")
        if not name.startswith("unconnected-"):
            got[name] = nodes
    want = nets()
    bad = 0
    for k in sorted(set(want) | set(got)):
        if want.get(k) != got.get(k):
            bad += 1
            print("MISMATCH", k, "missing:", want.get(k, set()) - got.get(k, set()), "extra:", got.get(k, set()) - want.get(k, set()))
    comps = {}
    for c in K.children(K.child(root, "components"), "comp"):
        fp = K.child(c, "footprint")
        comps[K.child(c, "ref")[1]] = (K.child(c, "value")[1], fp[1] if fp else "")
    for r, p in P.items():
        if comps.get(r) != (p.value, p.fp):
            bad += 1
            print("COMPONENT", r, comps.get(r), "expected", (p.value, p.fp))
    print(f"{len(comps)} components, {len(got)} nets, {sum(map(len, got.values()))} connected pins, {bad} mismatches")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
