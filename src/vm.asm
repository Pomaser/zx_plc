; ============================================================
; vm.asm - bytecode interpreter and standard function blocks
; ============================================================
; Instruction = 5 bytes: [op][mode][arg lo][arg hi][arg3]
;   op bit 7 = N modifier (negated operand), bits 0-5 = operation
;   mode: operand kind (VM_MB bit: arg = address, arg3 = mask;
;         VM_MW word: arg = address; VM_MIB / VM_MII immediate BOOL / INT)
;   PUSH: mode = operation applied by the matching POP (")")
;   CALFB: mode = FB type, arg = instance address
;   CALL: mode = POU slot
; CR = current result (16 bit) + type (0 BOOL, 1 INT).
; ============================================================

; ---- runtime data (RT area) --------------------------------
RT_I      EQU RT            ; inputs  %IX0.0-1.7 (2 bytes)
RT_Q      EQU RT+2          ; outputs %QX0.0-1.7 (2 bytes)
RT_M      EQU RT+4          ; %MX0.0-7.7 (8 bytes)
RT_MW     EQU RT+12         ; %MW0-15 (32 bytes)
RT_FB     EQU RT+44         ; 36 FB instances x 8 bytes
RT_SCR    EQU RT_FB+36*8    ; LD: power of the rung rows (16 bits)
RT_EDGE   EQU RT_SCR+2      ; LD: memory of P/N contacts (32 bits)
RT_STEP   EQU RT_EDGE+4     ; step flags S0-S7 (one active bit per byte)
RT_LGC    EQU RT_STEP+N_SB  ; FBD: results of logic blocks (64 bits, sim)
RT_SM     EQU RT_LGC+8      ; system flags %SM0-7 (written before each scan)
RT_DATA_LEN EQU 44+36*8+6+N_SB+8+1  ; cleared by Reset
RT_POU    EQU RT+RT_DATA_LEN        ; code address of each POU slot (8 words)
RT_LBL    EQU RT_POU+16             ; compiler label table (32 x 10 bytes)
RT_PSTK   EQU RT_LBL+320            ; "(" stack: 8 x 4 bytes
RT_CSTK   EQU RT_PSTK+32            ; call stack: 8 x 2 bytes
RT_MON    EQU RT_CSTK+16            ; monitor cache (sim.asm)
RT_FREE   EQU RT_MON+19*6
; work buffers (not part of the code image)
rec_buf   EQU RT_FREE           ; 72  line record being built
il_out    EQU rec_buf+72        ; 64  output of il_check
cp_text   EQU il_out+64         ; 64  compiler: current line
FMT_BUF   EQU cp_text           ;     (editors: formatted operand label)
FB_INFOB  EQU rec_buf           ;     (FBD editor: status bar text)
rd_m      EQU cp_text+64        ; 11  row drawing: mnemonic / name
rd_o      EQU rd_m+11           ; 64  row drawing: operand / address
rd_c      EQU rd_o+64           ; 64  row drawing: comment
popup_buf EQU rd_c+64           ; 80  popup text
st_buf    EQU popup_buf+80      ; 60  status bar text
st_last   EQU st_buf+60         ; 24  status bar: last right text
st_llast  EQU st_last+24        ; 60  status bar: last left text
RT_FRC    EQU st_llast+60       ; WT_MAX x 5 forced values of the watch list
WD_EXT    EQU RT_FRC+WT_MAX*5   ; 9  compare / arithmetic: operands from wexpr.asm
WD_LINK   EQU WD_EXT+9          ; 1  1: wx_edit does not ask A (FBD chaining)
WD_TEXT   EQU il_out            ;     (its expression text)
ms_on     EQU WD_EXT+10       ; Kempston mouse (mouse.asm): 1 = on
ms_x      EQU ms_on+1         ;   pointer x (0-255)
ms_y      EQU ms_on+2         ;   pointer y (0-191)
ms_lx     EQU ms_on+3         ;   last X / Y counters, buttons
ms_ly     EQU ms_on+4
ms_b      EQU ms_on+5
ms_vis    EQU ms_on+6         ;   1: the pointer is drawn at ms_dx / ms_dy
ms_dx     EQU ms_on+7
ms_dy     EQU ms_on+8
ms_nx     EQU ms_on+9         ;   (new position while moving)
ms_ny     EQU ms_on+10
ms_cx     EQU ms_on+11        ;   the last click: position, button (1 L, 2 R)
ms_cy     EQU ms_on+12
ms_btn    EQU ms_on+13
ms_menu   EQU ms_on+14        ;   0xFF, or the menu title clicked
ur_on     EQU ms_on+15        ; UR-4 interface (ur4.asm): 1 = on
menu_x    EQU ms_on+16        ; menu.asm: x of each title (MENU_N)
menu_w    EQU menu_x+MENU_N   ;   width of each title (must follow menu_x)
RT_END    EQU menu_w+MENU_N
        ASSERT RT_END <= PROJ

VM_MB     EQU 1
VM_MW     EQU 2
VM_MIB    EQU 3
VM_MII    EQU 4
VM_MBY    EQU 6             ; BYTE: arg = address (the byte, read as 0-255)
VM_N      EQU 0x80

OP_END    EQU 0
OP_LD     EQU 1
OP_ST     EQU 2
OP_S      EQU 3
OP_R      EQU 4
OP_AND    EQU 5
OP_OR     EQU 6
OP_XOR    EQU 7
OP_ADD    EQU 8
OP_SUB    EQU 9
OP_MUL    EQU 10
OP_DIV    EQU 11
OP_MOD    EQU 12
OP_GT     EQU 13
OP_GE     EQU 14
OP_EQ     EQU 15
OP_NE     EQU 16
OP_LE     EQU 17
OP_LT     EQU 18
OP_NOT    EQU 19
OP_PUSH   EQU 20
OP_POP    EQU 21
OP_JMP    EQU 22
OP_JMPC   EQU 23
OP_JMPCN  EQU 24
OP_CALFB  EQU 25
OP_CALL   EQU 26
OP_RET    EQU 27
OP_RETC   EQU 28
OP_RETCN  EQU 29
OP_LDT    EQU 30
OP_STT    EQU 31
VM_MAXOPS EQU 30000         ; watchdog: instructions per scan

; ---- vm_reset: clears all PLC data
vm_reset:
        ld a,1
        ld (vm_first),a
        xor a
        ld (vm_smc),a
        ld hl,RT_SW
        ld bc,N_SW*2
        call memset
        call lv_reset
        xor a
        ld hl,RT
        ld bc,RT_DATA_LEN
        jp memset

; ---- vm_scan: runs MAIN once. NC = ok, C = error (vm_err = message)
;      The system flags are updated before the scan; SM0 is on in the
;      first scan after a reset only.
vm_scan:
        call vm_sm_upd
        call vm_sw_upd
        call vm_force
        call vm_scan0
        push af
        call vm_force           ; (forced outputs stay)
        xor a
        ld (vm_first),a
        pop af
        ret

; vm_sm_upd: RT_SM = SM0 first scan, SM1 TRUE, SM2 FALSE, SM3 10 Hz, SM4 5 Hz,
;      SM5 2 Hz, SM6 1 Hz, SM7 0.5 Hz (from a 0-99 tick counter + vm_dt)
vm_sm_upd:
        ld a,(vm_dt)
        ld b,a
        ld a,(vm_smc)
        add a,b
.m:     cp 100
        jr c,.k
        sub 100
        jr .m
.k:     ld (vm_smc),a
        ld c,a
        ld b,0x02               ; SM1
        ld a,(vm_first)
        or a
        jr z,.f
        set 0,b
.f:     ld a,c                  ; 10 Hz
        ld d,5
        call .mod
        cp 3
        jr nc,.n3
        set 3,b
.n3:    ld a,c                  ; 5 Hz
        ld d,10
        call .mod
        cp 5
        jr nc,.n4
        set 4,b
.n4:    ld a,c                  ; 2 Hz
        ld d,25
        call .mod
        cp 13
        jr nc,.n5
        set 5,b
.n5:    ld a,c                  ; 1 Hz
        ld d,50
        call .mod
        cp 25
        jr nc,.n6
        set 6,b
.n6:    ld a,c                  ; 0.5 Hz
        cp 50
        jr nc,.n7
        set 7,b
.n7:    ld a,b
        ld (RT_SM),a
        ret
.mod:   sub d
        jr nc,.mod
        add a,d
        ret

; vm_sw_upd: %SW0 = vm_dt (the time since the last scan), %SW1 its maximum,
;      %SW2 its minimum since Reset
vm_sw_upd:
        ld hl,(vm_dt)
        ld (RT_SW),hl
        ex de,hl                ; DE = last
        ld hl,(RT_SW+2)
        or a
        sbc hl,de
        jr nc,.nmax
        ld (RT_SW+2),de
.nmax:  ld hl,(RT_SW+4)
        ld a,h
        or l
        jr z,.min               ; 0: not set yet
        sbc hl,de               ; (C clear from "or l")
        ret c
        ret z
.min:   ld (RT_SW+4),de
        ret

; ---- vm_force: applies the forced values (RT_FRC): [kind][addr][x][y]
;      kind 1: bit, x = mask, y = 0 / 1; kind 2: word = x + 256*y
vm_force:
        ld hl,RT_FRC
        ld de,5
        ld b,WT_MAX
.l:     ld a,(hl)
        or a
        jr nz,.f
.n:     add hl,de
        djnz .l
        ret
.f:
        push bc
        push hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        cp 2
        jr z,.w
        ld c,(hl)               ; mask
        inc hl
        ld a,(hl)
        ex de,hl
        or a
        ld a,c
        jr z,.clr
        di                      ; (called by the watch page too: the PLC task
        or (hl)                 ; must not come in between)
        ld (hl),a
        ei
        jr .d
.clr:   cpl
        di
        and (hl)
        ld (hl),a
        ei
        jr .d
.w:     ld a,(hl)
        inc hl
        ld c,(hl)
        ex de,hl
        ld (hl),a
        inc hl
        ld (hl),c
.d:     pop hl
        pop bc
        ld de,5
        jr .n

vm_first: db 1
vm_smc:   db 0

; ---- the interpreter. vm_link (called by il_compile) turns the bytecode
;      [op][mode][arg lo][arg hi][arg3] into [handler lo][handler hi][arg lo]
;      [arg hi][x], so an instruction is dispatched by a jump to its handler.
;      x: hot handlers (vm_hot): the bit mask; others: bit 7 = N, bits 4-6 =
;      mode, bits 0-2 = bit number; CALL: the POU slot, CALFB: the FB type.
;      Between the instructions HL = next instruction, BC = CR, A = its type
;      (0 BOOL, 1 INT); a handler starts with DE = its argument.
        MACRO NEXT
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ex de,hl
        jp (hl)
        ENDM

VM_OPS0 EQU 3*65536-VM_MAXOPS*5 ; vm_ops: counts up to 3 * 65536 bytes of code

vm_scan0:
        ld (vm_sp),sp
        xor a
        ld (vm_csp),a
        ld (vm_psp),a
        ld a,VM_OPS0>>16
        ld (vm_ops+2),a
        ld hl,VM_OPS0&0xFFFF
        ld (vm_ops),hl
        ld bc,0
        xor a
        ld hl,(RT_POU)
vm_next:
        NEXT

vm_fail:
        ld (vm_err),hl
        ld sp,(vm_sp)
        scf
        ret

; ---- hot handlers: bits
vm_movb:                        ; LD bit, ST bit (the ST follows, see vm_link)
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        and (hl)
        inc hl
        inc hl
        inc hl
        ld bc,0
        jr z,vm_stb1
        inc c
        xor a
        jr vm_stb1
vm_ldb: ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        and (hl)
        inc hl
        ld bc,0
        jr z,.z
        inc c
        xor a
.z:     NEXT
vm_ldnb:
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        and (hl)
        inc hl
        ld bc,1
        jr z,.z
        dec c
        xor a
.z:     NEXT
vm_stb: ex de,hl
vm_stb1:
        ex af,af'
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        bit 0,c
        jr z,vm_clrb
vm_setb:
        ld a,(de)
        or (hl)
        ld (de),a
        inc hl
        ex af,af'
        NEXT
vm_clrb:
        ld a,(hl)
        cpl
        ex de,hl
        and (hl)
        ld (hl),a
        ex de,hl
        inc hl
        ex af,af'
        NEXT
vm_stbl:                        ; ST bit, then LD of the same bit
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,c
        ld bc,0
        rrca
        jr nc,.c
        inc c
        ld a,(de)
        or (hl)
        jr .s
.c:     ld a,(hl)
        cpl
        ex de,hl
        and (hl)
        ex de,hl
.s:     ld (de),a
        ld de,6
        add hl,de
        xor a
        NEXT
vm_sb:  ex de,hl
        ex af,af'
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,b
        or c
        jr nz,vm_setb
vm_nob: inc hl
        ex af,af'
        NEXT
vm_rb:  ex de,hl
        ex af,af'
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,b
        or c
        jr nz,vm_clrb
        jr vm_nob
vm_andb:
        call vm_bit
        jr z,vm_and0
vm_and1:
        ld b,0
        ld a,c
        and 1
        ld c,a
        ex af,af'
        NEXT
vm_andnb:
        call vm_bit
        jr z,vm_and1
vm_and0:
        ld bc,0
        ex af,af'
        NEXT
vm_orb: call vm_bit
        jr z,vm_or0
vm_or1: set 0,c
vm_or0: ex af,af'
        NEXT
vm_ornb:
        call vm_bit
        jr z,vm_or1
        jr vm_or0
; vm_bit: Z = the bit argument is 0 (the type of the CR in A')
vm_bit: ex af,af'
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        and (hl)
        inc hl
        ret

; ---- hot handlers: words, constants
vm_ldw: ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        ld c,a
        inc de
        ld a,(de)
        ld b,a
        inc hl
        ld a,1
        NEXT
vm_ldi: ld a,1
        jr vm_ldc
vm_ldib:                        ; (BOOL constant: the high byte is 0)
        xor a
vm_ldc: ex de,hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        inc hl
        NEXT
vm_stw: ex de,hl
        ex af,af'
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        inc hl
        ld a,c
        ld (de),a
        inc de
        ld a,b
        ld (de),a
        ex af,af'
        NEXT

; ---- vm_get: any operand (x: N, mode, bit) -> DE, A = its type, HL = next
;      instruction; the type of the CR in A'
vm_get: ex af,af'
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
        ex de,hl
        ld d,a
        and 0x70
        cp VM_MW*16
        jr z,.mw
        jr c,.mb
        cp VM_MII*16
        jr z,.int
        jr c,.mib
        ld l,(hl)               ; BYTE
        ld h,0
.int:   ld a,1
        jr .neg
.mw:    ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jr .int
.mb:    ld a,d
        and 7
        ld e,a
        ld a,(hl)
        inc e
.r:     dec e
        jr z,.x
        rrca
        jr .r
.x:     and 1
        ld l,a
.mib:   ld h,0
        xor a
.neg:   bit 7,d
        call nz,vm_cpl
        ex de,hl
        pop hl
        ret

; vm_cpl: HL = NOT HL (A = type: BOOL bit 0, INT all bits; keeps A)
vm_cpl: or a
        jr nz,.i
        ld a,l
        xor 1
        ld l,a
        xor a
        ret
.i:     ld a,h
        cpl
        ld h,a
        ld a,l
        cpl
        ld l,a
        ld a,1
        ret

; ---- operations with any operand: every handler starts with "call vm_get";
;      vm_pop enters behind it (handler + 3)
vm_ld:  call vm_get
        ld b,d
        ld c,e
        jp vm_next
vm_and: call vm_get
        ld a,c
        and e
        ld c,a
        ld a,b
        and d
        jr vm_log
vm_or:  call vm_get
        ld a,c
        or e
        ld c,a
        ld a,b
        or d
        jr vm_log
vm_xor: call vm_get
        ld a,c
        xor e
        ld c,a
        ld a,b
        xor d
vm_log: ld b,a
        ex af,af'
        jp vm_next
vm_add: call vm_get
        ex de,hl
        add hl,bc
        ex de,hl
vm_intd:
        ld b,d
        ld c,e
        ld a,1
        jp vm_next
vm_sub: call vm_get
        ld a,c
        sub e
        ld c,a
        ld a,b
        sbc a,d
        ld b,a
        ld a,1
        jp vm_next
vm_mul: call vm_get
        push hl
        ld h,b
        ld l,c
        call mul16
        ex de,hl
        pop hl
        jr vm_intd
vm_div: call vm_get
        push hl
        ld h,b
        ld l,c
        call div16s
        ex de,hl
        pop hl
        jr vm_intd
vm_mod: call vm_get
        push hl
        ld h,b
        ld l,c
        call div16s             ; DE = remainder
        pop hl
        jr vm_intd

vm_gt:  call vm_get
        call vm_cmp
        cp 2
        jr vm_bz
vm_ge:  call vm_get
        call vm_cmp
        cp 1
        jr vm_bnz
vm_eq:  call vm_get
        call vm_cmp
        or a
        jr vm_bz
vm_ne:  call vm_get
        call vm_cmp
        or a
        jr vm_bnz
vm_le:  call vm_get
        call vm_cmp
        cp 2
        jr vm_bnz
vm_lt:  call vm_get
        call vm_cmp
        cp 1
vm_bz:  ld bc,1                 ; CR = (Z) ? TRUE : FALSE
        jr z,vm_bs
        dec c
        jr vm_bs
vm_bnz: ld bc,0
        jr z,vm_bs
        inc c
vm_bs:  xor a
        jp vm_next

; vm_cmp: BC <-> DE signed -> A = 0 equal, 1 less, 2 greater (keeps HL)
vm_cmp: push hl
        ld h,b
        ld l,c
        or a
        sbc hl,de
        pop hl
        ld a,0
        ret z
        ld a,1
        jp pe,.ovf
        ret m
        inc a
        ret
.ovf:   ret p
        inc a
        ret

vm_ldt: call vm_get             ; (MOVE: the CR stays)
        ld (vm_tval),de
        ex af,af'
        jp vm_next

; ---- stores to any operand (STN, BYTE, step flags)
vm_stt: push af
        push bc
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld bc,(vm_tval)
        jr vm_stx
vm_st:  push af
        push bc
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        bit 7,(hl)
        jr z,vm_stx
        push hl                 ; STN
        ld h,b
        ld l,c
        call vm_cpl
        ld b,h
        ld c,l
        pop hl
vm_stx: ld a,(hl)
        inc hl
        call vm_put
vm_stq: pop bc
        pop af
        jp vm_next
vm_s:   push af
        push bc
        ld a,b
        or c
        ld bc,1
        jr vm_sr
vm_r:   push af
        push bc
        ld a,b
        or c
        ld bc,0
vm_sr:  ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        jr nz,vm_stx
        inc hl
        jr vm_stq

; vm_put: BC = value -> address DE, A = x (mode, bit); keeps HL. The writes
;      are indivisible (the watch page writes while the PLC task runs), the
;      DI is shorter than the interrupt pulse, so no interrupt is lost
vm_put: push af
        and 0x70
        cp VM_MW*16
        jr z,vm_put_w
        jr nc,vm_put_b
        pop af
        and 7
        inc a
        ld b,a
        ld a,0x80
.r:     rlca
        djnz .r
vm_putm:                        ; A = mask, C = value, DE = address
        bit 0,c
        jr z,.clr
        ld b,a
        ld a,e                  ; step flag byte: only this bit stays set
        sub low RT_STEP
        cp N_SB
        jr nc,.set
        ld a,d
        cp high RT_STEP
        jr nz,.set
        ld a,b
        ld (de),a
        ret
        ASSERT high RT_STEP == high (RT_STEP+N_SB-1)
.set:   ex de,hl
        ld a,b
        di
        or (hl)
        ld (hl),a
        ei
        ex de,hl
        ret
.clr:   ex de,hl
        cpl
        di
        and (hl)
        ld (hl),a
        ei
        ex de,hl
        ret
vm_put_w:
        pop af
vm_putw:
        ex de,hl
        di
        ld (hl),c
        inc hl
        ld (hl),b
        ei
        ex de,hl
        ret
vm_put_b:
        pop af
vm_putb:                        ; BYTE: the low byte only (wraps at 256)
        ld a,c
        ld (de),a
        ret

; ---- vm_poke: A = mode (VM_MB / VM_MBY / VM_MW), HL = address, C = bit
;      mask, DE = value -> written once (watch page; BCALL: LV_BASE too)
vm_poke:
        ex de,hl
        cp VM_MW
        ld a,c
        ld b,h
        ld c,l
        jr z,vm_putw
        jr nc,vm_putb
        jr vm_putm

vm_not: ld h,b
        ld l,c
        call vm_cpl
        ld b,h
        ld c,l
        jr vm_skip

; ---- "(" : the PUSH instruction (argument = where vm_pop enters the pending
;      operation, x: N) + CR on the stack: [arg address | type << 11][CR]
vm_push:
        push af
        rlca
        rlca
        rlca
        or d
        ld d,a
        ld a,(vm_psp)
        cp 8*4
        ld hl,err_vm_paren
        jp nc,vm_fail
        add a,4
        ld (vm_psp),a
        add a,low (RT_PSTK-4)
        ld l,a
        adc a,high (RT_PSTK-4)
        sub l
        ld h,a
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),c
        inc hl
        ld (hl),b
        res 3,d
        pop af
vm_skip:                        ; DE = argument -> the next instruction
        ld hl,3
        add hl,de
        NEXT

; ---- ")" : CR = saved CR <op> CR
vm_pop: ex af,af'               ; (A' = type of the CR, the operand)
        ld hl,3
        add hl,de
        push hl
        ld a,(vm_psp)
        sub 4
        ld hl,err_vm_paren
        jp c,vm_fail
        ld (vm_psp),a
        add a,low RT_PSTK
        ld l,a
        adc a,high RT_PSTK
        sub l
        ld h,a
        push bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)               ; saved CR
        inc hl
        ld b,(hl)
        ld a,d
        res 3,d
        and 8
        rrca
        rrca
        rrca
        ex af,af'               ; A = type of the operand, A' = saved type
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        bit 7,(hl)
        pop hl                  ; the operand
        call nz,vm_cpl
        ex de,hl
        ex (sp),hl              ; HL = next instruction
        ret                     ; -> the operation behind its vm_get

; ---- jumps
vm_jmpc:
        ld l,a
        ld a,b
        or c
        ld a,l
        jr z,vm_skip
vm_jmp: ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        or a
        sbc hl,de               ; backwards: the watchdog
        jr c,.f
        inc hl
        inc hl
        call vm_wd
.f:     ex de,hl
        NEXT
vm_jmpcn:
        ld l,a
        ld a,b
        or c
        ld a,l
        jr nz,vm_skip
        jr vm_jmp

; vm_wd: HL = bytes of code done -> error after VM_MAXOPS instructions in one
;      scan (counted at backward jumps and returns; keeps A, BC, DE)
vm_wd:  push de
        ld de,(vm_ops)
        add hl,de
        ld (vm_ops),hl
        pop de
        ret nc
        push af
        ld a,(vm_ops+2)
        inc a
        ld (vm_ops+2),a
        cp 3
        ld hl,err_vm_wd
        jp z,vm_fail
        pop af
        ret

vm_call:                        ; argument = the code of the POU
        push af
        ld a,(vm_csp)
        cp 8*2
        ld hl,err_vm_depth
        jp nc,vm_fail
        add a,2
        ld (vm_csp),a
        add a,low (RT_CSTK-2)
        ld l,a
        adc a,high (RT_CSTK-2)
        sub l
        ld h,a
        ld (hl),e
        inc hl
        ld (hl),d
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        pop af
        jp vm_next

vm_retc:
        ld l,a
        ld a,b
        or c
        ld a,l
        jp z,vm_skip
        jr vm_ret
vm_retcn:
        ld l,a
        ld a,b
        or c
        ld a,l
        jp nz,vm_skip
vm_ret: push af
        ld a,(vm_csp)
        sub 2
        jr c,.end
        ld (vm_csp),a
        add a,low RT_CSTK
        ld l,a
        adc a,high RT_CSTK
        sub l
        ld h,a
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a                  ; HL = the argument of the CALL
        push hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ex de,hl
        or a
        sbc hl,de               ; the length of the POU
        call vm_wd
        pop de
        pop af
        jp vm_skip
.end:   pop af
        or a                    ; end of MAIN: scan finished (NC)
        ret

vm_calfb:
        push af
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
        ex de,hl
        call fb_exec
        pop hl
        pop af
        jp vm_next

; ---- vm_link: the bytecode BCODE - cp_pc for the interpreter (NC)
vm_link:
        ld ix,BCODE
.l:     push ix
        pop hl
        ld de,(cp_pc)
        or a
        sbc hl,de
        ret nc
        ld a,(ix+0)
        call .entry
        push hl                 ; the handler for any operand
        ld a,(ix+0)
        and 0x3F
        cp OP_PUSH
        jp z,.push
        cp OP_CALFB
        jp z,.x
        cp OP_CALL
        jp z,.call
        ld a,(ix+1)
        cp VM_MB
        jr nz,.hot
        ld a,(ix+0)             ; ST / S of a step flag: vm_st / vm_s
        and 0x3E
        cp OP_ST
        jr nz,.hot
        push ix
        pop hl
        call .step
        jr c,.any
.hot:   ld hl,vm_hot            ; one of the hot handlers?
        ld b,VM_NHOT
.h:     ld a,(hl)
        inc hl
        cp (ix+0)
        jr nz,.hn
        ld a,(hl)
        cp (ix+1)
        jr z,.hf
.hn:    inc hl
        inc hl
        inc hl
        djnz .h
.any:   ld a,(ix+4)             ; no: x = N, mode, bit number
        ld b,-1
.b:     inc b
        rrca
        jr c,.bd
        bit 3,b
        jr z,.b
        ld b,0
.bd:    ld a,(ix+1)
        rlca
        rlca
        rlca
        rlca
        or b
        ld b,a
        ld a,(ix+0)
        and VM_N
        or b
        jp .sx
.hf:    inc hl
        pop de
        ld e,(hl)
        inc hl
        ld d,(hl)
        push de
        ld a,(ix+6)             ; pairs with one handler (the second
        dec a                   ; instruction stays, a label may be there):
        jp nz,.set
        ld a,(ix+1)
        dec a
        jp nz,.set
        ASSERT VM_MB == 1
        ld a,(ix+0)
        cp OP_ST
        jr nz,.nst
        ld a,(ix+5)             ; ST bit + LD of the same bit
        cp OP_LD
        jr nz,.set
        call .same
        jr nz,.set
        pop de
        ld de,vm_stbl
        push de
        jr .set
.nst:   cp OP_LD                ; LD bit + ST bit (if not followed by its LD)
        jr nz,.set
        ld a,(ix+5)
        cp OP_ST
        jr nz,.set
        ld a,(ix+10)
        cp OP_LD
        jr nz,.mv
        ld a,(ix+11)
        dec a
        jr nz,.mv
        ld de,5
        add ix,de
        call .same
        ld de,-5
        add ix,de
        jr z,.set
.mv:
        push ix
        pop hl
        ld de,5
        add hl,de
        call .step
        jr c,.set
        pop de
        ld de,vm_movb
        push de
        jr .set
.push:  ld a,(ix+1)             ; the pending operation
        call .entry
        inc hl
        inc hl
        inc hl
        ld (ix+2),l
        ld (ix+3),h
        ld a,(ix+1)
        jr .sx
.call:  ld a,(ix+1)             ; the code of the POU
        add a,a
        ld l,a
        ld h,0
        ld de,RT_POU
        add hl,de
        ld a,(hl)
        ld (ix+2),a
        inc hl
        ld a,(hl)
        ld (ix+3),a
.x:     ld a,(ix+1)
.sx:    ld (ix+4),a
.set:   pop de
        ld (ix+0),e
        ld (ix+1),d
        ld de,5
        add ix,de
        jp .l
; .same: Z = this and the next instruction have the same bit
.same:  ld a,(ix+2)
        cp (ix+7)
        ret nz
        ld a,(ix+3)
        cp (ix+8)
        ret nz
        ld a,(ix+4)
        cp (ix+9)
        ret
; .step: HL = instruction -> C: its address is a step flag byte
.step:  inc hl
        inc hl
        ld a,(hl)
        sub low RT_STEP
        cp N_SB
        ret nc
        inc hl
        ld a,(hl)
        cp high RT_STEP
        scf
        ret z
        ccf
        ret
; .entry: A = op -> HL = its handler
.entry: and 0x3F
        add a,a
        ld l,a
        ld h,0
        ld de,vm_tab
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret

vm_tab: dw vm_ret,vm_ld,vm_st,vm_s,vm_r,vm_and,vm_or,vm_xor
        dw vm_add,vm_sub,vm_mul,vm_div,vm_mod
        dw vm_gt,vm_ge,vm_eq,vm_ne,vm_le,vm_lt
        dw vm_not,vm_push,vm_pop,vm_jmp,vm_jmpc,vm_jmpcn
        dw vm_calfb,vm_call,vm_ret,vm_retc,vm_retcn,vm_ldt,vm_stt
        MACRO HOT op, mode, h
        db op,mode
        dw h
        ENDM
vm_hot: HOT OP_LD,VM_MB,vm_ldb
        HOT OP_LD|VM_N,VM_MB,vm_ldnb
        HOT OP_ST,VM_MB,vm_stb
        HOT OP_S,VM_MB,vm_sb
        HOT OP_R,VM_MB,vm_rb
        HOT OP_AND,VM_MB,vm_andb
        HOT OP_AND|VM_N,VM_MB,vm_andnb
        HOT OP_OR,VM_MB,vm_orb
        HOT OP_OR|VM_N,VM_MB,vm_ornb
        HOT OP_LD,VM_MW,vm_ldw
        HOT OP_LD,VM_MII,vm_ldi
        HOT OP_LD,VM_MIB,vm_ldib
        HOT OP_ST,VM_MW,vm_stw
VM_NHOT EQU ($-vm_hot)/4

; ---- div16s: HL / DE signed -> HL quotient, DE remainder (sign of dividend); /0 -> 0
div16s:
        ld a,d
        or e
        jr nz,.nz
        ld hl,0
        ld de,0
        ret
.nz:    ld a,h
        ld (ds_sr),a            ; sign of remainder
        xor d
        ld (ds_sq),a            ; sign of quotient
        bit 7,h
        call nz,neg_hl
        bit 7,d
        jr z,.dp
        ex de,hl
        call neg_hl
        ex de,hl
.dp:    call div16u
        ld a,(ds_sq)
        bit 7,a
        call nz,neg_hl
        ld a,(ds_sr)
        bit 7,a
        ret z
        ex de,hl
        call neg_hl
        ex de,hl
        ret

; ============================================================
; standard function blocks. Instance = 8 bytes:
;   +0 flags, +2 PT/PV (word), +4 ET/CV (word)
; ============================================================
; ---- fb_exec: A = FB type, HL = instance
fb_exec:
        push hl
        pop ix
        ld hl,.tab
        jp jump_table
.tab:   dw fb_ton,fb_tof,fb_tp,fb_ctu,fb_ctd,fb_rtrig,fb_ftrig,fb_sr,fb_rs

; timers: flags bit0 IN, bit1 Q, bit2 previous IN, bit3 running
; ET += dt, limited to PT. Z flag on return: ET < PT
fb_et_inc:
        ld l,(ix+4)
        ld h,(ix+5)
        ld de,(vm_dt)
        add hl,de
        ld e,(ix+2)
        ld d,(ix+3)
        or a
        sbc hl,de
        jr nc,.lim
        add hl,de
        ld (ix+4),l
        ld (ix+5),h
        or 1                    ; NZ: still running
        ret
.lim:   ld (ix+4),e
        ld (ix+5),d
        xor a                   ; Z: elapsed
        ret

fb_ton: bit 0,(ix+0)
        jr z,.off
        call fb_et_inc
        jr nz,.q0
        set 1,(ix+0)
        ret
.off:   xor a
        ld (ix+4),a
        ld (ix+5),a
.q0:    res 1,(ix+0)
        ret

fb_tof: bit 0,(ix+0)
        jr z,.off
        set 1,(ix+0)
        xor a
        ld (ix+4),a
        ld (ix+5),a
        ret
.off:   bit 1,(ix+0)
        ret z
        call fb_et_inc
        ret nz
        res 1,(ix+0)
        ret

fb_tp:  bit 3,(ix+0)
        jr nz,.run
        bit 0,(ix+0)            ; rising edge starts the pulse
        jr z,.idle
        bit 2,(ix+0)
        jr nz,.idle
        set 3,(ix+0)
        xor a
        ld (ix+4),a
        ld (ix+5),a
.run:   call fb_et_inc
        jr nz,.on
        res 3,(ix+0)
        jr .idle
.on:    set 1,(ix+0)
        jr .prev
.idle:  res 1,(ix+0)
        bit 0,(ix+0)
        jr nz,.prev
        xor a
        ld (ix+4),a
        ld (ix+5),a
.prev:  res 2,(ix+0)
        bit 0,(ix+0)
        ret z
        set 2,(ix+0)
        ret

; counters: bit0 CU/CD, bit1 R/LD, bit2 Q, bit3 previous CU/CD
fb_ctu: bit 1,(ix+0)
        jr z,.nr
        xor a
        ld (ix+4),a
        ld (ix+5),a
        jr .q
.nr:    call fb_edge
        jr z,.q
        ld l,(ix+4)
        ld h,(ix+5)
        ld de,0x7FFF
        or a
        sbc hl,de
        jr z,.q
        add hl,de
        inc hl
        ld (ix+4),l
        ld (ix+5),h
.q:     call fb_prev
        ; Q = CV >= PV
        ld l,(ix+4)
        ld h,(ix+5)
        ld e,(ix+2)
        ld d,(ix+3)
        call cmp_s16            ; C = HL < DE
        res 2,(ix+0)
        ret c
        set 2,(ix+0)
        ret

fb_ctd: bit 1,(ix+0)
        jr z,.nl
        ld a,(ix+2)
        ld (ix+4),a
        ld a,(ix+3)
        ld (ix+5),a
        jr .q
.nl:    call fb_edge
        jr z,.q
        ld l,(ix+4)
        ld h,(ix+5)
        ld de,0x8000
        or a
        sbc hl,de
        jr z,.q
        add hl,de
        dec hl
        ld (ix+4),l
        ld (ix+5),h
.q:     call fb_prev
        ; Q = CV <= 0
        ld l,(ix+4)
        ld h,(ix+5)
        res 2,(ix+0)
        bit 7,h
        jr nz,.q1
        ld a,h
        or l
        ret nz
.q1:    set 2,(ix+0)
        ret

; NZ if bit0 rose (bit0 = 1, bit3 = 0)
fb_edge:
        bit 0,(ix+0)
        ret z
        bit 3,(ix+0)
        jr z,.r
        xor a
        ret
.r:     or 1
        ret
; bit3 = bit0
fb_prev:
        res 3,(ix+0)
        bit 0,(ix+0)
        ret z
        set 3,(ix+0)
        ret

; triggers: bit0 CLK, bit1 Q, bit2 previous CLK
fb_rtrig:
        res 1,(ix+0)
        bit 0,(ix+0)
        jr z,.m
        bit 2,(ix+0)
        jr nz,.m
        set 1,(ix+0)
.m:     jr fb_trig_mem
fb_ftrig:
        res 1,(ix+0)
        bit 0,(ix+0)
        jr nz,fb_trig_mem
        bit 2,(ix+0)
        jr z,fb_trig_mem
        set 1,(ix+0)
fb_trig_mem:
        res 2,(ix+0)
        bit 0,(ix+0)
        ret z
        set 2,(ix+0)
        ret

; bistables: bit0 S1/S, bit1 R/R1, bit2 Q1
fb_sr:  bit 0,(ix+0)            ; set dominant
        jr nz,.set
        bit 1,(ix+0)
        ret z
        res 2,(ix+0)
        ret
.set:   set 2,(ix+0)
        ret
fb_rs:  bit 1,(ix+0)            ; reset dominant
        jr nz,.res
        bit 0,(ix+0)
        ret z
        set 2,(ix+0)
        ret
.res:   res 2,(ix+0)
        ret

; ---- cmp_s16: HL, DE signed -> C if HL < DE
cmp_s16:
        ld a,h
        xor d
        jp m,.diff
        or a
        sbc hl,de
        ret
.diff:  bit 7,h                 ; different signs: negative one is smaller
        scf
        ret nz
        or a
        ret



vm_sp:    dw 0
vm_tval:  dw 0
vm_ops:   ds 3              ; watchdog (24 bits)
vm_csp:   db 0
vm_psp:   db 0
ds_sq:    db 0
ds_sr:    db 0
