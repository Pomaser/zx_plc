#!/usr/bin/env python3
"""JLCPCB fabrication + assembly files of ZX-PLC-IO24.

Run with the KiCad Python (pcbnew) from this folder:
    flatpak run --command=python3 org.kicad.kicad fab_jlcpcb.py
(it calls kicad-cli itself, or $KICAD_CLI). Writes fab/jlcpcb/:
    zx-io24_gerbers.zip    Gerbers (Protel names, no X2, silkscreen minus mask)
                           + Excellon drill (mm, PTH / NPTH separate)
    zx-io24_bom_jlc.csv    Comment, Designator, Footprint, LCSC Part #, MPN, Note
    zx-io24_cpl_jlc.csv    Designator, Mid X, Mid Y, Layer, Rotation
The LCSC part numbers come from the table MPN (looked up in the JLCPCB part
search); check the stock before ordering and the rotation of every part in
the JLCPCB placement preview.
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

# value -> (LCSC part, MPN, note); matched on the start of the value. The
# LCSC numbers were looked up in the JLCPCB part search (1 Dec 2026: in stock
# unless noted); the parts without one are not at LCSC (order elsewhere and
# solder them by hand).
MPN = [
    ('82C55A', 'C3199318', 'CS82C55AZ (Renesas, PLCC-44, 0-70 C)',
     'goes into the PLCC-44 socket U6 (hand); LCSC stock low (10); alternative '
     'XINLUDA XP8255 C561281'),
    ('74HCT688', 'C2649422', 'CD74HCT688M96 (TI, SOIC-20 wide)', ''),
    ('74HCT245', 'C5979', '74HCT245D,653 (Nexperia, SO-20 wide)', ''),
    ('74HCT541', 'C352960', 'SN74HCT541DWR (TI, SOIC-20 wide)', ''),
    ('74HCT238', 'C553161', 'CD74HCT238M96 (TI, SOIC-16)', ''),
    ('74HCT74', 'C352961', 'SN74HCT74DR (TI, SOIC-14)', ''),
    ('74HCT14', 'C6769', 'SN74HCT14DR (TI, SOIC-14)', ''),
    ('TLP291-4', 'C60900', 'TLP291-4(GB-TP,E) (Toshiba, SO-16)', ''),
    ('VN808CM-E', 'C1556555', 'VN808CM-E (ST, PowerSO-36)', 'tab soldered (thermal vias)'),
    ('AMS1117-5.0', 'C6187', 'AMS1117-5.0 (SOT-223)', 'basic part'),
    ('2k2', 'C4212406', 'ERJ-P08F2201V (Panasonic, 2.2k 1 % 0.66 W 1206)',
     '>= 0.5 W needed (reverse 30 V input: 0.39 W)'),
    ('1k5', 'C114929', 'RC1206FR-071K5L (Yageo, 1.5k 1 % 1206)', ''),
    ('10k', 'C25804', '0603WAF1002T5E (10k 1 % 0603)', 'basic part'),
    ('1k', 'C21190', '0603WAF1001T5E (1k 1 % 0603)', 'basic part'),
    ('100', 'C22775', '0603WAF1000T5E (100R 1 % 0603)', 'basic part'),
    ('100n/50V', 'C49678', 'CC0805KRX7R9BB104 (100 nF 50 V X7R 0805)', 'basic part'),
    ('100n', 'C14663', 'CC0603KRX7R9BB104 (100 nF 50 V X7R 0603)', 'basic part'),
    ('10n', 'C57112', '0603B103K500NT (10 nF 50 V X7R 0603)', 'basic part'),
    ('10u/50V', 'C596319', 'CC1210KKX7R9BB106 (10 uF 50 V X7R 1210)', ''),
    ('10u/25V', 'C15850', 'CL21A106KAYNNNE (10 uF 25 V X5R 0805)', 'basic part'),
    ('10u', 'C15850', 'CL21A106KAYNNNE (10 uF 25 V X5R 0805)', 'basic part'),
    ('1u/10V', 'C91186', 'CC0805KKX7R8BB105 (1 uF 25 V X7R 0805)', ''),
    ('22u/10V', 'C7198', 'TAJB226K010RNJ (22 uF 10 V tantalum case B)', 'polarized'),
    ('1N4148W', 'C81598', '1N4148W (SOD-123)', 'basic part'),
    ('BZT52C6V2', 'C173405', 'BZT52C6V2 (MDD, SOD-123)', ''),
    ('BZT52C5V1', 'C173407', 'BZT52C5V1 (MDD, SOD-123)', ''),
    ('SMAJ30A', 'C113965', 'SMAJ30A (MDD, SMA)', 'unidirectional'),
    ('5A slow', 'C57525', '0466005.NRHF (Littelfuse, 5 A 1206)', ''),
    ('PTC 0.2A', 'C185112', 'MF-NSMF020-2 (Bourns, 0.2 A hold, 1206)', ''),
    ('green', 'C2292', 'KT-0805YG (yellow-green 570 nm, VF 1.8-2.4 V, 0805)',
     'low VF needed in the input loop: no blue-green InGaN LED'),
    ('yellow', 'C2296', 'KT-0805Y (0805)', 'basic part'),
    ('red', 'C84256', 'NCD0805R1 (0805)', 'basic part'),
    ('RESET', 'C183624', 'TS-1102-5516 (SOFNG, 6 x 6 mm THT)', 'THT'),
    ('PTSM 0,5/8', '', 'Phoenix PTSM 0,5/ 8-2,5-H THR R32 (1770940)',
     'not in stock at LCSC: order from a Phoenix distributor, solder by hand'),
    ('PTSM 0,5/4', '', 'Phoenix PTSM 0,5/ 4-2,5-H THR R32',
     'not in stock at LCSC: order from a Phoenix distributor, solder by hand'),
    ('ZX bus socket', '', '0.1" card-edge socket 2x28, key at 5, tails straddling a 1.6 mm board',
     'NOT for assembly, hand-solder; LCSC has only the vertical WingTAT ED56BGFBK '
     '(C5173309), whose two tail rows would have to be bent to straddle the board'),
]
PLCC_SOCKET = ('', 'PLCC-44 through-hole socket + CS82C55AZ (Renesas, LCSC C3199318)',
               'socket not at LCSC: order elsewhere, solder by hand; the chip goes into '
               'it (LCSC stock low: 10; alternative XINLUDA XP8255 C561281)')


def mpn(value, fpname=''):
    """(LCSC, MPN, note) of a BOM line."""
    if fpname.startswith('PLCC-44'):
        return PLCC_SOCKET
    best = None
    for k, lcsc, m, n in MPN:          # the longest matching key wins ('100n' > '100')
        if value.startswith(k) and (best is None or len(k) > len(best[0])):
            best = (k, lcsc, m, n)
    return best[1:] if best else ('', '', '')


def run(args):
    cmd = CLI.split() + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('failed: %s\n%s' % (' '.join(cmd), r.stderr[-2000:]))


# JLCPCB's part models have another zero orientation than the KiCad footprints for some
# packages: added to the KiCad rotation (degrees, counter-clockwise). Checked in the JLCPCB
# placement preview on 7 Dec 2026 (pin 1 dot / "+" marks against fab/jlcpcb/zx-io24_polarity.png):
# the SOIC / HSOP ICs had to be turned 90 deg clockwise, the tantalum C2 and the SOT-223 U1 by
# 180 deg;
# SOD-123, SMA, 0805 LEDs and the passives were right.
JLC_ROT = (('SOIC-', -90), ('HSOP-', -90), ('CP_EIA-', 180), ('SOT-223', 180))


def jlc_rot(fpname):
    for prefix, deg in JLC_ROT:
        if fpname.startswith(prefix):
            return deg
    return 0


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
        rot = fp.GetOrientationDegrees() + jlc_rot(str(fp.GetFPID().GetLibItemName()))
        cpl.append((ref, '%.4fmm' % pcbnew.ToMM(p.x), '%.4fmm' % -pcbnew.ToMM(p.y), side,
                    '%g' % (rot % 360)))

    def natural(r):
        k = r.rstrip('0123456789')
        return (k, int(r[len(k):] or 0))
    # JLCPCB refuses one LCSC part on several BOM lines (e.g. C1 10u/25V and C3 10u are
    # the same capacitor): merge such lines (the first value is kept as the comment)
    lines = {}
    for (val, fpname), refs in groups.items():
        lcsc, m, n = mpn(val, fpname)
        key = lcsc or (val, fpname)
        if key in lines:
            lines[key][1].extend(refs)
        else:
            lines[key] = [val, list(refs), fpname, lcsc, m, n]
    for ln in lines.values():
        ln[1].sort(key=natural)
    with open(os.path.join(OUT, 'zx-io24_bom_jlc.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN', 'Note'])
        for val, refs, fpname, lcsc, m, n in sorted(lines.values(),
                                                    key=lambda ln: natural(ln[1][0])):
            w.writerow([val, ','.join(refs), fpname, lcsc, m, n])
    with open(os.path.join(OUT, 'zx-io24_cpl_jlc.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for row in sorted(cpl, key=lambda r: natural(r[0])):
            w.writerow(row)
    print('written:', ', '.join(sorted(os.listdir(OUT))))
    print('gerber files:', ', '.join(sorted(os.listdir(g))))
    print('BOM lines:', len(lines), ' placements:', len(cpl))


if __name__ == '__main__':
    sys.exit(main())
