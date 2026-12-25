; ============================================================
; tables.asm - tables read with "add a,l": they must lie within one
;              page together with the width table of font6.asm (next file)
; ============================================================
TB_LEN  EQU 65+20+9+FONT_N
    IF ($ & 0xFF) + TB_LEN > 256
        ALIGN 256
    ENDIF
tables:
; 32 x LDI: called at ldi32+2*n it copies 32-n bytes (scr_rowcp)
ldi32:
        DUP 32
        ldi
        EDUP
        ret
; record lengths - 2 of the LD / FBD elements by type (0: a comment)
ld_lens: db 3,3,3,3,3,3,5,5     ; (6, 7: TON, TOF)
        db 3,3,3,3,5,3,0,3      ; (12: TP, 14: comment)
        db 5,5,8,10             ; CTU, CTD, compare, arithmetic
; 0xFF >> n for n = 0..8
shr_tab:  db 0xFF,0x7F,0x3F,0x1F,0x0F,0x07,0x03,0x01,0x00
