; ============================================================
; ZX-PLC - global constants and memory map
; ============================================================

; ---- memory map (ZX Spectrum 128K) -------------------------
; 0x4000-0x7FFF bank 5 and 0x8000-0xBFFF bank 2 are fixed,
; 0xC000-0xFFFF is one of the paged banks (port 0x7FFD)
TEST_RES    EQU 0x5B00      ; test results (printer buffer)
ISR_STACK   EQU 0x5B80      ; stack of the interrupt handler (it needs about 30 B)
TASK_STACK  EQU 0x5C00      ; stack of the PLC task (tk_run, main.asm)
STACK_TOP   EQU 0x5E00      ; stack 0x5C00-0x5DFF (about 250 B are used)
CODE_ORG    EQU 0x5E00      ; core code 0x5E00-RT (fixed memory)
RT          EQU 0x8A00      ; runtime data 0x8A00-0x8FFF
PROJ        EQU 0x9000      ; project 0x9000-0xBFFF, 12 KB (saved to tape)
PROJ_END    EQU 0xC000
BANKED      EQU 0xC000      ; code of the paged banks
BCODE       EQU 0xF000      ; compiled bytecode 0xF000-0xF7FF (RUN bank)
BCODE_END   EQU 0xF800      ; 0xF800-0xFBFF: more RUN code (st_var.asm)
LV_INIT     EQU 0xFC00      ; ST locals: initial values (RUN bank)
LV_BASE     EQU 0xFD00      ; ST locals: one word each (RUN bank)
LV_MAX      EQU 126         ; locals of all POUs together (up to IM2_JP)
IM2_JP      EQU 0xFDFD      ; JP isr        (in every paged bank)
IM2_TAB     EQU 0xFE00      ; 257 B vector table (in every paged bank)

; ---- paged banks
BANK_EDIT   EQU 0           ; POU list, IL / LD / symbol editors, simulation screen
BANK_RUN    EQU 4           ; compilers, VM, bytecode
BANK_DATA   EQU 1           ; buffers (popup save area)
BANK_DEMO   EQU 3           ; demo project image
BANK_SPARE  EQU 7           ; copy of the project while loading from tape
BANK_FBD    EQU 6           ; FBD editor
BANK_ROM48  EQU 0x10        ; port 0x7FFD: ROM 1 = 48 BASIC (tape routines)

; BCALL label: calls a routine in another paged bank (registers pass
; through in both directions, see bank.asm)
    MACRO BCALL target
        call bcall_
        dw target
        db $$target
    ENDM

; IM2STUB: JP isr + vector table, placed at the top of every paged bank
    MACRO IM2STUB
        ORG IM2_JP
        jp isr
        ORG IM2_TAB
        ds 257,IM2_JP & 0xFF
    ENDM
; (after IM2STUB the code goes on at 0xFF01: 255 B per bank up to 0xFFFF)

; ---- project format -----------------------------------------
P_SIG       EQU 0           ; "ZXPLC"
P_VER       EQU 5
P_NPOU      EQU 6           ; number of used slots
P_LEN       EQU 8           ; word: total project length
PROJ_VER    EQU 2           ; 2: + watch list slot (version 1 is converted on load)
MAX_POU     EQU 8
POU_ESIZE   EQU 32
POU_TAB     EQU PROJ+16
PE_NAME     EQU 0           ; 8 chars, space padded; first byte 0 = free slot
PE_LANG     EQU 8
PE_FLAGS    EQU 9
PE_LEN      EQU 10          ; word: body length
PE_CMT      EQU 12          ; comment, max. 20 chars (0-terminated if shorter)
POU_CMAX    EQU 20
SYM_SLOT    EQU MAX_POU     ; hidden 9th slot: symbol table
WATCH_SLOT  EQU MAX_POU+1   ; hidden 10th slot: watch list [area][index] ...
WT_MAX      EQU 16          ; watch list entries
POU_BODIES  EQU POU_TAB+(MAX_POU+2)*POU_ESIZE
HDR_LEN     EQU POU_BODIES-PROJ

LANG_IL     EQU 0
LANG_LD     EQU 1
LANG_FBD    EQU 2
LANG_ST     EQU 3

; ---- Structured Text (st_lex.asm, st_edit.asm, st_comp.asm)
; ST body = line records [len][K_STXT][indent][text...] (no 0)
K_STXT      EQU 4           ; record kind of an ST line
; token types of lx_next
T_END       EQU 0           ; end of the line (st_comp: end of the POU)
T_WORD      EQU 1           ; operand / name / number (lx_word, upper case)
T_KW        EQU 2           ; keyword (lx_kw = KW_*)
T_SYM       EQU 3           ; operator / punctuation (lx_sym = char or S_*)
T_CMT       EQU 4           ; comment (// or (* *))
T_BAD       EQU 5           ; invalid character
S_ASG       EQU 1           ; :=
S_OUT       EQU 2           ; =>
S_LE        EQU 3           ; <=
S_GE        EQU 4           ; >=
S_NE        EQU 5           ; <>
S_RNG       EQU 6           ; ..
; keyword ids (order of st_kw_tab)
KW_IF       EQU 1
KW_THEN     EQU 2
KW_ELSIF    EQU 3
KW_ELSE     EQU 4
KW_END_IF   EQU 5
KW_CASE     EQU 6
KW_OF       EQU 7
KW_END_CASE EQU 8
KW_FOR      EQU 9
KW_TO       EQU 10
KW_BY       EQU 11
KW_DO       EQU 12
KW_END_FOR  EQU 13
KW_WHILE    EQU 14
KW_END_WHILE EQU 15
KW_REPEAT   EQU 16
KW_UNTIL    EQU 17
KW_END_REPEAT EQU 18
KW_EXIT     EQU 19
KW_RETURN   EQU 20
KW_AND      EQU 21
KW_OR       EQU 22
KW_XOR      EQU 23
KW_NOT      EQU 24
KW_MOD      EQU 25
KW_VAR      EQU 26          ; 26-33: reserved (declarations, types)
KW_END_VAR  EQU 30
KW_BOOL     EQU 31          ; types of the local variables (0, 1, 2)
KW_INT      EQU 32
KW_TIME     EQU 33

; ---- FBD element types (LD record format; the codes of the wire, the
;      timer boxes and the comment row are the same as in LD)
FT_EMPTY    EQU 0
FT_WIRE     EQU 1
FT_IN       EQU 2           ; input operand
FT_OUT      EQU 3           ; output assignment (position 9)
FT_AND      EQU 4           ; logic boxes: area byte = number of inputs (2-4)
FT_OR       EQU 5
FT_TON      EQU 6           ; timer boxes: AR_FBI instance + PT
FT_TOF      EQU 7
FT_XOR      EQU 8
FT_NOT      EQU 9
FT_SR       EQU 10          ; FB boxes: AR_FBI instance
FT_RS       EQU 11
FT_TP       EQU 12
FT_RTRIG    EQU 13
FT_CMT      EQU 14
FT_FTRIG    EQU 15
FT_NEG      EQU 0x80        ; negated input / output
FT_MASK     EQU 0x1F
FT_CTU      EQU 16          ; counters: AR_FBI instance + PV, 3 rows (CU, R / CD, LD, PV)
FT_CTD      EQU 17
; word compare / arithmetic (LD and FBD, the same codes; see ld_tlen):
;   [row][pos][type][A area lo hi][op][B area lo hi] (+ MATH: [D area idx])
;   op = VM opcode: CMP OP_GT..OP_LT, MATH OP_ADD..OP_DIV or OP_LD (MOVE)
LT_CMP      EQU 18          ; LD contact / FBD input: A op B (BOOL)
LT_MATH     EQU 19          ; LD coil / FBD output: D := A op B when powered
FT_CMP      EQU LT_CMP
FT_MATH     EQU LT_MATH
FT_MAXIN    EQU 4           ; inputs of a logic box

; ---- application screens ------------------------------------
SCR_POU     EQU 0
SCR_EDIT    EQU 1
SCR_RUN     EQU 2
SCR_SYM     EQU 3

; ---- menu commands ------------------------------------------
CMD_NONE        EQU 0
CMD_NEW         EQU 1
CMD_LOAD        EQU 2
CMD_SAVE        EQU 3
CMD_ABOUT       EQU 4
CMD_POU_MANAGE  EQU 5
CMD_POU_NEW     EQU 6
CMD_POU_RENAME  EQU 7
CMD_POU_DELETE  EQU 8
CMD_POU_LANG    EQU 9
CMD_EDIT        EQU 10
CMD_RUN         EQU 11
CMD_STEP        EQU 12
CMD_RESET       EQU 13
CMD_KEYS        EQU 14
CMD_IL_INS      EQU 15
CMD_IL_DEL      EQU 16
CMD_SYMBOLS     EQU 17
CMD_VIEW_SYM    EQU 18
CMD_VIEW_ADDR   EQU 19
CMD_REDRAW      EQU 20
CMD_STOP        EQU 21
CMD_SOUND       EQU 22
CMD_DEMO        EQU 23
CMD_UNDO        EQU 24
CMD_REOPEN      EQU 25          ; the same screen opens again (after undo, cross references)
CMD_XREF        EQU 26
CMD_WADD        EQU 27          ; add the operand at the cursor to the watch list
CMD_WATCH       EQU 28          ; Online > Watch: the simulation with the watch page
CMD_MARK        EQU 29          ; Edit > Mark (SS+A) - CMD_CUT: handled by clip.asm,
CMD_COPY        EQU 30          ;   in the order of K_MARK..K_PASTE
CMD_PASTE       EQU 31
CMD_CUT         EQU 32
CMD_POU_DUP     EQU 33          ; POUs > Duplicate... (executed by the POU screen)
CMD_MOUSE       EQU 34          ; Setup > Mouse (on / off)
CMD_REDO        EQU 35
CMD_UR4         EQU 36          ; Setup > UR-4 I/O (on / off)
CMD_TREND       EQU 37          ; Online > Trend: the simulation with the trend page
CMD_LOAD_SD     EQU 38          ; File > Load SD... (tape_load with A = this)
CMD_SAVE_SD     EQU 39          ; File > Save SD... (tape_save with A = this)
CMD_GLOBALS     EQU 40          ; Edit > Globals: the symbol editor on the globals
CMD_LOGIN       EQU 41          ; Online > Login: the simulation screen in STOP
CMD_GODEF       EQU 42          ; View > Go to definition (SS+G): the declaration of the operand
CMD_BACK        EQU 43          ; BREAK after Go to definition: back there (menu_run, nav.asm)

; ---- status bar text markers (st_left): symbol name shown inverted
ST_SYM      EQU 1           ; start of the symbol name
ST_SYME     EQU 2           ; end of it
ST_INV      EQU 4           ; start / end of an inverted key letter (a key hint)
ST_TAB      EQU 3           ; followed by x: continue at x (if not past it)

; ---- key codes ----------------------------------------------
K_HOME      EQU 1           ; SS + LEFT  (CS+SS+5): one word back (LD / FBD: row start)
K_END       EQU 2           ; SS + RIGHT (CS+SS+8): one word forward (LD / FBD: row end)
K_PGUP      EQU 3           ; SS + UP    (CS+SS+7): page up
K_PGDN      EQU 4           ; SS + DOWN  (CS+SS+6): page down
K_SSENTER   EQU 5           ; SS + ENTER: IL new line below, LD next row
K_INS       EQU 6           ; SS + I: LD insert in front of the element
K_UNDO      EQU 14          ; SS + U: undo the last change
K_XREF      EQU 15          ; SS + X: cross references
K_WATCH     EQU 16          ; SS + W: add to the watch list
K_MARK      EQU 17          ; SS + A: mark the start of a block
K_COPY      EQU 18          ; SS + D: copy the block
K_PASTE     EQU 19          ; SS + F: paste
K_REDO      EQU 21          ; SS + Y: redo the undone change
K_COMPL     EQU 22          ; SS + SPACE: ST name completion (Ctrl+Space)
K_GODEF     EQU 25          ; SS + G: go to the definition (Ctrl+G)
K_FDEL      EQU 24          ; SS + DELETE (CS+SS+0): delete the char right of the cursor
K_PAL       EQU 23          ; SS + E: command palette (kb_get: K_EDIT + pal_req)
K_MOUSE     EQU 20          ; a mouse click (ms_cx / ms_cy / ms_btn, mouse.asm)
K_EDIT      EQU 7
K_LEFT      EQU 8
K_RIGHT     EQU 9
K_DOWN      EQU 10
K_UP        EQU 11
K_DEL       EQU 12
K_ENTER     EQU 13
K_BREAK     EQU 27

BORDER      EQU 7           ; white border

; ---- attributes ----------------------------------------------
ATTR_NORMAL  EQU 0x38       ; black on white
ATTR_ON      EQU 0x60       ; black on bright green: TRUE / active in the simulation
ATTR_CURSOR  EQU 0x87       ; flashing, white on black
ATTR_TITLE   EQU 0x39       ; dark blue (ink 1, no BRIGHT) on white
ATTR_LNUM    EQU 0x78       ; black on bright white (line numbers)
ATTR_MNEM    EQU 0x39       ; dark blue on white (IL instruction)
ATTR_COMMENT EQU 0x3C       ; dark green on white (comments)

; ---- operand areas ("area" byte) ----------------------------
AR_NONE     EQU 0
AR_I        EQU 1           ; %IXb.n      index b*8+n (0-15)
N_IOB       EQU 2           ; I / Q bytes (%IX0.0-1.7, %QX0.0-1.7)
AR_Q        EQU 2           ; %QX0.n      index 0-7
AR_M        EQU 3           ; %MXb.n      index b*8+n (0-63)
AR_MW       EQU 4           ; %MWn        index 0-15
AR_SX       EQU 5           ; step flag %SXb.n, index = b*8+n (0-63)
AR_KB       EQU 6           ; TRUE/FALSE  index 1/0
AR_K16      EQU 7           ; INT constant, value in DE
AR_KT       EQU 8           ; TIME constant (20 ms ticks), value in DE
AR_FBI      EQU 9           ; FB instance, index = type*4+n
AR_FBM      EQU 10          ; FB member, area bits 4-6 = member
AR_POU      EQU 11          ; POU, index = slot
AR_SM       EQU 13          ; (12 = AR_LBL in IL records) system flag %SMn (read only), index 0-7
N_SM        EQU 8
AR_SW       EQU 14          ; system word %SWn (read only, TIME): 0 last, 1 max, 2 min scan time
N_SW        EQU 3
AR_LV       EQU 15          ; ST local variable: index = LV index (all
                            ; POUs), area bits 4-5 = type 0 BOOL 1 INT 2 TIME
AR_GV       EQU AR_LV|0x40  ; global variable: index = its number g (= LV index
                            ; g); name, type and init value in its symbol record
AR_MASK     EQU 0x0F
GT_BOOL     EQU 0           ; types of the globals (as the ST local types,
GT_INT      EQU 1           ; 2 = TIME is not offered)
GT_BYTE     EQU 3
GT_INIT     EQU 0x80        ; type byte flag: an init value was given
GV_MAX      EQU 64          ; global numbers 0..GV_MAX-1

N_IN        EQU 8
N_Q         EQU 8
N_M         EQU 64
N_SB        EQU 8           ; step bytes S0-S7
N_MW        EQU 16
FB_PER_TYPE EQU 4
FB_TYPES    EQU 9
