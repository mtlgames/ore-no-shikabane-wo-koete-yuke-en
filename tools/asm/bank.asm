; English text bank: see tools/textbank.py and docs/re/english.md.
; A string too long for its place becomes the stub 1A x y 00; x y give its offset in the bank of the loaded module.
; The bank is appended to the module file, copied to the top of the module's data heap after the load, and the heap
; is made that much smaller. This code and its table lie over 35 small kanji of the 16x16 font (the stat panels'
; symbols), which the English script no longer prints.
.psx
.open EXEFILE, 0x8000F800

CURSOR  equ 0x8008F6B8          ; the interpreter's read pointer; +48 the argument list's cursor
                                ; +51 the font mode, 1 narrow (vwf.asm's MODE)
PUSH    equ 0x8001EDD4          ; call a sub-string
DONE    equ 0x8001EBEC          ; print_line_one's epilogue
PROG_READ equ 0x80019E18
MODULE  equ 0x80061C90          ; module index << 4 | entry
FRAME         equ 0x8001F764    ; give the frame up to the other tasks
WINDOW_MAKE   equ 0x80021CA4    ; x, y, w, h (x 1000: centred), its style at WINDOW_STYLE
WINDOW_OPEN   equ 0x80020D60
WINDOW_CLOSE  equ 0x80020ECC
WINDOW_STYLE  equ 0x80061C24
ITEM_NAME     equ 0x8002BC40    ; a0 = item id -> v0 = its name

.org 0x80011994 + 0x1A * 4      ; interpreter dispatch: code 1A was unused
    .word stub_code

.org 0x80011994 + 0x1B * 4      ; code 1B was unused too
    .word far_code

.org 0x80011994 + 0x1D * 4      ; code 1D was unused: a name (tools/namecode.py)
    .word name_code

.org 0x8001EB94                 ; the interpreter's English glyph (vwf.asm sends 20-7E here): wrap at spaces
    jal panel_wrap
.org 0x8001EB84                 ; its half-width blank, byte A0: the blank of nearly all text (a0 = 20 in the delay slot)
    jal panel_wrap

; The status screen's lower panel (insert.WINDOWS: 210 px) prints two columns a row, equipment from the cursor's space
; and techniques at x 96. It never wraps, takes the narrow font, and a name too long for its column is drawn with
; every letter a pixel closer. Equipment and techniques have a page each (gear_print), so an equipment name has the
; whole row. This lies over story kanji of the 16x16 font (橙 .. 罠), which the English never prints.
PANEL   equ 210
COLUMN  equ 96

.org 0x80049CAC
.area 14 * 32, 0
panel_wrap:
    lw t2, 0x11B0(gp)           ; the window
    li t0, PANEL
    lh t5, 0x18(t2)             ; left edge
    lh t6, 0x1C(t2)             ; right edge
    lh t4, 0x24(t2)             ; cursor x
    nop
    subu t6, t6, t5
    bne t6, t0, @@other
    subu t1, t4, t5             ; x from the left
    andi t3, a0, 0xFF
    beqz t1, @@clear            ; a line's start: no segment yet
    li t0, 0x20
    beq t3, t0, @@inside        ; a space never wraps here; squeezed like its segment
    li t7, PANEL - 18
    li t0, 16                   ; the equipment column starts after a blank of 16 px, the icon's place
    beq t1, t0, @@start
    slti t0, t1, COLUMN
    bnez t0, @@inside
    li t0, PANEL
    subu t7, t0, t1             ; the technique column: squeeze whenever what is left would not fit
    blez t7, @@inside
    nop
    j @sw_enter
    nop
@@start:
    lui t0, hi(CURSOR)
    li t1, 1
    j @sw_enter                 ; measure the segment as the printer measures a one-line label
    sb t1, lo(CURSOR) + 0x51(t0)
@@inside:
    lui t0, hi(label_tight)
    lw a1, lo(label_tight)(t0)
    j 0x8001B2F4
    nop
@@clear:
    lui t0, hi(label_tight)
    sw zero, lo(label_tight)(t0)
@@plain:
    j 0x8001B2F4
    move a1, zero
@@other:
    j reel_clip
    nop

; The 16x16 routine uploads whole 4 px words from x / 4: after proportional text it overwrote up to 3 px of the last
; letter or digit. Start a full-width glyph on the next word instead (all-Japanese lines are always on one).
; Stands in for its line-fit call; a0, a1 = 16.
wide_align:
    lw v0, 0x11B0(gp)           ; the window
    nop
    lhu v1, 0x24(v0)            ; cursor x
    nop
    addiu v1, v1, 3
    srl v1, v1, 2
    sll v1, v1, 2
    j 0x8001AF24
    sh v1, 0x24(v0)

; Stands in for the status screen's print of its gear rows (insert.gear_pages): a0 the format of four rows
; (insert.GEAR_ROW), a1-a3 and 0x10-0x20(sp) eight strings "name, art", s7 the page. Page 1 prints the names, page 2 the
; arts, so a long one has the row to itself. Leaves s7 0, as the caller had it.
gear_print:
    li t1, 1
    bne s7, t1, @@arts
    move s7, zero
    move a2, a3
    lw a3, 0x14(sp)
    lw t0, 0x1C(sp)
    j 0x8001E418
    sw t0, 0x10(sp)
@@arts:                         ; the arts, each on its gear's row, over the whole row (an unnamed one is wide)
    move a1, a2
    lw a2, 0x10(sp)
    lw a3, 0x18(sp)
    lw t0, 0x20(sp)
    j 0x8001E418
    sw t0, 0x10(sp)

; list_print2's rows. An item's icon stands 16 px left of its cursor mark (06), in a blank (20) that is 4 px in the
; English font: x 16 and 112 instead. One blank stays, as an empty line has no height.
cell_row:
    .byte 0x0E, 0x0D, 0x20, 0x07, 0x04, 0x06, 0x14, 0x07, 0x1C, 0x06, 0x14, 0
wide_row:                       ; the narrow font (04), cells at x 12 and 156
    .byte 0x0E, 0x0D, 0x20, 0x07, 0x03, 0x06, 0x04, 0x14, 0x07, 0x27, 0x06, 0x14, 0
.align 4

; The dungeon reward reel: three 96 px slots showing about 84 px of a name. When a settled reward is longer, a window
; over the reel lists the three rewards in full (reel_full) until the reel closes (reel_close). Both stand in for a
; frame wait of the reel's routine (insert.reel_window); a0 = (the reel's item table - 800E0000) >> 3.
REEL_SLOT equ 84
reel_close:
    lui t0, hi(reel_window)
    lw t0, lo(reel_window)(t0)
    addiu sp, sp, -0x18
    sw ra, 0x10(sp)
    sw s0, 0x14(sp)
    beqz t0, @@out
    li s0, 90                   ; frames more to read it by, after the game's own 60
@@wait:
    jal FRAME
    addiu s0, s0, -1
    bgtz s0, @@wait
    nop
    lui t0, hi(reel_window)
    lw a0, lo(reel_window)(t0)
    jal WINDOW_CLOSE
    sw zero, lo(reel_window)(t0)
@@out:
    lw ra, 0x10(sp)
    lw s0, 0x14(sp)
    j FRAME
    addiu sp, sp, 0x18

; A reel slot's strip (96 px wide, drawn off screen at x 512) holds one name a row: a name that passed the edge
; wrapped and moved every row under it off the reel's stops. Stop it at the edge; reel_full shows it whole.
; From panel_wrap: t2 window, t4 cursor x, t6 the width inside the margins. The widest narrow glyph is 8 px.
reel_clip:
    lh t0, 0xC(t2)              ; screen x
    xori t1, t6, 96
    xori t0, t0, 0x200
    or t0, t0, t1
    bnez t0, space_wrap
    addiu t4, t4, 8
    lh t6, 0x1C(t2)             ; right edge
    nop
    slt t0, t6, t4
    bnez t0, @@drop
    move a1, zero
    j 0x8001B2F4                ; past space_wrap, which would break the row at a space
    nop
@@drop:
    jr ra                       ; not drawn, and nothing after it on this row
    sh t6, 0x24(t2)

measure_narrow:                 ; a0 = string -> a2 = its width in the narrow font, px (measure, from the narrow font)
    move t9, ra
    move a1, a0
    move a2, zero
    li a3, 0x60
    move v1, zero
    j measure_next
    move t8, zero

reel_window:                    ; the window over the reel, 0 without one
    .word 0
.endarea

.org 0x8001B5E8                 ; the 16x16 routine's line-fit call
    jal wide_align

; Over the first 8 story kanji of the 16x16 font's list, which the English never prints.
.org 0x80049B4C
.area 8 * 32, 0
reel_full:
    addiu sp, sp, -0x30
    sw ra, 0x2C(sp)
    sw s0, 0x28(sp)
    sw s1, 0x24(sp)
    sw s2, 0x20(sp)
    sw s3, 0x1C(sp)
    sll a0, a0, 3
    lui s0, 0x800E
    jal FRAME                   ; the wait this call stands in for
    addu s0, s0, a0             ; the table: 3 slots of 8 halfwords, the settled rows at +30
    move s3, zero               ; 0: is any too long? 1: print them
@@pass:
    move s1, zero               ; slot
@@slot:
    sll t0, s1, 1
    addu t0, t0, s0
    lh t1, 0x30(t0)             ; the settled row
    sll t0, s1, 4
    addu t0, t0, s0
    sll t1, t1, 1
    addu t0, t0, t1
    lhu a0, 0(t0)               ; its item; 0 and FFFF are none
    li t1, 0xFFFF
    beqz a0, @@next
    nop
    beq a0, t1, @@next
    nop
    jal ITEM_NAME
    nop
    bnez s3, @@print
    move s2, v0
    jal measure_narrow
    move a0, v0
    sltiu t0, a2, REEL_SLOT + 1
    bnez t0, @@next
    nop
    li t0, 0x20E                ; a framed window over the reel
    lui t1, hi(WINDOW_STYLE)
    sw t0, lo(WINDOW_STYLE)(t1)
    li a0, 0x1000
    li a1, 0x80
    li a2, 0xC0
    jal WINDOW_MAKE
    li a3, 0x30
    jal WINDOW_OPEN
    move a0, v0
    lui t0, hi(reel_window)
    sw v0, lo(reel_window)(t0)
    j @@pass
    li s3, 1
@@print:
    li a0, reel_line
    jal 0x8001E418
    move a1, s2
@@next:
    addiu s1, s1, 1
    slti t0, s1, 3
    bnez t0, @@slot
    nop
    lw ra, 0x2C(sp)
    lw s0, 0x28(sp)
    lw s1, 0x24(sp)
    lw s2, 0x20(sp)
    lw s3, 0x1C(sp)
    jr ra
    addiu sp, sp, 0x30

reel_line:
    .byte 0x04, 0x14, 0x0D      ; narrow, the string, a new line
empty:
    .byte 0
.endarea

.org 0x80017B30                ; the dispatcher's module load
    jal load_hook

.org 0x8001DD34                 ; sprintf: a stubbed format string (the delay slot keeps sw a2,8(sp))
    j sprintf_hook

.org 0x8002CFCC                 ; the voiced-line player's scratch allocation
    jal speak_text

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
measure_next:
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
    li t2, 0x11EB5180           ; codes with one argument: 07 08 0C 0E 10 11 13 15 16 17 18 1C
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

name_code:                     ; 1D u.. 00: spell the name out and print it as a sub-string, or in two tiny rows
    lui v0, hi(CURSOR)
    jal name_decode
    lw a1, lo(CURSOR)(v0)
    lui t0, hi(CURSOR)
    sw a1, lo(CURSOR)(t0)       ; on what follows the name
    j name_print
    move a0, v0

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
.area 88 * 32 - 136, 0        ; the last 136 bytes are vwf.asm's: its carry and small signs
; Stands in for the modules' copy of the campaign title into the memory card header (keep it first, textbank.py
; jumps here). a0 = 24 bytes on the caller's stack, a1 = title -> v0 = a0, the family name in Shift-JIS. An English
; title ("Eerie <name> War Tales") is too long for the header: the family name (save + 4: letters or a name code) goes
; there instead. A Japanese save's title is Shift-JIS and is kept.
card_name:
    move t9, ra
    move a3, a0
    li t8, 11                   ; characters that fit
    lbu t0, 0(a1)
    nop
    sltiu t1, t0, 0x80
    beqz t1, @@next
    lui t0, 0x8006
    lw a1, 0x1C18(t0)           ; the save
    nop
    addiu a1, a1, 4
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

; The fire screen's campaign title (insert.fire_title): print a0 centred on the current window's line, 288 px.
title_centre:
    addiu sp, sp, -0x18
    sw ra, 0x14(sp)
    sw a0, 0x10(sp)
    jal measure                 ; v0 = its width in 8 px cells, under 36 (the titles are short)
    nop
    lw t1, 0x11B0(gp)
    li t0, 160                  ; (288 - width) / 2, plus what measure over-counts: 16 px a half-width blank
    sll v0, v0, 2
    subu t0, t0, v0
    sh t0, 0x24(t1)
    sh zero, 0x26(t1)
    lw a0, 0x10(sp)
    move a1, zero
    jal 0x8001E418
    move a2, zero
    lw ra, 0x14(sp)
    addiu sp, sp, 0x18
    jr ra
    nop

; Stands in for the list widget's print of a two-column row (insert.item_lists): the game's format puts the second
; cell at x 96, too close in the wide windows that hold item names now, and names take the narrow font (the longest is
; 131 px in it). a0 = format, a1, a2 = the two cells.
list_print2:
    lw t0, 0x11B0(gp)           ; the window
    li a0, wide_row
    lh t0, 0x1C(t0)             ; its width
    nop
    slti t0, t0, 272
    beqz t0, @@go
    nop
    li a0, cell_row
@@go:
    j 0x8001E418
    nop

; Word wrap at run time: the printer breaks a line between glyphs, and a value the game fills in can be longer than the
; room the composer kept. At each space, measure the word after it (into what 14, 13, 18 and the stubs insert) and
; break there when it does not fit. Stands in for the interpreter's call of moji816_put; a0 = the character.
; s0 = read pointer, s1 = pixels, s2 = narrow offset, s3 = the next {c14} argument's slot, s4 = return stack depth.
; The portrait labels of the family tree, the camp's cards and MAIN (module 3) are 48 px: a name too long for one in
; the narrow font is drawn with every letter a pixel closer (a1 = TIGHT tells moji816_put), decided at its first letter.
TIGHT equ 0x54490001
space_wrap:
    lw t2, 0x11B0(gp)           ; the window
    li t0, 0x20
    andi t1, a0, 0xFF
    lhu t3, 0x2C(t2)            ; flags: 10 = vertical text
    lh t4, 0x24(t2)             ; cursor x
    lh t5, 0x18(t2)             ; left edge
    lh t6, 0x1C(t2)             ; right edge
    andi t3, t3, 0x10
    bnez t3, @@plain
    move a1, zero
    bne t1, t0, @@label
    subu t6, t6, t5             ; the window's width
    beq t4, t5, @@plain         ; the line's start: nowhere better to go
    nop
    j @sw_enter
    li t7, 0
@@label:                        ; a one-line label: 48 px and its format chose the narrow font (KOSIN, the camp's cards
    lui t0, hi(CURSOR)          ; of CMDMOD), MAIN's 48 px, or the tournament bracket's (GOZEN) 100 and 104
    lbu t0, lo(CURSOR) + 0x51(t0)
    li t1, 48 + 1
    addu t0, t0, t6
    beq t0, t1, @@ours
    lui t0, hi(MODULE)
    lw t0, lo(MODULE)(t0)
    nop
    srl t0, t0, 4
    sll t0, t0, 12
    addu t0, t0, t6             ; module and width in one
    li t1, 3 << 12 | 48         ; MAIN's name labels over the portraits (the sortie pop-up)
    beq t0, t1, @@ours
    li t1, 2 << 12 | 100
    beq t0, t1, @@ours
    li t1, 2 << 12 | 104
    bne t0, t1, @@plain
    nop
@@ours:
    bne t4, t5, @@tightness
    nop
    lui t0, hi(CURSOR)
    li t1, 1
    sb t1, lo(CURSOR) + 0x51(t0) ; labels in the narrow font
    j @sw_enter
    move t7, t6
@@tightness:
    lui t0, hi(label_tight)
    lw a1, lo(label_tight)(t0)
@@plain:
    j 0x8001B2F4
    nop

@sw_enter:                      ; t7 = 0: a space, else: a label's first letter, t7 its width
    addiu sp, sp, -0x40
    sw ra, 0x3C(sp)
    sw a0, 0x38(sp)
    sw s0, 0x34(sp)
    sw s1, 0x30(sp)
    sw s2, 0x2C(sp)
    sw s3, 0x28(sp)
    sw s4, 0x24(sp)
    sw s5, 0x20(sp)
    lui t0, hi(CURSOR)
    lw s0, lo(CURSOR)(t0)
    lw s3, lo(CURSOR + 0x48)(t0)
    lbu t1, lo(CURSOR) + 0x51(t0)
    move s1, zero
    move s4, zero
    li s2, 0
    li t2, 1
    bne t1, t2, @@mode_set
    move s5, t7
    li s2, 0x60
@@mode_set:
    beqz s5, @@next
    nop
    addiu s0, s0, -1            ; the label's first letter is read again
@@next:
    lbu t0, 0(s0)
    addiu s0, s0, 1
    beqz t0, @@pop
    sltiu t2, t0, 0x21
    bnez t2, @@control
    sltiu t2, t0, 0x7F
    beqz t2, @@wide
    li t2, 0xA0
@@glyph:
    addiu t0, t0, -0x20
    addu t0, t0, s2
    sll t0, t0, 4
    lui t2, hi(0x80048F48 + 15) ; the glyph's advance
    addu t2, t2, t0
    lbu t2, lo(0x80048F48 + 15)(t2)
    nop
    j @@next
    addu s1, s1, t2
@@wide:
    beq t0, t2, @@blank
    addiu t2, t0, -0x80
    sltiu t2, t2, 0x40
    bnez t2, @@next
    addiu s1, s1, 16
    j @@next
    addiu s0, s0, 1
@@blank:                        ; A0 is the text's usual space
    li t0, 0x20
@@control:
    li t2, 0x20                 ; the next space ends the word; a label is measured whole
    bne t0, t2, @@not_space
    sltiu t2, t0, 0x0E
    bnez s5, @@glyph
    nop
    j @@measured
    nop
@@not_space:
    li t3, 0x27A0               ; 05 07 08 09 0A 0D: another font, a column or a line end it too
    srlv t3, t3, t0
    and t3, t3, t2
    andi t3, t3, 1
    bnez t3, @@measured
    li t2, 0x04
    bne t0, t2, @@other
    nop
    j @@next
    li s2, 0x60
@@other:
    li t2, 0x14
    beq t0, t2, @@value
    li t2, 0x13
    beq t0, t2, @@number
    li t2, 0x18
    beq t0, t2, @@member
    li t2, 0x1A
    beq t0, t2, @@bank
    li t2, 0x1B
    beq t0, t2, @@far
    li t2, 0x1D
    beq t0, t2, @@name
    li t2, 0x11EB5180           ; codes with one argument (not 0F, pop: skipping a byte there ran into the next row)
    srlv t2, t2, t0
    andi t2, t2, 1
    j @@next
    addu s0, s0, t2
@@number:                       ; 13 xx: xx & 15 digits of 6 px, 3 when it says none
    lbu t0, 0(s0)
    addiu s0, s0, 1
    andi t0, t0, 0x0F
    bnez t0, @@digits
    addiu s3, s3, 4             ; its value is one of the call's arguments
    li t0, 3
@@digits:
    sll t2, t0, 2
    addu t2, t2, t0
    bnez s2, @@next             ; 5 px a digit in the narrow font
    addu s1, s1, t2
    j @@next
    addu s1, s1, t0
@@member:                       ; 18 xx: a name from the save, measured where the game reads it (8001F1E8)
    lbu t0, 0(s0)
    addiu s0, s0, 1
    lw t1, 0x11E0(gp)           ; the save
    addiu t2, t0, -0x80
    sltiu t3, t2, 3
    beqz t3, @@other_member
    sll t3, t0, 3
    li t3, 2                    ; 82: the game works it out
    beq t2, t3, @@estimate
    sll t3, t2, 3               ; 80: the clan at 4, 81: the leader at C
    b @@name_at
    addiu t3, t3, 4
@@other_member:
    addiu t3, t3, 0x4EC2
@@name_at:
    addu t1, t1, t3
    lbu t2, 0(t1)
    nop
    beqz t2, @@next
    nop
    j @@push
    nop
@@estimate:
    j @@next
    addiu s1, s1, 54
@@bank:
    lbu t0, 0(s0)
    lbu t1, 1(s0)
    jal resolve
    addiu s0, s0, 2
    j @@push
    move t1, v0
@@far:
    move a1, s0
    jal far_address
    addiu s0, s0, 3
    j @@push
    move t1, v0
@@name:
    move a1, s0
    jal name_decode
    nop
    move s0, a1
    jal tiny_fit
    move a0, v0
    beqz v0, @@push
    move t1, a0
    j @@next
    addu s1, s1, v0
@@value:                        ; 14: the next of the call's strings
    lw t1, 4(s3)
    addiu s3, s3, 4
    beqz t1, @@next
    nop
@@push:                        ; go on in t1, then come back to s0
    sltiu t2, s4, 4
    beqz t2, @@next
    sll t2, s4, 2
    addu t2, t2, sp
    sw s0, 0x10(t2)
    addiu s4, s4, 1
    j @@next
    move s0, t1
@@pop:
    beqz s4, @@measured
    addiu s4, s4, -1
    sll t2, s4, 2
    addu t2, t2, sp
    lw s0, 0x10(t2)
    j @@next
    nop
@@measured:                     ; s1 = the word's pixels
    beqz s5, @@space
    slt t0, s5, s1              ; wider than the label
    lui t1, hi(label_tight)
    beqz t0, @@keep
    move t2, zero
    li t2, TIGHT
@@keep:
    sw t2, lo(label_tight)(t1)
    j @@done
    move t7, t2
@@space:
    lw t2, 0x11B0(gp)
    move t7, zero
    lh t4, 0x24(t2)             ; cursor x
    lh t5, 0x1C(t2)             ; right edge
    beqz s1, @@done             ; no word follows
    addu t4, t4, s1
    lui t0, hi(CURSOR)          ; plus the space itself: 3 px in the narrow font, else 4
    lbu t1, lo(CURSOR) + 0x51(t0)
    addiu t4, t4, 3
    xori t1, t1, 1
    sltu t1, zero, t1
    addu t4, t4, t1
    slt t0, t5, t4
    beqz t0, @@done
    nop
    jal 0x8001AE40              ; new line, in place of the space
    nop
    jal 0x8001AEB4              ; scroll
    addiu a0, zero, 0x10
    move t7, zero
    sw zero, 0x38(sp)
@@done:
    lw ra, 0x3C(sp)
    lw a0, 0x38(sp)
    lw s0, 0x34(sp)
    lw s1, 0x30(sp)
    lw s2, 0x2C(sp)
    lw s3, 0x28(sp)
    lw s4, 0x24(sp)
    lw s5, 0x20(sp)
    beqz a0, @@skip
    addiu sp, sp, 0x40
    j 0x8001B2F4
    move a1, t7
@@skip:
    jr ra
    nop
label_tight:                    ; the label being drawn: 0 or TIGHT
    .word 0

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
    lui t1, hi(bank_base)       ; the units lie at the head of every bank, after the tiny letters (textbank.py)
    lw t1, lo(bank_base)(t1)
    nop
    addiu t1, t1, UNITS_OFF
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

name_print:                     ; name_code's second half: a0 = the name
    jal tiny_fit
    nop
    bnez v0, @@tiny
    nop
    jal PUSH
    nop
    j DONE
    li v0, 5
@@tiny:
    jal tiny_draw
    nop
    j DONE
    li v0, 4

; A typed name can be 25 letters (five units), wider than any cell. Past the widest pool name a cell holds, it is drawn
; in two rows of 3x7 letters (tools/tinyfont.py): 45 px at most, inside every cell. The picture is built in 8 px slices
; and each goes through moji816_put as a glyph of slot 7F (DF in the narrow font), which no text uses.
; a0 = the name -> v0 = 0: print it as it is (a0 kept), else the width drawn, the slices ready. Uses t0-t9, v1, a2, a3.
tiny_fit:
    lw t2, 0x11B0(gp)           ; the window
    move t7, a0
    lh t3, 0x1C(t2)
    lh t4, 0x18(t2)
    move t5, zero               ; the narrow font's width
    move t6, zero               ; letters
    subu t3, t3, t4             ; the window's width
    li t1, 0x80048F48 + 0x400 + 15
@@sum:
    lbu t0, 0(t7)
    addiu t7, t7, 1
    beqz t0, @@summed
    sll t0, t0, 4
    addu t0, t0, t1
    lbu t0, 0(t0)
    addiu t6, t6, 1
    j @@sum
    addu t5, t5, t0
@@summed:                       ; t8 = the widest the cell takes as it is
    li t0, 48
    bne t3, t0, @@wider
    li t8, 48
    j @@compare
    subu t5, t5, t6             ; a label draws its letters a pixel closer (space_wrap)
@@wider:                        ; 96, 184, 232 px: a column or the age follows the name
    li t0, 96
    beq t3, t0, @@compare
    li t8, 58
    li t0, 184
    beq t3, t0, @@compare
    li t0, 232
    beq t3, t0, @@compare
    nop
    li t8, 72                   ; past Shichihonmatsu
@@compare:
    slt t0, t8, t5
    beqz t0, @@done
    move v0, zero
    lui t9, hi(bank_base)
    lw t9, lo(bank_base)(t9)    ; its head: the slices, then the letters (textbank.py)
    nop
    addiu t0, t9, TINY_SLICES
    move t1, t9
@@clear:
    sw zero, 0(t1)
    addiu t1, t1, 4
    bne t1, t0, @@clear
    nop
    move t7, a0
    move t5, zero               ; x
    move t6, zero               ; y
    move v1, zero               ; the widest row
@@char:
    lbu t0, 0(t7)
    addiu t7, t7, 1
    beqz t0, @@end
    addiu t1, t0, -0x61
    sltiu t2, t1, 26
    bnez t2, @@letter
    addiu t3, t0, -0x41
    sltiu t2, t3, 26
    beqz t2, @@char
    nop
    addiu t1, t3, 26
@@letter:
    sll t1, t1, 2
    addu t1, t1, t9
    lw t1, TINY_SLICES(t1)      ; advance << 28 | seven rows of 3 bits
    bnez t6, @@place
    srl t4, t1, 28              ; its advance
    addu t0, t5, t4
    slti t0, t0, TINY_ROW + 1
    bnez t0, @@place
    nop
    move t5, zero
    li t6, 8
@@place:
    srl t0, t5, 3
    sll t0, t0, 4
    addu t0, t0, t6
    addu t0, t0, t9             ; the slice's row
    andi t2, t5, 7
    li t3, 13
    subu t2, t3, t2             ; where the 3 bits land in two bytes
    li t3, 18
@@row:
    srlv a2, t1, t3
    andi a2, a2, 7
    sllv a2, a2, t2
    lbu t8, 16(t0)
    lbu a3, 0(t0)
    or t8, t8, a2
    sb t8, 16(t0)
    srl a2, a2, 8
    or a3, a3, a2
    sb a3, 0(t0)
    addiu t0, t0, 1
    bgtz t3, @@row
    addiu t3, t3, -3
    addu t5, t5, t4
    slt t0, v1, t5
    beqz t0, @@char
    nop
    j @@char
    move v1, t5
@@end:
    addiu v0, v1, -1            ; the last letter's gap
@@done:
    jr ra
    nop

tiny_draw:                      ; v0 = the width tiny_fit returned: print its slices at the cursor
    addiu sp, sp, -0x20
    sw ra, 0x1C(sp)
    sw s0, 0x18(sp)
    sw s1, 0x14(sp)
    move s0, v0
    lui s1, hi(bank_base)
    lw s1, lo(bank_base)(s1)
@@slice:
    lui t0, hi(CURSOR)
    lbu t0, lo(CURSOR) + 0x51(t0)
    li t1, 1
    li t2, 0x80048F48 + 0x5F0   ; slot 7F
    bne t0, t1, @@copy
    move t3, zero
    addiu t2, t2, 0x600         ; its narrow twin
@@copy:
    addu t0, s1, t3
    lbu t0, 0(t0)
    addu t1, t2, t3
    addiu t3, t3, 1
    sb t0, 0(t1)
    slti t0, t3, 15
    bnez t0, @@copy
    nop
    slti t0, s0, 9
    bnez t0, @@last
    move t1, s0
    li t1, 8
@@last:
    sb t1, 15(t2)               ; the advance
    li a0, 0x7F
    jal 0x8001B2F4
    move a1, zero
    addiu s0, s0, -8
    bgtz s0, @@slice
    addiu s1, s1, 16
    lw ra, 0x1C(sp)
    lw s0, 0x18(sp)
    lw s1, 0x14(sp)
    jr ra
    addiu sp, sp, 0x20

; The voiced-line player (8002CF98) copies the line first and reads its codes: it takes the wait 09 out, to ask for
; the button only after the voice has ended. From a stub it would copy the stub, whose digits may be 09, and never see
; the wait. Stands in for the player's scratch allocation: s0 = the line. The interpreter's step (print_line_one)
; follows a stub or unpacks a 1E line (tools/asm/event.asm) and leaves the cursor on the text; every print starts by
; resetting the sub-string level this adds to. None of the codes' routines changes t9.
speak_text:
    lbu t3, 0(s0)
    li t4, 0x1A
    beq t3, t4, @@follow
    li t4, 0x1B
    beq t3, t4, @@follow
    li t4, 0x1E
    bne t3, t4, @@go
@@follow:
    lui t0, hi(CURSOR)
    move t9, ra
    jal 0x8001E884
    sw s0, lo(CURSOR)(t0)
    lui t0, hi(CURSOR)
    lw s0, lo(CURSOR)(t0)
    move ra, t9
@@go:
    j 0x8002BAFC
    li a0, 0x100
.endarea
.close
