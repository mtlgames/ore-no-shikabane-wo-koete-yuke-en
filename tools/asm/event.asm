; Packed text of the dungeon event module: see tools/eventtext.py and docs/re/english.md §Dungeon events.
; DEVMOD is loaded over BTLMOD's place whenever a dungeon event plays. Its English is packed; code 1E starts a packed
; string, which this unpacks into a buffer that the interpreter then reads instead. The routine, its table and the
; buffers lie behind the module's own end, in the part of the swappable region only BTLMOD and CMDMOD fill, so they
; are in memory exactly while a string that needs them can be printed. bank.asm's speak_text enters it too, through the
; interpreter, and needs t9 left alone.
;
; MODFILE  DEVMOD.BIN, already as long as the region
; TAIL     address of the module's old end; BUFFERS, RING, SIZE  the buffers: address, how many (a power of 2), bytes each
; LINK     packed code: two bytes follow, the place where the string goes on
; POOL     size of the module's text section: a place below it is an offset from the module's start, one above it is
;          DELTA further (the tail)
.psx
.open MODFILE, 0x800B79F0

CURSOR  equ 0x8008F6B8          ; the interpreter's read pointer
DONE    equ 0x8001EBEC          ; print_line_one's epilogue

.org TAIL
.area BUFFERS - TAIL
expand:                         ; the cursor is on the packed bytes. Changes only registers a caller may lose
    lui t0, hi(CURSOR)
    lw a0, lo(CURSOR)(t0)
    lui t1, hi(turn)
    lw t2, lo(turn)(t1)
    la a2, pairs
    addiu t3, t2, 1
    andi t3, t3, RING - 1
    sw t3, lo(turn)(t1)
    li t3, SIZE
    multu t2, t3
    la a1, BUFFERS
    addiu sp, sp, -0x40         ; the pairs' second halves still to come
    mflo t2
    addu a1, a1, t2
    sw a1, lo(CURSOR)(t0)
    move a3, sp
@@read:
    lbu t3, 0(a0)
    addiu a0, a0, 1
    beqz t3, @@end
    li t4, LINK
    beq t3, t4, @@link
    nop
@@code:
    sll t4, t3, 1
    addu t4, t4, a2
    lbu t5, 0(t4)
    lbu t6, 1(t4)
    beqz t5, @@letter
    nop
    sb t6, 0(a3)
    addiu a3, a3, 1
    j @@code
    move t3, t5
@@letter:
    sb t3, 0(a1)
    beq a3, sp, @@read
    addiu a1, a1, 1
    addiu a3, a3, -1
    lbu t3, 0(a3)
    j @@code
    nop
@@link:
    lbu t4, 0(a0)
    lbu t5, 1(a0)
    sll t4, t4, 8
    addu t4, t4, t5
    li t5, POOL
    sltu t5, t4, t5
    bnez t5, @@here
    lui a0, 0x800B
    li t5, DELTA
    addu t4, t4, t5
@@here:
    ori a0, a0, 0x79F0
    j @@read
    addu a0, a0, t4
@@end:
    sb zero, 0(a1)
    addiu sp, sp, 0x40
    j DONE
    li v0, 5

.align 4
turn:
    .word 0
pairs:                          ; per byte: the two codes it stands for, or 0 0 for itself
    .incbin "pairs.bin"
text_tail:
.endarea
.close
