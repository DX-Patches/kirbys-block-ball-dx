; Kirby's Block Ball DX: shared hardware, ROM and WRAM definitions.

; Hardware registers
DEF rROMB              EQU $2100      ; MBC1 ROM bank select; the current bank's id is the byte at [$4000]
DEF rTIMA              EQU $FF05
DEF rTAC               EQU $FF07
DEF rIF                EQU $FF0F
DEF rLCDC              EQU $FF40
DEF rSTAT              EQU $FF41
DEF rSCY               EQU $FF42
DEF rSCX               EQU $FF43
DEF rLY                EQU $FF44
DEF rLYC               EQU $FF45
DEF rWY                EQU $FF4A
DEF rVBK               EQU $FF4F
DEF rHDMA1             EQU $FF51      ; HDMA1-5: CGB VRAM DMA (general-purpose with the screen off)
DEF rBCPS              EQU $FF68
DEF rBCPD              EQU $FF69
DEF rOCPS              EQU $FF6A
DEF rOCPD              EQU $FF6B
DEF rSVBK              EQU $FF70
DEF rIE                EQU $FFFF

; Original Kirby's Block Ball ROM routines & WRAM variables
DEF OamDma             EQU $FF80
DEF OrigVramQ          EQU $15CB      ; drains $C438 VRAM update buffer into $9800..$9FFF
DEF LcdOff             EQU $1667      ; waits for LY=$91, then disables the LCD
DEF LcdOn              EQU $168A      ; writes wShadowLcdc -> rLCDC

DEF wOamShadow         EQU $C000
DEF wShadowLcdc        EQU $C14C
DEF wShadowWy          EQU $C151      ; rWY from the next VBlank on (rWX is always 7 on the title)
DEF wShadowBgp         EQU $C14D
DEF wPlayState         EQU $C154
DEF wRoundIdx          EQU $C167      ; 0-based
DEF ARENA_ROUND        EQU $0A        ; wRoundIdx in a stage's boss arena
DEF ROUND_CLEAR        EQU $16        ; wPlayState from a round's last block to the next round
DEF wFrameCnt          EQU $C15D
DEF wEnemies           EQU $C2F7      ; five records; first byte: 0 = gone, bit 7 clear = turned into an item box
DEF ENEMY_SIZE         EQU $13
DEF wStageNum          EQU $C1BD      ; 1..11
DEF hVramQueueLen      EQU $FF93      ; the bytes in wVramQueue, where the next entry goes
DEF wVramQueue         EQU $C438      ; VRAM update buffer drained at $15CB
DEF wSgbScreen         EQU $DACC      ; $00..$2B screen ID passed to 08:$4B3B / 08:$4B48

DEF hOamCount          EQU $FF8D      ; shadow OAM bytes the game wrote this frame
DEF hBusy              EQU $FF8E      ; nonzero while the VBlank handler's game work runs
DEF wTailSp            EQU $DE00      ; SP in the tail pass; the game's stack stays above $DF00, its sound below $DDA0
DEF hBarLine           EQU $FF97      ; which line interrupt comes next: 0 = line 0's, 1 = line 7's
DEF hScrollX           EQU $FF8F      ; rSCX and rSCY from the next VBlank on
DEF hScrollY           EQU $FF91

; DX state lives in CGB WRAM bank 2, which the game never maps. The stack ($DFxx) shares that
; window, so the bank is only mapped while VBlank can't fire: in the VBlank handler before its
; `ei`, with the screen off, with VBlank masked in IE, or under `di`.
DEF DX_WRAM_BANK       EQU 2
DEF wDxInitDone        EQU $D000      ; DX_INITED once a screen has come up
DEF DX_INITED          EQU $A5
DEF wDxScreen          EQU $D001      ; wSgbScreen
DEF wDxTheme           EQU $D002      ; its theme (palettes.py THEMES)
DEF wDxPalBank         EQU $D003      ; the palettes' bank and address, five fade steps of 128 bytes
DEF wDxPalLo           EQU $D004
DEF wDxPalHi           EQU $D005
DEF wDxSprHi           EQU $D006      ; page of the sprites' table, tile -> attributes
DEF wDxLutHi           EQU $D007      ; page of the cells' table (LUT), tile -> attributes; 0 = static maps
; The VBlank tramp reads from wDxLutHi to wDxOamDone in this order. It ORs the next four: any nonzero sends it
; into the engine.
DEF wDxForcePal        EQU $D008      ; 1 = force palette upload on next VBlank, 2 = on the next with time for it
DEF wDxSplit           EQU $D009      ; 1 = a sprite tile drawn by two sprites waits for its second
DEF wDxVbWork          EQU $D00A      ; nonzero = the theme has overlay sprites
DEF wDxAbilPend        EQU $D00B      ; 1 + ability index: its bank-1 picture waits for a quiet VBlank
DEF wDxLastBgp         EQU $D00C      ; wShadowBgp at the last palette upload
DEF wDxOamDone         EQU $D00D      ; wFrameCnt of the shadow OAM the tail pass has colored
DEF wDxTitleSwap       EQU $D00E      ; nonzero once the title's O has dropped the drawn Kirby
DEF K_RESTORE_LINE     EQU 58         ; window line the title's K split puts BG4/BG6/BG7 back from
DEF TITLE_STAR_BYTES   EQU 5 * 4 * 4  ; the shadow OAM's bytes for the title's 5 stars
DEF TITLE_OVERLAY_SLOT EQU 40 - 9     ; the drawn Kirby's 9 sprites (TitleOverlay)
DEF wDxHornCol         EQU $D00E      ; the parade's use of it: the box's column with the shade (TrumpetShade)
DEF wDxRingFace        EQU $D00E      ; the star catcher's: 1 while its hole's cells are Kirby's pink (RingFace)
DEF wDxSavedLcd        EQU $D00F      ; rLCDC as ApplyScreenDX found it
DEF wDxArenaOv         EQU $D010      ; 1 = stage 8's arena: the right wall's corner overlay sprites;
                                      ; else ShoePass's tag + 1 (stage 7's and 8's rounds), or
                                      ; TAIL_OVERLAY: the theme's own overlay list
DEF wDxWarpGold        EQU $D011      ; nonzero while OBJ7 has the colors of WarpGold: 2 set by this VBlank,
                                      ; 1 by the last
DEF wDxWarpOne         EQU $D012      ; the star's tiles that one palette has to draw (WARP_ONE_*); the high nibble is
                                      ; for the frames after, until CrowdedStar has looked again
DEF wDxWarpAttr        EQU $D013      ; the attributes of a tile in one palette while wDxWarpGold isn't 0
DEF WARP_ONE_UPPER     EQU $11
DEF WARP_ONE_LOWER     EQU $22
DEF WARP_ONE_ALL       EQU WARP_ONE_UPPER | WARP_ONE_LOWER
DEF WARP_PLACED        EQU $04        ; this frame's second sprites are in the shadow OAM already
DEF WARP_STAGE         EQU $88        ; where the tail pass places them, and a tile without its own is drawn in
                                      ; one palette
DEF SCREEN_UP_CLOUD    EQU $18
DEF SHOE_TAGS          EQU $10        ; above ShoePass's tags
DEF TAIL_OVERLAY       EQU $80        ; also bit 15 of an OverlayThemes entry
DEF TAIL_FIRST_SLOT    EQU 30         ; a TAIL_OVERLAY's sprites are in this shadow OAM slot and up
DEF TITLE_SETTLED      EQU TAIL_OVERLAY | 1 ; a TAIL_OVERLAY whose sprites the game clears itself on leaving
DEF DX_STATE_SIZE      EQU 32

; Bank assignments (the ROM stays 512 KB MBC1+RAM+BAT; [$4000] of every bank is left alone)
DEF DX_ENGINE_BANK     EQU $08        ; free from $5998; the SGB hooks are in this bank too
DEF BUSY_TAIL          EQU $80 | DX_ENGINE_BANK / 2 ; hBusy while the tail pass runs (BusyVBlank doubles it)
DEF DX_LOCKOUT_BANK    EQU $09        ; free from $6640
DEF DX_PAL_BANK1       EQU $14        ; free from $60C0; build.py says which themes are where
DEF DX_PAL_BANK2       EQU $17        ; free from $5FA0
DEF DX_PAL_BANK3       EQU $09        ; beside the lockout
DEF PAL1_BLASTER       EQU $60C0
DEF PAL2_BLASTER       EQU $5FA0
DEF PAL3_BLASTER       EQU $6800
