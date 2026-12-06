#!/usr/bin/env python3
"""Autorouting of zx-io24.kicad_pcb with Freerouting (Specctra DSN / SES).

Runs with KiCad's Python (pcbnew):
    flatpak run --command=python3 org.kicad.kicad route.py export OUT.dsn
    java -jar freerouting-X.jar -de OUT.dsn -do OUT.ses -mp 100
    flatpak run --command=python3 org.kicad.kicad route.py import OUT.ses
    flatpak run --command=python3 org.kicad.kicad route.py replace REF...
"replace" moves parts to their gen_pcb.py places on the routed board and rips
up only their tracks (then export / Freerouting / import as above). "export" writes the board (net classes from zx-io24.kicad_pro: Default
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


def replace(board, refs):
    """Move the footprints REFS to their places in gen_pcb.py on the routed
    board and rip up their tracks: from each of their pads along the track up
    to the first via, pad or branch. The pours go too (route.py import adds
    them again). Then "export": Freerouting keeps the other tracks and only
    routes the missing connections."""
    import gen_pcb
    place = gen_pcb.placement()
    fps = [board.FindFootprintByReference(r) for r in refs]
    pads = [p for fp in fps for p in fp.Pads()]
    tracks = [t for t in board.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vias = [t for t in board.GetTracks() if t.GetClass() == 'PCB_VIA']
    allpads = [p for fp in board.GetFootprints() for p in fp.Pads()]

    def ends_at(pt, layer, skip):
        return [t for t in tracks if t not in skip and t.GetLayer() == layer
                and (t.GetStart() == pt or t.GetEnd() == pt)]

    rip = []
    for t in tracks:
        if t in rip:
            continue
        for end, other in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
            if any(p.GetNetCode() == t.GetNetCode() and p.HitTest(end) for p in pads):
                chain, cur, pt = [t], t, other
                while True:      # follow the track while it does not branch
                    if any(v.GetPosition() == pt for v in vias) or any(
                            p.GetNetCode() == t.GetNetCode() and p.HitTest(pt)
                            for p in allpads):
                        break
                    nxt = ends_at(pt, cur.GetLayer(), chain)
                    if len(nxt) != 1:
                        break
                    cur = nxt[0]
                    chain.append(cur)
                    pt = cur.GetEnd() if cur.GetStart() == pt else cur.GetStart()
                rip += [c for c in chain if c not in rip]
                break
    for r, fp in zip(refs, fps):           # moved after finding their tracks
        x, y, rot = place[r]
        fp.SetPosition(gen_pcb.mm(x, y))
        fp.SetOrientationDegrees(rot)
        gen_pcb.term_pads(r, fp)
    zones = [z for z in board.Zones() if not z.GetIsRuleArea()]
    for z in zones:
        board.Remove(z)
    for t in rip:
        board.Remove(t)
    board.Save(PCB)
    print('moved %s, %d track segments ripped up, pours removed -> %s'
          % (' '.join(refs), len(rip), PCB))


def main():
    cmd, path = sys.argv[1], os.path.abspath(sys.argv[2])
    board = pcbnew.LoadBoard(PCB)
    if cmd == 'export':
        if not pcbnew.ExportSpecctraDSN(board, path):
            raise SystemExit('DSN export failed')
        print('written', path)
        return
    if cmd == 'replace':
        replace(board, sys.argv[2:])
        return
    if cmd != 'import':
        raise SystemExit('export | import | replace REF...')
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
            # at the rear edge (the bridge between the two pins of X4.1) only
            # as wide as keeps the copper 0.3 mm from the edge
            ymax = max(pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().y))
            t.SetWidth(mm(min(2.5, 2 * (H - 0.3 - ymax))))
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
    # and track ends that touch nothing (a via the router dropped), repeated
    # while removing one leaves another one free
    tracks = [t for t in board.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vias = {(v.GetPosition().x, v.GetPosition().y)
            for v in board.GetTracks() if v.GetClass() == 'PCB_VIA'}
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    gone = [t for t in tracks if t.GetStart() == t.GetEnd()]

    def free(t, pt, ends):
        if ends[(pt.x, pt.y, t.GetLayer())] > 1 or (pt.x, pt.y) in vias:
            return False
        if any(p.IsOnLayer(t.GetLayer()) and p.HitTest(pt) for p in pads):
            return False
        return not any(o is not t and o not in gone and o.GetLayer() == t.GetLayer()
                       and o.HitTest(pt) for o in tracks)     # a T junction
    while True:
        ends = {}
        for t in tracks:
            if t not in gone:
                for pt in (t.GetStart(), t.GetEnd()):
                    k = (pt.x, pt.y, t.GetLayer())
                    ends[k] = ends.get(k, 0) + 1
        new, cut = [], 0
        for t in tracks:
            if t in gone:
                continue
            for pt, setp in ((t.GetStart(), t.SetStart), (t.GetEnd(), t.SetEnd)):
                if not free(t, pt, ends):
                    continue
                # another track joins this one in the middle (T): only the
                # piece from there to the free end goes
                tees = [q for o in tracks if o is not t and o not in gone
                        and o.GetLayer() == t.GetLayer()
                        for q in (o.GetStart(), o.GetEnd())
                        if t.HitTest(q) and q != t.GetStart() and q != t.GetEnd()]
                if tees:
                    setp(min(tees, key=lambda q: (q.x - pt.x) ** 2 + (q.y - pt.y) ** 2))
                    cut += 1
                else:
                    new.append(t)
                break
        if not new and not cut:
            break
        gone += new
        if cut:
            print('shortened %d dangling track ends to their T junction' % cut)
    for t in gone:
        board.Remove(t)
    if gone:
        print('removed %d zero-length / dangling track segments' % len(gone))
    board.Save(PCB)
    print('routes + pours ->', PCB)


if __name__ == '__main__':
    main()
