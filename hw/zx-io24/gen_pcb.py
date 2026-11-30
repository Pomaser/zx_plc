#!/usr/bin/env python3
"""Start the ZX-IO24 board: outline, footprints with nets, rough placement.

Runs with KiCad's Python (pcbnew), e.g.
    flatpak run --command=python3 org.kicad.kicad gen_pcb.py NETLIST.net
It reads the netlist exported from the schematic, loads every footprint, links
it to its schematic symbol (so "Update PCB from Schematic" matches it), sets
the nets and places the parts in their zones. Tracks are left to the layout
by hand. Re-running overwrites zx-io24.kicad_pcb: use it only to start over.

Board (top view, the computer is north of the board, components up):
    north edge: J1, the bus socket, plugs onto the computer's edge
    south edge: J2, edge fingers (pass-through), X3 / X4 terminals
    east edge:  X1, X2 input terminals
    west part = logic (ZX GND, +5V); east part = field (GNDPWR, 24 V);
    the optocouplers straddle a 4 mm keep-out strip between them.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import find, findall, parse  # noqa: E402

SYSFP = os.environ.get('KICAD_FOOTPRINT_DIR', '/app/share/kicad/footprints')
W, H = 200.0, 110.0            # board size (mm)
ISO_X = 103.0                  # centre of the isolation strip
ISO_W = 4.0


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def load_fp(libname):
    lib, name = libname.split(':')
    if lib == 'zx-io24':
        path = os.path.join(HERE, 'lib', 'zx-io24.pretty')
    else:
        path = os.path.join(SYSFP, lib + '.pretty')
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit('footprint not found: ' + libname)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def field_side(ref):
    """Field-side parts by their reference ranges (see gen_sch.py)."""
    kind, num = ref.rstrip('0123456789'), int(ref.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ#'))
    if kind == 'D' or kind == 'F':
        return True
    if kind == 'R':
        return 100 <= num < 200 or num >= 310
    if kind == 'C':
        return 30 <= num < 40
    return False


# fixed positions: ref -> (x, y, rotation)
FIXED = {
    'J1': (80, 10, 0),           # socket: pin 1 at x = 80, L row to the north
    'J2': (80, H, 0),            # fingers: board edge at y = H
    'X1': (W - 5, 46, 90),       # wire entry faces east, pole 1 at the south
    'X2': (W - 5, 92, 90),
    'X3': (118, H - 5, 0),       # wire entry faces south
    'X4': (165, H - 5, 0),
    'U6': (18, 42, 90),          # 82C55A, DIP-40 (origin = pin 1)
    'U5': (20, 55, 0), 'U7': (38, 55, 0), 'U8': (54, 55, 0), 'U9': (72, 55, 0),
    'U2': (92, 25, 0), 'U3': (92, 45, 0), 'U4': (92, 65, 0),
    'U1': (15, 94, 0), 'JP1': (28, 94, 0), 'SW1': (92, 96, 0),
    'U16': (150, 85, 90),        # VN808, PowerSO-36
    'F1': (185, 92, 0), 'D1': (180, 82, 0), 'C31': (170, 72, 0),
    'H1': (4, 22, 0), 'H2': (W - 16, 4, 0), 'H3': (4, H - 14, 0),
    'H4': (W - 16, H - 4, 0),
}
for k in range(4):                                       # input optos
    FIXED['U%d' % (10 + k)] = (ISO_X, 14 + k * 14, 180)  # LED side east
for k in range(2):                                       # output optos
    FIXED['U%d' % (14 + k)] = (ISO_X, 72 + k * 14, 0)    # LED side west


def main():
    t = parse(open(sys.argv[1]).read())
    out = os.path.join(HERE, 'zx-io24.kicad_pcb')
    board = pcbnew.NewBoard(out)
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.5)

    nets = {}
    pad_net = {}
    for n in findall(find(t, 'nets'), 'net'):
        name = find(n, 'name')[1]
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
        for node in findall(n, 'node'):
            pad_net[(find(node, 'ref')[1], find(node, 'pin')[1])] = name

    comps = findall(find(t, 'components'), 'comp')
    grid = {'logic': [6, 70], 'field': [112, 10]}
    for c in comps:
        ref = find(c, 'ref')[1]
        fp = load_fp(find(c, 'footprint')[1])
        fp.SetReference(ref)
        fp.SetValue(find(c, 'value')[1])
        sp = find(find(c, 'sheetpath'), 'tstamps')[1]
        stamp = find(c, 'tstamps')[1]
        fp.SetPath(pcbnew.KIID_PATH(sp + stamp))
        my = []
        for pad in fp.Pads():
            name = pad_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
                my.append(name)
        if ref in FIXED:
            x, y, r = FIXED[ref]
        else:
            zone = 'field' if field_side(ref) else 'logic'
            g = grid[zone]
            x, y, r = g[0], g[1], 0
            if zone == 'logic':          # rows between the ICs and J2
                g[0] += 5
                if g[0] > 84:
                    g[0], g[1] = 6, g[1] + 4
            else:                        # field zone west of X1 / X2
                g[1] += 4
                if g[1] > 70:
                    g[0], g[1] = g[0] + 6, 10
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(r)
        board.Add(fp)

    # outline with the key slot gap of J2 (the slot itself is in J2)
    slot_x = 80 - 4 * 2.54
    pts = [(0, 0), (W, 0), (W, H), (slot_x + 0.8, H)]
    seg = [(pts[i], pts[i + 1]) for i in range(3)]
    seg += [((slot_x - 0.8, H), (0, H)), ((0, H), (0, 0))]
    for a, b in seg:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)

    # isolation keep-out: no copper, tracks, vias or pour in the strip
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    z.SetZoneName('ISOLATION')
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((ISO_X - ISO_W / 2, 0), (ISO_X + ISO_W / 2, 0),
                 (ISO_X + ISO_W / 2, H), (ISO_X - ISO_W / 2, H)):
        ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)

    # silkscreen notes
    for txt, x, y, layer in (
            ('ZX-IO24  isolated 24 V I/O for ZX-PLC', 30, 101, pcbnew.F_SilkS),
            ('LOGIC (ZX)', 60, 66, pcbnew.F_SilkS),
            ('FIELD 24 V', 140, 66, pcbnew.F_SilkS),
            ('%IX0.0-0.7', W - 14, 30, pcbnew.F_SilkS),
            ('%IX1.0-1.7', W - 14, 75, pcbnew.F_SilkS),
            ('%QX0.0-0.7', 136, H - 13, pcbnew.F_SilkS),
            ('24V DC', 170, H - 13, pcbnew.F_SilkS)):
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(txt)
        tx.SetPosition(mm(x, y))
        tx.SetLayer(layer)
        tx.SetTextSize(mm(1.2, 1.2))
        board.Add(tx)

    board.Save(out)
    print('board: %d footprints, %d nets -> %s'
          % (len(board.GetFootprints()), len(nets), out))


if __name__ == '__main__':
    main()
