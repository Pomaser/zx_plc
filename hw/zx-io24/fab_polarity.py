"""Polarity map for checking the JLCPCB placement preview.

Run: flatpak run --command=python3 org.kicad.kicad fab_polarity.py
Writes fab/jlcpcb/zx-io24_polarity.svg (top view as in KiCad): every pad grey, the polarized
parts placed by JLCPCB outlined, their pad 1 in red (diodes, LEDs: cathode K; C2: +; ICs: pin 1).
Convert: magick -density 200 fab/jlcpcb/zx-io24_polarity.svg fab/jlcpcb/zx-io24_polarity.png
"""
import os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'fab', 'jlcpcb', 'zx-io24_polarity.svg')
HAND = ('J1', 'U6', 'X1', 'X2', 'X3', 'X4', 'SW1')     # soldered by hand, not placed by JLCPCB
S = 10.0                                              # px per mm
M = 6.0                                               # margin in mm


def polar(ref):
    """Marker of pad 1, or None for a part without polarity."""
    if ref in HAND:
        return None
    if ref.startswith('D'):
        return 'K'
    if ref == 'C2':
        return '+'
    if ref.startswith('U'):
        return '1'
    return None


def mm(v):
    return pcbnew.ToMM(v)


def main():
    b = pcbnew.LoadBoard(os.path.join(HERE, 'zx-io24.kicad_pcb'))
    e = b.GetBoardEdgesBoundingBox()
    x0, y0 = mm(e.GetX()) - M, mm(e.GetY()) - M - 8
    w, h = mm(e.GetWidth()) + 2 * M, mm(e.GetHeight()) + 2 * M + 8

    def X(v):
        return (mm(v) - x0) * S

    def Y(v):
        return (mm(v) - y0) * S

    grey, red, blue = [], [], []
    for fp in b.Footprints():
        ref = fp.GetReference()
        mark = polar(ref)
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            r = ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>'
                 % (X(bb.GetX()), Y(bb.GetY()), mm(bb.GetWidth()) * S, mm(bb.GetHeight()) * S))
            (red if mark and pad.GetNumber() == '1' else grey).append(r)
        if not mark:
            continue
        cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        blue.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/>'
                    % (X(cy.GetX()), Y(cy.GetY()), mm(cy.GetWidth()) * S, mm(cy.GetHeight()) * S))
        p1 = [p for p in fp.Pads() if p.GetNumber() == '1'][0].GetPosition()
        c = fp.GetPosition()
        # the marker letter just outside pad 1, away from the part centre
        dx, dy = mm(p1.x - c.x), mm(p1.y - c.y)
        n = max((dx * dx + dy * dy) ** 0.5, 1e-6)
        tx, ty = X(p1.x) + dx / n * 14, Y(p1.y) + dy / n * 14 + 4
        blue.append('<text class="m" x="%.1f" y="%.1f">%s</text>' % (tx, ty, mark))
        # reference: above the courtyard for wide parts, at its side for the LED / diode rows
        if mm(cy.GetWidth()) >= 4 or mm(cy.GetHeight()) < 3:
            blue.append('<text class="r" x="%.1f" y="%.1f">%s</text>'
                        % (X(c.x), Y(cy.GetY()) - 3, ref))
        else:
            blue.append('<text class="r" transform="translate(%.1f %.1f) rotate(-90)">%s</text>'
                        % (X(c.x) + 3, Y(c.y), ref))

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" '
           'viewBox="0 0 %.0f %.0f">' % (w * S, h * S, w * S, h * S),
           '<style>text{font-family:DejaVu Sans,sans-serif}'
           '.m{font-size:13px;font-weight:bold;fill:#d00;text-anchor:middle}'
           '.r{font-size:9px;fill:#036;text-anchor:middle}'
           '.t{font-size:15px;fill:#000}</style>',
           '<rect width="100%" height="100%" fill="#fff"/>',
           '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#f4f8ee" stroke="#000" '
           'stroke-width="2"/>' % (X(e.GetX()), Y(e.GetY()), mm(e.GetWidth()) * S,
                                   mm(e.GetHeight()) * S),
           '<g fill="#bbb">%s</g>' % ''.join(grey),
           '<g fill="none" stroke="#06c" stroke-width="1.2">%s</g>'
           % ''.join(t for t in blue if t.startswith('<rect')),
           '<g fill="#e00">%s</g>' % ''.join(red),
           '<g>%s</g>' % ''.join(t for t in blue if t.startswith('<text')),
           '<text class="t" x="%.0f" y="22">ZX-PLC-IO24 top view: red pad = pin 1 / cathode (K) '
           '/ + of C2 of the parts placed by JLCPCB</text>' % (M * S),
           '<text class="t" x="%.0f" y="42">J1 front edge (top), terminals rear edge (bottom); '
           'diode / LED stripe and IC dot must be on the red pad</text>' % (M * S),
           '</svg>']
    with open(OUT, 'w') as f:
        f.write('\n'.join(svg))
    print('written', OUT)
    for ref in ('D1', 'D2', 'D411', 'C2', 'U1'):
        fp = b.FindFootprintByReference(ref)
        print(ref, [(p.GetNumber(), p.GetNetname()) for p in fp.Pads()][:3])


main()
