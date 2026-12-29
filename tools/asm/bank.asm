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
    lw v1, lo(CURSOR)(v0)
    addiu t3, zero, 254
    lbu t0, 0(v1)
    lbu t1, 1(v1)
    lbu t2, 2(v1)
    addiu v1, v1, 3
    sw v1, lo(CURSOR)(v0)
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
    lui a0, 0x8000
    addu a0, a0, t2
    jal PUSH
    addu a0, a0, t0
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
    addiu t3, zero, 254
    lbu t0, 1(a1)
    lbu t1, 2(a1)
    lbu t2, 3(a1)
    sltiu t4, t0, 0x25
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
    lui a1, 0x8000
    addu a1, a1, t2
    j @@plain
    addu a1, a1, t0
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
.close
