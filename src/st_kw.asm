; ============================================================
; st_kw.asm - the Structured Text keywords for lx_kwfind (st_lex.asm),
;             included twice like it, above the IM2 table (TAIL)
; ============================================================
; lx_kwtab: per length (2-10) the low address of its keywords, then the
; groups [KW_* id][text] ... 0; all within one page.
        db lx_kw0&0xFF          ; (length 1: none)
lx_kwtab:
        db lx_kw2&0xFF
        db lx_kw3&0xFF
        db lx_kw4&0xFF
        db lx_kw5&0xFF
        db lx_kw6&0xFF
        db lx_kw7&0xFF
        db lx_kw8&0xFF
        db lx_kw9&0xFF
        db lx_kw10&0xFF
lx_kw2:   db 1,"IF",7,"OF",10,"TO",11,"BY"
        db 12,"DO",22,"OR"
        db 0
lx_kw3:   db 9,"FOR",21,"AND",23,"XOR",24,"NOT"
        db 25,"MOD",26,"VAR",32,"INT"
        db 0
lx_kw4:   db 2,"THEN",4,"ELSE",6,"CASE",19,"EXIT"
        db 31,"BOOL",33,"TIME"
        db 0
lx_kw5:   db 3,"ELSIF",14,"WHILE",17,"UNTIL"
        db 0
lx_kw6:   db 5,"END_IF",16,"REPEAT",20,"RETURN"
        db 0
lx_kw7:   db 13,"END_FOR",30,"END_VAR"
        db 0
lx_kw8:   db 8,"END_CASE"
        db 0
lx_kw9:   db 15,"END_WHILE",28,"VAR_INPUT"
        db 0
lx_kw10:  db 18,"END_REPEAT",27,"VAR_GLOBAL",29,"VAR_OUTPUT"
lx_kw0:  db 0
