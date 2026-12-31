"""Tiny KiCad 7 schematic writer: embeds real library symbols, places parts, draws wires/labels."""
import copy
import math
import uuid

from sexpr import Q, dump, find, findall, parse

NS = uuid.UUID("6f1c0a52-7a0e-4c55-9d35-0f6a1f0e5a10")
POWER = {"GND", "+3V3", "+5V", "VBUS"}


def uid(tag):
    return Q(str(uuid.uuid5(NS, tag)))


def _effects(size=1.27, justify=None, hide=False):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify", *justify.split()])
    if hide:
        e.append("hide")
    return e


class Schematic:
    def __init__(self, project, title, rev, date, lib_paths):
        self.project, self.lib_paths = project, lib_paths
        self.meta = (title, rev, date)
        self.root = uid("root")
        self.libs, self.lib_symbols, self.parts, self.items = {}, {}, {}, []
        self.n_pwr = self.n_item = 0

    # ---- library handling ----
    def _raw(self, lib, name):
        if lib not in self.libs:
            self.libs[lib] = parse(open(self.lib_paths[lib], encoding="utf-8").read())
        for s in findall(self.libs[lib], "symbol"):
            if s[1] == name:
                return s
        raise KeyError(f"{lib}:{name}")

    def _symbol(self, lib, name):
        key = f"{lib}:{name}"
        if key in self.lib_symbols:
            return self.lib_symbols[key]
        s = copy.deepcopy(self._raw(lib, name))
        ext = find(s, "extends")
        if ext:  # flatten derived symbols the same way eeschema does
            base = copy.deepcopy(self._raw(lib, ext[1]))
            props = {p[1]: p for p in findall(s, "property")}
            for i, x in enumerate(base):
                if isinstance(x, list) and x[0] == "property" and x[1] in props:
                    base[i] = props[x[1]]
                if isinstance(x, list) and x[0] == "symbol":
                    x[1] = Q(x[1].replace(ext[1], name, 1))
            s = base
        s[1] = Q(key)
        self.lib_symbols[key] = s
        return s

    # ---- placement ----
    def place(self, lib_id, ref, value, x, y, rot=0, fp="", fields=None, ref_at=None, val_at=None,
              dnp=False, in_bom=True, on_board=True, hide_value=False):
        lib, name = lib_id.split(":")
        sym = self._symbol(lib, name)
        pins = {}
        for unit in findall(sym, "symbol"):
            for p in findall(unit, "pin"):
                px, py, pa = (float(v) for v in find(p, "at")[1:4])
                t = math.radians(rot)
                rx, ry = px * math.cos(t) - py * math.sin(t), px * math.sin(t) + py * math.cos(t)
                pins[str(find(p, "number")[1])] = (round(x + rx, 4), round(y - ry, 4), (pa + rot + 180) % 360)
        self.parts[ref] = {"pins": pins, "fp": fp, "value": value, "fields": fields or {}, "used": set()}
        power = lib == "power"
        ref_at = ref_at or (x, y - 5.08, None)
        val_at = val_at or (x, y + 5.08, None)

        def prop(k, v, at, hide):
            # text angle is stored relative to the symbol, so counter-rotate to stay horizontal
            ang = 90 if rot in (90, 270) else 0
            return ["property", Q(k), Q(v), ["at", at[0], at[1], ang], _effects(justify=at[2], hide=hide)]

        node = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot], ["unit", 1],
                ["in_bom", "yes" if in_bom else "no"], ["on_board", "yes" if on_board else "no"],
                ["dnp", "yes" if dnp else "no"], ["uuid", uid(f"sym-{ref}")],
                prop("Reference", ref, ref_at, power or ref.startswith("#")),
                prop("Value", value, val_at, hide_value),
                prop("Footprint", fp, (x, y, None), True),
                prop("Datasheet", "~", (x, y, None), True)]
        for k, v in (fields or {}).items():
            node.append(prop(k, v, (x, y, None), True))
        for n in pins:
            node.append(["pin", Q(n), ["uuid", uid(f"pin-{ref}-{n}")]])
        node.append(["instances", ["project", Q(self.project),
                                   ["path", Q("/" + self.root), ["reference", Q(ref)], ["unit", 1]]]])
        self.items.append(node)

    def passive(self, kind, ref, value, x, y, rot=0, **kw):
        """R/C/F/LED with readable text placement."""
        if kind == "LED":
            kw.setdefault("ref_at", (x + 5.08, y - 1.27, None))
            kw.setdefault("val_at", (x + 8.89, y + 1.27, None))
        elif rot in (0, 180):
            kw.setdefault("ref_at", (x + 2.54, y - 1.27, "left"))
            kw.setdefault("val_at", (x + 2.54, y + 1.27, "left"))
        else:
            kw.setdefault("ref_at", (x, y - 3.81 if kind == "C" else y - 2.54, None))
            kw.setdefault("val_at", (x, y + 3.81 if kind == "C" else y + 2.54, None))
        self.place(f"Device:{kind}", ref, value, x, y, rot, **kw)

    def pin(self, ref, num):
        return self.parts[ref]["pins"][num][:2]

    # ---- drawing ----
    def _u(self, tag):
        self.n_item += 1
        return ["uuid", uid(f"{tag}-{self.n_item}")]

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.items.append(["wire", ["pts", ["xy", *a], ["xy", *b]],
                                   ["stroke", ["width", 0], ["type", "default"]], self._u("wire")])

    def junction(self, x, y):
        self.items.append(["junction", ["at", x, y], ["diameter", 0], ["color", 0, 0, 0, 0], self._u("junc")])

    def label(self, net, x, y, ang=0):
        just = "right bottom" if ang in (180, 270) else "left bottom"
        self.items.append(["label", Q(net), ["at", x, y, ang], ["fields_autoplaced"], _effects(justify=just),
                           self._u("label")])

    def power(self, net, x, y, rot=0):
        self.n_pwr += 1
        below = (net == "GND") != (rot == 180)
        self.place(f"power:{net}", f"#PWR{self.n_pwr:03d}", net, x, y, rot, in_bom=True,
                   val_at=(x, y + (3.81 if below else -3.556), None))

    def flag(self, x, y):
        self.n_pwr += 1
        self.place("power:PWR_FLAG", f"#FLG{self.n_pwr:03d}", "PWR_FLAG", x, y, val_at=(x, y - 3.81, None))

    def nc(self, ref, *nums):
        for n in nums:
            x, y, _ = self.parts[ref]["pins"][n]
            self.parts[ref]["used"].add(n)
            self.items.append(["no_connect", ["at", x, y], self._u("nc")])

    def net(self, ref, num, net, stub=2.54):
        """Attach a net to a pin with a short stub ending in a power symbol or label."""
        x, y, a = self.parts[ref]["pins"][num]
        self.parts[ref]["used"].add(num)
        dx, dy = round(math.cos(math.radians(a))), -round(math.sin(math.radians(a)))
        ex, ey = round(x + dx * stub, 4), round(y + dy * stub, 4)
        self.wire((x, y), (ex, ey))
        if net in POWER:
            self.power(net, ex, ey)
        else:
            self.label(net, ex, ey, int(a))

    def text(self, s, x, y, size=1.27):
        self.items.append(["text", Q(s), ["at", x, y, 0], _effects(size, "left bottom"), self._u("text")])

    def box(self, x1, y1, x2, y2, title):
        self.items.append(["rectangle", ["start", x1, y1], ["end", x2, y2],
                           ["stroke", ["width", 0.2], ["type", "dash"]], ["fill", ["type", "none"]],
                           self._u("rect")])
        self.text(title, x1 + 1.5, y1 + 4, 2)

    def save(self, path):
        title, rev, date = self.meta
        doc = ["kicad_sch", ["version", "20230121"], ["generator", "eeschema"], ["uuid", self.root],
               ["paper", Q("A3")],
               ["title_block", ["title", Q(title)], ["date", Q(date)], ["rev", Q(rev)],
                ["comment", 1, Q("MIT License")]],
               ["lib_symbols", *self.lib_symbols.values()], *self.items,
               ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
        with open(path, "w", encoding="utf-8") as f:
            f.write(dump(doc) + "\n")
