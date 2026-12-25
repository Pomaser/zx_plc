; ============================================================
; scroll.asm - the text rows shifted by one character row (RUN bank)
; ============================================================

; ---- scr_vscr: after a cursor move, A = 0 (else C: redraw all), HL / DE =
;      new / old top line, B = first row, C = rows: a move by one line
;      shifts the rows by one character row (pixels + attributes) instead of
;      a full redraw -> NC, A = -1 / +1 (how the old cursor row moved); C:
;      not one line (redraw all). BCALL (RUN bank, above the bytecode)
scr_vscr:
        or a
        jp nz,.full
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
.cu:    dec c                   ; up: from the top, runs of rows whose pixel
        push bc                 ; lines are contiguous (up to 7 in a third)
        ld e,b
.u:     ld a,e                  ; E = target row, C = rows left -> D = run
        and 7
        ld d,a
        ld a,7
        sub d
        jr nz,.u1
        inc a                   ; (the source is in the next third: 1 row)
.u1:    cp c
        jr c,.u2
        ld a,c
.u2:    ld d,a
        push bc
        rrca
        rrca
        rrca
        ld (.sz+1),a
        ld b,e
        ld c,0
        call pix_addr
        push hl
        ld b,e
        inc b
        call pix_addr
        pop bc
        push de
        ld d,b
        ld e,c
        ld a,8
.ln:    push hl
        push de
        ld b,0
.sz:    ld c,0
        call ldir_f.l
        pop de
        pop hl
        inc h
        inc d
        dec a
        jr nz,.ln
        pop de
        pop bc
        ld a,e
        add a,d
        ld e,a
        ld a,c
        sub d
        ld c,a
        jr nz,.u
        pop bc                  ; the attributes at once
        push bc
        ld c,0
        call attr_addr
        ex de,hl
        pop bc
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld b,h
        ld c,l
        ld hl,32
        add hl,de
        call ldir_f.l
        ld a,0xFF
        or a
        ret
.full:  scf
        ret
