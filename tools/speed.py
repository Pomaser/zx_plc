#!/usr/bin/env python3
"""Speed measurement of the user interface (results: RYCHLOST.md).

    .scratch/venv/bin/python tools/speed.py [zxplc.sna] [--json out.json]
        measures every operation: T-states from the interrupt that reads the key
        to the moment the program waits for the next key (HALT, empty key queue)
    ... --compare before.json after.json      a table (Markdown) of two results
    ... --profile "operation" [--sld FILE]    where the time of one operation goes
        (own time and time including the callees, per routine)
    ... --screens DIR     saves the screen (6912 B) after every operation
    ... --fuzz SEED,N OTHER.sna   plays N random keys into both snapshots; after
        every key the screens and the projects must be equal (it ends when the
        simulation opens: that one depends on the time)

1 frame = 69888 T as in zxrun (70908 T on a real 128K). zxrun has no contended
memory: a real machine is slower, before and after by about the same ratio.
"""
import argparse, hashlib, json, os, random, subprocess, sys, tempfile
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zxrun import Spectrum, KEYMAP, SYM, HL_KIND

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAME = 69888
D, U, L, R = "CS+6", "CS+7", "CS+5", "CS+8"
PGUP, PGDN = "CS+SS+7", "CS+SS+6"
EDIT, BREAK, DEL = "CS+1", "CS+SPACE", "CS+0"


def symbols(path):
    sy = {}
    for line in open(path):
        p = line.split()
        if len(p) >= 3 and p[1] == "EQU":
            sy[p[0].rstrip(":")] = int(p[2], 16)
    return sy


class Meter(Spectrum):
    """zxrun's machine with a T-state clock and a stop at the idle HALT"""
    def __init__(self, sna, step=100):
        super().__init__(sna)
        self.step = step
        self.ft = 0                     # T-states of the current frame
        self.prof = None
        self.kq = None                  # address of kb_head (found below)
        self.queue_addr()
        self.skip(40)

    def queue_addr(self):
        """kb_head / kb_tail from the code of kb_get (no symbols needed):
           ld a,(kb_tail) / ld b,a / ld a,(kb_head) / cp b / jr z / ld e,a"""
        m = bytes(self.m.memory[0x5E00:0x9000])
        i = -1
        while True:
            i = m.index(b"\x3A", i + 1)
            if m[i + 3:i + 5] == b"\x47\x3A" and m[i + 7:i + 9] == b"\xB8\x28" and m[i + 10] == 0x5F:
                self.tail = m[i + 1] | m[i + 2] << 8
                self.head = m[i + 5] | m[i + 6] << 8
                break
        i = m.index(b"\xF5\xC5\xD5\xE5\x2A")        # isr: the frame counter
        self.fr = m[i + 5] | m[i + 6] << 8

    def idle(self):
        m = self.m
        return m.halted and m.memory[self.head] == m.memory[self.tail]

    def go(self):
        """runs ticks_to_stop T (a few more) and counts them"""
        t = self.m.frame_tick
        self.m.run()
        self.ft += (self.m.frame_tick - t) % 100000  # (it wraps there)

    def frame_until(self, stop):
        """one frame; stop: returns the T-states used up to the idle HALT"""
        m, hit = self.m, None
        if stop is None:                    # (nothing to watch: one go)
            while self.ft < FRAME:          # (run() also stops when it wraps)
                m.ticks_to_stop = FRAME - self.ft
                self.go()
        while self.ft < FRAME:         # (the T really used)
            m.ticks_to_stop = min(self.step, FRAME - self.ft)
            self.go()
            if self.prof is not None and not m.halted:
                self.prof(self)
            if stop and hit is None and self.idle():
                hit = self.ft
                break
        while hit is not None and self.ft < FRAME:  # the rest in one go
            m.ticks_to_stop = FRAME - self.ft
            self.go()
        while m.index_rp_kind != HL_KIND:
            m.ticks_to_stop = 1
            self.go()
        self.ft -= FRAME
        if m.iff1:                          # the interrupt (as in zxrun)
            m.halted = 0
            m.iff1 = m.iff2 = 0
            m.sp = (m.sp - 2) & 0xFFFF
            m.memory[m.sp] = m.pc & 0xFF
            m.memory[(m.sp + 1) & 0xFFFF] = m.pc >> 8
            v = (m.i << 8) | 0xFF
            m.pc = m.memory[v] | (m.memory[(v + 1) & 0xFFFF] << 8)
        self.frames += 1
        return hit

    def skip(self, n):
        for _ in range(n):
            self.frame_until(None)

    def settle(self):
        """runs until the program waits for a key"""
        for _ in range(400):
            if self.frame_until(True) is not None:
                return
        raise RuntimeError("the program does not wait for a key")

    def press(self, combo, snap=False):
        """presses a key -> T-states up to the next wait for a key; always in
        the same phase of the cursor blinking (16 frames, cursor on)"""
        self.settle()
        f0 = f = self.m.memory[self.fr] | self.m.memory[self.fr + 1] << 8
        f += 4
        while f % 16 != 2 or (f // 16 - f0 // 16) % 2:
            f += 1
        self.skip(f - f0)
        self.settle()
        self.pressed = set(KEYMAP[k] for k in combo.split("+"))
        t = 0
        for i in range(600):                # (settle ended with an interrupt: its
            if i == 3:                      # handler runs now and sees the key)
                self.pressed = set()
            u = self.frame_until(True)
            if u is not None:
                t = i * FRAME + u
                break
        else:
            raise RuntimeError("no end of the operation")
        scr = bytes(self.m.memory[0x4000:0x5B00]) if snap else None
        self.pressed = set()
        self.skip(4)
        return (t, scr) if snap else t

    def play(self, script):
        for c in script.split():
            if c.startswith("w"):
                self.skip(int(c[1:]))
            elif c.startswith("t:"):
                for ch in c[2:].replace("~", " "):
                    self.press(key_of(ch))
            else:
                n, k = (c.split("*") + [""])[:2] if c[0].isdigit() and "*" in c else (1, c)
                for _ in range(int(n)):
                    self.press(k)


def key_of(ch):
    if ch == " ":
        return "SPACE"
    if ch in SYM:
        return "SS+" + SYM[ch]
    if ch.isalpha():
        return "CS+" + ch if ch.isupper() else ch.upper()
    return ch


# sessions: [(operation, key, keys pressed before it (not measured))]
def pou(n):
    return " ".join([D] * n)


# FBD: the networks copied once more below (a diagram longer than the screen)
FB_MORE = " ".join([PGUP, "SS+A"] + [D] * 9 + ["SS+D", D, "SS+F", D])


def back(start, rows, n=2):
    """keys: scrolled down by n lines, the cursor on the first visible row"""
    return " ".join([start] + [PGUP] * 5 + [D] * (rows + n - 1) + [U] * (rows - 1))


SESSIONS = [
    ("menu", [
        ("Menu: open (POU list, File)", EDIT, ""),
        ("Menu: next item", D, ""),
        ("Menu: previous item", U, ""),
        ("Menu: next title (POUs)", R, ""),
        ("Menu: next title (Edit, 11 items)", R, ""),
        ("Menu: close", BREAK, ""),
        ("Command palette: open", "SS+E", ""),
        ("Command palette: next item", D, ""),
        ("Command palette: a letter", "S", ""),
        ("Command palette: close", BREAK, ""),
        ("Popup: open (Help > Controls)", "C", EDIT + " H"),
        ("POU list: cursor down", D, "ENTER"),
    ]),
    ("IL", [
        ("IL: open the editor", "ENTER", pou(1)),
        ("IL: cursor down", D, ""),
        ("IL: cursor up", U, D),
        ("IL: cursor left", L, ""),
        ("IL: cursor right", R, ""),
        ("IL: page down (redraw)", PGDN, PGDN),
        ("IL: page up (redraw)", PGUP, PGUP),
        ("IL: scroll by one line", D, " ".join([PGUP] * 5 + [D] * 21)),
        ("IL: ENTER, new line", "ENTER", "%s 3*%s" % (PGUP, D)),
        ("IL: a letter", "L", ""),
        ("IL: DELETE", DEL, ""),
        ("IL: DELETE an empty line", DEL, ""),
        ("IL: menu open", EDIT, ""),
        ("IL: menu close", BREAK, ""),
    ]),
    ("LD", [
        ("LD: open the editor", "ENTER", pou(2)),
        ("LD: cursor down", D, D),
        ("LD: cursor up", U, ""),
        ("LD: cursor right", R, ""),
        ("LD: cursor left", L, ""),
        ("LD: page down (redraw)", PGDN, ""),
        ("LD: page up (redraw)", PGUP, U),
        ("LD: scroll by one row", D, " ".join([PGUP] * 5 + [D] * 10)),
        ("LD: element picker", "ENTER", ""),
        ("LD: picker close", BREAK, ""),
        ("LD: insert a wire", "W", "SS+ENTER"),
    ]),
    ("FBD", [
        ("FBD: open the editor", "ENTER", pou(3)),
        ("FBD: cursor down", D, D),
        ("FBD: cursor up", U, ""),
        ("FBD: cursor right", R, ""),
        ("FBD: cursor left", L, ""),
        ("FBD: page down", PGDN, FB_MORE),
        ("FBD: scroll by one row", D, " ".join([PGUP] * 5 + [D] * 10)),
        ("FBD: page up (redraw)", PGUP, " ".join([D] * 9 + [PGUP])),
        ("FBD: element picker", "ENTER", D),
        ("FBD: picker close", BREAK, ""),
    ]),
    ("ST", [
        ("ST: open the editor", "ENTER", pou(4)),
        ("ST: cursor down", D, ""),
        ("ST: cursor up", U, D),
        ("ST: cursor right", R, ""),
        ("ST: cursor left", L, ""),
        ("ST: page down (redraw)", PGDN, ""),
        ("ST: page up (redraw)", PGUP, "%s %s" % (PGDN, PGUP)),
        ("ST: scroll by one line", D, " ".join([PGUP] * 5 + [D] * 21)),
        ("ST: SS+ENTER, new line", "SS+ENTER", "%s 4*%s" % (PGUP, D)),
        ("ST: a letter", "C", ""),
        ("ST: a letter in a longer line", "A", "t:ount~:=~count~+~2~*~"),
        ("ST: DELETE", DEL, ""),
        ("ST: name completion", "SS+SPACE", "t:c"),
    ]),
    ("Global vars", [
        ("Global vars: open", "G", EDIT + " E"),
        ("Global vars: cursor down", D, ""),
        ("Global vars: cursor up", U, ""),
        ("Global vars: cursor right", R, ""),
        ("Global vars: cursor left", L, ""),
        ("Global vars: page down (redraw)", PGDN, PGDN),
        ("Global vars: page up (redraw)", PGUP, PGUP),
        ("Global vars: scroll by one line", D, " ".join([PGUP] * 5 + [D] * 21)),
        ("Global vars: filter (redraw)", "SS+F", ""),
        ("Global vars: a letter", "X", ""),
        ("Global vars: DELETE", DEL, ""),
    ]),
    ("POU list", [
        ("POU list: open", "M", pou(1) + " ENTER " + EDIT + " P"),
    ]),
    ("IL back", [("IL: scroll back by one line", U, back(pou(1) + " ENTER", 22))]),
    ("LD back", [("LD: scroll back by one row", U, back(pou(2) + " ENTER", 11))]),
    ("FBD back", [("FBD: scroll back by one row", U, back(pou(3) + " ENTER " + FB_MORE, 11))]),
    ("ST back", [("ST: scroll back by one line", U, back(pou(4) + " ENTER", 22, 16))]),
    ("Global vars back", [("Global vars: scroll back by one line", U, back(EDIT + " E G", 22))]),
]


def measure(sna, screens=None, only=None, profile=None, step=100):
    res = {}
    for name, ops in SESSIONS:
        if only and not any(only == o for o, _, _ in ops):
            continue
        z = Meter(sna, step)
        for op, key, before in ops:
            z.play(before)
            if profile and op == only:
                z.settle()
                z.step = 20
                z.prof = profile
            t, scr = z.press(key, True)
            z.prof = None
            z.step = step
            res[op] = t
            if screens is not None:
                screens[op] = scr
            if op == only:
                return res
    return res


# ---- the profile: samples of PC, the callers found on the stack
class Profile:
    def __init__(self, sld):
        self.lab = {}                       # bank -> sorted [(address, name)]
        lines = {}
        for line in open(sld):
            p = line.rstrip("\n").split("|")
            if len(p) >= 8 and p[6] == "F":
                lines.setdefault(int(p[4]), {})[int(p[5])] = p[7]
        for b, d in lines.items():
            self.lab[b] = sorted(d.items())
        self.own, self.incl, self.n = Counter(), Counter(), 0

    def name(self, bank, a):
        import bisect
        b = 5 if a < 0x8000 else 2 if a < 0xC000 else bank
        t = self.lab.get(b, [])
        i = bisect.bisect_right(t, (a, "\xff")) - 1
        if i < 0:
            t2 = self.lab.get(5, [])
            return t2[-1][1] if b == 2 and t2 else hex(a)
        return t[i][1]

    def __call__(self, z):
        m, mem = z.m, z.m.memory
        bank = z.cur_bank
        self.n += 1
        own = self.name(bank, m.pc)
        self.own[own] += 1
        seen, sp = {own}, m.sp
        while sp < 0x5DFE:
            r = mem[sp] | mem[sp + 1] << 8
            sp += 2
            if r < 0x5E03:
                continue
            def rd(a):
                return z.bank_bytes(bank, a, 1)[0] if a >= 0xC000 else mem[a]
            if rd(r - 3) in (0xCD, 0xC4, 0xCC, 0xD4, 0xDC, 0xE4, 0xEC, 0xF4, 0xFC) \
                    or 0x5E00 < r - 6 and rd(r - 6) == 0xCD:
                f = self.name(bank, r - 3)
                seen.add(f)
                if f.startswith("bcall_") and sp < 0x5DFE and mem[sp] < 8:
                    bank = mem[sp]          # the caller's bank
        for f in seen:
            self.incl[f] += 1

    def report(self, t, top=28):
        print("%-28s %6s %9s     %-28s %6s" % ("own time", "%", "T", "with callees", "%"))
        for (a, i), (b, j) in zip(self.own.most_common(top), self.incl.most_common(top)):
            print("%-28s %5.1f%% %9d     %-28s %5.1f%%" % (
                a, 100 * i / self.n, t * i / self.n, b, 100 * j / self.n))


def fuzz_keys(seed, n):
    rnd = random.Random(seed)
    keys = ([D, U, L, R] * 6 + [PGUP, PGDN, "CS+SS+5", "CS+SS+8", "CS+SS+0"] * 2 + ["ENTER"] * 5
            + [DEL] * 3 + [BREAK] * 3 + [EDIT] * 2 + ["SS+ENTER", "SS+I", "SS+U", "SS+Y", "SS+A", "SS+D", "SS+F",
               "SS+F", "SS+E", "SS+G", "SS+X", "SS+W", "SS+SPACE", "SPACE", "SPACE"]
            + ["SS+" + k for k in "ZMNLOKJ58"] + list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") + ["CS+" + c for c in "ATX"])
    return [rnd.choice(keys) for _ in range(n)]


def fuzz_states(z, keys):
    """the hash of the screen and of the project after every key"""
    for k in keys:
        try:
            _, s = z.press(k, True)
        except RuntimeError:                # (the tape: it does not wait for a key)
            yield "busy"
            return
        if s[6144 + 21 * 32 + 8] & 0x78 == 0x78:    # the simulation: it runs in
            yield "simulation"                      # real time
            return
        yield hashlib.md5(s + bytes(z.m.memory[0x9000:0xC000])).hexdigest()


def fuzz(sna_a, sna_b, seed, n):
    """the same random keys into two builds; the first difference is reported.
    The states of build A are kept in the temporary folder"""
    keys = fuzz_keys(seed, n)
    tag = hashlib.md5(open(sna_a, "rb").read() + repr(keys).encode()).hexdigest()
    cache = os.path.join(tempfile.gettempdir(), "zxplc-fuzz-%s.json" % tag)
    if os.path.exists(cache):
        want = json.load(open(cache))
    else:
        want = list(fuzz_states(Meter(sna_a, 2000), keys))
        json.dump(want, open(cache, "w"))
    for i, h in enumerate(fuzz_states(Meter(sna_b, 2000), keys)):
        if h != want[i]:
            print("seed %d: differs after key %d: %s" % (seed, i, " ".join(keys[:i + 1])))
            for name, sna in (("a", sna_a), ("b", sna_b)):
                z = Meter(sna, 2000)
                try:
                    for k in keys[:i + 1]:
                        z.press(k)
                except RuntimeError:
                    pass
                z.png(os.path.join(tempfile.gettempdir(), "fuzz%d_%s.png" % (seed, name)))
            return False
    return True


def compare(a, b):
    a, b = json.load(open(a)), json.load(open(b))
    print("| Operace | před (T) | snímků | po (T) | snímků | úspora |")
    print("|---|--:|--:|--:|--:|--:|")
    for op in a:
        x, y = a[op], b[op]
        print("| %s | %d | %.2f | %d | %.2f | %.0f %% |" % (op, x, x / FRAME, y, y / FRAME, 100 * (x - y) / x))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sna", nargs="?", default=os.path.join(ROOT, "zxplc.sna"))
    ap.add_argument("--json")
    ap.add_argument("--compare", nargs=2)
    ap.add_argument("--profile")
    ap.add_argument("--sld")
    ap.add_argument("--screens")
    ap.add_argument("--fuzz", nargs=2, metavar=("SEED,N", "OTHER"))
    a = ap.parse_args()
    if a.compare:
        return compare(*a.compare)
    if a.fuzz:
        s, n = map(int, a.fuzz[0].split(","))
        sys.exit(0 if fuzz(a.fuzz[1], a.sna, s, n) else 1)
    if a.profile:
        sld = a.sld
        if not sld:                         # (labels of the current sources)
            sld = os.path.join(tempfile.mkdtemp(), "zxplc.sld")
            subprocess.run(["sjasmplus", "--nologo", "--fullpath", "--sld=" + sld, "main.asm"],
                           cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p = Profile(sld)
        t = measure(a.sna, only=a.profile, profile=p)[a.profile]
        print("%s: %d T = %.2f frames" % (a.profile, t, t / FRAME))
        p.report(t)
        return
    scr = {} if a.screens else None
    res = measure(a.sna, scr)
    for op, t in res.items():
        print("%-38s %9d T %7.2f frames" % (op, t, t / FRAME))
    if a.screens:
        os.makedirs(a.screens, exist_ok=True)
        for i, (op, s) in enumerate(scr.items()):
            open(os.path.join(a.screens, "%02d.scr" % i), "wb").write(s)
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
