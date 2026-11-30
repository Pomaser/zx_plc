"""Tiny KiCad schematic writer: library symbols, parts, labels, sheets.

Parts are placed by coordinates; every pin is joined to its net with a short
wire stub and a label (or a power symbol), or by a direct wire for nets whose
name starts with '=' (internal nets between neighbouring parts). The written
schematic is checked against the intended nets by check.py (netlist export).
"""
import copy
import math
import os
import uuid as _uuid

from sexpr import Sym, dump, find, findall, parse

KICAD_SYMBOLS = os.environ.get(
    'KICAD_SYMBOL_DIR',
    '/var/lib/flatpak/runtime/org.kicad.kicad.Library/x86_64/stable/active/files/symbols')
PROJECT = 'zx-io24'
GRID = 1.27
STUB = 2.54

# power nets drawn with power symbols: net -> lib_id
POWER = {
    'GND': 'power:GND', '+5V': 'power:+5V', '+9V': 'power:+9V',
    '+24V': 'power:+24V', '+5VP': 'power:+5VP', 'GNDPWR': 'power:GNDPWR',
}
POWER_UP = {'+5V', '+9V', '+24V', '+5VP'}   # symbol body above the pin

_NS = _uuid.UUID('6f1c8e4e-2b7a-4d7e-9a51-1d3c2a9b0e24')


def uid(*key):
    """Stable UUID from a key, so regenerated files diff cleanly."""
    return str(_uuid.uuid5(_NS, '/'.join(str(k) for k in key)))


def S(x):
    return Sym(x)


def snap(v):
    return round(round(v / GRID) * GRID, 4)


# ---------------------------------------------------------------- libraries
class Libs:
    def __init__(self):
        self.cache = {}
        self.custom = {}            # name -> symbol tree (lib 'zx-io24')
        self.flat = {}

    def _lib(self, lib):
        if lib not in self.cache:
            path = os.path.join(KICAD_SYMBOLS, lib + '.kicad_sym')
            t = parse(open(path).read())
            self.cache[lib] = {s[1]: s for s in findall(t, 'symbol')}
        return self.cache[lib]

    def get(self, lib_id):
        """Flattened symbol tree named lib_id (as stored in lib_symbols)."""
        if lib_id not in self.flat:
            self.flat[lib_id] = self._get(lib_id)
        return copy.deepcopy(self.flat[lib_id])

    def _get(self, lib_id):
        lib, name = lib_id.split(':')
        if lib == PROJECT:
            s = copy.deepcopy(self.custom[name])
        else:
            syms = self._lib(lib)
            s = copy.deepcopy(syms[name])
            ext = find(s, 'extends')
            if ext:
                parent = copy.deepcopy(syms[ext[1]])
                props = {p[1]: p for p in findall(s, 'property')}
                out = [parent[0], name]
                for x in parent[2:]:
                    if isinstance(x, list) and x[0] == 'property' and x[1] in props:
                        np = copy.deepcopy(x)
                        np[2] = props[x[1]][2]
                        out.append(np)
                    elif isinstance(x, list) and x[0] == 'symbol':
                        x = copy.deepcopy(x)
                        x[1] = name + x[1][len(ext[1]):]
                        out.append(x)
                    else:
                        out.append(x)
                have = {p[1] for p in findall(out, 'property')}
                for k, p in props.items():
                    if k not in have:
                        out.append(p)
                s = out
        s[1] = lib_id
        return s

    def rect(self, lib_id, unit):
        """Body rectangle (x1, y1, x2, y2) of a unit, symbol coordinates."""
        for sub in findall(self.get(lib_id), 'symbol'):
            u, st = sub[1].rsplit('_', 2)[-2:]
            if int(st) not in (0, 1) or int(u) not in (0, unit):
                continue
            r = find(sub, 'rectangle')
            if r:
                a, b = find(r, 'start'), find(r, 'end')
                return (float(a[1]), float(a[2]), float(b[1]), float(b[2]))
        return None

    def pins(self, lib_id, unit):
        """[(number, name, x, y, angle, type)] of one unit (body style 1)."""
        s = self.get(lib_id)
        res = []
        base = lib_id.split(':')[1]
        for sub in findall(s, 'symbol'):
            u, st = sub[1].rsplit('_', 2)[-2:]
            if int(st) not in (0, 1) or int(u) not in (0, unit):
                continue
            for p in findall(sub, 'pin'):
                at = find(p, 'at')
                res.append((find(p, 'number')[1], find(p, 'name')[1],
                            float(at[1]), float(at[2]), float(at[3]), str(p[1])))
        return res


LIBS = Libs()


# ------------------------------------------------------------ custom symbols
def eff(size=1.27, justify=None, hide=False):
    e = [S('effects'), [S('font'), [S('size'), size, size]]]
    if justify:
        e.append([S('justify')] + [S(j) for j in justify.split()])
    out = e
    return out, hide


def prop(name, value, x, y, ang=0, hide=False, justify=None):
    p = [S('property'), name, value, [S('at'), x, y, ang]]
    if hide:
        p.append([S('hide'), S('yes')])
    e = [S('effects'), [S('font'), [S('size'), 1.27, 1.27]]]
    if justify:
        e.append([S('justify')] + [S(j) for j in justify.split()])
    p.append(e)
    return p


def make_symbol(name, ref, value, fp, desc, body, pins, units=None):
    """body = (x1, y1, x2, y2); pins = [(num, name, x, y, ang, type, hidden)].
    Pins at body edges, length 2.54."""
    x1, y1, x2, y2 = body
    s = [S('symbol'), name,
         [S('pin_names'), [S('offset'), 1.016]],
         [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')],
         [S('on_board'), S('yes')],
         prop('Reference', ref, x1, y1 + 1.27, 0, justify='left bottom'),
         prop('Value', value, x1, y2 - 1.27, 0, justify='left top'),
         prop('Footprint', fp, 0, 0, 0, hide=True),
         prop('Datasheet', '', 0, 0, 0, hide=True),
         prop('Description', desc, 0, 0, 0, hide=True)]
    g = [S('symbol'), name + '_0_1',
         [S('rectangle'), [S('start'), x1, y1], [S('end'), x2, y2],
          [S('stroke'), [S('width'), 0.254], [S('type'), S('default')]],
          [S('fill'), [S('type'), S('background')]]]]
    s.append(g)
    u = [S('symbol'), name + '_1_1']
    for num, pname, x, y, ang, typ, hidden in pins:
        p = [S('pin'), S(typ), S('line'), [S('at'), x, y, ang],
             [S('length'), 2.54]]
        if hidden:
            p.append([S('hide'), S('yes')])
        p += [[S('name'), pname, [S('effects'), [S('font'), [S('size'), 1.27, 1.27]]]],
              [S('number'), num, [S('effects'), [S('font'), [S('size'), 1.27, 1.27]]]]]
        u.append(p)
    s.append(u)
    s.append([S('embedded_fonts'), S('no')])
    LIBS.custom[name] = s
    return s


# ------------------------------------------------------------------ geometry
def rot(x, y, a):
    r = math.radians(a)
    c, s_ = round(math.cos(r)), round(math.sin(r))
    return x * c - y * s_, x * s_ + y * c


DIRV = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}  # sheet coords


class Part:
    def __init__(self, sheet, ref, lib_id, value, fp, x, y, rot_=0, unit=1,
                 nets=None, fields=None, mirror=None, turn=True,
                 text_left=False, tpos=None, bom=True):
        self.sheet, self.ref, self.lib_id = sheet, ref, lib_id
        self.value, self.fp = value, fp
        self.x, self.y, self.rot, self.unit = snap(x), snap(y), rot_, unit
        self.nets = nets or {}
        self.fields = fields or {}
        self.mirror = mirror
        self.turn = turn            # turn horizontal power stubs up / down
        self.text_left = text_left  # ref / value left of a vertical 2-pin part
        self.tpos = tpos            # ((dx, dy, justify) ref, (...) value)
        self.bom = bom

    def pin_points(self):
        """{number: (x, y, outward_dir_deg)} in sheet coordinates."""
        out = {}
        for num, name, px, py, ang, typ in LIBS.pins(self.lib_id, self.unit):
            if self.mirror == 'y':
                px, ang = -px, (180 - ang) % 360
            rx, ry = rot(px, py, self.rot)
            body_dir = (ang + self.rot) % 360          # pin -> body
            out_dir = (body_dir + 180) % 360           # away from body
            out[num] = (round(self.x + rx, 4), round(self.y - ry, 4), out_dir,
                        name, typ)
        return out


class Sheet:
    def __init__(self, name, fname, title, paper='A3'):
        self.name, self.fname, self.title, self.paper = name, fname, title, paper
        self.uuid = uid('sheet', name)
        self.parts = []
        self.items = []
        self.texts = []
        self.pwr = 0

    def part(self, *a, **k):
        p = Part(self, *a, **k)
        self.parts.append(p)
        return p

    def text(self, s, x, y, size=1.27):
        self.texts.append((s, snap(x), snap(y), size))


# ------------------------------------------------------------------- writing
def wire(a, b):
    return [S('wire'), [S('pts'), [S('xy'), a[0], a[1]], [S('xy'), b[0], b[1]]],
            [S('stroke'), [S('width'), 0], [S('type'), S('default')]],
            [S('uuid'), uid('w', a, b)]]


def label_item(kind, net, x, y, d):
    ang = {0: 0, 90: 90, 180: 180, 270: 270}[d]
    just = 'left bottom' if d in (0, 90) else 'right bottom'
    if kind == 'global_label':
        just = 'left' if d in (0, 90) else 'right'
        return [S('global_label'), net, [S('shape'), S('bidirectional')],
                [S('at'), x, y, ang], [S('fields_autoplaced'), S('yes')],
                [S('effects'), [S('font'), [S('size'), 1.27, 1.27]],
                 [S('justify')] + [S(j) for j in just.split()]],
                [S('uuid'), uid('gl', net, x, y)]]
    return [S('label'), net, [S('at'), x, y, ang],
            [S('effects'), [S('font'), [S('size'), 1.27, 1.27]],
             [S('justify')] + [S(j) for j in just.split()]],
            [S('uuid'), uid('l', net, x, y)]]


def symbol_instance(sheet, root_uuid, lib_id, ref, value, fp, x, y, r, unit,
                    pins, key, fields=None, mirror=None, hide_ref=False,
                    hide_val=False, text_left=False, tpos=None, bom=True):
    s = [S('symbol'), [S('lib_id'), lib_id], [S('at'), x, y, r]]
    if mirror:
        s.append([S('mirror'), S(mirror)])
    s += [[S('unit'), unit], [S('exclude_from_sim'), S('no')],
          [S('in_bom'), S('no' if ref.startswith('#') or not bom else 'yes')],
          [S('on_board'), S('no' if ref.startswith('#') else 'yes')],
          [S('dnp'), S('no')], [S('uuid'), uid('sym', key)]]
    # reference / value text placed beside the symbol
    name = lib_id.split(':')[1]
    vertical = name in SMALL2 and \
        ((name in BASE_VERTICAL) != (r in (90, 270)))
    fa = 90 if r in (90, 270) else 0          # keep field text horizontal
    if tpos:
        (rx, ry, rj), (vx, vy, vj) = tpos
        s.append(prop('Reference', ref, x + rx, y + ry, fa, justify=rj))
        s.append(prop('Value', value, x + vx, y + vy, fa, justify=vj))
    elif lib_id.startswith('power:'):
        natural = 90 if value in POWER_UP or value == 'PWR_FLAG' else 270
        bdir = (natural + r) % 360
        dx, dy = DIRV[bdir]
        far = 5.08 if value in ('GNDPWR', 'PWR_FLAG') else 3.81
        just = {0: 'left', 180: 'right'}.get(bdir)
        s.append(prop('Reference', ref, x, y, fa, hide=True))
        s.append(prop('Value', value, round(x + dx * (far + 0.6), 4),
                      round(y + dy * far, 4), fa, justify=just))
    elif vertical:
        tx, tj = (x - 1.905, 'right') if text_left else (x + 1.905, 'left')
        s.append(prop('Reference', ref, tx, y - 0.635, fa, justify=tj))
        s.append(prop('Value', value, tx, y + 1.27, fa, justify=tj,
                      hide=hide_val))
    elif name in SMALL2:
        s.append(prop('Reference', ref, x, y - 2.54, fa))
        s.append(prop('Value', value, x, y + 2.54, fa, hide=hide_val))
    else:
        rect = LIBS.rect(lib_id, unit)
        if lib_id in ('Isolator:TLP291-4',) or (lib_id == '74xx:74HC14' and
                                                unit != 7):   # both below
            top = BODY.get(lib_id, 5.08)
            s.append(prop('Reference', ref, x, y + top + 1.27, fa))
            s.append(prop('Value', value, x, y + top + 3.81, fa))
        elif rect:
            # beside the centre pins (VCC / GND): above and below the body
            x1, y1, x2, y2 = rect
            top, bot = y - max(y1, y2), y - min(y1, y2)
            s.append(prop('Reference', ref, x + 1.905, top - 1.27, fa,
                          justify='left bottom'))
            s.append(prop('Value', value, x + 1.905, bot + 1.27, fa,
                          justify='left top'))
        else:
            top = BODY.get(lib_id, 5.08)
            s.append(prop('Reference', ref, x, y - top - 1.27, fa))
            s.append(prop('Value', value, x, y + top + 1.27, fa))
    s.append(prop('Footprint', fp, x, y, 0, hide=True))
    s.append(prop('Datasheet', '', x, y, 0, hide=True))
    for k, v in (fields or {}).items():
        s.append(prop(k, v, x, y, 0, hide=True))
    for num in pins:
        s.append([S('pin'), num, [S('uuid'), uid('pin', key, num)]])
    s.append([S('instances'), [S('project'), PROJECT,
             [S('path'), '/%s/%s' % (root_uuid, sheet.uuid),
              [S('reference'), ref], [S('unit'), unit]]]])
    return s


SMALL2 = {'R_Small', 'C_Small', 'C_Polarized_Small', 'LED_Small',
          'D_Zener_Small', 'D_Small', 'D_TVS_Small', 'Fuse_Small'}
BASE_VERTICAL = {'R_Small', 'C_Small', 'C_Polarized_Small'}
BODY = {}   # lib_id -> half height for text placement (filled by user code)


def netname(net):
    """'=name#group' -> name (wired nets, optionally a group of a named net)."""
    return net.lstrip('=').split('#')[0]


def build(sheets, root_title, out_dir, global_nets=None):
    """Write the root + sub-sheets. Returns {net: [(ref, pin)]} as intended."""
    root_uuid = uid('root')
    intended = {}
    sheets_of = {}
    for sh in sheets:
        for p in sh.parts:
            for num, net in p.nets.items():
                if net is None:
                    continue
                sheets_of.setdefault(netname(net), set()).add(sh.name)
    for sh in sheets:
        used = set()
        body = []
        wired = {}
        lib_ids = []

        def emit(n, x, y, d, turn):
            """Stub from a pin end + power symbol or label for net n."""
            dx, dy = DIRV[d]
            ex, ey = round(x + dx * STUB, 4), round(y + dy * STUB, 4)
            body.append(wire((x, y), (ex, ey)))
            if n in POWER:
                up = n in POWER_UP
                natural = 90 if up else 270
                if d in (0, 180) and turn:
                    nx, ny = ex, round(ey + (-STUB if up else STUB), 4)
                    body.append(wire((ex, ey), (nx, ny)))
                    ex, ey = nx, ny
                    sd = natural
                else:
                    sd = d                      # symbol lies sideways
                r = (sd - natural) % 360
                sh.pwr += 1
                ref = '#PWR%s%03d' % (sh.name[:2].upper(), sh.pwr)
                lid = POWER[n]
                if lid not in lib_ids:
                    lib_ids.append(lid)
                body.append(symbol_instance(
                    sh, root_uuid, lid, ref, n, '', ex, ey, r, 1, ['1'],
                    (sh.name, ref)))
            else:
                kind = 'global_label' if len(sheets_of[n]) > 1 or \
                    (global_nets and n in global_nets) else 'label'
                body.append(label_item(kind, n, ex, ey, d))

        for p in sh.parts:
            if p.lib_id not in lib_ids:
                lib_ids.append(p.lib_id)
            pts = p.pin_points()
            missing = set(pts) - set(p.nets)
            if missing:
                raise SystemExit('%s: pins without net: %s' % (p.ref, sorted(missing)))
            extra = set(p.nets) - set(pts)
            if extra:
                raise SystemExit('%s: unknown pins %s' % (p.ref, sorted(extra)))
            key = (sh.name, p.ref, p.unit)
            body.append(symbol_instance(sh, root_uuid, p.lib_id, p.ref, p.value,
                                        p.fp, p.x, p.y, p.rot, p.unit,
                                        sorted(pts), key, p.fields, p.mirror,
                                        text_left=p.text_left, tpos=p.tpos,
                                        bom=p.bom))
            for num, (x, y, d, pname, typ) in sorted(pts.items()):
                net = p.nets[num]
                if net is None:
                    if typ != 'no_connect':
                        body.append([S('no_connect'), [S('at'), x, y],
                                     [S('uuid'), uid('nc', p.ref, num)]])
                    continue
                n = netname(net)
                intended.setdefault(n, []).append((p.ref, num))
                if net.startswith('='):
                    # a '#' group stays within one part; plain '=' nets join parts
                    k = (net, p.ref) if '#' in net else (net, None)
                    wired.setdefault(k, []).append((x, y, d, p.turn))
                    continue
                emit(n, x, y, d, p.turn)
        for (raw, _), pts in wired.items():
            n = netname(raw)
            if len(pts) < 2:
                raise SystemExit('%s: wired net %s has one pin' % (sh.name, raw))
            for a, b in zip(pts, pts[1:]):
                if a[0] == b[0] or a[1] == b[1]:
                    body.append(wire(a[:2], b[:2]))
                else:
                    c = (b[0], a[1])
                    body.append(wire(a[:2], c))
                    body.append(wire(c, b[:2]))
            if '#' in raw:                  # a wired group of a named net
                emit(n, pts[0][0], pts[0][1], pts[0][2], True)
        # junctions where three or more wire ends / pins meet
        ends = {}
        for b in body:
            if b[0] == 'wire':
                for xy in find(b, 'pts')[1:]:
                    k = (xy[1], xy[2])
                    ends[k] = ends.get(k, 0) + 1
        for k, c in ends.items():
            if c >= 3:
                body.append([S('junction'), [S('at'), k[0], k[1]],
                             [S('diameter'), 0], [S('color'), 0, 0, 0, 0],
                             [S('uuid'), uid('j', sh.name, k)]])
        for s, x, y, size in sh.texts:
            body.append([S('text'), s, [S('exclude_from_sim'), S('no')],
                         [S('at'), x, y, 0],
                         [S('effects'), [S('font'), [S('size'), size, size]],
                          [S('justify'), S('left'), S('top')]],
                         [S('uuid'), uid('t', sh.name, x, y)]])
        doc = [S('kicad_sch'), [S('version'), S('20250610')],
               [S('generator'), 'zx-io24-gen'], [S('generator_version'), '10.0'],
               [S('uuid'), sh.uuid], [S('paper'), sh.paper],
               [S('title_block'), [S('title'), sh.title],
                [S('company'), 'ZX-PLC'], [S('rev'), '1']],
               [S('lib_symbols')] + [LIBS.get(l) for l in lib_ids]] + body + \
              [[S('embedded_fonts'), S('no')]]
        open(os.path.join(out_dir, sh.fname), 'w').write(dump(doc) + '\n')
    # root sheet
    rbody = []
    for i, sh in enumerate(sheets):
        x, y = 30 + i * 70, 50
        rbody.append([S('sheet'), [S('at'), x, y], [S('size'), 55, 25],
                      [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')],
                      [S('on_board'), S('yes')], [S('dnp'), S('no')],
                      [S('stroke'), [S('width'), 0], [S('type'), S('solid')]],
                      [S('fill'), [S('color'), 0, 0, 0, 0]],
                      [S('uuid'), sh.uuid],
                      prop('Sheetname', sh.name, x, y - 0.8, 0,
                           justify='left bottom'),
                      prop('Sheetfile', sh.fname, x, y + 25.8, 0,
                           justify='left top'),
                      [S('instances'), [S('project'), PROJECT,
                       [S('path'), '/' + root_uuid, [S('page'), str(i + 2)]]]]])
        rbody.append([S('text'), sh.title, [S('exclude_from_sim'), S('no')],
                      [S('at'), x + 2, y + 5, 0],
                      [S('effects'), [S('font'), [S('size'), 2, 2]],
                       [S('justify'), S('left'), S('top')]],
                      [S('uuid'), uid('rt', sh.name)]])
    doc = [S('kicad_sch'), [S('version'), S('20250610')],
           [S('generator'), 'zx-io24-gen'], [S('generator_version'), '10.0'],
           [S('uuid'), root_uuid], [S('paper'), 'A4'],
           [S('title_block'), [S('title'), root_title], [S('company'), 'ZX-PLC'],
            [S('rev'), '1']],
           [S('lib_symbols')]] + rbody + \
          [[S('sheet_instances'), [S('path'), '/', [S('page'), '1']]],
           [S('embedded_fonts'), S('no')]]
    open(os.path.join(out_dir, PROJECT + '.kicad_sch'), 'w').write(dump(doc) + '\n')
    return intended
