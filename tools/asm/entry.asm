; Latin name entry: see tools/nameentry.py and docs/re/english.md §Name entry.
; The entry screen has a copy in TITLE (new game) and one in MAIN (births), the same code at a shift. tools/nameentry.py
; assembles this once per module with that module's addresses. It lies over the kanji search, which the Latin entry
; replaces, and keeps the name in the stored form (tools/namecode.py) all the time, so the game's own drawing, random
; pick, checks and copy work on it unchanged.
;
; MODFILE      the module file
; DRAW         address of the module's "draw prompt and name" (the other shared routines lie at fixed offsets from it)
; MENU_KANJI   the menu's jump into the kanji search; MENU_WINDOW its window width; FULL the "name is full" test
; DEST POS     variables: the buffer being edited, the cursor's place from the name's start
; NAME_DECODE UNITS_AT UNIT_COUNT   from tools/asm/bank.asm
.psx
.open MODFILE, 0x800B79F0

SPRINTF_PRINT equ 0x8001E418
SOUND   equ 0x800277D0
FONT    equ 0x80048F48
LETTERS equ 14                  ; longest name that can be typed

TAIL    equ DRAW + 0x3C         ; the draw's epilogue
CURSOR1 equ DRAW + 0xCC         ; sll by 3 of the cursor's place: POS is in pixels now
CURSOR2 equ DRAW + 0xF4
CLEAR   equ DRAW + 0x58
WIDTH   equ DRAW + 0x198        ; prompt window: cells of 16 px added to the prompt's
APPEND  equ DRAW + 0x248
BACK    equ DRAW + 0x300
RIGHT   equ DRAW + 0x320
DELETE  equ DRAW + 0x398
KANJI   equ DRAW + 0x41C
KANJI_END equ DRAW + 0xBDC
GRID    equ DRAW + 0xBDC

.org TAIL
    j after_draw
    nop
.org CURSOR1
    nop
.org CURSOR2
    nop
.org CLEAR                      ; an empty name is zeros, not three full-width blanks
    swl zero, 3(a0)
    swr zero, 0(a0)
    swl zero, 7(a0)
    jr ra
    swr zero, 4(a0)
.org WIDTH
    addiu v0, v0, 6
.org APPEND
    j type_letter
    nop
.org BACK
    j erase_letter
    nop
.org RIGHT
    jr ra
    nop
.org DELETE
    j erase_letter
    nop
.org FULL
    slti v0, v0, 0x7FFF         ; a long name is not "full" after three characters
.org MENU_KANJI                 ; the first menu item: digits
    jal GRID
    li a0, 2
.org MENU_WINDOW
    addiu a2, zero, 0x28        ; "Delete"
.org GRID + 0x1C                ; pick the character table by page
    jal page_table
.org GRID + 0x24
    j GRID + 0x38
    move s2, v0
.org GRID + 0x64                ; print the grid; returns to the original call of the printer
    j page_grid
    nop

.org KANJI
.area KANJI_END - KANJI
    jr ra                       ; the kanji search, should anything still call it
    move v0, zero

page_table:                     ; s0 = page -> v0 = its cells
    sll t0, s0, 6               ; 64 bytes a page
    li v0, tables
    jr ra
    addu v0, v0, t0

page_grid:                      ; a0 = the page's grid string, then on to the original print call
    sll t0, s0, 2
    li t1, grids
    addu t1, t1, t0
    j GRID + 0xC4
    lw a0, 0(t1)

; v0 = the bytes of DEST's name in letters, at sp+0x10 of the caller's frame (a0 = buffer) -> v0 = its length
read:
    addiu sp, sp, -0x18
    sw ra, 0x10(sp)
    sw s0, 0x14(sp)
    move s0, a0
    lui t0, hi(DEST)
    lw a1, lo(DEST)(t0)
    nop
    lbu t0, 0(a1)
    li t1, 0x1D
    bne t0, t1, @@copy
    nop
    jal NAME_DECODE
    addiu a1, a1, 1
    move a1, v0
@@copy:
    move v0, zero
@@next:
    lbu t0, 0(a1)
    addiu a1, a1, 1
    addiu t1, t0, -1
    sltiu t1, t1, 0x7F          ; 01-7F: a letter; anything else ends the name
    beqz t1, @@end
    sltiu t1, v0, LETTERS
    beqz t1, @@end
    addu t2, s0, v0
    sb t0, 0(t2)
    j @@next
    addiu v0, v0, 1
@@end:
    addu t2, s0, v0
    sb zero, 0(t2)
    lw ra, 0x10(sp)
    lw s0, 0x14(sp)
    jr ra
    addiu sp, sp, 0x18

; a0 = letters, a1 = how many -> writes DEST in the stored form; v0 = 0 when the name does not fit
store:
    addiu sp, sp, -0x68         ; 0x10 lower case, 0x20 best count, 0x30 unit taken, 0x40 where it began, 0x50 result
    move t9, a0
    move t8, a1
    sw zero, 0x50(sp)
    sw zero, 0x54(sp)
    sltiu t0, t8, 7
    beqz t0, @@long
    move t0, zero
@@raw:
    beq t0, t8, @@write
    addu t1, t9, t0
    lbu t2, 0(t1)
    addu t1, sp, t0
    sb t2, 0x50(t1)
    j @@raw
    addiu t0, t0, 1
@@long:                         ; fewest units that spell each prefix (namecode.encode)
    addu t1, t9, t0
    lbu t2, 0(t1)
    nop
    ori t2, t2, 0x20
    addiu t3, t2, -0x61
    sltiu t3, t3, 26
    beqz t3, @@fail
    addu t1, sp, t0
    sb t2, 0x10(t1)
    addiu t0, t0, 1
    bne t0, t8, @@long
    nop
    li t7, 1                    ; end of the prefix
    sb zero, 0x20(sp)
@@prefix:
    addu t1, sp, t7
    li t2, 0xFF
    sb t2, 0x20(t1)
    move t6, zero               ; unit
@@unit:
    sll t0, t6, 2
    sll t1, t6, 1
    addu t0, t0, t1
    li t5, UNITS_AT
    addu t5, t5, t0             ; its letters
    move t4, zero               ; its length
@@length:
    addu t0, t5, t4
    lbu t0, 0(t0)
    nop
    bnez t0, @@length
    addiu t4, t4, 1
    addiu t4, t4, -1
    subu t3, t7, t4             ; where it would begin
    bltz t3, @@skip
    addu t0, sp, t3
    lbu t2, 0x20(t0)            ; units up to there
    nop
    sltiu t0, t2, 0xFF
    beqz t0, @@skip
    move t1, zero
@@compare:
    beq t1, t4, @@match
    addu t0, t5, t1
    lbu a0, 0(t0)
    addu t0, sp, t3
    addu t0, t0, t1
    lbu a1, 0x10(t0)
    nop
    bne a0, a1, @@skip
    addiu t1, t1, 1
    j @@compare
    nop
@@match:
    addiu t2, t2, 1
    addu t1, sp, t7
    lbu t0, 0x20(t1)
    nop
    sltu t0, t2, t0
    beqz t0, @@skip
    nop
    sb t2, 0x20(t1)
    sb t6, 0x30(t1)
    sb t3, 0x40(t1)
@@skip:
    addiu t6, t6, 1
    slti t0, t6, UNIT_COUNT
    bnez t0, @@unit
    nop
    addiu t7, t7, 1
    slt t0, t8, t7
    beqz t0, @@prefix
    addu t1, sp, t8
    lbu t2, 0x20(t1)            ; units of the whole name
    li t0, 0x1D
    sltiu t3, t2, 6
    beqz t3, @@fail
    sb t0, 0x50(sp)
@@back:
    beqz t8, @@write
    addu t1, sp, t8
    lbu t0, 0x30(t1)
    lbu t8, 0x40(t1)
    addu t3, sp, t2
    addiu t0, t0, 0x80
    sb t0, 0x50(t3)
    j @@back
    addiu t2, t2, -1
@@write:
    lui t0, hi(DEST)
    lw t0, lo(DEST)(t0)
    li t1, 6                    ; bytes 0-6: a field of the family record
@@out:
    addu t2, sp, t1
    lbu t3, 0x50(t2)
    addu t2, t0, t1
    sb t3, 0(t2)
    bgtz t1, @@out
    addiu t1, t1, -1
    li v0, 1
    jr ra
    addiu sp, sp, 0x68
@@fail:
    move v0, zero
    jr ra
    addiu sp, sp, 0x68

type_letter:                    ; a0 = the cell's character; v0 = 0: never "full"
    addiu sp, sp, -0x30
    sw ra, 0x28(sp)
    sw s0, 0x2C(sp)
    andi s0, a0, 0xFF
    jal read
    addiu a0, sp, 0x10
    sltiu t0, v0, LETTERS
    beqz t0, @@no
    addu t0, sp, v0
    sb s0, 0x10(t0)
    sb zero, 0x11(t0)
    addiu a0, sp, 0x10
    jal store
    addiu a1, v0, 1
    beqz v0, @@no
    nop
    jal TAIL - 0x3C             ; DRAW
    nop
    j @@out
    nop
@@no:
    jal SOUND
    li a0, 9
@@out:
    move v0, zero
    lw ra, 0x28(sp)
    lw s0, 0x2C(sp)
    jr ra
    addiu sp, sp, 0x30

erase_letter:                   ; the last letter; more where what is left would not fit
    addiu sp, sp, -0x30
    sw ra, 0x28(sp)
    sw s0, 0x2C(sp)
    jal read
    addiu a0, sp, 0x10
    beqz v0, @@out
    move s0, v0
@@shorter:
    addiu s0, s0, -1
    addiu a0, sp, 0x10
    jal store
    move a1, s0
    beqz v0, @@shorter
    nop
    jal TAIL - 0x3C             ; DRAW
    nop
@@out:
    lw ra, 0x28(sp)
    lw s0, 0x2C(sp)
    jr ra
    addiu sp, sp, 0x30

after_draw:                     ; POS = the name's width, then the draw's own return
    addiu sp, sp, -0x28
    jal read
    addiu a0, sp, 0x10
    move t1, zero
    addiu t0, sp, 0x10
@@next:
    lbu t2, 0(t0)
    addiu t0, t0, 1
    beqz t2, @@end
    addiu t2, t2, -0x20
    sll t2, t2, 4
    li t3, FONT
    addu t3, t3, t2
    lbu t3, 15(t3)
    j @@next
    addu t1, t1, t3
@@end:
    lui t0, hi(POS)
    sw t1, lo(POS)(t0)
    lw ra, 0x38(sp)             ; the draw saved it at 0x10 of its frame, above ours
    addiu sp, sp, 0x40
    jr ra
    nop

.include "pages.asm"            ; tables: and grids: (tools/nameentry.py)
.endarea
.close
