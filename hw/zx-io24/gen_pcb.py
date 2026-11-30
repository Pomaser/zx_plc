#!/usr/bin/env python3
"""Start the ZX-IO24 board: outline, footprints with nets, placement.

Runs with KiCad's Python (pcbnew), e.g.
    flatpak run --command=python3 org.kicad.kicad gen_pcb.py NETLIST.net
It reads the netlist exported from the schematic, loads every footprint, links
it to its schematic symbol (so "Update PCB from Schematic" matches it), sets
the nets and places the parts. Tracks are left to the layout by hand.
Re-running overwrites zx-io24.kicad_pcb: use it only to start over.

The board lies flat in the plane of the computer's board (top view, the
computer is north of the board, components up):
    north (front) edge: J1, the bus socket straddling the board edge
    south (rear) edge:  X1, X2 = the 16 inputs
    east side:          X3 = the 8 outputs, X4 = 24 V DC in
Every input has its own column of parts in line with its terminal pin
(3.5 mm pitch: 3k3, 1N4148W, LED, zener, opto, pull-up, filter capacitor);
every output has its own row in line with its pin (1k, opto, pull-down,
LED + 10k). The logic (ZX GND) is the front part, the field (GNDPWR) the
rear band and the east band; the optocouplers straddle the L-shaped
ISOLATION keep-out between them.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import find, findall, parse  # noqa: E402

SYSFP = os.environ.get('KICAD_FOOTPRINT_DIR', '/app/share/kicad/footprints')
W, H = 130.0, 125.0            # board size (mm)
ISO_Y = 82.0                   # centre of the horizontal isolation strip
ISO_X = 78.0                   # centre of the vertical one
ISO_W = 4.0
PITCH = 3.5                    # WAGO 250 pin spacing
X1_X, X2_X = 8.0, 46.5         # pole 1 of the input terminals
X3_Y = 64.0                    # pole 1 of the output terminal (poles go north)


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


def in_x(i):
    """x of input i (0..15) = its terminal pin."""
    return X1_X + PITCH * i if i < 8 else X2_X + PITCH * (i - 8)


def out_y(j):
    """y of output j (0..7) = its terminal pin."""
    return X3_Y - PITCH * j


def placement():
    """ref -> (x, y, rotation in degrees, counter-clockwise)."""
    p = {
        'J1': (73, 0, 0),             # pin 1 at x = 73, board edge y = 0
        'X1': (X1_X, H - 5, 0),       # wire entry faces south
        'X2': (X2_X, H - 5, 0),
        'X3': (W - 5, X3_Y, 90),      # wire entry faces east, pole 1 south
        'X4': (W - 5, 112, 90),
        # logic
        'U6': (6, 28, 90),            # 82C55A, DIP-40 (origin = pin 1)
        'U17': (64, 20, 0),           # 74HCT245 next to J1
        'U5': (12, 42, 0), 'U7': (27, 42, 0), 'U8': (38, 42, 0),
        'U9': (52, 42, 0),
        'U2': (14, 61, 0), 'U3': (32, 61, 0), 'U4': (50, 61, 0),
        'U1': (65, 33, 0), 'JP1': (65, 40, 0), 'F2': (61, 46, 0),
        'F3': (67, 46, 0), 'SW1': (56, 53, 0),   # SW1 origin = pad 1
        'C1': (58.5, 33, 0), 'C2': (60, 39.5, 90), 'C3': (67, 50.5, 0),
        # field, outputs
        'U16': (96, 52, 0),           # VN808, outputs face east
        'C30': (96, 63, 0), 'R330': (92, 40, 0), 'D410': (98, 40, 0),
        # field supply near X4
        'F1': (112, 110, 0), 'D1': (112, 103, 0), 'C31': (100, 108, 0),
        'H1': (W - 4, 4, 0), 'H2': (W - 4, H - 4, 0), 'H3': (88, H - 5, 0),
        'H4': (86, 10, 0),
    }
    for i in range(16):               # input columns
        x = in_x(i)
        p['R%d' % (100 + i)] = (x, 107, 90)     # 3k3 1206
        p['D%d' % (100 + i)] = (x, 102, 90)     # 1N4148W
        p['D%d' % (200 + i)] = (x, 97.5, 90)    # LED green
        p['D%d' % (300 + i)] = (x, 92.5, 90)    # zener 6V2
        p['R%d' % (200 + i)] = (x, 74, 90)      # pull-up 10k (logic)
        p['C%d' % (100 + i)] = (x, 70, 90)      # 10n (logic)
    for g in range(4):                # input optos, LED side (pins 1-8) south
        x = (in_x(4 * g) + in_x(4 * g + 3)) / 2
        p['U%d' % (10 + g)] = (x, ISO_Y, 90)
    for j in range(8):                # output rows
        y = out_y(j)
        p['R%d' % (300 + j)] = (71.5, y, 0)     # 1k (logic)
        p['R%d' % (310 + j)] = (86, y, 0)       # pull-down 10k
        p['R%d' % (320 + j)] = (109.5, y, 0)    # LED resistor 10k
        p['D%d' % (400 + j)] = (114, y, 0)      # LED yellow
    for g in range(2):                # output optos, LED side (pins 1-8) west
        y = (out_y(4 * g) + out_y(4 * g + 3)) / 2
        p['U%d' % (14 + g)] = (ISO_X, y, 0)
    # the rest in small grids
    logic = ['R1'] + ['C%d' % (10 + k) for k in range(10)]
    for k, ref in enumerate(logic):
        p[ref] = (4 + k * 4.6, 52.5, 0)
    field = ['C32', 'C33', 'D2', 'R340', 'D411', 'R341', 'R342']
    for k, ref in enumerate(field):
        p[ref] = (86 + (k % 5) * 6, 90 + (k // 5) * 5, 0)
    return p


def main():
    t = parse(open(sys.argv[1]).read())
    out = os.path.join(HERE, 'zx-io24.kicad_pcb')
    board = pcbnew.NewBoard(out)
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().m_CopperEdgeClearance = pcbnew.FromMM(0.3)

    nets = {}
    pad_net = {}
    for n in findall(find(t, 'nets'), 'net'):
        name = find(n, 'name')[1]
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
        for node in findall(n, 'node'):
            pad_net[(find(node, 'ref')[1], find(node, 'pin')[1])] = name

    place = placement()
    missing = []
    for c in findall(find(t, 'components'), 'comp'):
        ref = find(c, 'ref')[1]
        fp = load_fp(find(c, 'footprint')[1])
        fp.SetReference(ref)
        fp.SetValue(find(c, 'value')[1])
        sp = find(find(c, 'sheetpath'), 'tstamps')[1]
        stamp = find(c, 'tstamps')[1]
        fp.SetPath(pcbnew.KIID_PATH(sp + stamp))
        for pad in fp.Pads():
            name = pad_net.get((ref, pad.GetNumber()))
            if name:
                pad.SetNet(nets[name])
        if ref in place:
            x, y, r = place[ref]
        else:
            missing.append(ref)
            x, y, r = W + 10, 10 + 5 * len(missing), 0
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(r)
        board.Add(fp)
    if missing:
        print('NOT PLACED (right of the board):', ' '.join(missing))

    for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)),
                 ((0, H), (0, 0))):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)

    # isolation keep-out (L shape): no tracks, vias or pours in the strip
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
    h = ISO_W / 2
    for x, y in ((ISO_X - h, 0), (ISO_X + h, 0), (ISO_X + h, ISO_Y + h),
                 (0, ISO_Y + h), (0, ISO_Y - h), (ISO_X - h, ISO_Y - h)):
        ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)

    for txt, x, y in (('ZX-IO24', 40, 34), ('LOGIC (ZX)', 40, 76.5),
                      ('FIELD 24 V', 105, 30),
                      ('%IX0.0 ... %IX0.7', X1_X + 14, H - 14),
                      ('%IX1.0 ... %IX1.7', X2_X + 14, H - 14),
                      ('%QX0.0-0.7', W - 14, 30), ('24V DC', W - 14, 96)):
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(txt)
        tx.SetPosition(mm(x, y))
        tx.SetLayer(pcbnew.F_SilkS)
        tx.SetTextSize(mm(1.2, 1.2))
        board.Add(tx)

    board.Save(out)
    print('board: %d footprints, %d nets -> %s'
          % (len(board.GetFootprints()), len(nets), out))


if __name__ == '__main__':
    main()
