; The text wall's loop (tools/textwall.py): runs inside a module the game has just loaded and set up, and prints the
; strings textwall.lua queues, each in a window of its own, with the game's window and print routines.
; It lies in the module heap's free middle: above every module's end, below the text banks.
.psx
.create OUTFILE, 0x801BA000

TASK    equ 0x8001F904          ; function, priority
MAINLOOP equ 0x800261CC
YIELD   equ 0x8001F764          ; ends the frame
RECT    equ 0x80021CA4          ; x, y, w, h -> 0x80061D18
OPEN    equ 0x80020D60          ; rect -> window, which becomes the current one
CLOSE   equ 0x80020ECC          ; window
FADEIN  equ 0x80019B38          ; speed; also turns the display on
PRINT   equ 0x8001E44C          ; string, pointer to the arguments
BOX     equ 0x801BB000          ; state, count, index; items from +0x10: x y w h string arguments (24 bytes)
WINDOWS equ BOX + 0x800         ; the open windows
IDLE    equ 0                   ; state: nothing to do
RUN     equ 1                   ;        Lua has queued a screen, or lets a page go on
DONE    equ 2                   ;        every string of the screen is printed
PAGE    equ 3                   ;        a string waits for a button (code 09)
                                ;        4 (from Lua): the module still loads, or the pictures are taken: close up

start:                          ; jumped to at the end of the game's system setup; never returns
    addiu sp, sp, -0x20
    la a0, wall
    jal TASK
    li a1, 10
    li a0, BOX - 4              ; the main loop runs, and draws, while this word is not 0
    jal MAINLOOP
    nop

wall:
    addiu sp, sp, -0x20
    jal FADEIN
    li a0, 32
    li s0, BOX
next:
    sw zero, 0(s0)
poll:
    lw t0, 0(s0)
    li t1, RUN
    beq t0, t1, go
    nop
    jal YIELD
    nop
    b poll
    nop
go:
    sw zero, 8(s0)
    addiu s1, s0, 0x10
    li s2, WINDOWS
    lw s3, 4(s0)
item:
    lw a0, 0(s1)
    lw a1, 4(s1)
    lw a2, 8(s1)
    jal RECT
    lw a3, 12(s1)
    li a0, 0x80061D18
    jal OPEN
    nop
    sw v0, 0(s2)
    lw a0, 16(s1)
    jal PRINT
    lw a1, 20(s1)
    lw t0, 8(s0)
    nop
    addiu t0, t0, 1
    sw t0, 8(s0)
    addiu s1, s1, 24
    bne t0, s3, item
    addiu s2, s2, 4
    li t0, DONE
    sw t0, 0(s0)
shown:                          ; until Lua has its picture
    jal YIELD
    nop
    lw t0, 0(s0)
    li t1, DONE
    beq t0, t1, shown
    nop
shut:
    addiu s2, s2, -4
    lw a0, 0(s2)
    nop
    beqz a0, shut_next
    nop
    jal CLOSE
    nop
shut_next:
    addiu s3, s3, -1
    bnez s3, shut
    nop
    b next
    nop

wait:                           ; in place of the game's wait for a button
    addiu sp, sp, -0x18
    sw ra, 0x10(sp)
    li t0, BOX
    li t1, PAGE
    sw t1, 0(t0)
waiting:
    jal YIELD
    nop
    li t0, BOX
    lw t0, 0(t0)
    li t1, PAGE
    beq t0, t1, waiting
    nop
    lw ra, 0x10(sp)
    nop
    jr ra
    addiu sp, sp, 0x18
.close
