"""极简 S 表达式读写（KiCad 文件用）。原子是 str；带引号的字符串用 Q 包装以便原样写回。"""
import re


class Q(str):
    """带引号的字符串。"""


_TOK = re.compile(r'\(|\)|"((?:[^"\\]|\\.)*)"|[^\s()"]+')


def loads(text):
    stack = [[]]
    for m in _TOK.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        elif t[0] == '"':
            stack[-1].append(Q(m.group(1).replace('\\"', '"').replace("\\\\", "\\")))
        else:
            stack[-1].append(t)
    return stack[0][0]


def dumps(node, depth=0):
    if isinstance(node, list):
        if not any(isinstance(c, list) for c in node):
            return "(" + " ".join(dumps(c) for c in node) + ")"
        out, pad = "(", "\n" + "\t" * (depth + 1)
        for i, c in enumerate(node):
            if isinstance(c, list):
                out += pad + dumps(c, depth + 1)
            else:
                out += (" " if i else "") + dumps(c)
        return out + "\n" + "\t" * depth + ")"
    if isinstance(node, Q):
        return '"' + node.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return str(node)


def find(node, key):
    return next((c for c in node if isinstance(c, list) and c and c[0] == key), None)


def findall(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]
