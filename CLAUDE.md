# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

ZX-PLC is a PLC editor and simulator (IEC 61131-3: IL, LD, FBD, ST) for the ZX Spectrum 128K. It is written
in Z80 assembler for sjasmplus. Programs only run in the built-in simulation (optionally with real I/O
through a UR-4 interface); projects are saved and loaded on tape or on an SD card (divMMC with esxDOS).
There is also a browser version (GitHub Pages, JSSpeccy). README.md and docs/MANUAL.md describe every
editor and key for users.

## Conventions
- Code comments, README, commit messages and all other git texts are in English.
- Talk to the user in Czech.
- Temporary files (Python venv, screenshots) go to `.scratch/`, which is git-ignored.

## Commands
- `make`: builds `zxplc.sna` (128K snapshot). It also regenerates `src/demo_proj.bin` when sources change
  (see "Demo project").
- `make test`: builds the two test snapshots (`-DTEST -DTPART=1/2`) and runs them headless.
  - The result is 3 bytes at TEST_RES 0x5B00: pass count, fail count, 0xA5 marker.
  - It prints `TESTS OK`. Failing cases are printed on the emulated screen; take a screenshot to see them.
  - Tests live in `src/tests.asm` and are split by `IF TPART==1/2` because of space in the EDIT bank.
  - The test builds and the demo builder (`-DMKDEMO`) leave out `src/sim.asm` (`WITH_SIM` in main.asm,
    `scr_run` is a stub there) to make room in the EDIT bank.
- `make uitest`: UI tests of the ST editor and of the PLC cycle (`tools/st_uitest.py`, a few seconds): key scripts played into
  `zxplc.sna` (a new ST POU per test: typing a longer program with completion / splitting / folding, the Globals page, watch-page writes, word jumps,
  corrections + undo / redo, clipboard, auto-declaration, a typed VAR block, name completion,
  compile errors, a too long line), then the stored lines (indent + text) are read from PROJ and the
  results of Run from RT / the compile error (`il_err`, `cp_line` via zxplc.sym). `--shots DIR`
  saves the checkpoint screenshots, test names select tests. Menu macros open the menu with EDIT and
  go through Help (H is no item hotkey) to the wanted title.
- `tools/speed.py`: speed of the UI in T-states per key (results and method: RYCHLOST.md, in Czech).
  `--json` / `--compare` before / after, `--profile "operation"` (where the time goes, per routine),
  `--screens DIR`, `--fuzz SEED,N OTHER.sna` (the same random keys into two builds: screen and project must
  be equal after every key; ends when the simulation opens). Run it after changes of the drawing or editors.
- `tools/cycle.py [--limit MS]`: the PLC cycle time (time between two scans) and the scan length of the demo
  project on every simulation page, idle and with keys pressed (20 ms / about 11 ms). Run it after changes
  of the VM, the interrupt or the simulation.
- `make run`: runs the build in Fuse.
- `make tap`: `zxplc.tap` (tools/mktap.py: BASIC, then a machine code loader that copies itself over the
  BASIC line (0x5CCB). It loads the loading screen `img/zxplc_load.scr` (its source `img/zxplc_load.json` is
  for the SEIE editor), every used bank and the fixed part from the snapshot, all packed with ZX0
  (`tools/zx0`, vendored C packer built by make, plus `dzx0_standard.asm`), rebuilds the IM2 stubs, runs the
  picture effect, then jumps to START). The loader must stay below 0x5DE0; mktap.py checks it.
  The effect also draws a DIN rail in the border beside the PLC (`RAIL` / `rail_code`): unrolled code
  timed for 228 T lines, synchronised by a contended `IN A,(0xFE)`. The ULA changes the border in 4 T
  (8 px) steps, so slot widths are multiples of 8; zxrun / mkvideo model both.
- `tools/mkvideo.py`: a demo video (`.scratch/zxplc_demo.mp4`, ffmpeg, ~2:20) of a small project typed in
  from scratch, then symbols, the simulation in IL / LD / FBD, watch and force, the trend page (drawn
  live with `x:1`) and Help > About at the end. `x:N` fast-forwards (every N-th frame), `hold:N` shows
  results at normal speed, `go!:` / `cl!:` move and click slowly in menus. The SCENARIO in the script is
  played into `zxplc.sna` by the zxrun emulator (keys, smooth mouse), every frame is recorded and the AY
  writes become the sound. `--shots DIR` only saves the
  checkpoint PNGs (to tune the scenario after UI changes), `--filter sharp/soft/hq/xbr` the pixel look
  (default soft). The video starts with the end of the tape loading of `zxplc.tap` (border stripes,
  tape sound, loader effect) from `.scratch/reset128.sna` (a 128K at the 128 menu); `--no-intro` skips
  it. The application is not changed for it.
- `tools/mkyoutube.py`: the narrated YouTube tour (`.scratch/youtube/zxplc_tour.mp4`, 1080p50, ~11 min,
  normal speed) with a spoken English commentary (Piper TTS, offline) plus `zxplc_tour.en.srt` /
  `.cs.srt`, `chapters.txt` (for the description) and `script.md`. The scenario and the texts (English,
  Czech) are in `tools/yt_scenario.py`: the mkvideo commands (through the `ext` hook of
  `mkvideo.play`) plus `say:ID` (start a cue; the actions after it run while it is spoken), `ws` (wait
  for its end), `ch:Title` (chapter), `tape:` / `seek:` (the intro: the end of the real tape load),
  `sd` (a divMMC with esxDOS booted on a second 128K, then moved over), `ur:`, `mouse:`. `PRONOUNCE`
  only changes what the TTS says. The cues are cached in `.scratch/youtube/voice/`. Piper runs in its
  own venv (`.scratch/piper-venv`, Python 3.12: `uv venv -p 3.12`, `uv pip install piper-tts`), voices
  in `.scratch/piper/` (`python -m piper.download_voices en_US-ryan-high`). Tuning: `--shots DIR`
  (PNGs + cue times, seconds), `--only "Chapter title"` (`--draft`: 720p, fast), `--script-only`.
  `--tts elevenlabs --el-voice VOICE_ID` uses the ElevenLabs API instead (outputs `zxplc_tour_el.*`,
  `PRONOUNCE_EL`, `--el-samples ID,...`, `--el-speed` = voice_settings.speed, part of the cache key
  when not 1.0). `--scenario MODULE` picks the scenario (default `yt_scenario`; the second, faster tour
  is `yt_scenario2`: ST, palette, completion, inline ST values; a scenario may set `PAUSE` (frames
  after a cue), `GLIDE_PX` (mouse speed) and `BADGE` (a ">>" in the top border while `x:N` > 1)),
  `--name PREFIX` the output names (v2: `--name zxplc_tour2`, voice `15CVCzDByBinCIoCblXo`,
  `--el-speed 1.05`). `--lang cs` speaks the Czech texts (the scenario's `PRONOUNCE_CS`, Czech
  chapter titles from `CHAPTERS_CS`; the Czech v2: `--name zxplc_tour2_cs`, voice
  `MpbYQvoTmXjHkaxtLiSh`). `tools/mkdub.py` instead adds a dubbed Czech track to a rendered video: it
  replays the scenario without video for the cue times (the video's voice from the cache), puts each
  Czech cue at its English start or right after the previous one (sped up at most 1.25x, delay caught
  up in the pauses), mixes the AY sound and writes an mp4 with both audio tracks and both subtitle
  tracks (mov_text; Czech timed to the Czech voice): `--video .scratch/youtube/zxplc_tour2_el.mp4
  --el-voice 15CVCzDByBinCIoCblXo --el-speed 1.05 --dub-voice MpbYQvoTmXjHkaxtLiSh` ->
  `zxplc_tour2_el_csdub.mp4`. The API key is read only from `$ELEVENLABS_API_KEY` or
  `.scratch/elevenlabs.key` (git-ignored); never write it into a tracked file or print it.
- Releases (`gh release create vX.Y`, assets `zxplc.tap`, `zxplc.sna`, and `zxplc_demo.mp4` when the UI
  changed): the release number is in the file `VERSION` (no newline; Help > About includes it with
  `INCBIN`). Steps: set `VERSION`; `make`, `make tap`, `make test`; load the tape in zxrun from
  `.scratch/reset128.sna` (`k:ENTER`, `play:zxplc.tap`, ~16000 frames) and check About; regenerate
  `docs/img/help_about.png` (`tools/docshots.py help_about`); render the video (its last frame is the
  About box); commit "Version X.Y", push, release with notes ("Changes since ..."). The release starts
  the Pages deployment (see `make web`); check that the web tape equals the new one.
- `make web`: copies the tape and the loading screen into `web/` (the browser version: `web/index.html` +
  JSSpeccy 3, vendored in `web/jsspeccy/`, GPL-3, rebuilt from source with `web/jsspeccy/zxplc.patch`:
  a Kempston mouse in the wasm core + the PC pointer position mapped to the counters (option
  `kempstonMouse`, no pointer lock: Esc stays BREAK), and the standard
  0xD7 / 0xFF palette of zxrun; `web/jsspeccy/README.md` has the build steps). Test it with `python3 -m http.server -d web`. The
  emulator runs with `sandbox`, its File / Machine menus and Open file / Start tape buttons hidden. The
  page maps extra PC keys (Esc = BREAK, Tab = EDIT, symbols = SS + key; JSSpeccy listens on its own
  container, so synthetic key events go to the focused element). `.github/workflows/pages.yml` publishes
  `web/` with the `zxplc.tap` of the latest release to GitHub Pages on every release (and on changes in
  `web/`). The github-pages environment only lets `main` deploy, so a release run just starts the
  workflow again on `main` (`gh workflow run`; separate concurrency groups, so it is not cancelled).
  The page loads `zxplc.tap?<time>.tap` (past the browser cache; JSSpeccy needs the `.tap` ending).
- `make docs`: regenerates the screenshots of `docs/MANUAL.md` (`tools/docshots.py`: one zxrun key script
  per image, `--noborder`). Update the manual and the scripts when the UI changes.
- `python3 tools/mkmemmap.py [zxplc.sym] [docs/img/memory_map.svg]`: redraws the memory map infographic
  (64 KB address space, the core in detail, the paged banks with their modules) from the symbols of
  the build; run it after `make` when modules move or grow.
- `python3 tools/fixjr.py main.asm`: builds and converts every out-of-range `jr` to `jp` in the source,
  then prints the remaining errors. Run it after edits that make code longer.
- `python3 tools/xref.py --check "pou:R,app:E,il_edit:E,sym_edit:E,ld_edit:E,sim:E,st_view:E,demo:E,il_comp:R,vm:R,ld_comp:R,fbd_comp:R,st_comp:R,st_var:R,tape:R,tests:E,fbd_edit:F,st_edit:F,tools:D,clip:D,wexpr:D,mouse:D,undo:S,ur4:A,trend:D,sd:R,complete:D,complete_fb:D,scroll:R,scrolldn:R,il_check:A,globals:A,nav:A,pou_name:A"`:
  reports labels referenced across paged banks without `BCALL`. Unlisted modules are core. The
  `run_tests` / `demo_build` / `tk_run` hits in main.asm are expected. Extend the map when a module moves.
- Headless emulator: `.scratch/venv/bin/python tools/zxrun.py zxplc.sna -f 30 -s "<script>"`
  (needs the `z80` pip package in `.scratch/venv`). Script commands, space separated:
  - `k:CS+6`: press a key combo. CS+5..8 are the arrows, CS+SPACE is BREAK, CS+0 is DELETE,
    `SS+…` is symbol shift.
  - `t:text`: type text; `~` stands for a space.
  - `wN`: run N frames.
  - `shot:path`: screenshot to `path.png`. `-o file.png` saves one at the end.
  - `play:file.tap`: play a tape into EAR.

  Options: `--tap out.tap` decodes what the program saved to tape, `--ay` logs AY writes,
  `--peek addr:len` dumps memory, `--mouse` / `--ur4` / `--divmmc` attach those interfaces (see below).
  `Spectrum.bank_bytes(bank, addr, n)` reads paged banks from Python.
  Full redraws take 15–20 frames, so wait long enough before a screenshot.

## Memory architecture (128K)
- **Fixed memory:**
  - 0x5B00 TEST_RES; the interrupt handler's own stack below 0x5B80 (`ISR_STACK`), the stack of
    the PLC task below 0x5C00 (`TASK_STACK`), the stack below 0x5E00.
    So SP may point into the screen while filling by PUSH (`scr_cls`, `pt_clear_row`): an interrupt
    writes only its 2-byte return address below SP; fill downwards and write the last bytes normally.
  - Core code at 0x5E00. The build prints the free space: about 10 B are left. New code goes into
    the banks; the menu tables and texts (src/menu.asm) are core too (the command dispatcher
    `menu_cmd` is in the DEMO bank, tools.asm).
  - RT runtime data at 0x8A00. These are EQUs in `src/vm.asm`: I/Q (2 bytes each, %IX0.0-1.7)/M/MW, FB instances, scratch bits,
    step flags, and the shared buffers `popup_buf`, `st_buf`, `rec_buf`, `il_out`, `cp_text`
    (FMT_BUF).
    The RT area is full (RT_END = PROJ); new runtime data goes into the core (e.g. `RT_SW`, the
    scan time words %SW0-2 = last / max / min, in shared.asm, written by `vm_sw_upd`).
  - The project at 0x9000-0xBFFF (12 KB).
- **Paged banks at 0xC000.** `main.asm` decides which module goes where:
  - EDIT 0: IL, LD and symbol editors, simulation screen, tests (~7 B free).
  - RUN 4: compilers (also `src/st_comp.asm`, `src/st_var.asm`), VM, bytecode at 0xF000, POU list, tape,
    SD card (`src/sd.asm`). It is uncontended, which tape timing needs (~7 B free). Above `BCODE_END`:
    0xF800-0xFBFF the ST tokenizer of the compiler and `src/scroll.asm` (rows shifted by one), 0xFC00 / 0xFD00 the ST locals (LV_INIT / LV_BASE).
  - DATA 1: `src/il_check.asm` (the IL line check `il_check` / `il_check_label`, called through
    `il_chk` / `il_chk_label` in il_edit.asm, which copy the texts to fixed memory first),
    `src/globals.asm` (declarations of the global variables), `src/pou_name.asm` (POU list: popups for name
    and comment, column names), `src/ur4.asm` (also `menu_active`, the menu check marks), `src/nav.asm` (BREAK back after Go to
    definition), the popup save buffer `win_save`
    (WIN_MAXC cells x 9 B, menu.asm: it must hold the largest popup, Help > Controls 22 x 17; measure
    `win_cols` x `win_rows` after adding text to a popup) and the clipboard (`clip_buf`, the rest of the
    bank, CLIP_MAX ~10.4 KB, at least 10 KB, printed by the build; a larger block is refused by clip.asm).
  - DEMO 3: `src/tools.asm` (cross references, watch / force page of the simulation, Help texts),
    `src/clip.asm` (mark / copy / cut / paste, called by the editors with `BCALL cl_cmd` / `mk_draw`),
    `src/wexpr.asm`, `src/mouse.asm`, `src/trend.asm` (its 256-aligned `tr_buf` is at the bank start,
    main.asm, so no ALIGN padding), `src/complete.asm` (ST name completion), `menu_cmd` (menu
    commands), the About box with twinkling stars and the top-border scroller (`tl_about`, `bd_*`)
    and the demo image (~100 B free in the normal build). The demo
    image is ZX0 packed (`src/demo_proj.zx0`, made by make from the committed `src/demo_proj.bin`,
    git-ignored) and unpacked to PROJ by `demo_unpack` (main.asm, `dzx0_standard`).
  - FBD 6: the FBD editor and the ST editor `src/st_edit.asm` (~220 B free; ST-only buffers such as
    `sd_text` / `sf_buf` overlay the FBD drawing buffer `fs_span`).
  - SPARE 7: undo / redo (`src/undo.asm`): the code, the history records growing up from `UM_REC`, and
    the shadow copy of the project ending at the IM2 stub. The tape load copies the project to `UM_BAK`
    (= `UM_REC`) and calls `um_reset`.

  Every paged bank carries the IM2 table + `JP isr` (`IM2STUB`); I = 0xFE. The 255 B above it
  (0xFF01-0xFFFF) are usable: the ST keyword tables (`src/st_kw.asm`, RUN and FBD), `src/complete_fb.asm`
  (DEMO); mktap.py then packs the whole bank.
- Tables read with `add a,l` (`src/tables.asm`, the widths of font6.asm) must stay within one page (ASSERT).
- **Cross-bank calls:** use `BCALL label` (macro in `src/defs.asm`, `bcall_` in `src/bank.asm`).
  AF/BC/DE/HL pass through in both directions.
  - Pointers passed across banks must point to fixed memory.
  - Data shared by two banks lives in `src/shared.asm` (core); the jump target of the cross
    references (xr_jf / xr_jl / xr_jp) too.
  - Calls within one bank, or from a bank into the core, are plain `call`.
- Cross references / Go to definition (tools.asm): the editors hand the operand at the cursor to
  `BCALL tl_run` (`tl_cmd` = CMD_XREF / CMD_WADD / CMD_GODEF, SS+X / SS+W / SS+G); ST passes an unknown
  word as A = AR_LV, C = 0xFF (a local, its name in il_out; `st_xr_line` then matches by name).
  `xr_decl` makes the declaration entry ('D', first in the list): slot SYM_SLOT + the record's row on
  Global vars, an ST local's VAR line in cur_pou, or the called POU. `xr_goto` opens an entry; for
  SYM_SLOT it returns CMD_GLOBALS and `scr_sym` puts the cursor on row `xr_jl` (filter All). A jump
  also sets `xr_jt` = the top row the editor shows (ST: the column `xr_jp` via `st_jpos`).
- The way back after Go to definition (`src/nav.asm`, DATA bank): `gd_run` calls `nav_save` (cur_pou,
  line, top, pos of its editor, read with `bank_copy` into `nav_rec`, core) and sets `nav_arm`. While
  armed, `kb_get` marks BREAK, EDIT (a key, not a title click) and SS+G (made K_EDIT) with `pal_req`
  = 2, `menu_run` returns CMD_BACK instead of opening the menu and `menu_cmd` calls `nav_back`
  (-> CMD_EDIT, xr_jf / xr_jl / xr_jt / xr_jp). Any other way into the menu or the palette clears
  `nav_arm`; `sy_hint` adds "BREAK Back" after the Global vars filters while it is set. The xref.py hits of nav.asm (il_cur, st_cur...) are
  these bank_copy reads.
- Kempston mouse: `src/mouse.asm` (DEMO bank), state in the RT area (`ms_*`, vm.asm). `kb_get` polls it
  while waiting and returns `K_MOUSE` (position `ms_cx` / `ms_cy`, button `ms_btn`); a click on a menu
  title becomes `K_EDIT` with `ms_menu`. The pointer is hidden before a key is returned. Screens handle
  `K_MOUSE` with `ms_item` / `ms_grid` / `ms_crow` / `ms_pou`. zxrun: `--mouse`, `at:x,y`, `cl:L`.
- Trend page of the simulation (`src/trend.asm`, DEMO bank; sim page 2, key G / Online > Trend): the BOOL
  entries and the timer / counter ET / CV members of the watch list (max 8) are sampled as levels 0-9
  (ET / CV scaled by PT / PV, the word before them in the instance) into one 256-byte ring buffer per
  trace (`tr_buf` + t*256, aligned) by `tr_tick`, called once per simulation loop with the page in A. A loop can take several
  frames, so it adds one sample per `tr_rate` frames passed. 200-pixel chart, scrolled by 8 pixels.
- SD card (`src/sd.asm`, RUN bank):
  - File > Load SD... / Save SD... call `tape_load` / `tape_save` with A = CMD_LOAD_SD / CMD_SAVE_SD,
    which branch to `sd_load` / `sd_save`.
  - esxDOS calls: `ESX` macro (RST 8 + function byte; HL and IX = name / buffer, A = drive `'*'` or
    handle, CF + A = error code). The file is `NAME.PLC` in the current folder with the project bytes
    (as the tape data block). Loading lists `.PLC` files (F_OPENDIR "." / F_READDIR: [attr][name 0]...),
    reads into PROJ and joins `tape_load.chk` (the same checks; `tape_load.rest` restores the old
    project from UM_BAK).
  - Detection before any RST 8 (a divMMC without esxDOS or without automap would crash): `sd_present`
    maps the EEPROM (CONMEM) and looks for the text "ESXDOS", then `sd_probe` calls M_DOSVERSION with
    ERR_SP pointing at its own return: without automap (EEPROM write enabled) RST 8 is the 48K ROM
    error report, which returns there. Otherwise "No esxDOS (divMMC) found". The program always runs
    with the 48K ROM paged (BANK_ROM48), which esxDOS's RST 8 entry expects.
  - Tested with real esxDOS 0.8.9 in zxrun (`tools/divmmc.py`: delayed automap at 0x0000 / 0x0008 /
    0x0038 / 0x0066 / 0x04C6 / 0x0562, the instant 0x3D00-0x3DFF area esxDOS returns from ROM calls
    through, unmap at 0x1FF8-0x1FFF, port 0xE3 RAM banks and EEPROM flashing, an SDHC card in SPI mode
    on an image file): `--divmmc ESXMMC.BIN --sd sd.img --boot .scratch/reset128.sna --boot-frames 300`
    boots esxDOS (it ends in 48K BASIC), then loads the program snapshot; `--divmmc-noauto` = write
    enabled (no automap). esxDOS is not in the repo: `.scratch/esx/` (esxdos.org, esxdos089.zip; card
    image 64 MB, MBR + FAT16: `mkfs.fat --offset 2048`, `mcopy -i sd.img@@1M -s SYS BIN TMP ::/`; for
    Fuse convert it with `raw2hdf`). Fuse automaps only with divMMC write protection on and does not
    keep the EEPROM between runs (only in SZX snapshots, chunk `DMMC`).
- About box border scroller (`bd_*` in src/tools.asm): a 3x5 font, each font pixel one `OUT (C),r`
  (12 T = 24 px) x 4 lines in the top border; 5 row routines of exactly 228 T (128K line) chained by
  RET through `bd_tab` (SP points at it). While About is open the IM2 stub of the DEMO bank jumps to
  `ab_isr` (constant length) and the loop calls `kb_isr` / `snd_isr` after `bd_draw`. The start delay
  (`BD_DLY` / `BD_FINE`) was tuned in JSSpeccy (128K: paper from T 14361); mkvideo draws the border
  per line segment with that timing (BORDER 24).
- UR-4 interface (8255; PA 0x1F, PB 0x3F, PC 0x5F, CWR 0x7F): `src/ur4.asm` (DATA bank, Setup > UR-4 I/O,
  `ur_toggle` with a PC read-back detection), state `ur_on` (vm.asm). `sim_inputs` ORs PA / PB into RT_I,
  `ur_out` (sim.asm) writes %QX0 to PC in RUN, 0 otherwise. zxrun: `--ur4`, `ur:AA,BB`.
- `bank_copy` (core) copies with another bank paged in. Core routines that page a bank (`win_open` /
  `win_close` → DATA) restore the caller's bank.

## Program structure
- `main.asm`: START, main loop and ISR (frame counter + `kb_isr` key queue + `snd_isr` AY sounds). The main
  loop calls `BCALL scr_dispatch` (src/app.asm) and gets a menu command back; `cmd_target` picks the next
  screen.
  - Screens return CMD_* codes (defs.asm).
  - `menu_handle` (core, src/menu.asm) runs the top menu.
- **UI:**
  - Text is drawn in a proportional 6x8 font (`src/ptext.asm`, generated by `tools/mkfont.py`
    from `tools/font6.txt`).
  - Popups save the cells under them.
  - The status bar drops the glyphs' descender line (text 1 px below the separator gap), so `st_print`
    maps g j p q y to short-descender glyphs (130-134, `CH_SDESC`, font6.txt `SDg`...).
  - The POU name is drawn by `menu_pou` at the right end of the menu bar (redrawn only on change).
  - The status bar has two parts: `status_left` with the `st_left` text, and `status_right` (from cell
    `st_rcol`, reset by `screen_begin`; the simulation moves it right for its key hints). Each redraws
    only when its text changes. `st_left` markers: ST_SYM/ST_SYME = inverted symbol name,
    ST_TAB = column, ST_INV = start / end of an inverted key letter (key hints of the simulation). The simulation hints must fit left of cell SM_RCOL (26) and differ per page
    (program / watch: T Trend / trend: W Watch). Watch page keys (`wt_key`, tools.asm): ENTER edit, F force,
    W write once (`wt_write` -> `BCALL vm_poke`, RUN bank, so globals work), DEL, T, M.
  - Menu tables (src/menu.asm): `command, hotkey, label`. The hotkey is not shown; it must match the
    item name (normally its first letter; the user rejected unrelated letters). The open drop-down takes
    item hotkeys first, so an item key equal to a title letter (F P E V R O H) hides that title while
    the menu is open (Online > Reset E, Edit > Paste P, POUs > Rename R, Symbols / Save / Step S are
    accepted). A new item must not take O in the File / Edit / View menus (EDIT, O, R starts the
    program; EDIT opens File, hence File > Example X). Titles: File POUs Edit View Online Setup Help (MENU_GAP 6 px,
    so that Help clears a long POU name at the right end);
    Online > Login (`CMD_LOGIN`) opens the simulation in STOP.
  - The menu bar title (`menu_pou`) shows the POU name, or Global vars / Watch / Trend (`mp_alt`).
  - SS+LEFT / SS+RIGHT (`K_HOME` / `K_END`) jump one word back / forward in texts (`word_l` / `word_r`,
    util.asm; words = letters, digits, '_'): IL, ST, symbol editor, `ui_input`. The LD / FBD grids use them
    for the row start / end. The browser's Ctrl + arrows arrive as these keys. SS+DELETE (CS+SS+0, `K_FDEL`,
    the browser's Delete) deletes right of the cursor (moves one right, then the DELETE path); at the end of an ST line it
    joins the next line (`.fjoin`, a space between).
  - Command palette (SS+E = `K_PAL`, Ctrl+E in the browser): `kb_get` turns K_PAL into K_EDIT and sets
    `pal_req`, so every screen opens "the menu"; `menu_run` then calls `BCALL pal_run`
    (src/complete.asm) instead of the drop-downs: the list window of the name completion (`ac_ui`,
    `ac_pal` = substring filter, a letter without match refused) with every POU (kind 4) and every
    menu item (kind 3, from `menu_top` / `mi_*`); it returns the item's command, or `cur_pou` +
    `CMD_EDIT` for a POU. Any other key clears `pal_req`.
- **Project format** (src/project.asm, defs.asm):
  - A header with "ZXPLC" and P_LEN, then a table of 8 POU slots + a hidden slot 8 (the symbol table),
    32 B each: name, language, length, comment, plus a hidden slot 9 (watch list, PROJ_VER 2;
    tape_load converts version 1). Bodies follow in slot order.
  - Grow or shrink a body only with `pou_insert` / `pou_delete`.
- **IL body:** binary line records `[len][kind][...]`. `il_check` (src/il_parse.asm, core) turns text
  into a record, `il_split` (il_edit) turns a record back into text. Operands are encoded by `op_parse` /
  `op_format` (src/operand.asm, core), which also resolve symbols.
- **LD and FBD bodies:**
  - Records `[nrows]` + `[row][pos][type][area][idx]`; timer boxes add `[PT lo][PT hi]`. They are sorted
    by (row, pos), positions 0-9.
  - Comment rows are `[row][0][14][n][text]`.
  - Storage access (`ld_find`, `ld_get`, `ld_rlen`…) is in shared.asm. Writing (`ld_put`, `ld_put_cmt`,
    row insert/delete) is in ld_edit and is called through BCALL by the FBD editor.
  - FBD type codes (FT_*, defs.asm) reuse the LD codes for wire, timers and comment, so the shared
    record-length logic works. Bit 7 means negation in FBD and the vertical link in LD.
  - An FBD block with h inputs covers h rows. Timers have 2 rows (IN, PT).
  - SS+DOWN / SS+UP in the LD and FBD editors go from comment row to comment row (`fb_nnet` / `fb_pcmt` in
    fbd_edit.asm, LD through BCALL), not by pages.
  - An FBD network (`fb_net_rows`, used by moving, closing up and copying) is the rows joined by blocks
    (`fb_join`: a block from row r or above covers row r+1). Rows that are only adjacent are separate.
  - Word compare / compute (`LT_CMP` / `LT_MATH` = `FT_CMP` / `FT_MATH`, defs.asm): 10 / 12 B records with
    the operands `[A area lo hi][op][B area lo hi][D area idx]`. `ld_get` copies them to `ld_gext`,
    `ld_put` writes them back. The operator list, value prompts and expression text are `src/wexpr.asm` (DEMO bank). In LD a compare
    is a contact and compute a coil; in FBD a compare is a 2-row block (A, B on the left of its rows)
    and compute a 2-row block (A, B; the result D drawn in the cell on its right, kept free); their value
    rows are handled like preset cells by `fb_prow`. Placing an FBD block only chooses the operator
    (`wx_opsel`); the values are asked one at a time on their cells (`wx_value`). A block right behind a compute result takes D as its
    A (`fc_link` in fbd_comp.asm, the same when placed).
- **Global vars** (Edit > Global vars, `CMD_GLOBALS`; there is no separate symbol page any more): the
  symbol table is the project's variable list. Its records: a name on an address (I, Q, M, MW, SX, SM,
  SW; shown as `AT %IX0.0`), an FB instance (`[AR_FBI][type*4+n]`, shown as its type `TON`; the fixed
  names TON0..RS3 are gone: `op_parse` knows instances only by their declared names, `op_format`
  prints them, "???" if undeclared) and the variables below. `gv_parse` / `gv_pfmt` / `gv_fmt`
  (globals.asm) read / write all three kinds; sym_edit allocates instances with `fbi_free` (ld_edit.asm,
  4 per type). An unknown name on an LD / FBD box is declared as a new instance (`ld_ask_operand.unk`).
  ST stores FB instance and variable names as text (they have no address). The tests declare the old
  names (`t_fbdecl`), the demo names everything (its `dm_syms` records `AR_GV,g,type,...` for variables).
  The page filters with SS+F (`sy_filt` All / IOs / FBs / VARs, `sy_match` / `sy_skip`, hint `sy_hint`).
  The MKDEMO and TEST builds have no sym_edit.asm (`NO_SYMED`, stubs `scr_sym`, `sy_xc`, `sy_end` in
  main.asm); `sym_validate` is in src/sym_valid.asm, always included.
- **Global variables**:
  - A global is a record of the symbol table with area `AR_GV` (= AR_LV | 0x40), index = its number g
    (0..GV_MAX-1, a new one gets the number after the highest, `gv_new`) and its declaration after the
    name: `[len][AR_GV][g][name 0][type][init lo][init hi][comment]` (type GT_BOOL 0 / GT_INT 1 /
    GT_BYTE 3, + GT_INIT 0x80 if an init value was given). AR_GV records sort after all symbols;
    `sym_range` (= sym_first) lists all records on the Global vars page (`sy_gmode` is always 1).
    `sym_store` writes `sym_decl` into a global's record, `sym_cmt` skips it, `gv_find` reads it.
  - The value is the word LV_BASE + 2g (RUN bank); the ST locals follow the globals (`lv_first` starts at
    `gv_top`), `gv_init` (st_var.asm) writes the init values to LV_INIT when compiling. Operands keep
    [AR_GV][g] (IL / LD / FBD records), so a rename or type change keeps them; ST stores the name as
    text and resolves it through `op_parse` (`sc_gvop`: AR_LV + type * 16). `cp_operand_core` maps it
    to VM_MB (bit 0) / VM_MW / VM_MBY (BYTE, the low byte, a VM mode). `op_format` prints the name.
  - The editor is sym_edit.asm: the declaration column (`gv_parse` / `gv_fmt` / `gv_pfmt` in
    `src/globals.asm`, DATA bank, on copies in fixed memory), the comment starts at SY_GX_COMM; ':' after
    the name goes on to the declaration.
  - The simulation reads PLC data from 0xC000 up through `rt_byte` (core, pages the RUN bank).
- **Structured Text** (LANG_ST):
  - Body: line records `[len][K_STXT][indent][text]` (no 0). The text is stored normalised (keywords
    upper case, one space between tokens) and with every operand that has an address as its IEC
    address (`st_canon`); names are resolved when compiling. `src/st_view.asm` (EDIT bank, BCALL from
    the editor through fixed buffers rd_c -> popup_buf): `st_xform` shows a line after View > Symbols /
    Addresses (il_fmt_one; locals kept; C if longer than 60: then the stored text is used),
    `st_canon` = st_xform with View = Addresses (st_commit / st_add_line), `st_symline` = the status
    bar text (rec_buf) of the word at the cursor.
  - `src/st_lex.asm`: the tokenizer (keywords by length in `src/st_kw.asm`), included twice inside `MODULE ste` (FBD bank,
    the editor) and `MODULE stc` (RUN bank, the compiler); keyword ids `KW_*`, token types `T_*`, two-char
    symbols `S_*` are in defs.asm.
  - `src/st_edit.asm` (FBD bank): own line editor on the IL principles. `st_render` lays a line out:
    keywords and comments start on x = 8k+1 so their cells can be coloured (rn_attr); the same layout gives
    the cursor x and the width check. The indent is derived from the line above (`st_iinfo`, `st_reind`:
    +1 after THEN / ELSE / DO / OF / REPEAT / an UNTIL line, -1 for END_* / ELSE / ELSIF / UNTIL).
    Control keywords are always on lines of their own (so IF / THEN / ELSE / END_IF align): `st_brk`
    splits a line before a control keyword that is not its first token and after THEN / ELSE / DO /
    OF / REPEAT / END_x[;]; `st_commit` (st_split = lines added) and `st_add_line` apply it.
    ENTER at the end of `IF c` / `ELSIF c` / `WHILE c` / `FOR ...` / `CASE e` adds THEN (DO / OF), an
    empty line and END_x (`st_editor.auto`, table `au_tab`); a space typed after a keyword makes it
    upper case (`st_kwup`).
  - Local variables: a `VAR` block at line 0, one `Name : BOOL|INT|TIME [:= k];` per line.
    `st_vfind` (st_lex.asm, both banks) reads it from the body text (A = slot, HL = name -> index,
    type; vf_cnt / vf_var / vf_end). Each local is a word at `LV_BASE` (RUN bank 0xFD00, LV_MAX 126 in
    all POUs; the LV indices of a POU follow those of the ST POUs in lower slots, `lv_first`), initial
    values at `LV_INIT` (0xFC00, written by `sc_var`, copied by `lv_reset` after compiling and in
    vm_reset). Operands: area `AR_LV` + type*16, index = LV index, emitted as VM_MB / VM_MW addresses
    (`sc_lvmode`; the VM is unchanged). `src/st_var.asm` (RUN) has the compiler part and `st_lvaddr` /
    `st_lvrd` for the simulation monitor (descriptor bit 5: read through the RUN bank). The compiler's
    tokenizer (MODULE stc) is at 0xF800 above the bytecode ("RUN2", nearly full).
    Editor: the block folds while the cursor is below END_VAR (`st_fh` hidden lines; rows <-> lines
    through `st_d` / `st_l` / `st_rowline`, summary `st_fsum`); an unknown name opens the declaration
    popup (`st_decl`). SS+SPACE (`K_COMPL`, Ctrl+Space in the browser) completes a name:
    `st_editor.compl` copies the word part in front of the cursor to il_out and calls `BCALL ac_run`
    (`src/complete.asm`, DEMO bank: locals read from the body text, symbols sorted, FB members after
    "Inst."; 4-byte entries pointing into the project / `fb_members`), then replaces it with il_out.
    `st_norm` drops a ";" after END_x (`sn_semi`; the compiler takes it as optional).
    `st_sim_row` draws a line for the simulation (cells 0-31): `st_render` (`rn_fld`) leaves a value
    field (BOOL 4 / INT 5 / TIME 7 cells, from the next cell) behind every variable and lists it in rd_o
    (`[col][mode][addr][mask]`, max 4, 0xFF); sim.asm copies the list to `stm_tab` (EDIT bank) and
    `stm_update` / `stm_draw` fill the fields (paper: TRUE green, FALSE white, numbers cyan);
    `st_xr_line` serves the cross references; `st_add_line` + `st_load_text` (app.asm) load text
    (demo, tests; the text goes through il_out, fixed memory).
  - `src/st_comp.asm` (RUN bank): recursive descent over the tokens of all lines. Expressions on the
    accumulator VM: a single-operand right side is `OP x`, anything else `PUSH op` / right side / `POP`
    (8 levels). Forward jumps are chained through their arg field and patched (`sc_patchl`). CASE compiles
    the selector again per label (`sc_mark` / `sc_goto` re-read the token stream). Errors leave via
    `sc_err` (SP restored), the message is copied to il_out (fixed memory, read by the editor).
- **Compile and run:**
  - `il_compile` (RUN) compiles every POU to 5-byte bytecode `[op][mode][arg lo][arg hi][arg3]`:
    IL in two passes, LD and FBD column by column with scratch bits S[row] (src/ld_comp.asm,
    src/fbd_comp.asm share the `lc_*` helpers).
  - Then `vm_link` (src/vm.asm) replaces op + mode by the address of a handler: hot handlers for the
    frequent cases (`vm_hot`; the pairs LD + ST and ST + LD of the same bit have one handler, the second
    instruction stays valid as a jump target), `vm_get` + operation for the rest. The bytecode cannot be
    read by op any more (`cp_is_called` compares the handler). Between the instructions HL = next
    instruction, BC = CR, A = its type.
  - The PLC task: with `tk_st` = 1 the interrupt (`isr` / `tk_run`, main.asm) runs one scan per frame on
    its own stack with interrupts enabled: inputs, `vm_scan`, outputs. So the cycle is 20 ms whatever the
    foreground draws; the simulation screen only shows the data. The foreground can be interrupted by a
    scan anywhere: PLC words are read with `rt_word`, bits written with a short DI (below the 36 T of the
    interrupt pulse, else a frame is lost), and nothing the scan uses may be shared with the UI (no BCALL,
    `cp_*` or text buffers in the scan). `tk_st` = 0 while the PLC data is reset and during tape / SD work;
    About has its own interrupt handler and calls `tk_poll`.
  - Only MAIN runs; it calls the other POUs.
  - `vm_store` keeps only one bit set per step byte (S0-S7).
- **Demo project:** `src/demo.asm` is only assembled with `-DMKDEMO`. It builds the project with the normal
  editor routines; its watch list starts with the traffic light (each timer ET followed by its light),
  shown first on the trend page, and ends with the scan time words %SW0-2 (symbols ScanLast / ScanMax /
  ScanMin). `tools/mkdemo.py` runs that snapshot and saves the project memory to `src/demo_proj.bin`
  (committed); make packs it with ZX0 into `src/demo_proj.zx0`, which the normal build includes into
  bank 3. Edit the demo in `src/demo.asm`, never the
  .bin.

## Pitfalls seen in this code
- Many routines document which registers they keep ("keeps BC, DE, HL"). Clobbered registers are the
  most common bug. Check the callee before relying on a register after a call.
- Local labels (`.x`) belong to the previous global label. Inserting a global label splits a routine and
  breaks its local jumps. Label names are global across all banks, so names like `fb_tp` (VM) can clash.
- Text patches done with Python string replacement must anchor on exact code lines, not on comment
  headers.
- Undo: every change of the project must call `undo_save` (core) first; `pou_insert`, `pou_delete`,
  `ld_put`, `ld_ins_row` / `ld_del_row`, `pou_add`, POU rename / language / comment and `proj_new` do.
  A new in-place write needs it too. `kb_get` sets `um_arm` on every key / click, so one step = the
  changes after one key. `um_save` keeps a shadow copy; at the next step, undo or redo `um_fin` turns
  the difference shadow -> project into a record (header byte runs + body prefix / suffix diff, both
  sides, so the same record serves undo and redo). The oldest records are dropped when the bank is full.
- The tape routines (`tp_sa_bytes` / `tp_ld_bytes`) are cycle-exact copies of the ROM. Do not add
  instructions inside their timing loops.
