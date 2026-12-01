#!/usr/bin/env python3
"""Silkscreen of zx-io24.kicad_pcb: no text on pads, clear labels.

Runs with KiCad's Python (pcbnew), after gen_pcb.py / route.py:
    flatpak run --command=python3 org.kicad.kicad silk.py
- The parts of the dense rows (the input columns, the output optos' 1k /
  pull-downs, the output LEDs) get their reference rotated in line with the
  part; the ones without room go to F.Fab and a legend ("IN n = column n:
  R1nn D1nn ...") is added.
- Every other reference is placed next to its footprint (at most 3 mm away,
  1.0 or 0.8 mm high) where it covers no pad and no other silkscreen;
  otherwise it goes to F.Fab too.
- The terminals (all on the rear edge) get their channel numbers in line
  with the pins and a group label (%IX0, %IX1, 24V, %QX0).
Text heights stay >= 0.8 mm (the rule of the board). The board texts on
F.SilkS are replaced on every run.
"""
import os
import re

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, 'zx-io24.kicad_pcb')
EDGE = 0.4               # silkscreen to board edge
PAD_GAP = 0.2            # silkscreen to exposed copper
SILK_GAP = 0.15          # silkscreen to silkscreen


def mm(v):
    return pcbnew.FromMM(v)


def dense(ref):
    m = re.match(r'([A-Z]+)(\d+)$', ref)
    if not m:
        return False
    kind, num = m.group(1), int(m.group(2))
    return (kind == 'R' and (100 <= num < 220 or 300 <= num < 330)) or \
        (kind == 'D' and 100 <= num < 410) or (kind == 'C' and 100 <= num < 116)


class Box:
    def __init__(self, x1, y1, x2, y2):
        self.x1, self.y1, self.x2, self.y2 = x1, y1, x2, y2

    @staticmethod
    def of(bb, grow=0.0):
        g = mm(grow)
        return Box(bb.GetX() - g, bb.GetY() - g, bb.GetRight() + g,
                   bb.GetBottom() + g)

    def hits(self, o):
        return not (self.x2 <= o.x1 or o.x2 <= self.x1 or
                    self.y2 <= o.y1 or o.y2 <= self.y1)


def main():
    board = pcbnew.LoadBoard(PCB)
    # texts of an earlier run: moved off the silkscreen now, deleted at the end
    old = [d for d in board.GetDrawings()
           if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.F_SilkS]
    for d in old:
        d.SetLayer(pcbnew.Dwgs_User)
    xs, ys = [], []
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            for p in (d.GetStart(), d.GetEnd()):
                xs.append(p.x)
                ys.append(p.y)
    e = mm(EDGE)
    edge = Box(min(xs) + e, min(ys) + e, max(xs) - e, max(ys) - e)
    pads, silk = [], []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.IsOnLayer(pcbnew.F_Cu) or pad.IsOnLayer(pcbnew.F_Mask):
                pads.append(Box.of(pad.GetBoundingBox(), PAD_GAP))
        for item in fp.GraphicalItems():
            if item.GetLayer() == pcbnew.F_SilkS and \
                    item.GetClass() not in ('PCB_TEXT', 'PCB_FIELD'):
                silk.append(Box.of(item.GetBoundingBox(), SILK_GAP))
            elif item.GetLayer() == pcbnew.F_SilkS and \
                    item.GetClass() == 'PCB_TEXT':      # e.g. the 1 / 28 of J1
                p, h = item.GetPosition(), mm(0.6)
                silk.append(Box(p.x - h, p.y - h, p.x + h, p.y + h))

    def free(t):
        b = Box.of(t.GetBoundingBox())
        if b.x1 < edge.x1 or b.y1 < edge.y1 or b.x2 > edge.x2 or b.y2 > edge.y2:
            return False
        return not any(b.hits(o) for o in pads) and \
            not any(b.hits(o) for o in silk)

    def setsize(t, size, ang=0):
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.15))
        t.SetTextAngleDegrees(ang)

    def try_at(t, pts):
        for x, y in pts:
            t.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
            if free(t):
                silk.append(Box.of(t.GetBoundingBox(), SILK_GAP))
                return True
        return False

    def place_near(t, around, reach=3.0, sizes=(1.0, 0.8), angles=(0, 90),
                   center=True):
        cx, cy = (around.x1 + around.x2) / 2, (around.y1 + around.y2) / 2
        for size in sizes:
            for ang in angles:
                setsize(t, size, ang)
                t.SetPosition(pcbnew.VECTOR2I(int(cx), int(cy)))
                bb = t.GetBoundingBox()
                hw, hh, g = bb.GetWidth() / 2, bb.GetHeight() / 2, mm(0.2)
                pts = [(cx, cy)] if center else []    # inside the body first
                for k in range(0, int(reach * 2) + 1):
                    d = mm(k * 0.5)
                    for s in ((1, -1) if k else (1,)):
                        pts += [(cx + s * d, around.y1 - hh - g),
                                (cx + s * d, around.y2 + hh + g),
                                (around.x1 - hw - g, cy + s * d),
                                (around.x2 + hw + g, cy + s * d)]
                for k in range(1, int(reach * 2) + 1):     # a little further out
                    d = mm(k * 0.5)
                    pts += [(cx, around.y1 - hh - g - d), (cx, around.y2 + hh + g + d),
                            (around.x1 - hw - g - d, cy), (around.x2 + hw + g + d, cy)]
                if try_at(t, pts):
                    return True
        return False

    def add_text(s, x, y, size=0.8, ang=0, reach=0.0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.F_SilkS)
        setsize(t, size, ang)
        board.Add(t)
        pts = [(mm(x), mm(y))]
        for k in range(1, int(reach * 4) + 1):
            d = mm(k * 0.25)
            pts += [(mm(x) + d, mm(y)), (mm(x) - d, mm(y)),
                    (mm(x), mm(y) + d), (mm(x), mm(y) - d)]
        if try_at(t, pts):
            return True
        t.SetLayer(pcbnew.Dwgs_User)
        old.append(t)
        print('no room for', repr(s))
        return False

    def add_bottom(s, x, y, size=0.8):
        """A legend on the bottom silkscreen (the top has no room for it)."""
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.B_SilkS)
        setsize(t, size)
        t.SetMirrored(True)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        board.Add(t)

    def pad_xy(ref, num):
        fp = board.FindFootprintByReference(ref)
        for p in fp.Pads():
            if p.GetNumber() == num:
                c = p.GetPosition()
                return pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
        raise KeyError((ref, num))

    def crt(ref):
        fp = board.FindFootprintByReference(ref)
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        return (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()),
                pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))

    # 1. terminals: channel numbers in line with the pins + group labels
    for ref in ('X1', 'X2', 'X3', 'X4'):
        fp = board.FindFootprintByReference(ref)
        fp.Reference().SetLayer(pcbnew.F_Fab)
    for ref, names in (('X1', '01234567'), ('X2', '01234567'),
                       ('X4', ['+', '0', '+', '0']), ('X3', '01234567')):
        top = crt(ref)[1]
        for k, s in enumerate(names):
            x, _ = pad_xy(ref, str(k + 1))
            add_text(s, x, top - 0.6, 0.8, reach=0.5)
    top = crt('X1')[1]
    add_text('%IX0', 1.9, top - 2.5, 0.8, 90, reach=1.5)
    add_text('%IX1', crt('X2')[0] + 0.3, top - 2.5, 0.8, 90, reach=1.5)
    add_text('24V', crt('X4')[0] + 0.3, top - 2.0, 0.8, 90, reach=1.5)
    add_text('%QX0', crt('X3')[0] + 0.3, top - 2.5, 0.8, 90, reach=1.5)

    # 2. the dense rows: each reference rotated in line with its part (in the
    #    gap to the next row); the ones that do not fit go to F.Fab and the
    #    silkscreen gets a legend for their group
    lost = []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        if not dense(fp.GetReference()):
            continue
        ref = fp.Reference()
        ref.SetKeepUpright(True)
        out_row = fp.GetReference()[0] in 'RD' and \
            320 <= int(fp.GetReference()[1:]) < 410
        if not place_near(ref, Box.of(fp.GetCourtyard(pcbnew.F_CrtYd).BBox()),
                          reach=6.0 if out_row else 1.0, sizes=(0.8,),
                          angles=(0, 90) if out_row else (90, 0), center=False):
            ref.SetLayer(pcbnew.F_Fab)
            lost.append(fp.GetReference())
    if any(r[0] in 'RDC' and int(r[1:]) < 300 for r in lost):
        add_bottom('IN n = column n: R1nn D1nn D2nn D3nn R2nn C1nn', 24, 84)
    if any(int(r[1:]) >= 300 for r in lost):
        add_bottom('OUT n: R30n R31n, LED R32n D40n', 74, 79)
    if lost:
        print('dense references on F.Fab:', ' '.join(lost))

    # 3. board texts
    add_text('ZX-PLC-IO24', 45, 8, 1.2, reach=6.0)

    # 4. the other references, the biggest parts first
    moved = []
    fps = sorted(board.GetFootprints(),
                 key=lambda f: -f.GetCourtyard(pcbnew.F_CrtYd).BBox().GetArea())
    for fp in fps:
        ref = fp.Reference()
        if ref.GetLayer() != pcbnew.F_SilkS or dense(fp.GetReference()):
            continue
        ref.SetKeepUpright(True)
        if not place_near(ref, Box.of(fp.GetCourtyard(pcbnew.F_CrtYd).BBox())):
            ref.SetLayer(pcbnew.F_Fab)
            moved.append(fp.GetReference())
    for d in old:
        board.Remove(d)
    board.Save(PCB)
    print('references on F.Fab besides the dense rows:', ' '.join(moved) or '-')


if __name__ == '__main__':
    main()
