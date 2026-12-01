#!/usr/bin/env python3
"""ZX-PLC-IO24: isolation review of the routed board (no net on both sides,
logic / field copper >= 4 mm apart), widths per net class, vias, pours.

    flatpak run --command=python3 org.kicad.kicad check_iso.py
"""
import pcbnew, re, math, collections
import os
b = pcbnew.LoadBoard(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zx-io24.kicad_pcb'))
mm = pcbnew.ToMM
FIELD = re.compile(r'^(GNDPWR|\+24V|\+5VP|/Outputs/(\+24V_IN|Q0\.\d|QIN\d|STATUS)|/Inputs/I\d\.\d|Net-\((D[1-3]\d\d|D4\d\d|D41[01]|R34\d|D2|D1)-|Net-\(R3[1-4]\d)')
def side(net):
    if not net: return None
    if FIELD.match(net): return 'F'
    return 'L'
# collect copper items with net side
items = []
for t in b.GetTracks():
    items.append((t, t.GetNetname()))
for fp in b.GetFootprints():
    for p in fp.Pads():
        items.append((p, p.GetNetname()))
# 1. nets classified: list ambiguous internal nets by checking pads' parts
nets = collections.defaultdict(set)
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname(): nets[p.GetNetname()].add(fp.GetReference())
# opto: a net touching opto pins 1-8 (input optos U10-13) is field, 9-16 logic; output optos reversed
def opto_side(ref, pin):
    if ref not in ('U10','U11','U12','U13','U14','U15'): return None
    n = int(pin)
    if ref in ('U10','U11','U12','U13'): return 'F' if n <= 8 else 'L'
    if ref in ('U14','U15'): return 'L' if n <= 8 else 'F'
    return None
netside = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        n = p.GetNetname()
        if not n: continue
        s = opto_side(fp.GetReference(), p.GetNumber())
        if s: netside.setdefault(n, set()).add(s)
for n in nets:
    netside.setdefault(n, set()).add(side(n))
bad = {n: s for n, s in netside.items() if len(s - {None}) > 1}
print('1. nets on both sides of the isolation:', bad or 'none')
fs = {n for n, s in netside.items() if 'F' in s}
# 2. min distance between logic and field copper (pads + tracks + vias), per layer
def shape_items(layer):
    res = []
    for t in b.GetTracks():
        if t.IsOnLayer(layer): res.append((t.GetNetname(), t.GetEffectiveShape(layer)))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(layer) and p.GetNetname():
                res.append((p.GetNetname(), p.GetEffectiveShape(layer)))
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(layer):
            res.append((z.GetNetname(), None, z, layer))
    return res
def bdist(a, c):
    dx = max(a.GetX() - c.GetRight(), c.GetX() - a.GetRight(), 0)
    dy = max(a.GetY() - c.GetBottom(), c.GetY() - a.GetBottom(), 0)
    return math.hypot(dx, dy)
worst = []
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    L = []
    for t in b.GetTracks():
        if t.IsOnLayer(layer) and t.GetClass() == 'PCB_TRACK':
            L.append((t.GetNetname(), t, 'track'))
        elif t.IsOnLayer(layer):
            L.append((t.GetNetname(), t, 'via'))
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.IsOnLayer(layer) and pd.GetNetname():
                L.append((pd.GetNetname(), pd, fp.GetReference() + '.' + pd.GetNumber()))
    Fi = [x for x in L if x[0] in fs]; Li = [x for x in L if x[0] not in fs]
    for nf, of, kf in Fi:
        bf = of.GetBoundingBox()
        for nl, ol, kl in Li:
            d = bdist(bf, ol.GetBoundingBox())
            if d < pcbnew.FromMM(4.0):
                worst.append((mm(d), layer, nf, kf, nl, kl))
worst.sort()
print('2. logic<->field copper closer than 4 mm (bounding boxes):', len(worst))
seen = set()
for d, layer, nf, kf, nl, kl in worst[:400]:
    key = (kf.split('.')[0], kl.split('.')[0])
    if key in seen: continue
    seen.add(key)
    print('   %.2f mm  %s %s  <->  %s %s' % (d, nf, kf, nl, kl))
# 3. track widths per class
w = collections.defaultdict(lambda: [1e9, 0])
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK':
        c = t.GetNetClassName() if hasattr(t,'GetNetClassName') else t.GetEffectiveNetClass().GetName()
        w[c][0] = min(w[c][0], mm(t.GetWidth())); w[c][1] += 1
print('3. min track width per class:', {k: (round(v[0],3), v[1]) for k, v in w.items()})
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
print('4. vias:', len(vias))
# vias in pads
vip = 0
for v in vias:
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.HitTest(v.GetPosition()):
                vip += 1
print('   vias inside SMD pads:', vip)
# 5. zones
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    print('5. zone', z.GetNetname(), pcbnew.LayerName(z.GetLayer()) if hasattr(pcbnew,'LayerName') else z.GetLayer(),
          'filled area %.0f mm2' % (z.GetFilledArea() / 1e12 if hasattr(z,'GetFilledArea') else -1),
          'pad conn', z.GetPadConnection())
