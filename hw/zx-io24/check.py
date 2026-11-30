#!/usr/bin/env python3
"""Compare the netlist KiCad exports with nets.json (written by gen_sch.py).

Usage: check.py NETLIST.net
Every intended net must be exactly one KiCad net with the same pins (internal
'=' nets may get a KiCad name of their own). Also checks the isolation: no net
may hold a pin of both the logic side (GND) and the field side (GNDPWR).
"""
import json
import os
import sys

from sexpr import find, findall, parse

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    t = parse(open(sys.argv[1]).read())
    got = {}
    for n in findall(find(t, 'nets'), 'net'):
        name = find(n, 'name')[1]
        got[name] = sorted((find(x, 'ref')[1], find(x, 'pin')[1])
                           for x in findall(n, 'node'))
    want = json.load(open(os.path.join(HERE, 'nets.json')))
    by_pins = {tuple(map(tuple, v)): k for k, v in got.items()}
    errors = 0
    for net, pins in want.items():
        pins = tuple(sorted(tuple(p) for p in pins if not p[0].startswith('#')))
        if pins in by_pins:
            continue
        errors += 1
        print('MISMATCH', net)
        for k, v in got.items():
            common = set(map(tuple, v)) & set(pins)
            if common:
                print('   kicad net %s has %d of %d pins, %d total'
                      % (k, len(common), len(pins), len(v)))
    pin_net = {}
    for k, v in got.items():
        for p in v:
            pin_net[tuple(p)] = k
    # independent spot checks: pairs of pins that must share a net
    same = [
        (('J1', 'U17'), ('U5', '15')),   # /IORQ -> 688 P6
        (('J1', 'U24'), ('U5', '17')),   # /M1 -> 688 P7
        (('J1', 'L9'), ('U5', '2')),     # A0 -> 688 P0
        (('J1', 'L24'), ('U5', '11')),   # A4 -> 688 P4
        (('J1', 'L21'), ('U5', '13')),   # A7 -> 688 P5
        (('J1', 'L23'), ('U6', '10')),    # A5 -> 8255 A0
        (('J1', 'L22'), ('U6', '9')),    # A6 -> 8255 A1
        (('J1', 'U6'), ('U17', '2')),    # D0 -> buffer A0
        (('U17', '18'), ('U6', '38')),   # buffer B0 -> 8255 D0
        (('J1', 'U3'), ('U17', '9')),    # D7 -> buffer A7
        (('U17', '11'), ('U6', '30')),   # buffer B7 -> 8255 D7
        (('U17', '19'), ('U6', '7')),    # buffer enable = /CS
        (('U17', '1'), ('J1', 'U18')),   # buffer direction = /RD
        (('J1', 'U18'), ('U6', '6')),    # /RD
        (('J1', 'U19'), ('U6', '40')),   # /WR
        (('U5', '19'), ('U6', '7')),     # /CS
        (('J1', 'L20'), ('U2', '1')),    # /RESET -> Schmitt
        (('U2', '2'), ('U6', '39')),     # RESET -> 8255
        (('J1', 'L4'), ('F2', '1')),     # +9V -> PTC
        (('F2', '2'), ('U1', '3')),      # PTC -> regulator
        (('J1', 'L6'), ('U6', '8')),     # GND
        (('J1', 'L3'), ('F3', '1')),     # bus +5V -> PTC
        (('F3', '2'), ('JP1', '3')),     # PTC -> jumper
        (('U6', '29'), ('JP1', '2')),    # VCC from jumper
        (('U6', '5'), ('U2', '6')),      # PA0 <- gate 3 (input 0)
        (('U6', '20'), ('U3', '10')),    # PB0 <- input 8 (U3 gate 5)
        (('U6', '16'), ('U9', '2')),     # PC0 -> 541 A0
        (('U6', '11'), ('U9', '9')),     # PC7 -> 541 A7
        (('U9', '18'), ('R300', '1')),   # Y0 -> output 0
        (('X1', '1'), ('R100', '1')),    # %IX0.0 terminal
        (('X2', '8'), ('R115', '1')),    # %IX1.7 terminal
        (('X4', '1'), ('F1', '1')),      # 24 V in -> fuse
        (('X4', '3'), ('U16', '1')),     # sensor supply = fused +24 V
        (('X3', '1'), ('U16', '36')),    # %QX0.0 = OUT1
        (('X3', '8'), ('U16', '21')),    # %QX0.7 = OUT8
        (('U14', '9'), ('U16', '6')),    # opto 0 (unit 4) emitter -> IN1
        (('U15', '15'), ('U16', '13')),  # opto 7 (unit 1) emitter -> IN8
    ]
    for a, b in same:
        if pin_net.get(a) is None or pin_net.get(a) != pin_net.get(b):
            errors += 1
            print('NOT CONNECTED', a, b, pin_net.get(a), pin_net.get(b))
    # isolation: logic GND vs field GNDPWR must be different nets
    if pin_net.get(('U6', '8')) == pin_net.get(('U16', '19')):
        errors += 1
        print('ISOLATION: GND and GNDPWR are one net')
    print('nets: kicad %d, intended %d, errors %d' % (len(got), len(want), errors))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
