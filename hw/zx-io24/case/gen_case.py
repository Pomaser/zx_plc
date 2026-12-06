#!/usr/bin/env python3
"""ZX-PLC-IO24 enclosure: base + lid for 3D printing (FreeCAD Part scripting).

    flatpak run --command=freecadcmd org.freecad.FreeCAD case/gen_case.py

Reads board.json (case/board_data.py, KiCad) and the board model
3d/zx-io24_mech.step, writes zx-io24_case.FCStd, zx-io24_case.step, base.stl,
lid.stl and checks the fit (no case part may touch the board or a part on it).

Coordinates of the board STEP: x 0..90, y 0 (front edge, bus socket J1 in
front of it) .. -120 (rear edge, terminals), z 0 = bottom face of the board.

The board lies on three standoffs of the base (M3 heat-set inserts); three
M3 x 14 screws go from the top of the lid through its pillars and the board
holes H1-H3 into the inserts and hold everything together. The bus socket J1
stays in front of the box. The terminals stand 1.6 mm over the rear board
edge: the rear wall is flush with their faces (wire entries and release
buttons), each terminal sits in a pocket of the lid that is open at the
bottom (the lid goes on from above) and the base closes the wall under them.
The 26 LEDs (16 inputs, 24 V, 8 outputs, FAULT) shine through 1.6 mm holes in a black bar of the lid: PMMA
end-glow fibres 1.5 mm are pushed in from the top.
"""
import json
import os
import sys

import FreeCAD as App
import MeshPart
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'   # inside the FreeCAD flatpak
V = App.Vector

# ------------------------------------------------------------------ parameters
WALL = 2.0          # side walls
FLOOR = 2.0         # base floor
TOP = 2.0           # lid top
GAP = 0.5           # board edge to the inner wall
REAR_GAP = 0.3      # rear board edge to the rear wall (flush with the terminals)
REAR_RIB = 1.5      # rib inside the rear wall above the terminals
STANDOFF = 5.0      # board bottom above the floor (THT pins: PLCC socket 2.25 mm)
CLEAR_TOP = 1.0     # tallest part (82C55A in its socket) to the lid ceiling
TALLEST = 9.35      # z of the top of the 82C55A (board STEP), checked below
POST_D = 6.6        # standoffs and lid pillars (the H courtyard is 6.9)
INSERT_D = 4.2      # M3 heat-set insert hole
INSERT_DEPTH = 5.5
SCREW_D = 3.4       # M3 clearance
HEAD_D = 6.5        # M3 head counterbore
HEAD_DEPTH = 2.0
FIBRE_D = 1.6       # hole for the 1.5 mm PMMA fibre
LED_BAR_W = 3.6     # bar along the LED row (y)
LED_GAP = 0.4       # bar bottom above the LED top
LED_TOP = 1.6 + 1.0  # 0805 LED top (board top + 1.0)
RESET_D = 4.0       # hole above the RESET button (press it with a pen)
ENGRAVE = 0.6       # depth of the texts
EDGE_Z = 14.0       # bottom of the board above the desk when plugged into the
                    # ZX Spectrum +2 (measured on the grey +2)
FOOT_D = 10.0
J1_CLEAR = 0.5      # around the bus socket in the front wall
TERM_CLEAR = 0.2    # around the terminal bodies in the lid pockets


def box(x1, y1, z1, x2, y2, z2):
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    z1, z2 = min(z1, z2), max(z1, z2)
    return Part.makeBox(x2 - x1, y2 - y1, z2 - z1, V(x1, y1, z1))


def cyl(x, y, z1, z2, d):
    return Part.makeCylinder(d / 2, z2 - z1, V(x, y, z1))


def text(s, x, y, z, size, centre=True):
    """Engraving tool: the text as a solid from z down ENGRAVE (and 1 above)."""
    chars = Part.makeWireString(s, FONT, size, 0)
    faces = []
    for ws in chars:
        if ws:
            faces.append(Part.Face(ws, 'Part::FaceMakerBullseye'))
    f = Part.Compound(faces)
    bb = f.BoundBox
    dx = x - (bb.XMin + bb.XMax) / 2 if centre else x - bb.XMin
    dy = y - (bb.YMin + bb.YMax) / 2
    f.translate(V(dx, dy, z - ENGRAVE))
    return f.extrude(V(0, 0, ENGRAVE + 1.0))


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


def fuse(shapes):
    s = shapes[0]
    for t in shapes[1:]:
        s = s.fuse(t)
    return s.removeSplitter()


def main():
    d = json.load(open(os.path.join(HERE, 'board.json')))
    bx1, by1, bx2, by2 = 0.0, -120.0, 90.0, 0.0           # the board outline
    T = d['thickness']
    board = Part.Shape()
    board.read(os.path.join(HERE, '..', '3d', 'zx-io24_mech.step'))
    bodies = term_bodies(board, d['terminals'], by1)
    face = min(b[2] for b in bodies.values())      # the terminal faces
    ix1, iy1, ix2, iy2 = bx1 - GAP, by1 - REAR_GAP, bx2 + GAP, by2 + GAP
    ox1, oy1, ox2, oy2 = ix1 - WALL, face, ix2 + WALL, iy2 + WALL
    zs = T - TERM_CLEAR                  # base / lid joint in the rear wall
    zf = -STANDOFF                       # floor top
    zb = zf - FLOOR                      # bottom of the base
    zc = TALLEST + CLEAR_TOP             # lid ceiling
    zt = zc + TOP                        # lid top
    j1 = d['j1']                         # bus socket (courtyard, in front of y 0)
    jx1, jx2 = j1[0] - J1_CLEAR, j1[2] + J1_CLEAR
    holes = d['holes']

    # ------------------------------------------------------------ base
    base = box(ox1, oy1, zb, ox2, oy2, 0)
    base = base.cut(box(ix1, iy1, zf, ix2, iy2, 1))
    base = base.cut(box(jx1, iy2 - 1, -3.2 - J1_CLEAR, jx2, oy2 + 1, 1))   # J1 in front
    # the rear wall under the terminals (up to just below them)
    base = base.fuse(box(ox1, oy1, -0.1, ox2, iy1, zs))
    posts = [cyl(x, y, zf - 0.1, 0, POST_D) for x, y in holes.values()]
    base = base.fuse(fuse(posts))
    for x, y in holes.values():
        base = base.cut(cyl(x, y, -INSERT_DEPTH, 1, INSERT_D))
    feet = EDGE_Z - STANDOFF - FLOOR
    if feet > 0.5:
        for x, y in ((ox1 + 7, oy2 - 7), (ox2 - 7, oy2 - 7),
                     (ox1 + 7, oy1 + 7), (ox2 - 7, oy1 + 7)):
            base = base.fuse(cyl(x, y, zb - feet, zb + 0.1, FOOT_D))
    else:
        print('WARNING: EDGE_Z %.1f leaves no room for feet (%.1f mm)' % (EDGE_Z, feet))
    base = base.removeSplitter()

    # ------------------------------------------------------------ lid
    lid = box(ox1, oy1, 0, ox2, oy2, zt).cut(box(ix1, iy1, -1, ix2, iy2, zc))
    lid = lid.cut(box(jx1, iy2 - 1, -1, jx2, oy2 + 1, 4.8 + J1_CLEAR))     # J1 in front
    lid = lid.cut(box(ox1 - 1, oy1 - 1, -1, ox2 + 1, iy1, zs))          # base there
    # a rib inside the thin rear wall, above the terminals
    ztop = max(b[4] for b in bodies.values()) + TERM_CLEAR
    lid = lid.fuse(box(ix1, iy1 - 0.1, ztop + 0.4, ix2, iy1 + REAR_RIB, zc + 0.1))
    # the terminal pockets: their faces flush with the wall, open at the bottom
    for x1, x2, y1, z1, z2 in bodies.values():
        lid = lid.cut(box(x1 - TERM_CLEAR, oy1 - 1, zs - 1, x2 + TERM_CLEAR,
                          iy1 + 0.1, z2 + TERM_CLEAR))
    # pillars at H1-H3 with the screw holes and head counterbores
    for x, y in holes.values():
        lid = lid.fuse(cyl(x, y, T, zc + 0.1, POST_D))
    for x, y in holes.values():
        lid = lid.cut(cyl(x, y, T - 1, zt + 1, SCREW_D))
        lid = lid.cut(cyl(x, y, zt - HEAD_DEPTH, zt + 1, HEAD_D))
    # LED bar: one segment per group (not over the tall parts between them)
    leds = d['leds']
    ly = leds[0]['xy'][1]
    groups = {}
    for led in leds:
        g = led['name'].split('.')[0]
        groups.setdefault(g, []).append(led['xy'][0])
    gq = {}                              # QX0 and FAULT share one segment
    for g, xs in groups.items():
        gq.setdefault('QX0' if g == 'FAULT' else g, []).extend(xs)
    zbar = LED_TOP + LED_GAP
    for g, xs in gq.items():
        lid = lid.fuse(box(min(xs) - 1.25, ly - LED_BAR_W / 2, zbar,
                           max(xs) + 1.25, ly + LED_BAR_W / 2, zc + 0.1))
    for led in leds:
        x, y = led['xy']
        lid = lid.cut(cyl(x, y, zbar - 1, zt + 1, FIBRE_D))
    rx, ry = d['reset_centre']
    lid = lid.cut(cyl(rx, ry, zc - 1, zt + 1, RESET_D))
    # texts on the top
    eng = [text('ZX-PLC-IO24', 45, -18, zt, 6),
           text('RESET', rx, ry - 5, zt, 2.5)]
    names = {'IX0': '%IX0', 'IX1': '%IX1', '24V': '24V', 'QX0': '%QX0'}
    for g, label in names.items():
        xs = groups[g]
        eng.append(text(label, (min(xs) + max(xs)) / 2, ly + 4.2, zt, 2.6))
    eng.append(text('F', groups['FAULT'][0], ly + 4.2, zt, 2.6))
    for led in leds:                     # channel numbers below the LEDs
        name = led['name']
        if '.' in name:
            eng.append(text(name.split('.')[1], led['xy'][0], ly - 3.6, zt, 2.0))
    lid = lid.cut(fuse(eng)).removeSplitter()

    # ------------------------------------------------------------ checks
    fails = []

    def check(name, ok, detail=''):
        print('%-58s %s %s' % (name, 'ok' if ok else 'FAIL', detail))
        if not ok:
            fails.append(name)

    top = max(s.BoundBox.ZMax for s in board.Solids)
    check('ceiling above the tallest part >= 0.8 mm', zc - top >= 0.8 - 1e-6,
          '(%.2f, top of the board model %.2f)' % (zc - top, top))
    under = min(s.BoundBox.ZMin for s in board.Solids
                if s.BoundBox.YMin < -1)   # J1 (in front of the board) excepted
    check('floor below the lowest pin >= 0.5 mm', under - zf >= 0.5 - 1e-6,
          '(%.2f)' % (under - zf))
    for name, part in (('base', base), ('lid', lid)):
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
               if any(lid.isInside(V(led['xy'][0] + dx, led['xy'][1] + dy, z), 1e-4, True)
                      for z in (zbar + 0.2, zc - 0.5, zt - 0.2)
                      for dx, dy in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6)))]
    check('an open fibre hole (1.2 mm) above every LED (%d)' % len(leds), not blocked,
          '(%s)' % ' '.join(blocked) if blocked else '')
    walls = [led['ref'] for led in leds
             if not lid.isInside(V(led['xy'][0] + 1.25, led['xy'][1], zc - 0.5), 1e-4, True)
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
    check('bus socket J1 through the front wall', jx1 < j1[0] and jx2 > j1[2])

    # ------------------------------------------------------------ output
    doc = App.newDocument('zx_io24_case')
    for name, s in (('Base', base), ('Lid', lid)):
        o = doc.addObject('Part::Feature', name)
        o.Shape = s
    doc.recompute()
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles', 0)
    doc.saveAs(os.path.join(HERE, 'zx-io24_case.FCStd'))
    Part.Compound([base, lid]).exportStep(os.path.join(HERE, 'zx-io24_case.step'))
    for name, s in (('base', base), ('lid', lid)):     # binary STL, 0.02 mm chord
        m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.2,
                                   Relative=False)
        m.write(os.path.join(HERE, name + '.stl'))
    print('outer %.1f x %.1f x %.1f mm (base %.1f + lid %.1f, feet %.1f)' % (
        ox2 - ox1, oy2 - oy1, zt - zb, -zb, zt, max(feet, 0)))
    print('%d checks failed' % len(fails) if fails else 'all case checks passed')
    return 1 if fails else 0


# freecadcmd runs the file with __name__ set to the module name
_rc = main()
if _rc:
    sys.exit(_rc)
