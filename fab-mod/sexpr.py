"""S-expressions as KiCad writes them: read into nested lists, write back out.

A quoted string is a `Q`; a bare word or number stays a plain `str`, `int` or `float`.
Standard library only, and it runs on Python 3.10.
"""


class Q(str):
    """A string that is written in double quotes."""


def parse(text):
    """Read one S-expression and return it as nested lists."""
    pos = 0
    length = len(text)
    stack = [[]]
    while pos < length:
        ch = text[pos]
        if ch in " \t\r\n":
            pos += 1
        elif ch == "(":
            new = []
            stack[-1].append(new)
            stack.append(new)
            pos += 1
        elif ch == ")":
            stack.pop()
            if not stack:
                raise ValueError("unbalanced ')' at %d" % pos)
            pos += 1
        elif ch == '"':
            pos += 1
            out = []
            while True:
                ch = text[pos]
                if ch == "\\":
                    nxt = text[pos + 1]
                    out.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
                    pos += 2
                elif ch == '"':
                    pos += 1
                    break
                else:
                    out.append(ch)
                    pos += 1
            stack[-1].append(Q("".join(out)))
        else:
            start = pos
            while pos < length and text[pos] not in ' \t\r\n()"':
                pos += 1
            stack[-1].append(text[start:pos])
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("expected exactly one expression")
    return stack[0][0]


def atom(value):
    if isinstance(value, Q):
        escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        return '"%s"' % escaped
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        text = ("%.6f" % value).rstrip("0").rstrip(".")
        return "0" if text in ("-0", "") else text
    return str(value)


def dump(node, depth=0):
    """Write nested lists as KiCad lays them out: one child list per line."""
    pad = "\t" * depth
    if not isinstance(node, list):
        return pad + atom(node)
    if not any(isinstance(item, list) for item in node):
        return pad + "(" + " ".join(atom(item) for item in node) + ")"
    head = []
    rest = list(node)
    while rest and not isinstance(rest[0], list):
        head.append(atom(rest.pop(0)))
    lines = [pad + "(" + " ".join(head)]
    for item in rest:
        lines.append(dump(item, depth + 1))
    lines.append(pad + ")")
    return "\n".join(lines)


def find(node, name):
    """The first child list of `node` that starts with `name`, or None."""
    for item in node:
        if isinstance(item, list) and item and item[0] == name:
            return item
    return None


def find_all(node, name):
    return [item for item in node if isinstance(item, list) and item and item[0] == name]


def cut(text, opening):
    """The balanced expression in `text` that starts with the string `opening`."""
    start = text.find(opening)
    if start < 0:
        return None
    depth = 0
    pos = start
    in_string = False
    while pos < len(text):
        ch = text[pos]
        if in_string:
            if ch == "\\":
                pos += 1
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start:pos + 1]
        pos += 1
    raise ValueError("unbalanced expression after %r" % opening)
