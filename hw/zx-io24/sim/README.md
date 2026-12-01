# ZX-PLC-IO24 simulations (ngspice)

`sim_io.py` simulates one input and one output channel with the ngspice shared library of the
flatpak KiCad (`ngspice.py` is a small ctypes wrapper), `plots.py` draws `input_curves.png`:

    flatpak run --command=python3 org.kicad.kicad sim_io.py .
    python3 plots.py .

Models and tolerances (uniform, 2000 Monte Carlo runs, plus two worst-case corners):

| Part | Model | Tolerance |
|---|---|---|
| input resistor | 2k2 (and the old 3k3 for comparison) | 1 % |
| green LED | VF 2.0 V at 5 mA, N 2.2 | VF 1.85-2.3 V |
| BZT52C6V2 | BV, IBV 5 mA, rz ~10 Ω | VZ 5.8-6.6 V |
| TLP291-4 LED | VF 1.15 V at 10 mA, N 1.6 | VF 1.0-1.3 V |
| TLP291-4 transistor | IC = CTR · IF, saturating at ~0.2 V | CTR 50-600 %, × 0.7 at low IF |
| 10k pull-up | | 5 % |
| 74HCT14 (VCC 4.5 V) | thresholds | VT+ 1.2-1.9 V, VT- 0.5-1.2 V |
| 74HCT541 output | VOH | 3.84-4.5 V |
| BZT52C5V1 (+5VP) | | VZ 4.8-5.4 V |

Results (`results.json`):

* Input with 2k2: ON at 8.0-13.0 V, OFF above 8.0 V, 2.24-2.97 mA at 15 V, ≤ 9.7 mA at 30 V:
  inside IEC 61131-2 type 1. The first design (3k3) switched correctly but drew only
  1.51-2.00 mA at 15 V (type 1 asks for 2 mA), so the input resistor was changed (first to 2k4,
  then to 2k2, 1 %, 0.66 W, which LCSC stocks). Resistor power: 0.21 W at +30 V, 0.39 W at
  -30 V (reverse polarity). The green LED model (VF 1.85-2.3 V at 5 mA) needs a low-VF LED
  (yellow-green 570 nm).
* Output: the VN808 input gets 4.63-5.39 V with the worst cases, supply 18-30 V and all 8
  outputs on (VIH 2.25 V, absolute maximum 5.5 V).

Not simulated: the switching times. With the 10 nF filter the input reacts within ~0.1 ms; the
VN808 needs 50 µs (typ) to switch on, so the ~10 µs pulses that the UR-4 detection of ZX-PLC
writes to port C are mostly swallowed, but this was not proven.
