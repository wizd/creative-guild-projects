"""Minimal S-expression reader/writer for KiCad files."""


class Q(str):
    """A quoted string atom."""


def parse(text):
    stack, cur, i, n = [], [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "(":
            stack.append(cur)
            cur = []
            i += 1
        elif c == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
            i += 1
        elif c == '"':
            j, buf = i + 1, []
            while text[j] != '"':
                if text[j] == "\\":
                    j += 1
                    buf.append({"n": "\n", "t": "\t"}.get(text[j], text[j]))
                else:
                    buf.append(text[j])
                j += 1
            cur.append(Q("".join(buf)))
            i = j + 1
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()"':
                j += 1
            cur.append(text[i:j])
            i = j
    return cur[0]


def _atom(a):
    if isinstance(a, Q):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(a, float):
        return f"{a:.4f}".rstrip("0").rstrip(".") if a else "0"
    return str(a)


def dump(node, depth=0):
    if not isinstance(node, list):
        return _atom(node)
    if all(not isinstance(x, list) for x in node):
        return "(" + " ".join(_atom(x) for x in node) + ")"
    pad = "  " * (depth + 1)
    out, i = "(", 0
    while i < len(node) and not isinstance(node[i], list):
        out += (" " if i else "") + _atom(node[i])
        i += 1
    for x in node[i:]:
        out += "\n" + pad + dump(x, depth + 1)
    return out + ")"


def find(node, key):
    return next((x for x in node if isinstance(x, list) and x and x[0] == key), None)


def findall(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]
