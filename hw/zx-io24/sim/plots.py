#!/usr/bin/env python3
"""Plot curves.csv of sim_io.py (system Python with matplotlib)."""
import csv
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

d = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(d, 'curves.csv'))))
v = [float(r['vin']) for r in rows]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
for key, lab in (('2k2', '2k2 (used)'), ('3k3', '3k3 (first design)')):
    a1.plot(v, [float(r['iin_' + key]) * 1e3 for r in rows], label=lab)
    a2.plot(v, [float(r['vk_' + key]) for r in rows], label=lab)
a1.fill_between([15, 30], 2, 15, color='g', alpha=0.12,
                label='type 1 ON region (15-30 V, 2-15 mA)')
a1.fill_between([-3, 5], -14, 15, color='grey', alpha=0.10,
                label='type 1 OFF (U <= 5 V)')
a1.set_ylabel('input current (mA)')
a1.set_ylim(-14, 12)
a1.legend(loc='upper left', fontsize=8)
a1.grid(alpha=0.3)
a2.axhline(0.87, color='k', ls=':', lw=0.8, label='74HCT14 VT- typ')
a2.axhline(1.58, color='k', ls='--', lw=0.8, label='74HCT14 VT+ typ')
a2.set_ylabel('74HCT14 input (V)')
a2.set_xlabel('input voltage (V)')
a2.legend(loc='upper right', fontsize=8)
a2.grid(alpha=0.3)
fig.suptitle('ZX-PLC-IO24 input channel (ngspice, nominal parts)')
fig.tight_layout()
fig.savefig(os.path.join(d, 'input_curves.png'), dpi=110)
print('input_curves.png')
