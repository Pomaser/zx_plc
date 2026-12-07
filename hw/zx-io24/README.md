# ZX-PLC-IO24: isolated 24 V I/O interface for ZX-PLC

A board for the expansion bus of the ZX Spectrum 128 (48K, +2 too; +2A / +3 with a jumper) that
connects ZX-PLC to industrial 24 V DC signals:

* **16 inputs** 24 V DC, IEC 61131-2 type 1 (PNP sensors, current sinking), `%IX0.0`-`%IX1.7`
* **8 outputs** 24 V DC / 0.5 A, high-side (PNP, current sourcing), short-circuit and
  over-temperature protected, `%QX0.0`-`%QX0.7`
* galvanic isolation of every signal by optocouplers (TLP291-4, 2500 Vrms); the ZX ground and
  the field 0 V are not connected anywhere
* push-in terminals Phoenix Contact PTSM 0,5 (pitch 2.5 mm, 0.14-0.5 mm², wire entry parallel to
  the board, 5 mm high)
* board 90 × 120 mm
* an LED on every input and output, a 24 V LED and a FAULT LED
* the board lies flat in the plane of the computer's board (like the UR-4 style interfaces):
  the bus socket on the front edge, all terminals (16 inputs, 24 V supply, 8 outputs) on the
  rear edge; the parts of every channel are in line with its terminal pin
* protects the computer's bus: a data bus buffer that drives only while our port is read,
  resettable fuses in the supply feeds, full address decoding
* a RESET button (resets the computer and the interface, as on the UR-4)
* the logic is powered by the computer, the field side by the external 24 V supply

It has the **register map of the TESLA UR-4** (82C55A, see [docs/ur-4](../../docs/ur-4/)), so
ZX-PLC drives it without changes: **Setup > UR-4 I/O**.

| Port | Address | Function |
|---|---|---|
| PA | 0x1F (31) | `%IX0.0`-`%IX0.7`, input, 24 V = 1 |
| PB | 0x3F (63) | `%IX1.0`-`%IX1.7`, input, 24 V = 1 |
| PC | 0x5F (95) | `%QX0.0`-`%QX0.7`, output, 1 = 24 V on the terminal |
| CWR | 0x7F (127) | control word; ZX-PLC writes 0x92 (146): PA, PB in, PC out |

The decoder selects the ports when A7 = 0, A0..A4 = 1, /IORQ = 0 and /M1 = 1 (the A5 / A6 lines
pick the register). Like the UR-4 it shares port 0x1F with a Kempston joystick interface: do not
use both.

## Files

| File | |
|---|---|
| `zx-io24.kicad_pro`, `zx-io24.kicad_sch` | the KiCad 10 project; root sheet + `bus`, `inputs`, `outputs` |
| `zx-io24.pdf` | the schematic as PDF |
| `bom.csv` | parts list (grouped) |
| `zx-io24.kicad_pcb` | the board: placed by `gen_pcb.py`, routed by Freerouting (`route.py`), copper pours |
| `lib/zx-io24.kicad_sym`, `lib/zx-io24.pretty/` | VN808CM-E, 82C55A in PLCC-44, ZX bus connector and its footprint |
| `gen_sch.py` | **the source of the schematic**: every part and net (uses `kisch.py`, `sexpr.py`) |
| `gen_fp.py` | the footprints of `lib/zx-io24.pretty` |
| `gen_pcb.py` | places the board from the netlist (KiCad's Python) |
| `route.py` | DSN export for Freerouting, SES import + copper pours |
| `zx-io24_1to1.pdf`, `print1to1.py` | 1:1 print (top, mirrored bottom, 100 mm rulers) for checking the real parts on paper |
| `3d/` | 3D: `zx-io24_mech.step` (board + parts, for the enclosure / mechanics), renders `iso_*.png`, `top.png`, `bottom.png`, `side_*.png` (`side_io_rear` = the terminal edge) |
| `gen_3d.py` | simple VRML + STEP models of the parts the KiCad library lacks (PTSM terminals, PLCC socket with the 82C55A, the bus socket) |
| `fab_jlcpcb.py`, `fab/jlcpcb/` | JLCPCB files: Gerbers + drill (zip), BOM and CPL (pick-and-place) in the JLCPCB format |
| `silk.py` | silkscreen: references next to their parts or on F.Fab, terminal channel numbers, legend (no text on pads) |
| `check.py` | compares the exported netlist with `nets.json` (the intended nets) plus spot checks |
| `check_logic.py` | logic simulation of the netlist (decoder, buffers, 82C55A, output enable, optos, VN808) |
| `check_iso.py` | isolation review of the routed board (nets, logic / field copper distance) |
| `check_fab.py` | JLCPCB design rules and IPC-2221 track currents on the routed board |
| `case/` | the enclosure: `gen_case.py` (FreeCAD), `board_data.py`, STEP, STL, FCStd |
| `VERIFICATION.md` | every check run before manufacturing, its result and the remaining risks |
| `build.sh` | gen_fp + gen_sch, ERC, netlist check, PDF and BOM |

The schematic is generated: change `gen_sch.py` and run `./build.sh` (needs `kicad-cli`; the
flatpak KiCad is used when no `kicad-cli` is on the PATH). Edits made in Eeschema are lost at the
next generation. ERC must stay at 0 errors and `check.py` at 0 errors.

`gen_pcb.py` overwrites `zx-io24.kicad_pcb` (with the routing), so run it only to start the board
again (`flatpak run --command=python3 org.kicad.kicad gen_pcb.py NETLIST.net`). After schematic
changes on a routed board use *Update PCB from Schematic* in Pcbnew; the footprints are linked to
their symbols.

Routing (net classes in `zx-io24.kicad_pro`: Default 0.25 mm, Supply 0.5 mm for +5V / GND / +9V,
Field 0.4 mm for +24V / GNDPWR / the outputs, Power24 1.5 mm for the 24 V feed X4.1 - F1,
clearance 0.2-0.3 mm, vias 0.6 / 0.3 and 0.8 / 0.4):

    flatpak run --command=python3 org.kicad.kicad route.py export .scratch/io24/zx-io24.dsn
    java -jar freerouting-2.6.0.jar -de .scratch/io24/zx-io24.dsn -do .scratch/io24/zx-io24.ses -mp 100
    flatpak run --command=python3 org.kicad.kicad route.py import .scratch/io24/zx-io24.ses

After the import run `flatpak run --command=python3 org.kicad.kicad silk.py` (the silkscreen).
The import adds the pours: GND on both layers of the logic part, GNDPWR on the bottom of the field
part, +24V on the top around U16 / F1 / X4 (the 4 A path, solid pad connections) and a +24V island
on the bottom under U16 (the heat of its tab through the thermal vias). F1 and D1 sit right next
to X4, so the 4 A feed is a short track (widened to 2.5 mm by `route.py import`). Freerouting 2.6.0 routed every net
without violations; the DRC then reports only silkscreen overlaps (cosmetic). A few tracks at the
optocoupler pads are necked to 0.15 mm (the minimum in the rules, fine for common PCB makers).
`route.py import` also removes the track ends the router leaves dangling (a dropped via: the end
is cut back to its T junction or removed).

Moving a few parts on the routed board without routing it all again:

    flatpak run --command=python3 org.kicad.kicad route.py replace X1 X2 X3 X4
    (then export / Freerouting / import / silk.py as above)

`replace` puts the parts on their places from `gen_pcb.py` and rips up only their tracks (from each
pad to the first via, pad or branch) and the pours; Freerouting keeps the other ~2000 wires of the
DSN and routes the missing connections in seconds.

### 3D model

    python3 gen_3d.py                                    # lib/zx-io24.3dshapes/*.wrl + *.step
    kicad-cli pcb export step --subst-models -o 3d/zx-io24_mech.step zx-io24.kicad_pcb
    kicad-cli pcb export step --subst-models --include-tracks --include-pads --include-zones \
        --include-silkscreen --include-soldermask -o 3d/zx-io24.step zx-io24.kicad_pcb   # ~50 MB, not in git
    kicad-cli pcb render --rotate=-55,0,-35 --perspective --quality high --floor -o 3d/iso_front.png zx-io24.kicad_pcb

The terminals use the **Phoenix Contact STEP models** (not in git: download the CAD data of
1770940 and 1770908 from phoenixcontact.com and save them as
`lib/zx-io24.3dshapes/Phoenix_1770940_PTSM_0,5_8-2,5-H_THR.step` and
`Phoenix_1770908_PTSM_0,5_4-2,5-H_THR.step`; `gen_pcb.py --models` assigns them with the offset
onto pad 1). The body is 5.3 mm high, the wire openings face the rear edge.
The terminal faces stand **1.6 mm over the rear board edge** (`TERM_OVER` in gen_pcb.py), so they
can be flush with the rear wall of a case. Their rear pin row is then 1.2 mm from the edge: its
oval pads (1.8 x 3.0 mm) are offset 0.6 mm inwards (0.3 mm copper to the edge; DRC reports the
terminal footprints as different from the library, on purpose). The track between the two pins
of X4.1 (joined by the terminal's own contact) is 1.8 mm wide there instead of 2.5 mm.
The PLCC socket U6 uses the **Adam Tech PLCC-44-AT** STEP model (from the maker, not in git:
`lib/zx-io24.3dshapes/PLCC-44-AT.step`) with a PLCC-44 package model of the 82C55A in it
(`PLCC-44_chip.step`, not in git); the chip top is about 8.5 mm above the board, the highest
point of the board.

`--subst-models` puts the STEP files of `gen_3d.py` in place of their VRML models (KiCad embeds only
STEP models into a STEP export). The terminals, the PLCC socket and the bus socket are boxes with
the outer dimensions of the data sheets; the VN808 uses the library's slug-up PowerSO-36 body.

### Enclosure (3D print)

    flatpak run --command=python3 org.kicad.kicad case/board_data.py          # case/board.json
    flatpak run --command=freecadcmd org.freecad.FreeCAD $PWD/case/gen_case.py

`case/gen_case.py` builds a base and a lid around the board from `board.json` and
`3d/zx-io24_mech.step` as **PartDesign bodies, the way they would be modelled by hand**: fully
constrained sketches with Pad / Pocket / Hole features (Base: block, cavity, rear wall under the
terminals, J1 opening, standoffs, insert holes, feet; Lid: block, cavity, rear joint, J1 opening,
rear rib, terminal pockets, pillars, counterbored screw holes, LED bar, fibre holes, RESET hole,
engraved texts from Draft ShapeStrings). The dimensions are in the spreadsheet `Params` of the
FCStd (wall, gap, standoff, screw / insert sizes, fibre holes, feet height `edge_z` ...; derived
values are formulas) and the features refer to them by expressions, so the case can be changed
in FreeCAD (edit Params, recompute); the board positions (holes, LEDs, terminals, RESET) are sketch
constraints. Regenerating overwrites the FCStd. The script checks the fit (no part of the case
touches the board or a part on it, room above the 82C55A and below the pins, an open fibre hole
over every LED, the terminal faces flush with the rear wall, J1 free) and writes `zx-io24_case.FCStd`, `zx-io24_case.step`,
`base.stl`, `lid.stl`. Outer size 95 × 124.1 × 19.3 mm (+ feet).

* The board lies on three standoffs of the base; three **M3 × 14** screws go from the top of the
  lid through its pillars and the holes H1–H3 into **M3 heat-set inserts** (Ø 4.2 mm, 5.5 mm
  deep) in the standoffs.
* The bus socket J1 stays in front of the box. The terminals stand 1.6 mm over the rear board edge
  and their faces (wire entries, push-in release buttons) are flush with the rear wall: each sits in
  a pocket of the lid, open at the bottom so that the lid goes on from above; the base closes the
  wall under them. The rear wall is 1.33 mm (0.3 mm from the board edge), with a rib inside above
  the terminals.
* The 26 LEDs (16 inputs, 24 V, 8 outputs, FAULT) sit under a bar of the lid with Ø 1.6 mm holes:
  push **PMMA end-glow fibre 1.5 mm** in from the top (cut flush, polish the ends). Print the lid
  in black, so the LEDs do not light their neighbours. The channel numbers and `%IX0`, `%IX1`,
  `24V`, `%QX0`, `F` are engraved next to them; the RESET button is pressed through a Ø 4 mm hole.
* Feet: `EDGE_Z` = the height of the bottom face of the board above the desk when it is plugged
  into the ZX Spectrum +2: 14 mm, measured on a grey +2 (feet 7 mm). Other models: measure and
  set it in the script.
* Print: PETG or PLA, 0.2 mm layers, the lid top down, the base bottom down; a short test strip of
  the LED bar first is cheap.

### Ordering at JLCPCB

    flatpak run --command=python3 org.kicad.kicad fab_jlcpcb.py      # writes fab/jlcpcb/

* PCB: upload `fab/jlcpcb/zx-io24_gerbers.zip`. 2 layers, 90 × 120 mm, FR-4 **1.6 mm** (the bus socket
  is made for a 1.6 mm card), 1 oz copper is enough (the 4 A path is a 2.5 mm track + pour; 2 oz
  gives more margin), any solder mask colour, HASL lead-free or ENIG. The design rules fit the
  standard process: tracks ≥ 0.15 mm, clearance ≥ 0.2 mm, vias 0.3 / 0.6 mm, holes ≥ 0.3 mm.
* Assembly (optional): `zx-io24_bom_jlc.csv` + `zx-io24_cpl_jlc.csv`. The LCSC numbers were looked
  up in the JLCPCB part search on 1 Dec 2026 (check the stock when ordering; the 82C55A had only
  10 pieces). Not at LCSC: the PTSM terminals, the PLCC-44 socket and the bus socket J1 (order
  them elsewhere, see `fab/tme/README.md`, and solder them by hand). Check every rotation in the
  placement preview (KiCad and JLCPCB do not always agree on the zero orientation: the CPL
  already turns the SOIC / HSOP ICs by -90 deg and the tantalum C2 and U1 (SOT-223) by 180 deg, `JLC_ROT` in
  fab_jlcpcb.py, checked on 7 Dec 2026) against `fab/jlcpcb/zx-io24_polarity.png` (`fab_polarity.py`: pin 1,
  cathode K and + of C2 of every polarized part placed by JLCPCB, pad 1 in red); "Confirm Parts
  Placement" lets a JLCPCB engineer check it before production. The through-hole parts (PLCC socket U6, terminals X1-X4, SW1) can be
  left out of the assembly and soldered by hand; **J1 is always soldered by hand** (it straddles
  the board edge), and the 82C55A goes into its socket.
* The board has no edge connector fingers, so no bevel / gold fingers are needed.

## How it works

### Bus side (ZX GND, +5 V)

* **U5 74HCT688** compares A0..A4, A7, /IORQ, /M1 with 1,1,1,1,1,0,0,1 and gives /CS. Because
  /M1 must be 1, the interface ignores the interrupt acknowledge cycle.
* **U17 74HCT245** between the bus D0..D7 and the 82C55A: enabled only by /CS, direction by /RD
  (a read of our port drives the bus, a write goes to the 82C55A).
* **U6 82C55A** (CMOS 8255, **PLCC-44** in a THT socket; PLCC pin = DIP pin + 1..4, NC at 1, 12,
  23, 34, from the Intersil data sheet): data through U17, /RD, /WR from the bus,
  A0 = bus A5, A1 = bus A6, RESET from U2A.
* **Reset:** the bus /RESET goes through a Schmitt inverter U2A (74HCT14) to RESET of the 82C55;
  U2B makes a clean /RST. SW1 (through 100 Ω) pulls the bus /RESET low and resets the computer too.
* **Output enable (U7, U8A).** After a reset all 82C55 ports are inputs, and port C has a bus-hold
  that pulls it to 1. Without care every output would switch on until the program configures the
  chip. Therefore the buffer U9 (74HCT541) to the output optocouplers is enabled by the flip-flop
  U8A (74HCT74):
  * RESET sets it (/S = /RST): outputs disabled; U9 /G2 = RESET disables them during the reset too.
  * U7 (74HCT238) gives a rising edge at the start of every write of a **mode word** to 0x7F
    (/CS, /WR, D7 = 1). U8A then stores D0: port C lower half as output (D0 = 0, e.g. 0x92) enables
    the outputs, as input (D0 = 1, e.g. 0x9B) disables them. The data are valid on the Z80 bus
    before /WR goes low in an I/O write, so the edge at the start is safe.
  * ZX-PLC writes 0x92 when it switches the UR-4 I/O on and 0x9B when it switches it off.
    Bit set / reset words (D7 = 0) do not touch the flip-flop.
  * The UR-4 detection of ZX-PLC (`ur_toggle`) writes 0x55 / 0xAA to PC after 0x92 and reads it
    back, so the outputs get two pulses of about 10 µs. The optocouplers and the VN808 (turn-on
    delay tens of µs) mostly swallow them. If that matters, the detection could use a mode word
    with only port C upper as output (0x93, outputs stay disabled) and test the upper nibble.
* **Logic supply:** solder jumper JP1, 1-2 (default) = +5 V from the bus +9 V through U1
  (AMS1117-5.0), 2-3 = the bus +5 V directly (+2A / +3, which have no +9 V). Each feed has a
  resettable fuse (F2 on +9 V, F3 on +5 V, PTC 0.2 A hold, 1206, e.g. Bourns MF-NSMF020).
  Consumption about 40 mA with every output on (8 × ~4 mA opto LEDs + 16 × 0.5 mA pull-ups + the
  CMOS chips).

### Protection of the computer's bus

What similar Spectrum interfaces do and what this board does:

* **No contention on the data bus.** The board drives D0..D7 only when the Z80 reads one of its
  ports: U17 is enabled by /CS of the full decoder (A0..A4, A7, /IORQ, /M1), so memory cycles,
  other ports and the interrupt acknowledge (/M1 low, when the data bus carries the IM2 vector)
  never see it. A fault of the 82C55A cannot reach the bus: U17 separates it.
* **Light load.** Every bus line goes to one or two CMOS / HCT inputs (µA, no TTL load), the
  outputs of U17 have the HCT drive of a normal bus driver.
* **Supply.** The board takes ~40 mA; F2 / F3 (PTC) limit a fault so it cannot overload the
  computer's 7805 or the +9 V of its power supply. The 24 V side has its own supply and is
  isolated: a short, surge or wrong wiring on the terminals cannot reach the bus.
* **Reset.** The RESET button pulls the bus /RESET low through 100 Ω (as the UR-4); U2A buffers
  /RESET with a Schmitt input.
* **Never plug or unplug the board while the computer is on** (true for every Spectrum
  interface). Plug it in before the 24 V supply is switched on.

### Inputs (field side GNDPWR, per channel)

```
 X1/X2 ── 2k2 ──┬── LED green ── zener 6V2 ── opto LED ── 0V (GNDPWR)
                └── 1N4148W ── 0V          (reverse polarity)
```

Simulated with ngspice (`sim/sim_io.py`, models from the data sheets, 2000 Monte Carlo runs over
the tolerances of R, LED, zener, opto VF and CTR 50-600 % derated to 70 % at low current, pull-up and
the 74HCT14 thresholds; see `sim/README.md`):

| | 2k2 (used) | 3k3 (first design) | IEC 61131-2 type 1 |
|---|---|---|---|
| switches ON at | 8.0-13.0 V | 8.3-14.5 V | ON from 15 V |
| switches OFF at | ≥ 8.0 V | ≥ 8.0 V | OFF up to 5 V |
| current at 15 V | 2.24-2.97 mA | 1.51-2.00 mA ❌ | ≥ 2 mA |
| current at 24 V / 30 V | 6.7 / 9.7 mA | 4.5 / 6.5 mA | ≤ 15 mA |
| resistor power at +30 V / -30 V | 0.21 / 0.39 W | 0.14 / 0.26 W | |

So R100..R115 are 2k2, 1 %, **0.66 W in 1206** (Panasonic ERJ-P08F2201V): a reverse-connected
30 V input drives 0.39 W into it. The input LEDs must have a low forward voltage (yellow-green
570 nm, VF 1.8-2.4 V, e.g. KT-0805YG): a blue-green InGaN LED (VF up to 3.6 V) would raise the
threshold and cut the current at 15 V below 2 mA. On the logic side the opto
transistor pulls a 10 k pull-up low (10 nF filter), and U2..U4 (74HCT14, Schmitt) invert it back:
24 V on the input reads as 1 in PA / PB.

### Outputs (field side, per channel)

PC bit = 1 -> U9 drives the opto LED through 1 k (~3.8 mA) -> the opto transistor pulls the input
of **U16 VN808CM-E** (ST octal high-side driver) to +5VP -> OUTx = +24 V. A 10 k pull-down keeps
the input low otherwise (VIL 1.25 V, VIH 2.25 V, max 5.5 V).

* VN808CM-E: 0.7 A per channel (R_DS(on) 0.16 Ω), current limit 1.7 A, thermal shutdown per
  channel and of the case, inductive clamp at VCC - 52 V (relays and valves need no free-wheeling
  diode, but one at the coil is still kind to the driver), turns off when its GND is lost.
  STATUS (any channel over temperature) lights the red FAULT LED.
* +5VP (field 5 V for the VN808 inputs): 2 × 1k5 (1206) + 5V1 zener from +24 V, ~6 mA at 24 V;
  the load is at most 8 × 0.5 mA.
* Simulated (ngspice, worst cases of CTR, VOH of the 74HCT541, opto VF and the 5V1 zener, supply
  18-30 V, all 8 outputs on): the VN808 input sees 4.63-5.39 V (VIH 2.25 V, max 5.5 V).
* Power: 8 × (0.5 A)² × 0.16 Ω = 0.32 W at 25 °C (about 0.6 W hot); the PowerSO-36 tab is
  VCC (+24 V): give it a copper area with the thermal vias of the footprint.
* Yellow LED + 10 k on every output terminal (2.2 mA at 24 V).

### Field supply

X4.1 (24 V DC in) -> F1 5 A slow (SMD 1206 fuse, e.g. Littelfuse 0466005) -> +24V. D1 SMAJ30A
clamps surges; with reverse polarity it conducts and blows F1. C31 + C34 10 µF / 50 V (1210), C32
100 nF, green 24 V LED. X4.3 gives the fused +24 V to the sensors. Total load: 8 × 0.5 A outputs
+ the sensors + ~70 mA for the board; a PTSM contact carries 6 A. Return the loads (and a heavy
sensor current) to the 0 V of the power supply directly, X4.2 / X4.4 are the board's 0 V.

## Terminals

All are Phoenix Contact PTSM 0,5/..-2,5-H THR (push-in spring, pitch 2.5 mm, 0.14-0.5 mm², strip
6 mm, 6 A, a screwdriver 0.4 × 2.0 mm releases the wire). Other makers' 2.5 mm push-in blocks with
the same footprint can be used.

| Terminal | Where | Pins |
|---|---|---|
| X1 (PTSM 0,5/8) | rear edge | 1-8 = `%IX0.0`-`%IX0.7` |
| X2 (PTSM 0,5/8) | rear edge | 1-8 = `%IX1.0`-`%IX1.7` |
| X4 (PTSM 0,5/4) | rear edge | 1 = +24 V in, 2 = 0 V in, 3 = +24 V for the sensors (fused), 4 = 0 V |
| X3 (PTSM 0,5/8) | rear edge, right | 1-8 = `%QX0.0`-`%QX0.7` |

## Bus connector

Pinout from the Sinclair Wiki (ZX Spectrum 128 edge connector): 28 positions on the upper and
28 on the lower side, pitch 2.54 mm (pin 1 to 28: 68.58 mm), numbered **from right to left looking
into the rear of the computer**, 5 is the key slot (between 4 and 6), the upper row is the
component side. The symbol names the upper row `U1..U28` and the lower row `L1..L28`.

* **J1**: a 2 × 28, 0.1" card-edge socket for a 1.6 mm board (slot ~1.8 mm) with a key in
  position 5. Its two rows of solder tails **straddle the front edge** of the board: the upper
  contacts are soldered to the pads on the top side, the lower contacts to the pads on the
  bottom. The board then lies flat, in the plane of the computer's board, components up; the
  socket body stands in front of the board edge. Check the tail length of the bought socket
  against the 5.5 mm pads.
* No pass-through: the unused pins of J1 are not connected.
* +2A / +3 differ on some pins (U4, U20, U23, U28, L4, L15-L18, L25). The board uses only D0-D7,
  A0-A7, /IORQ, /RD, /WR, /M1, /RESET, +5 V, +9 V and GND.

## Isolation and layout rules

* Board 90 × 120 mm. Logic (front part with the chips, ZX GND / +5V) and field (rear part,
  GNDPWR / +24V); all six optocouplers straddle one straight 4 mm `ISOLATION` rule area across the
  board (y 66-70 mm), which forbids tracks, vias and pours on all layers. Keep ≥ 4 mm between any
  logic and field copper (the TLP291-4 pad rows are about 5 mm apart). No ground plane may
  cross the strip.
* Input i is a column at the x of its terminal pin (2.5 mm): 2k2, LED, 1N4148W, zener, then the
  opto channel, then the logic pull-up and 10 nF. Output j likewise at the x of its pin on X3:
  the logic 1k, the opto channel, the pull-down, then the VN808 (inputs north, outputs south)
  and the LED + 10k next to the pin. Order on the rear edge from the left: X1, X2, X4, X3; the
  field supply parts sit above X4, between the inputs and the output driver.
* All 24 channel LEDs, the green 24 V LED (D411, x 60 mm, right of X4) and the FAULT LED lie in
  one row 19.5 mm from the rear edge (y 100.5 mm, `LED_Y` in gen_pcb.py), the channel LEDs in line
  with their terminal pins: a lid over the board needs one slot (or a row of light pipes) to show
  them all. The channel legends (`IN n = column n ...`) are on the bottom silkscreen.
* The logic chips are SMD (SOIC) except the PLCC-44 socket; the passives are 0603 / 0805 / 1206.
* Wide tracks for +24 V, GNDPWR and the outputs (0.5 A: ≥ 0.6 mm in 35 µm copper; the X4 to F1 to
  U16 path for 4 A: ≥ 2.5 mm or a pour).
* Decoupling: C10..C19 next to the VCC pins of U2..U9 and U17, C30 at U16 pin 1.

## Assembly and test

1. Solder the SMD parts, then the 82C55A socket, J1, SW1 and the terminals.
2. Without the 82C55A and without the computer: apply 24 V to X4. The green 24 V LED is on, +5VP
   = 5.1 V, all outputs 0 V. An input at 24 V lights its green LED.
3. In the computer (switched off when plugging in), JP1 as needed. Load ZX-PLC, **Setup > UR-4
   I/O** must be accepted (no "No UR-4 interface"). Until then all outputs must stay off.
4. Run a program that copies inputs to outputs; check every input (24 V = TRUE in the simulation)
   and every output (TRUE = 24 V and the yellow LED). Short an output to 0 V: it limits, after
   a while the FAULT LED lights, the other outputs keep working.
5. Switch UR-4 I/O off: all outputs off.

## Open points

* The J1 socket part (tail length) and the support of the board behind the computer (it hangs
  on the socket; M3 holes H1-H3 for feet / a bracket).
* A manual review of the autorouted layout (short paths for the bypass capacitors).
* Silkscreen: every reference stands next to its part (the input columns: rotated, in line with
  the column), except J1, D402, R322 and R323 (on F.Fab only); the outlines and pin 1 arrows of
  the terminals, which stand over the board edge, are clipped by it (DRC warnings only).
