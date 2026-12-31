"""Compare a netlist exported by KiCad with the hand-written NETS table. Usage: check_netlist.py <file.net>"""
import re
import sys
from pathlib import Path

from design import NETS

text = Path(sys.argv[1]).read_text()
actual = {}
for chunk in text[text.index("(nets"):].split("(net (code")[1:]:
    name = re.search(r'\(name "([^"]*)"', chunk)[1]
    pins = frozenset(f"{r}.{p}" for r, p in re.findall(r'\(ref "([^"]+)"\) \(pin "([^"]+)"', chunk))
    actual[pins] = name
expected = {frozenset(pins.split()): net for net, pins in NETS.items()}
bad = 0
for pins, net in expected.items():
    if pins not in actual:
        bad += 1
        best = max(actual, key=lambda a: len(a & pins))
        print(f"MISMATCH {net}: missing {sorted(pins - best)} extra {sorted(best - pins)} (drawn as {actual[best]})")
for pins, name in actual.items():
    if pins not in expected and not name.startswith("unconnected-"):
        bad += 1
        print("UNEXPECTED", name, sorted(pins))
print(f"{len(expected)} nets checked, {bad} problems")
sys.exit(bool(bad))
