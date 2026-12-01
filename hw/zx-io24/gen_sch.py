#!/usr/bin/env python3
"""ZX-PLC-IO24: isolated 24 V I/O interface for ZX-PLC (ZX Spectrum 128 bus).

Generates the KiCad schematic (zx-io24.kicad_sch + 3 sub-sheets), the custom
symbol library lib/zx-io24.kicad_sym and nets.json (the intended netlist,
checked by check.py against the netlist KiCad exports).

Register map = UR-4 (TESLA): PA 0x1F, PB 0x3F, PC 0x5F, control 0x7F
(A7 = 0, A0..A4 = 1, A5/A6 select the register). ZX-PLC writes 0x92
(PA, PB in, PC out): PA = %IX0.0-0.7, PB = %IX1.0-1.7, PC = %QX0.0-0.7.
"""
import json
import os

import kisch
from kisch import LIBS, Sheet, build, make_symbol, S
from sexpr import dump

HERE = os.path.dirname(os.path.abspath(__file__))
L = 'zx-io24:'

# ---------------------------------------------------------------- footprints
FP = {
    'R': 'Resistor_SMD:R_0603_1608Metric',
    'R1206': 'Resistor_SMD:R_1206_3216Metric',
    'C': 'Capacitor_SMD:C_0603_1608Metric',
    'C0805': 'Capacitor_SMD:C_0805_2012Metric',
    'C1206': 'Capacitor_SMD:C_1206_3216Metric',
    'CT': 'Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B',
    'C1210': 'Capacitor_SMD:C_1210_3225Metric',
    'LED': 'LED_SMD:LED_0805_2012Metric',
    'SOD123': 'Diode_SMD:D_SOD-123',
    'SMA': 'Diode_SMD:D_SMA',
    'FUSE': 'Fuse:Fuse_1206_3216Metric',
    'SO14': 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',
    'SO16': 'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm',
    'SO20W': 'Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm',
    'OPTO': 'Package_SO:SOIC-16_4.55x10.3mm_P1.27mm',
    'PLCC44': 'Package_LCC:PLCC-44_THT-Socket',
    'SOT223': 'Package_TO_SOT_SMD:SOT-223-3_TabPin2',
    'HSOP36': 'Package_SO:HSOP-36-1EP_11.0x15.9mm_P0.65mm_SlugDown_ThermalVias',
    'SW': 'Button_Switch_THT:SW_PUSH_6mm',
    'SJ3': 'Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm',
    'SOCKET': L + 'ZX_Edge_Socket_Straddle_2x28_P2.54mm',
    # Phoenix PTSM 0,5/..-2,5-H THR: push-in, pitch 2.5 mm, 0.14-0.5 mm2,
    # horizontal wire entry (board edge), 5 mm high
    'T8': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_PTSM-0,5-8-2.5-H-THR_1x08_P2.50mm_Horizontal',
    'T4': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_PTSM-0,5-4-2.5-H-THR_1x04_P2.50mm_Horizontal',
}

# -------------------------------------------------------- the ZX bus (128K)
# Sinclair Wiki "ZX Spectrum 128 edge connector": rows numbered from right to
# left looking into the rear of the computer; 5 is the key slot. Upper row =
# component side of the computer's board.
ZX_UPPER = ['A15', 'A13', 'D7', 'U4', None, 'D0', 'D1', 'D2', 'D6', 'D5', 'D3',
            'D4', '~{INT}', '~{NMI}', '~{HALT}', '~{MREQ}', '~{IORQ}', '~{RD}',
            '~{WR}', '-5V', '~{WAIT}', '+12V', '12VAC', '~{M1}', '~{RFSH}',
            'A8', 'A10', 'U28']
ZX_LOWER = ['A14', 'A12', '+5V_ZX', '+9V_ZX', None, 'GND', 'GND', 'CK', 'A0', 'A1',
            'A2', 'A3', 'L13', 'GND', 'L15', 'L16', 'L17', 'L18', '~{BUSRQ}',
            '~{RESET}', 'A7', 'A6', 'A5', 'A4', '~{ROMCS}', '~{BUSACK}', 'A9',
            'A11']
# pin names shown on the symbol
ZX_UNAME = {'U4': 'NC', 'U28': 'NC'}
ZX_LNAME = {'+5V_ZX': '+5V', '+9V_ZX': '+9V', 'L13': 'NC', 'L15': 'NC', 'L16': 'NC', 'L17': 'NC',
            'L18': 'NC'}


def zx_symbol():
    pins = []
    for i in range(28):
        if ZX_UPPER[i] is None:
            continue
        y = round((13 - i) * 2.54, 2)
        u, lo = ZX_UPPER[i], ZX_LOWER[i]
        pins.append(('U%d' % (i + 1), ZX_UNAME.get(u, u), -12.7, y, 0,
                     'passive', False))
        pins.append(('L%d' % (i + 1), ZX_LNAME.get(lo, lo), 12.7, y, 180,
                     'passive', False))
    make_symbol('ZX_Bus_128', 'J', 'ZX_Bus_128', '',
                'ZX Spectrum 128 expansion edge connector, 2x28, slot at 5',
                (-10.16, 35.56, 10.16, -38.1), pins)


# 82C55A in PLCC-44: DIP pin n -> PLCC n+1 (1..11), n+2 (12..16 -> 13..18
# for 11..16), ... with NC at 1, 12, 23, 34 (Intersil 82C55A data sheet)
def plcc44(dip):
    d = int(dip)
    return str(d + 1 + (d > 10) + (d > 20) + (d > 30))


def plcc_8255_symbol():
    s = LIBS.get('Interface:8255')
    name = '82C55A_PLCC44'
    s[1] = name
    for sub in [x for x in s if isinstance(x, list) and x and x[0] == 'symbol']:
        sub[1] = name + sub[1][len('8255'):]
        for p in [x for x in sub if isinstance(x, list) and x and x[0] == 'pin']:
            for f in p:
                if isinstance(f, list) and f and f[0] == 'number':
                    f[1] = plcc44(f[1])
    for p in [x for x in s if isinstance(x, list) and x and x[0] == 'property']:
        if p[1] == 'Footprint':
            p[2] = FP['PLCC44']
        if p[1] == 'Value':
            p[2] = name
    LIBS.custom[name] = s


def vn808_symbol():
    pins = [('1', 'VCC', -12.7, 20.32, 0, 'power_in', False),
            ('37', 'VCC(TAB)', -12.7, 17.78, 0, 'passive', False)]
    for k in range(8):
        pins.append((str(6 + k), 'IN%d' % (k + 1), -12.7, round(12.7 - 2.54 * k, 2),
                     0, 'input', False))
    pins.append(('20', 'STATUS', -12.7, -12.7, 0, 'open_emitter', False))
    pins.append(('19', 'GND', 0, -25.4, 90, 'power_in', False))
    for k in range(8):
        a, b = 36 - 2 * k, 35 - 2 * k
        y = round(20.32 - 5.08 * k, 2)
        pins.append((str(a), 'OUT%d' % (k + 1), 12.7, y, 180, 'output', False))
        pins.append((str(b), 'OUT%d' % (k + 1), 12.7, round(y - 2.54, 2), 180,
                     'passive', False))
    make_symbol('VN808CM-E', 'U', 'VN808CM-E', FP['HSOP36'],
                'ST octal high-side driver 45 V 0.7 A, PowerSO-36 (pins 2-5, '
                '14-18 NC)', (-10.16, 22.86, 10.16, -22.86), pins)


# ---------------------------------------------------------------- the sheets
def r(sh, ref, val, x, y, n1, n2, horiz=False, fp=None, rot=None):
    return sh.part(ref, 'Device:R_Small', val, fp or FP['R'], x, y,
                   rot_=90 if horiz else 0, nets={'1': n1, '2': n2})


def c(sh, ref, val, x, y, n1, n2, fp=None, pol=False, horiz=False):
    return sh.part(ref, 'Device:C_Polarized_Small' if pol else 'Device:C_Small',
                   val, fp or FP['C'], x, y, rot_=90 if horiz else 0,
                   nets={'1': n1, '2': n2})


def led(sh, ref, val, x, y, a, k, vertical=False, rev=False):
    # LED_Small: K left, A right. rev: A left. vertical: A top.
    rot_ = 90 if vertical else (180 if rev else 0)
    return sh.part(ref, 'Device:LED_Small', val, FP['LED'], x, y, rot_=rot_,
                   nets={'1': k, '2': a})


def diode(sh, ref, lib, val, fp, x, y, k, a, vertical=False, text_left=False):
    # K left, A right; vertical: K top
    return sh.part(ref, lib, val, fp, x, y, rot_=270 if vertical else 0,
                   nets={'1': k, '2': a}, text_left=text_left)


def flag(sh, ref, x, y, net):
    return sh.part(ref, 'power:PWR_FLAG', 'PWR_FLAG', '', x, y,
                   nets={'1': net})


def hct14_power(sh, ref, x, y):
    sh.part(ref, '74xx:74HC14', '74HCT14', FP['SO14'], x, y, unit=7,
            nets={'14': '+5V', '7': 'GND'})


def bus_sheet():
    sh = Sheet('Bus', 'bus.kicad_sch', 'ZX bus, decoder, 82C55, output enable')
    # --- the bus socket (straddle mounted: the board lies in the plane of the
    #     computer's board); only the used signals are connected
    used = {'D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'A0', 'A1', 'A2',
            'A3', 'A4', 'A5', 'A6', 'A7', '~{IORQ}', '~{RD}', '~{WR}', '~{M1}',
            '~{RESET}', '+5V_ZX', '+9V_ZX', 'GND'}
    nets = {}
    for i in range(28):
        if ZX_UPPER[i] is None:
            continue
        for side, sig in (('U', ZX_UPPER[i]), ('L', ZX_LOWER[i])):
            nets['%s%d' % (side, i + 1)] = sig if sig in used else None
    nets['L6'] = nets['L7'] = '=GND#j'          # neighbours: one GND symbol
    sh.part('J1', L + 'ZX_Bus_128', 'ZX bus socket 2x28', FP['SOCKET'], 45, 85,
            nets=nets, turn=False)
    sh.text('J1: card-edge socket 2x28 / 2.54 mm with a key at 5, soldered\n'
            'straddling the front edge of the board (upper contacts on the top\n'
            'side), so the board lies in the plane of the computer\'s board.\n'
            'Pin 1 is the right end looking into the rear of the computer.\n'
            '+2A/+3: no +9V on L4 (JP1 2-3); the other used pins are the same.',
            20, 135)

    # --- logic supply: +9V -> AMS1117-5.0, or the bus +5V (solder jumper)
    sh.part('U1', 'Regulator_Linear:AMS1117-5.0', 'AMS1117-5.0', FP['SOT223'],
            65, 175, nets={'3': '+9V', '2': '+5V_REG', '1': 'GND'})
    c(sh, 'C1', '10u/25V', 40, 180, '+9V', 'GND', fp=FP['C0805'])
    c(sh, 'C2', '22u/10V tant.', 88, 180, '+5V_REG', 'GND', fp=FP['CT'], pol=True)
    # bus protection: resettable fuses in both supply feeds
    sh.part('F2', 'Device:Polyfuse_Small', 'PTC 0.2A', FP['FUSE'], 40, 160,
            rot_=90, nets={'1': '+9V_ZX', '2': '+9V'})
    sh.part('F3', 'Device:Polyfuse_Small', 'PTC 0.2A', FP['FUSE'], 125, 160,
            rot_=90, nets={'1': '+5V_ZX', '2': '+5V_ZXF'})
    sh.part('JP1', 'Jumper:SolderJumper_3_Bridged12', 'REG / BUS', FP['SJ3'],
            112, 172, nets={'1': '+5V_REG', '3': '+5V_ZXF', '2': '+5V'},
            tpos=((0, -5.08, None), (0, -2.54, None)), bom=False)
    c(sh, 'C3', '10u', 130, 180, '+5V', 'GND', fp=FP['C0805'])
    flag(sh, '#FLG01', 142, 170, '+5V')
    flag(sh, '#FLG02', 152, 170, '+9V')
    flag(sh, '#FLG03', 162, 180, 'GND')
    sh.text('JP1 1-2 (default): +5V from the bus +9V through U1 (48K, 128, +2).\n'
            'JP1 2-3: +5V straight from the bus (+2A / +3 have no +9V).\n'
            'F2 / F3 (PTC) protect the computer\'s supply against a fault here.',
            40, 195)

    # --- reset: button + Schmitt buffer
    r(sh, 'R1', '100', 40, 225, '~{RESET}', 'RST_SW', horiz=True)
    sh.part('SW1', 'Switch:SW_Push', 'RESET', FP['SW'], 40, 240,
            nets={'1': 'RST_SW', '2': 'GND'},
            tpos=((0, -3.81, None), (0, 3.81, None)))
    sh.part('U2', '74xx:74HC14', '74HCT14', FP['SO14'], 75, 225, unit=1,
            nets={'1': '~{RESET}', '2': 'RESET'})
    sh.part('U2', '74xx:74HC14', '74HCT14', FP['SO14'], 115, 225, unit=2,
            nets={'3': 'RESET', '4': '~{RST}'})
    hct14_power(sh, 'U2', 145, 230)

    # --- address decoder: /CS = A7=0, A0..A4=1, /IORQ=0, /M1=1
    sh.part('U5', '74xx:74HCT688', '74HCT688', FP['SO20W'], 185, 70, turn=False,
            nets={'2': 'A0', '4': 'A1', '6': 'A2', '8': 'A3', '11': 'A4',
                  '13': 'A7', '15': '~{IORQ}', '17': '~{M1}',
                  '3': '=+5V#r', '5': '=+5V#r', '7': '=+5V#r', '9': '=+5V#r',
                  '12': '=+5V#r', '14': '=GND#r', '16': '=GND#r', '18': '+5V',
                  '1': 'GND', '19': '~{CS}', '20': '+5V', '10': 'GND'})
    sh.text('U5: P=R when A0..A4 = 1, A7 = 0, /IORQ = 0, /M1 = 1\n'
            '(no response to the interrupt acknowledge)', 165, 110)

    # --- 82C55A
    pa = {'4': 0, '3': 1, '2': 2, '1': 3, '40': 4, '39': 5, '38': 6, '37': 7}
    pb = {str(18 + k): k for k in range(8)}
    pc = {'14': 0, '15': 1, '16': 2, '17': 3, '13': 4, '12': 5, '11': 6, '10': 7}
    # data bus buffer: drives the computer's bus only while our port is read
    n = {str(2 + k): 'D%d' % k for k in range(8)}
    n.update({str(18 - k): 'PD%d' % k for k in range(8)})
    n.update({'1': '~{RD}', '19': '~{CS}', '20': '+5V', '10': 'GND'})
    sh.part('U17', '74xx:74HC245', '74HCT245', FP['SO20W'], 215, 80, nets=n)
    sh.text('U17: enabled only by /CS (our ports), direction by /RD\n'
            '(read: 82C55 -> bus). Otherwise the board never drives the bus.',
            200, 122)
    n = {'34': 'PD0', '33': 'PD1', '32': 'PD2', '31': 'PD3', '30': 'PD4',
         '29': 'PD5', '28': 'PD6', '27': 'PD7', '5': '~{RD}', '36': '~{WR}', '6': '~{CS}',
         '9': 'A5', '8': 'A6', '35': 'RESET', '26': '+5V', '7': 'GND'}
    n.update({k: 'PA%d' % v for k, v in pa.items()})
    n.update({k: 'PB%d' % v for k, v in pb.items()})
    n.update({k: 'PC%d' % v for k, v in pc.items()})
    n = {plcc44(k): v for k, v in n.items()}
    sh.part('U6', L + '82C55A_PLCC44', '82C55A', FP['PLCC44'], 265, 80, nets=n)
    sh.text('82C55A (CMOS 8255). A0 = bus A5, A1 = bus A6:\n'
            'PA 0x1F = %IX0, PB 0x3F = %IX1, PC 0x5F = %QX0, CWR 0x7F',
            245, 130)

    # --- output enable: set by RESET, cleared by a mode word with PC lower = out
    sh.part('U7', '74xx:74HCT238', '74HCT238', FP['SO16'], 185, 165, turn=False,
            nets={'1': 'A5', '2': 'A6', '3': 'GND', '4': '~{CS}', '5': '~{WR}',
                  '6': 'D7', '12': 'CWR_WR', '15': None, '14': None, '13': None,
                  '11': None, '10': None, '9': None, '7': None, '16': '+5V',
                  '8': 'GND'})
    sh.part('U8', '74xx:74HCT74', '74HCT74', FP['SO14'], 230, 165, unit=1,
            tpos=((8.89, -5.08, 'left'), (8.89, 5.08, 'left')),
            nets={'2': 'D0', '3': 'CWR_WR', '4': '~{RST}', '1': '+5V',
                  '5': '~{OUT_EN}', '6': None})
    sh.part('U8', '74xx:74HCT74', '74HCT74', FP['SO14'], 230, 195, unit=2,
            tpos=((8.89, -5.08, 'left'), (8.89, 5.08, 'left')),
            nets={'12': 'GND', '11': 'GND', '10': '+5V', '13': '+5V',
                  '9': None, '8': None})
    sh.part('U8', '74xx:74HCT74', '74HCT74', FP['SO14'], 255, 195, unit=3,
            nets={'14': '+5V', '7': 'GND'})
    sh.text('Port C has bus-hold to 1 after a reset, so the outputs stay off\n'
            '(U9 disabled) until the program writes a mode word (D7 = 1) with\n'
            'port C lower as output (D0 = 0), e.g. 0x92. Reset or a mode word\n'
            'with D0 = 1 (0x9B, all inputs) switches them off again.\n'
            'U7 Y3 rises at the start of the write; the data are valid then.',
            165, 215)

    # --- output buffer to the output optocouplers
    n = {str(2 + k): 'PC%d' % k for k in range(8)}
    n.update({str(18 - k): 'QD%d' % k for k in range(8)})
    n.update({'1': '~{OUT_EN}', '19': 'RESET', '20': '+5V', '10': 'GND'})
    sh.part('U9', '74xx:74HCT541', '74HCT541', FP['SO20W'], 350, 80, nets=n)

    # --- decoupling
    for i, ref in enumerate(['U2', 'U3', 'U4', 'U5', 'U6', 'U6', 'U7', 'U8', 'U9',
                             'U17']):
        c(sh, 'C%d' % (10 + i), '100n', 300 + i * 10, 175, '+5V', 'GND')
    sh.text('C10..C19: 100 nF at U2, U3, U4, U5, U6 (2x), U7, U8, U9, U17',
            290, 190)
    for k, net in enumerate(('+5V', 'GND')):          # test points
        sh.part('TP%d' % (k + 1), 'Connector:TestPoint', 'TP ' + net,
                'TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm', 350 + k * 12, 215,
                nets={'1': net}, bom=False)
    for k in range(3):                  # M3 mounting holes (not plated)
        sh.part('H%d' % (k + 1), 'Mechanical:MountingHole', 'M3',
                'MountingHole:MountingHole_3.2mm_M3', 300 + k * 12, 215, nets={},
                bom=False)
    return sh


def inputs_sheet():
    sh = Sheet('Inputs', 'inputs.kicad_sch', '16 isolated inputs 24 V DC (type 1)')
    gates = [('U2', u) for u in (3, 4, 5, 6)] + \
            [('U3', u) for u in range(1, 7)] + [('U4', u) for u in range(1, 7)]
    gate_pins = {1: ('1', '2'), 2: ('3', '4'), 3: ('5', '6'), 4: ('9', '8'),
                 5: ('11', '10'), 6: ('13', '12')}
    opto_pins = {1: ('1', '2', '16', '15'), 2: ('3', '4', '14', '13'),
                 3: ('5', '6', '12', '11'), 4: ('7', '8', '10', '9')}
    for grp in range(2):
        xt = 25 + grp * 200
        x0 = xt + 40
        tn = {str(k + 1): 'I%d.%d' % (grp, k) for k in range(8)}
        sh.part('X%d' % (grp + 1), 'Connector_Generic:Conn_01x08',
                'PTSM 0,5/8 (%%IX%d.0-7)' % grp, FP['T8'], xt, 110,
                mirror='y', nets=tn, turn=False)
        for k in range(8):
            i = grp * 8 + k
            y = 30 + k * 22.86
            field = 'I%d.%d' % (grp, k)
            ref = lambda base: '%s%d' % (base, 100 + i)
            r(sh, ref('R'), '2k2 0.66W 1206', x0, y, field, '=a%d' % i, horiz=True,
              fp=FP['R1206'])
            diode(sh, ref('D'), 'Device:D_Small', '1N4148W', FP['SOD123'],
                  x0 + 7.62, y + 2.54, '=a%d' % i, 'GNDPWR', vertical=True,
                  text_left=True)
            led(sh, 'D%d' % (200 + i), 'green', x0 + 15.24, y, '=a%d' % i,
                '=b%d' % i, rev=True)
            diode(sh, 'D%d' % (300 + i), 'Device:D_Zener_Small', 'BZT52C6V2',
                  FP['SOD123'], x0 + 25.4, y, '=b%d' % i, '=c%d' % i)
            u, unit = 'U%d' % (10 + i // 4), i % 4 + 1
            a, k_, cc, e = opto_pins[unit]
            sh.part(u, 'Isolator:TLP291-4', 'TLP291-4', FP['OPTO'], x0 + 43.18,
                    y + 2.54, unit=unit,
                    nets={a: '=c%d' % i, k_: 'GNDPWR', cc: '=k%d' % i, e: 'GND'})
            r(sh, 'R%d' % (200 + i), '10k', x0 + 55.88, y - 2.54,
              '+5V', '=k%d' % i)
            c(sh, 'C%d' % (100 + i), '10n', x0 + 63.5, y + 2.54, '=k%d' % i, 'GND')
            g, gu = gates[i]
            gi, go = gate_pins[gu]
            port = 'PA%d' % k if grp == 0 else 'PB%d' % k
            sh.part(g, '74xx:74HC14', '74HCT14', FP['SO14'], x0 + 78.74, y,
                    unit=gu, nets={gi: '=k%d' % i, go: port})
    hct14_power(sh, 'U3', 340, 235)
    hct14_power(sh, 'U4', 370, 235)
    sh.text('Field side (0V = GNDPWR, isolated): IN -> 2k2 (0.66 W) -> LED (low VF)\n'
            '-> 6V2 zener -> opto LED. ON at 8-13 V, >= 2.24 mA at 15 V, 6.7 mA at\n'
            '24 V, OFF below 8 V (IEC 61131-2 type 1, ngspice sim/sim_io.py). The\n'
            '1N4148W takes reverse polarity (R: 0.39 W at -30 V).\n'
            'Logic side: opto pulls the 10k low, 74HCT14 inverts back:\n'
            '24 V on the input = 1 in PA / PB.', 30, 245)
    sh.text('Terminals: X1 = %IX0.0-0.7, X2 = %IX1.0-1.7 (Phoenix PTSM 0,5,\n'
            'pitch 2.5 mm, max 0.5 mm2). Sensor supply: X4 pins 3 / 4.', 30, 270)
    return sh


def outputs_sheet():
    sh = Sheet('Outputs', 'outputs.kicad_sch', '8 isolated outputs 24 V DC / 0.5 A (PNP)')
    opto_pins = {1: ('1', '2', '16', '15'), 2: ('3', '4', '14', '13'),
                 3: ('5', '6', '12', '11'), 4: ('7', '8', '10', '9')}
    x0 = 40
    for j in range(8):
        y = 30 + j * 17.78
        r(sh, 'R%d' % (300 + j), '1k', x0, y, 'QD%d' % j, '=oa%d' % j, horiz=True)
        # reversed units: X3 on the side counts upwards, the opto pins downwards
        u, unit = 'U%d' % (14 + j // 4), 4 - j % 4
        a, k_, cc, e = opto_pins[unit]
        sh.part(u, 'Isolator:TLP291-4', 'TLP291-4', FP['OPTO'], x0 + 12.7, y + 2.54,
                unit=unit, nets={a: '=oa%d' % j, k_: 'GND', cc: '+5VP',
                                 e: 'QIN%d' % j})
        r(sh, 'R%d' % (310 + j), '10k', x0 + 30.48, y + 5.08, 'QIN%d' % j, 'GNDPWR')
    n = {'1': '+24V', '37': '+24V', '19': 'GNDPWR', '20': 'STATUS'}
    for k in range(8):
        n[str(6 + k)] = 'QIN%d' % k
        n[str(36 - 2 * k)] = 'Q0.%d' % k
        n[str(35 - 2 * k)] = 'Q0.%d' % k
    sh.part('U16', L + 'VN808CM-E', 'VN808CM-E', FP['HSOP36'], 150, 80, nets=n,
            turn=False)
    c(sh, 'C30', '100n/50V', 120, 50, '+24V', 'GNDPWR', fp=FP['C0805'])
    tn = {str(k + 1): 'Q0.%d' % k for k in range(8)}
    sh.part('X3', 'Connector_Generic:Conn_01x08', 'PTSM 0,5/8 (%QX0.0-7)',
            FP['T8'], 300, 80, nets=tn, turn=False)
    # output LEDs
    for k in range(8):
        x = 185 + k * 12.7
        led(sh, 'D%d' % (400 + k), 'yellow', x, 140, 'Q0.%d' % k, '=ol%d' % k,
            vertical=True)
        r(sh, 'R%d' % (320 + k), '10k', x, 147.62, '=ol%d' % k, 'GNDPWR')
    # STATUS: over-temperature of any channel -> red LED
    r(sh, 'R330', '1k', 120, 120, 'STATUS', '=st', horiz=True)
    led(sh, 'D410', 'red FAULT', 130.16, 120, '=st', 'GNDPWR', rev=True)

    # --- field supply
    sh.part('X4', 'Connector_Generic:Conn_01x04', 'PTSM 0,5/4 (24 V)',
            FP['T4'], 30, 210, mirror='y', turn=False,
            nets={'1': '+24V_IN', '2': 'GNDPWR', '3': '+24V', '4': 'GNDPWR'})
    sh.part('F1', 'Device:Fuse_Small', '5A slow 1206', FP['FUSE'], 60, 205,
            nets={'1': '+24V_IN', '2': '+24V'})
    diode(sh, 'D1', 'Device:D_Zener_Small', 'SMAJ30A', FP['SMA'], 80, 215,
          '+24V', 'GNDPWR', vertical=True)
    c(sh, 'C31', '10u/50V', 92, 215, '+24V', 'GNDPWR', fp=FP['C1210'])
    c(sh, 'C34', '10u/50V', 103, 215, '+24V', 'GNDPWR', fp=FP['C1210'])
    c(sh, 'C32', '100n/50V', 114, 215, '+24V', 'GNDPWR', fp=FP['C0805'])
    r(sh, 'R340', '10k', 131, 210, '+24V', '=pl')
    led(sh, 'D411', 'green 24V', 131, 217.62, '=pl', 'GNDPWR', vertical=True)
    r(sh, 'R341', '1k5 1206', 152.4, 205, '+24V', '=z1', horiz=True, fp=FP['R1206'])
    r(sh, 'R342', '1k5 1206', 165.1, 205, '=z1', '+5VP', horiz=True, fp=FP['R1206'])
    diode(sh, 'D2', 'Device:D_Zener_Small', 'BZT52C5V1', FP['SOD123'], 182, 215,
          '+5VP', 'GNDPWR', vertical=True)
    c(sh, 'C33', '1u/10V', 199, 215, '+5VP', 'GNDPWR', fp=FP['C0805'])
    for k, net in enumerate(('+24V', '+5VP', 'GNDPWR')):   # test points
        sh.part('TP%d' % (k + 3), 'Connector:TestPoint', 'TP ' + net,
                'TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm', 250 + k * 12, 190,
                nets={'1': net}, bom=False)
    flag(sh, '#FLG04', 70, 190, '+24V')
    flag(sh, '#FLG05', 215, 205, '+5VP')
    flag(sh, '#FLG06', 230, 215, 'GNDPWR')
    sh.text('X4: 1 = +24 V in, 2 = 0 V in, 3 = +24 V out for the sensors (fused),\n'
            '4 = 0 V (sensors / load return).\n'
            'Field supply 24 V DC: F1 + SMAJ30A (surge; reverse polarity blows F1).\n'
            '+5VP (field 5 V for the VN808 inputs, max 5.5 V): 2x 1k5 + 5V1 zener,\n'
            '~6 mA, load 8 x 0.5 mA. GNDPWR (field 0 V) is not connected to GND.',
            30, 235)
    sh.text('Output: PC bit = 1 -> U9 drives the opto LED (1k, ~4 mA) -> opto pulls\n'
            'VN808 IN to +5VP -> OUT = +24 V (high-side, PNP). Short-circuit current\n'
            'limit 1.7 A, thermal shutdown, inductive clamp VCC-52 V, STATUS = FAULT.\n'
            'Terminals: X3 = %QX0.0-0.7 (PTSM 0,5); the loads return to 0 V (X4).',
            200, 235)
    return sh


def main():
    zx_symbol()
    vn808_symbol()
    plcc_8255_symbol()
    kisch.BODY.update({'Interface:8255': 41, L + 'VN808CM-E': 26,
                       L + 'ZX_Bus_128': 38, '74xx:74HCT688': 31,
                       '74xx:74HCT541': 21, '74xx:74HCT238': 16,
                       'Isolator:TLP291-4': 5.08, '74xx:74HC14': 5.08,
                       '74xx:74HCT74': 8.89,
                       'Regulator_Linear:AMS1117-5.0': 5.08,
                       'Connector_Generic:Conn_01x10': 15.24,
                       'Connector_Generic:Conn_01x04': 7.62})
    sheets = [bus_sheet(), inputs_sheet(), outputs_sheet()]
    intended = build(sheets, 'ZX-PLC-IO24: isolated 24 V I/O for ZX-PLC', HERE)
    lib = [S('kicad_symbol_lib'), [S('version'), S('20241209')],
           [S('generator'), 'zx-io24-gen'], [S('generator_version'), '10.0']]
    for name in sorted(LIBS.custom):
        s = LIBS.get(L + name)
        s[1] = name
        lib.append(s)
    open(os.path.join(HERE, 'lib', 'zx-io24.kicad_sym'), 'w').write(dump(lib) + '\n')
    json.dump({k: sorted(v) for k, v in sorted(intended.items())},
              open(os.path.join(HERE, 'nets.json'), 'w'), indent=1)
    print('parts:', sum(len(s.parts) for s in sheets), 'nets:', len(intended))


if __name__ == '__main__':
    main()
