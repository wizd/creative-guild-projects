#!/usr/bin/env python3
"""Prove that firmware/main/board_pins.h matches the nets on the ESP32 module."""
import os
import re
import sys
from pathlib import Path

import kisym as K
from design import P


def main():
    pins = K.pins(K.load(P["U1"].sym))
    board = {}
    for num, net in P["U1"].nets.items():
        m = {"4": "36", "5": "39"}.get(num) or (re.search(r"IO(\d+)", pins[num][4]) or [None, None])[1]
        if net and m:
            board[net] = int(m)
    board = {k: v for k, v in board.items() if k not in ("IO0", "RXD0", "TXD0")}
    src = Path(os.path.join(K.HW, "..", "firmware", "main", "board_pins.h")).read_text(encoding="utf-8")
    fw = {n: int(g) for n, g in re.findall(r"#define PIN_(\w+) GPIO_NUM_(\d+)", src)}
    bad = [(n, fw.get(n), board.get(n)) for n in sorted(set(fw) | set(board)) if fw.get(n) != board.get(n)]
    for n, f, b in bad:
        print(f"MISMATCH {n}: firmware GPIO{f}, schematic GPIO{b}")
    print(f"{len(fw)} firmware pins checked, {len(bad)} mismatches")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
