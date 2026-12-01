#!/usr/bin/env python3
"""Autorouting of zx-io24.kicad_pcb with Freerouting (Specctra DSN / SES).

Runs with KiCad's Python (pcbnew):
    flatpak run --command=python3 org.kicad.kicad route.py export OUT.dsn
    java -jar freerouting-X.jar -de OUT.dsn -do OUT.ses -mp 100
    flatpak run --command=python3 org.kicad.kicad route.py import OUT.ses
"export" writes the board (net classes from zx-io24.kicad_pro: Default
0.25 mm, Supply 0.5 mm, Field 0.4 mm; the ISOLATION keep-out becomes a
keep-out for the router; Power24 1.5 mm for the X4 - F1 feed). "import"
reads the routes back and adds the copper pours: GND on both layers of the
logic part, GNDPWR on the bottom of the field part, +24V on the top of the
field part (solid pad connections, the 4 A path F1 - VN808) and a +24V
island under the VN808 on the bottom (heat of its tab).
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, 'zx-io24.kicad_pcb')
W, H = 90.0, 120.0
ISO_TOP, ISO_BOT = 66.0, 70.0          # the isolation strip (gen_pcb.py)


def mm(v):
    return pcbnew.FromMM(v)


def pour(board, net, layer, box, prio=0, solid=False):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(board.FindNet(net))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else
                       pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    ol = z.Outline()
    ol.NewOutline()
    x1, y1, x2, y2 = box
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        ol.Append(mm(x), mm(y))
    board.Add(z)


def main():
    cmd, path = sys.argv[1], os.path.abspath(sys.argv[2])
    board = pcbnew.LoadBoard(PCB)
    if cmd == 'export':
        if not pcbnew.ExportSpecctraDSN(board, path):
            raise SystemExit('DSN export failed')
        print('written', path)
        return
    if cmd != 'import':
        raise SystemExit('export | import')
    if not pcbnew.ImportSpecctraSES(board, path):
        raise SystemExit('SES import failed')
    # post-route fixes (check_fab.py): Freerouting may mix the via sizes
    # (0.6 / 0.4 mm = ring 0.1 mm): keep the diameter, drill 0.3 mm; the 4 A
    # feed X4.1 - F1 gets 2.5 mm (IPC-2221: 4.65 A at 10 K)
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA' and \
                t.GetWidth(pcbnew.F_Cu) - t.GetDrillValue() < mm(0.3):
            t.SetDrill(t.GetWidth(pcbnew.F_Cu) - mm(0.3))
        elif t.GetClass() == 'PCB_TRACK' and t.GetNetname() == '/Outputs/+24V_IN':
            t.SetWidth(mm(2.5))
    for z in list(board.Zones()):           # old pours (not the keep-out)
        if not z.GetIsRuleArea():
            board.Remove(z)
    e = 0.3                                 # inside the board outline
    logic = (e, e, W - e, ISO_TOP)
    field = (e, ISO_BOT, W - e, H - e)
    pour(board, 'GND', pcbnew.B_Cu, logic)
    pour(board, 'GND', pcbnew.F_Cu, logic)
    pour(board, 'GNDPWR', pcbnew.B_Cu, field)
    # the 4 A path: solid connections; a +24V island under the VN808 on the
    # bottom spreads the heat of its tab (thermal vias of the footprint)
    pour(board, '+24V', pcbnew.F_Cu, (48.5, ISO_BOT, W - e, 110.5), solid=True)
    u16 = board.FindFootprintByReference('U16')
    for pad in u16.Pads():
        if pad.GetNumber() == '37' and pad.GetSize().x > mm(5):   # the tab
            bb = pad.GetBoundingBox()
            g = 1.0
            pour(board, '+24V', pcbnew.B_Cu,
                 (pcbnew.ToMM(bb.GetX()) - g, pcbnew.ToMM(bb.GetY()) - g,
                  pcbnew.ToMM(bb.GetRight()) + g, pcbnew.ToMM(bb.GetBottom()) + g),
                 prio=1, solid=True)
            break
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    # zero-length stubs Freerouting leaves (removed last: board.Remove of a
    # track spoils later SWIG casts of board items)
    for t in [t for t in board.GetTracks()
              if t.GetClass() == 'PCB_TRACK' and t.GetStart() == t.GetEnd()]:
        board.Remove(t)
    board.Save(PCB)
    print('routes + pours ->', PCB)


if __name__ == '__main__':
    main()
