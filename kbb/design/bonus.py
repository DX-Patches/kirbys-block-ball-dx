"""The bonus games ($17-$1A): Kirby pink in every pose, one color for each paddle and each figure.

$17 (AIR HOCKEY) has theme 19's palettes, $18 (UP CLOUD) theme 31's, $19 (UP DOWN) and $1A (STAR CATCHER)
theme 20's. Kirby is OBJ5 in all of them. Tiles that hold Kirby and his paddle get a sprite in front with
Kirby's pixels, and those metasprites move to the free end of their bank.
"""
import gbtile
import gameplay
import objects

BANK = 0x02
PADDLE, STAR, ORANGE, CORAL, KIRBY = 1, 2, 3, 4, 5      # OBJ palettes of the bonus games
UFO = 3                 # theme 19 has the UFO there
WORDS = 6               # themes 19 and 31: the background's own white, light blue and navy
BANK1 = 0x08
ALL = range(0x100)

HOCKEY_KIRBY = (0x6AB8, 0x6AD9, 0x6AFA, 0x6BAC, 0x6BC9, 0x6BEA, 0x6C0B, 0x6C30, 0x6D30, 0x6D51, 0x6D72, 0x6D93,
                0x6DB4, 0x6DD5, 0x6DF6, 0x6E17, 0x6E38, 0x6E59, 0x6E7A, 0x6E9B, 0x6EBC)
HOCKEY_UFO = (0x6A44, 0x6A61, 0x6A7E, 0x6A9B, 0x6B1B, 0x6B38, 0x6B55, 0x6B72, 0x6B8F, 0x6C55, 0x6C72, 0x6C8F,
              0x6CAC, 0x6CC9, 0x6CE6, 0x6D0B)
KIRBY_PADDLE = (0x60, 0x61, 0x94, 0x9F, 0x6A, 0x6B)
UFO_PADDLE = (0x28, 0x29)
SWEAT = (0x27, 0xDE)

POSES = {   # metasprite -> ((tiles, palette), ...); tiles without one keep the table's
    **dict.fromkeys(HOCKEY_KIRBY, ((KIRBY_PADDLE, PADDLE), (ALL, KIRBY))),
    **dict.fromkeys(HOCKEY_UFO, ((UFO_PADDLE, CORAL), (SWEAT, PADDLE), (ALL, UFO))),
    # GOAL's letters as they flash, on the band's light blue
    **dict.fromkeys((0x7745, 0x7752, 0x775F, 0x776C, 0x7779, 0x7786, 0x7793, 0x77A0), ((ALL, WORDS),)),
    # UP CLOUD: the words, and the blockers when they're hit (standing: BLOCKER)
    **dict.fromkeys((0x700B, 0x7034, 0x704D), ((ALL, WORDS),)),
    **dict.fromkeys((0x6EF6, 0x6F0F, 0x6F28, 0x6F41, 0x6F5A, 0x6F73), ((ALL, ORANGE),)),
    # UP DOWN: a prize as it lights up, its picture in the panel's colors
    0x7160: (((0xA2, 0xA3, 0xA8, 0xA9), ORANGE), (ALL, KIRBY)),
    0x717D: (((0xA4, 0xA5, 0xAA, 0xAB), STAR), (ALL, KIRBY)),
    0x71A2: ((ALL, KIRBY),),
    # STAR CATCHER: Kirby on his way into the ring and in it, the stars, POINTS and 2UP, the puffs before a star
    **dict.fromkeys((0x7235, 0x723E, 0x7588, 0x7599, 0x75AA, 0x75BB, 0x75CC, 0x75DD, 0x75EE, 0x75FF, 0x7610, 0x7621,
                     0x7632, 0x7643, 0x7654, 0x7665, 0x7676, 0x7687), ((ALL, KIRBY),)),
    **dict.fromkeys((0x727B, 0x73C8, 0x73D9, 0x73EA, 0x73FB, 0x740C, 0x741D, 0x742E, 0x743F, 0x74E5, 0x74F2, 0x74FF,
                     0x750C, 0x7519, 0x7526, 0x753C, 0x7577), ((ALL, STAR),)),
    0x74B8: ((ALL, CORAL),),
    **dict.fromkeys((0x7259, 0x726A), ((ALL, PADDLE),)),
}
BLOCKER = 0x6EDD
RIMLESS = {     # its tiles without the white outside the outline, in bank 1
    0x8B: ('', '', '......23', '.....332', '....3221', '...23212', '...32121', '...32212'),
    0x8C: ('', '', '33333333', '22222222', '21313121', '12323212', '21313121', '12121212'),
    0x9B: ('...32121', '...32212', '...23221', '....3222', '.....332', '......23'),
    0x9C: ('21232121', '12121212', '21212121', '12121212', '22222222', '33333333'),
}

# Kirby's pixels in the tiles of the paddle he holds, as sprite tiles in bank 1: his body 1, his shade 2.
HELD = {
    0x60: ('', '', '', '', '', '', '....21.2', '....11.1'),
    0x61: ('', '', '', '', '.221122.', '21111112', '11111111', '11111111'),
    0x94: ('', '', '', '', '', '', '.211112.', '11111111'),
    0x9F: ('', '', '', '', '', '', '....212.', '....1112'),
}
HELD_POSES = (0x6AB8, 0x6AD9, 0x6AFA, 0x6BC9, 0x6BEA, 0x6C0B, 0x6C30)       # 6BAC is in no table

# AIR HOCKEY's POINT panels (the window). A figure's upper left cell also holds the panel's light blue, the others its
# white. The UFO's dome is that light blue itself, which leaves his cells the white of the saucer's shine.
KIRBY_BACK, KIRBY_FRONT, UFO_TOP, UFO_FEET = range(1, 5)        # BG palettes of theme 19
PANEL = {       # tile -> (row, column), palette, pixels
    0x0A: ((1, 1), KIRBY_BACK,
           ('.....333', '...33211', '..321111', '..311111', '.3111111', '32111111', '31111111', '31112111')),
    0x0B: ((1, 2), KIRBY_FRONT,
           ('32333...', '123113..', '1112113.', '3131213.', '3131223.', '3131233.', '111113..', '131113..')),
    0x0F: ((2, 1), KIRBY_FRONT,
           ('32112211', '32222221', '.3332222', '.3333222', '32222322', '.3333333')),
    0x10: ((2, 2), KIRBY_FRONT,
           ('111123..', '111223..', '22223...', '2223333.', '23322223', '3333333.')),
    0xF9: ((1, 13), UFO_TOP,
           ('11111133', '11113321', '11132111', '11131131', '11321131', '11322111', '11333333', '132..222')),
    0xFA: ((1, 14), UFO_TOP,
           ('331.....', '1233....', '11223...', '31123...', '311223..', '112223..', '333333..', '2222223.')),
    0xFC: ((2, 13), UFO_FEET,
           ('32...222', '32..2222', '33333333', '..3...11', '...3.113', '....333.')),
    0xFD: ((2, 14), UFO_FEET,
           ('22222223', '22222223', '33333333', '311.13..', '31.13...', '.333....')),
}
PANEL_CELLS = {cell: pal | BANK1 for cell, pal, _ in PANEL.values()}


def panel_tiles():
    return [((0x8000 if t & 0x80 else 0x9000) + t * 16, gbtile.drawn(rows)) for t, (_, _, rows) in PANEL.items()]


TABLES = range(0x688D, 0x68A3, 2)
SPARE = (0x7C62, 0x8000)

SCORE_BAR = 8                   # the overlay's lines count from the top of the map, a row above the score bar's end

# STAR CATCHER's ring: its hole is white, and so is the ball of Kirby in it. While his face is there, the hole's cells
# take his palette from bank-1 copies (engine.asm RingFace), and the ring's own colors there come from sprites above
# and below him, where a crowded line can't touch him.
RING_CELL = (8, 9)              # the first of 3 rows of 2
RING_BG = 7 | BANK1
RING_FACES = (0xB0, 0xC6)       # the faces' tiles, but for the puffs' two between them, which aren't pink
RING = {
    0x1D: ('13330333', '33321111', '31110000', '11000000', '00000033', '00003322', '00032211', '00321111'),
    0x1E: ('33303331', '11112333', '00001113', '00000011', '33000000', '22330000', '11223000', '11112300'),
    0x21: ('03211111', '03211111', '32111111', '32111111', '32111111', '32111111', '03211111', '03211111'),
    0x22: ('11111230', '11111130', '11111123', '11111113', '11111113', '11111113', '11111130', '11111130'),
    0x25: ('00321111', '00032111', '00003321', '00000033', '11000000', '31110000', '33321111', '13330333'),
    0x26: ('11111300', '11113000', '11330000', '33000000', '00000011', '00001113', '11112333', '33303331'),
}
RING_RIM = {                    # tile -> its place on the screen, its pixels in OBJ7
    0x00: (60, 72, ('', '', '', '', '1', '...21111', '.111', '11')),
    0x01: (60, 80, ('', '', '', '', '.......1', '11112', '....111', '......11')),
    0x02: (84, 72, ('11', '.111', '...21111', '1')),
    0x03: (84, 80, ('......11', '....111', '11112', '.......1')),
}


def ring_overlay():
    """-> [(y, x, tile, attributes)]."""
    return [(y + SCORE_BAR, x, t, 7 | BANK1) for t, (y, x, _) in RING_RIM.items()]


def ring_tiles():
    return ([(0x9000 + t * 16, gbtile.drawn(rows)) for t, rows in RING.items()]
            + gbtile.drawn_sprites({t: rows for t, (_, _, rows) in RING_RIM.items()}))


def hud_tiles():
    """The score bar's star and Kirby, as in the stages."""
    return gameplay.hud_tiles()[-2:]


def b1_tiles():
    """Bank-1 tiles by screen, beside the Warp Star's."""
    return {
        'Hockey': gbtile.drawn_sprites(HELD) + panel_tiles(),
        'UpCloud': gbtile.drawn_sprites(RIMLESS) + hud_tiles(),
        'UpDown': hud_tiles(),
        'StarCatcher': ring_tiles() + hud_tiles(),
    }


# The score bar's cells (the window's first row): Kirby's face and the star.
HUD_CELLS = {0: 7 | BANK1, 12: 5 | BANK1}       # BG palettes of themes 19 and 20


def patches(rom):
    """-> ({file offset: byte} for the palettes, [(address, bytes)] for the moved metasprites,
    {pose table entry: new address})."""
    tags = objects.pose_tags(rom, BANK, POSES)
    for o in objects.entries(rom, BANK, BLOCKER):
        tags[o] = rom[o] | ORANGE | (BANK1 if rom[o - 1] in RIMLESS else 0)
    moved = {}
    for addr in HELD_POSES:
        es = objects.metasprite(rom, BANK, addr, tags)
        moved[addr] = [(y, x, t, a & 0xE0 | KIRBY | BANK1) for y, x, t, a in es if t in HELD] + es
    return (tags, *objects.place(rom, BANK, moved, [SPARE], TABLES))
