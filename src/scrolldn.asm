; ============================================================
; scrolldn.asm - scr_vscr (scroll.asm), content down: B = first row, C = rows
; ============================================================
scr_vsdn:
        ld a,b                  ; from the bottom, runs of up to 7 rows
        add a,c                 ; whose pixel lines are contiguous
        dec a
        ld e,a                  ; E = target row, C = rows left -> D = run
        dec c
        push de
        push bc
.d:     ld a,e
        and 7
        jr nz,.d1
        inc a                   ; (the source is in the third above: 1 row)
.d1:    cp c
        jr c,.d2
        ld a,c
.d2:    ld d,a
        push bc
        push de
        rrca
        rrca
        rrca
        ld (.sz+1),a
        ld b,e
        ld c,31                 ; (backwards: from the last cell)
        call pix_addr
        push hl
        dec b
        call pix_addr
        pop de
        ld a,8
.ln:    push hl
        push de
        ld b,0
.sz:    ld c,0
        call vs_lddr
        pop de
        pop hl
        inc h
        inc d
        dec a
        jr nz,.ln
        pop de
        pop bc
        ld a,e
        sub d
        ld e,a
        ld a,c
        sub d
        ld c,a
        jr nz,.d
        pop bc                  ; the attributes at once
        pop de
        push bc
        ld b,e
        ld c,31
        call attr_addr
        ex de,hl
        pop bc
        call vs_x32
        ld hl,-32
        add hl,de
        call vs_lddr
        ld a,1
        or a
        ret
; vs_x32: C -> BC = C * 32 (destroys HL)
vs_x32: ld l,c
        ld h,0
    DUP 5
        add hl,hl
    EDUP
        ld b,h
        ld c,l
        ret
