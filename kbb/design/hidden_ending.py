"""The hidden ending ($0D, $0E: Kirby falls through the cloud, THE END?): every sprite in its own colors.

The scene's metasprites carry their palettes, as in objects.py. Where one tile holds two things, a bank-1 sprite in
front draws the second; those poses get longer, so they go where ending.py's moved poses were.
"""
import ending

BANK = ending.BANK
FIRST, END = 0x58A5, 0x60A1     # the scene's metasprites, one after the other

# Theme 21's OBJ palettes
KIRBY, PAPER, STAR, GOLD, DUST, SUNK_STAR, KIRBY_B1 = range(7)
BANK1, HFLIP = 0x08, 0x20

TILES = {
    # The box that hides Dedede's picture until it forms, in the background's own colors.
    PAPER: (0x60, 0x61, 0x63, 0x64, 0x65, 0x68, 0x69, 0x6C, 0x6D, 0x70, 0x71, 0x74, 0x75, 0x78, 0x79, 0x7C, 0x7D,
            0x80, 0x81, 0x84, 0x85, 0x88, 0x89, 0x8C, 0x8D, 0x90, 0x91, 0x94, 0x95, 0x98, 0x99, 0x9C, 0x9D,
            0xCE, 0xDE, 0xDF),
    # The small stars, the Warp Star (flying, then in the cloud) and Kirby's bundle.
    STAR: (0x0A, 0x1A, *range(0x40, 0x49), 0xA0, 0xA1, 0xA2, 0xA3, 0xA5, 0x3B, 0x4B, 0x50, 0x51, 0x52, 0x53,
           0x5B, 0x5C),
    SUNK_STAR: (0x6F, 0xA4, 0xA6, 0xA8),        # shaded only by the cloud's edge
    DUST: (*range(0xA9, 0xB1), 0xBF, *range(0xB2, 0xBE), *range(0xC2, 0xCE), 0xDC, 0xDD, 0xEC, 0xED),
}
LETTER_TILES = {        # THE END and its "?": gold over yellow
    GOLD: (*range(0x01, 0x0A), *range(0x0B, 0x10), 0x29, 0x4D),
    STAR: (*range(0x11, 0x1A), *range(0x1B, 0x20), 0x2A, 0x5D),
}
KIRBY_TILES = (*range(0x22, 0x28), *range(0x2C, 0x30), *range(0x32, 0x38), *range(0x3C, 0x40), 0x49, 0x4A, 0x4E,
               0x4F, 0x59, 0x5A, 0x5E, 0x5F, *range(0xD0, 0xDC), *range(0xE0, 0xEC))

PALETTE = {t: pal for pal, tiles in TILES.items() for t in tiles}
PALETTE.update((t, pal) for pal, tiles in LETTER_TILES.items() for t in tiles)
PALETTE.update((t, KIRBY) for t in KIRBY_TILES)

# Bank-1 sprites: Kirby's head on the Warp Star, the cloud's edge at the star's tip, and the pixels of the
# bundle and its stick in Kirby's own tiles.
HEAD_L, HEAD_R, EDGE, STICK_1, STICK_2, STICK_3, STICK_4 = range(0x60, 0x67)
SPRITES = {
    HEAD_L: ('..221122', '.2211111', '.1.12111', '11.1.111', '1211.111', '..211111', '....2221', '.......1'),
    HEAD_R: ('2.......', '1.......', '12......', '11......', '11......', '12......', '1.......', ''),
    EDGE: ('', '', '', '', '', '.....2..', '...2....', '22......'),
    STICK_1: ('', '', '', '1.......', '.11.....', '...1....', '', ''),
    STICK_2: ('', '', '1.......', '.1......', '2.1.....', '2.......', '', ''),
    STICK_3: ('', '1.1.....', '2.1.....', '2..1....', '', '', '', ''),
    STICK_4: ('...1....', '', '', '', '', '', '', ''),
}

# pose -> its entries in front: y, x, tile, attributes
POSES = {
    0x5C6F: ((-11, 1, HEAD_L, KIRBY_B1 | BANK1), (-10, 9, HEAD_R, KIRBY_B1 | BANK1)),
    0x5EE8: ((-4, 4, EDGE, PAPER | BANK1),),
    0x6045: ((-8, 0, STICK_1, STAR | BANK1 | HFLIP),),
    0x605E: ((-8, 0, STICK_2, STAR | BANK1 | HFLIP),),
    0x6077: ((-8, -8, STICK_4, STAR | BANK1),),
    0x5E83: ((-8, -8, STICK_3, STAR | BANK1),),
    0x5E9C: ((-8, -8, STICK_2, STAR | BANK1),),
    0x5EB5: ((-8, -8, STICK_1, STAR | BANK1),),
}


def b1_tiles():
    return ending.encode_sprites(SPRITES)


def _entries(rom, addr):
    at = BANK * 0x4000 + addr - 0x4000
    while rom[at] != 0x80:
        yield at
        at += 4


def patches(rom):
    """-> {file offset: attribute byte} for the poses that stay in place."""
    out, addr = {}, FIRST
    while addr < END:
        for at in _entries(rom, addr):
            assert rom[at + 3] & 0x0F == 0
            pal = PALETTE[rom[at + 2]]
            if pal and addr not in POSES:
                out[at + 3] = rom[at + 3] | pal
        addr = ending.pose_end(rom, addr) + 1
    return out


def poses(rom):
    """As ending.poses, for POSES, in the places ending.py's poses left."""
    blobs = {}
    for addr, front in POSES.items():
        blob = b''.join(bytes((y & 0xFF, x & 0xFF, t, at)) for y, x, t, at in front)
        for at in _entries(rom, addr):
            blob += rom[at:at + 3] + bytes((rom[at + 3] | PALETTE[rom[at + 2]],))
        blobs[addr] = blob + b'\x80'
    return ending.place(rom, blobs, ending.vacated(rom))
