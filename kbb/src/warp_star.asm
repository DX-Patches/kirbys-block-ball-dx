; Kirby's Block Ball DX: Kirby on the Warp Star. Two tiles of the pose ($41, and $45 under it) show both figures and
; take a second sprite each. Without a slot or room on the lines for it, tile + $A0 draws both in one palette.

INCLUDE "common.inc"
INCLUDE "banks.inc"

DEF WARP_FIRST EQU $40          ; the pose's tiles, the sprites in the order $48 to $40
DEF WARP_TILES EQU 9
DEF WARP_UPPER EQU $41
DEF WARP_LOWER EQU $45
DEF SPRITES_PER_LINE EQU 10
DEF STAGE_2_THEME EQU 2 + 2

SECTION "dx warp star", ROMX[$7B00], BANK[$07]

; WarpStarFar's entry: carry for SplitPass, none for CrowdedStar.
WarpStar::
    jp nc, CrowdedStar

; SplitPass - in VBlank (state bank mapped): each sprite marked with bit 4 gets its second sprite or its one palette
; (wDxWarpOne), and loses the mark.
SplitPass::
    xor a
    ld [wDxSplit], a
    ldh a, [hOamCount]
    rrca
    rrca
    and $3F
    ld b, a
    jr z, .end
    ld hl, wOamShadow + 3
    ld de, 4

.loop:
    bit 4, [hl]
    jr nz, .marked
.next:
    add hl, de
    dec b
    jr nz, .loop

.end:
    ld hl, wDxWarpOne           ; until the next look
    ld a, [hl]
    swap a
    xor [hl]
    and $0F
    xor [hl]
    ld [hl], a

    ld hl, wDxWarpGold
    ld a, [hl]
    and a
    ret z
    dec [hl]
    jr z, .ungold
    ld [wDxSplit], a            ; the next VBlank comes here again, also without a star
    ret

.ungold:
    ld a, 2
    ld [wDxForcePal], a         ; the round's own palette comes back
    ret

.marked:
    ld a, [wDxTheme]            ; one load for the whole flight, but stage 2 needs its palettes back soon (2-1)
    cp STAGE_2_THEME
    ld a, [wDxWarpGold]
    call nz, WarpGold.keep
    call SplitTile
    jr z, .next
    ld a, l                     ; the upper tile comes 4 sprites after the lower
    add 4 * 4
    ld l, a
    bit 4, [hl]
    jr z, .alone
    call SplitTile
    ld a, b                     ; a second star would be the next 9 sprites; there's no time to look any further
    sub 9
    jr c, .end
    jr z, .end
    ld b, a
    ld a, l
    add 5 * 4
    ld l, a
    bit 4, [hl]
    jr z, .end
    ld de, wDxWarpOne
    ld a, [de]
    and ~WARP_PLACED
    ld [de], a
    jr .marked

.alone:
    ld a, l
    sub 4 * 4
    ld l, a
    jr .next

; SplitTile - HL -> the attributes of a marked sprite. Keeps B and HL; out: DE = 4, NZ if it's the lower tile.
SplitTile:
    res 4, [hl]
    ld a, [hl-]
    and $E0
    ld c, a                     ; its flip bits
    push bc
    ld a, [hl+]
    push hl
    bit 2, a                    ; WARP_LOWER's
    push af
    ld a, [wDxWarpOne]
    jr z, .upper
    rrca
.upper:
    rrca
    jr c, .one
    ld a, [wDxWarpOne]
    bit 2, a                    ; WARP_PLACED
    jr nz, .drawn
    and WARP_STAGE
    jr nz, .one
    call AddSplit
    jr nc, .drawn
.one:
    pop af
    pop hl
    push hl
    push af
    dec l
    ld a, [hl]
    add $A0
    ld [hl+], a
    call WarpGold
    ld a, [wDxWarpAttr]
    or c
    ld [hl], a

.drawn:
    pop af
    pop hl
    pop bc
    ld de, 4
    ret

; AddSplit - HL -> the attributes of a sprite whose tile holds two figures; C = its flip bits. Adds the second
; figure's sprite (tile | $80, bank 1, WARP_SPLIT_ATTR) in the highest empty slot. Carry if all 40 are taken.
AddSplit:
    ldh a, [hOamCount]          ; the game fills the slots from 0 up
    ld b, a
    dec l
    dec l
    dec l
    ld de, wOamShadow + 39 * 4

.free:
    ld a, [de]
    and a
    jr z, .found
    ld a, e
    sub 4
    ld e, a
    cp b
    jr nc, .free
    ret

.found:
    ld a, [hl+]
    ld [de], a
    inc e
    ld a, [hl+]
    ld [de], a
    inc e
    ld a, [hl]
    or $80
    ld [de], a
    inc e
    ld a, WARP_SPLIT_ATTR
    or c
    ld [de], a
    ret

; WarpGold - a palette gets Kirby's pink, the star's gold and ink, if it hasn't yet. Keeps C and HL.
WarpGold:
    ld a, [wDxWarpGold]
    and a
    jr z, .load
.keep:                          ; A = wDxWarpGold
    and a
    ret z
    ld a, 2
    ld [wDxWarpGold], a
    ret

.load:
    push hl
    push bc
    call RoundPalette
    ld b, a
    or WARP_FALLBACK_ATTR & ~7
    ld [wDxWarpAttr], a

    ld a, [wDxLastBgp]
    cp $E4
    jr nz, .out                 ; in a fade
    ld a, 2
    ld [wDxWarpGold], a

    ld a, b
    add a
    add a
    add a
    add $80 | 2                 ; from its color 1 on
    ldh [rOCPS], a
    ld hl, WarpColors
    ld c, LOW(rOCPD)

.color:
    ldh a, [rSTAT]              ; a long VBlank can end in the picture
    bit 1, a
    jr nz, .color
    REPT 2
        ld a, [hl+]
        ldh [c], a
    ENDR
    ld a, l
    cp LOW(WarpColors.end)
    jr nz, .color
.out:
    pop bc
    pop hl
    ret

; RoundPalette - A = the OBJ palette WarpGold may take: OBJ7, or in the rounds where an enemy wears that one
; another (palettes.py WARP_ROUND_PAL).
RoundPalette:
    ld a, [wDxTheme]            ; a stage's is its number + 2
    cp $10
    jr nc, .own
    swap a
    ld b, a
    ld a, [wRoundIdx]
    or b
    ld b, a
    ld hl, WarpRounds

.round:
    ld a, [hl+]
    and a
    jr z, .own
    cp b
    ld a, [hl+]
    jr nz, .round
    and a
    ret nz

    ; Round 2-1: Glunk, its third enemy, wears OBJ5 and OBJ7, the other two OBJ3, and the item box that an enemy
    ; turns into OBJ4. B = bit 0: OBJ3 is on someone, bit 1: OBJ4 is.
    ld a, [wEnemies + 2 * ENEMY_SIZE]
    bit 7, a
    jr z, .own                  ; he's gone
    ld b, 0
FOR ENEMY, 2
    ld a, [wEnemies + ENEMY * ENEMY_SIZE]
    and a
    jr z, :++                   ; gone
    add a
    jr c, :+
    set 1, b                    ; bit 7 clear: a box now
    jr :++
:
    set 0, b
:
ENDR
    ld a, 4
    bit 1, b
    ret z
    dec a
    bit 0, b
    ret z
    ld a, 6                     ; all are out: only a few chips wear this one
    ret

.own:
    ld a, WARP_FALLBACK_ATTR & 7
    ret

INCLUDE "warp_star.inc"

; CrowdedStar - in the tail pass (interrupts on): places the two tiles' second sprites, then looks which of them would
; be the eleventh on a line (wDxWarpOne; without time for it the last answer stays).
DEF LINES EQU 16                ; the two tiles' lines
DEF STAR_ROW EQU 3              ; the star's own sprites on each of them, without the second one
DEF TIME_LINE EQU 144 - 3       ; no step below takes longer than three lines

; B = the most sprites on one of the next 8 lines. A = the sprites on the line before them, then on the last.
MACRO MOST_SPRITES
    ld b, 0
    REPT 8
        add [hl]
        inc l
        cp b
        jr c, :+
        ld b, a
:
    ENDR
ENDM

DEF SPRITE_BLOCK EQU 5 * 4 + 1  ; the bytes for one sprite in the loop below

; HL -> a sprite's y, then its x. If it reaches the lines, it's added to them.
MACRO SPRITE_LINES
    ld a, [hl+]
    sub c
    cp LINES + 7
    jr nc, :+
    or b
    ld e, a
    ld a, [de]
    inc a
    ld [de], a
    ld a, e
    add 8
    ld e, a
    ld a, [de]
    dec a
    ld [de], a
:
ENDM

CrowdedStar::
    ldh a, [rLY]
    sub TIME_LINE
    cp 144 - TIME_LINE
    ret c

    ldh a, [hOamCount]
    rrca
    rrca
    and $3F
    ret z
    ld b, a
    ld hl, wOamShadow + 3
    ld de, 4

.find:
    bit 4, [hl]
    jr nz, .found
    add hl, de
    dec b
    jr nz, .find
    ret

.found:
    push hl
    call PlaceSplit
    pop hl
    ret c
    push de

    dec l
    ld a, [hl-]
    dec l
    cp WARP_LOWER
    ld a, [hl]
    jr z, .lower
    add 8                       ; half off the screen: only the upper tile is left
.lower:
    sub 8 + 7
    ld c, a                     ; the first line a sprite can start on and reach the two
    ld a, l
    swap a
    and $0F
    add 144 - TIME_LINE
    ld e, a                     ; the lines it takes to get to this sprite, one for four, and to end from there

    add sp, -64
    ld hl, sp + 31
    ld a, l
    and $E0
    ld l, a
    ld b, a
    ld d, h                     ; D, B = 32 bytes in one page: how many more sprites each line has than the last
    xor a
    REPT 32
        ld [hl+], a
    ENDR
    ldh a, [rLY]
    sub 144
    add e
    cp e
    jp c, .late

    ld hl, wOamShadow
.before:                        ; the sprites up to the first marked one
    SPRITE_LINES
    inc l
    inc l
    bit 4, [hl]
    inc hl                      ; keeps the flag
    jr z, .before
    ld hl, sp + 64 + 1          ; PlaceSplit's D: the star's own need no look (STAR_ROW)
    ld a, [hl]
    add 2 * 4
    cp LOW(wOamShadow + 40 * 4)
    jp z, .sum
    ld l, a
    ldh a, [rLY]
    sub TIME_LINE
    cp 144 - TIME_LINE
    jp c, .late
    ld h, d                     ; into the loop at the block for this slot
    ld a, l
    and 7 * 4
    ld e, a
    rrca
    rrca
    REPT SPRITE_BLOCK / 4
        add e
    ENDR
    add LOW(.sprites)
    ld e, a
    adc HIGH(.sprites)
    sub e
    ld d, a
    push de
    ld d, h
    ld h, HIGH(wOamShadow)
    ret

.sprites:
    REPT 8
        SPRITE_LINES
        inc l
        inc l
        inc l
    ENDR
    ASSERT @ - .sprites == 8 * SPRITE_BLOCK
    ldh a, [rLY]
    sub TIME_LINE
    cp 144 - TIME_LINE
    jp c, .late
    ld a, l
    cp LOW(wOamShadow + 40 * 4)
    jp nz, .sprites
.sum:
    ld h, d
    ld l, b
    xor a
    REPT 7
        add [hl]
        inc l
    ENDR
    MOST_SPRITES
    ld d, b                     ; on the upper tile's lines
    MOST_SPRITES
    add sp, 64
    pop hl                      ; H = PlaceSplit's D
    dec b                       ; the first marked sprite is the lower tile's
    ld e, WARP_PLACED | WARP_STAGE
    ld a, d
    ld c, WARP_ONE_UPPER
    call .answer
    ld a, b
    ld c, WARP_ONE_LOWER
    call .answer
    ld d, h
    jr .take

.late:                          ; E = the last answer
    add sp, 64
    pop de
; D = the second sprites' slots, E = the answer. No second sprite for a tile that one palette draws.
.take:
    di
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld a, e
    ld [wDxWarpOne], a
    ld a, 1
    ldh [rSVBK], a
    ld h, HIGH(wOamShadow)
    ld l, d
    xor a
    bit 0, e
    jr z, .upper_two
    ld [hl], a
.upper_two:
    bit 1, e
    jr z, .out
    REPT 4
        inc l
    ENDR
    ld [hl], a
.out:
    ei
    ret

; A = the most sprites on a tile's lines without the star's. E's high nibble says no from two fewer on, as the popups'
; digits can add two from one frame to the next.
.answer:
    cp SPRITES_PER_LINE - STAR_ROW - 2
    ret c
    cp SPRITES_PER_LINE - STAR_ROW
    ld a, c
    jr nc, .full
    and $F0
.full:
    or e
    ld e, a
    ret

; PlaceSplit - the second sprites go right after the star's own, or whatever comes later in the OAM would cover them.
; What was there moves up two slots; short of time, only the first two sprites move, to the end. HL -> the first marked
; sprite's attributes. Out: D = the upper tile's second sprite, then the lower's; E = wDxWarpOne. Carry: not placed.
DEF PLACE_LINES EQU 3           ; and one more for 4 sprites that move
DEF LOOK_LINES EQU 10           ; CrowdedStar's

PlaceSplit:
    ld c, l
    ld a, l                     ; the upper tile comes 4 sprites after the lower
    add 4 * 4
    ld l, a
    bit 4, [hl]
    jr nz, .last
    ld l, c
.last:
    ld b, l

.star:
    ld a, l
    add 4
    ld l, a
    dec l
    ld a, [hl+]
    sub WARP_FIRST
    cp WARP_TILES
    jr c, .star
    ld a, l
    sub 3
    ld d, a                     ; the first slot after the star
    ldh a, [hOamCount]
    ld l, a
    cp (40 - 2) * 4 + 1
    ccf
    ret c
    sub d
    jr nc, .after
    ld d, l                     ; an old star's tiles were in the empty slots
    xor a
.after:
    push bc
    ld b, a
    ld a, [hl]
    REPT 4
        inc l
    ENDR
    or [hl]
    jr nz, .no                  ; ShoePass's or ArenaOverlay's
    inc l
    inc l
    inc l
    ld a, b
    rrca
    rrca
    ld b, a
    rrca
    rrca
    and $0F
    add PLACE_LINES + LOOK_LINES
    ld c, a
    ldh a, [rLY]
    cp 144
    jr nc, .all
    add c
    cp 144
    jr c, .all
    sub c
    cp 144 - PLACE_LINES
    jr nc, .no
    ld b, 2
    ld a, d
    add 2 * 4 - 1
    jr .move

.all:
    ld a, l
    sub 2 * 4
.move:                          ; B sprites, from DE to HL, both going down
    ld e, a
    ld d, h
    ld a, b
    and a
    jr z, .moved

.sprite:
    REPT 4
        ld a, [de]
        dec e
        ld [hl-], a
    ENDR
    dec b
    jr nz, .sprite
.moved:
    ld a, e
    add 2 * 4
    ld l, a
    pop bc
    ld e, c
    ld c, WARP_LOWER
    call .second
    ld e, b
    ld c, WARP_UPPER
    call .second
    inc l
    ld d, l
    di
    ld a, DX_WRAM_BANK
    ldh [rSVBK], a
    ld a, [wDxWarpOne]
    or WARP_PLACED
    ld [wDxWarpOne], a
    ld e, a
    ld a, 1
    ldh [rSVBK], a
    ei
    ret

.no:
    pop bc
    scf
    ret

; HL -> the attributes of the second sprite of tile C, going down; hidden if DE's sprite isn't that tile (the star is
; half off the screen).
.second:
    ld a, [de]
    and $E0
    or WARP_SPLIT_ATTR
    ld [hl-], a
    dec e
    ld a, c
    or $80
    ld [hl-], a
    ld a, [de]
    xor c
    ld c, a
    dec e
    ld a, [de]
    ld [hl-], a
    dec e
    ld a, c
    and a
    ld a, [de]
    jr z, .shown
    xor a
.shown:
    ld [hl-], a
    ret
