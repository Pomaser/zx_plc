; ============================================================
; ZX-PLC - PLC editor and simulator (IEC 61131-3: IL, LD, FBD, ST)
; ZX Spectrum 128K, Z80 assembler (sjasmplus)
; ============================================================
; Build:       sjasmplus main.asm            -> zxplc.sna (128K snapshot)
; Tests:       sjasmplus -DTEST -DTPART=1 main.asm -> zxplc_test1.sna (and TPART=2)
; ============================================================

        DEVICE ZXSPECTRUM128

        INCLUDE "src/defs.asm"

    IFNDEF TEST
    IFNDEF MKDEMO
        DEFINE WITH_SIM
    ENDIF
    ENDIF

        ORG CODE_ORG

START:
        di
        ld sp,STACK_TOP
        ld iy,0x5C3A
        ld a,BANK_EDIT
        call bank_set
        call snd_init
        call im2_init
        ld a,BORDER
        out (0xFE),a
        ld a,ATTR_NORMAL
        ld (cur_attr),a
        call scr_cls
        call menu_init
    IFDEF TEST
        jp run_tests            ; (EDIT bank)
    ENDIF
    IFDEF MKDEMO
        jp demo_build           ; builds the demo project (EDIT bank)
    ENDIF
        ld a,LANG_IL            ; default language of MAIN
        call proj_new
    IFNDEF NODEMO
        call proj_load_demo     ; start with the demo project
    ENDIF
        ld a,SCR_POU
        ld (cur_screen),a
main_loop:
        ld a,(cur_screen)
        BCALL scr_dispatch      ; screen returns a command in A
        call cmd_target
        jr main_loop

; ---- cmd_target: A = command -> selects the screen to show next
cmd_target:
        cp CMD_REOPEN           ; undo: the same screen opens again
        ret z
        cp CMD_POU_DUP
        jr z,.pou
        cp CMD_WATCH            ; Run > Watch / Trend: the RUN screen
        jr z,.run
        cp CMD_TREND
        jr z,.run
        cp CMD_LOGIN            ; Online > Login: the RUN screen in STOP
        jr z,.run
        cp CMD_POU_MANAGE
        ret c
        ld b,SCR_POU
        jr z,.set
        cp CMD_EDIT
        jr c,.pou
        ld b,SCR_EDIT
        jr z,.set
        cp CMD_SYMBOLS
        ld b,SCR_SYM
        ld c,0                  ; (sy_gmode: symbols)
        jr z,.sym
        inc c                   ; (globals)
        cp CMD_GLOBALS
        jr z,.sym
        cp CMD_KEYS
        ret nc
.run:   ld (sim_pending),a      ; Run/Step/Reset/Watch, executed by the RUN screen
        ld b,SCR_RUN
.set:   ld a,b
        ld (cur_screen),a
        ret
.sym:   ld a,c
        ld (sy_gmode),a
        jr .set
.pou:   ld (pou_pending),a      ; POU action, executed by the POU screen
        ld b,SCR_POU
        jr .set

cur_screen: db SCR_POU

; ---- IM2 interrupt: frame counter and keyboard queue
; (every paged bank holds the vector table and JP isr, see IM2STUB)
im2_init:
        ld a,IM2_TAB>>8
        ld i,a
        im 2
        ei
        ret

isr:    ld (isr_sp),sp          ; own stack: SP may point into the screen (the
        ld sp,ISR_STACK         ; fills by PUSH), only the 2 bytes of PC go there
        push af
        push bc
        push de
        push hl
        ld hl,(frames)
        inc hl
        ld (frames),hl
        call kb_isr
        call snd_isr
        ld hl,tk_st             ; the PLC task: one scan per frame, whatever
        ld a,(hl)               ; the interrupted program is doing
        or a
        jr z,.end
        dec a
        jr z,isr_task
        jp m,.free
        cp 100
        jr nc,.end
        inc (hl)                ; (a scan runs: one more frame)
        jr .end
.free:  ld (hl),a               ; (the frames left to the user interface)
        add a,a
        jr nz,.end
        ld (hl),1
.end:   pop hl
        pop de
        pop bc
        pop af
        ld sp,(isr_sp)
        ei
        reti
isr_task:
        ld (hl),2
        pop hl                  ; onto its own stack, interrupts enabled
        pop de
        pop bc
        ld sp,(isr_sp)
        ld (tk_sp),sp
        ld sp,TASK_STACK
        push bc
        push de
        push hl
        ld hl,(ISR_STACK-2)     ; AF
        push hl
        push ix
        ex af,af'
        push af
        ei
        call tk_run
        pop af
        ex af,af'
        pop ix
        pop af
        pop hl
        pop de
        pop bc
        ld sp,(tk_sp)
        ei
        reti
isr_sp: dw 0
tk_sp:  dw 0

; ---- tk_run: the PLC task (tk_st = 2): inputs, one scan, outputs; returns
;      with DI. Only the interrupt (or the About box, whose own interrupt
;      handler has no task) calls it, always when the frame starts, so the
;      cycle time does not depend on the drawing. A scan of n + 1 frames is
;      followed by n free frames for the user interface. After an error of
;      the program tk_st = 0 (vm_err = message, shown by the simulation).
tk_run:
    IFDEF WITH_SIM
        ld a,(cur_bank)
        push af
        ld hl,(frames)
        ld de,(tk_last)
        ld (tk_last),hl
        or a
        sbc hl,de               ; frames since the last scan, max 50
        ld de,50
        or a
        sbc hl,de
        add hl,de
        jr c,.dt
        ex de,hl
.dt:    ld (vm_dt),hl
        ld a,BANK_EDIT
        call bank_set
        call sim_inputs
        ld a,BANK_RUN
        call bank_set
        call vm_scan
        push af
        ld a,BANK_EDIT
        call bank_set
        call ur_out
        pop hl
        pop af
        call bank_set
        di
        ld a,(tk_st)
        sub 2
        jr z,.n
        add a,0x80-1
.n:     inc a
        bit 0,l                 ; (C of vm_scan)
        jr z,.s
        xor a
.s:     ld (tk_st),a
    ENDIF
        ret

tk_st:   db 0                   ; 0 off, 1 on, 2 + n: a scan runs, n frames over,
tk_last: dw 0                   ;   0x80 + n: n free frames, then on

frames: dw 0


; ---- core modules (fixed memory) ----------------------------
        INCLUDE "src/bank.asm"
        INCLUDE "src/util.asm"
        INCLUDE "src/screen.asm"
        INCLUDE "src/keyboard.asm"
        INCLUDE "src/sound.asm"
        INCLUDE "src/ui.asm"
        INCLUDE "src/ptext.asm"
        INCLUDE "src/menu.asm"
        INCLUDE "src/status.asm"
        INCLUDE "src/project.asm"
        INCLUDE "src/operand.asm"
        INCLUDE "src/il_parse.asm"
        INCLUDE "src/symbols.asm"
        INCLUDE "src/shared.asm"
        INCLUDE "src/tables.asm"
        INCLUDE "src/font6.asm"
CORE_END:
        DISPLAY "Core:  ",/H,CODE_ORG,"-",/H,CORE_END-1,", free: ",/D,RT-CORE_END
        ASSERT CORE_END <= RT
        ASSERT font6_w+FONT_N-tables == TB_LEN
        ASSERT RT_END <= PROJ

; ---- EDIT bank ----------------------------------------------
        MMU 3, BANK_EDIT, BANKED
        INCLUDE "src/app.asm"
        INCLUDE "src/il_edit.asm"
        INCLUDE "src/sym_valid.asm" ; the name check (sym_validate)
    IFDEF MKDEMO
        DEFINE NO_SYMED
    ENDIF
    IFDEF TEST
        DEFINE NO_SYMED
    ENDIF
    IFNDEF NO_SYMED
        INCLUDE "src/sym_edit.asm"
    ELSE                            ; (the demo builder and the tests need no
scr_sym: ret                        ;  variable editor)
sy_xc:  ld a,SY_X_COMM
        ret
sy_end: dw 0
    ENDIF
        INCLUDE "src/ld_edit.asm"
        INCLUDE "src/st_view.asm"   ; ST: symbols / addresses, status bar
    IFDEF WITH_SIM
        INCLUDE "src/sim.asm"
    ELSE                            ; (the test and demo builds need the room)
scr_run: ret
    ENDIF
    IFDEF TEST
        INCLUDE "src/tests.asm"     ; tests use the editors' buffers directly
    ENDIF
    IFDEF MKDEMO
        INCLUDE "src/demo.asm"      ; demo project builder
    ENDIF
EDIT_END:
        DISPLAY "EDIT:  free: ",/D,IM2_JP-EDIT_END
        ASSERT EDIT_END <= IM2_JP
        IM2STUB

; ---- RUN bank -----------------------------------------------
        MMU 3, BANK_RUN, BANKED
        INCLUDE "src/il_comp.asm"
        INCLUDE "src/vm.asm"
        INCLUDE "src/ld_comp.asm"
        INCLUDE "src/fbd_comp.asm"
        INCLUDE "src/st_comp.asm"       ; Structured Text compiler
        INCLUDE "src/st_var.asm"        ; ST local variables
        INCLUDE "src/pou.asm"           ; POU list screen
        INCLUDE "src/tape.asm"          ; tape (uncontended bank)
        INCLUDE "src/sd.asm"            ; SD card (divMMC / esxDOS)
        INCLUDE "src/scrolldn.asm"      ; (scroll.asm: the other direction)
RUN_END:
        DISPLAY "RUN:   free: ",/D,BCODE-RUN_END
        ASSERT RUN_END <= BCODE
        ORG BCODE_END           ; above the bytecode: more RUN code
        MODULE stc                      ; the ST tokenizer of the compiler
        INCLUDE "src/st_lex.asm"
        ENDMODULE
        INCLUDE "src/scroll.asm"        ; scrolling of the editors by one row
RUN2_END:
        DISPLAY "RUN2:  free: ",/D,LV_INIT-RUN2_END
        ASSERT RUN2_END <= LV_INIT
        IM2STUB
        MODULE stc
        INCLUDE "src/st_kw.asm"         ; (above the IM2 table)
        ENDMODULE

; ---- DATA bank ----------------------------------------------
        MMU 3, BANK_DATA, BANKED
        INCLUDE "src/il_check.asm"  ; IL instruction check (BCALL)
        INCLUDE "src/globals.asm"   ; global variable declarations (BCALL)
        INCLUDE "src/ur4.asm"       ; UR-4 on / off, menu check marks (BCALL)
        INCLUDE "src/pou_name.asm"  ; the name of a POU (BCALL)
        INCLUDE "src/nav.asm"       ; the way back after Go to definition (BCALL)
win_save: ds 9*WIN_MAXC     ; cells saved under a popup window
DATA_END:
clip_buf:                   ; the clipboard (clip.asm), up to the IM2 stub
CLIP_MAX EQU IM2_JP-clip_buf    ; the clipboard: the rest of the DATA bank
        DISPLAY "DATA:  clipboard ",/D,CLIP_MAX," B"
        ASSERT CLIP_MAX >= 10240
        IM2STUB

; ---- FBD bank -----------------------------------------------
        MMU 3, BANK_FBD, BANKED
        INCLUDE "src/fbd_edit.asm"
        INCLUDE "src/st_edit.asm"       ; Structured Text editor
FBD_END:
        DISPLAY "FBD:   free: ",/D,IM2_JP-FBD_END
        ASSERT FBD_END <= IM2_JP
        IM2STUB
        MODULE ste
        INCLUDE "src/st_kw.asm"         ; (above the IM2 table)
        ENDMODULE

; ---- DEMO bank: the demo project image (made by tools/mkdemo.py)
        MMU 3, BANK_DEMO, BANKED
tr_buf: ds 256*8                ; trend.asm: the ring buffers (TR_MAX, aligned)
        INCLUDE "src/tools.asm"     ; cross references
        INCLUDE "src/clip.asm"      ; mark / copy / cut / paste
        INCLUDE "src/wexpr.asm"     ; word compare / arithmetic (LD, FBD)
        INCLUDE "src/mouse.asm"     ; Kempston mouse
        INCLUDE "src/trend.asm"     ; trend page of the simulation
        INCLUDE "src/complete.asm"  ; ST name completion (SS+SPACE)
; ---- demo_unpack: the demo project (ZX0 packed) -> PROJ
demo_unpack:
    IFNDEF MKDEMO
        ld hl,demo_img
        ld de,PROJ
        jp dzx0_standard
        INCLUDE "tools/zx0/dzx0_standard.asm"
demo_img:
        INCBIN "src/demo_proj.zx0"
    ELSE
        ret                     ; (the builder build has no demo image)
    ENDIF
DEMO_END:
        DISPLAY "DEMO:  free: ",/D,IM2_JP-DEMO_END
        ASSERT DEMO_END <= IM2_JP
        IM2STUB
        INCLUDE "src/complete_fb.asm"   ; (above the IM2 table)

; ---- SPARE bank: undo / redo history (and the tape load's copy)
        MMU 3, BANK_SPARE, BANKED
        INCLUDE "src/undo.asm"
        DISPLAY "UNDO:  history + copy: ",/D,UM_TOP-UM_REC
        IM2STUB

        MMU 3, BANK_EDIT, BANKED     ; bank paged in when the snapshot starts
    IFDEF TEST
    IF TPART==1
        SAVESNA "zxplc_test1.sna", START
    ELSE
        SAVESNA "zxplc_test2.sna", START
    ENDIF
    ELSE
    IFDEF MKDEMO
        SAVESNA "zxplc_mkdemo.sna", START
    ELSE
        SAVESNA "zxplc.sna", START
    ENDIF
    ENDIF
