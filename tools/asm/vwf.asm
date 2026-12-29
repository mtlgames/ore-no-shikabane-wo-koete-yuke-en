; Proportional 8x16 text. Replaces moji816_put and moji816_getfont in place.
; Glyph = 16 rows, MSB left. Row 15 is always blank on screen and holds the advance (see tools/vwf.py).
; Slots 20-7E: the normal font; slots 80-DE: the narrow font, used while the string is in {narrow} mode.
; The game uploads whole 4-pixel VRAM words, so the last, partly filled word of each glyph is kept in CARRY
; and drawn again under the next one when the cursor has not moved in between.
.psx
.open EXEFILE, 0x8000F800

RECT    equ 0x80060ADC          ; x, y, w, h of the upload
FONT    equ 0x80048F48
MODE    equ 0x8008F709          ; 0 wide, 1 narrow, 2 font8

; {60}-path of the interpreter: a0 already holds the dispatched byte
.org 0x8001EB98
    nop

.org 0x8001B2F4
.area 0x8001B54C-., 0
moji816_put:
    addiu sp, sp, -0x28
    sw    ra, 0x24(sp)
    sw    s2, 0x20(sp)
    sw    s1, 0x1C(sp)
    sw    s0, 0x18(sp)
    lui   v0, hi(MODE)
    lbu   v0, lo(MODE)(v0)
    andi  t0, a0, 0xFF
    addiu t0, t0, -0x80         ; code 16 asks for 80-85: the small signs, whatever the mode
    sltiu t1, t0, 6
    beqz  t1, @@text
    addiu v1, zero, 1
    sll   t0, t0, 4
    li    s0, EXTRA
    j     @@glyph
    addu  s0, s0, t0
@@text:
    bne   v0, v1, @@normal
    addiu s0, a0, -0x20
    addiu s0, s0, 0x60
@@normal:
    andi  s0, s0, 0xFF
    sltiu v0, s0, 0xC0
    bnez  v0, @@inrange
    sll   s0, s0, 4
    move  s0, zero
@@inrange:
    li    v0, FONT
    addu  s0, s0, v0            ; s0 = glyph
@@glyph:
    lbu   s1, 15(s0)            ; s1 = advance
    li    t0, 0x54490001        ; bank.asm's TIGHT: a long name in a portrait label
    bne   a1, t0, @@spaced
    nop
    addiu s1, s1, -1
@@spaced:
    addiu a1, zero, 0x10
    jal   0x8001AF24            ; new line when it does not fit
    move  a0, s1
    jal   0x8001AEB4            ; scroll
    addiu a0, zero, 0x10
    jal   0x8001FB38            ; packet memory
    addiu a0, zero, 0x60
    move  s2, v0
    lw    t9, 0x11B0(gp)        ; window
    la    t8, CARRY
    lh    t0, 0x24(t9)          ; cursor x
    lh    t1, 0x26(t9)          ; cursor y
    lw    v0, 0x20(t8)
    lh    v1, 0x24(t8)
    bne   v0, t9, @@fresh
    lh    a0, 0x26(t8)
    bne   v1, t0, @@fresh
    nop
    beq   a0, t1, @@joined
    nop
@@fresh:
    addiu v0, zero, 0x1C
@@clear:
    addu  v1, t8, v0
    sw    zero, 0(v1)
    bgtz  v0, @@clear
    addiu v0, v0, -4
@@joined:
    andi  t2, t0, 3             ; pixels already used in the first word
    addu  v0, t2, s1
    sra   t3, v0, 2             ; word that holds the next cursor
    sll   t3, t3, 1
    sll   t2, t2, 2             ; as a bit shift
    lbu   t4, 0x28(t9)          ; ink colour
    lhu   t5, 0x2C(t9)          ; flags: 100 bold, 200 shadow
    move  t6, s2                ; out
    move  t7, zero              ; row above
    addiu a3, zero, 0x10
@@row:
    lbu   v0, 0(s0)
    addiu v1, zero, 1
    bne   a3, v1, @@ink
    addiu s0, s0, 1
    move  v0, zero              ; the advance byte
@@ink:
    andi  v1, t5, 0x100
    beqz  v1, @@thin
    or    v1, v0, t7
    srl   a0, v0, 1             ; bold: one more pixel to the right
    or    v0, v0, a0
    or    v1, v0, t7
@@thin:
    move  t7, v0
    srl   v1, v1, 1
    nor   a0, zero, v0
    and   v1, v1, a0            ; shadow = (row | above) >> 1, not under ink
    andi  a0, t5, 0x200
    bnez  a0, @@shadow
    addiu a2, zero, 8
    move  v1, zero
@@shadow:
    move  a1, zero              ; 8 pixels, leftmost in the low nibble
@@pixel:
    sll   a1, a1, 4
    andi  a0, v0, 1
    beqz  a0, @@noink
    srl   v0, v0, 1
    or    a1, a1, t4
@@noink:
    andi  a0, v1, 1
    beqz  a0, @@noshadow
    srl   v1, v1, 1
    ori   a1, a1, 0xA
@@noshadow:
    addiu a2, a2, -1
    bgtz  a2, @@pixel
    nop
    sllv  v0, a1, t2            ; first two words
    subu  a0, zero, t2
    beqz  t2, @@aligned
    move  v1, zero
    srlv  v1, a1, a0            ; third (shift uses the low 5 bits: 32 - t2)
@@aligned:
    lhu   a0, 0(t8)
    sh    v1, 4(t6)
    or    v0, v0, a0
    sh    v0, 0(t6)
    srl   v0, v0, 16
    sh    v0, 2(t6)
    addu  a0, t6, t3
    lhu   v0, 0(a0)
    addiu t6, t6, 6
    sh    v0, 0(t8)
    addiu a3, a3, -1
    bgtz  a3, @@row
    addiu t8, t8, 2
    ; t8 = CARRY + 0x20
    sw    t9, 0(t8)
    addu  v0, t0, s1
    sh    v0, 4(t8)
    sh    t1, 6(t8)
    lw    v1, 0x14(t9)          ; window's place in VRAM
    li    a0, RECT
    lhu   v0, 0(v1)
    sra   t0, t0, 2
    addu  v0, v0, t0
    sh    v0, 0(a0)
    lhu   v0, 2(v1)
    move  a1, s2
    addu  v0, v0, t1
    sh    v0, 2(a0)
    addiu v0, zero, 3
    jal   0x8003BF64            ; queue the upload
    sh    v0, 4(a0)
    move  a0, s1
    jal   0x8001AFC4            ; advance the cursor
    addiu a1, zero, 0x10
    lw    ra, 0x24(sp)
    lw    s2, 0x20(sp)
    lw    s1, 0x1C(sp)
    lw    s0, 0x18(sp)
    jr    ra
    addiu sp, sp, 0x28
.endarea

; In the last 136 bytes of the name decoder's room (bank.asm): the carry, and glyphs 80-85 of code 16
; (tools/vwf.py signs).
.org 0x8004A2EC + 88 * 32 - 136
.area 136, 0
CARRY:                          ; 16 halfwords, window, x, y
    .fill 0x28, 0
EXTRA:
    .incbin "signs.bin"
.endarea

; The movie modules call this for their captions: a0 = code, a2 = 16 bytes -> v0 = a2, the glyph's rows (or 0).
; Row 15 of a font slot holds the advance, so it is handed over blank.
.org 0x8001B54C
.area 0x8001B5B4-., 0
moji816_getfont:
    addiu v1, a0, -0x20
    sltiu v0, v1, 0xC0
    beqz  v0, @@none
    sll   v1, v1, 4
    li    v0, FONT
    addu  t0, v1, v0
    move  a3, zero
@@row:
    lbu   a0, 0(t0)
    addiu t0, t0, 1
    addu  v0, a2, a3
    sb    a0, 0(v0)
    addiu a3, a3, 1
    slti  v0, a3, 15
    bnez  v0, @@row
    nop
    sb    zero, 15(a2)
    jr    ra
    move  v0, a2
@@none:
    jr    ra
    move  v0, zero
.endarea
.close
