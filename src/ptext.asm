; ============================================================
; ptext.asm - proportional pixel text and pixel span operations
; ============================================================
; pt_x   = pixel x (0-255), pt_row = character row (0-23)
; Text is ORed into the screen (background must be cleared first).
; Char 9 (TAB) moves pt_x to pt_tab.
; pt_skip > 0 draws the glyph shifted up by that many lines,
; pt_down = 1 draws it one line lower.
; ============================================================
PT_TAB  EQU 9
FONT_N  EQU 103            ; glyphs 32..134
CH_LEDOFF EQU 127
CH_LEDON  EQU 128
CH_CHECK  EQU 129
CH_SDESC  EQU 130          ; 130-134: g j p q y with short descenders (status bar)

; ---- pt_putc: A = char (32-126). Preserves BC, DE, HL
pt_putc:
        push hl
        push de
        push bc
        ld e,a
        call pt_set
        ld a,e
        call pt_ch
        pop bc
        pop de
        pop hl
        ret

; pt_set: pt_row, pt_skip, pt_down -> the first line and the line count for
;      pt_ch, patched into its code (keeps DE, HL)
pt_set: ld bc,(pt_skip)         ; C = pt_skip, B = pt_down
        ld a,(pt_row)
        and 0x18
        or 0x41
        sub c
        add a,b
        ld (pt_ch.hi+1),a
        ld a,7
        sub b
        ld (pt_ch.n+1),a
        ld a,(pt_row)
        rrca
        rrca
        rrca
        and 0xE0
        ld (pt_ch.lo+1),a
        ret

; ---- pt_puts: HL = 0-terminated string, HL ends past the 0 (keeps BC, DE)
pt_puts:
        push de
        push bc
        call pt_set
.l:     ld a,(hl)
        inc hl
        or a
        jr z,.e
        push hl
        call pt_ch
        pop hl
        jr .l
.e:     pop bc
        pop de
        ret

; pt_num3: HL = line - 1, A = x -> the line number, 3 digits in a fixed pitch
PT_NPIT EQU 5
pt_num3:
        ld (pn_x),a
        inc hl
        ld de,pn_buf
        call dec3
        call pt_set
        ld hl,pn_buf
.l:     ld a,(pn_x)
        ld (pt_x),a
        add a,PT_NPIT
        ld (pn_x),a
        ld a,(hl)
        or a
        ret z
        push hl
        call pt_ch
        pop hl
        inc hl
        jr .l
pn_x:   db 0
pn_buf: ds 4

pt_chtab:                       ; TAB: on to pt_tab
        cp PT_TAB-32
        ret nz
        ld a,(pt_tab)
        ld (pt_x),a
        ret

; pt_ch: A = char (destroys all). Line 0 of every glyph is empty, so the
;      lines 1-7 are drawn (1-6 with pt_down: the last one does not fit)
pt_ch:  sub 32
        jr c,pt_chtab
        cp FONT_N
        ret nc
        ld c,a
        ld hl,font6_w           ; (the table is within one page)
        add a,l
        ld l,a
        ld b,(hl)               ; B = width
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,font6_g+1
        add hl,de
        ex de,hl                ; DE = glyph line 1
        ld a,(pt_x)
        ld c,a                  ; C = x
        add a,b
        jr nc,.in
        ret nz                  ; past the screen edge
        dec a                   ; ends exactly at x = 256
.in:    ld b,a
        ld a,(pt_xmax)
        cp b
        ret c                   ; past the clipping limit
        ld a,b
        ld (pt_x),a             ; advance cursor
        ld a,c
        rrca
        rrca
        rrca
        and 31
.lo:    or 0                    ; (patched by pt_set)
        ld l,a
.hi:    ld h,0
.n:     ld b,0
        ; fall through

; pt_rows: DE = pixel lines (B of them, max. 5 pixels in the bits 7-3), HL =
;      screen address of the first one, C = x -> ORed at the pixel C & 7
;      (one loop per shift: 0-3 stay in one byte, 4-7 spill into the next)
pt_rows:
        ld a,c
        and 7
        add a,a
        ld (.go+1),a
.go:    jr .t
.t:     jr .s0
        jr .s1
        jr .s2
        jr .s3
        jr .s4
        jr .s5
        jr .s6
        ; 7:
.s7:    ld a,(de)
        inc de
        or a
        jr z,.n7                ; empty line: nothing to draw
        rlca
        ld c,a
        and 0x01
        or (hl)
        ld (hl),a
        inc l
        ld a,c
        and 0xFE
        or (hl)
        ld (hl),a
        dec l
.n7:    inc h
        djnz .s7
        ret
.s0:    ld a,(de)
        inc de
        or (hl)
        ld (hl),a
        inc h
        djnz .s0
        ret
.s1:    ld a,(de)
        inc de
        rrca
        or (hl)
        ld (hl),a
        inc h
        djnz .s1
        ret
.s2:    ld a,(de)
        inc de
        rrca
        rrca
        or (hl)
        ld (hl),a
        inc h
        djnz .s2
        ret
.s3:    ld a,(de)
        inc de
        rrca
        rrca
        rrca
        or (hl)
        ld (hl),a
        inc h
        djnz .s3
        ret
.s4:    ld a,(de)
        inc de
        or a
        jr z,.n4
        rlca
        rlca
        rlca
        rlca
        ld c,a
        and 0x0F
        or (hl)
        ld (hl),a
        inc l
        ld a,c
        and 0xF0
        or (hl)
        ld (hl),a
        dec l
.n4:    inc h
        djnz .s4
        ret
.s5:    ld a,(de)
        inc de
        or a
        jr z,.n5
        rlca
        rlca
        rlca
        ld c,a
        and 0x07
        or (hl)
        ld (hl),a
        inc l
        ld a,c
        and 0xF8
        or (hl)
        ld (hl),a
        dec l
.n5:    inc h
        djnz .s5
        ret
.s6:    ld a,(de)
        inc de
        or a
        jr z,.n6
        rlca
        rlca
        ld c,a
        and 0x03
        or (hl)
        ld (hl),a
        inc l
        ld a,c
        and 0xFC
        or (hl)
        ld (hl),a
        dec l
.n6:    inc h
        djnz .s6
        ret

; ---- pt_width_n: HL = string, A = max chars -> A = width of the first chars
;      preserves BC, DE, HL
pt_width_n:
        push hl
        push bc
        ld c,a
        ld b,0
.l:     ld a,c
        or a
        jr z,.e
        ld a,(hl)
        or a
        jr z,.e
        call pt_charw
        add a,b
        ld b,a
        inc hl
        dec c
        jr .l
.e:     ld a,b
        pop bc
        pop hl
        ret

; ---- pt_puts_r: HL = string, A = right edge x (exclusive) -> right aligned on pt_row
pt_puts_r:
        ld b,a
        call pt_width
        neg
        add a,b
        ld (pt_x),a
        jp pt_puts

; ---- pt_clear_row: B = char row -> clears its 8 pixel lines (attributes kept)
;      by PUSH: an interrupt writes 2 bytes below SP (isr has its own
;      stack), so the first 2 bytes of a line are cleared after it, when SP
;      is in the next one
pt_clear_row:
        ld c,0
        call pix_addr
        ld (pc_sp),sp
        ex de,hl                ; DE = start of the line
        ld hl,32
        add hl,de               ; HL = its end
        ld sp,hl
        ld bc,0
        ld a,8
.l:     push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        push bc
        inc h
        dec a
        jr z,.e
        ld sp,hl
        ex de,hl
        ld (hl),b
        inc l
        ld (hl),b
        dec l
        inc h
        ex de,hl
        jr .l
.e:     ld sp,(pc_sp)
        ex de,hl
        ld (hl),b
        inc l
        ld (hl),b
        ret
pc_sp:  dw 0

; ---- pt_charw: A = char -> A = width in pixels (TAB = 0)
pt_charw:
        sub 32
        jr c,.z
        cp FONT_N
        jr nc,.z
        push hl
        ld hl,font6_w
        add a,l
        ld l,a
        ld a,(hl)
        pop hl
        ret
.z:     xor a
        ret

; ---- pt_width: HL = string (0) -> A = width in pixels (stops at 0 or TAB)
;      preserves BC, DE, HL
pt_width:
        push bc
        push hl
        ld b,0
.l:     ld a,(hl)
        or a
        jr z,.e
        cp PT_TAB
        jr z,.e
        call pt_charw
        add a,b
        ld b,a
        inc hl
        jr .l
.e:     ld a,b
        pop hl
        pop bc
        ret

; ---- px_span: pixel span operation on one character row
;   B = char row, C = x, D = width (px), H = first line (0-7), L = line count,
;   E = operation: PX_SET, PX_CLR, PX_XOR
PX_SET  EQU 0
PX_CLR  EQU 1
PX_XOR  EQU 2
px_span:
        ld a,d
        or a
        ret z
        ld a,l
        ld (ps_cnt),a
        ld a,b                  ; HL = address of the first line, column 0
        and 0x18
        or 0x40
        or h
        ld h,a
        ld a,b
        rrca
        rrca
        rrca
        and 0xE0
        ld l,a
        push hl
        ld a,c
        add a,d
        dec a
        ld d,a                  ; D = last x
        ld a,0xB3               ; the operation: or e / and e / xor e
        dec e
        jp m,.o
        ld a,0xA3
        jr z,.o
        ld a,0xAB
.o:     ld (.op),a
        ld a,c                  ; E = mask of the left byte
        and 7
        call .shr
        ld e,a
        ld a,d                  ; B = mask of the right byte
        and 7
        inc a
        call .shr
        cpl
        ld b,a
        pop hl
        ld a,c
        rrca
        rrca
        rrca
        and 31
        ld c,a
        or l
        ld l,a
        ld a,d
        rrca
        rrca
        rrca
        and 31
        sub c                   ; bytes to the last one
        jr nz,.wide
        ld a,e
        and b
        ld e,a
        jr .col
.wide:  ld c,a
        push bc
        call .col
        pop bc
        inc l
        dec c
        jr z,.last
        push bc                 ; whole bytes between them, line by line
        push hl
        ld a,(ps_cnt)
        ld b,a
        ld a,(.op)
        cp 0xAB
        jr z,.mx
        and 0x10                ; (SET 0xB3: 0xFF, CLR 0xA3: 0)
        ld e,a
        jr z,.ml
        ld e,0xFF
.ml:    push bc
        push hl
        ld b,c
.mb:    ld (hl),e
        inc l
        djnz .mb
        pop hl
        pop bc
        inc h
        djnz .ml
        jr .md
.mx:    push bc
        push hl
        ld b,c
.xb:    ld a,(hl)
        cpl
        ld (hl),a
        inc l
        djnz .xb
        pop hl
        pop bc
        inc h
        djnz .mx
.md:    pop hl
        pop bc
        ld a,l
        add a,c
        ld l,a
.last:  ld e,b
.col:   push hl                 ; one byte column, E = mask
        ld a,(ps_cnt)
        ld b,a
        ld a,(.op)
        cp 0xA3
        jr nz,.c
        ld a,e
        cpl
        ld e,a
.c:     ld a,(hl)
.op:    or e                    ; (patched)
        ld (hl),a
        inc h
        djnz .c
        pop hl
        ret
.shr:   ld hl,shr_tab
        add a,l
        ld l,a
        ld a,(hl)
        ret

pt_x:     db 0
pt_row:   db 0
pt_tab:   db 0
pt_skip:  db 0             ; glyph lines skipped at the top
pt_down:  db 0             ; 1 = glyph drawn one line lower (last line dropped)
pt_xmax:  db 255           ; glyphs ending past this x are not drawn
ps_cnt:   db 0             ; lines

; ---- pt_tiny: HL = text, B = char row, C = x -> small letters (3-4 px wide,
;      pixel lines 2-6) for the type names of LD / FBD blocks
pt_tiny:
        ld a,(hl)
        or a
        ret z
        inc hl
        push hl
        call ft_glyph           ; HL = [width][5 rows], Z = unknown
        jr z,.skip
        ld a,(hl)
        ld (ft_w),a
        inc hl
        push bc
        ex de,hl
        call pix_addr0          ; HL = address of the cell of x
        ld a,(ft_y)             ; first pixel line
        add a,h
        ld h,a
        ld b,5
        call pt_rows
        pop bc
        ld a,(ft_w)             ; next letter: width + 1 px gap
        inc a
        add a,c
        ld c,a
.skip:  pop hl
        jr pt_tiny

; pix_addr0: B = char row, C = x (px) -> HL = address of its first line
pix_addr0:
        push bc
        ld a,c
        rrca
        rrca
        rrca
        and 31
        ld c,a
        call pix_addr
        pop bc
        ret

; ---- pt_tiny_c: HL = text, B = char row, C = x of a 3-cell block ->
;      small letters centred in the block (x+2 .. x+21)
pt_tiny_c:
        push bc
        call pt_tiny_w
        pop bc
        neg
        add a,20
        srl a
        add a,2
        add a,c
        ld c,a
        jp pt_tiny

; pt_tiny_w: HL = text -> A = its width in small letters (keeps HL)
pt_tiny_w:
        push hl
        ld c,0
.l:     ld a,(hl)
        or a
        jr z,.e
        inc hl
        push hl
        call ft_glyph
        jr z,.s
        ld a,(hl)
        inc a
        add a,c
        ld c,a
.s:     pop hl
        jr .l
.e:     ld a,c
        or a
        jr z,.z
        dec a                   ; (no gap after the last letter)
.z:     pop hl
        ret

; ft_glyph: A = char -> NZ: HL = its glyph [width][5 rows]; Z = no glyph
ft_glyph:
        ld e,a
        ld hl,ft_tab
.l:     ld a,(hl)
        or a
        ret z
        inc hl
        cp e
        jr z,.f
        push de
        ld de,6
        add hl,de
        pop de
        jr .l
.f:     or a                    ; NZ (a printable char)
        ret

; small letters: char, width, 5 rows (bit 7 = leftmost)
ft_tab:
        db 'A',3, 0x40,0xA0,0xE0,0xA0,0xA0
        db 'D',3, 0xC0,0xA0,0xA0,0xA0,0xC0
        db 'F',3, 0xE0,0x80,0xC0,0x80,0x80
        db 'G',3, 0x60,0x80,0xA0,0xA0,0x60
        db 'N',4, 0x90,0xD0,0xB0,0x90,0x90
        db 'O',3, 0x40,0xA0,0xA0,0xA0,0x40
        db 'P',3, 0xC0,0xA0,0xC0,0x80,0x80
        db 'R',3, 0xC0,0xA0,0xC0,0xA0,0xA0
        db 'S',3, 0x60,0x80,0x40,0x20,0xC0
        db 'T',3, 0xE0,0x40,0x40,0x40,0x40
        db 'X',3, 0xA0,0xA0,0x40,0xA0,0xA0
        db 'C',3, 0x60,0x80,0x80,0x80,0x60
        db 'L',3, 0x80,0x80,0x80,0x80,0xE0
        db 'U',3, 0xA0,0xA0,0xA0,0xA0,0xE0
        db 'V',3, 0xA0,0xA0,0xA0,0xA0,0x40
        db '_',3, 0x00,0x00,0x00,0x00,0xE0
        db 'E',3, 0xE0,0x80,0xC0,0x80,0xE0
        db 'Q',4, 0x60,0x90,0x90,0xB0,0x70
        db 'B',3, 0xC0,0xA0,0xC0,0xA0,0xC0
        db 'M',5, 0x88,0xD8,0xA8,0x88,0x88
        db 'I',3, 0xE0,0x40,0x40,0x40,0xE0
        db 0
ft_w:   db 0
ft_y:   db 2               ; pt_tiny: first pixel line (2; FBD PT / PV pins: 1)

