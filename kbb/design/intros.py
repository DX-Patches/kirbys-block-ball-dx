"""The stage intros ($01-$0B): Kirby pink in every pose, the enemies in their stages' colors.

The sprite table gives a tile without a tag Kirby's palette, so only the others are named here. Where one tile holds
two figures, or a figure needs a fourth color, a sprite in front draws the second one's pixels, and the metasprite
moves to a place with room for it.
"""
import gbtile
import needle
import objects
import palettes

BANK = 0x09
KIRBY, CLOUD, STAR, THIRD, CORAL, FIFTH, RED, SEVENTH = range(8)     # the cards' OBJ palettes
STONE, ORANGE = THIRD, THIRD        # cards 4, 5 and 9; cards 6, 7, 8 and 10
GREEN, BURNT = FIFTH, FIFTH         # card 3; card 6
STITCH = SEVENTH                    # card 6
BANK1 = 0x08

ALL = range(0x100)

POSES = {   # metasprite -> ((tiles, palette), ...); its other tiles are Kirby's
    # 1: the blocks' puffs
    **dict.fromkeys((0x466D, 0x467E, 0x468F, 0x46A0), ((ALL, CLOUD),)),
    # 2: Cappy with and without the cap, the cap in the air and on Kirby
    **dict.fromkeys((0x4426, 0x4437, 0x4448, 0x4459, 0x446A, 0x447B, 0x448C, 0x449D, 0x44AE, 0x44BF),
                    ((ALL, RED),)),
    0x4536: (((0x9D, 0xB3), RED),),
    0x4568: (((0xB3,), RED),),
    **dict.fromkeys((0x4579, 0x4592), (((0xB5, 0xB6, 0xC5), RED),)),
    0x45AB: (((0xB8, 0xB9, 0xCA), RED),),
    0x45C8: (((0xAB, 0xCB, 0xCC), RED),),
    # 3: Sparky
    **dict.fromkeys((0x47A1, 0x47B2, 0x47C3, 0x47D4, 0x47E5, 0x47F6), ((ALL, GREEN),)),
    # 4 and 5: the stars round Kirby; Rocky, and Kirby in stone
    **dict.fromkeys((0x4938, 0x4959, 0x497A), (((0xA2,), STAR),)),
    **dict.fromkeys((0x4A12, 0x4A23, 0x4A34, 0x4A45, 0x4A56), ((ALL, STONE),)),
    # 6: Captain Stitch, burnt Kirby, his smoke
    **dict.fromkeys((0x4CA2, 0x4CB3), ((ALL, STITCH),)),
    **dict.fromkeys((0x4BA3, 0x4BB4, 0x4BC5, 0x4BD6), ((ALL, BURNT),)),
    **dict.fromkeys((0x4CD5, 0x4CE6), ((ALL, CLOUD),)),
    # 7: Spikey
    **dict.fromkeys((0x4DF0, 0x4E01, 0x4E12, 0x4E23), ((ALL, STAR),)),
    # 8: Flamer, Waddle Dee, his smoke, Burn
    **dict.fromkeys((0x4FD1, 0x4FE2), ((ALL, CORAL),)),
    **dict.fromkeys((0x4FF3, 0x5004, 0x5015, 0x5026, 0x5037, 0x5048, 0x5059, 0x506A, 0x507B, 0x508C,
                     0x509D, 0x50AE), ((ALL, ORANGE),)),
    **dict.fromkeys((0x50C4, 0x50D5), ((ALL, CLOUD),)),
    **dict.fromkeys((0x50DA, 0x50FB), ((ALL, STAR),)),
    # 9: the blast, the item box, Burn, Spark, and Kirby in stone
    0x51C1: ((ALL, STAR),),
    0x51D2: ((ALL, CORAL),),
    **dict.fromkeys((0x55B9, 0x55DA, 0x55FB, 0x563C, 0x567D, 0x569A), ((ALL, STAR),)),
    0x56D9: ((ALL, STONE),),
    # 10: Waddle Dee, the right item box, the burst, the star on Kirby's wand
    **dict.fromkeys((0x56F7, 0x5708, 0x5719, 0x572A, 0x573B, 0x574C, 0x575D, 0x576E), ((ALL, ORANGE),)),
    0x577F: ((ALL, CORAL),),
    0x5829: ((ALL, CLOUD),),
    **dict.fromkeys((0x585C, 0x58A6), (((0xA2,), STAR),)),
    **dict.fromkeys((0x587D, 0x58C7), (((0xA3, 0xB6), STAR),)),
    # 11: the bomb's box (theme 27)
    0x5A31: ((ALL, THIRD),),
}

CAP_TILES = {       # bank-1 tiles: Cappy's cap where it meets Kirby in one tile: its cream (1) and red (2)
    0xC3: ('.2..2211', '.....221', '.....222'),
    0xC4: ('112...2.', '12......', '22......'),
    0xB7: ('........', '........', '222.....', '222.....', '22......', '2.......', '2.......', '2.......'),
    0xC6: ('11122222', '2112222.', '121122..', '222222..', '22......', '2.......', '.2222...'),
    0xC9: ('.2222211', '....2211', '......22', '.......2'),
    0xBC: ('.222..22', '2222....', '2222....', '222.....', '22......'),
    0xBD: ('22...2..',),
}
EYE = ('111.....', '1.1.....', '111.....')       # the white inside the ring of a dizzy eye
EYES = ((7, 4), (4, 9))                         # where (y, x) in the 16x16 pose, before its flips
DIZZY = (0x4BE7, 0x4BF8, 0x4C09, 0x4C1A, 0x4C2B, 0x4C3C, 0x4C4D, 0x4C5E)
EYE_TILE = 0x01

CAPPED = {      # metasprite -> its tiles with the cap and Kirby both
    0x4568: (0xC3, 0xC4), 0x4579: (0xB7, 0xC6), 0x4592: (0xB7, 0xC6), 0x45AB: (0xC9,), 0x45C8: (0xBC, 0xBD),
}
NEEDLE = {0x5583: needle.HALF, 0x5594: needle.FULL}     # card 9's, with tiles from $B0 on, behind the background
NEEDLE_TILE = 0xB0
BEHIND = 0x80
SPIKEY = (0x4DF0, 0x4E01, 0x4E12, 0x4E23)       # drawn with the stage's own tiles (palettes.SPIKEY_TILES)

# Card 9's Kirby lies in stone with a metasprite the stages use for Burn, so his animation (bank code, pose, frames)
# takes the same drawing's twin in bank 9, 56D9.
STONE_AT_REST = {0x0C * 0x4000 + 0x6972 - 0x4000: (0x03, 0x4C)}
STONE_TWIN = (0x0F, 0x57)

# The moved metasprites go where they were and into bank 9's free end.
TABLES = range(0x4001, 0x4345, 2)
SPARE = (0x76C0, 0x7780)


def cap_tiles():
    """Bank-1 tiles of cards 1 to 4 and 9."""
    return gbtile.drawn_sprites(CAP_TILES)


def eye_and_feet_tiles(rom):
    """Bank-1 tiles of cards 6, 7, 8 and 10."""
    out = gbtile.drawn_sprites({EYE_TILE: EYE})
    for t in palettes.SPIKEY_FEET_TILES:
        at = palettes.SPIKEY_TILES + (t - 0x90) * 16
        out.append((0x8000 + t * 16, gbtile.encode(
            [[palettes.SPIKEY_FEET_COLOR if y in palettes.SPIKEY_FEET_ROWS and v == 1 else 0 for v in row]
             for y, row in enumerate(gbtile.decode(rom[at:at + 16]))])))
    return out


def _in_front(addr, sprites):
    """The extra sprites that go before the metasprite's own."""
    if addr in DIZZY:
        flips = sprites[0][3] & 0xE0
        return [((13 - y if flips & 0x40 else y) - 8 & 0xFF, (13 - x if flips & 0x20 else x) - 8 & 0xFF,
                 EYE_TILE, flips & 0x80 | CORAL | BANK1) for y, x in EYES]
    tiles = CAPPED[addr] if addr in CAPPED else palettes.SPIKEY_FEET_TILES
    return [(y, x, t, a & 0xE0 | RED | BANK1) for y, x, t, a in sprites if t in tiles]


def patches(rom):
    """-> ({file offset: byte} for the palettes, [(address, bytes)] for the moved metasprites,
    {pose table entry: new address})."""
    tags = objects.pose_tags(rom, BANK, POSES)
    for o, (code, pose) in STONE_AT_REST.items():
        assert tuple(rom[o:o + 2]) == (code, pose)
        tags[o], tags[o + 1] = STONE_TWIN
    moved, rooms = {}, [SPARE]
    for addr in sorted((*CAPPED, *DIZZY, *SPIKEY, *NEEDLE), reverse=True):
        own = objects.metasprite(rom, BANK, addr, tags)
        if addr in NEEDLE:
            moved[addr] = needle.metasprite(NEEDLE[addr], NEEDLE_TILE, BEHIND)
        else:
            moved[addr] = _in_front(addr, own) + own
        end = addr + 4 * len(own) + 1
        for o in objects.entries(rom, BANK, addr):
            tags.pop(o, None)
        if rooms[0][0] == end:
            rooms[0] = (addr, rooms[0][1])
        else:
            rooms.insert(0, (addr, end))

    return (tags, *objects.place(rom, BANK, moved, rooms, TABLES))
