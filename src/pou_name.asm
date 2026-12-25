; ============================================================
; pou_name.asm - POU list: the popups for name and comment, column names (DATA bank)
; ============================================================
; ---- input_pou_name: A = own slot (0xFF = new)  (DATA bank, BCALL)
;      the text starts with the name of the slot
;      NC: name8 = valid name, C = cancelled
input_pou_name:
        ld (ipn_slot),a
        ld hl,name_buf
        ld (hl),0
        cp 0xFF
        jr z,.again
        ex de,hl
        call pou_entry
        call name_unpad
.again: ld hl,txt_name_q
        call popup_open
        ld a,(win_r)
        add a,2
        ld b,a
        ld a,(win_bx)
        add a,8                 ; same x as the popup text
        ld c,a
        ld hl,name_buf
        ld de,0x0801
        call ui_input
        push af
        call win_close
        pop af
        ret c
        ; check characters
        ld hl,name_buf
        ld a,(hl)
        call is_alpha
        jr c,.bad
.chk:   inc hl
        ld a,(hl)
        or a
        jr z,.chkok
        cp '_'
        jr z,.chk
        call is_alpha
        jr nc,.chk
        call is_digit
        jr nc,.chk
.bad:   ld hl,err_bad_name
        call ui_error
        jr .again
.chkok: ; must not be an operand (address, FB, keyword)
        ld hl,name_buf
        call op_parse
        jr c,.notop
        and AR_MASK
        cp AR_POU
        jr z,.dup
        ld hl,name_buf          ; the name of a symbol?
        call sym_find_name
        ld hl,err_sym_used
        jr nc,.rerr
        ld hl,err_reserved
.rerr:  call ui_error
        jr .again
.dup:   ld a,(ipn_slot)
        cp c
        jr z,.notop2        ; own name (rename without change)
        ld hl,err_name_used
        call ui_error
        jr .again
.notop: ; IL instruction names are reserved too
        ld hl,name_buf
        call il_mnem_find
        jr c,.notop2
        ld hl,err_reserved
        call ui_error
        jp .again
.notop2:
        ld hl,name_buf
        call name_pad
        or a
        ret

ipn_slot: db 0
name_buf: ds 10
txt_name_q:    db "POU name (A-Z, 0-9, _):",0," ",0," ",0,0
err_sym_used:  db "Name used by a symbol",0

; ---- pou_set_cmt: A = slot, ipc_buf = comment -> stored in the POU table
pou_set_cmt:
        call undo_save
        call pou_entry
        ld de,PE_CMT
        add hl,de
        ex de,hl
        ld hl,ipc_buf
        ld bc,POU_CMAX
        ldir
        ret

; ---- input_pou_cmt: A = slot -> popup to edit the comment; C = cancelled (BCALL)
input_pou_cmt:
        ld (ipn_slot),a
        call pou_entry
        ld de,PE_CMT
        add hl,de
        ld de,ipc_buf
        ld bc,POU_CMAX
        ldir
        xor a
        ld (de),a
        ld hl,txt_cmt_q
        call popup_open
        ld a,(win_r)
        add a,2
        ld b,a
        ld a,(win_bx)
        add a,8
        ld c,a
        ld hl,ipc_buf
        ld de,POU_CMAX*256+4    ; case kept, first letter as with CAPS LOCK
        call ui_input
        push af
        call win_close
        pop af
        ret c
        ld a,(ipn_slot)
        jp pou_set_cmt

ipc_buf: ds POU_CMAX+1
txt_cmt_q:  db "Comment for the POU (optional):",0," ",0," ",0,0

; ---- pou_draw_header: the column names of the POU list (BCALL)
pou_draw_header:
        ld bc,(POU_LIST_ROW-1)*256      ; column names in dark blue
        ld de,0x2000+ATTR_TITLE
        call scr_fill_attr
        ld b,POU_LIST_ROW-1
        call pt_clear_row
        ld a,POU_LIST_ROW-1
        ld (pt_row),a
        ld a,PL_X_NAME
        ld (pt_x),a
        ld hl,txt_h_name
        call pt_puts
        ld a,PL_X_LANG
        ld (pt_x),a
        ld hl,txt_h_lang
        call pt_puts
        ld hl,txt_h_size
        ld a,PL_X_SIZE
        call pt_puts_r
        ld a,PL_X_CMT
        ld (pt_x),a
        ld hl,txt_h_cmt
        jp pt_puts

txt_h_name: db "POU Name",0
txt_h_lang: db "Language",0
txt_h_size: db "Size",0
txt_h_cmt:  db "Comment",0
