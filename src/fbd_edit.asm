; ============================================================
; fbd_edit.asm - Function Block Diagram editor (bank BANK_FBD)
; ============================================================
; Same grid, keys and record format as the LD editor: positions 0-8
; hold inputs, wires and blocks, position 9 the outputs. A grid row is
; drawn as two character rows (label row, signal row). A block at
; (r, p) with h inputs covers the rows r..r+h-1 at position p: input k
; comes from the left on row r+k, the output leaves on row r.
; The storage, operand / PT popups and comment routines of the LD
; editor are used through BCALL (their variables are in shared.asm).
; ============================================================

ATTR_FBON EQU ATTR_ON        ; TRUE (as in LD / IL)

; ---- fb_editor: edits the FBD POU cur_pou, returns a menu command
fb_editor:
        call screen_begin
        ld hl,0xFFFF            ; no marked block
        ld (mk_a),hl
        ld a,(xr_jf)            ; opened from the cross references
        or a
        jr z,.nj
        xor a
        ld (xr_jf),a
        ld a,(cur_pou)
        ld (fb_pou),a
        ld a,(xr_jl)
        ld (ld_row),a
        ld a,(xr_jt)
        ld (ld_top),a
        ld a,(xr_jp)
        ld (ld_pos),a
        jr .same
.nj:    ld a,(cur_pou)
        ld hl,fb_pou
        cp (hl)
        jr z,.same
        ld (hl),a
        xor a
        ld (ld_row),a
        ld (ld_pos),a
        ld (ld_top),a
.same:  ld a,1
        ld (ld_vbase),a
        ld a,11
        ld (ld_vn),a
        call fb_fix_top
.full:  call fb_draw_view
.cur:   call fb_cursor
        call fb_info
        call xr_errmsg          ; (after a jump to a compile error)
.loop:  call .mkd
        call kb_wait
        push af
        call fb_cursor          ; cursor off
        pop af
        cp K_LEFT               ; comment row: LEFT, RIGHT, DELETE and
        jr z,.ck                ; characters edit the comment in place
        cp K_RIGHT
        jr z,.ck
        cp K_DEL
        jr z,.ck
        cp 32
        jr c,.nck
        cp 128
        jr nc,.nck
.ck:    push af
        ld a,(ld_row)
        call fb_cmt_text        ; NC: ld_cbuf = the comment
        jr c,.ckn
        pop af
        ld (in_pend),a
        jp .cedit
.ckn:   pop af
.nck:   cp K_MOUSE
        jp z,.mouse
        cp K_LEFT
        jp z,.left
        cp K_RIGHT
        jp z,.right
        cp K_UP
        jp z,.up
        cp K_DOWN
        jp z,.down
        cp K_HOME
        jp z,.home
        cp K_END
        jp z,.end
        cp K_PGUP
        jp z,.pgup
        cp K_PGDN
        jp z,.pgdn
        cp K_SSENTER
        jp z,.nrow
        cp K_ENTER
        jp z,.enter
        cp K_DEL
        jp z,.del
        ld b,CMD_WADD           ; SS+W / SS+X / SS+U / SS+Y: watch, cross
        cp K_WATCH              ; references, undo, redo through the menu path
        jp z,.mkc
        ld b,CMD_XREF
        cp K_XREF
        jp z,.mkc
        ld b,CMD_GODEF
        cp K_GODEF
        jp z,.mkc
        ld b,CMD_UNDO
        cp K_UNDO
        jp z,.mkc
        ld b,CMD_REDO
        cp K_REDO
        jp z,.mkc
        cp K_MARK               ; SS+A / SS+D / SS+F: mark, copy, paste
        jr c,.kc
        cp K_PASTE+1
        jr nc,.kc
        add a,CMD_MARK-K_MARK
        ld (mk_cmd),a
        jp .menu
.kc:
        cp K_BREAK
        jp z,.menu
        cp K_EDIT
        jp z,.menu
        call to_upper
        cp '/'                  ; "//" at the start of an empty row: comment
        jr z,.slash
        cp 'T'                  ; T on a timer block: only its PT
        jr nz,.hot
.tkey:  ld a,(ld_row)
        ld (fb_vrow),a
        call fb_pt_cell         ; (on its PT input: the timer)
        call nc,fb_to_timer
        call fb_cur_get
        and FT_MASK             ; a compare / compute block: the value of
        cp FT_CMP               ; this input cell (A on the first row, B on
        jp z,.val               ; the second)
        cp FT_MATH
        jp z,.val
        ld a,(fb_t)
        call ld_isbox
        jr nz,.hott
        ld a,b                  ; same instance
        ld (ld_ar),a
        ld a,c
        ld (ld_ar+1),a
        ld a,(fb_t)
        ld (fb_newt),a
        ld hl,(ld_gpt)
        ld (ld_ppt),hl
        ld a,(fb_newt)
        BCALL ld_ask_pt
        jp c,.redraw
        jp .put
.hott:  ld a,'T'
.hot:   ld (fb_key),a           ; shortcut key of a picker item
        call fb_pt_cell         ; (not on the PT input of a timer)
        jp nc,.cur
        ld a,(fb_key)
        ld b,a
        call fb_list
.kl:    ld a,(hl)
        cp 0xFF
        jp z,.cur
        inc hl
        ld a,(hl)
        dec hl
        cp b
        jr z,.kf
        call fk_next
        jr .kl
.kf:    ld a,(hl)
        jp .place
.slash: ld a,(ld_pos)
        or a
        jp nz,.cur
        call fb_row_empty
        jp nz,.cur
        call kb_wait
        cp '/'
        jp nz,.cur
        xor a
        ld (ld_cbuf),a
.cedit: ld a,(ld_row)           ; edit the comment in place
        call fb_scr_row
        inc a                   ; signal row
        ld b,a
        push bc
        ld c,1
        ld de,0x1E00+ATTR_LDCMT
        call scr_fill_attr
        pop bc
        ld a,b
        ld (pt_row),a
        ld a,8                  ; comments start at the element column
        ld (pt_x),a
        ld hl,txt_fb_sl
        call pt_puts
        ld a,(pt_x)
        ld c,a
        ld hl,ld_cbuf
        ld de,0x2406            ; max 36 chars, no underline, first letter capital
        call ui_input
        jp c,.full
        BCALL ld_put_cmt
        jp c,.redraw
        ld a,(ld_cbuf)          ; comment entered: start of the next row
        or a
        jp z,.redraw
        ld a,(ld_row)
        inc a
        cp LD_MAXROWS
        jp nc,.redraw
        ld (ld_row),a
        xor a
        ld (ld_pos),a
        call fb_fix_top
        jp .redraw
.left:  ld a,(ld_pos)           ; (cells inside / behind a block skipped)
.lf:    or a
        jp z,.cur
        dec a
        ld e,a
        push af
        call fb_skip_e
        pop bc
        ld a,b
        jr c,.lf
        ld (ld_pos),a
        jp .cur
.right: ld a,(ld_pos)
.rt:    cp LD_CPOS
        jp z,.cur
        inc a
        ld e,a
        push af
        call fb_skip_e
        pop bc
        ld a,b
        jr c,.rt
        ld (ld_pos),a
        jp .cur
.nrow:  call fb_nrows           ; SS+ENTER: start of the next row
        ld b,a
        ld a,(ld_row)
        cp b
        jr nc,.home
        inc a
        cp LD_MAXROWS
        jr nc,.home
        ld (ld_row),a
        xor a
        ld (ld_pos),a
        call fb_fix_top
        jp nz,.full
        jp .cur
.home:  xor a
        jr .setp
.end:   ld a,LD_CPOS
.setp:  ld (ld_pos),a
        call fb_snap
        jp .cur
.pgup:  call fb_pcmt            ; SS+UP: the comment above (the network's own
        jr .mv                  ; one first), or row 0
.pgdn:  call fb_nnet            ; SS+DOWN: the next network
        jr nc,.mv
        call fb_snap
        jp .full
.up:    ld a,(ld_row)
        or a
        jp z,.cur
        dec a
        jr .mv
.down:  call fb_nrows
        ld b,a
        ld a,(ld_row)
        cp b
        jp nc,.cur
        inc a
        cp LD_MAXROWS
        jp nc,.cur
.mv:    ld (ld_row),a
        call fb_snap
        call fb_fix_top
        jp nz,.full
        jp .cur

        ; ---- mouse: a click puts the cursor on the cell under it (the
        ;      usual cursor rules apply); on the cursor itself (or the
        ;      right button) it is ENTER
.mouse: BCALL ms_grid
        jp c,.cur
        push de
        call fb_nrows
        pop de
        cp d
        jr nc,.mr
        ld d,a
.mr:    ld a,(ms_btn)
        dec a
        jp nz,.enter
        ld a,(ld_row)
        cp d
        jr nz,.mm
        ld a,(ld_pos)
        cp e
        jp z,.enter
.mm:    ld a,e
        ld (ld_pos),a
        ld a,d
        jr .mv

        ; ---- ENTER: picker for the current position
.enter: ld a,(ld_row)           ; comment row: edit it
        call fb_cmt_text
        jp nc,.cedit
        call fb_pt_cell         ; PT input of a timer: its PT
        jp nc,.tkey
        ld a,(ld_pos)           ; the result cell of a compute block: D
        or a
        jr z,.en1
        dec a
        ld e,a
        ld a,(ld_row)
        ld d,a
        call ld_get
        and FT_MASK
        cp FT_MATH
        jr nz,.en1
        ld a,e
        ld (ld_pos),a
        call fb_cur_get
        ld e,7
        jr .vask
.en1:
        call fb_to_owner        ; inside a block: the block itself
        call fb_cur_get
        ld a,(fb_t)
        call fb_pick
        jp c,.cur

        jr .place

        ; ---- a value of a compare / compute block (cursor on the block)
.val:   ld e,0                  ; A or B
        ld a,(fb_vrow)
        ld hl,ld_row
        cp (hl)
        jr z,.va
        ld e,4
        jr .vask
.va:    ld a,(ld_pos)           ; A behind a compute result: given by it
        cp 2
        jr c,.vask
        sub 2
        push de
        ld e,a
        ld a,(ld_row)
        ld d,a
        call ld_get
        pop de
        and FT_MASK
        cp FT_MATH
        jr nz,.vask0
        ld hl,err_fb_lnk
        call ui_error
        jp .redraw
.vask0: call fb_cur_get         ; (ld_gext: the block again)
        ld e,0
.vask:  BCALL wx_value
        jp c,.redraw
        ld hl,WD_EXT
        ld de,ld_gext
        ld bc,9
        ldir
        call fb_rowpos
        ld a,(fb_t)
        BCALL ld_put
        jp .redraw

        ; ---- place an element (A = type incl. FT_NEG)
.place: ld (fb_newt),a
        xor a                   ; (fb_wroom: nothing moved yet)
        ld (fb_wsh),a
        ld a,(fb_newt)
        call fb_to_owner
        call fb_pt_left         ; left of a PT input: nothing can go there
        jr nc,.ptl
        ld a,(fb_newt)          ; output / wire: a signal must come from the left
        call fb_cls
        cp FT_OUT
        jr z,.src
        cp FT_WIRE
        jr nz,.srcok
.src:   call fb_left_sig
        jr nc,.srcok
        ld hl,err_fb_src
        call ui_error
        jp .redraw
.srcok:
        ld a,(ld_pos)           ; the output cell of a compute block: free
        or a
        jr z,.srco2
        dec a
        ld e,a
        ld a,(ld_row)
        ld d,a
        call ld_get
        and FT_MASK
        cp FT_MATH
        jr nz,.srco2
        ld hl,err_fb_mout
        call ui_error
        jp .redraw
.ptl:   ld hl,err_fb_ptl
        call ui_error
        jp .redraw
.srco2:
        call fb_cur_get         ; old element: fb_t, B/C operand, ld_gpt
        ld a,(fb_newt)          ; compare / compute: the expression
        and FT_MASK
        cp FT_CMP
        jr c,.pn
        ld a,(fb_t)
        and FT_MASK
        ld hl,fb_newt
        ld b,0
        cp (hl)
        jr nz,.pw
        inc b                   ; the same kind: edit its expression
.pw:    push bc                 ; right of a compute block's output: A is
        xor a                   ; its D (not asked)
        ld (fb_lnk),a
        ld a,(ld_pos)
        cp 2
        jr c,.pw1
        sub 2
        ld e,a
        ld a,(ld_row)
        ld d,a
        call ld_get
        and FT_MASK
        cp FT_MATH
        jr nz,.pw1
        ld a,(ld_gext+7)
        ld (fb_lnkd),a
        ld a,(ld_gext+8)
        ld (fb_lnkd+1),a
        ld a,1
        ld (fb_lnk),a
        ld (WD_LINK),a
.pw1:   call fb_cur_get         ; (ld_gext: the old element again)
        pop bc
        ld a,(fb_newt)          ; only the operator; the values are entered
        BCALL wx_opsel          ; on the input cells
        jp c,.redraw
        ld a,(fb_lnk)
        or a
        jr z,.pl0
        ld a,(fb_lnkd)
        ld (WD_EXT),a
        ld a,(fb_lnkd+1)
        ld (WD_EXT+1),a
        xor a
        ld (WD_EXT+2),a
.pl0:
        xor a
        ld (ld_ar),a
        ld (ld_ar+1),a
        jp .room
.pn:
        ld hl,50                ; default PT T#1s / PV 10, kept from a box
        ld a,(fb_t)
        call ld_isbox
        jr nz,.dp0
        ld hl,(ld_gpt)
        jr .dpt
.dp0:   ld a,(fb_newt)
        call ld_iscnt
        jr nz,.dpt
        ld hl,10
.dpt:   ld (ld_ppt),hl
        ld a,(fb_newt)
        call fb_kind            ; A = kind of operand, Z = none
        jr z,.noop
        ld (fb_kind_v),a
        ld a,(fb_t)             ; operand kept when the kind stays the same
        call fb_kind
        ld hl,fb_kind_v
        cp (hl)
        jr z,.keep
        ld bc,0
.keep:  ld a,b
        ld (ld_ar),a
        ld a,c
        ld (ld_ar+1),a
        ld a,(fb_kind_v)
        BCALL ld_ask_operand
        jp c,.redraw
        ld a,b
        ld (ld_ar),a
        ld a,c
        ld (ld_ar+1),a
        ld a,(fb_newt)
        call ld_isbox
        jr nz,.room
        ld a,(fb_newt)
        BCALL ld_ask_pt         ; timer / counter: preset
        jp c,.redraw
        jr .room
.noop:  ld a,(fb_newt)          ; logic blocks: number of inputs
        and FT_MASK
        ld b,1
        cp FT_NOT
        jr z,.nin
        ld b,0
        cp FT_WIRE
        jr z,.nin
        call fb_ask_inputs
        jp c,.redraw
        ld b,a
.nin:   ld a,b
        ld (ld_ar),a
        xor a
        ld (ld_ar+1),a
.room:  ld a,(fb_newt)          ; a block needs free rows below it
        ld b,a
        ld a,(ld_ar)
        ld c,a
        ld a,b
        call fb_height_t
        or a
        jp z,.put
        ld (fb_hh),a
        xor a
        ld (fb_ins),a
        ld a,(fb_newt)          ; compare / compute: room for the values on
        and FT_MASK             ; the left (and the result on the right)
        cp FT_CMP
        jr z,.wr
        cp FT_MATH
        jr nz,.nwr
.wr:    call fb_wroom
        jp c,.noroom
        jr .rows
.nwr:
        call fb_cur_get         ; block on an input: the input feeds its
        call fb_cls             ; first input (the network moves right)
        cp FT_IN
        jr nz,.rows
        call fb_ins_col
        jr c,.noroom
        ld a,1
        ld (fb_ins),a
.rows:  ld a,(fb_hh)
        call fb_make_rows       ; free rows below (rows inserted if needed)
        jr c,.noroom
        ld a,(fb_newt)          ; compare / compute: the cells of its two
        and FT_MASK             ; values on its left must be free
        ld b,0                  ; (rows 0 and 1)
        cp FT_CMP
        jr z,.vc
        cp FT_MATH
        jr nz,.nc2
        ld a,(ld_pos)           ; compute: the cell of its output (D) free
        cp LD_CPOS
        jr nc,.noroom
        inc a
        ld e,a
        ld a,(ld_row)
        ld d,a
        call ld_get
        and FT_MASK
        jr nz,.noroom
        ld b,0
.vc:    ld a,(ld_pos)
        or a
        jr z,.noroom
        dec a
        ld e,a
        ld a,(ld_row)
        add a,b
        ld d,a
        call ld_get
        and FT_MASK
        jr nz,.noroom
        inc d
        call ld_get
        and FT_MASK
        jr z,.put
        jr .noroom
.nc2:   ld a,(fb_newt)          ; timer / counter: its PT / PV input needs
        call ld_isbox           ; the cell left of the last row
        jr nz,.put
        ld a,(ld_pos)
        or a
        jr z,.noroom
        ld a,(fb_hh)
        dec a
        ld hl,ld_row
        add a,(hl)
        ld d,a
        ld a,(ld_pos)
        dec a
        ld e,a
        call ld_get
        and FT_MASK
        jr z,.put
.noroom:
        ld a,(fb_wsh)           ; the network was moved for a compare /
        or a                    ; compute block: back as it was
        jr z,.nr0
        BCALL um_back           ; (no redo of it)
.nr0:
        ld hl,err_fb_room
        call ui_error
        jp .redraw
.put:   call fb_cur_get         ; old element (cursor move, undo)
        ld a,(fb_t)
        ld (fb_oldt),a
        ld a,b
        ld (fb_olda),a
        ld a,c
        ld (fb_oldc),a
        ld hl,(ld_gpt)
        ld (fb_oldpt),hl
        ld hl,ld_gext           ; (a compare / compute: its operands)
        ld de,fb_oldx
        ld bc,9
        ldir
        ld a,(fb_newt)
        and FT_MASK
        cp FT_CMP
        jr c,.pt0
        ld hl,WD_EXT
        ld de,ld_gext
        ld bc,9
        ldir
.pt0:   call fb_rowpos
        ld a,(ld_ar)
        ld b,a
        ld a,(ld_ar+1)
        ld c,a
        ld a,(fb_newt)
        BCALL ld_put
        jp c,.redraw
        call fb_rows_fit        ; the row count covers the whole block
        call fb_make_room       ; new inputs without a free cell: shift
        jp nc,.redraw           ; (NC: shifted, cursor on the new input)
        ld a,(fm_err)
        or a
        jr nz,.undo             ; no room: the old element comes back
        call fb_autowire
        call fb_autowire_r
        ld a,(fb_ins)           ; inserted on an input: cursor on the
        or a                    ; free cell of the second input
        jr z,.nins
        call fb_cur_get
        ld c,b
        ld b,a
        call ld_isbox           ; (timers: the second row is the PT)
        jr nz,.ni2
        ld a,b
        call ld_iscnt
        jr nz,.nins
.ni2:
        ld a,b
        call fb_height_t
        cp 2
        jr c,.nins
        ld hl,ld_row
        inc (hl)
        ld hl,ld_pos
        dec (hl)
        jr .redraw
.undo:  ld hl,fb_oldx
        ld de,ld_gext
        ld bc,9
        ldir
        ld hl,(fb_oldpt)
        ld (ld_ppt),hl
        call fb_rowpos
        ld a,(fb_olda)
        ld b,a
        ld a,(fb_oldc)
        ld c,a
        ld a,(fb_oldt)
        BCALL ld_put
        jr .redraw
.nins:
        ld a,(fb_oldt)          ; new element on an empty position:
        and FT_MASK             ; the cursor moves on behind it
        jr nz,.redraw
        ld a,(ld_pos)
        cp LD_CPOS
        jr nc,.redraw
        inc a
        ld e,a                  ; (not into a block)
        push af
        call fb_skip_e
        pop bc
        jr c,.redraw
        ld a,b
        ld (ld_pos),a
.redraw:
        call status_right
        call fb_fix_top         ; (the cursor may have moved below the view)
        jp .full

        ; ---- DELETE: the element (inside a block: the block)
.del:   call fb_pt_cell         ; (the PT input stays)
        jp nc,.cur
        call fb_to_owner
        call fb_rowpos
        call fb_del_top         ; a block: first input goes through
        call fb_compact         ; no gap: the network moves left
        call fb_trim            ; and no empty rows below it
        call fb_snap
        jr .redraw

.mkc:   ld a,b
        ld (mk_cmd),a
        jp .menu
.menu:  call menu_key
        jp z,.cur
        cp CMD_REDRAW
        jp z,.full
        cp CMD_WADD
        jr z,.x0
        cp CMD_GODEF
        jr z,.x0
        cp CMD_XREF
        jr nz,.nx
.x0:    ld (tl_cmd),a
        call fb_to_owner        ; operand of the element (logic boxes: none)
        call fb_cur_get
        call fb_cls
        cp FT_IN
        jr z,.xo
        cp FT_OUT
        jr z,.xo
        ld a,b
        cp AR_FBI
        jr z,.xo
        ld b,0
.xo:    ld a,b
        BCALL tl_run
        ld hl,0
        ld (st_left),hl
        ret
.nx:    cp CMD_IL_INS
        jr z,.mins
        cp CMD_IL_DEL
        jp z,.mdel
        cp CMD_MARK             ; mark / copy / paste / cut (clip.asm)
        jr c,.n2
        cp CMD_CUT+1
        jr c,.clip
.n2:    push af
        ld hl,0
        ld (st_left),hl
        pop af
        ret
.clip:  push af                 ; whole networks: cl_a..cl_b, paste row cl_p
        ld a,(ld_row)
        call fb_net_of
        ld a,b
        ld (cl_p),a
        ld a,(ld_row)           ; B = first, C = last row of the block
        ld b,a
        ld c,a
        ld hl,(mk_a)
        ld a,h
        and l
        inc a
        jr z,.c1                ; no mark
        ld a,l
        cp b
        jr nc,.c0
        ld b,a
        jr .c1
.c0:    ld c,a
.c1:    push bc
        ld a,b
        call fb_net_of
        ld a,b
        ld (cl_a),a
        pop bc
        ld a,c
        call fb_net_of
        ld a,c
        ld (cl_b),a
        ld a,(ld_row)
        ld e,a
        ld d,0
        pop af
        BCALL cl_cmd
        jp z,.cur
        ld a,e
        ld (ld_row),a
        jp .same
.mkd:   ld a,(ld_top)           ; marker bars of the marked block
        ld l,a
        ld h,0
        ld a,(ld_row)
        ld e,a
        ld d,h
        ld a,(ld_vn)
        ld b,a
        ld a,(ld_vbase)
        ld c,a
        ld a,1
        BCALL mk_draw
        ret
.mins:  ld a,(ld_row)
        ld d,a
        BCALL ld_ins_row
        jp .redraw
.mdel:  ld a,(ld_row)
        ld d,a
        BCALL ld_del_row
        jp .redraw

; ---- fb_pt_left: NC if the cell right of the cursor is the PT input of a
;      timer (the timer is at row-1, pos+2)
fb_pt_left:
        ld a,(ld_pos)
        add a,2
        cp LD_CPOS
        ccf
        ret c
        ld e,a
        ld a,(ld_row)
        ld d,a
        jr fb_prow

; ---- fb_pt_cell: NC if the cursor is on the PT input of a timer (the cell
;      left of its PT row): fpt_row / fpt_pos = the timer
fb_pt_cell:
        ld a,(ld_pos)
        cp LD_CPOS-1
        ccf
        ret c
        inc a
        ld e,a
        ld (fpt_pos),a
        ld a,(ld_row)
        ld d,a
        call fb_prow
        ret c
        ld a,d
        ld (fpt_row),a
        ret

; fb_prow: D = row, E = pos -> NC if row D is the preset row (PT of a timer
;      one row below it, PV of a counter two rows below) of a box at
;      position E: D = the row of the box (keeps E)
fb_prow:
        call ld_get             ; a compare / compute block: both of its rows
        and FT_MASK             ; hold a value (A, B) in the cell on the left
        cp FT_CMP
        jr z,.cmp
        cp FT_MATH
        jr z,.cmp
        ld a,d
        or a
        jr z,.p0
        dec d
        call ld_get
        inc d
        and FT_MASK
        cp FT_CMP
        jr z,.d1
        cp FT_MATH
        jr nz,.p0
.d1:    dec d
.cmp:   or a
        ret
.p0:    ld a,d
        or a
        scf
        ret z
        dec d
        call ld_get             ; (keeps DE)
        call ld_isbox
        jr nz,.c2
        call ld_iscnt           ; a counter one row up: its R row
        scf
        ret z
        or a
        ret
.c2:    ld a,d
        or a
        scf
        ret z
        dec d
        call ld_get
        call ld_iscnt
        scf
        ret nz
        or a
        ret

; fb_to_timer: cursor -> the timer of the PT input (fpt_row / fpt_pos)
fb_to_timer:
        ld a,(fpt_row)
        ld (ld_row),a
        ld a,(fpt_pos)
        ld (ld_pos),a
        ret

; ---- fb_skip_e: E = position in row ld_row -> C if the cursor must not
;      stand there: inside a block, or an empty cell behind a lower block row
;      (only empty cells between it and the block: no signal reaches it)
fb_skip_e:
        ld a,(ld_row)
        ld d,a
        push de                 ; inside a block: skipped
        call fb_owner
        pop de
        ccf
        ret c
        ld a,e                  ; the input cell of a block on the right:
        cp LD_CPOS              ; allowed
        jr nc,.l
        push de
        inc e
        call fb_owner
        jr nc,.inp
        call ld_get
        ld c,b
        call fb_height_t
        or a
        jr nz,.inp
        pop de
        jr .l
.inp:   pop de
        or a
        ret
.l:     push de
        call fb_owner
        pop de
        ccf
        ret c                   ; inside a block
        ld a,e
        or a
        ret z                   ; left edge (NC)
        push de
        call ld_get
        pop de
        and FT_MASK
        ret nz                  ; an element (NC)
        dec e                   ; empty: look further left
        jr .l

; fb_snap: the cursor on a cell it must not stand on -> moved to the left
fb_snap:
        ld a,(ld_pos)
.l:     ld e,a
        push af
        call fb_skip_e
        pop bc
        ret nc
        ld a,b
        or a
        ret z
        dec a
        ld (ld_pos),a
        jr .l

; ---- fb_left_sig: NC if a signal reaches the cursor from the left: the next
;      element on the left (over empty cells, not through a block) exists
fb_left_sig:
        ld a,(ld_pos)
.l:     or a
        scf
        ret z                   ; left edge: no source
        dec a
        ld (fb_aw),a
        ld a,(ld_row)
        ld d,a
        ld a,(fb_aw)
        ld e,a
        call fb_owner
        ccf
        ret c                   ; inside a block: its lower rows have no output
        call ld_get
        and FT_MASK
        jr nz,.f
        ld a,(fb_aw)
        jr .l
.f:     cp FT_CMT
        scf
        ret z
        or a
        ret

; ---- fb_list: HL = picker list of the cursor column (keeps B)
fb_list:
        ld hl,fb_pick_o
        ld a,(ld_pos)
        cp LD_CPOS
        ret nc
        call fb_to_blk          ; block input: no outputs
        ld hl,fb_pick_l
        ret z
        ld hl,fb_pick_i
        ret

; fb_to_blk: NZ if the signal of the cursor cell goes (through wires) straight
;      into a block (its first row or a row it covers) (keeps BC)
fb_to_blk:
        push bc
        call fb_rowpos
.l:     inc e
        ld a,e
        cp LD_CPOS
        jr nc,.no
        call fb_owner           ; (keeps DE)
        jr nc,.yes
        call ld_get             ; (keeps DE)
        and FT_MASK
        cp FT_WIRE
        jr z,.l
        ld c,b
        call fb_height_t
        or a
        pop bc
        ret
.yes:   pop bc
        or 1
        ret
.no:    pop bc
        xor a
        ret

; ---- fb_cur_get: element at the cursor -> A = fb_t = type, B = area, C = index
fb_cur_get:
        call fb_rowpos
        call ld_get
        ld (fb_t),a
        ret

; ---- fb_wroom: room for a compare / compute block (fb_newt) at the cursor:
;      the cell on its left (its value A) free, for compute also the cell
;      of the result on its right. At position 0 or when the left cell is
;      used, the network moves right from the cursor and the block goes one
;      position to the right (it takes the place of what was there, e.g. an
;      input). C = no room
fb_wroom:
        ld a,(ld_pos)
        or a
        jr z,.sh
        dec a
        ld e,a
        ld a,(ld_row)
        ld d,a
        call ld_get
        and FT_MASK
        jr z,.out
.sh:    ld a,(ld_pos)
        cp LD_CPOS-2
        ccf
        ret c
        ld (fm_p),a
        ld a,(ld_row)           ; an empty row (not a network): the block
        call fb_net_row         ; just goes one position to the right
        jr nc,.mv
        call fb_net_shift
        ret c
        ld a,1
        ld (fb_wsh),a
.mv:    ld hl,ld_pos
        inc (hl)
.out:   ld a,(fb_newt)          ; compute: its result cell
        and FT_MASK
        cp FT_MATH
        jr nz,.ok
        ld a,(ld_pos)
        inc a
        cp LD_CPOS
        ccf
        ret c
        ld e,a
        ld a,(ld_row)
        ld d,a
        call ld_get
        and FT_MASK
        jr z,.ok
        ld a,(ld_pos)
        inc a
        cp LD_CPOS-1
        ccf
        ret c
        ld (fm_p),a
        ld a,(ld_row)
        call fb_net_row
        jr nc,.ok               ; (not a network: nothing to move)
        call fb_net_shift
        ret c
        ld a,1
        ld (fb_wsh),a
.ok:    or a
        ret

; ---- fb_cls: A = type -> A = its class (the type without FT_NEG)
fb_cls: and FT_MASK
        ret

; ---- fb_kind: A = type -> A = operand kind for ld_ask_operand, Z = none
fb_kind:
        ld e,a
        and FT_MASK
        cp FT_IN
        ld a,LT_NO              ; any BOOL
        jr z,.k
        ld a,e
        and FT_MASK
        cp FT_OUT
        ld a,LT_COIL            ; writable BOOL
        jr z,.k
        ld a,e
        and FT_MASK
        ld d,LK_FB+FBT_TON
        cp FT_TON
        jr z,.fb
        ld d,LK_FB+FBT_TOF
        cp FT_TOF
        jr z,.fb
        ld d,LK_FB+FBT_TP
        cp FT_TP
        jr z,.fb
        ld d,LK_FB+FBT_SR
        cp FT_SR
        jr z,.fb
        ld d,LK_FB+FBT_RS
        cp FT_RS
        jr z,.fb
        ld d,LK_FB+FBT_RTRIG
        cp FT_RTRIG
        jr z,.fb
        ld d,LK_FB+FBT_FTRIG
        cp FT_FTRIG
        jr z,.fb
        ld d,LK_FB+FBT_CTU
        cp FT_CTU
        jr z,.fb
        ld d,LK_FB+FBT_CTD
        cp FT_CTD
        jr z,.fb
        xor a                   ; Z: no operand
        ret
.fb:    ld a,d
.k:     or a                    ; NZ
        ret

; ---- fb_height_t: A = type, C = area -> A = rows of the block (0 = none)
fb_height_t:
        and FT_MASK
        cp FT_AND
        jr z,.lg
        cp FT_OR
        jr z,.lg
        cp FT_XOR
        jr z,.lg
        cp FT_SR
        jr z,.two
        cp FT_RS
        jr z,.two
        cp FT_NOT
        jr z,.one
        cp FT_RTRIG
        jr z,.one
        cp FT_FTRIG
        jr z,.one
        cp FT_CTU               ; counters: CU, R, PV rows
        jr z,.three
        cp FT_CTD
        jr z,.three
        cp FT_MATH              ; compute: A row + B row
        jr z,.two
        cp FT_CMP               ; compare: A row + B row
        jr z,.two
        call ld_isbox           ; timers: IN row + PT row
        jr z,.two
        xor a
        ret
.three: ld a,3
        ret
.lg:    ld a,c
        ret
.two:   ld a,2
        ret
.one:   ld a,1
        ret

; ---- fb_owner: D = row, E = pos -> NC: A = row of the block covering this
;      cell from above; C: not covered (keeps DE)
fb_owner:
        ld b,1
.l:     ld a,d
        sub b
        jr c,.no
        push bc
        push de
        ld d,a
        call ld_get
        ld c,b                  ; C = area
        call fb_height_t
        pop de
        pop bc
        cp b
        jr z,.n
        jr c,.n
        ld a,d                  ; height > distance: covered
        sub b
        or a
        ret
.n:     inc b
        ld a,b
        cp FT_MAXIN
        jr c,.l
.no:    scf
        ret

; fb_to_owner: cursor inside a block -> moved to the block row
fb_to_owner:
        call fb_rowpos
        call fb_owner
        ret c
        ld (ld_row),a
        ret

; ---- fb_make_room: after placing a logic block at the cursor: if one of its
;      new input rows has no free cell on the left (another block there, or
;      position 0), the block and everything right of it in its rows moves
;      one position to the right; the old inputs get a wire in the freed
;      column and the cursor goes to the free cell of the first new input.
;      NC = shifted, C = nothing to do (or not possible: message shown)
fb_make_room:
        xor a
        ld (fm_err),a
        call fb_cur_get
        and FT_MASK
        cp FT_AND
        jr z,.lg
        cp FT_OR
        jr z,.lg
        cp FT_XOR
        jr z,.lg
        ld c,b                  ; SR / RS / timers: their rows below the
        ld a,(fb_t)             ; first need a free cell on the left too
        call fb_height_t
        cp 2
        ret c                   ; (C: one row, nothing to do)
        ld (fm_h),a
        ld a,(fb_olda)          ; the same block was there already?
        ld c,a
        ld a,(fb_oldt)
        call fb_height_t
        ld hl,fm_h
        cp (hl)
        ccf
        ret c
        ld a,1
        ld (fm_h0),a
        jr .chk0
.lg:    ld a,b                  ; new number of inputs
        ld (fm_h),a
        ld a,(fb_oldt)          ; inputs that already had a connection
        and FT_MASK
        ld c,1
        cp FT_AND
        jr z,.old
        cp FT_OR
        jr z,.old
        cp FT_XOR
        jr nz,.o1
.old:   ld a,(fb_olda)
        ld c,a
.o1:    ld a,c
        ld (fm_h0),a
        ld hl,fm_h              ; first new input row .. last
        cp (hl)
        ccf
        ret c                   ; no new inputs
.chk0:  ld a,(ld_pos)
        or a
        jr z,.need              ; position 0: no cell on the left
        ld a,(fm_h0)
        ld b,a
.chk:   ld a,(ld_row)           ; new input row: covered cell on the left?
        add a,b
        ld d,a
        ld a,(ld_pos)
        dec a
        ld e,a
        push bc
        call fb_owner
        pop bc
        jr nc,.need
        inc b
        ld a,(fm_h)
        cp b
        jr nz,.chk
        scf                     ; every new input has a free cell
        ret
.need:  ld a,(ld_pos)            ; the network moves right from the block
        cp LD_CPOS-1
        jr nc,.err
        ld (fm_p),a
        call fb_net_shift
        jr nc,.ok
.err:   ld a,1
        ld (fm_err),a
        ld hl,err_fb_room
        call ui_error
        scf
        ret
.ok:    ld a,(ld_row)           ; cursor: first new input, free cell
        ld hl,fm_h0
        add a,(hl)
        ld (ld_row),a
        or a                    ; NC
        ret

; ---- fb_shift_cols: rows fm_r0..fm_r1: positions fm_p..7 move one to the
;      right (fm_p <= 7, position 8 must be free)
fb_shift_cols:
        ld a,LD_CPOS-2
.qcol:  ld (fm_q),a
        ld a,(fm_r0)
        ld (fm_rr),a
.qrow:  ld a,(fm_rr)
        ld d,a
        ld a,(fm_q)
        ld e,a
        call ld_get
        or a
        jr z,.qn
        ld (fm_t),a
        ld hl,(ld_gpt)
        ld (ld_ppt),hl
        ld a,(fm_rr)
        ld d,a
        ld a,(fm_q)
        inc a
        ld e,a
        ld a,(fm_t)
        BCALL ld_put            ; (B, C passed through)
        ld a,(fm_rr)
        ld d,a
        ld a,(fm_q)
        ld e,a
        xor a
        ld bc,0
        BCALL ld_put
.qn:    ld hl,fm_rr
        ld a,(fm_r1)
        cp (hl)
        jr z,.qe
        inc (hl)
        jr .qrow
.qe:    ld a,(fm_p)
        ld b,a
        ld a,(fm_q)
        cp b
        ret z
        dec a
        jr .qcol

; ---- fb_ins_col: a block is placed on an input at (ld_row, p): the network
;      of the row (rows up to empty / comment rows) moves one position to the
;      right from p+1, the freed column gets wires where a signal goes on,
;      and the cursor goes to p+1, so the input feeds the first input of the
;      block. C = no room (position 8 used, or p >= 7)
fb_ins_col:
        ld a,(ld_pos)
        cp LD_CPOS-2
        ccf
        ret c
        inc a
        ld (fm_p),a
        call fb_net_shift
        ret c
        ld a,(fm_p)
        ld (ld_pos),a
        ret

; fb_net_shift: the network of row ld_row moves one position to the right
;      from fm_p (<= 7); the freed column gets wires where an element on the
;      left feeds something on the right. C = position 8 used
fb_net_shift:
        call fb_net_rows
        jr fb_net_shift.chk

; fb_net_rows: fm_r0 .. fm_r1 = the rows of the network of ld_row
; ---- fb_net_of: A = row -> B = first, C = last row of its network (the
;      row itself when it is not part of one)
fb_net_of:
        push af
        call fb_net_row
        pop bc                  ; B = row
        ld c,b
        ret nc
        ld a,(ld_row)
        push af
        ld a,b
        ld (ld_row),a
        call fb_net_rows
        pop af
        ld (ld_row),a
        ld a,(fm_r0)
        ld b,a
        ld a,(fm_r1)
        ld c,a
        ret

fb_net_rows:
        ld a,(ld_row)           ; first row of the network
.up:    ld (fm_r0),a
        or a
        jr z,.dn0
        dec a
        push af
        call fb_join            ; (FBD has no vertical links: rows belong
        pop bc                  ; together only through a block over both)
        ld a,b
        jr c,.up
.dn0:   ld a,(ld_row)           ; last row
.dn:    ld (fm_r1),a
        cp LD_MAXROWS-1
        ret nc
        push af
        call fb_join
        pop bc
        ld a,b
        inc a                   ; (keeps C)
        jr c,.dn
        ret

; fb_join: A = row r -> C if a block from row r or above covers row r+1
fb_join:
        inc a
        ld d,a
        ld e,0
.l:     call fb_owner           ; (keeps DE)
        ccf
        ret c
        inc e
        ld a,e
        cp LD_CPOS+1
        jr c,.l
        or a
        ret

fb_net_shift.chk:
        ld a,(fm_r0)            ; position 8 must be free
.c8:    ld (fm_rr),a
        ld d,a
        ld e,LD_CPOS-1
        call ld_get
        and FT_MASK
        scf
        ret nz
        ld a,(fm_rr)
        ld hl,fm_r1
        cp (hl)
        jr z,.sh
        inc a
        jr .c8
.sh:    call fb_shift_cols
        ld a,(fm_p)
        or a
        ret z                   ; (position 0: nothing on the left)
        ld a,(fm_r0)            ; wires in the freed column: an element on
.w:     ld (fm_rr),a            ; the left and something on the right
        ld d,a
        ld a,(fm_p)
        dec a
        ld e,a
        call ld_get
        and FT_MASK
        jr z,.wn
        ld a,(fm_rr)
        ld d,a
        ld a,(fm_p)
        inc a
        ld e,a
        call ld_get
        or a
        jr nz,.wy
        call fb_owner           ; (a lower input of a block)
        jr c,.wn
.wy:    ld a,(fm_rr)
        ld d,a
        ld a,(fm_p)
        ld e,a
        ld a,FT_WIRE
        ld bc,0
        BCALL ld_put
.wn:    ld a,(fm_rr)
        ld hl,fm_r1
        cp (hl)
        jr z,.done
        inc a
        jr .w
.done:  or a
        ret

; ---- fb_del_top: DELETE at D = row, E = pos: a block goes, the signal of its
;      first input goes on through a wire in its place, what feeds its other
;      inputs is removed (fb_chain); other elements just go
fb_del_top:
        push de
        call ld_get
        ld c,b
        call fb_height_t        ; A = rows of the block (0 = no block)
        pop de
        ld (fk_c),a
        push de
        xor a
        ld bc,0
        BCALL ld_put
        pop de
        ld a,(fk_c)
        or a
        ret z
        push de
        dec a                   ; the lower inputs: their chains go
        jr z,.w
        ld b,a
.k:     inc d
        push bc
        push de
        ld a,e
        or a
        jr z,.kn
        dec e
        call fb_chain
.kn:    pop de
        pop bc
        djnz .k
.w:     pop de
        ld a,e                  ; first input: a wire takes the block's place
        or a
        ret z
        dec e
        call ld_get
        inc e
        or a
        ret z                   ; (nothing on the left)
        ld a,FT_WIRE
        ld bc,0
        BCALL ld_put
        ret

; ---- fb_del_tree: D = row, E = pos: removes the element; a block also takes
;      everything that feeds its inputs from the left (inputs, wires, blocks
;      with their own inputs); stops at an empty or covered cell
fb_del_tree:
        push de
        call ld_get
        ld c,b
        call fb_height_t        ; A = rows of the block (0 = no block)
        pop de
        push af
        push de
        xor a
        ld bc,0
        BCALL ld_put
        pop de
        pop af
        or a
        ret z                   ; a single element
        ld b,a
.k:     push bc                 ; each input row: the chain on the left
        push de
        ld a,e
        or a
        jr z,.kn
        dec e
        call fb_chain
.kn:    pop de
        pop bc
        inc d
        djnz .k
        ret

; fb_chain: D = row, E = pos: removes the chain that ends here (going left)
fb_chain:
.l:     call fb_owner
        ret nc                  ; inside a block (its lower rows): stop
        call ld_get
        or a
        ret z                   ; empty: nothing connected
        call fb_cls
        cp FT_CMT
        ret z
        cp FT_IN
        jr z,.last
        cp FT_WIRE
        jr z,.go
        cp FT_OUT
        jr z,.go
        jp fb_del_tree          ; a block with its inputs
.last:  xor a                   ; an input: the start of the chain
        ld bc,0
        BCALL ld_put
        ret
.go:    push de
        xor a
        ld bc,0
        BCALL ld_put
        pop de
        ld a,e
        or a
        ret z
        dec e
        jr .l

; ---- fb_trim: after fb_compact: the empty rows right below the network go
;      (one stays in front of a following network without a comment)
fb_trim:
.l:     ld a,(fm_r1)
        inc a
        ld (fk_q),a
        call ld_nrows           ; A = number of rows
        ld (fk_c),a
        ld b,a
        ld a,(fk_q)
        cp b
        ret nc                  ; no row below the network
        call fb_blank
        ret nc                  ; not empty
        ld a,(fk_c)             ; the row after it: end, comment or empty
        ld b,a
        ld a,(fk_q)
        inc a
        cp b
        jr nc,.del
        call fb_cmt_text
        jr nc,.del
        ld a,(fk_q)
        inc a
        call fb_blank
        ret nc                  ; a network follows: this row stays
.del:   ld a,(fk_q)
        ld d,a
        BCALL ld_del_row
        jr .l

; fb_blank: A = row -> C if it is empty (no comment, no element, not covered)
fb_blank:
        push af
        call fb_cmt_text
        pop bc
        ret nc                  ; a comment row (NC)
        ld a,b
        call fb_net_row
        ccf
        ret

; ---- fb_compact: removes the columns of the network of ld_row that hold
;      only wires / empty cells (not covered by a block, no PT input of a
;      timer) while elements follow on the right: positions right of such a
;      column move one to the left (outputs at position 9 stay, joined by a
;      wire); the cursor moves with them
fb_compact:
        call fb_net_rows
        xor a
        ld (fk_q),a
.col:   ld a,(fk_q)
        cp LD_CPOS-1
        jr nc,fk_fill
        call fk_free
        jr c,.nx
        call fk_del
        ld a,(fk_q)             ; cursor right of it: one to the left
        ld b,a
        ld a,(ld_pos)
        cp LD_CPOS
        jr nc,.col
        cp b
        jr z,.col
        jr c,.col
        dec a
        ld (ld_pos),a
        jr .col
.nx:    ld hl,fk_q
        inc (hl)
        jr .col

; fk_fill: one-cell gaps between an element and an element / block input on
;      the right get a wire (rows fm_r0 .. fm_r1)
fk_fill:
        ld a,(fm_r0)
.r:     ld (fm_rr),a
        ld e,1
.c:     ld a,(fm_rr)
        ld d,a
        call ld_get             ; empty and not inside a block?
        or a
        jr nz,.n
        call fb_owner
        jr nc,.n
        dec e                   ; something on the left
        call ld_get
        inc e
        or a
        jr z,.n
        inc e                   ; something on the right (or a block input)
        call ld_get
        or a
        jr nz,.y
        call fb_owner
.y:     dec e
        jr c,.n
        push de
        ld a,FT_WIRE
        ld bc,0
        BCALL ld_put
        pop de
.n:     inc e
        ld a,e
        cp LD_CPOS
        jr c,.c
        ld a,(fm_rr)
        ld hl,fm_r1
        cp (hl)
        ret z
        inc a
        jr .r

; fk_free: NC if column fk_q can go (see fb_compact)
fk_free:
        xor a
        ld (fk_el),a
        ld a,(fm_r0)
.r:     ld (fm_rr),a
        ld d,a
        ld a,(fk_q)
        ld e,a
        call ld_get
        or a
        jr z,.e
        cp FT_WIRE
        scf
        ret nz                  ; an element in the column
.e:     call fb_owner
        ccf
        ret c                   ; covered by a block
        ld a,(fm_rr)            ; PT / PV input of a box on the right?
        ld d,a
        ld a,(fk_q)
        inc a
        ld e,a
        call fb_prow
        ccf
        ret c
.pt:    ld a,(fm_rr)            ; an input cell of a block on the right that
        ld d,a                  ; would land next to a covered cell: kept
        ld a,(fk_q)
        inc a
        ld e,a
        call fb_owner
        jr nc,.ib
        call ld_get
        ld c,b
        call fb_height_t
        or a
        jr z,.ok
.ib:    ld a,(fk_q)
        or a
        scf
        ret z                   ; (left edge: no cell for the input)
        dec a
        ld e,a
        call fb_owner
        ccf
        ret c
.ok:    ld a,(fm_rr)            ; elements right of the column?
        ld d,a
        ld a,(fk_q)
        ld e,a
.rt:    inc e
        ld a,e
        cp LD_CPOS
        jr nc,.rn
        call ld_get
        and FT_MASK
        jr z,.rt
        cp FT_WIRE
        jr z,.rt
        ld a,1
        ld (fk_el),a
.rn:    ld a,(fm_rr)
        ld hl,fm_r1
        cp (hl)
        jr z,.end
        inc a
        jr .r
.end:   ld a,(fk_el)
        or a
        ret nz                  ; (NC)
        scf
        ret

; fk_del: column fk_q goes, positions fk_q+1 .. 8 move one to the left
fk_del: ld a,(fm_r0)
.r:     ld (fm_rr),a
        ld d,a
        ld e,LD_CPOS-1
        call ld_get
        ld (fk_el),a            ; position 8 used before?
        ld a,(fm_rr)
        ld d,a
        ld a,(fk_q)
        ld e,a
        xor a
        ld bc,0
        BCALL ld_put
        ld a,(fk_q)
.c:     inc a
        cp LD_CPOS
        jr nc,.w
        ld (fk_c),a
        ld a,(fm_rr)
        ld d,a
        ld a,(fk_c)
        ld e,a
        call ld_get
        or a
        jr z,.n
        ld (fm_t),a
        ld hl,(ld_gpt)
        ld (ld_ppt),hl
        dec e
        ld a,(fm_t)
        BCALL ld_put            ; (B, C passed through)
        ld a,(fm_rr)
        ld d,a
        ld a,(fk_c)
        ld e,a
        xor a
        ld bc,0
        BCALL ld_put
.n:     ld a,(fk_c)
        jr .c
.w:     ld a,(fk_el)            ; an output at 9 stays joined
        or a
        jr z,.nr
        ld a,(fm_rr)
        ld d,a
        ld e,LD_CPOS
        call ld_get
        or a
        jr z,.nr
        ld e,LD_CPOS-1
        ld a,FT_WIRE
        ld bc,0
        BCALL ld_put
.nr:    ld a,(fm_rr)
        ld hl,fm_r1
        cp (hl)
        ret z
        inc a
        jp .r

; fb_net_row: A = row -> C if it belongs to a network (an element that is
;      not a comment, or a cell covered by a block)
fb_net_row:
        ld (fi_x),a
        call fb_cmt_text
        ret nc                  ; comment row
        ld a,(fi_x)
        ld d,a
        ld e,0
.l:     call ld_get
        or a
        scf
        ret nz
        call fb_owner
        ccf
        ret c
        inc e
        ld a,e
        cp LD_CPOS+1
        jr c,.l
        or a
        ret

; ---- fb_make_rows: block of A rows at the cursor: every row below it must be
;      free at its position (no element, no comment row, not inside another
;      block); a row that is not gets an empty row inserted in front of it
;      (the rows below move down). C = not possible (grid full, or the new row
;      would split another block)
fb_make_rows:
        ld (fr_h),a
        ld a,1
        ld (fr_k),a
.l:     ld a,(fr_k)
        ld hl,fr_h
        cp (hl)
        jr nc,.ok
        ld a,(ld_row)
        ld hl,fr_k
        add a,(hl)
        ld (fr_x),a
        cp LD_MAXROWS
        ccf
        ret c
        call .free
        jr nc,.nx
        call .cross
        ret c
        ld a,(fr_x)
        ld d,a
        BCALL ld_ins_row
        call .free              ; (nothing inserted: grid full)
        ret c
.nx:    ld hl,fr_k
        inc (hl)
        jr .l
.ok:    or a
        ret
; NC if row fr_x is free at the cursor position
.free:  ld a,(fr_x)
        call fb_cmt_text
        ccf
        ret c                   ; comment row
        ld a,(fr_x)
        ld d,a
        ld a,(ld_pos)
        ld e,a
        call ld_get
        and FT_MASK
        scf
        ret nz
        ld a,(fr_x)
        ld d,a
        ld a,(ld_pos)
        ld e,a
        call fb_owner
        jr c,.f                 ; not covered
        ld hl,ld_row            ; covered by this block itself: free
        cp (hl)
        scf
        ret nz
.f:     or a
        ret
; C if another block spans across row fr_x (an inserted row would split it)
.cross: ld e,0
.cl:    ld a,(fr_x)
        ld d,a
        push de
        call fb_owner
        pop de
        jr c,.cn
        ld hl,ld_row            ; (this block itself)
        cp (hl)
        jr nz,.cy
        ld a,(ld_pos)
        cp e
        jr nz,.cy
.cn:    inc e
        ld a,e
        cp LD_CPOS
        jr c,.cl
        or a
        ret
.cy:    scf
        ret

; ---- fb_rows_fit: the row count covers the block at the cursor
fb_rows_fit:
        call fb_cur_get
        ld c,b
        call fb_height_t
        or a
        ret z
        ld b,a
        ld a,(ld_row)
        add a,b
        ld b,a                  ; rows needed
        ld a,(cur_pou)
        call pou_body
        ld a,(hl)
        cp b
        ret nc
        call undo_save
        ld (hl),b
        ret

; ---- fb_autowire: empty positions left of a new block / output become
;      wires (up to the previous element, not into a block above)
fb_autowire:
        call fb_cur_get
        call fb_cls
        cp FT_IN
        ret z
        cp FT_CMP               ; (its operands are on the left)
        ret z
        cp FT_MATH
        ret z
        cp FT_WIRE
        ret z
        ld a,(ld_pos)
.l:     or a
        ret z
        dec a
        ld (fb_aw),a
        ld a,(ld_row)
        ld d,a
        ld a,(fb_aw)
        ld e,a
        call ld_get
        and FT_MASK
        ret nz                  ; previous element reached
        ld a,(ld_row)
        ld d,a
        ld a,(fb_aw)
        ld e,a
        call fb_owner
        ret nc                  ; inside a block
        ld a,(ld_row)
        ld d,a
        ld a,(fb_aw)
        ld e,a
        ld a,FT_WIRE
        ld bc,0
        BCALL ld_put
        ret c
        ld a,(fb_aw)
        jr .l

; ---- fb_autowire_r: a new input: empty positions on its right up to a block
;      (its first row or a row it covers) become wires
fb_autowire_r:
        call fb_cur_get
        call fb_cls
        cp FT_IN
        ret nz
        call fb_rowpos
.f:     inc e                   ; find the end of the empty cells
        ld a,e
        cp LD_CPOS
        ret nc
        call fb_owner           ; (keeps DE)
        jr nc,.cov              ; a lower block row: fill (not a PT row)
        call ld_get
        or a
        jr z,.f
        ld c,b
        call fb_height_t
        or a
        ret z                   ; another element: nothing to do
        jr .blk
.cov:   push de                 ; the PT / PV row of a box: no wires
        call fb_prow
        pop de
        ret nc
.blk:   ld a,e                  ; wires from ld_pos+1 to E-1
        ld (fb_aw),a
.w:     ld a,(fb_aw)
        dec a
        ld (fb_aw),a
        ld hl,ld_pos
        cp (hl)
        ret z
        ld e,a
        ld a,(ld_row)
        ld d,a
        ld a,FT_WIRE
        ld bc,0
        BCALL ld_put
        ret c
        jr .w

; ---- fb_row_empty: Z if row ld_row has no records
fb_row_empty:
        ld a,(ld_row)
        ld d,a
        ld e,0
.l:     call ld_get
        or a
        ret nz
        inc e
        ld a,e
        cp LD_CPOS+1
        jr c,.l
        ld a,(ld_row)           ; and is not inside a block
        ld d,a
        ld e,0
        call fb_owner
        ccf
        sbc a,a                 ; NC (not covered) -> 0 / Z
        ret

; ---- fb_cmt_text: A = row -> NC: ld_cbuf = its comment; C: no comment
fb_cmt_text:
        ld d,a
        ld e,0
        call ld_find
        ret c
        inc hl
        inc hl
        ld a,(hl)
        cp FT_CMT
        scf
        ret nz
        inc hl
        ld c,(hl)
        ld b,0
        inc hl
        ld de,ld_cbuf
        ld a,c
        or a
        jr z,.e
        ldir
.e:     xor a
        ld (de),a
        ret

; ---- fb_ask_inputs: popup "Inputs (2-4)" -> NC: A = 2..4, C = cancelled
fb_ask_inputs:
        ld hl,txt_fb_inq
        call popup_open
.k:     call kb_wait
        cp K_BREAK
        jr z,.c
        cp K_EDIT
        jr z,.c
        cp '2'
        jr c,.k
        cp '4'+1
        jr nc,.k
        sub '0'
        push af
        call win_close
        pop af
        or a
        ret
.c:     call win_close
        scf
        ret

; ---- fb_nrows: A = rows of the diagram incl. the rows that blocks of the
;      last rows reach into (they have no records of their own)
fb_nrows:
        call ld_nrows
        ld (fn_n),a
        sub FT_MAXIN-1          ; blocks can only start in the last 3 rows
        jr nc,.r
        xor a
.r:     ld d,a
        ld e,0
        call ld_find
.l:     ld de,(lf_end)          ; all records from there: row + height
        or a
        sbc hl,de
        add hl,de
        jr nc,.e
        push hl
        ld d,(hl)
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld c,(hl)
        call fb_height_t
        add a,d
        ld hl,fn_n
        cp (hl)
        jr c,.n
        ld (hl),a
.n:     pop hl
        call ld_skip
        jr .l
.e:     ld a,(fn_n)
        ret

; ---- fb_nnet: SS+DOWN (also of the LD editor): ld_row = the next network = its
;      comment row, or the row after the last -> A = ld_row; C: ld_top changed
fb_nnet:
        ld a,(ld_row)
        call fb_ncmt
        ld (ld_row),a
        call fb_ncmt            ; its last row must be visible too, else its
        ld b,a                  ; comment goes to the top of the screen
        ld a,(ld_top)
        ld c,a
        ld a,(ld_vn)
        add a,c
        cp b
        ld a,(ld_row)
        ret nc
        cp c
        ret z                   ; (it is there already)
        ld (ld_top),a
        scf
        ret

; ---- fb_ncmt: A = row -> A = the next comment row below it, or the row
;      after the last one
fb_ncmt:
        inc a
        ld d,a
        ld e,0
        call ld_find
.l:     call fb_atcmt
        jr nc,.e
        ret z
        call ld_skip
        jr .l
.e:     ld a,(cur_pou)
        call pou_lang
        cp LANG_LD              ; (LD types have other heights)
        jr z,.ld
        call fb_nrows
        jr .m
.ld:    call ld_nrows
.m:     cp LD_MAXROWS
        ret c
        ld a,LD_MAXROWS-1
        ret

; ---- fb_pcmt: A = the last comment row above ld_row, 0: none (also for LD)
fb_pcmt:
        ld de,0
        call ld_find
        ld bc,(ld_row-1)        ; B = ld_row, C = the result
        ld c,0
.l:     call fb_atcmt
        jr nc,.e
        jr nz,.n
        cp b
        jr nc,.e
        ld c,a
.n:     call ld_skip
        jr .l
.e:     ld a,c
        ret

; fb_atcmt: HL = record -> NC: past the last one; C: A = its row, Z = it is a
;      comment (keeps BC, HL)
fb_atcmt:
        ld de,(lf_end)
        or a
        sbc hl,de
        add hl,de
        ret nc
        inc hl
        inc hl
        ld a,(hl)
        dec hl
        dec hl
        and FT_MASK
        cp FT_CMT
        ld a,(hl)
        scf
        ret

; ---- fb_fix_top: keeps ld_row visible; NZ = ld_top changed
fb_fix_top:
        ld a,(ld_top)
        ld b,a
        ld a,(ld_row)
        cp b
        jr c,.up
        sub b
        ld c,a
        ld a,(ld_vn)
        dec a
        cp c
        jr c,.down
        xor a
        ret
.up:    ld (ld_top),a
        or 1
        ret
.down:  ld a,(ld_vn)
        dec a
        ld b,a
        ld a,(ld_row)
        sub b
        ld (ld_top),a
        or 1
        ret

; ---- fb_scr_row: A = grid row -> A = its label row on the screen
fb_scr_row:
        ld b,a
        ld a,(ld_top)
        ld c,a
        ld a,b
        sub c
        add a,a
        ld b,a
        ld a,(ld_vbase)
        add a,b
        ret

; ---- fb_cursor: XORs the signal cells of the cursor position
;      (comment row: a 1 px text cursor behind the end of the comment)
fb_cursor:
        ld a,(ld_row)
        call fb_cmt_text
        push af
        ld a,(ld_row)
        call fb_scr_row
        inc a
        ld b,a
        pop af
        jr c,.elem
        ld hl,txt_fb_sl       ; behind the end of the comment text
        call pt_width           ; (where editing continues)
        ld c,a
        ld hl,ld_cbuf
        call pt_width
        add a,c
        add a,8-1
        ld c,a
        ld d,1
        jr .draw
.elem:  ld a,(ld_pos)
        call fb_pos_x
        ld c,a
        ld d,24
.draw:  ld hl,0x0008
        ld e,PX_XOR
        jp px_span

; fb_pos_x: A = position -> A = x (px) of its first cell (1+3p)*8
fb_pos_x:
        ld c,a
        add a,a
        add a,c
        inc a
        add a,a
        add a,a
        add a,a
        ret

; ============================================================
; drawing
; ============================================================

; ---- fb_draw_view: rows ld_top.. on screen rows ld_vbase.. (ld_vn rows)
fb_draw_view:
        ld hl,fd_cov            ; blocks that start above the view
        ld b,LD_CPOS+1
.z:     ld (hl),0
        inc hl
        djnz .z
        ld a,(ld_top)
        sub FT_MAXIN-1
        jr nc,.r0
        xor a
.r0:    ld (fd_rr),a
.above: ld a,(ld_top)
        ld b,a
        ld a,(fd_rr)
        cp b
        jr nc,.rows
        call fb_row_load
        ld e,0
.ap:    ld d,0
        call fw_get
        call fb_height_t        ; rows left at the top of the view:
        ld hl,fd_rr             ; rr + h - top
        add a,(hl)
        ld hl,ld_top
        sub (hl)
        jr c,.an
        jr z,.an
        ld hl,fd_cov
        add hl,de
        cp (hl)
        jr c,.an
        ld (hl),a
        call fd_setcb
.an:    inc e
        ld a,e
        cp LD_CPOS
        jr c,.ap
        ld hl,fd_rr
        inc (hl)
        jr .above
.rows:  xor a
        ld (fd_i),a
.l:     ld a,(fd_i)
        ld b,a
        ld a,(ld_vn)
        cp b
        ret z
        ld a,b
        call fb_draw_row
        ld hl,fd_i
        inc (hl)
        jr .l

; ---- fb_draw_row: A = visible row index
fb_draw_row:
        ld b,a
        ld a,(ld_top)
        add a,b
        ld (fd_r),a
        call fb_scr_row
        ld (fd_lrow),a
        inc a
        ld (fd_srow),a
        ld a,(fd_lrow)          ; clear both char rows
        ld b,a
        ld c,0
        ld de,0x2000+ATTR_NORMAL
        call scr_fill_attr
        ld a,(fd_srow)
        ld b,a
        ld c,0
        ld de,0x2000+ATTR_NORMAL
        call scr_fill_attr
        ld a,(fd_lrow)
        ld b,a
        call pt_clear_row
        ld a,(fd_srow)
        ld b,a
        call pt_clear_row
        call ld_nrows
        ld b,a
        ld a,(fd_r)
        cp b
        jr c,.in
        ld hl,fd_cov            ; below the last row: only the rest of the
        ld b,LD_CPOS+1          ; blocks from above (e.g. the PT row)
        xor a
.ac:    or (hl)
        inc hl
        djnz .ac
        or a
        ret z
        ld hl,fw_t
        ld b,3*(LD_CPOS+1)
        xor a
.zf:    ld (hl),a
        inc hl
        djnz .zf
        jr .elems
.in:    call fb_row_load
        ld a,(fw_t)
        and FT_MASK
        cp FT_CMT
        jr nz,.elems
        ld a,(fd_r)
        call fb_cmt_text
        jr c,.elems
        ld a,(fd_srow)          ; "// text" in dark green
        ld b,a
        ld c,1
        ld de,0x1E00+ATTR_LDCMT
        call scr_fill_attr
        ld a,(fd_srow)
        ld (pt_row),a
        ld a,8                  ; comments start at the element column
        ld (pt_x),a
        ld hl,txt_fb_sl
        call pt_puts
        ld hl,ld_cbuf
        call pt_puts
        ld a,(fd_srow)
        jp cmt_trim
.elems: xor a
        ld (fd_p),a
.pos:   ld a,(fd_p)
        call fb_pos_x
        ld (fd_x),a
        ld a,(fd_p)
        ld e,a
        ld d,0
        ld hl,fd_cov            ; inside a block from above?
        add hl,de
        ld a,(hl)
        or a
        jr z,.own
        dec (hl)
        ld a,(hl)
        call fb_draw_cov        ; A = rows left below this one (0 = last)
        jr .next
.own:   call fd_cmpcell         ; operand of a compare block on the right?
        jr nz,.next
        call fd_ptcell          ; PT input of a timer on the right?
        jr nz,.next
        ld a,(fd_p)
        ld e,a
        ld d,0
        ld hl,fw_t
        add hl,de
        ld a,(hl)
        ld (fd_t),a
        ld hl,fw_a
        add hl,de
        ld a,(hl)
        ld (ld_ar),a
        ld hl,fw_i
        add hl,de
        ld a,(hl)
        ld (ld_ar+1),a
        call fb_draw_elem
.next:  ld hl,fd_p
        inc (hl)
        ld a,(hl)
        cp LD_CPOS+1
        jr c,.pos
        ret

; ---- fb_draw_elem: fd_t / ld_ar at fd_x of the current row
fb_draw_elem:
        ld a,(fd_t)
        and FT_MASK
        ret z
        cp FT_WIRE
        jr nz,.nw
        ld a,(fd_x)
        ld c,a
        ld d,24
        jp fd_hline
.nw:    cp FT_IN                ; input: "name--" on the signal row
        jr nz,.nin
        call fd_fmt
        ld a,(fd_t)             ; negated: "o" at the end of the line, or at
        rlca                    ; the block input when it leads into a block
        jr nc,.ip
        call fd_dst_block
        jr nz,.ip
        ld bc,15*256+19         ; text up to x+15, line up to x+18
        call fd_in_txt
        ld a,(fd_x)
        add a,19
        jp fd_circle
.ip:    ld bc,20*256+24
        jp fd_in_txt
.nin:   cp FT_OUT               ; output: "-name" right behind the block
        jr nz,.nout
        call fd_fmt
        ld a,(fd_t)             ; negated: "o" at the start, or at the output
        rlca                    ; of the block the signal comes from
        jr nc,.ol
        call fd_src_block
        jr nz,.ol
        ld a,(fd_x)
        call fd_circle
        ld a,(fd_x)
        add a,4
        ld c,a
        ld d,2
        call fd_hline
        ld a,(fd_x)
        add a,7
        jr .ot
.ol:    ld a,(fd_x)
        ld c,a
        ld d,3
        call fd_hline
        ld a,(fd_x)
        add a,4
.ot:    ld (pt_x),a
        ld (fd_tx),a
        ld a,(fd_srow)
        ld (pt_row),a
        call fd_out_lim
        ld (pt_xmax),a
        ld hl,FMT_BUF
        call pt_puts
        ld a,(fd_tx)
        call fd_span
        ld a,255
        ld (pt_xmax),a
        ret
.nout:  ld a,(ld_ar)            ; block: top part
        ld c,a
        ld a,(fd_t)
        call fb_height_t
        or a
        ret z
        ld (fd_h),a
        dec a                   ; the rows below are drawn with their row
        ld e,a
        ld a,(fd_p)
        ld c,a
        ld b,0
        ld hl,fd_cov
        add hl,bc
        ld (hl),e
        ld e,c
        ld d,b
        call fd_setcb
        ld a,(fd_srow)          ; top line in the signal row (the label row
        ld b,a                  ; above the block holds the instance)
        ld a,(fd_x)
        add a,2
        ld c,a
        ld d,20
        ld hl,0x0001
        ld e,PX_SET
        call px_span
        ld a,(fd_srow)
        call fd_sides
        call fd_in_stub
        call fd_out_neg         ; output: "o" at the edge when it goes to a
        jr z,.ostub             ; negated output, else a stub
        ld a,(fd_x)
        add a,21
        call fd_circle
        jr .ob
.ostub: ld a,(fd_x)
        add a,21
        ld c,a
        ld d,3
        call fd_hline
.ob:
        ld a,(fd_h)
        dec a
        call z,fd_bottom
        ; type name inside the block, instance above it
        ld a,(fd_t)
        and FT_MASK
        cp FT_CMP
        call nc,fd_cmpname      ; (GT GE EQ NE LE LT, ADD SUB MUL DIV MOVE)
        add a,a
        ld e,a
        ld d,0
        ld hl,fd_names
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ex de,hl
        ld a,(fd_srow)          ; (small letters, centred at the top)
        ld b,a
        ld a,(fd_x)
        ld c,a
        call pt_tiny_c
        ld a,(fd_t)             ; compute: its output D on the right
        and FT_MASK
        cp FT_MATH
        jr z,.dst
        ld a,(fd_t)             ; FB blocks: instance label above the block
        call fb_kind
        ret z
        call fd_fmt
        jp fd_label
.dst:   ld hl,ld_gext+7         ; its output D: "-MW3" in the cell on the
        ld a,(hl)               ; right (ld_gext: from fd_cmpname); none yet:
        or a                    ; only "-?"
        ld de,FMT_BUF
        jr nz,.dfm
        ld a,'?'
        ld (de),a
        inc de
        jr .dfe
.dfm:   BCALL il_fmt_short
.dfe:
        xor a
        ld (de),a
        ld a,(fd_x)
        add a,24
        ld c,a
        ld d,3
        call fd_hline
        ld a,(fd_x)
        add a,28
        ld (pt_x),a
        add a,22
        jr nc,.dx
        ld a,255
.dx:    ld (pt_xmax),a
        ld a,(fd_srow)
        ld (pt_row),a
        ld hl,FMT_BUF
        call pt_puts
        ld a,255
        ld (pt_xmax),a
        ret

; fw_get: DE = position -> A = B = its type, C = its area (keeps DE)
fw_get: ld hl,fw_t
        add hl,de
        ld a,(hl)
        ld b,a
        ld hl,fw_a
        add hl,de
        ld c,(hl)
        ret

; fb_rowpos: D = ld_row, E = A = ld_pos (the cursor cell)
fb_rowpos:
        ld a,(ld_row)
        ld d,a
        ld a,(ld_pos)
        ld e,a
        ret

; fd_label: FMT_BUF centred in the label row above the element (an instance
;      name: up to 46 px, over the neighbour cells if needed)
fd_label:
        call .nb                ; B = the width it may take: 46 px, 23 next
        ld hl,FMT_BUF           ; to another block (its label is there)
        call pt_width
        cp b
        jr c,.w
        ld a,b
.w:     ld b,a
        srl a
        ld c,a
        ld a,(fd_x)
        add a,12
        sub c
        jr nc,.x
        xor a
.x:     ld (pt_x),a
        add a,b
        jr nc,.m
        ld a,255
.m:     ld (pt_xmax),a
        ld a,(fd_lrow)
        ld (pt_row),a
        ld hl,FMT_BUF
        call pt_puts
        ld a,255
        ld (pt_xmax),a
        ret
.nb:    ld b,23
        ld a,(fd_p)             ; the cells left and right of the block
        ld e,a
        ld d,0
        ld hl,fw_t
        add hl,de
        or a
        jr z,.nr
        dec hl
        call .fbk
        ret nc
        inc hl
.nr:    ld a,(fd_p)
        cp LD_CPOS
        jr nc,.wide
        inc hl
        call .fbk
        ret nc
.wide:  ld b,46
        ret
; .fbk: (HL) is an FB block -> NC (keeps B, HL)
.fbk:   ld a,(hl)
        push hl
        push bc
        call fb_kind
        pop bc
        pop hl
        cp LK_FB
        ret

; fd_text: HL = text in the block at pt_row (x+4, clipped inside)
fd_text:
        ld a,(fd_x)
        add a,4
        ld (pt_x),a
        add a,18                ; up to the right edge of the block
        ld (pt_xmax),a
        call pt_puts
        ld a,255
        ld (pt_xmax),a
        ret

; ---- fb_draw_cov: A = rows of the block left (0 = last row): sides,
;      input stub, bottom line in the last row
fb_draw_cov:
        push af
        ld a,(fd_lrow)
        call fd_sides
        ld a,(fd_srow)
        call fd_sides
        call fd_in_stub
        ld a,(fd_p)             ; timer: its PT pin; counter: R / LD, PV
        ld e,a
        ld d,0
        ld hl,fd_cbt
        add hl,de
        ld a,(hl)
        ld (fd_bt),a
        call ld_isbox
        jr nz,.np
        ld hl,txt_fb_ptl
        ld a,(fd_bt)
        call ld_iscnt
        jr nz,.pin
        pop af                  ; (rows left below)
        push af
        ld hl,txt_fb_pvl
        or a
        jr z,.pin
        ld hl,txt_fb_rl
        ld a,(fd_bt)
        and FT_MASK
        cp FT_CTU
        jr z,.pin
        ld hl,txt_fb_ldl
.pin:   ld a,(fd_srow)
        ld b,a
        ld a,(fd_x)
        add a,4
        ld c,a
        pop af                  ; the last row (PT, PV): 1 px higher, off the
        push af                 ; bottom line of the block
        or a
        jr nz,.p2
        ld a,1
        ld (ft_y),a
.p2:    call pt_tiny
        ld a,2
        ld (ft_y),a
.np:    pop af
        or a
        ret nz
        ; fall through

; fd_bottom: bottom line of the block in the signal row
fd_bottom:
        ld a,(fd_srow)
        ld b,a
        ld a,(fd_x)
        add a,2
        ld c,a
        ld d,20
        ld hl,0x0701
        ld e,PX_SET
        jp px_span

; fd_sides: A = char row -> left and right edge of the block
fd_sides:
        ld b,a
        push bc
        ld a,(fd_x)
        add a,2
        ld c,a
        ld d,1
        ld hl,0x0008
        ld e,PX_SET
        call px_span
        pop bc
        ld a,(fd_x)
        add a,21
        ld c,a
        ld d,1
        ld hl,0x0008
        ld e,PX_SET
        jp px_span

; fd_setcb: E = position -> fd_cbt / fd_cpt = type / PT of the block of the
;      current row there (keeps DE)
fd_setcb:
        push de
        ld d,0
        ld hl,fw_t
        add hl,de
        ld a,(hl)
        ld hl,fd_cbt
        add hl,de
        ld (hl),a
        ld hl,fw_pt
        add hl,de
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld hl,fd_cpt
        add hl,de
        add hl,de
        ld (hl),c
        inc hl
        ld (hl),b
        pop de
        ret

; fd_cmpname: the compare / compute block at (fd_r, fd_p) -> A = its
;      fd_names index (by the operator)
fd_cmpname:
        ld a,(fd_r)
        ld d,a
        ld a,(fd_p)
        ld e,a
        call ld_get
        ld a,(ld_gext+3)
        cp OP_LD
        jr z,.mov
        cp OP_GT
        jr nc,.c
        add a,FD_NMATH          ; ADD..DIV
        ret
.mov:   ld a,FD_NMOVE
        ret
.c:     add a,FD_NCMP
        ret

; fd_cmpcell: the cell left of a value row of a compare block (A, B on its
;      two rows) or a compute block (the same; no B for MOVE) -> NZ if drawn
fd_cmpcell:
        ld a,(fd_p)
        cp LD_CPOS-1
        jp nc,.no
        inc a
        ld e,a
        ld d,0
        ld hl,fw_t              ; a compare / compute block starts on this
        add hl,de               ; row: A
        ld a,(hl)
        and FT_MASK
        cp FT_CMP
        jr z,.a
        cp FT_MATH
        jr nz,.cov
.a:     ld a,(fd_p)             ; its A comes from the compute block on the
        or a                    ; left (its output is drawn there)
        jr z,.a2
        dec a
        ld c,a
        ld b,0
        ld hl,fw_t
        add hl,bc
        ld a,(hl)
        and FT_MASK
        cp FT_MATH
        jr nz,.a2
        or 1
        ret
.a2:
        ld hl,ld_gext
        ld a,(fd_r)
        jr .get
.cov:   ld hl,fd_cov            ; the lower rows of a block on the right
        add hl,de
        ld a,(hl)
        or a
        jr z,.no
        ld (fd_k),a             ; (rows of it below this one + 1)
        ld hl,fd_cbt
        add hl,de
        ld a,(hl)
        and FT_MASK
        cp FT_CMP
        jr z,.c2
        cp FT_MATH
        jr nz,.no
        ld a,(fd_k)
        dec a
        jr nz,.no
        ld hl,ld_gext+4         ; compute, second row: B (not for MOVE)
        ld a,(fd_r)
        dec a
        push hl
        ld d,a
        call ld_get
        pop hl
        ld a,(ld_gext+3)
        cp OP_LD
        jr z,.no
        jr .fmt
.c2:    ld a,(fd_k)             ; compare, second row: B
        dec a
        jr nz,.no
        ld hl,ld_gext+4
        ld a,(fd_r)
        dec a
.get:   push hl
        ld d,a
        call ld_get             ; (keeps E = the block position)
        pop hl
.fmt:   ld a,(hl)               ; no value yet: only the stub of the block
        or a
        jr nz,.fm
        inc a
        ret
.fm:    ld de,FMT_BUF
        BCALL il_fmt_short
        xor a
        ld (de),a
        ld bc,20*256+24
        call fd_in_txt
        or 1
        ret
.no:    xor a
        ret

; fd_ptcell: the cell left of the PT row of a timer: draws "T#..--" and
;      returns NZ; Z: an ordinary cell
fd_ptcell:
        ld a,(fd_p)
        cp LD_CPOS-1
        jr nc,.no
        inc a
        ld e,a
        ld d,0
        ld hl,fd_cov            ; (the last row of the block)
        add hl,de
        ld a,(hl)
        cp 1
        jr nz,.no
        ld hl,fd_cbt
        add hl,de
        ld a,(hl)
        ld (fd_bt),a
        call ld_isbox
        jr nz,.no
        ld hl,fd_cpt
        add hl,de
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld de,FMT_BUF
        ld a,(fd_bt)
        call ld_iscnt
        ld a,AR_KT
        jr nz,.kt
        ld a,AR_K16
.kt:    ld bc,0
        call op_format
        call fd_in_left         ; room: from the left limit to x+20
        ld b,a
        ld a,(fd_x)
        add a,20
        sub b
        ld b,a
        ld hl,FMT_BUF
        call pt_width
        cp b
        jr c,.fit
        jr z,.fit
        ld hl,FMT_BUF+2         ; too long: without "T#" (e.g. "100s")
        ld de,FMT_BUF
.cp:    ld a,(hl)
        ld (de),a
        inc hl
        inc de
        or a
        jr nz,.cp
.fit:   ld bc,20*256+24
        call fd_in_txt
        or 1
        ret
.no:    xor a
        ret

; fd_in_stub: input of the block on this row: "o" right in front of the
;      block edge when the signal comes from a negated input, else a stub
fd_in_stub:
        call fd_src_neg
        jp z,fd_stubs
        ld a,(fd_srow)          ; clear the line inside the circle
        ld b,a
        ld a,(fd_x)
        dec a
        ld c,a
        ld d,3
        ld hl,0x0401
        ld e,PX_CLR
        call px_span
        ld a,(fd_x)
        sub 2
        jp fd_circle

; fd_src_neg: NZ if the signal of this row at fd_p comes (through wires)
;      from a negated input
fd_src_neg:
        ld a,(fd_p)
.l:     or a
        jr z,.no
        dec a
        ld e,a
        ld d,0
        ld hl,fw_t
        add hl,de
        ld a,(hl)
        ld b,a
        and FT_MASK
        cp FT_WIRE
        jr nz,.nw
        ld a,e
        jr .l
.nw:    cp FT_IN
        jr nz,.no
        ld a,b
        and FT_NEG
        ret
.no:    xor a
        ret

; fd_dst_block: NZ if the signal of this row at fd_p leads (through wires)
;      into a block (its first row or a row it covers)
fd_dst_block:
        ld a,(fd_p)
.l:     inc a
        cp LD_CPOS
        jr nc,.no
        ld e,a
        ld d,0
        ld hl,fd_cov
        add hl,de
        ld a,(hl)
        or a
        ret nz                  ; covered by a block from above
        call fw_get
        and FT_MASK
        cp FT_WIRE
        jr nz,.nw
        ld a,e
        jr .l
.nw:    ld a,b
        call fb_height_t
        or a
        ret
.no:    xor a
        ret

; fd_out_neg: NZ if the output of the block at fd_p leads (through wires)
;      to a negated output
fd_out_neg:
        ld a,(fd_p)
.l:     inc a
        cp LD_CPOS+1
        jr nc,.no
        ld e,a
        ld d,0
        ld hl,fw_t
        add hl,de
        ld a,(hl)
        ld b,a
        and FT_MASK
        cp FT_WIRE
        jr nz,.nw
        ld a,e
        jr .l
.nw:    cp FT_OUT
        jr nz,.no
        ld a,b
        and FT_NEG
        ret
.no:    xor a
        ret

; fd_src_block: NZ if the signal of this row at fd_p comes (through wires)
;      from the output of a block
fd_src_block:
        ld a,(fd_p)
.l:     or a
        jr z,.no
        dec a
        ld e,a
        ld d,0
        call fw_get
        and FT_MASK
        cp FT_WIRE
        jr nz,.nw
        ld a,e
        jr .l
.nw:    ld a,b
        call fb_height_t
        or a
        ret
.no:    xor a
        ret

; fd_stubs: input stub of this row (left of the block)
fd_stubs:
        ld a,(fd_x)
        ld c,a
        ld d,3
        ; fall through
; fd_hline: C = x, D = width -> line 4 of the signal row
fd_hline:
        ld a,(fd_srow)
        ld b,a
        ld hl,0x0401
        ld e,PX_SET
        jp px_span

; fd_circle: A = x -> "o" (negation) on the signal row
fd_circle:
        ld (pt_x),a
        ld a,(fd_srow)
        ld (pt_row),a
        ld a,'o'
        jp pt_putc

; fd_fmt: ld_ar -> FMT_BUF (address or symbol)
fd_fmt: BCALL ld_fmt_ar
        ret


; fd_in_txt: FMT_BUF right-aligned to x+B on the signal row (it may reach
;      into the empty cells on the left), then the line up to x+C-1
fd_in_txt:
        push bc
        call fd_in_left
        ld (fd_l),a
        ld a,(fd_srow)
        ld (pt_row),a
        pop bc
        push bc
        ld a,(fd_x)
        add a,b
        ld (pt_xmax),a
        ld c,a
        ld hl,FMT_BUF
        call pt_width
        ld b,a
        ld a,c                  ; start = right edge - width, not left of L
        sub b
        jr c,.lim
        ld hl,fd_l
        cp (hl)
        jr nc,.st
.lim:   ld a,(fd_l)
.st:    ld (pt_x),a
        ld (fd_tx),a
        ld hl,FMT_BUF
        call pt_puts
        ld a,(fd_tx)
        call fd_span
        ld a,255
        ld (pt_xmax),a
        pop bc
        ld a,(fd_x)
        add a,c
        ld b,a                  ; end of the line
        ld a,(pt_x)
        ld c,a
        ld a,b
        sub c
        ret c
        ret z
        ld d,a
        jp fd_hline

; fd_in_left: A = leftmost x for an input label: its cell plus the empty
;      cells on its left (the left margin at position 0)
fd_in_left:
        ld a,(fd_x)
        ld c,a
        ld a,(fd_p)
.l:     or a
        jr z,.edge
        dec a
        ld e,a
        ld d,0
        ld hl,fw_t
        add hl,de
        ld b,(hl)
        ld hl,fd_cov
        add hl,de
        ld a,(hl)
        or b
        jr nz,.e
        ld a,c
        sub 24
        ld c,a
        ld a,e
        jr .l
.edge:  ld c,0                  ; up to the screen edge
.e:     ld a,c
        ret

; fd_out_lim: A = clipping x of an output label: its cell plus the empty
;      cells behind it
fd_out_lim:
        ld a,(fd_x)
        add a,23
        ld c,a
        ld a,(fd_p)
.l:     inc a
        cp LD_CPOS+1
        jr nc,.e
        ld e,a
        ld d,0
        ld hl,fw_t
        add hl,de
        ld b,(hl)
        ld hl,fd_cov
        add hl,de
        ld a,(hl)
        or b
        jr nz,.e
        ld a,c
        add a,24
        jr c,.e
        ld c,a
        ld a,e
        jr .l
.e:     ld a,c
        ret

; block names by type
fd_names:
        dw 0, 0, 0, 0, fdn_and, fdn_or, fdn_ton, fdn_tof
        dw fdn_xor, fdn_not, fdn_sr, fdn_rs, fdn_tp, fdn_rt, 0, fdn_ft
        dw fdn_ctu, fdn_ctd, 0, 0
        dw fdn_gt, fdn_ge, fdn_eq, fdn_ne, fdn_le, fdn_lt      ; FD_NCMP + op
        dw fdn_add, fdn_sub, fdn_mul, fdn_div, fdn_move         ; FD_NMATH + op
FD_NCMP  EQU 20-OP_GT
FD_NMATH EQU 26-OP_ADD
FD_NMOVE EQU 30
fdn_add: db "ADD",0
fdn_sub: db "SUB",0
fdn_mul: db "MUL",0
fdn_div: db "DIV",0
fdn_move: db "MOVE",0
fdn_gt:  db "GT",0
fdn_ge:  db "GE",0
fdn_eq:  db "EQ",0
fdn_ne:  db "NE",0
fdn_le:  db "LE",0
fdn_lt:  db "LT",0
fdn_ctu: db "CTU",0
fdn_ctd: db "CTD",0
fdn_and: db "AND",0
fdn_or:  db "OR",0
fdn_xor: db "XOR",0
fdn_not: db "NOT",0
fdn_sr:  db "SR",0
fdn_rs:  db "RS",0
fdn_rt:  db "RTRG",0
fdn_ft:  db "FTRG",0
fdn_ton: db "TON",0
fdn_tof: db "TOF",0
fdn_tp:  db "TP",0

; ---- fb_row_load: A = row -> fw_t / fw_a / fw_i [position] (0 = empty),
;      fw_pt [position] = PT of a timer block
fb_row_load:
        ld (fw_row),a
        ld hl,fw_t
        ld b,3*(LD_CPOS+1)
        xor a
.z:     ld (hl),a
        inc hl
        djnz .z
        ld a,(fw_row)
        ld d,a
        ld e,0
        call ld_find
.l:     push hl
        ld de,(lf_end)
        or a
        sbc hl,de
        pop hl
        ret nc
        ld a,(fw_row)
        cp (hl)
        ret nz
        push hl
        inc hl
        ld e,(hl)
        ld a,e
        cp LD_CPOS+1
        jr nc,.n
        ld d,0
        inc hl
        ld a,(hl)               ; type, area, index
        inc hl
        ld b,(hl)
        inc hl
        ld c,(hl)
        push hl
        ld hl,fw_t
        add hl,de
        ld (hl),a
        ld hl,fw_a
        add hl,de
        ld (hl),b
        ld hl,fw_i
        add hl,de
        ld (hl),c
        pop hl
        call ld_isbox
        jr nz,.n
        inc hl                  ; timer: PT
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld hl,fw_pt
        add hl,de
        add hl,de
        ld (hl),c
        inc hl
        ld (hl),b
.n:     pop hl
        call ld_skip
        jr .l

; ---- fb_set_state: simulation colours of the visible inputs, outputs
;      and FB blocks (signal row: input line, output start, block middle):
;      TRUE = black on bright green
fb_set_state:
        ld a,(cur_pou)
        call pou_body
        push hl
        add hl,bc
        ld (fs_end),hl
        pop hl
        ld a,b
        or c
        ret z
        inc hl
        xor a
        ld (fs_k),a
.l:     push hl
        ld de,(fs_end)
        or a
        sbc hl,de
        pop hl
        ret nc
        push hl
        call .rec
        pop hl
        call ld_skip
        jr .l
.rec:   push hl                 ; logic block: its number (monitor bit)
        inc hl
        inc hl
        ld a,(hl)
        pop hl
        call fb_is_lg
        jr nz,.r0
        ld a,(fs_k)
        ld (fs_li),a
        inc a
        ld (fs_k),a
.r0:    ld a,(ld_top)           ; visible row?
        ld b,a
        ld a,(hl)
        sub b
        ret c
        ld c,a
        ld a,(ld_vn)
        dec a
        cp c
        ret c
        ld a,(hl)
        call fb_scr_row
        inc a
        ld (fs_row),a
        inc hl
        ld a,(hl)
        ld (fs_p),a
        inc hl
        ld a,(hl)
        ld (fs_t),a
        inc hl
        ld b,(hl)
        inc hl
        ld c,(hl)
        and FT_MASK
        cp FT_MATH              ; compute: not coloured
        ret z
        ld e,3                  ; colour cell: input = right (its line),
        cp FT_IN                ; output = left, block = middle
        jr z,.opc
        ld e,1
        cp FT_OUT
        jr z,.opc
        ld e,2
        ld a,e
        ld (fs_off),a
        ld a,(fs_t)             ; FB block: its Q
        call fb_kind
        jr z,.lgc
        ld a,(fs_t)
        and FT_MASK
        ld b,AR_FBM+0x20        ; Q (TON/TOF/TP), Q1 (SR/RS)
        cp FT_CTU
        jr z,.q3
        cp FT_CTD
        jr z,.q3
        cp FT_RTRIG
        jr z,.q1
        cp FT_FTRIG
        jr nz,.op
.q1:    ld b,AR_FBM+0x10        ; R_TRIG/F_TRIG: Q
        jr .op                  ; (fs_off = 2: the middle cell)
.q3:    ld b,AR_FBM+0x30        ; counters: Q
        jr .op
.opc:   ld a,e
        ld (fs_off),a
.op:    ld a,b
        ld de,0
        call cp_operand_av
        ret c
        ld a,(cp_mode)
        cp VM_MB
        ret nz
        ld hl,(cp_arg)
        call rt_byte
        ld hl,cp_arg3
        and (hl)                ; state of the variable (a negation is
        ld e,ATTR_NORMAL        ; shown only by the o)
        jr z,.set
        ld e,ATTR_FBON
.set:   ld a,(fs_off)           ; input / output: the cells of its name
        cp 2
        jr z,.blk
        ld a,(fs_row)
        ld b,a
        ld a,(fs_p)
        ld c,a
        push de
        call fs_ent
        pop de
        ld c,(hl)               ; first .. last column
        inc hl
        ld a,(hl)
        sub c
        ret c
        inc a
        ld d,a
        ld a,(fs_row)
        ld b,a
        push de
        call attr_addr
        pop de
.fl:    ld (hl),e
        inc hl
        dec d
        jr nz,.fl
        ret
.lgc:   ld a,(fs_t)             ; logic block: its monitor bit
        call fb_is_lg
        ret nz
        call .bit
        jr .blk
.bit:   ld e,ATTR_NORMAL        ; E = colour of monitor bit fs_li
        ld a,(fs_li)
        cp 64
        ret nc
        ld c,a
        rrca
        rrca
        rrca
        and 7
        ld e,a
        ld d,0
        ld hl,RT_LGC
        add hl,de
        ld a,c
        and 7
        ld e,a
        push hl
        ld hl,bit_masks
        add hl,de
        ld a,(hl)
        pop hl
        and (hl)
        ld e,ATTR_NORMAL
        ret z
        ld e,ATTR_FBON
        ret
.blk:   ld a,(fs_p)
        ld c,a
        add a,a
        add a,c
        ld hl,fs_off
        add a,(hl)              ; cell 1+3p .. 3+3p
        ld c,a
        ld a,(fs_row)
        ld b,a
        call attr_addr
        ld (hl),e
        ret

; fb_is_lg: A = type -> Z if it has a monitor bit: AND / OR / XOR / NOT and
;   compares (as fc_is_lg in fbd_comp.asm)
fb_is_lg:
        and FT_MASK
        cp FT_CMP
        ret z
        cp FT_AND
        ret z
        cp FT_OR
        ret z
        cp FT_XOR
        ret z
        cp FT_NOT
        ret

; fd_span: A = x where the name of an input / output starts, pt_x = its
;      end -> fs_span entry of (fd_srow, fd_p) = its first / last attribute
;      column (coloured by fb_set_state)
fd_span:
        rrca
        rrca
        rrca
        and 0x1F
        ld e,a
        ld a,(pt_x)
        dec a
        rrca
        rrca
        rrca
        and 0x1F
        cp e
        jr nc,.d
        ld a,e
.d:     ld d,a
        ld a,(fd_srow)
        ld b,a
        ld a,(fd_p)
        ld c,a
        push de
        call fs_ent
        pop de
        ld (hl),e
        inc hl
        ld (hl),d
        ret

; fs_ent: B = screen row, C = position -> HL = its fs_span entry
fs_ent: ld a,b
        add a,a
        ld e,a
        add a,a
        add a,a
        add a,e
        add a,c
        ld l,a
        ld h,0
        add hl,hl
        ld de,fs_span
        add hl,de
        ret

; ---- fb_sp_scr: the simulation screen was shifted by one diagram row (2 screen
;      rows, 1-18): the fs_span entries too; Z = content up (keeps AF)
fb_sp_scr:
        push af
        ld hl,fs_span+3*20
        ld de,fs_span+1*20
        jr z,.m
        ex de,hl
.m:     ld bc,16*20
        call memmove
        pop af
        ret

; ---- fb_info: status bar: block / operand, symbol name and comment
fb_info:
        call fb_pt_cell         ; PT input: info of its timer
        jr c,fb_info0
        ld hl,(ld_row)          ; (ld_row, ld_pos)
        push hl
        call fb_to_timer
        call fb_info0
        pop hl
        ld (ld_row),hl
        ret
fb_info0:
        ld hl,0
        ld (st_left),hl
        call fb_cur_get
        push af                 ; compare / compute: the expression
        and FT_MASK
        cp FT_CMP
        jr c,.nw
        pop af
        BCALL wx_fmt
        ld (st_left),hl
        jp status_left
.nw:    pop af
        ld a,b
        ld (ld_ar),a
        ld a,c
        ld (ld_ar+1),a
        ld de,FB_INFOB
        ld (fi_p),de
        ld a,(fb_t)
        call ld_isbox
        jr nz,.nbx
        call fd_fmt             ; "TON1 PT=T#4s " in front of the comment
        ld hl,FMT_BUF
        ld de,FB_INFOB
        call put_str
        ld a,(fb_t)             ; " PT=T#4s" / " PV=10"
        call ld_iscnt
        ld hl,txt_fb_pt
        ld a,AR_KT
        jr nz,.it
        ld hl,txt_fb_pv
        ld a,AR_K16
.it:    push af
        call put_str
        pop af
        ld hl,(ld_gpt)
        ld bc,0
        call op_format
        ld a,' '
        ld (de),a
        inc de
        xor a
        ld (de),a
        ld (fi_p),de
        ld hl,FB_INFOB
        ld (st_left),hl
.nbx:   ld a,(fb_t)
        and FT_MASK
        cp FT_IN
        jr z,.sym
        cp FT_OUT
        jr z,.sym
        ld a,(fb_t)
        call fb_kind
        jr z,.show
.sym:   ld a,(ld_ar)
        and AR_MASK
        cp AR_FBM
        ld a,(ld_ar)
        jr nz,.a
        ld a,AR_FBI
.a:     ld b,a
        ld a,(ld_ar+1)
        ld c,a
        ld a,b
        call sym_find_addr
        jr c,.show
        ld de,(fi_p)
        call sym_stext          ; symbol name (inverted), then the comment
        ld hl,FB_INFOB
        ld (st_left),hl
.show:  jp status_left

; ---- fb_pick: element picker. A = current type -> NC: A = chosen type
;      (incl. FT_NEG); C = cancelled
FP_COLS EQU 13
fb_pick:
        ld (fk_cur),a
        call fb_list
        ld (fk_list),hl
        ld bc,0                 ; B = count, C = selection
.cnt:   ld a,(hl)
        cp 0xFF
        jr z,.cd
        ld e,a
        ld a,(fk_cur)
        cp e
        jr nz,.cn
        ld c,b
.cn:    inc b
        call fk_next
        jr .cnt
.cd:    ld a,b
        ld (fk_n),a
        ld a,c
        ld (fk_sel),a
        ld a,b
        add a,2
        ld d,a
        ld a,24
        sub d
        srl a
        ld b,a
        ld c,(32-FP_COLS)/2
        ld e,FP_COLS
        call win_open
        ld hl,(fk_list)
        ld a,(win_r)
        inc a
        ld (fk_row),a
.it:    ld a,(hl)
        cp 0xFF
        jr z,.drawn
        push hl
        inc hl
        inc hl
        ld a,(fk_row)
        ld (pt_row),a
        ld a,(win_c)
        inc a
        add a,a
        add a,a
        add a,a
        ld (pt_x),a
        call pt_puts
        pop hl
        call fk_next
        ld hl,fk_row
        inc (hl)
        ld hl,(fk_ptr)
        jr .it
.drawn: call fk_inv
.key:   call kb_wait
        cp K_MOUSE              ; a click on an item, or outside
        jr nz,.nm
        ld a,(fk_n)
        ld b,1
        BCALL ms_item
        jp c,.cancel
        ld b,a
        jr .hkf
.nm:    cp K_UP
        jr z,.up
        cp K_DOWN
        jr z,.down
        cp K_ENTER
        jr z,.ok
        cp K_BREAK
        jr z,.cancel
        cp K_EDIT
        jr z,.cancel
        call to_upper           ; shortcut key
        ld c,a
        ld hl,(fk_list)
        ld b,0
.hk:    ld a,(hl)
        cp 0xFF
        jr z,.key
        inc hl
        ld a,(hl)
        dec hl
        cp c
        jr z,.hkf
        call fk_next
        inc b
        jr .hk
.hkf:   ld a,b
        ld (fk_sel),a
        jr .ok
.up:    call fk_inv
        ld a,(fk_sel)
        or a
        jr nz,.u1
        ld a,(fk_n)
.u1:    dec a
        jr .mv
.down:  call fk_inv
        ld a,(fk_sel)
        inc a
        ld hl,fk_n
        cp (hl)
        jr c,.mv
        xor a
.mv:    ld (fk_sel),a
        call fk_inv
        jr .key
.ok:    ld hl,(fk_list)
        ld a,(fk_sel)
        or a
        jr z,.o2
        ld b,a
.o1:    call fk_next
        djnz .o1
.o2:    ld a,(hl)
        push af
        call win_close
        pop af
        or a
        ret
.cancel:
        call win_close
        scf
        ret

; fk_next: HL = item -> next item ([type][key][label 0]); also in fk_ptr
fk_next:
        inc hl
        inc hl
.l:     ld a,(hl)
        inc hl
        or a
        jr nz,.l
        ld (fk_ptr),hl
        ret

; fk_inv: inverts the selected item row of the picker
fk_inv: ld a,(win_r)
        inc a
        ld b,a
        ld a,(fk_sel)
        add a,b
        ld b,a
        ld a,(win_c)
        add a,a
        add a,a
        add a,a
        add a,2
        ld c,a
        ld d,FP_COLS*8-4
        ld hl,0x0008
        ld e,PX_XOR
        jp px_span

; picker items: type, shortcut key, label
fb_pick_i:
        db FT_IN,        'I',"Input",0
        db FT_IN|FT_NEG, 'N',"Negated input",0
        db FT_WIRE,      '-',"Wire",0
        db FT_AND,       'A',"AND",0
        db FT_OR,        'O',"OR",0
        db FT_XOR,       'X',"XOR",0
        db FT_NOT,       '!',"NOT",0
        db FT_SR,        'S',"SR flip-flop",0
        db FT_RS,        'R',"RS flip-flop",0
        db FT_RTRIG,     'P',"RT rising edge",0
        db FT_FTRIG,     'E',"RF falling edge",0
        db FT_TON,       'T',"TON timer",0
        db FT_TOF,       'F',"TOF timer",0
        db FT_TP,        'U',"TP pulse",0
        db FT_CTU,       'K',"CTU counter",0
        db FT_CTD,       'D',"CTD counter",0
        db FT_CMP,       'G',"Compare",0
        db FT_MATH,      'M',"Compute",0
        db 0xFF
fb_pick_l:
        db FT_IN,        'I',"Input",0
        db FT_IN|FT_NEG, 'N',"Negated input",0
        db FT_WIRE,      '-',"Wire",0
        db FT_AND,       'A',"AND",0
        db FT_OR,        'O',"OR",0
        db FT_XOR,       'X',"XOR",0
        db FT_NOT,       '!',"NOT",0
        db FT_SR,        'S',"SR flip-flop",0
        db FT_RS,        'R',"RS flip-flop",0
        db FT_RTRIG,     'P',"RT rising edge",0
        db FT_FTRIG,     'E',"RF falling edge",0
        db FT_TON,       'T',"TON timer",0
        db FT_TOF,       'F',"TOF timer",0
        db FT_TP,        'U',"TP pulse",0
        db FT_CTU,       'K',"CTU counter",0
        db FT_CTD,       'D',"CTD counter",0
        db FT_CMP,       'G',"Compare",0
        db FT_MATH,      'M',"Compute",0
        db FT_OUT,       'Q',"Output",0
        db FT_OUT|FT_NEG,'W',"Negated output",0
        db 0xFF
fb_pick_o:
        db FT_OUT,       'Q',"Output",0
        db FT_OUT|FT_NEG,'N',"Negated output",0
        db 0xFF

txt_fb_inq:  db "Number of inputs (2-4)?",0,0
txt_fb_sl:   db "// ",0
txt_fb_pt:   db " PT=",0
txt_fb_pv:   db " PV=",0
txt_fb_ptl:  db "PT",0
txt_fb_pvl:  db "PV",0
txt_fb_rl:   db "R",0
txt_fb_ldl:  db "LD",0
err_fb_room: db "No room for the block",0
err_fb_mout: db "Here is the output of the block",0
err_fb_lnk:  db "A is the result on the left",0
err_fb_src:  db "No signal here (nothing on the left)",0
err_fb_ptl:  db "Right of it is the PT of a timer",0

fb_pou:   db 0xFF
fb_t:     db 0
fb_newt:  db 0
fb_oldt:  db 0
fb_kind_v: db 0
fb_aw:    db 0
fr_h:     db 0
fr_k:     db 0
fr_x:     db 0
fb_olda:  db 0
fm_h:     db 0
fm_h0:    db 0
fm_r0:    db 0
fm_r1:    db 0
fm_rr:    db 0
fm_q:     db 0
fm_t:     db 0
fm_n:     db 0
fd_tx:    db 0
fs_k:     db 0
fs_li:    db 0
fs_span:  ds 24*10*2
fm_p:     db 0
fd_bt:    db 0
fk_q:     db 0
fk_c:     db 0
fk_el:    db 0
fm_err:   db 0
fb_hh:    db 0
fb_ins:   db 0
fb_oldc:  db 0
fb_oldpt: dw 0
fi_x:     db 0
fn_n:     db 0
fb_key:   db 0
fpt_row:    db 0
fpt_pos:    db 0
fw_row:   db 0
fw_t:     ds LD_CPOS+1
fw_a:     ds LD_CPOS+1
fw_i:     ds LD_CPOS+1
fw_pt:    ds 2*(LD_CPOS+1)
fd_cbt:   ds LD_CPOS+1          ; type of the block covering the position
fd_cpt:   ds 2*(LD_CPOS+1)      ; its PT (timers)
fd_cov:   ds LD_CPOS+1          ; rows of a block still to draw (per position)
fd_rr:    db 0
fd_i:     db 0
fd_r:     db 0
fd_k:     db 0
fb_wsh:   db 0              ; fb_wroom moved the network (undo on "no room")
fb_vrow:  db 0              ; .tkey: the row of the cursor (A or B)
fb_lnk:   db 0              ; .place: A comes from a compute block (1)
fb_lnkd:  dw 0              ;   its D              ; fd_cmpcell: rows of the block left
fb_oldx:  ds 9              ; .place: operands of the old element (undo)
fd_p:     db 0
fd_x:     db 0
fd_t:     db 0
fd_h:     db 0
fd_l:     db 0
fd_lrow:  db 0
fd_srow:  db 0
fs_end:   dw 0
fs_row:   db 0
fs_p:     db 0
fs_t:     db 0
fs_off:   db 0
fi_p:     dw 0
fk_cur:   db 0
fk_list:  dw 0
fk_ptr:   dw 0
fk_n:     db 0
fk_sel:   db 0
fk_row:   db 0
