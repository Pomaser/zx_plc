#!/usr/bin/env python3
"""Simple VRML 3D models for the parts the KiCad library has no model for.

Writes lib/zx-io24.3dshapes/*.wrl and *.step (the same boxes, with the
outer dimensions from the data sheets, good enough for the 3D view, the
STEP export of the board and a fit check):
- Phoenix PTSM 0,5/8 and /4 -2,5-H THR: black body (n-1)*2.5 + 4.7 mm wide,
  10 mm deep, 5.3 mm high (as the Phoenix STEP), 2.8 mm in front of the pin row y = 0, wire
  openings and release slots drawn (the Phoenix STEP model is more exact)
- PLCC-44 THT socket with the 82C55A in it
- the ZX bus socket J1 straddling the board edge (body in front of the edge)
KiCad VRML units: 1 = 0.1 inch (2.54 mm); x right, y = -footprint y, z up
from the top of the board.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'lib', 'zx-io24.3dshapes')
U = 2.54


def box(x1, y1, z1, x2, y2, z2, rgb):
    """A box between footprint coordinates (mm, y down) and heights z.
    Returns the VRML text; the raw box is kept for the STEP writer."""
    BOXES.append((min(x1, x2), -max(y1, y2), min(z1, z2),
                  max(x1, x2), -min(y1, y2), max(z1, z2), rgb))
    cx, cy, cz = (x1 + x2) / 2 / U, -(y1 + y2) / 2 / U, (z1 + z2) / 2 / U
    sx, sy, sz = abs(x2 - x1) / U, abs(y2 - y1) / U, abs(z2 - z1) / U
    return ('Transform { translation %.4f %.4f %.4f children [ Shape {\n'
            ' appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f '
            'specularColor 0.2 0.2 0.2 shininess 0.3 } }\n'
            ' geometry Box { size %.4f %.4f %.4f } } ] }\n'
            % (cx, cy, cz, rgb[0], rgb[1], rgb[2], sx, sy, sz))


BOXES = []
BLACK = (0.06, 0.06, 0.06)


def step_text(name, boxes):
    """AP214 STEP with one MANIFOLD_SOLID_BREP per box (planar faces, mm),
    coloured with STYLED_ITEMs."""
    ents = []

    def e(txt):
        ents.append(txt)
        return '#%d' % len(ents)

    def pt(p):
        return e("CARTESIAN_POINT('',(%.4f,%.4f,%.4f))" % p)

    def dr(d):
        return e("DIRECTION('',(%.4f,%.4f,%.4f))" % d)

    solids = []
    for (x1, y1, z1, x2, y2, z2, rgb) in boxes:
        V = {}
        for i, x in enumerate((x1, x2)):
            for j, y in enumerate((y1, y2)):
                for k, z in enumerate((z1, z2)):
                    V[(i, j, k)] = e("VERTEX_POINT('',%s)" % pt((x, y, z)))
        coord = {(0, 0): x1, (0, 1): x2, (1, 0): y1, (1, 1): y2, (2, 0): z1, (2, 1): z2}

        def xyz(c):
            return (coord[(0, c[0])], coord[(1, c[1])], coord[(2, c[2])])
        edges = {}

        def edge(a, b):
            key = tuple(sorted((a, b)))
            if key not in edges:
                pa, pb = xyz(key[0]), xyz(key[1])
                d = tuple(pb[t] - pa[t] for t in range(3))
                ln = max(abs(v) for v in d)
                vec = e("VECTOR('',%s,%.4f)" % (dr(tuple(v / ln for v in d)), ln))
                line = e("LINE('',%s,%s)" % (pt(pa), vec))
                edges[key] = (e("EDGE_CURVE('',%s,%s,%s,.T.)" % (V[key[0]], V[key[1]], line)),
                              key[0])
            ec, first = edges[key]
            return e("ORIENTED_EDGE('',*,*,%s,%s)" % (ec, '.T.' if first == a else '.F.'))
        faces = []
        # each face: axis, side, loop of 4 corners counter-clockwise seen from outside
        for ax in range(3):
            for side in (0, 1):
                o = [t for t in range(3) if t != ax]
                corners = []
                for (u, v) in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    c = [0, 0, 0]
                    c[ax], c[o[0]], c[o[1]] = side, u, v
                    corners.append(tuple(c))
                # orientation: (o0 x o1) is +ax for ax 0 (y,z), 1 (x,z -> -y), 2 (x,y)
                plus = (ax != 1)
                if (side == 1) != plus:
                    corners.reverse()
                loop = [edge(corners[t], corners[(t + 1) % 4]) for t in range(4)]
                n = [0.0, 0.0, 0.0]
                n[ax] = 1.0 if side else -1.0
                ref = [0.0, 0.0, 0.0]
                ref[o[0]] = 1.0
                origin = xyz(corners[0])
                ax3 = e("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (
                    pt(origin), dr(tuple(n)), dr(tuple(ref))))
                plane = e("PLANE('',%s)" % ax3)
                el = e("EDGE_LOOP('',(%s))" % ','.join(loop))
                fb = e("FACE_OUTER_BOUND('',%s,.T.)" % el)
                faces.append(e("ADVANCED_FACE('',(%s),%s,.T.)" % (fb, plane)))
        shell = e("CLOSED_SHELL('',(%s))" % ','.join(faces))
        solid = e("MANIFOLD_SOLID_BREP('',%s)" % shell)
        solids.append((solid, rgb))
    # units / context
    lu = e("(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))")
    au = e("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))")
    su = e("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())")
    unc = e("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-04),%s,'distance_accuracy_value','')" % lu)
    ctx = e("(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((%s)) "
            "GLOBAL_UNIT_ASSIGNED_CONTEXT((%s,%s,%s)) REPRESENTATION_CONTEXT('',''))"
            % (unc, lu, au, su))
    origin = e("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (pt((0, 0, 0)), dr((0, 0, 1)), dr((1, 0, 0))))
    rep = e("ADVANCED_BREP_SHAPE_REPRESENTATION('%s',(%s,%s),%s)" % (
        name, ','.join(s_ for s_, _ in solids), origin, ctx))
    app = e("APPLICATION_CONTEXT('automotive design')")
    e("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,%s)" % app)
    pc = e("PRODUCT_CONTEXT('',%s,'mechanical')" % app)
    prod = e("PRODUCT('%s','%s','',(%s))" % (name, name, pc))
    pdf = e("PRODUCT_DEFINITION_FORMATION('','',%s)" % prod)
    pdc = e("PRODUCT_DEFINITION_CONTEXT('part definition',%s,'design')" % app)
    pd = e("PRODUCT_DEFINITION('design','',%s,%s)" % (pdf, pdc))
    pds = e("PRODUCT_DEFINITION_SHAPE('','',%s)" % pd)
    e("SHAPE_DEFINITION_REPRESENTATION(%s,%s)" % (pds, rep))
    styled = []
    for s_, rgb in solids:
        col = e("COLOUR_RGB('',%.3f,%.3f,%.3f)" % rgb)
        fac = e("FILL_AREA_STYLE_COLOUR('',%s)" % col)
        fill = e("FILL_AREA_STYLE('',(%s))" % fac)
        ssfa = e("SURFACE_STYLE_FILL_AREA(%s)" % fill)
        sss = e("SURFACE_SIDE_STYLE('',(%s))" % ssfa)
        ssu = e("SURFACE_STYLE_USAGE(.BOTH.,%s)" % sss)
        psa = e("PRESENTATION_STYLE_ASSIGNMENT((%s))" % ssu)
        styled.append(e("STYLED_ITEM('color',(%s),%s)" % (psa, s_)))
    e("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),%s)" % (
        ','.join(styled), ctx))
    head = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ZX-PLC-IO24 simple model'),'2;1');\n"
            "FILE_NAME('%s.step','',(''),(''),'zx-io24 gen_3d.py','','');\n"
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n" % name)
    body = ''.join('#%d=%s;\n' % (i + 1, t) for i, t in enumerate(ents))
    return head + body + 'ENDSEC;\nEND-ISO-10303-21;\n'


def save(name, parts):
    """Write NAME.wrl and NAME.step (same boxes)."""
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + '.wrl'), 'w') as f:
        f.write('#VRML V2.0 utf8\n# ZX-PLC-IO24 simple model: %s\n' % name)
        f.writelines(parts)
    with open(os.path.join(OUT, name + '.step'), 'w') as f:
        f.write(step_text(name, BOXES))
    del BOXES[:]


GREY = (0.62, 0.64, 0.66)
DARK = (0.12, 0.12, 0.13)
ORANGE = (0.95, 0.45, 0.08)
TIN = (0.80, 0.80, 0.78)
GOLD = (0.85, 0.68, 0.25)
GREEN = (0.10, 0.28, 0.15)


def ptsm(n):
    """Black housing 22.2 x 10 mm for n = 8 (the outline of the KiCad
    footprint), 5.3 mm high (the Phoenix STEP model; fallback when it is missing);
    the wire openings face the board edge (+y), a release slot per pole on top."""
    w = (n - 1) * 2.5
    x1, x2 = -2.35, w + 2.35
    p = [box(x1, -7.2, 0, x2, 2.8, 5.3, BLACK)]
    for k in range(n):
        x = k * 2.5
        p.append(box(x - 0.8, 2.75, 1.2, x + 0.8, 2.85, 3.0, DARK))     # wire hole
        p.append(box(x - 0.5, -0.5, 5.25, x + 0.5, 2.2, 5.35, (0.35, 0.35, 0.36)))  # release slot
    return p


def plcc_socket():
    cx, cy = -1.27, 6.35               # centre of the pin field
    h = 11.75
    p = [box(cx - h, cy - h, 0, cx + h, cy + h, 3.2, DARK)]
    c = 8.3                            # PLCC-44 body 16.6 mm
    p.append(box(cx - c, cy - c, 1.4, cx + c, cy + c, 5.0, (0.08, 0.08, 0.08)))
    p.append(box(cx - 0.5, cy - c + 0.8, 5.0, cx + 0.5, cy - c + 1.8, 5.05, GREY))
    return p


def plcc_chip():
    """Only the 82C55A (16.6 mm, 3.7 mm high) as it sits in the Adam Tech
    PLCC-44-AT socket (STEP from the maker): bottom 5.6 mm above the board."""
    cx, cy, c = -1.27, 6.35, 8.3
    return [box(cx - c, cy - c, 5.6, cx + c, cy + c, 9.3, (0.08, 0.08, 0.08)),
            box(cx - 0.5, cy - c + 0.8, 9.3, cx + 0.5, cy - c + 1.8, 9.35, GREY)]


def zx_socket():
    x1, x2 = -(27 * 2.54) - 5.5, 5.5
    p = [box(x1, -11.0, -4.8, x2, -0.2, 3.2, GREEN)]
    for n in [k for k in range(1, 29) if k != 5]:
        x = -(n - 1) * 2.54
        p.append(box(x - 0.3, -0.2, 0.0, x + 0.3, 5.6, 0.3, GOLD))        # top tail
        p.append(box(x - 0.3, -0.2, -1.9, x + 0.3, 5.6, -1.6, GOLD))      # bottom tail
    xs = -4 * 2.54
    p.append(box(xs - 0.6, -11.05, -1.6, xs + 0.6, -10.95, 0.0, (0.9, 0.9, 0.9)))  # key
    return p


def main():
    save('PTSM_0,5_8_H_THR', ptsm(8))
    save('PTSM_0,5_4_H_THR', ptsm(4))
    save('PLCC-44_THT-Socket_82C55A', plcc_socket())
    save('PLCC-44_82C55A_in_socket', plcc_chip())
    save('ZX_Edge_Socket_Straddle_2x28', zx_socket())
    print('models:', sorted(os.listdir(OUT)))


if __name__ == '__main__':
    main()
