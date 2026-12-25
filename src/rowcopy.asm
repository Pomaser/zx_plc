; scr_rowcp: character row D -> row E (8 pixel lines + attributes; keeps BC, DE)
scr_rowcp:
        push bc
        push de
        ld c,0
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
        call ldi32
        pop de
        pop hl
        inc h
        inc d
        dec a
        jr nz,.l
        pop de
        push de
        ld c,0
        ld b,d
        call attr_addr
        push hl
        ld b,e
        call attr_addr
        ex de,hl
        pop hl
        call ldi32
        pop de
        pop bc
        ret
