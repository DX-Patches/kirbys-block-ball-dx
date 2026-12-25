; Kirby's Block Ball DX: ROM hooks and bank 0 trampolines ($3DB0..$3FFF).
; The game tracks the active ROM bank by reading byte [$4000] of the mapped bank, so every bank 0
; trampoline saves and restores it with `ld a, [$4000]` and `ld [$2100], a`.

INCLUDE "common.inc"
INCLUDE "banks.inc"

SECTION "header CGB flag", ROM0[$0143]
    db $C0                      ; Game Boy Color only

; Entry $0100..$0103: save boot model A ($11 on CGB/GBA) in B, jump to BootCheck0
SECTION "entry hook", ROM0[$0100]
    ld b, a
    jp BootCheck0

; VBlank: the VRAM queue's drain, which can't wait; the scroll registers and LCDC, whose shadows the queue can change
; (the hidden ending's scene swaps), before our own work would push them past line 0; that work; and the DMA. The
; queue's cell colors come after `ei`, as their HBlank waits would hold up the DMA.
SECTION "vblank main hook", ROM0[$03ED]
    call VBlankMainTramp        ; E = the queue's first byte when its cells need colors, D = LUT
    ei
    ld a, e
    and a
    call nz, QueueColors
    nop
    call $15BE

; $03E7 (jp nz, $0457), a VBlank while hBusy isn't 0: if it cuts the tail pass off, it drops it. With the next
; frame run inside it, tails cut frame after frame would fill the stack.
SECTION "busy vblank hook", ROM0[$03E7]
    jp nz, BusyVBlank

; In the free bytes after three of the unused rst vectors.
SECTION "busy vblank", ROM0[$0031]
BusyVBlank:                     ; A = hBusy
    add a
    jp nc, $0457                ; the game's work: a late frame
    jr DropTail

SECTION "drop tail", ROM0[$0039]
DropTail:                       ; A = 2 * BUSY_TAIL: the engine's bank
    ld [rROMB], a
    jp TailDrop

SECTION "resume vblank", ROM0[$0029]
ResumeVBlank::                  ; A = the ROM bank
    ld [rROMB], a
    jp $03ED

; $042E (xor a; ldh [$FF8E], a): the game's frame work is done. Sprites are colored from here
; on, in time the game spends waiting, so the work can't make a frame late.
SECTION "busy end hook", ROM0[$042E]
    call TailHook

; $045D (jr nc, $0466 / ldh a, [$FF8E] / cp 1), a late frame's VBlank: from game state 4 on it
; leaves the registers alone. The same length and, below state 4, the same cycles.
SECTION "late frame hook", ROM0[$045D]
    jp nc, LateFrameBar
    ldh a, [hBusy]
    dec a

; $122B, line 0's interrupt: it moves the field up under the score bar and asks for line 7's, which takes the bar's
; window down. After a long VBlank it can run past line 7: the window goes at once then, or it covers the field.
SECTION "score bar line 0", ROM0[$122B]
    ldh a, [hScrollY]
    sub 8
    ldh [rSCY], a
    ldh a, [rLY]
    cp 7
    jr nc, @ + 5                ; $123A: line 7's
    jp ScoreBarArm

; $291B, the VBlank half of the queue below: it draws an entry on lines 144-147 only. The game read LY
; twice, and a VBlank that ran to line 153 (where LY turns 0) could pass both tests and lose the entry.
SECTION "db00 vblank check", ROM0[$291B]
    di
    ld a, [hl]
    sub 144
    cp 4
    jr nc, @ + 11               ; $292C: done for this frame
    ds 3, 0

; $06A1: a boss with two hits or less left flickers. For 8 frames of every 16 the game flipped its sprites'
; DMG palette bit, which the Game Boy Color ignores: they take the arena's blink palette instead.
SECTION "boss flicker start", ROM0[$0683]
    call BossFlicker
    ret z
    ld hl, wOamShadow
    jr @ + 4                    ; $068E: the loop
    ds 2, 0

SECTION "boss flicker", ROM0[$06A1]
    ld a, [hl]
    or c
    ld [hl], a
    nop

; LcdOn ($168A: ld a,[wShadowLcdc]; ldh [rLCDC],a; ret): color the whole map first, as the
; game redraws it with the screen off.
SECTION "lcd on hook", ROM0[$168A]
    jp LcdOnHook

; The second VRAM queue ($DB00, drawn in pieces in VBlank and HBlanks: new rounds and big
; redraws). Its eight writers are wrapped so each entry's cells get their colors too.
SECTION "db00 writer 1", ROM0[$2939]
    call QWriteH
SECTION "db00 writer 2", ROM0[$293E]
    call QWriteHRev
SECTION "db00 writer 3", ROM0[$2947]
    call QWriteV
SECTION "db00 writer 4", ROM0[$294C]
    call QWriteVRev
SECTION "db00 writer 5", ROM0[$2975]
    call QWriteHSync
SECTION "db00 writer 6", ROM0[$297A]
    call QWriteHRevSync
SECTION "db00 writer 7", ROM0[$2983]
    call QWriteVSync
SECTION "db00 writer 8", ROM0[$2988]
    call QWriteVRevSync

; Bank $08 SGB screen hooks (the same bank as DX_ENGINE_BANK)
SECTION "sgb hook 4b3b", ROMX[$4B3B], BANK[$08]
    jp ApplyScreenDX_NoClear8E

SECTION "sgb hook 4b48", ROMX[$4B48], BANK[$08]
    jp ApplyScreenDX

; ---- Bank 0 trampolines in the free $3DB0..$3FFF (592 bytes of $FF) ----

; The game never uses the timer (its vector was a bare reti): TitleKSplit arms it as a one-shot.
SECTION "timer vector", ROM0[$0050]
    jp DxTimerInt

; In the free bytes after the joypad vector ($0061-$00FF were $FF).
SECTION "after the vectors", ROM0[$0061]

; The rest of line 0's interrupt.
ScoreBarArm:
    ld a, 7
    ldh [rLYC], a
    ld a, 1
    ldh [hBarLine], a
    ret

; Title K split, twice a frame: below the K's cell row BG4, BG6 and BG7 get their own colors back,
; and in VBlank (after the game's VBlank handler and its DMA) the K's again. It keeps itself going,
; lag frames included. TAC is the armed flag, so a request left pending after the title is ignored.
DxTimerInt:
    push af
    ldh a, [rTAC]
    bit 2, a
    jr z, .done
    ldh a, [rLCDC]
    and $A0
    cp $A0
    jr nz, .stop

    push bc
    push de
    push hl

    ldh a, [rLY]
    cp 144
    jr nc, .k
    ld c, a
    ldh a, [rWY]
    ld b, a
    cp 72
    jr c, .row
    ld a, 48                    ; the keep-alive (line 100) must not pass for a late VBlank fire

.row:
    add a, 47
    cp c
    jr nc, .k                   ; a VBlank fire serviced late, still above the K's cell row

    ld a, b
    cp 72
    jr nc, .later               ; row 9 is below the screen: the K's colors stay
    ld hl, KSplitRestore
    call KSplitCopy

.later:
    ld a, 145
    call KSplitArm
    jr .pop

.k:
    ld hl, KSplitK
    call KSplitCopy
    call KSplitArmRow

.pop:
    pop hl
    pop de
    pop bc

.done:
    pop af
    reti

.stop:
    xor a
    ldh [rTAC], a
    jr .done

; Arms the restore at window line K_RESTORE_LINE; with row 9 below the screen, a keep-alive at line 100.
KSplitArmRow::
    ldh a, [rWY]
    cp 72
    ld a, 100
    jr nc, KSplitArm
    ldh a, [rWY]
    add a, K_RESTORE_LINE

; One-shot at LY = A: 16384 Hz ticks are 57/32 a line, plus one for the prescaler's phase. Waits
; under 144 lines keep 57 * lines + 31 below 8192, so H holds the tick count.
KSplitArm:
    ld b, a
    ldh a, [rLY]
    ld c, a
    ld a, b
    sub c
    jr nc, .lines
    add a, 154

.lines:
    ld l, a
    ld h, 0
    ld d, h
    ld e, l
    add hl, hl
    add hl, hl
    add hl, hl
    ld b, h
    ld c, l
    add hl, hl
    add hl, hl
    add hl, hl
    ld a, l
    sub c
    ld l, a
    ld a, h
    sbc a, b
    ld h, a

    add hl, de
    ld de, 31
    add hl, de
    add hl, hl
    add hl, hl
    add hl, hl
    ld a, h
    cpl
    ldh [rTIMA], a

    ldh a, [rIF]
    and ~4
    ldh [rIF], a
    ldh a, [rIE]
    or 4
    ldh [rIE], a
    ld a, %111
    ldh [rTAC], a
    ret

SECTION "bank 0 trampolines", ROM0[$3DB0]

; Power-on WRAM holds noise, so the state bank is cleared before the game starts.
BootCheck0:
    ld a, b
    cp $11
    jr nz, .lockout
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld hl, wDxInitDone
    ld c, DX_STATE_SIZE
    xor a

.clear:
    ld [hl+], a
    dec c
    jr nz, .clear
    inc a
    ldh [rSVBK], a
    jp $0150

.lockout:
    ld a, DX_LOCKOUT_BANK
    ld [rROMB], a
    jp Lockout

; Interrupts are off here. Out: E = the queue's first byte if its cells need colors, D = LUT.
VBlankMainTramp:
    ld a, [wVramQueue]
    ld c, a
    and a
    jr z, .drained
    push bc
    call OrigVramQ
    pop bc
.drained:                       ; A = 0, also after the call
    ; A VBlank in the middle of an entry leaves a length on an empty queue, and nothing after that is ever
    ; drawn. The game's own drain clears it every VBlank.
    ldh [hVramQueueLen], a
    call $15A6

    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld e, c
    ld hl, wDxLutHi             ; every cycle here delays the game's frame
    ld a, [hl+]
    ld d, a
    and a
    jr nz, .lut
    ld e, a
    ld a, [wDxInitDone]         ; no screen has come up yet
    cp DX_INITED
    jr nz, .dma

.lut:                           ; HL = wDxForcePal
    ld a, [hl+]
    or [hl]
    inc l
    or [hl]
    inc l
    or [hl]
    jr nz, .engine
    inc l                       ; wDxLastBgp
    ld a, [wShadowBgp]
    cp [hl]
    jr nz, .engine
    inc l
    ld a, [wFrameCnt]
    cp [hl]
    jr z, .dma

.engine:
    ld a, [$4000]
    push af
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    push de
    call VBlankEngine           ; C = the queue's first byte (VBlank time is short then)
    pop de
    pop af
    ld [rROMB], a

.dma:
    ld a, 1
    ldh [rSVBK], a
    jp OamDma

; D = LUT page, E = the queue's first byte; interrupts on.
QueueColors:
    ld a, [$4000]
    push af
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    call MirrorQueueAfter
    pop af
    ld [rROMB], a
    ret

TailHook:
    di
    ld a, [$4000]
    push af
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    call TailColor
    di                          ; until the handler's reti: a VBlank before that would leave its bytes on the stack
    xor a
    ldh [hBusy], a
    pop af
    ld [rROMB], a
    ret

; With the screen off neither VBlank nor STAT can fire, so the state bank can stay mapped.
LcdOnHook:
    ldh a, [rLCDC]
    bit 7, a
    jr nz, .on
    push bc
    push de
    push hl
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld a, [wDxInitDone]
    cp DX_INITED
    jr nz, .done

    ld a, [wFrameCnt]           ; the load may have built sprites: color them before the DMA
    inc a
    ld [wDxOamDone], a
    ld a, [wDxLutHi]
    and a
    jp z, TitleFirstFrame

.engine:
    ld a, [$4000]
    push af
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    call ScreenOn
    pop af
    ld [rROMB], a

.done:
    ld a, 1
    ldh [rSVBK], a
    pop hl
    pop de
    pop bc

.on:
    ld a, [wShadowLcdc]
    ldh [rLCDC], a
    ret

; In: HL = entry's map address, B = count (the game's writer then runs as before).
QWriteH:
    push hl
    push bc
    call $299C
    ld de, 1
    jr QMirror

QWriteHRev:
    push hl
    push bc
    call $29B2
    ld de, -1
    jr QMirror

QWriteV:
    push hl
    push bc
    call $29B9
    ld de, 32
    jr QMirror

QWriteVRev:
    push hl
    push bc
    call $2A5E
    ld de, -32
    jr QMirror

QWriteHSync:
    push hl
    push bc
    call $298D
    ld de, 1
    jr QMirror

QWriteHRevSync:
    push hl
    push bc
    call $29A3
    ld de, -1
    jr QMirror

QWriteVSync:
    push hl
    push bc
    call $29CB
    ld de, 32
    jr QMirror

QWriteVRevSync:
    push hl
    push bc
    call $2A70
    ld de, -32
    ; fall through

; The game's writers run with interrupts off.
QMirror:
    pop bc
    pop hl
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld a, [wDxInitDone]
    cp DX_INITED
    jr nz, .off
    ld a, [wDxLutHi]
    and a
    jr z, .off
    ld a, [$4000]
    push af
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    call MirrorQueueEntry
    pop af
    ld [rROMB], a
.off:
    ld a, 1
    ldh [rSVBK], a
    ret

; CopyB1Tiles - HL = a table in DX_PAL_BANK3: the count of runs, then each run's source, destination and tiles - 1,
; one GDMA; or a table elsewhere (B1Count). VRAM bank 1 is selected and the screen off. Returns to the engine bank.
CopyB1Tiles::
    ld a, DX_PAL_BANK3
    ld [rROMB], a
    ld a, [hl+]
    call B1Count
    ld b, a

.run:
    ld c, LOW(rHDMA1)
    REPT 5
        ld a, [hl+]
        ldh [c], a
        inc c
    ENDR
    dec b
    jr nz, .run

.done:
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    ret

; Copies palette colors from OBJ5-7 into BG4, BG6 and BG7 (title.py K_RUNS), one byte at a time
; outside mode 2/3: the read and the write land within mode 2's 80 dots of the STAT check.
; HL = 3 runs of (OCPS index, BCPS index | $80, byte count).
KSplitCopy::
    ld b, 3
.run:
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ldh [rBCPS], a
    ld d, [hl]
    inc hl
    ld c, LOW(rBCPD)

.byte:
    ldh a, [rSTAT]
    bit 1, a
    jr nz, .byte
    ld a, e
    ldh [rOCPS], a
    ldh a, [rOCPD]
    ldh [c], a
    inc e
    dec d
    jr nz, .byte
    dec b
    jr nz, .run
    ret

; title.K_RUNS: BG6 1-3, BG4 1, BG7 1-2, from OBJ7 (the K's colors) or OBJ6/OBJ5 (their own).
KSplitK::
    db 7 * 8 + 0, $80 | (6 * 8 + 2), 6
    db 7 * 8 + 2, $80 | (4 * 8 + 2), 2
    db 7 * 8 + 4, $80 | (7 * 8 + 2), 4

KSplitRestore:
    db 6 * 8 + 0, $80 | (6 * 8 + 2), 6
    db 6 * 8 + 6, $80 | (4 * 8 + 2), 2
    db 5 * 8 + 0, $80 | (7 * 8 + 2), 4

; BlastPalBank0 - uploads the 128 bytes of palettes at HL in bank A with that bank's own blaster. In bank 0, as the
; engine would map itself out. Returns to the engine bank.
BlastPalBank0::
    ld [rROMB], a
    cp DX_PAL_BANK2
    jr z, .bank2
    cp DX_PAL_BANK3
    jr z, .bank3
    cp DX_PAL_BANK1
    jp nz, BlastDedede
    call PAL1_BLASTER
    jr .ret_eng

.bank2:
    call PAL2_BLASTER
    jr .ret_eng
.bank3:
    call PAL3_BLASTER
.ret_eng:
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    ret

SECTION "dx far gdma", ROM0[$3F7D]

; GdmaFar - one GDMA with the screen off: B = ROM bank, HL = a 16-byte aligned source there, DE = its VRAM address, C
; = 16-byte blocks - 1. Returns to the engine bank.
GdmaFar::
    ld a, b
    ld [rROMB], a
    ld a, h
    ldh [rHDMA1], a
    ld a, l
    ldh [rHDMA1 + 1], a
    ld a, d
    ldh [rHDMA1 + 2], a
    ld a, e
    ldh [rHDMA1 + 3], a
    ld a, c
    ldh [rHDMA1 + 4], a
    ld a, DX_ENGINE_BANK
    ld [rROMB], a
    ret

; BlastDedede - the banks whose blaster is at DEDEDE_BLASTER.
BlastDedede:
    call DEDEDE_BLASTER
    jp BlastPalBank0.ret_eng

SECTION "dx far b1 tiles", ROM0[$3F9C]

; B1Count - A = a bank-1 table's first byte, HL after it. With $FF, a bank and an address come next: that bank is
; mapped and HL points at the table there. Out: A = the run count; with none, CopyB1Tiles is done.
B1Count:
    inc a
    jr z, .far
    dec a
    ret nz
    pop af                      ; no runs: CopyB1Tiles' return
    jp CopyB1Tiles.done

.far:
    ld a, [hl+]                 ; the bank (kept in E: DE is free in both callers)
    ld e, a
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld a, e
    ld [rROMB], a
    ld a, [hl+]                 ; never 0 there (build.py)
    ret

; BossFlicker - B = the frame's sprites (Z if none), C = the bits that turn a boss's palette into its blink:
; OBJ7, but in stage 5 the arena's table gives Mr. Bright OBJ4 (palettes.ARENA_BLINK).
BossFlicker:
    ld c, 7
    ld a, [wStageNum]
    cp 5
    jr nz, .count
    ld c, a
.count:
    ldh a, [hOamCount]
    rrca
    rrca
    ld b, a
    and a
    ret

; LateFrameBar - the score bar is the window, which the game's LYC interrupt turns off below it. On a
; late frame nothing turned it on again, so the bar was missing for that frame.
LateFrameBar:
    ldh a, [rSTAT]
    bit 6, a                    ; no LYC interrupt, no bar
    jr z, .done
    ld hl, rLCDC
    ld a, [wShadowLcdc]
    and $20
    or [hl]
    ld [hl], a
.done:
    jp $0466

; TitleFirstFrame - LcdOnHook, on the screens without a LUT. The title and SELECT FILE turn the screen on with the
; last screen's scroll, window line and sprites: their own scroll and window line go in now, SELECT FILE's sprites too
; (FileFirstFrame), and the title's stay off until the tail pass has seen them (TitleOverlay).
TitleFirstFrame:
    ld a, [wDxTheme]
    cp 2
    jr nc, .done
    ld b, a
    ldh a, [hScrollY]
    ldh [rSCY], a
    ldh a, [hScrollX]
    ldh [rSCX], a
    ld a, [wShadowWy]
    ldh [rWY], a
    dec b
    jp z, LcdOnHook.engine
    ld hl, wShadowLcdc
    res 1, [hl]

.done:
    jp LcdOnHook.done

; warp_star.asm's two parts, from the engine. A = their bank, carry: SplitPass, no carry: CrowdedStar.
WarpStarFar::
    ld [rROMB], a
    call WarpStar
    jp BlastPalBank0.ret_eng
