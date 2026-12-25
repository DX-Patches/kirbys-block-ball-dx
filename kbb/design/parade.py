"""The BORDER LINE CLEARED parade ($0C): Kirby with his wand, then the enemies in their stages' colors.

The parade fills some lines with all ten sprites, so nothing here adds one: with the wand up, the star's last rows
share a tile with its handle, and the sprite at the star's right (A1) moves over them with a tile of its own. The
trumpet's shade beside Waddle Dee's mouth is the box's (engine.asm TrumpetShade).
"""
import gbtile
import objects

BANK = 0x09
KIRBY, BRASS, STAR, ORANGE, CORAL, GREEN, BOSS, BOUNCY = range(8)    # theme 28's OBJ palettes

HORN_TILE, HORN_BG = 0xAE, 3        # the face with that shade in it; the BG palette for the box's cell

POSES = {   # metasprite -> (tiles, palette) pairs; other tiles are Kirby's
    0x5CE6: (((0x90,), STAR),),             # the wand up
    0x5D35: (((0x90,), STAR),),
    0x5D07: (((0x96,), STAR),),             # and to his side
    0x5D56: (((0x96,), STAR),),
    0x5D1C: (((0x97, 0xA7), STAR),),
    0x5D6B: (((0x97, 0xA7), STAR),),
    0x5D84: (((0x9D, 0xAD), BRASS), ((0x9E, 0x9F, 0xAE, 0xAF), ORANGE)),        # Waddle Dee's trumpet
    0x5D9D: (((0x9A, 0xAA), BRASS), ((0x9B, 0x9C, 0xAB, 0xAC), ORANGE)),
    **dict.fromkeys((0x5DB6, 0x5DC7, 0x5DD8, 0x5DE9), ((range(0xB0, 0xC4), STAR),)),    # Broom Hatter
    **dict.fromkeys((0x5DFA, 0x5E13, 0x5E30), ((range(0xB4, 0xC8), BOUNCY),)),
    **dict.fromkeys((0x5E49, 0x5E5A, 0x5E6B), ((range(0xB8, 0xCE), GREEN),)),           # Sparky (stage 3)
}

SHEET, SHEET_FIRST = 0x0A * 0x4000 + 0x6801 - 0x4000, 0x90      # the parade's tiles in the ROM
STAR_TIP = 0xA6         # blank in the sheet
STAR_TIP_ROWS = ('31121313', '.3331333', '..3313..')
MOVED = {0x5CE6: -6, 0x5D35: -2}        # A1's new x


def patches(rom):
    """-> {file offset: byte}"""
    out = {}
    for addr, tags in POSES.items():
        for o in objects.entries(rom, BANK, addr):      # each entry's attributes
            assert rom[o] & 0x0F == 0
            tile = rom[o - 1]
            if tile == 0xA1 and addr in MOVED:
                out[o - 2], out[o - 1] = MOVED[addr] & 0xFF, STAR_TIP
                out[o] = rom[o] | STAR
                continue
            pal = next((p for tiles, p in tags if tile in tiles), KIRBY)
            if pal:
                out[o] = rom[o] | pal

    grid = [[int(c) if c != '.' else 0 for c in row] for row in STAR_TIP_ROWS] + [[0] * 8] * 5
    at = SHEET + (STAR_TIP - SHEET_FIRST) * 16
    assert not any(rom[at:at + 16])
    out.update((at + i, b) for i, b in enumerate(gbtile.encode(grid)))
    return out
