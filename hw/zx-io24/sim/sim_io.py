#!/usr/bin/env python3
"""ZX-PLC-IO24: ngspice simulation of one input channel and one output channel.

Run with the KiCad Python (libngspice):
    flatpak run --command=python3 org.kicad.kicad sim_io.py [OUTDIR]
Writes results.json (+ curves.csv for plots.py) and prints a summary.

Input channel (inputs.kicad_sch):
    IN -> R (2k2) -> node a -> LED green -> zener 6V2 -> opto LED -> 0V
    a -> 1N4148W -> 0V (reverse polarity)
    logic: opto transistor pulls the 10k pull-up (10 nF) low, 74HCT14
Output channel (outputs.kicad_sch):
    74HCT541 high -> 1k -> opto LED; opto transistor from +5VP to the
    VN808 input with 10k pull-down; +5VP = 24 V -> 2x 1k5 -> 5V1 zener.

The tolerances are taken from the data sheets (uniform distributions,
Monte Carlo) and listed in TOL; the opto CTR is the 50-600 % of the
TLP291-4 at IF = 5 mA, derated to 70 % at low currents (worst case).
"""
import json
import os
import random
import sys

import ngspice

VT = 0.025852

# ---------------------------------------------------------------- models
# green LED: VF 2.0 V at 5 mA (1.85..2.3 V), N 2.2
# opto LED (TLP291-4): VF 1.0..1.3 V at 10 mA, typ 1.15 V, N 1.6
# zener BZT52C6V2: VZ 5.8..6.6 V at 5 mA, rz 10 ohm
# 1N4148W: standard SPICE model


def is_for(vf, i, n, rs):
    import math
    return i / math.exp((vf - i * rs) / (n * VT))


def models(p):
    return '''
.model DLED D(IS={led_is} N=2.2 RS=5)
.model DOPT D(IS={opt_is} N=1.6 RS=2 BV=5)
.model DZ D(IS=1e-14 N=1 RS=1 BV={vz} IBV=5m NBV=2)
.model D4148 D(IS=2.52n N=1.752 RS=0.568 BV=100 IBV=100u)
'''.format(led_is=is_for(p['led_vf'], 5e-3, 2.2, 5),
           opt_is=is_for(p['opt_vf'], 10e-3, 1.6, 2), vz=p['vz'])


def input_netlist(p, r_in):
    return '''* ZX-PLC-IO24 input channel
Vin in 0 DC 0
Rin in a {r}
Drev 0 a D4148
Dled a b DLED
Dz c b DZ
Vs c d 0
Dopt d 0 DOPT
Vcc vcc 0 5
Rpu vcc k {rpu}
Cf k 0 10n
Bopt k 0 I = {ctr} * max(i(Vs), 0) * tanh(max(v(k), 0) / 0.15)
{models}
.dc Vin -30 30 0.05
'''.format(r=r_in * p['r_tol'], rpu=10e3 * p['rpu_tol'], ctr=p['ctr'],
           models=models(p))


def output_netlist(p, vsup):
    # one channel in detail; the other 7 channels load +5VP the same way
    return '''* ZX-PLC-IO24 output channel
Vsup s 0 DC {vsup}
R1 s z 1.5k
R2 z vp 1.5k
Dz 0 vp DZ5
Voh oh 0 DC {voh}
Rq oh q 1k
Vs q d 0
Dopt d 0 DOPT
Bce vp e I = {ctr} * max(i(Vs), 0) * tanh(max(v(vp) - v(e), 0) / 0.15)
Rpd e 0 10k
Rin e 0 1Meg
Bload vp 0 I = 7 * (v(vp) - 0.15) / 10k
.model DZ5 D(IS=1e-14 N=1 RS=1 BV={vz5} IBV=5m NBV=2)
{models}
.op
'''.format(vsup=vsup, voh=p['voh'], ctr=p['ctr_out'], vz5=p['vz5'],
           models=models(p))


TOL = {
    'r_tol': (0.99, 1.01),        # 1 % resistors (3k3 / 2k2)
    'rpu_tol': (0.95, 1.05),      # 10k pull-up 5 %
    'led_vf': (1.85, 2.3),        # green LED VF at 5 mA
    'opt_vf': (1.0, 1.3),         # TLP291-4 LED VF at 10 mA
    'vz': (5.8, 6.6),             # BZT52C6V2
    'vz5': (4.8, 5.4),            # BZT52C5V1
    'ctr': (0.5 * 0.7, 6.0),      # TLP291-4 CTR, derated at low IF
    'ctr_out': (0.5 * 0.8, 6.0),
    'voh': (3.84, 4.5),           # 74HCT541 VOH at 4 mA, VCC 4.5..5 V
    'vtp': (1.2, 1.9),            # 74HCT14 VT+ at VCC 4.5 V
    'vtm': (0.5, 1.2),            # 74HCT14 VT-
}


def nominal():
    return {'r_tol': 1, 'rpu_tol': 1, 'led_vf': 2.0, 'opt_vf': 1.15, 'vz': 6.2,
            'vz5': 5.1, 'ctr': 1.0, 'ctr_out': 1.0, 'voh': 4.3, 'vtp': 1.58,
            'vtm': 0.87}


def draw(rng):
    return {k: rng.uniform(*v) for k, v in TOL.items()}


def corners():
    """The two worst cases of the input threshold."""
    hi = dict(nominal(), r_tol=1.01, led_vf=2.3, opt_vf=1.3, vz=6.6,
              ctr=TOL['ctr'][0], rpu_tol=0.95, vtm=0.5, vtp=1.2)  # late ON
    lo = dict(nominal(), r_tol=0.99, led_vf=1.85, opt_vf=1.0, vz=5.8,
              ctr=TOL['ctr'][1], rpu_tol=1.05, vtm=1.2, vtp=1.9)  # early ON
    return hi, lo


def cross(xs, ys, level, falling):
    """First x where y crosses level (falling or rising)."""
    for i in range(1, len(xs)):
        a, b = ys[i - 1], ys[i]
        if (falling and a > level >= b) or (not falling and a < level <= b):
            return xs[i - 1] + (xs[i] - xs[i - 1]) * (a - level) / (a - b)
    return None


def input_case(p, r_in):
    d = ngspice.run(input_netlist(p, r_in), ['v-sweep', 'v(k)', 'i(vin)', 'i(vs)'])
    x, vk = d['v-sweep'], d['v(k)']
    iin = [-i for i in d['i(vin)']]
    # ON: the HCT14 output goes high when v(k) falls below VT- (rising input);
    # OFF: it goes low when v(k) rises above VT+ (falling input)
    von = cross(x, vk, p['vtm'], True)
    voff = None
    for i in range(len(x) - 1, 0, -1):          # sweep down from +30 V
        if vk[i] < p['vtp'] <= vk[i - 1]:
            voff = x[i - 1] + (x[i] - x[i - 1]) * (vk[i - 1] - p['vtp']) / (vk[i - 1] - vk[i])
            break

    def at(v):
        j = min(range(len(x)), key=lambda k: abs(x[k] - v))
        return iin[j]
    pr_pos = at(30) ** 2 * r_in * p['r_tol']
    pr_neg = at(-30) ** 2 * r_in * p['r_tol']
    return {'von': von, 'voff': voff, 'i5': at(5), 'i15': at(15), 'i24': at(24),
            'i30': at(30), 'p_r30': pr_pos, 'p_r_minus30': pr_neg,
            'curve': (x, iin, vk, d['i(vs)'])}


def output_case(p, vsup):
    d = ngspice.run(output_netlist(p, vsup), ['v(e)', 'v(vp)', 'i(vs)'])
    return {'vin_vn808': d['v(e)'][0], 'v5p': d['v(vp)'][0], 'if': d['i(vs)'][0]}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    rng = random.Random(1)
    res = {}
    curves = {}
    for r_in in (3300, 2200):
        key = 'R%d' % r_in
        nom = input_case(nominal(), r_in)
        curves[key] = nom.pop('curve')
        hi, lo = corners()
        c_hi = input_case(hi, r_in)
        c_lo = input_case(lo, r_in)
        c_hi.pop('curve')
        c_lo.pop('curve')
        mc = []
        for _ in range(2000):
            c = input_case(draw(rng), r_in)
            c.pop('curve')
            mc.append(c)

        def span(k):
            v = [m[k] for m in mc if m[k] is not None]
            return min(v), max(v)
        res[key] = {'nominal': nom, 'corner_late_on': c_hi, 'corner_early_on': c_lo,
                    'mc_n': len(mc), 'mc_none_on': sum(m['von'] is None for m in mc),
                    'mc': {k: span(k) for k in ('von', 'voff', 'i5', 'i15', 'i24',
                                                'i30', 'p_r30', 'p_r_minus30')}}
    outres = {}
    for vsup in (18.0, 24.0, 30.0):
        worst_lo = dict(nominal(), ctr_out=TOL['ctr_out'][0], voh=3.84,
                        opt_vf=1.3, vz5=4.8)
        worst_hi = dict(nominal(), ctr_out=TOL['ctr_out'][1], voh=4.5,
                        opt_vf=1.0, vz5=5.4)
        outres['%gV' % vsup] = {'nominal': output_case(nominal(), vsup),
                                'worst_low': output_case(worst_lo, vsup),
                                'worst_high': output_case(worst_hi, vsup)}
    res['output'] = outres
    json.dump(res, open(os.path.join(out, 'results.json'), 'w'), indent=1)
    with open(os.path.join(out, 'curves.csv'), 'w') as f:
        f.write('vin,iin_3k3,vk_3k3,iled_3k3,iin_2k2,vk_2k2,iled_2k2\n')
        a, b = curves['R3300'], curves['R2200']
        for i in range(len(a[0])):
            f.write('%g,%g,%g,%g,%g,%g,%g\n' % (a[0][i], a[1][i], a[2][i], a[3][i],
                                                b[1][i], b[2][i], b[3][i]))
    for key in ('R3300', 'R2200'):
        r = res[key]
        print('== input, R =', key[1:], 'ohm')
        n = r['nominal']
        print('  nominal: ON at %.1f V, OFF at %.1f V; I(15V) %.2f mA, I(24V) %.2f mA, '
              'I(30V) %.2f mA' % (n['von'], n['voff'], n['i15'] * 1e3, n['i24'] * 1e3,
                                  n['i30'] * 1e3))
        for c in ('corner_late_on', 'corner_early_on'):
            k = r[c]
            print('  %s: ON at %s V, OFF at %s V, I(15V) %.2f mA' % (
                c, None if k['von'] is None else round(k['von'], 2),
                None if k['voff'] is None else round(k['voff'], 2), k['i15'] * 1e3))
        m = r['mc']
        print('  Monte Carlo %d: ON %.1f..%.1f V, OFF %.1f..%.1f V, I(15V) %.2f..%.2f mA, '
              'I(30V) %.2f..%.2f mA, P(R) +30V %.0f mW, -30V %.0f mW, never ON: %d' % (
                  r['mc_n'], m['von'][0], m['von'][1], m['voff'][0], m['voff'][1],
                  m['i15'][0] * 1e3, m['i15'][1] * 1e3, m['i30'][0] * 1e3,
                  m['i30'][1] * 1e3, m['p_r30'][1] * 1e3, m['p_r_minus30'][1] * 1e3,
                  r['mc_none_on']))
    print('== output (VN808 IN: VIH 2.25 V, max 5.5 V)')
    for k, v in outres.items():
        print('  %s: ' % k + ', '.join('%s IN %.2f V, +5VP %.2f V, IF %.2f mA' % (
            c, x['vin_vn808'], x['v5p'], x['if'] * 1e3) for c, x in v.items()))


if __name__ == '__main__':
    main()
