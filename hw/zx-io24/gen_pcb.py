#!/usr/bin/env python3
"""Start the ZX-PLC-IO24 board: outline, footprints with nets, placement.

Runs with KiCad's Python (pcbnew), e.g.
    flatpak run --command=python3 org.kicad.kicad gen_pcb.py NETLIST.net
It reads the netlist exported from the schematic, loads every footprint, links
it to its schematic symbol (so "Update PCB from Schematic" matches it), sets
the nets and places the parts. Tracks are left to the layout by hand.
Re-running overwrites zx-io24.kicad_pcb: use it only to start over.

The board (90 x 120 mm) lies flat in the plane of the computer's board (top
view, the computer is north of the board, components up):
    north (front) edge: J1, the bus socket straddling the board edge
    south (rear) edge:  X1, X2 = the 16 inputs, X4 = 24 V in + sensor supply,
                        X3 = the 8 outputs
The terminals are Phoenix PTSM 0,5 (pitch 2.5 mm). Every input has its own
column of parts in line with its terminal pin (2k2, LED, 1N4148W, zener,
opto channel, pull-up, filter capacitor), every output too (1k, opto
channel, pull-down; the VN808 below them; LED + 10k next to its pin). All I/O
LEDs (and the 24 V and STATUS LEDs) sit in one row at LED_Y, to be seen through a slot in a lid. The logic
(ZX GND) is the front part, the field (GNDPWR) the rear part; all six
optocouplers straddle one straight ISOLATION keep-out across the board.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import find, findall, parse  # noqa: E402

SYSFP = os.environ.get('KICAD_FOOTPRINT_DIR', '/app/share/kicad/footprints')
W, H = 90.0, 120.0             # board size (mm)
LED_Y = 100.5                  # one row of all I/O LEDs (seen through the lid)
ISO_Y = 68.0                   # centre of the isolation strip
ISO_W = 4.0
PITCH = 2.5                    # PTSM 0,5 pin spacing
TERM_OVER = 1.6                # the terminal faces stand out of the rear edge, so
                               # they are flush with the rear wall of the case
TERM_FACE = 2.8                # PTSM ...-H: rear pin row to the wire entry face
TERM_PAD_IN = 0.6              # rear row pads moved inwards: 0.3 mm copper to the edge
X1_X, X2_X, X4_X, X3_X = 4.0, 27.5, 51.0, 65.5   # pole 1 of the rear terminals
J1_X = W / 2 + 13.5 * 2.54     # pin 1 of the bus socket (socket centred)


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


def out_x(j):
    """x of output j (0..7) = its terminal pin."""
    return X3_X + PITCH * j


TERMINALS = ('X1', 'X2', 'X3', 'X4')


def term_pads(ref, fp):
    """The rear row of the terminals is 1.2 mm from the board edge: its oval
    pads reach out only 0.9 mm towards it and 2.1 mm inwards (pad 1 = the
    footprint origin, rotation 0)."""
    if ref not in TERMINALS:
        return
    for pad in fp.Pads():
        if pad.GetPosition().y == fp.GetPosition().y:
            pad.SetOffset(pcbnew.F_Cu, pcbnew.VECTOR2I(0, pcbnew.FromMM(-TERM_PAD_IN)))


def placement():
    """ref -> (x, y, rotation in degrees, counter-clockwise).

    The rows of the input columns are 8-9 mm apart, so every reference can
    stand (rotated) in line with its part between the rows."""
    ty = H + TERM_OVER - TERM_FACE    # pin row 1 of the rear terminals
    p = {
        'J1': (J1_X, 0, 0),           # board edge y = 0
        'X1': (X1_X, ty, 0),          # wire entry faces south (+y)
        'X2': (X2_X, ty, 0),
        'X4': (X4_X, ty, 0),
        'X3': (X3_X, ty, 0),
        # logic, row A, with the bypass capacitors next to the chips
        'U6': (14.6, 13, 0),          # 82C55A, PLCC-44 socket (origin = pin 1)
        'U5': (33, 17, 0), 'U17': (47, 17, 0), 'U9': (61, 17, 0),
        'U7': (73, 15, 0), 'U8': (83, 15, 0),
        # 100 nF right above the VCC pin of every chip (pin 20 / 16 / 14,
        # top right of the SOIC); U6 has VCC (pin 29) inside its socket
        'C14': (8, 33.5, 0), 'C15': (22.2, 32.8, 0),   # U6
        'C13': (37.65, 9.2, 0), 'C19': (51.65, 9.2, 0), 'C18': (65.65, 9.2, 0),
        'C16': (75.47, 8.7, 0), 'C17': (85.47, 9.3, 0),
        # logic, row B
        'U2': (13, 42, 0), 'U3': (27, 42, 0), 'U4': (41, 42, 0),
        'C10': (15.47, 36.3, 0), 'C11': (29.47, 36.3, 0), 'C12': (43.47, 36.3, 0),
        # test points (THT pads, also for a clip from below)
        'TP1': (77, 41, 0), 'TP2': (83, 41, 0),                  # +5V, GND
        'TP3': (60, 106, 0), 'TP4': (63, 90, 0), 'TP5': (63, 96, 0),  # +24V, +5VP, GNDPWR
        'U1': (56, 38, 0), 'JP1': (56, 46, 0), 'F2': (62.5, 49, 0),
        'F3': (68.5, 49, 0), 'SW1': (73, 31, 0),     # SW1 origin = pad 1
        'C1': (62.5, 34, 0), 'C2': (63.5, 39.5, 90), 'C3': (68.5, 42, 0),
        'R1': (80, 46, 0),
        # field: output driver + supply
        'U16': (74.25, 88.5, 270),    # VN808: inputs north, outputs south to X3
        'C30': (85.8, 84, 90),
        # field supply between the inputs and the output driver, above X4
        'F1': (50, 104, 90), 'D1': (55.5, 104, 90),     # next to X4 (4 A)
        'C31': (51, 80, 90), 'C34': (55.5, 80, 90),
        'C32': (59.5, 80, 90), 'D2': (51, 87.5, 90), 'C33': (55, 87.5, 90),
        'R341': (59.5, 87.5, 90), 'R342': (59.5, 94, 90),
        'R340': (55.5, 96.5, 90), 'D411': (60, LED_Y, 90),   # 24 V LED in the LED row
        'R330': (86.2, 96, 90), 'D410': (86.2, LED_Y, 90),   # STATUS in the LED row
        'H1': (3.5, 38, 0), 'H2': (W - 3.5, 32, 0), 'H3': (56, 74, 0),
    }
    for i in range(16):               # input columns (part, then its reference)
        x = in_x(i)
        p['R%d' % (100 + i)] = (x, 105.5, 90)   # 2k2 0.66 W 1206
        p['D%d' % (200 + i)] = (x, LED_Y, 90)   # LED green, in a row with the output LEDs
        p['D%d' % (100 + i)] = (x, 93.5, 90)    # 1N4148W
        p['D%d' % (300 + i)] = (x, 79, 90)      # zener 6V2
        p['R%d' % (200 + i)] = (x, 61.6, 90)    # pull-up 10k (logic)
        p['C%d' % (100 + i)] = (x, 54.5, 90)    # 10n (logic)
    for g in range(4):                # input optos, LED side (pins 1-8) south
        x = (in_x(4 * g) + in_x(4 * g + 3)) / 2 + (-0.5 if g % 2 == 0 else 0.5)
        p['U%d' % (10 + g)] = (x, ISO_Y, 90)
    for g in range(2):                # output optos, LED side north, in line with X3
        cx = (out_x(4 * g) + out_x(4 * g + 3)) / 2 + (-0.5 if g == 0 else 0.5)
        p['U%d' % (14 + g)] = (cx, ISO_Y, 270)
        for k in range(4):
            j = 4 * g + k
            x = cx - 3.81 + 2.54 * k
            p['R%d' % (300 + j)] = (x, 61.6, 90)  # 1k (logic)
            p['R%d' % (310 + j)] = (x, 76, 90)    # pull-down 10k
    for j in range(8):                # output LEDs in line with the pins of X3
        x = out_x(j)
        p['D%d' % (400 + j)] = (x, LED_Y, 90)
        p['R%d' % (320 + j)] = (x, 105.5, 90)
    return p


MODELS = {   # footprint name -> 3D model (the library has none for these)
    # the Phoenix Contact STEP models (phoenixcontact.com, CAD download of
    # 1770940 / 1770908; not in git): origin at the wire-entry face, pin 1 at
    # x 2.05, the pin rows at y 2.8 / 7.8 mm -> offset onto pad 1
    'TerminalBlock_Phoenix_PTSM-0,5-8-2.5-H-THR_1x08_P2.50mm_Horizontal':
        ('${KIPRJMOD}/lib/zx-io24.3dshapes/Phoenix_1770940_PTSM_0,5_8-2,5-H_THR.step',
         (-2.05, -2.8, 0)),
    'TerminalBlock_Phoenix_PTSM-0,5-4-2.5-H-THR_1x04_P2.50mm_Horizontal':
        ('${KIPRJMOD}/lib/zx-io24.3dshapes/Phoenix_1770908_PTSM_0,5_4-2,5-H_THR.step',
         (-2.05, -2.8, 0)),
    # Adam Tech PLCC-44-AT socket (STEP from the maker, not in git): centred,
    # seating plane z -2.78, pin-1 chamfer at -x -y -> rotated onto the
    # footprint
    'PLCC-44_THT-Socket': [
        ('${KIPRJMOD}/lib/zx-io24.3dshapes/PLCC-44-AT.step', (-1.27, -6.35, 2.78), -90),
        # the 82C55A: a PLCC-44 package STEP (not in git), centred, leads at
        # z 0, pin-1 dot turned to the top (pin 1); its leads rest on the
        # socket seat 3.45 mm above the board (top ~0.3 mm above the rim)
        ('${KIPRJMOD}/lib/zx-io24.3dshapes/PLCC-44_chip.step', (-1.27, -6.35, 3.45), -90)],
    'ZX_Edge_Socket_Straddle_2x28_P2.54mm':
        '${KIPRJMOD}/lib/zx-io24.3dshapes/ZX_Edge_Socket_Straddle_2x28.wrl',
    # same body; the library has only the slug-up variant
    'HSOP-36-1EP_11.0x15.9mm_P0.65mm_SlugDown_ThermalVias':
        '${KICAD10_3DMODEL_DIR}/Package_SO.3dshapes/'
        'HSOP-36-1EP_11.0x15.9mm_P0.65mm_SlugUp.step',
}


def set_models(board):
    """Give the footprints without a library 3D model the models of
    gen_3d.py (simple VRML boxes) or a close library model."""
    for fp in board.GetFootprints():
        name = str(fp.GetFPID().GetLibItemName())
        if name in MODELS:
            fp.Models().clear()
            ms = MODELS[name]
            if isinstance(ms, str):
                ms = [(ms, (0, 0, 0), 0)]
            elif isinstance(ms, tuple):
                ms = [ms + (0,)]
            for path, off, rot in ms:
                m = pcbnew.FP_3DMODEL()
                m.m_Filename = path
                m.m_Offset = pcbnew.VECTOR3D(*off)
                m.m_Rotation = pcbnew.VECTOR3D(0, 0, rot)
                fp.Add3DModel(m)


def main():
    if sys.argv[1] == '--models':     # only (re)assign the 3D models of the board
        pcb = os.path.join(HERE, 'zx-io24.kicad_pcb')
        board = pcbnew.LoadBoard(pcb)
        set_models(board)
        board.Save(pcb)
        print('3D models ->', pcb)
        return
    t = parse(open(sys.argv[1]).read())
    out = os.path.join(HERE, 'zx-io24.kicad_pcb')
    board = pcbnew.NewBoard(out)
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().m_CopperEdgeClearance = pcbnew.FromMM(0.25)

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
        term_pads(ref, fp)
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
    for x, y in ((0, ISO_Y - h), (W, ISO_Y - h), (W, ISO_Y + h), (0, ISO_Y + h)):
        ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)

    for txt, x, y in ():              # the silkscreen texts: silk.py
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(txt)
        tx.SetPosition(mm(x, y))
        tx.SetLayer(pcbnew.F_SilkS)
        tx.SetTextSize(mm(1.2, 1.2))
        board.Add(tx)

    set_models(board)
    board.Save(out)
    print('board: %d footprints, %d nets -> %s'
          % (len(board.GetFootprints()), len(nets), out))


if __name__ == '__main__':
    main()
