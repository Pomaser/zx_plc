#!/usr/bin/env python3
"""JLCPCB fabrication + assembly files of ZX-IO24.

Run with the KiCad Python (pcbnew) from this folder:
    flatpak run --command=python3 org.kicad.kicad fab_jlcpcb.py
(it calls kicad-cli itself, or $KICAD_CLI). Writes fab/jlcpcb/:
    zx-io24_gerbers.zip    Gerbers (Protel names, no X2, silkscreen minus mask)
                           + Excellon drill (mm, PTH / NPTH separate)
    zx-io24_bom_jlc.csv    Comment, Designator, Footprint, LCSC Part #, MPN, Note
    zx-io24_cpl_jlc.csv    Designator, Mid X, Mid Y, Layer, Rotation
The LCSC part numbers are left empty: pick them in the JLCPCB part search
(the MPN column says what to look for), and check the rotation of every
part in the JLCPCB placement preview.
"""
import csv
import os
import shutil
import subprocess
import sys
import zipfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, 'zx-io24.kicad_pcb')
OUT = os.path.join(HERE, 'fab', 'jlcpcb')
CLI = os.environ.get('KICAD_CLI', 'kicad-cli')

LAYERS = 'F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts'

# value -> (MPN / what to order, note); matched on the start of the value
MPN = [
    ('82C55A', 'CS82C55AZ (Renesas, PLCC-44, 0-70 C) or IS82C55AZ (-40-85 C)',
     'in the PLCC-44 socket U6; order separately'),
    ('74HCT688', '74HCT688D (SO-20 wide)', ''),
    ('74HCT245', '74HCT245D (SO-20 wide)', ''),
    ('74HCT541', '74HCT541D (SO-20 wide)', ''),
    ('74HCT238', '74HCT238D (SO-16)', ''),
    ('74HCT74', '74HCT74D (SO-14)', ''),
    ('74HCT14', '74HCT14D (SO-14)', ''),
    ('TLP291-4', 'TLP291-4(GB-TP,E) (Toshiba, SO-16)', ''),
    ('VN808CM-E', 'VN808CMTR-E (ST, PowerSO-36)', 'solder the tab (thermal vias)'),
    ('AMS1117-5.0', 'AMS1117-5.0 (SOT-223)', ''),
    ('2k4', 'ERJ-P08F2401V (Panasonic, 2.4k 1 % 0.66 W 1206)', '0.5 W needed'),
    ('1k5', '1.5k 1 % 1206 (0.25 W)', ''),
    ('10k', '10k 1 % 0603', ''),
    ('1k', '1k 1 % 0603', ''),
    ('100', '100R 1 % 0603', ''),
    ('100n/50V', '100 nF 50 V X7R 0805', ''),
    ('100n', '100 nF 50 V X7R 0603', ''),
    ('10n', '10 nF 50 V X7R 0603', ''),
    ('10u/50V', '10 uF 50 V X7R 1210', ''),
    ('10u/25V', '10 uF 25 V X7R 0805', ''),
    ('10u', '10 uF 16 V X5R 0805', ''),
    ('1u/10V', '1 uF 25 V X7R 0805', ''),
    ('22u/10V', '22 uF 10 V tantalum case B (3528)', 'polarized'),
    ('1N4148W', '1N4148W (SOD-123)', ''),
    ('BZT52C6V2', 'BZT52C6V2 (SOD-123)', ''),
    ('BZT52C5V1', 'BZT52C5V1 (SOD-123)', ''),
    ('SMAJ30A', 'SMAJ30A (SMA)', 'unidirectional'),
    ('5A slow', '0466005.NR (Littelfuse, 5 A 1206)', ''),
    ('PTC 0.2A', 'MF-NSMF020-2 (Bourns, PTC 0.2 A hold, 1206)', ''),
    ('green', 'LED green 0805', ''),
    ('yellow', 'LED yellow 0805', ''),
    ('red', 'LED red 0805', ''),
    ('RESET', 'tactile switch 6 x 6 mm THT', 'THT'),
    ('PTSM 0,5/8', 'Phoenix PTSM 0,5/ 8-2,5-H THR R32 (1770940)', 'THR, wire entry to the edge'),
    ('PTSM 0,5/4', 'Phoenix PTSM 0,5/ 4-2,5-H THR R32', 'THR, wire entry to the edge'),
    ('ZX bus socket', '0.1" card-edge socket 2x28, key at 5, solder tails for a 1.6 mm board',
     'NOT for assembly: hand-solder, straddles the front edge'),
]


def mpn(value):
    for k, m, n in MPN:
        if value.startswith(k):
            return m, n
    return '', ''


def run(args):
    cmd = CLI.split() + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('failed: %s\n%s' % (' '.join(cmd), r.stderr[-2000:]))


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    g = os.path.join(OUT, 'gerbers')
    os.makedirs(g)
    run(['pcb', 'export', 'gerbers', '--layers', LAYERS, '--no-x2', '--subtract-soldermask',
         '--check-zones', '-o', g + '/', PCB])
    run(['pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm',
         '--excellon-zeros-format', 'decimal', '--excellon-separate-th', '--generate-map',
         '--map-format', 'gerberx2', '-o', g + '/', PCB])
    z = os.path.join(OUT, 'zx-io24_gerbers.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
        for name in sorted(os.listdir(g)):
            f.write(os.path.join(g, name), name)

    board = pcbnew.LoadBoard(PCB)
    groups = {}
    cpl = []
    for fp in board.GetFootprints():
        if fp.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_BOM:
            continue
        ref, val = fp.GetReference(), fp.GetValue()
        fpname = str(fp.GetFPID().GetLibItemName())
        groups.setdefault((val, fpname), []).append(ref)
        if fp.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES:
            continue
        p = fp.GetPosition()
        if ref == 'J1' or any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                              for pad in fp.Pads()):
            # THT parts (and J1) have their origin on pin 1: JLCPCB wants the middle
            bb = None
            for pad in fp.Pads():
                b = pad.GetBoundingBox()
                if bb is None:
                    bb = [b.GetX(), b.GetY(), b.GetRight(), b.GetBottom()]
                else:
                    bb = [min(bb[0], b.GetX()), min(bb[1], b.GetY()),
                          max(bb[2], b.GetRight()), max(bb[3], b.GetBottom())]
            p = pcbnew.VECTOR2I((bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2)
        side = 'Bottom' if fp.IsFlipped() else 'Top'
        cpl.append((ref, '%.4fmm' % pcbnew.ToMM(p.x), '%.4fmm' % -pcbnew.ToMM(p.y), side,
                    '%g' % (fp.GetOrientationDegrees() % 360)))

    def natural(r):
        k = r.rstrip('0123456789')
        return (k, int(r[len(k):] or 0))
    with open(os.path.join(OUT, 'zx-io24_bom_jlc.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN', 'Note'])
        for (val, fpname), refs in sorted(groups.items(),
                                          key=lambda i: natural(sorted(i[1], key=natural)[0])):
            m, n = mpn(val)
            w.writerow([val, ','.join(sorted(refs, key=natural)), fpname, '', m, n])
    with open(os.path.join(OUT, 'zx-io24_cpl_jlc.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for row in sorted(cpl, key=lambda r: natural(r[0])):
            w.writerow(row)
    print('written:', ', '.join(sorted(os.listdir(OUT))))
    print('gerber files:', ', '.join(sorted(os.listdir(g))))
    print('BOM lines:', len(groups), ' placements:', len(cpl))


if __name__ == '__main__':
    sys.exit(main())
