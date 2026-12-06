# ZX-PLC-IO24: verification before manufacturing

The checks that were run on the final board (6 Dec 2026: the routing of 1 Dec with the terminals
moved 1.6 mm over the rear edge and their tracks routed again, Freerouting 2.6.0). All of them can be repeated; the commands
are listed under each one. `K` = `flatpak run --command=python3 org.kicad.kicad`,
`CLI` = `flatpak run --command=kicad-cli org.kicad.kicad`.

## Results

| Check | Tool | Result |
|---|---|---|
| Schematic ERC | `CLI sch erc zx-io24.kicad_sch` | 0 errors |
| Netlist against the intended nets + ~38 spot checks (bus pins, 82C55A PLCC pins, terminals) | `python3 check.py NETLIST` | 0 errors (232 nets) |
| Logic simulation of the netlist: decoder, buffer, 82C55A, output enable flip-flop, optos, VN808 (48 tests, mutation-tested) | `python3 check_logic.py NETLIST` | all pass |
| DRC + schematic parity | `CLI pcb drc --schematic-parity --refill-zones` | 0 unconnected, 0 footprint errors; warnings: 8 terminal silkscreen lines clipped by the board edge (cosmetic), 4 terminal footprints differ from the library (the offset rear pads, on purpose) |
| JLCPCB rules + IPC-2221 current | `K check_fab.py` | all pass (via ring 0.15, hole-to-hole ≥ 0.5 mm, copper to edge ≥ 0.35 mm, 4 A feed 2.5 mm = 4.65 A at 10 K, outputs ≥ 0.38 mm = 1.19 A) |
| Isolation | `K check_iso.py` | no net crosses, ≥ 4 mm everywhere |
| Input channel (ngspice, Monte Carlo 2000 runs, corners) | `K sim/sim_io.py` | ON 8.2–12.1 V, OFF 8.2–11.5 V, 2.3–3.0 mA at 15 V; IEC 61131-2 type 1 met |
| Output channel (ngspice, worst cases 18 / 24 / 30 V) | `K sim/sim_io.py` | VN808 input 4.6–5.4 V (VIH 2.25 V, max 5.5 V) |
| Bus timing against the 82C55A data sheet (tRD, tDW, tWW, tRV, tWD, tWA) | by hand, README "Bus side" | OK; tWA low risk (the same as UR-4) |
| Footprints against the data sheets, 1:1 print | `print1to1.py` → `zx-io24_1to1.pdf` | to be checked with the real parts |

## Remaining risks (cannot be checked on paper)

1. **J1, the bus socket**: the straddle footprint is drawn from the general 0.1" card-edge socket
   dimensions; measure the real socket on the 1:1 print and on the computer before ordering.
2. **PLCC-44 socket and PTSM terminals**: check them on the 1:1 print.
3. **Autorouted tracks**: the bus tracks take detours (longer, not wrong); signal integrity at
   3.5 MHz is not a concern.
4. **82C55A availability**: LCSC had 10 pieces; XINLUDA XP8255 is the alternative.
5. **Port 0x1F**: collides with a Kempston joystick (the same as UR-4).
6. **ur_toggle in ZX-PLC** writes 0x55 / 0xAA to port C for its detection: with 24 V connected the
   outputs pulse for ~10 µs. Fix in the software (detect with the control word 0x93).

## First power-up

See README "Assembly and test": first without the 82C55A and without the computer, with the
test points TP1 +5V / TP2 GND (logic) and TP3 +24V / TP4 +5VP / TP5 GNDPWR (field).
