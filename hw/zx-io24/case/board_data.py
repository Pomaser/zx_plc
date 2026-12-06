#!/usr/bin/env python3
"""ZX-PLC-IO24 enclosure: the board data the case needs -> board.json.

    flatpak run --command=python3 org.kicad.kicad case/board_data.py

Coordinates as in the STEP export of the board (3d/zx-io24_mech.step), which
gen_case.py loads too: x = KiCad x, y = -KiCad y (the bus socket J1 at the
front edge y = 0, the terminals at the rear edge y = -120), z up from the
bottom face of the board (top face at 1.6). Millimetres.
"""
import json
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'zx-io24.kicad_pcb')


def mm(v):
    return round(pcbnew.ToMM(v), 3)


def xy(p):
    return [mm(p.x), -mm(p.y)]


def bbox(fp, layer=pcbnew.F_CrtYd):
    """Courtyard box [x1, y1, x2, y2] in case coordinates (y flipped)."""
    b = fp.GetCourtyard(layer).BBox()
    return [mm(b.GetX()), -mm(b.GetBottom()), mm(b.GetRight()), -mm(b.GetY())]


def main():
    b = pcbnew.LoadBoard(PCB)
    e = b.GetBoardEdgesBoundingBox()
    d = {'board': [mm(e.GetX()), -mm(e.GetBottom()), mm(e.GetRight()), -mm(e.GetY())],
         'thickness': mm(b.GetDesignSettings().GetBoardThickness())}
    fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
    d['holes'] = {r: xy(fps[r].GetPosition()) for r in ('H1', 'H2', 'H3')}
    leds = []                       # the LED row, left to right, with its label group
    for r, group in ([('D%d' % (200 + i), 'IX0.%d' % i) for i in range(8)] +
                     [('D%d' % (208 + i), 'IX1.%d' % i) for i in range(8)] +
                     [('D411', '24V')] +
                     [('D%d' % (400 + i), 'QX0.%d' % i) for i in range(8)] +
                     [('D410', 'FAULT')]):
        leds.append({'ref': r, 'name': group, 'xy': xy(fps[r].GetPosition())})
    d['leds'] = leds
    terms = {}
    for r in ('X1', 'X2', 'X4', 'X3'):
        fp = fps[r]
        pins = sorted({mm(p.GetPosition().x) for p in fp.Pads()})
        terms[r] = {'pins_x': pins, 'courtyard': bbox(fp)}
    d['terminals'] = terms
    d['reset'] = xy(fps['SW1'].GetPosition())
    sw = fps['SW1']
    d['reset_centre'] = [round(sum(mm(p.GetPosition().x) for p in sw.Pads()) / len(sw.Pads()), 3),
                         -round(sum(mm(p.GetPosition().y) for p in sw.Pads()) / len(sw.Pads()), 3)]
    d['j1'] = bbox(fps['J1'])
    json.dump(d, open(os.path.join(HERE, 'board.json'), 'w'), indent=1)
    print('board.json: %d LEDs, holes %s' % (len(leds), d['holes']))


if __name__ == '__main__':
    main()
