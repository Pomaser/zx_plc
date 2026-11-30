"""Minimal S-expression reader / writer for KiCad files."""
import re

_TOK = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))')


class Sym(str):
    """An unquoted atom (keyword / number)."""


def parse(text):
    stack, cur = [], []
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOK.match(text, pos)
        if not m:
            if text[pos:].strip() == '':
                break
            raise ValueError('bad token at %d' % pos)
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif m.group(3):
            s = m.group(3)[1:-1]
            cur.append(re.sub(r'\\(.)', lambda m: '\n' if m.group(1) == 'n'
                              else m.group(1), s))
        else:
            cur.append(Sym(m.group(4)))
    return cur[0]


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') \
        .replace('\n', '\\n') + '"'


def dump(e, ind=0):
    """Write a tree; strings are quoted unless they are Sym."""
    if not isinstance(e, list):
        if isinstance(e, Sym):
            return str(e)
        if isinstance(e, bool):
            return 'yes' if e else 'no'
        if isinstance(e, (int, float)):
            return fmt(e)
        return q(e)
    simple = all(not isinstance(x, list) for x in e)
    if simple:
        return '(' + ' '.join(dump(x) for x in e) + ')'
    out = '(' + dump(e[0])
    for x in e[1:]:
        if isinstance(x, list):
            out += '\n' + '\t' * (ind + 1) + dump(x, ind + 1)
        else:
            out += ' ' + dump(x)
    return out + '\n' + '\t' * ind + ')'


def fmt(v):
    if isinstance(v, int):
        return str(v)
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def find(e, key):
    for x in e:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]
