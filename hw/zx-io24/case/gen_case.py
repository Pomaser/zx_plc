#!/usr/bin/env python3
"""ZX-PLC-IO24 enclosure: base + lid for 3D printing, built as FreeCAD
PartDesign bodies (sketches, pads, pockets, holes), the way it would be
modelled by hand, so it can be edited in the PartDesign workbench.

    flatpak run --command=freecadcmd org.freecad.FreeCAD $PWD/case/gen_case.py

Reads board.json (case/board_data.py, KiCad) and the board model
3d/zx-io24_mech.step, writes zx-io24_case.FCStd, zx-io24_case.step, base.stl,
lid.stl and checks the fit (no case part may touch the board or a part on it).

The FCStd holds a spreadsheet "Params" (the dimensions: wall, gap, standoff,
screw and insert sizes, fibre holes, feet height ...; derived values such as
the lid ceiling are formulas) and two bodies, Base and Lid. Their sketches and
features take the dimensions from Params by expressions: change a value there
and recompute. Positions that come from the board (screw holes, LEDs, the
terminals, RESET) are plain sketch constraints; the texts are Draft
ShapeStrings (hidden) engraved by one pocket.

Coordinates of the board STEP: x 0..90, y 0 (front edge, bus socket J1 in
front of it) .. -120 (rear edge, terminals), z 0 = bottom face of the board.

The board lies on three standoffs of the base (M3 heat-set inserts); three
M3 x 14 screws go from the top of the lid through its pillars and the board
holes H1-H3 into the inserts and hold everything together. The bus socket J1
stays in front of the box. The terminals stand 1.6 mm over the rear board
edge: the rear wall is flush with their faces (wire entries and release
buttons), each terminal sits in a pocket of the lid that is open at the
bottom (the lid goes on from above) and the base closes the wall under them.
The 26 LEDs (16 inputs, 24 V, 8 outputs, FAULT) shine through 1.6 mm holes in
a black bar of the lid: PMMA end-glow fibres 1.5 mm are pushed in from the top.
"""
import json
import os
import sys

import FreeCAD as App
import MeshPart
import Part
import Sketcher

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'   # inside the FreeCAD flatpak
V = App.Vector

# ------------------------------------------------------------------ parameters
# (written to the spreadsheet Params; aliases must not be unit names)
PARAMS = [
    ('wall', 2.0, 'side walls'),
    ('floor_t', 2.0, 'base floor'),
    ('top_t', 2.0, 'lid top'),
    ('gap', 0.5, 'board edge to the inner wall'),
    ('rear_gap', 0.3, 'rear board edge to the rear wall (flush with the terminals)'),
    ('rear_rib', 1.5, 'rib inside the rear wall above the terminals'),
    ('standoff', 5.0, 'board bottom above the floor (THT pins: PLCC socket 2.25 mm)'),
    ('clear_top', 1.0, 'tallest part (82C55A in its socket) to the lid ceiling'),
    ('post_d', 6.6, 'standoffs and lid pillars (the H courtyard is 6.9)'),
    ('insert_d', 4.2, 'M3 heat-set insert hole'),
    ('insert_depth', 5.5, ''),
    ('screw_d', 3.4, 'M3 clearance'),
    ('head_d', 6.5, 'M3 head counterbore'),
    ('head_depth', 2.0, ''),
    ('fibre_d', 1.6, 'hole for the 1.5 mm PMMA fibre'),
    ('led_bar_w', 3.6, 'bar along the LED row (y)'),
    ('led_gap', 0.4, 'bar bottom above the LED top'),
    ('led_top', 2.6, '0805 LED top (board top + 1.0)'),
    ('reset_d', 4.0, 'hole above the RESET button (press it with a pen)'),
    ('engrave', 0.6, 'depth of the texts'),
    ('edge_z', 14.0, 'board bottom above the desk, plugged into the grey ZX Spectrum +2 (measured)'),
    ('foot_d', 10.0, ''),
    ('foot_inset', 7.0, 'foot centre from the outer corner'),
    ('j1_clear', 0.5, 'around the bus socket in the front wall'),
    ('term_clear', 0.2, 'around the terminal bodies in the lid pockets'),
]
# derived values (formulas over the parameters and the board values)
DERIVED = [
    ('ix1', '=-gap'), ('ix2', '=board_w + gap'),
    ('iy1', '=-board_l - rear_gap'), ('iy2', '=gap'),
    ('ox1', '=-gap - wall'), ('ox2', '=board_w + gap + wall'),
    ('oy1', '=term_y'), ('oy2', '=gap + wall'),
    ('zf', '=-standoff'), ('zb', '=-standoff - floor_t'),
    ('zc', '=tallest + clear_top'), ('zt', '=tallest + clear_top + top_t'),
    ('zs', '=board_t - term_clear'),
    ('zbar', '=led_top + led_gap'),
    ('feet', '=edge_z - standoff - floor_t'),
    ('jx1', '=j1_x1 - j1_clear'), ('jx2', '=j1_x2 + j1_clear'),
]


def term_bodies(board, terms, edge):
    """The body of each terminal block (the largest solid over the rear board
    edge inside its courtyard): (x1, x2, y1 = its face, z1, z2)."""
    out = {}
    for r, t in terms.items():
        c = t['courtyard']
        body = max((s for s in board.Solids
                    if s.BoundBox.YMin < edge and s.BoundBox.XMin > c[0] - 1
                    and s.BoundBox.XMax < c[2] + 1), key=lambda s: s.Volume)
        bb = body.BoundBox
        out[r] = (bb.XMin, bb.XMax, bb.YMin, bb.ZMin, bb.ZMax)
    return out


def X(*parts):
    """Expression from aliases and operators: X('zc', '-', 'zbar') ->
    'Params.zc - Params.zbar' (numbers and operators stay)."""
    return ' '.join('Params.' + p if p.isidentifier() else p for p in parts)


class Builder:
    """PartDesign helpers: sketches on the XY plane of a body at a height (an
    expression of Params), fully constrained rectangles and circles."""

    def __init__(self, doc, sheet):
        self.doc, self.sheet = doc, sheet

    def p(self, alias):
        return float(self.sheet.get(alias))

    def body(self, name):
        b = self.doc.addObject('PartDesign::Body', name)
        self.xy = [f for f in b.Origin.OriginFeatures if f.Role == 'XY_Plane'][0]
        self.cur = b
        return b

    def sketch(self, label, z=None):
        """A sketch on the XY plane, z = its height (an alias / expression)."""
        sk = self.cur.newObject('Sketcher::SketchObject', 'Sketch')
        sk.Label = label
        sk.AttachmentSupport = [(self.xy, '')]
        sk.MapMode = 'FlatFace'
        if z is not None:
            sk.setExpression('.AttachmentOffset.Base.z', X(z) if ' ' not in z else z)
        return sk

    def rect(self, sk, x1, y1, x2, y2, ex=(None, None, None, None)):
        """Rectangle x1..x2, y1..y2: 4 lines, fully constrained (corner and
        size from the sketch origin). ex = expressions of x1, y1, x2, y2
        (None: that dimension stays a number)."""
        pts = [V(x1, y1, 0), V(x2, y1, 0), V(x2, y2, 0), V(x1, y2, 0)]
        g0 = sk.GeometryCount
        for i in range(4):
            sk.addGeometry(Part.LineSegment(pts[i], pts[(i + 1) % 4]))
        sk.addConstraint([Sketcher.Constraint('Coincident', g0 + i, 2, g0 + (i + 1) % 4, 1)
                          for i in range(4)] +
                         [Sketcher.Constraint('Horizontal', g0),
                          Sketcher.Constraint('Horizontal', g0 + 2),
                          Sketcher.Constraint('Vertical', g0 + 1),
                          Sketcher.Constraint('Vertical', g0 + 3)])
        dims = [sk.addConstraint(Sketcher.Constraint('DistanceX', -1, 1, g0, 1, x1)),
                sk.addConstraint(Sketcher.Constraint('DistanceY', -1, 1, g0, 1, y1)),
                sk.addConstraint(Sketcher.Constraint('DistanceX', g0, 1, g0, 2, x2 - x1)),
                sk.addConstraint(Sketcher.Constraint('DistanceY', g0 + 1, 1, g0 + 1, 2, y2 - y1))]
        e = [None if v is None else (X(v) if ' ' not in v else v) for v in ex]
        exprs = [e[0], e[1],
                 '(%s) - (%s)' % (e[2], e[0]) if e[0] and e[2] else None,
                 '(%s) - (%s)' % (e[3], e[1]) if e[1] and e[3] else None]
        for i, x in zip(dims, exprs):
            if x:
                sk.setExpression('Constraints[%d]' % i, x)

    def circle(self, sk, x, y, d, dex=None):
        g = sk.addGeometry(Part.Circle(V(x, y, 0), V(0, 0, 1), d / 2))
        sk.addConstraint(Sketcher.Constraint('DistanceX', -1, 1, g, 3, x))
        sk.addConstraint(Sketcher.Constraint('DistanceY', -1, 1, g, 3, y))
        i = sk.addConstraint(Sketcher.Constraint('Diameter', g, d))
        if dex:
            sk.setExpression('Constraints[%d]' % i, X(dex))

    def check(self, f, what):
        self.doc.recompute()
        if not f.isValid():
            raise SystemExit('%s "%s" failed: %s' % (what, f.Label, f.State))
        return f

    def feature(self, kind, label, sk, length=None, reversed_=False, through=False):
        sk.Label = 'Sketch ' + label     # first, so the feature gets the plain label
        f = self.cur.newObject('PartDesign::' + kind, kind)
        f.Label = label
        f.Profile = sk
        if through:
            f.Type = 'ThroughAll'
        else:
            f.Type = 'Length'
            f.setExpression('Length', X(length) if ' ' not in length else length)
        f.Reversed = reversed_
        return self.check(f, kind)

    def hole(self, label, sk, d, depth=None, counterbore=None):
        """PartDesign Hole on the circles of sk (drilled against the sketch
        normal): depth alias or through all; counterbore = (d, depth)."""
        sk.Label = 'Sketch ' + label
        h = self.cur.newObject('PartDesign::Hole', 'Hole')
        h.Label = label
        h.Profile = sk
        h.setExpression('Diameter', X(d))
        if depth:
            h.DepthType = 'Dimension'
            h.setExpression('Depth', X(depth))
            h.DrillPoint = 'Flat'
        else:
            h.DepthType = 'ThroughAll'
        if counterbore:
            h.HoleCutType = 'Counterbore'
            h.setExpression('HoleCutDiameter', X(counterbore[0]))
            h.setExpression('HoleCutDepth', X(counterbore[1]))
        return self.check(h, 'Hole')


def gui_document(path, doc, colours):
    """freecadcmd saves no GuiDocument.xml, so the GUI would show the file
    with everything hidden: add one (the bodies and their tips visible, in
    their colours; sketches, texts and the rest hidden)."""
    import zipfile
    shown = {}
    for body, rgb in colours.items():
        shown[body.Name] = rgb
        shown[body.Tip.Name] = rgb
    vps = []
    for o in doc.Objects:
        props = ['<Property name="Visibility" type="App::PropertyBool">'
                 '<Bool value="%s"/></Property>' % ('true' if o.Name in shown else 'false')]
        if o.Name in shown:
            r, g, b = (int(round(c * 255)) for c in shown[o.Name])
            props.append('<Property name="ShapeColor" type="App::PropertyColor">'
                         '<PropertyColor value="%d"/></Property>'
                         % ((r << 24) | (g << 16) | (b << 8)))
        vps.append('<ViewProvider name="%s" expanded="%d"><Properties Count="%d" '
                   'TransientCount="0">%s</Properties></ViewProvider>'
                   % (o.Name, o.TypeId == 'PartDesign::Body', len(props), ''.join(props)))
    xml = ("<?xml version='1.0' encoding='utf-8'?>\n<Document SchemaVersion=\"1\">"
           '<ViewProviderData Count="%d">%s</ViewProviderData></Document>\n'
           % (len(vps), ''.join(vps)))
    with zipfile.ZipFile(path, 'a') as z:
        z.writestr('GuiDocument.xml', xml)


def main():
    d = json.load(open(os.path.join(HERE, 'board.json')))
    by1 = -120.0                                          # rear board edge
    board = Part.Shape()
    board.read(os.path.join(HERE, '..', '3d', 'zx-io24_mech.step'))
    bodies = term_bodies(board, d['terminals'], by1)
    j1 = d['j1']                                          # bus socket courtyard
    holes = d['holes']

    doc = App.newDocument('zx_io24_case')
    sh = doc.addObject('Spreadsheet::Sheet', 'Params')
    rows = [('Parameters', None, '')] + PARAMS + [
        ('Board (case/board.json, 3d/zx-io24_mech.step)', None, ''),
        ('board_w', 90.0, ''), ('board_l', 120.0, ''), ('board_t', d['thickness'], ''),
        ('tallest', round(max(s.BoundBox.ZMax for s in board.Solids), 3),
         'top of the 82C55A in its socket'),
        ('term_y', round(min(b[2] for b in bodies.values()), 3), 'terminal faces (rear)'),
        ('term_top', round(max(b[4] for b in bodies.values()), 3), 'terminal tops'),
        ('j1_x1', j1[0], 'bus socket courtyard'), ('j1_x2', j1[2], ''),
        ('j1_bot', 3.2, 'bus socket below the board'), ('j1_top', 4.8, 'above'),
        ('Derived', None, '')] + [(a, f, '') for a, f in DERIVED]
    for i, (alias, val, note) in enumerate(rows, 1):
        sh.set('A%d' % i, alias)
        if val is None:
            continue
        sh.set('B%d' % i, str(val))
        sh.setAlias('B%d' % i, alias)
        sh.set('C%d' % i, note)
    doc.recompute()
    B = Builder(doc, sh)
    P = B.p
    outline = ('ox1', 'oy1', 'ox2', 'oy2')
    inner = ('ix1', 'iy1', 'ix2', 'iy2')
    j1_ex = ('jx1', X('iy2', '-', '1'), 'jx2', X('oy2', '+', '1'))

    # ------------------------------------------------------------ base
    base = B.body('Base')
    sk = B.sketch('Base outline', 'zb')
    B.rect(sk, P('ox1'), P('oy1'), P('ox2'), P('oy2'), outline)
    B.feature('Pad', 'Base block', sk, X('-', 'zb'))
    sk = B.sketch('Base cavity')
    B.rect(sk, P('ix1'), P('iy1'), P('ix2'), P('iy2'), inner)
    B.feature('Pocket', 'Base cavity', sk, 'standoff')
    sk = B.sketch('Rear strip')
    B.rect(sk, P('ox1'), P('oy1'), P('ox2'), P('iy1'), ('ox1', 'oy1', 'ox2', 'iy1'))
    B.feature('Pad', 'Rear wall under the terminals', sk, 'zs')
    sk = B.sketch('J1 opening')
    B.rect(sk, P('jx1'), P('iy2') - 1, P('jx2'), P('oy2') + 1, j1_ex)
    B.feature('Pocket', 'J1 opening (base)', sk, X('j1_bot', '+', 'j1_clear'))
    sk = B.sketch('Standoffs', 'zf')
    for x, y in holes.values():
        B.circle(sk, x, y, P('post_d'), 'post_d')
    B.feature('Pad', 'Standoffs', sk, 'standoff')
    sk = B.sketch('Insert holes')
    for x, y in holes.values():
        B.circle(sk, x, y, P('insert_d'), 'insert_d')
    B.hole('Insert holes (M3 heat-set)', sk, 'insert_d', depth='insert_depth')
    if P('feet') > 0.5:
        sk = B.sketch('Feet', 'zb')
        fi = P('foot_inset')
        for x, y in ((P('ox1') + fi, P('oy2') - fi), (P('ox2') - fi, P('oy2') - fi),
                     (P('ox1') + fi, P('oy1') + fi), (P('ox2') - fi, P('oy1') + fi)):
            B.circle(sk, x, y, P('foot_d'), 'foot_d')
        B.feature('Pad', 'Feet', sk, 'feet', reversed_=True)
    else:
        print('WARNING: edge_z %.1f leaves no room for feet (%.1f mm)' % (P('edge_z'), P('feet')))

    # ------------------------------------------------------------ lid
    lid = B.body('Lid')
    sk = B.sketch('Lid outline')
    B.rect(sk, P('ox1'), P('oy1'), P('ox2'), P('oy2'), outline)
    B.feature('Pad', 'Lid block', sk, 'zt')
    sk = B.sketch('Lid cavity')
    B.rect(sk, P('ix1'), P('iy1'), P('ix2'), P('iy2'), inner)
    B.feature('Pocket', 'Lid cavity', sk, 'zc', reversed_=True)
    sk = B.sketch('Rear joint')
    B.rect(sk, P('ox1') - 1, P('oy1') - 1, P('ox2') + 1, P('iy1'),
           (X('ox1', '-', '1'), X('oy1', '-', '1'), X('ox2', '+', '1'), 'iy1'))
    B.feature('Pocket', 'Rear joint (the base wall is there)', sk, 'zs', reversed_=True)
    sk = B.sketch('J1 opening')
    B.rect(sk, P('jx1'), P('iy2') - 1, P('jx2'), P('oy2') + 1, j1_ex)
    B.feature('Pocket', 'J1 opening (lid)', sk, X('j1_top', '+', 'j1_clear'), reversed_=True)
    sk = B.sketch('Rear rib', 'zc')
    B.rect(sk, P('ix1'), P('iy1') - 0.1, P('ix2'), P('iy1') + P('rear_rib'),
           ('ix1', X('iy1', '-', '0.1'), 'ix2', X('iy1', '+', 'rear_rib')))
    B.feature('Pad', 'Rear rib', sk,
              X('zc', '-', 'term_top', '-', 'term_clear', '-', '0.4'), reversed_=True)
    sk = B.sketch('Terminal pockets')
    tc = P('term_clear')
    for x1, x2, y1, z1, z2 in bodies.values():
        B.rect(sk, x1 - tc, P('oy1') - 1, x2 + tc, P('iy1') + 0.1,
               (None, X('oy1', '-', '1'), None, X('iy1', '+', '0.1')))
    B.feature('Pocket', 'Terminal pockets', sk, X('term_top', '+', 'term_clear'),
              reversed_=True)
    sk = B.sketch('Pillars', 'board_t')
    for x, y in holes.values():
        B.circle(sk, x, y, P('post_d'), 'post_d')
    B.feature('Pad', 'Pillars', sk, X('zc', '-', 'board_t'))
    sk = B.sketch('Screw holes', 'zt')
    for x, y in holes.values():
        B.circle(sk, x, y, P('screw_d'), 'screw_d')
    B.hole('Screw holes M3 (counterbore)', sk, 'screw_d',
           counterbore=('head_d', 'head_depth'))
    # LED bar: one segment per group (not over the tall parts between them)
    leds = d['leds']
    ly = leds[0]['xy'][1]
    groups = {}
    for led in leds:
        groups.setdefault(led['name'].split('.')[0], []).append(led['xy'][0])
    gq = {}                              # QX0 and FAULT share one segment
    for g, xs in groups.items():
        gq.setdefault('QX0' if g == 'FAULT' else g, []).extend(xs)
    sk = B.sketch('LED bar', 'zc')
    w = P('led_bar_w')
    for g, xs in gq.items():
        B.rect(sk, min(xs) - 1.25, ly - w / 2, max(xs) + 1.25, ly + w / 2)
    B.feature('Pad', 'LED bar', sk, X('zc', '-', 'zbar'), reversed_=True)
    sk = B.sketch('Fibre holes', 'zt')
    for led in leds:
        B.circle(sk, led['xy'][0], led['xy'][1], P('fibre_d'), 'fibre_d')
    B.feature('Pocket', 'Fibre holes', sk, through=True)
    rx, ry = d['reset_centre']
    sk = B.sketch('RESET hole', 'zt')
    B.circle(sk, rx, ry, P('reset_d'), 'reset_d')
    B.feature('Pocket', 'RESET hole', sk, through=True)
    # texts on the top: ShapeStrings (hidden), engraved by one pocket
    import Draft
    texts = [('ZX-PLC-IO24', 45, -18, 6), ('RESET', rx, ry - 5, 2.5)]
    names = {'IX0': '%IX0', 'IX1': '%IX1', '24V': '24V', 'QX0': '%QX0'}
    for g, label in names.items():
        xs = groups[g]
        texts.append((label, (min(xs) + max(xs)) / 2, ly + 4.2, 2.6))
    texts.append(('F', groups['FAULT'][0], ly + 4.2, 2.6))
    for led in leds:                     # channel numbers below the LEDs
        if '.' in led['name']:
            texts.append((led['name'].split('.')[1], led['xy'][0], ly - 3.6, 2.0))
    strings = []
    for s, x, y, size in texts:
        ss = Draft.make_shapestring(s, FONT, size)
        ss.Justification = 'Middle-Center'
        ss.Placement = App.Placement(V(x, y, P('zt')), App.Rotation())
        ss.setExpression('.Placement.Base.z', 'Params.zt')
        ss.Label = 'Text ' + s
        ss.Visibility = False
        strings.append(ss)
    labels = doc.addObject('Part::Compound', 'Labels')
    labels.Links = strings
    labels.Label = 'Lid texts'
    labels.Visibility = False
    doc.recompute()
    eng = B.cur.newObject('PartDesign::Pocket', 'Pocket')
    eng.Label = 'Engraved texts'
    eng.Profile = labels
    eng.Type = 'Length'
    eng.SideType = [v for v in eng.getEnumerationsOfProperty('SideType') if 'ymmetric' in v][0]
    eng.setExpression('Length', '2 * Params.engrave')
    B.check(eng, 'Pocket')
    base_s, lid_s = base.Shape, lid.Shape
    for body in (base, lid):             # as the GUI leaves it: only the tips
        for o in body.Group:
            o.Visibility = o == body.Tip
        body.Visibility = True

    # ------------------------------------------------------------ checks
    fails = []

    def check(name, ok, detail=''):
        print('%-58s %s %s' % (name, 'ok' if ok else 'FAIL', detail))
        if not ok:
            fails.append(name)

    zc, zt, zf, zbar, oy1, iy1 = P('zc'), P('zt'), P('zf'), P('zbar'), P('oy1'), P('iy1')
    check('base and lid are single valid solids', base_s.isValid() and lid_s.isValid()
          and len(base_s.Solids) == 1 and len(lid_s.Solids) == 1)
    top = max(s.BoundBox.ZMax for s in board.Solids)
    check('ceiling above the tallest part >= 0.8 mm', zc - top >= 0.8 - 1e-6,
          '(%.2f, top of the board model %.2f)' % (zc - top, top))
    under = min(s.BoundBox.ZMin for s in board.Solids
                if s.BoundBox.YMin < -1)   # J1 (in front of the board) excepted
    check('floor below the lowest pin >= 0.5 mm', under - zf >= 0.5 - 1e-6,
          '(%.2f)' % (under - zf))
    for name, part in (('base', base_s), ('lid', lid_s)):
        vol, worst = 0.0, None
        pb = part.BoundBox
        for s in board.Solids:
            if not s.BoundBox.intersect(pb):
                continue
            c = part.common(s)
            if c.Volume > vol:
                vol, worst = c.Volume, s.BoundBox
        check('%s does not touch the board or its parts' % name, vol < 1e-3,
              '(%.3f mm3%s)' % (vol, ', at %s' % worst if worst else ''))
    blocked = [led['ref'] for led in leds
               if any(lid_s.isInside(V(led['xy'][0] + dx, led['xy'][1] + dy, z), 1e-4, True)
                      for z in (zbar + 0.2, zc - 0.5, zt - 0.2)
                      for dx, dy in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6)))]
    check('an open fibre hole (1.2 mm) above every LED (%d)' % len(leds), not blocked,
          '(%s)' % ' '.join(blocked) if blocked else '')
    walls = [led['ref'] for led in leds
             if not lid_s.isInside(V(led['xy'][0] + 1.25, led['xy'][1], zc - 0.5), 1e-4, True)
             and led is not leds[-1] and abs(led['xy'][0] + 2.5 -
                                             min((o['xy'][0] for o in leds
                                                  if o['xy'][0] > led['xy'][0]),
                                                 default=999)) < 0.01]
    check('a wall between neighbouring fibres', not walls,
          '(%s)' % ' '.join(walls) if walls else '')
    for r, (x1, x2, y1, z1, z2) in bodies.items():
        check('terminal %s face flush with the rear wall' % r, abs(y1 - oy1) < 0.05,
              '(%.2f mm out)' % (oy1 - y1))
    check('rear wall >= 1.2 mm', iy1 - oy1 >= 1.2 - 1e-6, '(%.2f)' % (iy1 - oy1))
    check('bus socket J1 through the front wall', P('jx1') < j1[0] and P('jx2') > j1[2])

    # ------------------------------------------------------------ output
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles', 0)
    doc.saveAs(os.path.join(HERE, 'zx-io24_case.FCStd'))
    gui_document(os.path.join(HERE, 'zx-io24_case.FCStd'), doc,
                 {base: (0.55, 0.55, 0.60), lid: (0.15, 0.15, 0.15)})
    Part.Compound([base_s, lid_s]).exportStep(os.path.join(HERE, 'zx-io24_case.step'))
    for name, s in (('base', base_s), ('lid', lid_s)):     # binary STL, 0.02 mm chord
        m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.2,
                                   Relative=False)
        m.write(os.path.join(HERE, name + '.stl'))
    print('features: Base %d, Lid %d (sketches + pads / pockets / holes)'
          % (len(base.Group), len(lid.Group)))
    print('outer %.1f x %.1f x %.1f mm (base %.1f + lid %.1f, feet %.1f)' % (
        P('ox2') - P('ox1'), P('oy2') - P('oy1'), zt - P('zb'), -P('zb'), zt,
        max(P('feet'), 0)))
    print('%d checks failed' % len(fails) if fails else 'all case checks passed')
    return 1 if fails else 0


# freecadcmd runs the file with __name__ set to the module name
_rc = main()
if _rc:
    sys.exit(_rc)
