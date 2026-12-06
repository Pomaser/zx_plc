#!/usr/bin/env python3
"""ZX-PLC-IO24: manufacturability and current checks of the routed board.

    flatpak run --command=python3 org.kicad.kicad check_fab.py

JLCPCB 2-layer standard process (their capabilities page): track / space
>= 0.127 mm, drill >= 0.3 mm (vias) / 0.2 mm, via annular ring >= 0.15 mm
(diameter >= drill + 0.3), PTH annular ring >= 0.25 mm recommended,
hole to hole >= 0.5 mm, copper to the board edge >= 0.3 mm, silkscreen text
>= 0.8 mm high, line >= 0.15 mm. Current: IPC-2221 for outer layers,
1 oz (35 um) copper, 10 K temperature rise.
"""
import math
import os
import re

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
b = pcbnew.LoadBoard(os.path.join(HERE, 'zx-io24.kicad_pcb'))
mm = pcbnew.ToMM
fails = []


def check(name, ok, detail=''):
    print('%-62s %s %s' % (name, 'ok' if ok else 'FAIL', detail))
    if not ok:
        fails.append(name)


tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
pads = [p for fp in b.GetFootprints() for p in fp.Pads()]

wmin = min(mm(t.GetWidth()) for t in tracks)
check('track width >= 0.127 mm', wmin >= 0.127, '(min %.3f)' % wmin)
vd = min(mm(v.GetDrillValue()) for v in vias)
vring = min((mm(v.GetWidth(pcbnew.F_Cu)) - mm(v.GetDrillValue())) / 2 for v in vias)
check('via drill >= 0.3 mm', vd >= 0.3 - 1e-6, '(min %.2f)' % vd)
check('via annular ring >= 0.15 mm', vring >= 0.15 - 1e-6, '(min %.3f)' % vring)
th = [p for p in pads if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
# the thermal vias in the tab of U16 are via-like pads: checked as vias
tabvias = [p for p in th if p.GetParentFootprint().GetReference() == 'U16']
pth = [p for p in th if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p not in tabvias]
tring = min((mm(p.GetSize().x) - mm(p.GetDrillSize().x)) / 2 for p in tabvias)
check('U16 tab thermal vias: annular ring >= 0.15 mm', tring >= 0.15 - 1e-6,
      '(%.3f)' % tring)
ring = min((min(mm(p.GetSize().x), mm(p.GetSize().y)) - mm(p.GetDrillSize().x)) / 2
           for p in pth)
worst = min(pth, key=lambda p: min(p.GetSize().x, p.GetSize().y) - p.GetDrillSize().x)
check('PTH annular ring >= 0.25 mm', ring >= 0.25 - 1e-6, '(min %.3f, %s pad %s)' % (
    ring, worst.GetParentFootprint().GetReference(), worst.GetNumber()))
pd = min(mm(p.GetDrillSize().x) for p in th)
check('component hole drill >= 0.3 mm', pd >= 0.3 - 1e-6, '(min %.2f)' % pd)
holes = [(p.GetPosition(), p.GetDrillSize().x, p.GetNetname(), p) for p in th] + \
    [(v.GetPosition(), v.GetDrillValue(), v.GetNetname(), v) for v in vias]
hh = (1e9, None)
for i in range(len(holes)):
    for j in range(i + 1, len(holes)):
        (p1, d1, n1, o1), (p2, d2, n2, o2) = holes[i], holes[j]
        if o1 is o2 or (isinstance(o1, pcbnew.PAD) and isinstance(o2, pcbnew.PAD)
                        and o1.GetParentFootprint().GetReference() ==
                        o2.GetParentFootprint().GetReference()
                        and o1.GetNumber() == o2.GetNumber()):
            continue                 # two holes of one pad (THR terminals, tab vias)
        gap = mm(math.hypot(p1.x - p2.x, p1.y - p2.y)) - (mm(d1) + mm(d2)) / 2
        if gap < hh[0]:
            hh = (gap, (n1, n2))
check('hole to hole (edge to edge) >= 0.5 mm', hh[0] >= 0.5 - 1e-6,
      '(min %.2f between %s / %s)' % (hh[0], hh[1][0], hh[1][1]))
# copper to edge
edge = b.GetBoardEdgesBoundingBox()
ex1, ey1, ex2, ey2 = mm(edge.GetX()), mm(edge.GetY()), mm(edge.GetRight()), mm(edge.GetBottom())
ce = 1e9
for it in tracks + vias + [p for p in pads if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]:
    if it.GetParentFootprint() if hasattr(it, 'GetParentFootprint') else None:
        if it.GetParentFootprint().GetReference() == 'J1':
            continue                     # the bus socket pads end at the edge on purpose
    bb = it.GetBoundingBox()
    ce = min(ce, mm(bb.GetX()) - ex1, mm(bb.GetY()) - ey1, ex2 - mm(bb.GetRight()),
             ey2 - mm(bb.GetBottom()))
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    bb = z.GetFilledPolysList(z.GetLayer()).BBox() if z.IsFilled() else z.GetBoundingBox()
    ce = min(ce, mm(bb.GetX()) - ex1, mm(bb.GetY()) - ey1, ex2 - mm(bb.GetRight()),
             ey2 - mm(bb.GetBottom()))
check('copper to board edge >= 0.3 mm (J1 pads excepted)', ce >= 0.3 - 1e-3, '(min %.2f)' % ce)
j1 = b.FindFootprintByReference('J1')
j1min = min(mm(p.GetBoundingBox().GetY()) - ey1 for p in j1.Pads())
check('J1 pads start inside the edge (>= 0.3 mm)', j1min >= 0.3 - 1e-3, '(%.2f)' % j1min)
# silkscreen text sizes
small = []
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT' and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        small.append((mm(d.GetTextHeight()), mm(d.GetTextThickness()), d.GetText()))
for fp in b.GetFootprints():
    r = fp.Reference()
    if r.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and r.IsVisible():
        small.append((mm(r.GetTextHeight()), mm(r.GetTextThickness()), fp.GetReference()))
hmin = min(small)
check('silkscreen text >= 0.8 mm, stroke >= 0.15 mm',
      all(h >= 0.8 - 1e-6 and w >= 0.15 - 1e-6 for h, w, _ in small),
      '(min %.2f / %.2f, %s)' % hmin)


# current capacity (IPC-2221, outer layer, 1 oz, dT 10 K)
def amps(w_mm, dT=10.0, oz=1.0):
    area_mil2 = (w_mm / 0.0254) * (1.378 * oz)
    return 0.048 * dT ** 0.44 * area_mil2 ** 0.725


def bridge(t):
    """A track between the two pins of one terminal position: they are joined
    by the terminal's own contact, so it carries no feed current."""
    for fp in b.GetFootprints():
        if fp.GetReference() in ('X1', 'X2', 'X3', 'X4'):
            ps = [p for p in fp.Pads() if p.GetNetCode() == t.GetNetCode()]
            if any(p.HitTest(t.GetStart()) for p in ps) and \
                    any(p.HitTest(t.GetEnd()) for p in ps):
                return True
    return False


need = [(r'^/Outputs/\+24V_IN$', 4.2, 'X4.1 -> F1 (all outputs + sensors)'),
        (r'^/Outputs/Q0\.\d$', 0.6, 'one output (0.5 A + margin)'),
        (r'^\+5V$|^/Bus/\+', 0.15, 'logic supply')]
for pat, amp, what in need:
    ws = [mm(t.GetWidth()) for t in tracks if re.match(pat, t.GetNetname())
          and not bridge(t)]
    if not ws:
        continue
    w = min(ws)
    check('%s: %.1f A on %.2f mm' % (what, amp, w), amps(w) >= amp,
          '(IPC-2221: %.2f A at 10 K)' % amps(w))
# the +24V path F1 -> U16 is a pour: report its filled area
for z in b.Zones():
    if z.GetNetname() == '+24V' and not z.GetIsRuleArea():
        print('%-62s info (%.0f mm2 on %s)' % ('+24V pour (F1 -> VN808, 4 A)',
                                                mm(mm(z.GetFilledArea())),
                                                b.GetLayerName(z.GetLayer())))
print('\n%d checks failed' % len(fails) if fails else '\nall fab checks passed')
