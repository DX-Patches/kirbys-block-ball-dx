; Kirby's Block Ball DX: the CGB color engine. A screen's cells take their colors from a static attribute map or, in
; play, from a table by tile number, which the game's VRAM queues go through as well.

INCLUDE "common.inc"
INCLUDE "banks.inc"

SECTION "dx engine", ROMX[$5998], BANK[DX_ENGINE_BANK]

; A = theme: HL = its OverlayThemes entry (0 for none).
MACRO OVERLAY_PTR
    add a
    ld l, a
    ld h, 0
    ld de, OverlayThemes
    add hl, de
    ld a, [hl+]
    ld h, [hl]
    ld l, a
ENDM

; ApplyScreenDX, ApplyScreenDX_NoClear8E - the game's two SGB screen calls (08:$4B48, 08:$4B3B), which name the screen
; that comes up next: its theme's tiles, attribute maps and palettes.
ApplyScreenDX::
    call ApplyScreenDX_NoClear8E
    xor a
    ldh [hBusy], a              ; as the original does at 08:$4B74
    ret

ApplyScreenDX_NoClear8E::
    push bc
    push de
    push hl
    xor a
    ldh [rTAC], a               ; no title K split armed past a screen change

    ld a, [wSgbScreen]
    ld c, a
    call ResolveTheme
    ld b, a

    ; Callers may run with interrupts and the screen on: VBlank stays masked while the state
    ; bank is mapped (LcdOff keeps it masked too).
    ldh a, [rIE]
    push af
    res 0, a
    ldh [rIE], a
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld a, c
    ld [wDxScreen], a

    ; A new screen id in the same theme with the screen on (THE END over the star field) has
    ; nothing to recolor; turning the screen off would flash a white frame.
    ldh a, [rLCDC]
    bit 7, a
    jr z, .apply
    ld a, [wDxInitDone]
    cp DX_INITED
    jr nz, .apply
    ld a, [wDxTheme]
    cp b
    jp z, .same
.apply:
    ld a, [wDxArenaOv]
    cp TAIL_OVERLAY
    jr nz, .no_leftovers

    ; The last screen's tail pass left its sprites in the shadow OAM, which the first DMA copies.
    xor a
FOR SLOT, TAIL_FIRST_SLOT, 40
    ld [wOamShadow + SLOT * 4], a
ENDR
.no_leftovers:
    ld a, DX_INITED
    ld [wDxInitDone], a
    xor a
    ld [wDxTitleSwap], a
    ld [wDxSplit], a
    ld [wDxAbilPend], a
    ld [wDxWarpGold], a
    ld [wDxWarpOne], a          ; stays 0 on the screens where CrowdedStar never looks
    ld a, b
    ld [wDxTheme], a
    OVERLAY_PTR
    ld a, h                     ; 0 for no list, bit 7 for one the tail pass places
    ld [wDxVbWork], a
    and TAIL_OVERLAY
    ld [wDxArenaOv], a

    ldh a, [rLCDC]
    ld [wDxSavedLcd], a
    bit 7, a
    jr z, .lcd_already_off
    call LcdOff
.lcd_already_off:

    ld a, [wDxTheme]
    ld l, a
    ld h, 0
    add hl, hl
    ld de, ThemeTable
    add hl, de
    ld a, [hl+]
    ld h, [hl]
    ld l, a

    ; ThemeRec (build.py): the palettes' bank and address, the pages of the sprite table and of the LUT, the window's
    ; mode, then where the bank-1 tiles, the $9800 and $9C00 maps and the stamps are. 0 = none.
    ld a, [hl+]
    ld [wDxPalBank], a
    ld a, [hl+]
    ld [wDxPalLo], a
    ld a, [hl+]
    ld [wDxPalHi], a
    ld a, [hl+]
    ld [wDxSprHi], a
    ld a, [hl+]
    ld [wDxLutHi], a
    ld a, [hl+]
    ld c, a                     ; the window's mode
    push bc

    ; bank-1 tiles
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    push hl
    ld a, d
    or e
    jr z, .skip_tiles
    ld h, d
    ld l, e
    ld a, 1
    ldh [rVBK], a
    call CopyB1Tiles
    xor a
    ldh [rVBK], a
.skip_tiles:

    ; $9800, unless a LUT colors it
    pop hl
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    push hl
    ld a, [wDxLutHi]
    and a
    jr nz, .apply_lut_9800
    ld a, d
    or e
    jr z, .skip_bg_attr
    ld a, 1
    ldh [rVBK], a
    ld h, d
    ld l, e
    ld de, $9800
    call AttrMap
    xor a
    ldh [rVBK], a
    jr .skip_bg_attr

.apply_lut_9800:                ; LcdOnHook colors the finished map
.skip_bg_attr:

    ; $9C00: 0 = all BG0, 1 = a map, 2 = the stages' score bar
    pop hl                      ; -> the $9C00 map
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    pop bc
    push hl

    ld a, 1
    ldh [rVBK], a
    ld a, c
    cp 1
    jr z, .win_map
    cp 2
    jr z, .win_hud

    ld hl, $9C00
    ld b, $400 / 16
    xor a
.win_zero:
    REPT 16
        ld [hl+], a
    ENDR
    dec b
    jr nz, .win_zero
    jr .win_done

.win_map:
    ld h, d
    ld l, e
    ld de, $9C00
    call AttrMap
    jr .win_done

.win_hud:
    ld a, [wRoundIdx]
    cp ARENA_ROUND
    call z, ArenaPals           ; before the upload below, so an arena's load has one like any other

    ld hl, $9C00
    ld a, $0D                   ; col 0: Kirby's icon (BG5, bank 1)
    ld [hl+], a
    ld a, $07                   ; cols 1..11: lives and score (BG7)
    REPT 11
        ld [hl+], a
    ENDR
    ld a, $0C                   ; col 12: the star's icon (BG4, bank 1)
    ld [hl+], a
    ld a, $07                   ; cols 13..31: stars and stage
    REPT 19
        ld [hl+], a
    ENDR

    ; the rows below the bar too, in case the game shows them
    ld a, [wDxLutHi]
    and a
    jr z, .win_done
    ld d, a
    ld b, 17 * 32 / 8
    call LutCells

.win_done:
    xor a
    ldh [rVBK], a

    ; tile numbers for the map itself: the title's DX mark
    pop hl                      ; -> the stamps
    ld a, [hl+]
    ld e, a
    ld a, [hl]
    ld d, a
    ld a, d
    or e
    jr z, .skip_stamps
    ld h, d
    ld l, e
    ld a, [hl+]
    ld b, a
    and a
    jr z, .skip_stamps

.stamp_loop:
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    ld a, [hl+]
    ld [de], a
    dec b
    jr nz, .stamp_loop
.skip_stamps:

    ; the palettes now, and once more in the first VBlank
    call UploadPalettesFast
    ld a, 1
    ld [wDxForcePal], a
    ld a, [wFrameCnt]           ; sprites built for the new screen get colored before the DMA
    inc a
    ld [wDxOamDone], a

    ld a, [wDxSavedLcd]
    ld c, a
    ld a, 1
    ldh [rSVBK], a
    pop af
    ldh [rIE], a
    bit 7, c
    call nz, LcdOn              ; the screen was on: LcdOnHook colors the map as it turns on
    jr .finish

.same:
    ld a, 1
    ldh [rSVBK], a
    pop af
    ldh [rIE], a
.finish:
    pop hl
    pop de
    pop bc
    ret

; ResolveTheme - A = wSgbScreen -> A = its theme (palettes.py THEMES); an unknown screen gets the hidden ending's.
; Keeps BC.
ResolveTheme:
    cp $2C
    jr nc, .other
    ld e, a
    ld d, 0
    ld hl, ThemeOfScreen
    add hl, de
    ld a, [hl]
    ret

.other:
    ld a, 21
    ret

; (In the gap after WhispyLoad, so the engine's section keeps room for theme 27's record.)
    PUSHS
SECTION "dx theme of screen", ROMX[$69D2], BANK[DX_ENGINE_BANK]
ThemeOfScreen:
    db 22, 14, 32, 14, 32, 29, 30, 30, 30, 14, 30, 27, 28, 21, 21, 18   ; $00-$0F
    db 15, 16, 16, 17, 17, 2, 26, 19, 31, 20, 24, 3, 4, 5, 6, 7          ; $10-$1F
    db 8, 9, 10, 11, 12, 13, 21, 23, 1, 21, 0, 25                       ; $20-$2B
    POPS

UploadPalettesFast:
    ld a, [wShadowBgp]
    ld [wDxLastBgp], a
    call BgpToStep

    ; HL = wDxPal + A * 128
    rrca
    ld c, a
    and $80
    ld e, a
    ld a, c
    and $07
    ld d, a
    ld a, [wDxPalLo]
    add a, e
    ld l, a
    ld a, [wDxPalHi]
    adc a, d
    ld h, a
    ld a, [wDxPalBank]
    jp BlastPalBank0

; BgpToStep - A = the game's BGP in a fade -> the step: 0 none, 1 and 2 lighter, 3 white, 4 dark.
BgpToStep:
    cp $E4
    jr z, .s0
    and a
    jr z, .s3
    cp $FF
    jr z, .s4
    cp $FE
    jr z, .s4
    cp $F9
    jr z, .s4
    bit 7, a
    jr z, .s2
    bit 6, a
    jr z, .s1
.s0:
    xor a
    ret
.s1:
    ld a, 1
    ret
.s2:
    ld a, 2
    ret
.s3:
    ld a, 3
    ret
.s4:
    ld a, 4
    ret

; VBlankEngine - VBlankMainTramp's slow path (interrupts off, state bank mapped). C = the queue's first byte: after a
; drain there's no VBlank time left for palettes or the title swap.
VBlankEngine::
    ld a, c
    and a
    jr nz, .sprites
    ld a, [wDxForcePal]
    and a
    jr z, .fade
    dec a
    jr z, .palettes
    ld a, [wDxOamDone]          ; it can wait: the sprites and the palettes don't both fit in one VBlank
    ld b, a
    ld a, [wFrameCnt]
    cp b
    jr z, .palettes
.fade:
    ld a, [wShadowBgp]
    ld b, a
    ld a, [wDxLastBgp]
    cp b
    jr nz, .palettes
    ld a, [wDxAbilPend]         ; checked here, not in AbilityCopy: this path runs most frames
    and a
    call nz, AbilityCopy
    call TitleKirbySwap
    jr .sprites

.palettes:
    xor a
    ld [wDxForcePal], a
    ld [wDxWarpGold], a
    call UploadPalettesFast
.sprites:
    ld a, [wDxOamDone]
    ld b, a
    ld a, [wFrameCnt]
    cp b
    call nz, ColorOAM
    ld a, [wDxSplit]
    and a
    ld a, BANK(SplitPass)
    scf
    call nz, WarpStarFar
    ld a, [wDxVbWork]
    and a
    call nz, OverlayDraw
    ret

; TitleKSplit (VBlank): BG4, BG6 and BG7 are first used at window row 9, so they hold the K's colors
; for its cell row 6 and the timer (DxTimerInt) puts their own back from window line K_RESTORE_LINE.
; This only starts the timer's chain; once it runs, VBlank has nothing to do. From TitleKirbySwap.
TitleKSplit:
    ldh a, [rTAC]
    bit 2, a
    ret nz
    ldh a, [rLCDC]
    and $A0
    cp $A0
    ret nz
    ldh a, [rLY]
    cp 144
    jr c, .late

    ld a, [wDxLastBgp]
    call BgpToStep
    ld l, a                     ; step * 12
    add a, a
    add a, l
    add a, a
    add a, a
    ld hl, KSplitVb
    add a, l
    ld l, a
    adc a, h
    sub l
    ld h, a
    ld c, LOW(rBCPD)

    ld a, $80 | (6 * 8 + 2)
    ldh [rBCPS], a
    REPT 6
        ld a, [hl+]
        ldh [c], a
    ENDR

    ld a, $80 | (4 * 8 + 2)
    ldh [rBCPS], a
    REPT 2
        ld a, [hl+]
        ldh [c], a
    ENDR

    ld a, $80 | (7 * 8 + 2)
    ldh [rBCPS], a
    REPT 4
        ld a, [hl+]
        ldh [c], a
    ENDR
    jr .arm

.late:                          ; the frame has started: copy outside mode 2/3
    ld hl, KSplitK
    call KSplitCopy
.arm:
    jp KSplitArmRow

; TailColor - after the game's frame work (interrupts off, on at the end): color the shadow OAM it just built.
; A VBlank that cuts in colors the sprites itself, and TailDrop leaves the rest of the pass out.
TailColor::
    ld [wTailSp], sp
    ld a, BUSY_TAIL
    ldh [hBusy], a
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld a, [wDxInitDone]
    cp DX_INITED
    jr nz, .off

    ld a, [wDxArenaOv]
    dec a
    cp SHOE_TAGS
    call c, ShoeRound           ; the tags are the metasprites' own, so it can come before the colors

    ld a, [wDxSprHi]
    ld h, a
    ld a, 1
    ldh [rSVBK], a
    ei
    ld a, h
    cp HIGH(SprAward)
    call z, AwardSwap
    call SpriteCount
    ld c, 0
    call nz, TailSprites

    di
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    bit 4, c
    jr z, .colored
    ld [wDxSplit], a            ; any nonzero
.colored:                       ; before the look below: a VBlank during that has no sprites left to color
    ld a, [wFrameCnt]
    ld [wDxOamDone], a
    ld a, [wDxArenaOv]
    and a
    call nz, ArenaOverlay

    ld a, [wDxScreen]
    cp SCREEN_UP_CLOUD          ; the stages come after it
    jr c, .off
    ld a, [wDxSplit]
    and a
    ld a, WARP_ONE_ALL | WARP_STAGE ; no star: the next one's tiles are whole until the first look
    jr z, .looked
    ld a, 1
    ldh [rSVBK], a
    ei
    ld a, BANK(CrowdedStar)
    jp WarpStarFar

.looked:
    ld [wDxWarpOne], a
.off:
    ld a, 1
    ldh [rSVBK], a
    ei
    ret

; TailDrop - the VBlank handler goes on in place of the one whose tail pass it cuts off, with that one's registers
; and the ROM bank from before the pass.
TailDrop::
    ld hl, wTailSp
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld sp, hl
    pop hl                      ; TailColor's return
    pop bc                      ; B = the bank
    pop hl                      ; TailHook's return
    ld a, 1
    ldh [hBusy], a
    ld a, b
    jp ResumeVBlank

; ShoeRound - ShoePass, but not in the rounds that have nothing for it: Spikey (even tag) is only in rounds before
; the fourth, Whispy only in that one.
ShoeRound:
    ld d, a
    ld a, [wRoundIdx]
    cp 4 - 1
    sbc a
    xor d
    rrca
    ret nc
    ld a, d
    jp ShoePass

; ArenaOverlay - stage 8's arena: the leaves over the right wall's corner; or ThemeOverlay. State bank mapped, no
; VBlank. A = wDxArenaOv, not 0.
ArenaOverlay:
    dec a
    jr z, .corner
    cp TAIL_OVERLAY - 1
    ret c                       ; ShoePass's tag
    jp ThemeOverlay

.corner:
    ld hl, ArenaOv8
    jp OverlayList

; ColorOAM - in VBlank, when the tail pass didn't color this shadow OAM.
ColorOAM::
    ld a, [wDxSprHi]
    ld h, a
    call SpriteCount
    ret z
    call ColorSprites
    bit 4, c
    ret z
    ld a, 1
    ld [wDxSplit], a
    ret

; B = sprites in the shadow OAM (from the game's byte count, at most 40); Z if none.
SpriteCount:
    ldh a, [hOamCount]
    rrca
    rrca
    and $3F
    ret z
    cp 41
    jr c, .ok
    ld a, 40
.ok:
    ld b, a
    and a
    ret

MACRO COLOR_SPRITE_FAST
    ld a, [de]
    ld l, a
    inc e
    ld a, [de]
    and $E7
    or [hl]
    ld [de], a
    or c
    ld c, a
    inc e
    inc e
    inc e
ENDM

MACRO COLOR_SPRITE                 ; \1 = this copy's number
    ld a, [de]
    ld l, a
    inc e
    ld a, [de]
    and $0F
    jr nz, .own\1
    ld a, [de]
    and $E0
    or [hl]
    ld [de], a
    or c
    ld c, a
.next\1:
    inc e
    inc e
    inc e
ENDM

MACRO OWN_SPRITE
.own\1:
    bit 3, a
    jr z, .next\1
    ld a, [de]
    call OwnMarked
    ld [de], a
    or c                        ; a split mark not yet seen to
    ld c, a
    jr .next\1
ENDM

; ColorSprites - B sprites from slot 0, H = table page. A sprite with a palette of its own keeps it (objects.py;
; palette 0 with the bank-1 bit is one), the others take their tile's. The game's DMG palette bit goes: in the tables
; it marks a tile drawn by two sprites, and C collects the marks.
ColorSprites:
    ld c, 0
    ld de, wOamShadow + 2
    ld a, h
    cp HIGH(SprArena)
    jp z, ColorSpritesFast
    sub HIGH(SprArena4)         ; stages 4 and 5's arena tables
    cp 2
    jp c, ColorSpritesFast
.pairs:                         ; two a turn: what a VBlank spends here can cost the top lines their sprites
    srl b
    jr nc, .loop
    inc b
    jr .odd

.loop:
    COLOR_SPRITE 1
.odd:
    COLOR_SPRITE 2
    dec b
    jr nz, .loop
    ret

    OWN_SPRITE 1
    OWN_SPRITE 2

; TailSprites - ColorSprites for the tail pass (C = 0). In the arenas it leaves out stage 8's corner: TailColor draws
; that one itself.
TailSprites:
    ld de, wOamShadow + 2
    ld a, h
    cp HIGH(SprArena)
    jr z, .fast
    sub HIGH(SprArena4)
    cp 2
    jr nc, ColorSprites.pairs
.fast:
    COLOR_SPRITE_FAST
    dec b
    jr nz, .fast
    ret

; OverlayLate - a TAIL_OVERLAY theme, in VBlank: only when the tail pass was late.
OverlayLate:
    ld a, [wDxOamDone]
    ld b, a
    ld a, [wFrameCnt]
    cp b
    ret z
    jp ThemeOverlay

; OverlayDraw - after ColorOAM: the theme's overlay sprites, for pixels a cell's four colors can't hold. A list:
; count, flags (bit 2 a pose switch, bits 4-7 how many of the game's last sprites it takes over), then each sprite's y
; and x in the layer, tile and attributes.
OverlayDraw::
    ld a, [wDxTheme]
    cp THEME_PARADE
    jp z, TrumpetShade
    add a
    ld l, a
    ld h, 0
    ld de, OverlayThemes + 1
    add hl, de
    ld a, [hl-]
    ld l, [hl]
    ld h, a
    add a
    jr c, OverlayLate
; OverlayList - HL = a list, placed from the last slot down as far as the game's own sprites leave room.
OverlayList:
    ld a, [hl+]
    ld b, a
    ld a, [hl+]
    ld c, a
    bit 2, c
    jr z, .pose_ok

    ; A pose switch (map address, tile, other list): that list while the map holds another tile.
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    ld a, [de]
    cp [hl]
    inc hl
    jr z, .pose_same
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    jr OverlayList

.pose_same:
    inc hl
    inc hl
.pose_ok:
    ld a, c
    swap a
    and $0F
    ld c, a

    ldh a, [hOamCount]
    rrca
    rrca
    cpl
    add 41                      ; 40 - the game's sprites, which fill the slots from 0 up
    ret nc
    add c
    ret z
    cp b
    jr nc, .fits
    ld b, a
.fits:
    ld de, wOamShadow + 39 * 4

.sprite:
    ldh a, [hScrollY]           ; not rSCY: the arena's score bar changes that one down the screen
    cpl
    inc a
    add [hl]
    inc hl
    cp 144
    jr nc, .skip3
    add 16
    ld c, a
    ldh a, [hScrollX]
    cpl
    inc a
    add [hl]
    inc hl
    cp 160
    jr nc, .skip2
    add 8
    inc e
    ld [de], a
    dec e
    ld a, c
    ld [de], a
    inc e
    inc e
    ld a, [hl+]
    ld [de], a
    inc e
    ld a, [hl+]
    ld [de], a
    ld a, e
    sub 7
    ld e, a

.next:
    dec b
    jr nz, .sprite
    ret
.skip3:
    inc hl
.skip2:
    inc hl
    inc hl
    jr .next

; ThemeOverlay - the tail pass (interrupts off, state bank mapped): a TAIL_OVERLAY theme's sprites.
ThemeOverlay:
    ld a, [wDxTheme]
    and a
    jr z, TitleOverlay
    dec a
    call z, FileCrowns
    ld a, [wDxTheme]
    cp THEME_RING
    jp z, RingFace
.list:
    ld a, [wDxTheme]
    OVERLAY_PTR
    res 7, h
    jp OverlayList

; FileCrowns - SELECT FILE (theme 1): the crown and the star of the Kirby on a finished file's card.
FileCrowns:
    ld hl, KING_MAP
    ld de, wOamShadow + TAIL_FIRST_SLOT * 4
    ld c, CROWN_X + 8
.card:
    ldh a, [rSTAT]
    and 2
    jr nz, .card
    ld a, [hl]
    cp KING_TILE
    jr nz, .next
    ld a, [wVramQueue]          ; the queue is about to clear this card: he's gone when these sprites show
    cp h
    jr nz, .king
    ld a, [wVramQueue + 1]
    inc a
    cp l
    jr z, .next
.king:
    push bc
    ld b, CROWN_TILE

.sprite:
    ld a, CROWN_Y + 16
    ld [de], a
    inc e
    ld a, c
    ld [de], a
    inc e
    add CROWN_STAR_X
    ld c, a
    ld a, b
    ld [de], a
    inc e
    ld a, 2 | 8                 ; the gold star's palette, bank 1
    ld [de], a
    inc e
    inc b
    jr nz, .sprite              ; its tiles are the last two
    pop bc
.next:
    ld a, l
    add 5
    ld l, a
    ld a, c
    add 5 * 8
    ld c, a
    cp CROWN_X + 8 + 3 * 5 * 8
    jr nz, .card
    ret

; TitleOverlay - the drawn Kirby in the logo's O, as sprites in the last slots, moving with the window:
; while the logo slides in, and whenever the game shows no Kirby sprite of its own (the title's fade).
; Fixed slots, no search: the tail pass can't hold the K split's timer up for more than 3 lines.
TitleOverlay:
    ld hl, wShadowLcdc
    set 1, [hl]                 ; the sprites back on (hooks.asm TitleFirstFrame)
    ldh a, [hOamCount]
    cp TITLE_STAR_BYTES + 1
    ret nc
    ld a, [wShadowWy]
    add 16
    ld c, a
    ld hl, Overlay_0 + 2
    ld de, wOamShadow + TITLE_OVERLAY_SLOT * 4
    ld b, 40 - TITLE_OVERLAY_SLOT

.sprite:
    ld a, [hl+]
    add c
    ld [de], a
    inc e
    ld a, [hl+]
    add 8
    ld [de], a
    inc e
    REPT 2
        ld a, [hl+]
        ld [de], a
        inc e
    ENDR
    dec b
    jr nz, .sprite
    ret

; RingFace - STAR CATCHER: while one of Kirby's faces is in the ring (his palette on tiles RING_FACES on), its
; hole's cells are his pink (bonus.py RING) and the overlay has the ring's own colors there.
RingFace:
    ld hl, wOamShadow + 3
    ld de, 4
    ld b, 40
.find:
    ld a, [hl]
    and 7
    cp RING_KIRBY
    jr nz, .next
    dec l
    ld a, [hl+]
    sub RING_FACES
    cp RING_FACES_END - RING_FACES
    jr c, .face
.next:
    add hl, de
    dec b
    jr nz, .find
    xor a
    jr .cells

.face:
    call ThemeOverlay.list
    ld a, 1
.cells:
    ld hl, wDxRingFace
    cp [hl]
    ret z
    ld c, a

    ; These sprites show from the next frame on, so the cells wait until the beam has passed them in this one.
    ; A late frame's are placed in VBlank, just before they show.
    ld a, [wDxOamDone]
    ld b, a
    ld a, [wFrameCnt]
    cp b
    jr nz, .now
    ld a, 1
    ldh [rSVBK], a
    ei                          ; a VBlank here ends the pass, with the flag still the old one

.beam:
    ldh a, [rLY]
    sub RING_END_LINE
    cp 144 - RING_END_LINE
    jr nc, .beam
    di
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
.now:
    ld a, 1
    ldh [rVBK], a
    ld a, c
    ld [wDxRingFace], a
    and a
    jr z, .attr
    ld a, RING_BG
.attr:
    ld b, a
    ld c, 3
    ld hl, RING_MAP
    ld de, 32 - 1

.row:
    ldh a, [rSTAT]
    and 2
    jr nz, .row
    ld a, b
    ld [hl+], a
    ld [hl], a
    add hl, de
    dec c
    jr nz, .row
    xor a
    ldh [rVBK], a
    ret

; AwardSwap - the hi-score award fills all 40 slots, so the wand's star (lines 68-77) shares two with
; the big Kirby's lowest two overlay sprites (from line 102): those go straight into OAM below the
; star. The game's work for the frame is done, so the tail pass waits here. Keeps H.
DEF STAR_END EQU 78
DEF SWAP_END EQU 98
AwardSwap:
    push hl
.wait:
    ldh a, [rLCDC]
    add a
    jr nc, .done                ; the screen is off: LY stands still
    ldh a, [rLY]
    cp STAR_END
    jr c, .wait
    cp SWAP_END
    jr nc, .done
    ld hl, AwardSwapIn
    ld de, $FE00 + 38 * 4
    ld b, 2

.sprite:
    di
.mode3:
    ldh a, [rSTAT]
    and 3
    cp 3
    jr nz, .mode3
.hblank:
    ldh a, [rSTAT]
    and 3
    jr nz, .hblank
    REPT 4
        ld a, [hl+]
        ld [de], a
        inc e
    ENDR
    ei
    dec b
    jr nz, .sprite
.done:
    pop hl
    ret

; AbilityLoad - the screen is off: the copy-ability picture the load put at $8C-$8F gets its
; bank-1 copy (palettes.ability_b1_tiles). Every stage loads one of the four there.
AbilityLoad:
    xor a
    ldh [rVBK], a
    ld hl, $88C0
    call AbilityIndex
    ret c
    ld [wDxAbilPend], a
    jr AbilityCopy

; HL -> tile $8C's 16 bytes. A = 1 + the ability's index, or carry if it's no ability picture.
AbilityIndex:
    ld a, [hl+]
    and [hl]
    inc a
    jr nz, .no
    inc hl
    inc hl
    inc hl
    inc hl
    inc hl

    ld a, [hl]
    and $FC
    cp $80
    jr nz, .no
    ld a, [hl]
    and $03
    inc a
    ret

.no:
    scf
    ret

; AbilityCopy - A = wDxAbilPend (nonzero); VBlank without a queue drain, or the screen off: the
; waiting ability picture's bank-1 copy (one GDMA, 64 bytes, 128 with the needle's own tiles).
AbilityCopy:
    dec a
    add a
    ld l, a
    ld h, 0
    ld de, AbilityLists
    add hl, de
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld a, 1
    ldh [rVBK], a
    call CopyB1Tiles
    xor a
    ldh [rVBK], a
    ld [wDxAbilPend], a
    ret

; AbilityNote - the queue writes tile $8C at HL (DE -> its data): if it's an ability picture,
; its bank-1 copy waits for the next quiet VBlank. Interrupts on; keeps BC, DE, HL.
AbilityNote:
    push hl
    ld h, d
    ld l, e
    call AbilityIndex
    pop hl
    ret c
    push bc
    ld b, a
    di
    ld a, DX_WRAM_BANK          ; the stack lives in the switched window: no push or pop here
    ldh [rSVBK], a
    ld a, b
    ld [wDxAbilPend], a
    ld a, 1
    ldh [rSVBK], a
    ei
    pop bc
    ret

; A = palette bank, HL = its fade block; the screen is off.
SetPalettes:
    ld [wDxPalBank], a
    ld a, l
    ld [wDxPalLo], a
    ld a, h
    ld [wDxPalHi], a
    jp UploadPalettesFast

; FaceCheck - each block's bank-1 face copy goes over the drawing it was made from; any other
; drawing at that tile number (the attract demos load some) is copied as it is. Screen off.
FaceCheck:
    ld hl, FaceTable
    ld a, [hl+]
.entry:
    push af
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld d, a
    push de
    xor a
    ldh [rVBK], a
    ld b, 16

.cmp:
    ld a, [de]
    cp [hl]
    jr nz, .other
    inc de
    inc hl
    dec b
    jr nz, .cmp
    pop de
    ld a, 1
    ldh [rVBK], a
    ld b, 16

.copy:
    ld a, [hl+]
    ld [de], a
    inc de
    dec b
    jr nz, .copy
    jr .next

.other:
    ld a, b
    add a, 16
    ld c, a
    ld b, 0
    add hl, bc                  ; past the rest of the drawing and the copy
    pop de
    push hl
    ld h, d
    ld l, e
    ld b, 16

.same:
    xor a
    ldh [rVBK], a
    ld e, [hl]
    ld a, 1
    ldh [rVBK], a
    ld [hl], e
    inc hl
    dec b
    jr nz, .same
    pop hl
.next:
    pop af
    dec a
    jr nz, .entry
    xor a
    ldh [rVBK], a
    ret

; FaceFixOne - FaceCheck for one tile at HL, with the screen on (the attract demos redraw blocks
; through the queue mid-round). Each VRAM access waits for HBlank with interrupts off.
FaceFixOne:
    ld d, h
    ld e, l
    ld hl, FaceTable
    ld a, [hl+]
    ld c, a

.find:
    ld a, [hl+]
    cp e
    jr nz, .miss_lo
    ld a, [hl+]
    cp d
    jr z, .found
    jr .miss

.miss_lo:
    inc hl
.miss:
    ld a, l
    add a, 32
    ld l, a
    jr nc, .miss_next
    inc h
.miss_next:
    dec c
    jr nz, .find
    ret

.found:
    push de
    ld b, 16

.cmp:
    di
    ldh a, [rSTAT]
    and $02
    jr nz, .cmp_busy
    xor a
    ldh [rVBK], a
    ld a, [de]
    ei
    cp [hl]
    jr nz, .other
    inc de
    inc hl
    dec b
    jr nz, .cmp
    pop de
    ld b, 16

.put:
    di
    ldh a, [rSTAT]
    and $02
    jr nz, .put_busy
    ld a, 1
    ldh [rVBK], a
    ld a, [hl+]
    ld [de], a
    xor a
    ldh [rVBK], a
    ei
    inc de
    dec b
    jr nz, .put
    ret

.other:
    pop hl
    ld b, 16

.same:
    di
    ldh a, [rSTAT]
    and $02
    jr nz, .same_busy
    xor a
    ldh [rVBK], a
    ld e, [hl]
    ld a, 1
    ldh [rVBK], a
    ld [hl], e
    xor a
    ldh [rVBK], a
    ei
    inc hl
    dec b
    jr nz, .same
    ret

.cmp_busy:
    ei
    jr .cmp
.put_busy:
    ei
    jr .put
.same_busy:
    ei
    jr .same

; ScreenOn - LcdOnHook's work in this bank, with the screen off: the stage's or its arena's tables, then every one
; of the 32x32 cells of $9800 colored from its tile (the stages scroll new rounds in from the map's lower half).
; SELECT FILE leaves it for FileFirstFrame.
ScreenOn::
    call ArenaCheck
    ld a, [wDxLutHi]
    ld d, a
    ld hl, $9800
    ld b, $400 / 8
    ; fall through

; LutCells - with the screen off: B * 8 cells from HL get LUT[tile] (LUT page D) as attributes.
LutCells:
    ld c, LOW(rVBK)
.loop:
    REPT 8
        xor a
        ldh [c], a
        ld e, [hl]
        inc a
        ldh [c], a
        ld a, [de]
        ld [hl+], a
    ENDR
    dec b
    jr nz, .loop
    xor a
    ldh [c], a
    ret

; MirrorQueueEntry - color the cells one $DB00 queue entry just drew: B cells from HL, step DE, tiles in $FFE1.. (the
; game's writers run with interrupts off; the state bank is mapped).
MirrorQueueEntry::
    ld a, b
    and a
    ret z
    ld c, $E1

.loop:
    ld a, h
    cp $98
    jr c, .next
    cp $A0
    jr nc, .next
    cp $9C                      ; the score bar's row keeps its own colors (.win_hud)
    jr nz, .cell
    ld a, l
    cp $20
    jr c, .next

.cell:
    push hl
    ldh a, [c]
    ld l, a
    ld a, [wDxLutHi]
    ld h, a
    ld a, [hl]
    pop hl
    push af

.wait:
    ldh a, [rSTAT]
    and $02
    jr nz, .wait
    ld a, 1
    ldh [rVBK], a
    pop af
    ld [hl], a
    xor a
    ldh [rVBK], a

.next:
    add hl, de
    inc c
    dec b
    jr nz, .loop
    ret

; TitleKirbySwap - once the title's sprite Kirby is up (the window at the top, more sprites than the 5 stars), the O's
; cells take bank-1 copies without the drawn Kirby, which the original hides behind white patches in his poses
; (title.py swap_window).
TitleKirbySwap::
    ld a, [wDxTheme]
    and a
    ret nz
    call TitleKSplit            ; here, so no other screen's VBlank gets a cycle longer
    ld a, [wDxTitleSwap]
    and a
    ret nz
    ldh a, [rWY]
    and a
    ret nz
    ldh a, [hOamCount]
    cp TITLE_STAR_BYTES + 1
    ret c
    ld hl, TitleSwapTable
    ld b, [hl]
    inc hl

.loop:
    ld e, [hl]
    inc hl
    ld d, [hl]
    inc hl
    ld a, [hl+]
    ld [de], a
    ld a, 1
    ldh [rVBK], a
    ld a, [hl+]
    ld [de], a
    xor a
    ldh [rVBK], a
    dec b
    jr nz, .loop
    ld a, TITLE_SETTLED
    ld [wDxTitleSwap], a
    ld [wDxArenaOv], a
    ret

; MirrorQueueAfter - after the queue's drain, with interrupts on: the cells it drew get their tiles' colors.
; D = LUT page, E = the queue's first byte, which the drain cleared.
MirrorQueueAfter::
    ld a, e
    ld [wVramQueue], a
    ld a, d
    call MirrorVramQueueDX
    xor a
    ld [wVramQueue], a
    ret

; MirrorVramQueueDX - A = LUT page, kept on the stack: the state bank can't be mapped with interrupts on. An entry of
; the queue: address (high byte first, 0 ends the queue), length in bits 0-5 (0 = 64) with bit 6 for a fill (one byte)
; and bit 7 for a column, then the tiles.
MirrorVramQueueDX::
    push af
    ld de, wVramQueue
.next_cmd:
    ld a, [de]
    and a
    jr nz, .cmd
    pop af
    ret

.cmd:
    ld h, a
    inc de
    ld a, [de]
    ld l, a
    inc de
    ld a, [de]
    inc de
    ld c, a
    and $3F
    ld b, a                     ; 0 counts as 64 with `dec b`

    ld a, h
    cp $98
    jr c, .tile_data

    ; the score bar's row keeps its own colors (.win_hud)
    cp $9C
    jr nz, .do_cmd
    ld a, l
    cp $20
    jr c, .skip_cmd

.do_cmd:
    ld a, c
    rlca
    rlca
    and $03
    jr z, .mode0_hlit
    dec a
    jp z, .mode1_hfill
    dec a
    jp z, .mode2_vlit
    jp .mode3_vfill

; Tile data: a block's face copy has to match the drawing just written.
.tile_data:
    push hl
    ld hl, sp+3
    ld a, [hl]
    pop hl
    cp HIGH(ArenaLut3)          ; stage 3's arena
    jr z, .ability
    cp HIGH(ArenaLut)           ; ArenaLut or ArenaLut8: a stage's arena
    jr c, .not_arena
    cp HIGH(ArenaLut8) + 1
    jr c, .ability
.not_arena:
    cp HIGH(LutGame)
    jr nz, .skip_cmd
.ability:
    push af
    ld a, l
    cp LOW($88C0)
    jr nz, .not_ability
    ld a, h
    cp HIGH($88C0)
    call z, AbilityNote
.not_ability:
    pop af
    cp HIGH(LutGame)
    jr nz, .skip_cmd
    bit 6, c
    jr nz, .skip_cmd
    push de
    push bc
    ld a, b
    and a
    jr nz, .face_tiles
    ld b, 64
.face_tiles:
    push hl
    push bc
    call FaceFixOne
    pop bc
    pop hl
    ld a, l
    add a, 16
    ld l, a
    jr nc, .face_next
    inc h
.face_next:
    ld a, b
    sub 16
    ld b, a
    jr z, .face_done
    jr nc, .face_tiles
.face_done:
    pop bc
    pop de

.skip_cmd:
    ld a, c
    bit 6, a                    ; a fill has only one byte
    jr nz, .skip_one
    ld a, b
    and a
    jr nz, .skip_len_ok
    ld a, 64
.skip_len_ok:
    add a, e
    ld e, a
    jp nc, .next_cmd
    inc d
    jp .next_cmd

.skip_one:
    inc de
    jp .next_cmd

.mode0_hlit:
    ld a, 1
    ldh [rVBK], a
.m0_loop:
    ld a, [de]
    inc de
    push hl
    ld hl, sp+3
    ld h, [hl]
    ld l, a
    ld c, [hl]
    pop hl

.m0_wait:
    di
    ldh a, [rSTAT]
    and $02
    jp nz, .m0_busy
    ld a, c
    ld [hl+], a
    ei
    dec b
    jr nz, .m0_loop
    xor a
    ldh [rVBK], a
    jp .next_cmd

.mode1_hfill:
    ld a, [de]
    inc de
    push hl
    ld hl, sp+3
    ld h, [hl]
    ld l, a
    ld c, [hl]
    pop hl
    ld a, 1
    ldh [rVBK], a

.m1_loop:
    di
    ldh a, [rSTAT]
    and $02
    jp nz, .m1_busy
    ld a, c
    ld [hl+], a
    ei
    dec b
    jr nz, .m1_loop
    xor a
    ldh [rVBK], a
    jp .next_cmd

.mode2_vlit:
    ld a, 1
    ldh [rVBK], a
.m2_loop:
    ld a, [de]
    inc de
    push hl
    ld hl, sp+3
    ld h, [hl]
    ld l, a
    ld c, [hl]
    pop hl

.m2_wait:
    di
    ldh a, [rSTAT]
    and $02
    jp nz, .m2_busy
    ld a, c
    ld [hl], a
    ei
    push de
    ld de, 32
    add hl, de
    pop de
    dec b
    jr nz, .m2_loop
    xor a
    ldh [rVBK], a
    jp .next_cmd

.mode3_vfill:
    ld a, [de]
    inc de
    push hl
    ld hl, sp+3
    ld h, [hl]
    ld l, a
    ld c, [hl]
    pop hl
    ld a, 1
    ldh [rVBK], a

.m3_loop:
    di
    ldh a, [rSTAT]
    and $02
    jp nz, .m3_busy
    ld a, c
    ld [hl], a
    ei
    push de
    ld de, 32
    add hl, de
    pop de
    dec b
    jr nz, .m3_loop
    xor a
    ldh [rVBK], a
    jp .next_cmd

; Not in HBlank yet: let a pending interrupt run, then wait again.
.m0_busy:
    ei
    jp .m0_wait
.m1_busy:
    ei
    jp .m1_loop
.m2_busy:
    ei
    jp .m2_wait
.m3_busy:
    ei
    jp .m3_loop

; AttrMap - HL -> the bank and address of a 576-byte attribute map, 16-byte aligned; DE = its VRAM address (bank
; set, screen off): one GDMA.
AttrMap:
    ld a, [hl+]
    ld b, a
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld c, 32 * 18 / 16 - 1
    jp GdmaFar

; ShoeFlag - A = ShoePass's tag + 1 in stage 7's rounds (Spikey's feet) and stage 8's
; (the small Whispy's trunk), 0 in the other stages' rounds.
ShoeFlag:
    ld a, [wDxTheme]
    cp 9
    jr z, .seven
    cp 10
    ld a, 0
    ret nz
    ld a, WHISPY_TAG + 1
    ret

.seven:
    ld a, SPIKEY_FEET_TAG + 1
    ret

; ArenaPals - point at the palette set of the stage's arena (palettes.arena_theme). Z if it was the set already.
ArenaPals:
    ld a, [wDxTheme]
    ld l, a
    add a
    add l
    add LOW(ArenaSets - 3 * 3)
    ld l, a
    adc HIGH(ArenaSets - 3 * 3)
    sub l
    ld h, a
    ld a, [hl+]
    ld b, a
    ld a, [hl+]
    ld h, [hl]
    ld l, a

    ld a, [wDxPalBank]
    cp b
    ret z
    ld a, b
    ld [wDxPalBank], a
    ld a, l
    ld [wDxPalLo], a
    ld a, h
    ld [wDxPalHi], a
    and a
    ret

ArenaSets:                      ; stages 1-11
FOR STAGE, 1, 12
    db BANK(PalArena{d:STAGE})
    dw PalArena{d:STAGE}
ENDR

INCLUDE "screen_data.inc"

; TrumpetShade - the parade (VBlank): the shade on Waddle Dee's trumpet beside his mouth. It shares a
; sprite tile with his face, which has no color left for it, and his lines have no sprite left. The
; parade's sprites are behind the BG's colors, so the white box's cell there draws it.
SECTION "dx trumpet shade", ROMX[$717D], BANK[DX_ENGINE_BANK]
TrumpetShade::
    ldh a, [rLY]
    sub 144
    cp 5
    ret nc                      ; a palette upload came first: too late for VRAM and the DMA
    ld hl, wOamShadow + 2
    ld de, 4
    ld b, 40
    ld a, HORN_TILE

.find:
    cp [hl]
    jr z, .found
    add hl, de
    dec b
    jr nz, .find
    xor a
    jp TrumpetShadeDraw

.found:
    dec hl
    ld a, [hl]
    jp TrumpetShadeDraw

SECTION "dx sprite passes", ROMX[$71A0], BANK[DX_ENGINE_BANK]

; The boss arenas' busiest frames have no time to spare for ColorSprites' check: there each sprite takes
; the table's palette and its own tag's together, and the table has none for the few tagged ones.
ColorSpritesFast:
    srl b
    jr nc, .loop
    inc b
    jr .odd

.loop:
    COLOR_SPRITE_FAST
.odd:
    COLOR_SPRITE_FAST
    dec b
    jr nz, .loop
    ld a, [wDxArenaOv]          ; stage 8's corner is drawn here, so only the arenas pay for it
    and a
    ret z
    push bc
    call ArenaOverlay
    pop bc
    ret

; OwnMarked - A = the attributes of a tagged sprite with the bank-1 bit, H = the table page; L is free. In the rounds
; MARKED (objects.py) is OBJ2 for Crack-Tweet in 9-3 and OBJ4 for Bronto Burt in 10-3. In stages 2 and 8 the same bits
; are Glunk's eyes and the small Whispy's leaves, which keep them.
DEF MARKED EQU 5 | 8
OwnMarked:
    ld l, a
    ld a, h
    cp HIGH(SprStage)
    jr nz, .keep
    ld a, l
    and $0F
    cp MARKED
    jr nz, .keep
    ld a, [wStageNum]
    cp 8
    jr z, .keep
    cp 2
    jr z, .keep
    cp 10
    ld a, l
    jr z, .coral
    xor MARKED ^ 2
    ret

.coral:
    xor MARKED ^ 4
    ret
.keep:
    ld a, l
    ret

SECTION "dx file first frame", ROMX[$716A], BANK[DX_ENGINE_BANK]

; FileFirstFrame - SELECT FILE as its screen turns on (hooks.asm TitleFirstFrame): the last screen's sprites go,
; and the screen's own overlay is there from the first frame. From ArenaCheck, so not back to its caller.
FileFirstFrame:
    pop hl
    ld hl, wOamShadow + 39 * 4
.clear:
    ld [hl], 0
    ld a, l
    sub 4
    ld l, a
    jr nc, .clear
    call ThemeOverlay
    jp OamDma

SECTION "dx stage arenas", ROMX[$7000], BANK[DX_ENGINE_BANK]

; ArenaStage - after ArenaCheck's arena tables, the arenas with their own, the screen off: Big Kabu's face for bank 1
; (stage 3), sprite tables for Poppy Bros. Sr. (4) and Mr. Bright (5), and King Dedede's tiles re-indexed for his
; pairs of colors (11, dedede.py).
ArenaStage:
    ld a, [wDxTheme]
    cp 5                        ; stage 3
    jr z, .kabu
    cp 13                       ; stage 11
    jr z, .dedede
    ld b, HIGH(SprArena4)
    cp 6                        ; stage 4
    jr z, .spr
    ld b, HIGH(SprArena5)
    cp 7                        ; stage 5
    ret nz
.spr:
    ld a, b
    ld [wDxSprHi], a
    ret

.kabu:
    ld a, HIGH(ArenaLut3)
    ld [wDxLutHi], a
    ld a, 1
    ldh [rVBK], a
    ld b, BANK(KabuB1)
    ld hl, KabuB1
    ld de, $8900
    ld c, 15
    call GdmaFar
    xor a
    ldh [rVBK], a
    ret

.dedede:
    xor a
    ldh [rVBK], a
    ld b, BANK(DededeTiles)
    ld hl, DededeTiles
    ld de, $8600
    ld c, 31
    call GdmaFar
    ld hl, DededeTiles + 32 * 16
    ld de, $8900
    ld c, 100
    jp GdmaFar

; ArenaRestore - out of an arena: its palette set gives way to the stage's own (ThemeTable), which is in
; one of the two banks no arena's set is in.
ArenaRestore:
    ld a, [wDxPalBank]
    cp DX_PAL_BANK1
    ret z
    cp DX_PAL_BANK2
    ret z

    ld a, [wDxTheme]
    ld l, a
    ld h, 0
    add hl, hl
    ld de, ThemeTable
    add hl, de
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld a, e
    jp SetPalettes

; ArenaCheck - a stage's boss arena loads its own tiles over the rounds' (round index $0A at its
; LCD-on): use the arena's tables there and the rounds' everywhere else in the stage. The only theme below the
; stages' that comes here is SELECT FILE.
ArenaCheck::
    ld a, [wDxTheme]
    sub 3
    jp c, FileFirstFrame
    cp 11
    ret nc

    call AbilityLoad
    ld a, [wRoundIdx]
    cp ARENA_ROUND
    jr z, .arena

    call ArenaRestore
    ld a, HIGH(LutGame)
    ld [wDxLutHi], a
    ld a, HIGH(SprStage)
    ld [wDxSprHi], a
    call ShoeFlag
    ld [wDxArenaOv], a
    cp WHISPY_TAG + 1
    call z, WhispyLoad
    jp FaceCheck

.arena:
    call ArenaPals
    call nz, UploadPalettesFast
    ld a, [wDxTheme]
    cp 10                       ; stage 8: the tree
    ld a, HIGH(ArenaLut)
    jr nz, .lut
    ld a, 1
    ld [wDxArenaOv], a
    ld a, HIGH(ArenaLut8)

.lut:
    ld [wDxLutHi], a
    ld a, [wDxTheme]
    cp 9                        ; stage 7: Kracko Jr. and Kracko carry their palettes (objects.py)
    jr z, .stage
    cp 13                       ; stage 11: King Dedede carries his, by tile (dedede.py)
    ld a, HIGH(SprArena)
    jr nz, .spr
.stage:
    ld a, HIGH(SprStage)
.spr:
    ld [wDxSprHi], a
    jp ArenaStage

; ShoePass - stage 7's and 8's rounds, first in the tail pass (interrupts off, state bank mapped). Tiles with the tag
; A lack a fourth color's pixels: over each goes a sprite with those, in the highest slot it can have (ShoeSprite).
; Interrupts are on while it looks (WRAM bank 1); it returns with the state bank, whose stack it came on.
DEF SPIKEY_FEET_TAG EQU $0A
DEF WHISPY_TAG EQU $0D
ShoePass:
    ld d, a
    ld a, [wDxLutHi]
    cp HIGH(LutGame)
    ret nz                      ; the stage's arena
    ld a, 1
    ldh [rSVBK], a
    call SpriteCount
    jr z, .done
    ld c, LOW(wOamShadow + 39 * 4)
    ld hl, wOamShadow + 3
    ei

.loop:
    ld a, [hl]
    and $0F
    cp d
    call z, ShoeSprite
    ld a, l
    add 4
    ld l, a
    dec b
    jr nz, .loop
.done:
    di
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ret

; HL -> the attributes of a sprite with the tag D, C = the next slot to try.
ShoeSprite:
    ld a, [wPlayState]
    xor ROUND_CLEAR
    call z, LineRoom            ; the letters can fill the lines
    di
    jr c, .whole
    push hl

.slot:
    ld a, c
    cp $A0
    jr nc, .full
    ld l, c
    ld a, [hl]
    and a
    jr z, .free
    inc l
    inc l
    ld a, [hl+]
    sub OV_FIRST                ; the last pass's sprite is still here on a frame the game didn't draw anew
    cp OV_COUNT
    jr nc, .taken
    ld a, [hl]
    and $0F
    cp $0F
    jr z, .free
.taken:
    ld a, c
    sub 4
    ld c, a
    jr .slot

.full:
    pop hl
.whole:                         ; one sprite alone, all in OBJ7: Whispy's own tile, Spikey's from its bank-1 copy
    ld a, [hl]
    and $F0
    or 7
    bit 0, d
    jr nz, .own
    or $0F
    ld [hl-], a
    ld a, [hl]
    add LOW(OV_FIRST + OV_COUNT - OV_TILES)
    ld [hl+], a
    jr .out

.own:
    ld [hl], a
.out:
    ei
    ret

.free:
    pop hl
    push de
    push hl
    ld d, h
    ld e, c
    dec l
    dec l
    dec l                       ; -> y

    REPT 2
        ld a, [hl+]
        ld [de], a
        inc e
    ENDR
    ld a, [hl+]
    add LOW(OV_FIRST - OV_TILES)
    ld [de], a
    inc e

    ld a, [hl]
    and $E0
    or $0F
    ld [de], a
    ld a, c
    sub 4
    ld c, a
    pop hl
    pop de
    ei
    ret

ASSERT HIGH(SprArena5) == HIGH(SprArena4) + 1

SECTION "dx whispy load", ROMX[$69B4], BANK[DX_ENGINE_BANK]

; WhispyLoad - stage 8's rounds, at LCD-on with the screen off (ArenaCheck): the small Whispy's middle
; tiles for bank 1 (palettes.whispy_b1_tiles), at their own numbers without the trunk, and the
; trunk alone at OV_FIRST on (ShoePass).
WhispyLoad:
    ld a, 1
    ldh [rVBK], a
    ld b, BANK(WhispyB1)
    ld hl, WhispyB1
    ld de, $8000 + (OV_TILES + 4) * 16
    ld c, OV_COUNT - 4 - 1
    call GdmaFar
    ld hl, WhispyB1 + (OV_COUNT - 4) * 16
    ld de, $8000 + (OV_FIRST + 4) * 16
    call GdmaFar
    xor a
    ldh [rVBK], a
    ret

SECTION "dx line room", ROMX[$6944], BANK[DX_ENGINE_BANK]

; LineRoom - HL, D, C as in ShoeSprite. Carry if the lines that need its sprite (three for Spikey's feet, all
; eight for Whispy) may hold ten without it: the game's on any of them, and the pass's own so far.
LineRoom:
    push hl
    push de
    push bc
    ld a, LOW(wOamShadow + 39 * 4)
    sub c
    rrca
    rrca
    ld c, a
    dec l
    dec l
    dec l                       ; -> y
    ld a, [hl]
    bit 0, d
    ld d, 3 + 7
    jr z, .rows
    ld d, 8 + 7
    sub 5
.rows:
    sub 7 - 5
    ld e, a
    call SpriteCount
    ld l, LOW(wOamShadow)

.near:
    ld a, [hl+]
    sub e
    cp d
    jr nc, .next
    inc c
.next:
    inc l
    inc l
    inc l
    dec b
    jr nz, .near
    ld a, 10 - 1
    cp c
    pop bc
    pop de
    pop hl
    ret

SECTION "dx trumpet shade draw", ROMX[$6976], BANK[DX_ENGINE_BANK]

; TrumpetShade's second half. A = the face sprite's OAM X, 0 if it isn't there. The box's
; row there shows blank tile 0 in every column; the one with the shade shows bank 1's.
DEF BOX_ROW  EQU $9902          ; the row's first box cell, at screen x 16, y 64
DEF BOX_ATTR EQU 2              ; BG2
DEF BOX_COLS EQU 16
TrumpetShadeDraw:
    sub 16 + 8
    ld b, a
    cp BOX_COLS * 8
    ld a, 0                     ; outside the box: no pixels, in its first column
    ld c, a
    jr nc, .draw
    ld a, b
    and 7
    ld c, a
    inc c
    ld a, 1

.bit:
    rrca
    dec c
    jr nz, .bit
    ld c, b
    srl c
    srl c
    srl c

.draw:                          ; A = the pixel's bit, C = the column
    ld b, a
    ld a, 1
    ldh [rVBK], a

    ld hl, wDxHornCol
    ld a, [hl]
    ld [hl], c
    ld hl, BOX_ROW
    add l
    ld l, a
    ld [hl], BOX_ATTR
    ld a, LOW(BOX_ROW)
    add c
    ld l, a
    ld [hl], HORN_BG | $08

    ld hl, $9000                ; its rows 0 and 2
    ld [hl], b
    ld l, 4
    ld [hl], b
    xor a
    ldh [rVBK], a
    ret
