; ============================================================
; screen.asm - screen output (clearing, attributes, scrolling)
; ============================================================
; Text is drawn by ptext.asm (the tests have their own 8x8 text).
; ============================================================

; ---- scr_cls: clears the whole screen with attribute cur_attr
scr_cls:
        ld (cls_sp),sp           ; filled downwards by PUSH: an interrupt only
        ld a,(cur_attr)         ; writes below SP, where the fill comes later
        ld h,a
        ld l,a
        ld sp,0x5B00
        ld bc,48*256+3          ; 48 x 16 bytes of attributes
.l:     push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        push hl
        djnz .l
        ld hl,0                 ; then (256 + 120) x 16 bytes of pixels
        dec c
        jr z,.e
        bit 0,c
        jr z,.l
        ld b,120
        jr .l
.e:     ld sp,(cls_sp)           ; the last 128 bytes (nothing for an interrupt
        ld hl,0x4000            ; below them)
        ld de,0x4001
        ld bc,127
        ld (hl),l
        ldir
        ret

; ---- attr_addr: B=row, C=column -> HL attribute address (destroys A)
attr_addr:
        ld a,b
        rrca
        rrca
        rrca
        ld l,a
        and 3
        or 0x58
        ld h,a
        ld a,l
        and 0xE0
        or c
        ld l,a
        ret

; ---- pix_addr: B=row, C=column -> HL address of the 1st pixel line (destroys A)
pix_addr:
        ld a,b
        and 0x18
        or 0x40
        ld h,a
        ld a,b
        and 7
        rrca
        rrca
        rrca
        or c
        ld l,a
        ret

; ---- scr_fill_attr: B=row, C=column, D=length, E=attribute
scr_fill_attr:
        call attr_addr
.l:     ld (hl),e
        inc hl
        dec d
        jr nz,.l
        ret

; ---- cmt_trim: A = screen row of a comment just drawn up to pt_x -> the cells
;      after the text become ATTR_NORMAL (the XOR cursors keep their colour)
cmt_trim:
        ld b,a
        ld a,(pt_x)
        rrca
        rrca
        rrca
        and 31
        inc a
        cp 32
        ret nc
        ld c,a
        ld a,32
        sub c
        ld d,a
        ld e,ATTR_NORMAL
        jp scr_fill_attr

; ldir_f: LDIR in blocks of 32 LDI (BC may be 0; destroys A)
ldir_f: ld a,c
        and 31
        jr z,.z
        push bc
        ld b,0
        ld c,a
        ldir
        pop bc
        ld a,c
        and 0xE0
        ld c,a
.z:     ld a,b
        or c
        ret z
.l:     call ldi32              ; (BC = a multiple of 32, not 0; keeps A)
        jp pe,.l
        ret

cls_sp:    dw 0
cur_attr: db ATTR_NORMAL
