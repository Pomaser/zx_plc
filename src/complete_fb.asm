; ============================================================
; complete_fb.asm - ST name completion: the members of an FB instance
;                   (DEMO bank, above the IM2 table)
; ============================================================
; ac_members: the members of the FB instance in ac_pre ("Inst.")
ac_members:
        ld hl,ac_pre
        ld de,ac_lbuf
        call put_str
        dec de
        xor a
        ld (de),a               ; (without the dot)
        ld hl,ac_lbuf
        call op_parse
        ret c
        and AR_MASK
        cp AR_FBI
        ret nz
        ld a,(hl)
        or a
        ret nz
        ld a,c                  ; type = index / 4
        rrca
        rrca
        and 0x3F
        ld (ac_sa),a
        ld l,a                  ; fb_members + type * 20
        ld h,0
        add hl,hl
        add hl,hl
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,fb_members
        add hl,de
        ld (ac_sn),hl
        ld a,(ac_sa)            ; fb_mdesc + type * 5
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,fb_mdesc
        add hl,de
        ld (ac_p),hl
        ld b,5
.m:     push bc
        ld hl,(ac_sn)
        ld a,(hl)
        or a
        jr z,.n
        ld hl,(ac_p)            ; the type: BOOL, TIME (timers) or INT
        ld c,0
        bit 7,(hl)
        jr z,.t
        inc c
        ld a,(ac_sa)
        cp FBT_CTU
        jr c,.t
        inc c
.t:     ld hl,(ac_sn)
        ld a,2
        call ac_add
.n:     ld hl,(ac_sn)
        ld de,4
        add hl,de
        ld (ac_sn),hl
        ld hl,(ac_p)
        inc hl
        ld (ac_p),hl
        pop bc
        djnz .m
        ret
        ASSERT $ > IM2_TAB              ; (not past 0xFFFF)
