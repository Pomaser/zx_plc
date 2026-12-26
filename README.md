# ZX-PLC

<img src="img/zxplc_load.png" width="512" alt="ZX-PLC loading screen">

A PLC programming environment for the **ZX Spectrum 128K** (also +2 / +2A / +3): editors for four
IEC 61131-3 languages (IL, LD, FBD and ST), a compiler and a simulator, written in Z80 assembler. Programs are
not downloaded to a real PLC; they run in the built-in simulation with live monitoring.

**[Video tour (YouTube, 11 min)](https://youtu.be/W62mHPIHemU)** · **[Try it in the browser](https://pomaser.github.io/zx_plc/)** · **[User manual with screenshots](docs/MANUAL.md)** · **[Download (releases)](https://github.com/Pomaser/zx_plc/releases)**

## What it does

* **Four languages:**
  * Instruction List: a line editor with syntax checking.
  * Ladder Diagram: contacts, coils, branches, boxes.
  * Function Block Diagram: blocks nest and make room for themselves.
  * Structured Text: IF / CASE / FOR / WHILE / REPEAT, expressions, FB calls, local variables
    (`VAR` block, folded to one line, declared on the fly); keywords in blue, an automatic indent,
    constructs completed on ENTER and names completed with SS+SPACE (Ctrl+Space).
* **Up to 8 POUs per project:** MAIN calls the others. A project holds up to 12 KB.
* **Standard function blocks:** TON / TOF / TP timers, CTU / CTD counters, R_TRIG / F_TRIG, SR / RS. Also
  word compare and arithmetic (GT … LT, ADD, SUB, MUL, DIV, MOVE), step flags for sequences, system flags
  and clock pulses.
* **Simulation:**
  * a scan every 50th of a second, 16 inputs and 16 outputs on an LED panel;
  * live colouring of the program in LD and FBD, live values in IL and ST;
  * a watch / force table, a trend page (time charts of the watched signals and timer / counter progress), step and reset.
* **Global vars:** one variable list as in IEC 61131-3 environments: names on addresses
  (`Start AT %IX0.0`), BOOL / BYTE / INT variables (`Speed : INT := 100`) and the FB instances
  (`T_Red : TON`), used by name in IL, LD, FBD and ST.
* **A demo project** (traffic light in IL, pump and fan in LD, valve and horn in FBD) opens at the start.

## Unusual for a Spectrum program

* **A windowed user interface:**
  * a proportional 6x8 font (up to 42 characters per line);
  * drop-down menus with hotkeys and check marks;
  * pop-up windows that restore the screen under them;
  * a status bar with the symbol and comment of the item under the cursor.
* **Kempston mouse:** detected automatically and switched on in the menu. A pointer, and clicks in menus,
  lists, all editors and on the simulator's LEDs.
* **Comfort of a modern IDE:**
  * a command palette (SS+E, Ctrl+E in the browser): type a part of any command or POU name;
  * mark / copy / cut / paste, also between POUs;
  * undo and redo over many steps, duplicate a POU;
  * cross references with a jump to each use, and Go to definition (SS+G) of a local or global variable;
  * Run puts the cursor on the line or element of a compile error.
* **A real compiler:** IL, LD, FBD and ST are compiled to bytecode for a small virtual machine. LD and FBD go
  column by column, like a PLC evaluates a rung.
* **The whole 128K in use** (see the [memory map](#memory-map)):
  * the editors, compilers, VM and tools are spread over the paged memory banks, with calls between them;
  * a small core, the runtime data and the 12 KB project stay in fixed memory.
* **Real inputs and outputs:** a UR-4 interface (8255) connects 16 inputs and 8 outputs to the
  running simulation.
* **AY sound:** a soft key click and warning tones, played by the interrupt so that the program never waits.
* **Tape and SD card:**
  * projects are saved and loaded as standard ROM-format files, with a safe fallback when loading fails;
  * with a divMMC (esxDOS) also as `.PLC` files on the SD card, chosen from a list;
  * the program tape is packed with ZX0 and loads in about 5 minutes;
  * an animated loading screen (the PLC switches from STOP to RUN, its LEDs blink; a DIN rail
    in the border holds it).

## Memory map

![ZX-PLC memory map](docs/img/memory_map.svg)

The 64 KB address space, the fixed code in detail and the six paged RAM banks with their modules.
`tools/mkmemmap.py` draws it from the symbols of the build (`zxplc.sym`).

## Running it

* **Real Spectrum 128K:** load `zxplc.tap` with *Tape Loader* (or `LOAD ""`), then press a key.
* **Emulators:** use `zxplc.sna` (e.g. Fuse).
* **Browser:** [https://pomaser.github.io/zx_plc/](https://pomaser.github.io/zx_plc/) runs the tape of the latest release in
  [JSSpeccy 3](https://github.com/gasman/jsspeccy3) with a Kempston mouse added (saving to tape does not
  work there). Esc or Tab opens the menu, Ctrl is SYMBOL SHIFT; Setup > Mouse switches the mouse on.

The [manual](docs/MANUAL.md) describes every screen and key.

## Building

```
make            # zxplc.sna   (make run: start it in Fuse)
make tap        # zxplc.tap   (BASIC + loader, blocks packed with ZX0)
make test       # automated tests, run headless
make docs       # screenshots of the manual
```

* **Requirements:** `sjasmplus` (≥ 1.18), Python 3 and a C compiler (for the ZX0 packer).
* **Tests and screenshots** need the Python package `z80`:
  `python3 -m venv .scratch/venv && .scratch/venv/bin/pip install z80`.

`tools/zxrun.py` is a small headless 48K / 128K emulator with tape, Kempston mouse, UR-4 and divMMC for tests and
screenshots. `CLAUDE.md` describes the source structure and memory layout.
