#!/usr/bin/env python3
"""1:1 print of the board for checking the real parts (zx-io24_1to1.pdf).

Runs with KiCad's Python (pcbnew), the PDF export with kicad-cli:
    flatpak run --command=python3 org.kicad.kicad print1to1.py OUT_DIR
then (printed by this script) two kicad-cli exports and pdfunite.
Page 1: top view (pads as outlines with numbers, silkscreen, courtyards,
fab outlines); page 2: bottom view, mirrored, as seen from below. Both have
100 mm rulers: print at 100 % ("actual size") and measure them first.
The board copy is moved onto the A4 page and gets the rulers on Dwgs.User;
zx-io24.kicad_pcb itself is not changed.
"""
import os
import shutil
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OX, OY = 40, 62                 # board origin on the page (mm)
W, H = 90, 120


def mm(v):
    return pcbnew.FromMM(v)


def build(out, bottom):
    b = pcbnew.LoadBoard(os.path.join(HERE, 'zx-io24.kicad_pcb'))
    off = pcbnew.VECTOR2I(mm(OX), mm(OY))
    for fp in b.GetFootprints():
        fp.Move(off)
    for t in b.GetTracks():
        t.Move(off)
    for d in b.GetDrawings():
        d.Move(off)
    for z in b.Zones():
        z.Move(off)

    def line(x1, y1, x2, y2, w=0.3):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        s.SetLayer(pcbnew.Dwgs_User)
        s.SetWidth(mm(w))
        b.Add(s)

    def text(s_, x, y, size=3.0):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(s_)
        t.SetLayer(pcbnew.Dwgs_User)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.3))
        if bottom:                     # the page is mirrored: mirror the text
            t.SetMirrored(True)
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        else:
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        b.Add(t)

    y0 = OY + H + 6                   # horizontal 100 mm ruler
    line(OX, y0, OX + 100, y0)
    for k in range(11):
        line(OX + 10 * k, y0, OX + 10 * k, y0 + (3 if k % 5 == 0 else 1.5))
    xv = OX + W + 12                  # vertical 100 mm ruler
    line(xv, OY, xv, OY + 100)
    for k in range(11):
        line(xv, OY + 10 * k, xv + (3 if k % 5 == 0 else 1.5), OY + 10 * k)
    left = OX + 100 if bottom else OX
    text('100 mm - print at 100 % (actual size, no "fit to page"), measure '
         'both rulers', left, y0 + 7, 2.5)
    text('100 mm', xv + (20 if bottom else 5), OY + 50, 2.5)
    text('ZX-PLC-IO24 1:1 - ' + ('BOTTOM (seen from below)' if bottom
                             else 'TOP (component side)'),
         OX + W if bottom else OX, OY - 28, 4)
    text('the computer (bus socket J1) is at the top edge', OX + W if bottom
         else OX, OY - 21, 2.5)
    b.Save(out)


def main():
    outdir = os.path.abspath(sys.argv[1])
    for name, bottom in (('print_top', False), ('print_bottom', True)):
        build(os.path.join(outdir, name + '.kicad_pcb'), bottom)
        shutil.copy(os.path.join(HERE, 'zx-io24.kicad_pro'),
                    os.path.join(outdir, name + '.kicad_pro'))
    print('kicad-cli pcb export pdf --mode-single --layers '
          'F.Fab,F.SilkS,F.CrtYd,Edge.Cuts,Dwgs.User --sp --black-and-white '
          '--scale 1 -o top.pdf print_top.kicad_pcb')
    print('kicad-cli pcb export pdf --mode-single --layers '
          'B.Fab,B.CrtYd,Edge.Cuts,Dwgs.User --sp --black-and-white --mirror '
          '--scale 1 -o bottom.pdf print_bottom.kicad_pcb')
    print('pdfunite top.pdf bottom.pdf zx-io24_1to1.pdf')


if __name__ == '__main__':
    main()
