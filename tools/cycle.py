#!/usr/bin/env python3
"""PLC cycle time of the simulation, measured in the emulator.

    .scratch/venv/bin/python tools/cycle.py [zxplc.sna] [--sym zxplc.sym]
        the demo project in RUN on every page (monitor of each POU, watch,
        trend), idle and with keys pressed: the time between the starts of two
        scans and the length of a scan, in ms (1 frame = 20 ms)
    ... --limit MS    exit code 1 if a cycle was longer
"""
import argparse, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from speed import Meter, FRAME, ROOT, D, U, EDIT, symbols
from zxrun import KEYMAP

MS = FRAME / 20.0
STEP = 150
CASES = []
for n, name in enumerate(["MAIN", "DEMO_IL", "DEMO_LD", "DEMO_FBD", "DEMO_ST"]):
    CASES.append(("monitor " + name, n, "", ""))
    CASES.append(("monitor %s, keys" % name, n, "", "1 2 CS+6 3 CS+7 B 4 B CS+6 CS+6 1"))
CASES += [("watch", 0, "W", ""), ("watch, keys", 0, "W", "1 CS+6 2 CS+6 3 CS+7 1 4"),
          ("trend", 0, "G", ""), ("trend, keys", 0, "G", "1 2 1 3 4 2 1"),
          ("page changes", 1, "", "W M G W M G G W M"),
          ("menu", 1, "", EDIT + " CS+6 CS+8 CS+SPACE " + EDIT + " CS+SPACE")]


def run(case):
    sna, sym, (name, pou, before, keys) = case
    sy = symbols(sym)
    z = Meter(sna, STEP)
    z.play(" ".join([D] * pou + (["ENTER"] if 1 else [])))
    a, b, c = sy["vm_scan"], sy["vm_scan0"], sy["RT_SW"]
    z.press(EDIT); z.press("O")
    log, st = [], {"t": 0, "in": False, "n": 0}
    m = z.m

    def frame():
        """one frame in small steps; the starts and ends of the scans"""
        while z.ft < FRAME:
            f0 = z.ft
            m.ticks_to_stop = min(STEP, FRAME - z.ft)
            z.go()
            st["t"] += z.ft - f0
            pc = m.pc
            if (m.memory[sy["cur_bank"]] & 7) == 4 and a <= pc < b and not st["in"]:
                st["in"] = True
                log.append([st["t"], None])
            elif st["in"] and m.memory[sy["cur_bank"]] != 4:
                st["in"] = False
                log[-1][1] = st["t"]
        z.frame_until(None)

    def hold(k, n):
        z.pressed = set(KEYMAP[q] for q in k.split("+")) if k else set()
        for _ in range(n):
            frame()
    hold("R", 4); hold("", 60)
    if before:
        hold(before, 4); hold("", 40)
    log.clear()
    if keys:
        for k in keys.split():
            hold(k, 4); hold("", 26)
    else:
        hold("", 400)
    iv = [y[0] - x[0] for x, y in zip(log, log[1:])]
    ln = [e - s for s, e in log if e]
    sw = [m.memory[c + 2 * i] * 20 for i in range(3)]
    return name, len(iv), sum(iv) / len(iv) / MS, max(iv) / MS, sum(ln) / len(ln) / MS, max(ln) / MS, sw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sna", nargs="?", default=os.path.join(ROOT, "zxplc.sna"))
    ap.add_argument("--sym", default=os.path.join(ROOT, "zxplc.sym"))
    ap.add_argument("--limit", type=float)
    a = ap.parse_args()
    print("| Case | scans | cycle avg | cycle max | scan avg | scan max | %SW0 / 1 / 2 |")
    print("|---|--:|--:|--:|--:|--:|---|")
    worst = 0
    with ProcessPoolExecutor(min(12, os.cpu_count() // 2 or 1)) as ex:
        for r in ex.map(run, [(a.sna, a.sym, c) for c in CASES]):
            print("| %s | %d | %.1f | %.1f | %.1f | %.1f | %s |" % (r[:6] + (" / ".join(map(str, r[6])),)))
            worst = max(worst, r[3])
    print("\nlongest cycle: %.1f ms" % worst)
    if a.limit and worst >= a.limit:
        sys.exit(1)


if __name__ == "__main__":
    main()
