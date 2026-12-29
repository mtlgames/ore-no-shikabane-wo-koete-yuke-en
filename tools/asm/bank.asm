; English text bank: see tools/textbank.py and docs/re/english.md.
; A string too long for its place becomes the stub 1A x y 00; x y give its offset in the bank of the loaded module.
; The bank is appended to the module file, copied to the top of the module's data heap after the load, and the heap
; is made that much smaller. This code and its table lie over 35 small kanji of the 16x16 font (the stat panels'
; symbols), which the English script no longer prints.
.psx
.open EXEFILE, 0x8000F800

CURSOR  equ 0x8008F6B8          ; the interpreter's read pointer
PUSH    equ 0x8001EDD4          ; call a sub-string
DONE    equ 0x8001EBEC          ; print_line_one's epilogue
PROG_READ equ 0x80019E18
MODULE  equ 0x80061C90          ; module index << 4 | entry

.org 0x80011994 + 0x1A * 4      ; interpreter dispatch: code 1A was unused
    .word stub_code

.org 0x80011994 + 0x1B * 4      ; code 1B was unused too
    .word far_code

.org 0x80011994 + 0x1D * 4      ; code 1D was unused: a name (tools/namecode.py)
    .word name_code

.org 0x80017B30                 ; the dispatcher's module load
    jal load_hook

.org 0x8001DD34                 ; sprintf: a stubbed format string (the delay slot keeps sw a2,8(sp))
    j sprintf_hook

.org 0x8002ACF0                 ; InitHeap_dat
    j heap_hook
    nop

.org 0x80049E6C
.area 35 * 32, 0
bank_base:
    .word 0                     ; 0 while no bank is loaded
table:
    .fill 24 * 12, 0            ; per module: source, bytes, destination (written by textbank.py)

; Stands in for strlen where the game sizes a window by it (insert.MEASURED; keep it first, the address is used).
; a0 = string -> v0 = its drawn width in 8 px cells. strlen would see only a stub's few bytes.
measure:                        ; a1 pointer, a2 pixels, a3 narrow offset, v1 where to resume after a stub
    move t9, ra
    move a1, a0
    move a2, zero
    move a3, zero
    move v1, zero
    move t8, zero               ; where to resume after a name
@@next:
    lbu t0, 0(a1)
    addiu a1, a1, 1
    beqz t0, @@end
    sltiu t2, t0, 0x20
    bnez t2, @@control
    sltiu t2, t0, 0x7F
    beqz t2, @@wide
    addiu t0, t0, -0x20
    addu t0, t0, a3
    sll t0, t0, 4
    li t2, 0x80048F48           ; the font; byte 15 of a glyph is its advance
    addu t2, t2, t0
    lbu t2, 15(t2)
    j @@next
    addu a2, a2, t2
@@wide:                         ; t0 = byte - 0x20: A0-DF are one byte (half-width kana, blank)
    addiu t2, t0, -0x80
    sltiu t2, t2, 0x40
    bnez t2, @@next
    addiu a2, a2, 16
    j @@next
    addiu a1, a1, 1
@@control:
    li t2, 0x1A
    beq t0, t2, @@bank
    li t2, 0x1B
    beq t0, t2, @@far
    li t2, 0x1D
    beq t0, t2, @@name
    li t2, 0x04
    beq t0, t2, @@next
    li a3, 0x60                 ; {narrow}; no window measured here switches back
    li t2, 0x1137D580           ; codes with one argument: 07 08 0C 0E 10 11 13 15 17 18 1C
    srlv t2, t2, t0
    andi t2, t2, 1
    j @@next
    addu a1, a1, t2
@@bank:
    lbu t0, 0(a1)
    lbu t1, 1(a1)
    jal resolve
    addiu v1, a1, 2             ; on the stub's 00, or what was appended after x y
    j @@next
    move a1, v0
@@far:
    addiu v1, a1, 3
    jal far_address
    nop
    j @@next
    move a1, v0
@@name:
    jal name_decode
    nop
    move t8, a1
    j @@next
    move a1, v0
@@end:
    beqz t8, @@stub_end
    move a1, t8
    j @@next
    move t8, zero
@@stub_end:
    beqz v1, @@done
    move a1, v1
    j @@next
    move v1, zero
@@done:
    addiu v0, a2, 7
    jr t9
    srl v0, v0, 3

far_address:                    ; a1 -> three digits; v0 = 80000000 + their value
    lbu t0, 0(a1)
    lbu t1, 1(a1)
    lbu t2, 2(a1)
    addiu t3, zero, 254
    sltiu t4, t0, 0x25          ; digit = byte + (byte < 25) - 2
    addu t0, t0, t4
    addiu t0, t0, -2
    sltiu t4, t1, 0x25
    addu t1, t1, t4
    addiu t1, t1, -2
    sltiu t4, t2, 0x25
    addu t2, t2, t4
    addiu t2, t2, -2
    multu t0, t3
    mflo t0
    addu t0, t0, t1
    nop
    multu t0, t3
    mflo t0
    lui v0, 0x8000
    addu v0, v0, t2
    jr ra
    addu v0, v0, t0

stub_code:
    lui v0, hi(CURSOR)
    lw v1, lo(CURSOR)(v0)
    nop
    lbu t0, 0(v1)
    lbu t1, 1(v1)
    addiu v1, v1, 2
    jal resolve
    sw v1, lo(CURSOR)(v0)
    jal PUSH
    move a0, v0
    j DONE
    li v0, 5

far_code:                       ; three digits: a resident address - 80000000
    lui v0, hi(CURSOR)
    lw a1, lo(CURSOR)(v0)
    nop
    addiu v1, a1, 3
    jal far_address
    sw v1, lo(CURSOR)(v0)
    jal PUSH
    move a0, v0
    j DONE
    li v0, 5

resolve:                        ; t0, t1 = the two digits (base 254, skipping 0 and '%') -> v0 = string
    sltiu t2, t0, 0x25
    addu t0, t0, t2
    addiu t0, t0, -2
    sltiu t2, t1, 0x25
    addu t1, t1, t2
    addiu t1, t1, -2
    sll t2, t0, 8
    sll t0, t0, 1
    subu t2, t2, t0
    addu t2, t2, t1
    sll t2, t2, 2               ; strings lie on 4-byte boundaries
    lui v0, hi(bank_base)
    lw v0, lo(bank_base)(v0)
    nop
    jr ra
    addu v0, v0, t2

sprintf_hook:                   ; a1 = format
    lbu t0, 0(a1)
    li t1, 0x1B
    bne t0, t1, @@bank
    li t1, 0x1A
    move t9, ra
    jal far_address
    addiu a1, a1, 1
    move a1, v0
    j @@plain
    move ra, t9
@@bank:
    bne t0, t1, @@plain
    move t9, ra
    lbu t0, 1(a1)
    lbu t1, 2(a1)
    jal resolve
    nop
    move a1, v0
    move ra, t9
@@plain:
    j 0x8001DD3C
    sw a1, 4(sp)

heap_hook:                      ; a0 = start, a1 = size
    lui t0, hi(bank_base)
    lw t0, lo(bank_base)(t0)
    lui t2, 0x801E
    addu t1, a0, a1
    beqz t0, @@go
    nop
    bne t1, t2, @@go            ; only heaps that end at 801E0000
    sltu t1, a0, t0
    beqz t1, @@go
    nop
    subu a1, t0, a0
@@go:
    addiu sp, sp, -0x20
    j 0x8002ACF8
    sw s0, 0x10(sp)

name_code:                      ; 1D u.. 00: spell the name out and print it as a sub-string
    lui v0, hi(CURSOR)
    jal name_decode
    lw a1, lo(CURSOR)(v0)
    lui t0, hi(CURSOR)
    sw a1, lo(CURSOR)(t0)       ; on what follows the name
    jal PUSH
    move a0, v0
    j DONE
    li v0, 5

load_hook:                      ; a0, a1 = prog_read's arguments
    addiu sp, sp, -0x18
    sw ra, 0x10(sp)
    jal PROG_READ
    nop
    lui t0, hi(MODULE)
    lw t0, lo(MODULE)(t0)
    lui t1, hi(table)
    srl t0, t0, 4
    sll t2, t0, 1
    addu t2, t2, t0
    sll t2, t2, 2               ; index * 12
    addiu t1, t1, lo(table)
    addu t1, t1, t2
    lw t3, 0(t1)
    lw t4, 4(t1)
    lw t5, 8(t1)
    lui t6, hi(bank_base)
    beqz t4, @@none
    sw zero, lo(bank_base)(t6)
    sw t5, lo(bank_base)(t6)
@@copy:
    lw t7, 0(t3)
    addiu t3, t3, 4
    addiu t4, t4, -4
    sw t7, 0(t5)
    bgtz t4, @@copy
    addiu t5, t5, 4
@@none:
    lw ra, 0x10(sp)
    nop
    jr ra
    addiu sp, sp, 0x18
.endarea

; The name decoder lies over the kanji variants of the 16x16 font (entries 61-148 of its list), which only the
; kanji search of the Japanese name entry offers. textbank.py takes them out of the list.
.org 0x8004A2EC
.area 88 * 32 - 136, 0          ; the last 136 bytes are vwf.asm's: its carry and small signs
; Stands in for the modules' copy of the campaign title into the memory card header (keep it first, textbank.py
; jumps here). a0 = 24 bytes on the caller's stack, a1 = title -> v0 = a0, the family name in Shift-JIS. The title is
; "<name> ..." in letters or a name code; a Japanese save's is Shift-JIS already.
card_name:
    move t9, ra
    move a3, a0
    li t8, 11                   ; characters that fit
    lbu t0, 0(a1)
    li t1, 0x1D
    bne t0, t1, @@next
    nop
    jal name_decode
    addiu a1, a1, 1
    move a1, v0
@@next:
    lbu t0, 0(a1)
    addiu a1, a1, 1
    beqz t0, @@end
    sltiu t1, t0, 0x80
    beqz t1, @@wide
    addiu t1, t0, -0x61
    sltiu t1, t1, 26
    bnez t1, @@put              ; a-z
    addiu t2, t0, 0x8281 - 0x61
    addiu t1, t0, -0x41
    sltiu t1, t1, 26
    bnez t1, @@put              ; A-Z
    addiu t2, t0, 0x8260 - 0x41
    addiu t1, t0, -0x30
    sltiu t1, t1, 10
    bnez t1, @@put              ; 0-9
    addiu t2, t0, 0x824F - 0x30
    li t1, 0x2D
    beq t0, t1, @@put
    li t2, 0x815D               ; -
    li t1, 0x27
    beq t0, t1, @@put
    li t2, 0x8166               ; '
    j @@end                     ; anything else ends the name
    nop
@@wide:
    addiu t1, t0, -0xA0
    sltiu t1, t1, 0x40
    bnez t1, @@put              ; half-width kana: no such title, a mark
    li t2, 0x81A6
    lbu t1, 0(a1)
    addiu a1, a1, 1
    sll t0, t0, 8
    or t2, t0, t1
    li t1, 0x8140               ; past 32767: an immediate would sign-extend
    sltu t1, t2, t1
    bnez t1, @@bad
    li t1, 0x989F
    sltu t1, t2, t1
    bnez t1, @@put
    nop
@@bad:
    li t2, 0x81A6
@@put:
    beqz t8, @@end
    srl t1, t2, 8
    sb t1, 0(a3)
    sb t2, 1(a3)
    addiu a3, a3, 2
    j @@next
    addiu t8, t8, -1
@@end:
    sb zero, 0(a3)
    jr t9
    move v0, a0

; The movie captions (OPEN, DINTER; insert.captions). Their printer reads bytes itself, so it gets the string
; itself, not a stub, and proportional advances. Its upload starts on even pixels only, so advances are even.
; a0 = caption -> v0 = the text, v1 = the x that centres its widest line on the 320 px screen.
cap_set:
    move t9, ra
    lbu t0, 0(a0)
    li t1, 0x1B
    bne t0, t1, @@bank
    li t1, 0x1A
    jal far_address
    addiu a1, a0, 1
    j @@text
    move a0, v0
@@bank:
    bne t0, t1, @@text
    nop
    lbu t0, 1(a0)
    lbu t1, 2(a0)
    jal resolve
    nop
    move a0, v0
@@text:
    move a1, a0
    move a2, zero               ; this line
    move a3, zero               ; the widest
    li t3, 0x80048F48 - 0x200 + 15  ; + 16 * code = its advance
@@next:
    lbu t0, 0(a1)
    addiu a1, a1, 1
    beqz t0, @@end
    li t1, 0x0A
    beq t0, t1, @@line
    sltiu t1, t0, 0x20
    bnez t1, @@next
    sltiu t1, t0, 0x80
    beqz t1, @@wide
    sll t0, t0, 4
    addu t0, t0, t3
    lbu t0, 0(t0)
    nop
    addiu t0, t0, 1
    srl t0, t0, 1
    sll t0, t0, 1
    j @@next
    addu a2, a2, t0
@@wide:
    addiu t1, t0, -0xA0
    sltiu t1, t1, 0x40
    bnez t1, @@next
    addiu a2, a2, 8
    addiu a2, a2, 8
    j @@next
    addiu a1, a1, 1
@@line:
    sltu t1, a3, a2
    beqz t1, @@next
    move t2, a2
    move a3, t2
    j @@next
    move a2, zero
@@end:
    sltu t1, a3, a2
    beqz t1, @@centre
    nop
    move a3, a2
@@centre:
    li v1, 320
    subu v1, v1, a3
    bgez v1, @@ret
    sra v1, v1, 1
    move v1, zero
@@ret:
    srl v1, v1, 1
    sll v1, v1, 1
    jr t9
    move v0, a0

cap_advance:                    ; s1 = the character just printed, a1 = the printer's x
    andi t0, s1, 0xFF
    sll t0, t0, 4
    li t1, 0x80048F48 - 0x200 + 15
    addu t0, t0, t1
    lbu t0, 0(t0)
    lw t2, 0(a1)
    addiu t0, t0, 1
    srl t0, t0, 1
    sll t0, t0, 1
    addu t2, t2, t0
    jr ra
    sw t2, 0(a1)

; Stands in for the list widget's print of a two-column row (insert.item_lists): the game's format puts the second
; cell at x 96, too close in the wide windows that hold item names now. a0 = format, a1, a2 = the two cells.
list_print2:
    lw t0, 0x11B0(gp)           ; the window
    nop
    lh t0, 0x1C(t0)             ; its width
    nop
    slti t0, t0, 272
    bnez t0, @@go
    nop
    li a0, wide_row
@@go:
    j 0x8001E418
    nop
wide_row:                       ; the game's two-column row with the second cell at x 152
    .byte 0x0E, 0x0D, 0x20, 0x06, 0x14, 0x07, 0x26, 0x20, 0x06, 0x14, 0
.align 4

; a1 = the units after 1D -> v0 = the name (one of four buffers in turn), a1 = the byte after the units
name_decode:
    lui t0, hi(name_next)
    lw t1, lo(name_next)(t0)
    nop
    addiu t2, t1, 1
    andi t2, t2, 3
    sw t2, lo(name_next)(t0)
    sll t1, t1, 5
    li v0, name_buffers
    addu v0, v0, t1
    move t3, v0
@@unit:
    lbu t0, 0(a1)
    nop
    sltiu t1, t0, 0x80          ; namecode.FIRST; anything below ends the name
    bnez t1, @@done
    addiu t0, t0, -0x80
    addiu a1, a1, 1
    sll t1, t0, 2
    sll t0, t0, 1
    addu t0, t0, t1             ; 6 bytes a unit
    li t1, name_units
    addu t1, t1, t0
@@char:
    lbu t2, 0(t1)
    addiu t1, t1, 1
    beqz t2, @@unit
    nop
    sb t2, 0(t3)
    j @@char
    addiu t3, t3, 1
@@done:
    sb zero, 0(t3)
    lbu t0, 0(v0)
    nop
    addiu t1, t0, -0x61
    sltiu t1, t1, 26
    beqz t1, @@ret
    addiu t0, t0, -0x20         ; a capital first letter
    sb t0, 0(v0)
@@ret:
    jr ra
    nop
.align 4
name_next:
    .word 0
name_buffers:
    .fill 4 * 32, 0
name_units:
    .incbin "units.bin"
.endarea
.close
