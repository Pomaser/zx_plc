#!/usr/bin/env python3
"""ZX-PLC-IO24: logic simulation of the whole board from the exported netlist.

    python3 check_logic.py NETLIST.net

Every chip gets a behavioural model from its data sheet (74HCT14 / 688 / 238
/ 74 / 541 / 245, 82C55A in mode 0, TLP291-4, VN808CM-E); the passive parts
only connect (series R / LED / zener carry the input current, a resistor to
a supply is a pull-up / pull-down). A test bench then drives Z80 I/O cycles
on the pins of the bus socket J1 and checks the terminals X1-X4 and the
data bus. The pin numbers of J1 (Sinclair Wiki, ZX Spectrum 128 edge
connector) and of the 82C55A in PLCC-44 (Intersil data sheet) are written
here independently of gen_sch.py, so the test checks the schematic, not its
generator.
"""
import sys

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from sexpr import find, findall, parse  # noqa: E402

# ---- the bus socket (upper row U = component side, lower row L)
J1 = {'A0': 'L9', 'A1': 'L10', 'A2': 'L11', 'A3': 'L12', 'A4': 'L24', 'A5': 'L23',
      'A6': 'L22', 'A7': 'L21', 'D0': 'U6', 'D1': 'U7', 'D2': 'U8', 'D3': 'U11',
      'D4': 'U12', 'D5': 'U10', 'D6': 'U9', 'D7': 'U3', 'IORQ': 'U17', 'RD': 'U18',
      'WR': 'U19', 'M1': 'U24', 'RESET': 'L20', '+5V': 'L3', '+9V': 'L4', 'GND': 'L6'}
# ---- 82C55A PLCC-44 (Intersil): name -> pin
P55 = {'D0': 38, 'D1': 37, 'D2': 36, 'D3': 35, 'D4': 33, 'D5': 32, 'D6': 31, 'D7': 30,
       'RD': 6, 'WR': 40, 'CS': 7, 'A0': 10, 'A1': 9, 'RESET': 39, 'VCC': 29, 'GND': 8,
       'PA0': 5, 'PA1': 4, 'PA2': 3, 'PA3': 2, 'PA4': 44, 'PA5': 43, 'PA6': 42, 'PA7': 41,
       'PB0': 20, 'PB1': 21, 'PB2': 22, 'PB3': 24, 'PB4': 25, 'PB5': 26, 'PB6': 27, 'PB7': 28,
       'PC0': 16, 'PC1': 17, 'PC2': 18, 'PC3': 19, 'PC4': 15, 'PC5': 14, 'PC6': 13, 'PC7': 11}

HI, LO, Z = 1, 0, None


class Board:
    def __init__(self, netfile):
        t = parse(open(netfile).read())
        self.val = {}
        for c in findall(find(t, 'components'), 'comp'):
            self.val[find(c, 'ref')[1]] = find(c, 'value')[1]
        self.net = {}            # (ref, pin) -> net
        self.pins = {}           # net -> [(ref, pin)]
        for n in findall(find(t, 'nets'), 'net'):
            name = find(n, 'name')[1]
            for nd in findall(n, 'node'):
                k = (find(nd, 'ref')[1], find(nd, 'pin')[1])
                self.net[k] = name
                self.pins.setdefault(name, []).append(k)
        self.ff = {}             # flip-flop state
        self.p55 = {'ctrl': 0x9B, 'pc': 0, 'pa': 0, 'pb': 0, 'hold_c': 0xFF}
        self.prev = {}

    def n(self, ref, pin):
        return self.net.get((ref, str(pin)))

    def refs(self, prefix_value):
        return sorted(r for r, v in self.val.items() if v.startswith(prefix_value))

    # ------------------------------------------------------------------ solve
    def solve(self, ext, v24=True, v5=True):
        """ext: {net: value} driven from outside (bus, terminals). Returns
        {net: value} after the chips settle."""
        fixed = {'GND': LO, 'GNDPWR': LO, '+5V': HI if v5 else LO,
                 '+24V': HI if v24 else LO, '+5VP': HI if v24 else LO}
        for _ in range(60):
            v = dict(fixed)
            v.update(ext)
            v.update(self.drive(getattr(self, '_last', {}), v24, v5))
            # weak pulls where nothing drives
            for net, val in self.pulls().items():
                v.setdefault(net, val)
            if v == getattr(self, '_last', None):
                break
            self._last = v
        self.edges(v)
        return v

    def pulls(self):
        out = {}
        for r, val in self.val.items():
            if not r.startswith('R'):
                continue
            a, b = self.n(r, 1), self.n(r, 2)
            for x, y in ((a, b), (b, a)):
                if y in ('+5V',):
                    out.setdefault(x, HI)
                elif y in ('GND', 'GNDPWR'):
                    out.setdefault(x, LO)
        return out

    def led_on(self, opto, unit, v, v24):
        """Input / output opto LED: anode reached (through series R / LED /
        zener) from a driven-high net, cathode on its ground."""
        a, k = {1: (1, 2), 2: (3, 4), 3: (5, 6), 4: (7, 8)}[unit]
        anode, cath = self.n(opto, a), self.n(opto, k)
        if cath not in ('GND', 'GNDPWR'):
            return False
        seen, todo = {anode}, [anode]
        while todo:
            x = todo.pop()
            if v.get(x) == HI and x not in ('+5V', '+5VP'):
                return True
            for (ref, pin) in self.pins.get(x, []):
                if ref == opto or ref[0] not in 'RD' or ref.startswith('D1') and \
                        self.val[ref] == '1N4148W':
                    continue
                other = self.n(ref, 2 if pin == '1' else 1)
                if other and other not in seen and other not in ('GND', 'GNDPWR'):
                    seen.add(other)
                    todo.append(other)
        return False

    def drive(self, v, v24, v5):
        d = {}
        g = lambda ref, pin: v.get(self.n(ref, pin))
        if not v5:
            return d
        # 74HCT14
        for u in self.refs('74HCT14'):
            for i, o in ((1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12)):
                x = g(u, i)
                if x is not None:
                    d[self.n(u, o)] = 1 - x
        # 74HCT688: /P=Q (19) = 0 when /G = 0 and P == Q
        for u in self.refs('74HCT688'):
            P = (2, 4, 6, 8, 11, 13, 15, 17)
            Q = (3, 5, 7, 9, 12, 14, 16, 18)
            eq = g(u, 1) == LO and all(g(u, p) == g(u, q) and g(u, p) is not None
                                       for p, q in zip(P, Q))
            d[self.n(u, 19)] = LO if eq else HI
        # 74HCT238: Y_i = 1 when /E1 = /E2 = 0, E3 = 1, A = i
        for u in self.refs('74HCT238'):
            en = g(u, 4) == LO and g(u, 5) == LO and g(u, 6) == HI
            a = (g(u, 1) or 0) + 2 * (g(u, 2) or 0) + 4 * (g(u, 3) or 0)
            for i, pin in enumerate((15, 14, 13, 12, 11, 10, 9, 7)):
                nn = self.n(u, pin)
                if nn:
                    d[nn] = HI if en and a == i else LO
        # 74HCT74 (state kept in self.ff, updated in edges())
        for u in self.refs('74HCT74'):
            for unit, (q, qn) in ((1, (5, 6)), (2, (9, 8))):
                s = self.ff.get((u, unit), 0)
                if self.n(u, q):
                    d[self.n(u, q)] = s
                if self.n(u, qn):
                    d[self.n(u, qn)] = 1 - s
        # 74HCT541
        for u in self.refs('74HCT541'):
            if g(u, 1) == LO and g(u, 19) == LO:
                for i in range(8):
                    x = g(u, 2 + i)
                    if x is not None:
                        d[self.n(u, 18 - i)] = x
        # 74HCT245: /OE 19, DIR 1 (1: A -> B)
        for u in self.refs('74HCT245'):
            if g(u, 19) == LO:
                for i in range(8):
                    a, b = self.n(u, 2 + i), self.n(u, 18 - i)
                    if g(u, 1) == HI and v.get(a) is not None and a not in d:
                        d[b] = v[a]
                    elif g(u, 1) == LO and v.get(b) is not None:
                        d[a] = v[b]
        # 82C55A
        for u in self.refs('82C55A'):
            p = self.p55
            c = p['ctrl']
            dirs = {'PA': c & 0x10, 'PB': c & 0x02, 'PCL': c & 0x01, 'PCH': c & 0x08}
            for port in ('PA', 'PB', 'PC'):
                for b in range(8):
                    nn = self.n(u, P55['%s%d' % (port, b)])
                    inp = dirs['PCL' if port == 'PC' and b < 4 else
                               'PCH' if port == 'PC' else port]
                    if not inp:
                        d[nn] = (p[port.lower()] >> b) & 1
                    elif port == 'PC' and v.get(nn) is None:
                        d[nn] = (p['hold_c'] >> b) & 1          # bus hold to 1
            if g(u, P55['CS']) == LO and g(u, P55['RD']) == LO:
                a = (g(u, P55['A0']) or 0) + 2 * (g(u, P55['A1']) or 0)
                if a < 3:
                    port = 'PA PB PC'.split()[a]
                    val = 0
                    for b in range(8):
                        val |= (v.get(self.n(u, P55['%s%d' % (port, b)])) or 0) << b
                    for b in range(8):
                        d[self.n(u, P55['D%d' % b])] = (val >> b) & 1
        # TLP291-4 optocouplers: transistor = switch collector-emitter
        for u in self.refs('TLP291-4'):
            for unit, (c, e) in ((1, (16, 15)), (2, (14, 13)), (3, (12, 11)), (4, (10, 9))):
                if self.led_on(u, unit, v, v24):
                    cn, en = self.n(u, c), self.n(u, e)
                    if en in ('GND', 'GNDPWR'):
                        d[cn] = LO
                    elif cn in ('+5VP', '+5V'):
                        d[en] = HI if v.get(cn) == HI else LO
        # VN808: OUTn = IN n (with VCC)
        for u in self.refs('VN808'):
            for k in range(8):
                x = g(u, 6 + k)
                for pin in (36 - 2 * k, 35 - 2 * k):
                    d[self.n(u, pin)] = HI if (x == HI and v24) else LO
        return d

    def edges(self, v):
        g = lambda ref, pin: v.get(self.n(ref, pin))
        for u in self.refs('74HCT74'):
            for unit, (r, dd, c, s) in ((1, (1, 2, 3, 4)), (2, (13, 12, 11, 10))):
                key = (u, unit)
                clk = g(u, c)
                if g(u, s) == LO:
                    self.ff[key] = 1
                elif g(u, r) == LO:
                    self.ff[key] = 0
                elif self.prev.get(key) == LO and clk == HI:
                    self.ff[key] = g(u, dd) or 0
                self.prev[key] = clk
        for u in self.refs('82C55A'):
            p = self.p55
            if g(u, P55['RESET']) == HI:
                p.update(ctrl=0x9B, pa=0, pb=0, pc=0)
            wr = g(u, P55['WR'])
            if self.prev.get('wr55') == LO and wr == HI and self.prev.get('cs55') == LO:
                data = sum((self.prev_d.get(b) or 0) << b for b in range(8))
                a = self.prev_a
                if a == 3 and data & 0x80:
                    p.update(ctrl=data, pa=0, pb=0, pc=0)
                elif a == 3:
                    bit = (data >> 1) & 7
                    p['pc'] = (p['pc'] | (1 << bit)) if data & 1 else (p['pc'] & ~(1 << bit))
                elif a < 3:
                    p[['pa', 'pb', 'pc'][a]] = data
            self.prev['wr55'] = wr
            self.prev['cs55'] = g(u, P55['CS'])
            self.prev_d = {b: g(u, P55['D%d' % b]) for b in range(8)}
            self.prev_a = (g(u, P55['A0']) or 0) + 2 * (g(u, P55['A1']) or 0)


class Bench:
    def __init__(self, board):
        self.b = board
        self.inputs = [0] * 16
        self.v24 = True
        self.v5 = True
        self.idle = {'IORQ': 1, 'RD': 1, 'WR': 1, 'M1': 1, 'RESET': 1}
        self.addr = 0xFE
        self.state = None

    def jnet(self, sig):
        return self.b.n('J1', J1[sig])

    def apply(self, bus, data=None):
        ext = {}
        for s, x in bus.items():
            ext[self.jnet(s)] = x
        for i in range(8):
            ext[self.jnet('A%d' % i)] = (self.addr >> i) & 1
            if data is not None:
                ext[self.jnet('D%d' % i)] = (data >> i) & 1
        for k in range(16):
            x = 'X1' if k < 8 else 'X2'
            ext[self.b.n(x, k % 8 + 1)] = self.inputs[k]
        self.state = self.b.solve(ext, self.v24, self.v5)
        return self.state

    def reset(self):
        self.apply(dict(self.idle, RESET=0))
        self.apply(self.idle)

    def out(self, port, val, m1=1):
        self.addr = port
        self.apply(self.idle, val)
        self.apply(dict(self.idle, IORQ=0, WR=0, M1=m1), val)
        self.apply(self.idle, val)
        self.apply(self.idle)

    def inp(self, port, m1=1):
        """Returns the byte on the data bus during the read, None per bit if
        nobody drives it."""
        self.addr = port
        self.apply(self.idle)
        s = self.apply(dict(self.idle, IORQ=0, RD=0 if m1 else 1, M1=m1))
        bits = [s.get(self.jnet('D%d' % i)) for i in range(8)]
        self.apply(self.idle)
        if any(x is None for x in bits):
            return None if all(x is None for x in bits) else bits
        return sum(x << i for i, x in enumerate(bits))

    def outputs(self):
        s = self.apply(self.idle)
        return sum((s.get(self.b.n('X3', k + 1)) == HI) << k for k in range(8))


def main():
    b = Board(sys.argv[1])
    t = Bench(b)
    fails = []

    def check(name, got, want):
        ok = got == want
        print('%-58s %s' % (name, 'ok' if ok else 'FAIL: got %r, want %r' % (got, want)))
        if not ok:
            fails.append(name)

    # terminal sanity: supply pins
    check('X4: 1 = +24V in, 2/4 = 0 V, 3 = +24 V (fused)',
          (b.n('X4', 1), b.n('X4', 2), b.n('X4', 3), b.n('X4', 4)),
          ('/Outputs/+24V_IN', 'GNDPWR', '+24V', 'GNDPWR'))
    t.reset()
    check('after reset: all outputs off (port C bus-hold = 1)', t.outputs(), 0)
    t.out(0x5F, 0xFF)
    check('PC written before a mode word: outputs stay off', t.outputs(), 0)
    t.out(0x7F, 0x92)
    check('mode word 0x92: outputs enabled, latch cleared', t.outputs(), 0)
    for k in range(8):
        t.out(0x5F, 1 << k)
        check('OUT (0x5F),%02X -> only %%QX0.%d (X3 pin %d) on' % (1 << k, k, k + 1),
              t.outputs(), 1 << k)
    t.out(0x5F, 0x00)
    # ZX-PLC ur_toggle detection
    t.out(0x7F, 0x92)
    t.out(0x5F, 0x55)
    check('ur_toggle: IN (0x5F) after OUT 0x55', t.inp(0x5F), 0x55)
    t.out(0x5F, 0xAA)
    check('ur_toggle: IN (0x5F) after OUT 0xAA', t.inp(0x5F), 0xAA)
    t.out(0x5F, 0x00)
    for k in range(16):
        t.inputs = [0] * 16
        t.inputs[k] = 1
        port, bit = (0x1F, k) if k < 8 else (0x3F, k - 8)
        check('24 V on %%IX%d.%d (%s pin %d) -> IN (0x%02X) = %02X' % (
            k // 8, k % 8, 'X1' if k < 8 else 'X2', k % 8 + 1, port, 1 << bit),
            (t.inp(0x1F), t.inp(0x3F)),
            (1 << bit, 0) if k < 8 else (0, 1 << bit))
    t.inputs = [1] * 16
    check('all inputs on -> PA, PB = FF, FF', (t.inp(0x1F), t.inp(0x3F)), (0xFF, 0xFF))
    t.inputs = [0] * 16
    check('all inputs off -> PA, PB = 00, 00', (t.inp(0x1F), t.inp(0x3F)), (0, 0))
    # the board must not drive the bus outside its ports
    for port in (0xFE, 0x9F, 0x1E, 0x3B, 0xDF, 0xFD, 0x0F, 0x17):
        check('IN (0x%02X): data bus not driven' % port, t.inp(port), None)
    check('interrupt acknowledge (M1 + IORQ) at 0x1F: not driven', t.inp(0x1F, m1=0), None)
    # output enable flip-flop
    t.out(0x5F, 0x81)
    check('outputs on again', t.outputs(), 0x81)
    t.out(0x7F, 0x03)
    check('bit set word (D7 = 0) keeps the outputs enabled', t.outputs() & 0x81, 0x81)
    t.out(0x7F, 0x9B)
    check('mode word 0x9B (all inputs) -> outputs off', t.outputs(), 0)
    t.out(0x5F, 0xFF)
    check('PC write while disabled -> still off', t.outputs(), 0)
    t.out(0x7F, 0x92)
    t.out(0x5F, 0x0F)
    t.v24 = False
    check('24 V supply off -> outputs off', t.outputs(), 0)
    t.v24 = True
    t.reset()
    check('reset (button / computer) -> outputs off', t.outputs(), 0)
    t.out(0x7F, 0x92)
    t.out(0x5F, 0xF0)
    t.v5 = False
    check('computer off (no +5 V) -> outputs off', t.outputs(), 0)
    t.v5 = True
    print('\n%d checks failed' % len(fails) if fails else '\nall logic checks passed')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
