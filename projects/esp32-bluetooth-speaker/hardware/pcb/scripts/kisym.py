"""Minimal s-expression reader/writer plus KiCad symbol helpers."""
import math
import os
import re
from pathlib import Path

SYMDIR = os.environ.get("KICAD7_SYMBOL_DIR", "/usr/share/kicad/symbols")
FPDIR = os.environ.get("KICAD7_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJLIB = os.path.join(HW, "lib", "BTSpeaker.kicad_sym")


class Q(str):
    """A quoted string atom."""


_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def parse(text):
    stack, cur, pos = [], [], 0
    while True:
        m = _tok.match(text, pos)
        if not m:
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done, cur = cur, stack.pop()
            cur.append(done)
        elif m.group(3) is not None:
            cur.append(Q(m.group(3).replace('\\"', '"').replace("\\\\", "\\")))
        else:
            cur.append(m.group(4))
    return cur[0]


def dump(x, ind=0):
    if isinstance(x, Q):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if not isinstance(x, list):
        return str(x)
    if all(not isinstance(i, list) for i in x):
        return "(" + " ".join(dump(i) for i in x) + ")"
    out = "("
    for n, i in enumerate(x):
        if isinstance(i, list):
            out += "\n" + "  " * (ind + 1) + dump(i, ind + 1)
        else:
            out += (" " if n else "") + dump(i)
    return out + ")"


def child(x, name):
    return next((i for i in x if isinstance(i, list) and i and i[0] == name), None)


def children(x, name):
    return [i for i in x if isinstance(i, list) and i and i[0] == name]


_libs = {}


def _lib(name):
    if name not in _libs:
        path = PROJLIB if name == "BTSpeaker" else os.path.join(SYMDIR, name + ".kicad_sym")
        _libs[name] = {s[1]: s for s in children(parse(Path(path).read_text(encoding="utf-8")), "symbol")}
    return _libs[name]


def load(lib_id):
    """Return a flattened (no `extends`) copy of a library symbol."""
    lib, name = lib_id.split(":")
    s = _lib(lib)[name]
    ext = child(s, "extends")
    if ext:
        base = parse(dump(load(f"{lib}:{ext[1]}")))
        for prop in children(s, "property"):
            for i, b in enumerate(base):
                if isinstance(b, list) and b[0] == "property" and b[1] == prop[1]:
                    base[i] = prop
                    break
            else:
                base.append(prop)
        for unit in children(base, "symbol"):
            unit[1] = Q(name + unit[1][len(ext[1]):])
        base[1] = Q(name)
        return base
    return parse(dump(s))


def pins(sym):
    """number -> (x, y, angle, length) in library coordinates (y up)."""
    out = {}
    for unit in children(sym, "symbol"):
        for p in children(unit, "pin"):
            at = child(p, "at")
            out[child(p, "number")[1]] = (float(at[1]), float(at[2]), int(float(at[3])), p[1], child(p, "name")[1])
    return out


def xform(px, py, rot):
    a = math.radians(rot)
    x, y = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
    return round(x, 3), round(-y, 3)
