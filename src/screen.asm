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

; ---- scr_vscr: after a cursor move, A = 0 (else C: redraw all), HL / DE =
;      new / old top line, B = first row, C = rows: a move by one line
;      shifts the rows by one character row (pixels + attributes) instead of
;      a full redraw -> NC, A = -1 / +1 (how the old cursor row moved); C:
;      not one line (redraw all)
scr_vscr:
        or a
        jr nz,.full
        sbc hl,de
        inc hl                  ; 2: content up, 0: content down
        ld a,h
        or a
        jr nz,.full
        ld a,l
        cp 2
        jr z,.cu
        or a
        jr nz,.full
        ld a,b                  ; down: from the bottom
        add a,c
        dec a
        ld e,a
        dec a
        ld d,a
        dec c
.dl:    call scr_rowcp
        dec d
        dec e
        dec c
        jr nz,.dl
        ld a,1
        or a
        ret
.cu:    ld e,b                  ; up: from the top
        ld d,b
        inc d
        dec c
.ul:    call scr_rowcp
        inc d
        inc e
        dec c
        jr nz,.ul
        ld a,0xFF
        or a
        ret
.full:  scf
        ret

; scr_rowcp: character row D -> row E (8 pixel lines + attributes; keeps BC, DE)
;      from cell scr_c0 on
scr_rowcp:
        push bc
        push de
        ld a,(scr_c0)
        ld c,a
        add a,a
        add a,ldi32&0xFF
        ld (.pc+1),a
        ld (.ac+1),a
        ld b,d
        call pix_addr
        push hl
        ld b,e
        call pix_addr
        ex de,hl
        pop hl
        ld a,8
.l:     push hl
        push de
.pc:    call ldi32
        pop de
        pop hl
        inc h
        inc d
        dec a
        jr nz,.l
        pop de
        push de
        ld a,(scr_c0)
        ld c,a
        ld b,d
        call attr_addr
        push hl
        ld b,e
        call attr_addr
        ex de,hl
        pop hl
.ac:    call ldi32
        pop de
        pop bc
        ret

scr_c0: db 0                    ; scr_rowcp: first cell copied

cls_sp:    dw 0
cur_attr: db ATTR_NORMAL
