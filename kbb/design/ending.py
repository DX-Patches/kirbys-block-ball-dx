"""The ending scene, the credits and THE END ($11-$14): the pixels a palette can't give Kirby, as sprites.

The poses with such a sprite are copied to the free end of their bank with the extra entries (POSE_ROOM), and the pose
table points there. The joystick's poses get navy sprites behind them, over the background star that would show around
it.
"""
import gbtile

BANK = 0x1E                     # the ending's metasprites
TABLE, TABLE_END = 0x4001, 0x4441       # dw the poses, in the game's order
POSE_ROOM = ((0x6FF0, 0x7100), (0x7F50, 0x8000))        # 0xFF in the original

MAP_BANK, MAP_ADDR = 0x04, 0x7600       # the attribute maps, then the tiles (0xFF in the original)

# Bank-1 sprite tiles. EYES_SPIN covers both eyes; EYES_STAND is the left one, and the right is its mirror.
EYES_STAND, EYES_SPIN, SPARKS, SLIVER_1, SLIVER_2, NAVY = range(0x60, 0x66)
SPRITES = {
    EYES_STAND: ('....11..', '...11.1.', '...1111.', '....11..', '', '', '', ''),
    EYES_SPIN: ('.....11.', '....1111', '....1.11', '.....11.', '.11.....', '11.1....', '1111....', '.11.....'),
    SPARKS: ('...1....', '', '.......1', '', '', '', '', ''),
    SLIVER_1: ('..22....', '...2....', '', '', '', '', '', ''),
    SLIVER_2: ('', '', '', '.....2..', '.....2..', '.....2..', '', ''),
    NAVY: ('11111111',) * 8,
}
WHITE, NAVY_OBJ, BANK1 = 1, 7, 0x08     # OBJ1's first color, THE END's OBJ7, the bank-1 bit
HFLIP, VFLIP = 0x20, 0x40

_W = WHITE | BANK1
_SPARKS = (-10, 16, SPARKS, _W)
_SLIVERS = ((8, 8, SLIVER_1, 0), (8, 16, SLIVER_2, 0))   # Kirby's pink and bank 1 come from SprTheEnd
_STAR_COVER = tuple((y, x, NAVY, NAVY_OBJ | BANK1) for y in (-8, 0) for x in (-8, 0))

# pose -> (entries in front of the game's own, entries behind them): y, x, tile, attributes
POSES = {
    0x4549: (((-9, -8, EYES_STAND, _W), (-9, -1, EYES_STAND, _W | HFLIP)), ()),
    0x455A: (((-11, -8, EYES_STAND, _W | VFLIP), (-11, -1, EYES_STAND, _W | HFLIP | VFLIP)), ()),
    0x45EB: (((-6, -6, EYES_SPIN, _W),), ()),
    0x45FC: (((-6, -2, EYES_SPIN, _W | HFLIP),), ()),
    0x460D: (((-2, -2, EYES_SPIN, _W | HFLIP | VFLIP),), ()),
    0x461E: (((-2, -6, EYES_SPIN, _W | VFLIP),), ()),
    0x4CD1: ((_SPARKS, *_SLIVERS), ()),
    0x4CF2: (_SLIVERS, ()),
    0x4D13: ((_SPARKS, *_SLIVERS), ()),
    0x4ECF: ((), _STAR_COVER),
    0x4EF0: ((), _STAR_COVER),
    0x4F11: ((), _STAR_COVER),
}

# THE END's window cells around Kirby, whose back shows between the letters: BG1 has his dark pink for the letters'
# light shade, BG2 his light pink. The last two cells have both shades, so there sprites draw his slivers.
BACK_CELLS = {(5, 16): 1, (6, 16): 1, (7, 13): 1, (7, 15): 1, (7, 14): 2, (8, 13): BANK1, (8, 14): BANK1}
LETTER_TILES = 0x16 * 0x4000 + 0x621A - 0x4000      # tiles $70-$BF as THE END loads them
SLIVER_TILES = {0x9B: '', 0x9C: '', 0xB9: SLIVER_1, 0xBA: SLIVER_2}    # before Kirby peeks, and after


def _grid(rows):
    return [[int(c) if c in '123' else 0 for c in row.ljust(8, '.')] for row in rows]


def encode_sprites(sprites):
    return [(0x8000 + t * 16, gbtile.encode(_grid(rows))) for t, rows in sprites.items()]


def sprite_tiles(ids):
    return encode_sprites({t: SPRITES[t] for t in ids})


def the_end_tiles(rom):
    """Bank-1 tiles of the star field and THE END: the sprites', and the letters with his slivers in black."""
    out = sprite_tiles((EYES_SPIN, SPARKS, SLIVER_1, SLIVER_2, NAVY))
    for t, sliver in SLIVER_TILES.items():
        at = LETTER_TILES + (t - 0x70) * 16
        g = gbtile.decode(rom[at:at + 16])
        if sliver:
            for y, row in enumerate(_grid(SPRITES[sliver])):
                for x, v in enumerate(row):
                    if v:
                        assert g[y][x] == 1
                        g[y][x] = 3
        out.append((0x8000 + t * 16, gbtile.encode(g)))
    return out


def pose_end(rom, addr):
    """The address of the $80 that ends the metasprite."""
    while rom[BANK * 0x4000 - 0x4000 + addr] != 0x80:
        addr += 4
    return addr


def vacated(rom):
    """[[first, end]]: the places in the ROM that the poses in POSES moved out of."""
    rooms = []
    for addr in sorted(POSES):
        if rooms and rooms[-1][1] == addr:
            rooms[-1][1] = pose_end(rom, addr) + 1
        else:
            rooms.append([addr, pose_end(rom, addr) + 1])
    return rooms


def place(rom, blobs, rooms):
    """{pose's address: its new bytes} -> ([(address, bytes)] in rooms, {pose table entry: the pose's new address})."""
    base = BANK * 0x4000 - 0x4000
    out, moved = [], {}
    rooms = [list(r) for r in rooms]
    for addr, blob in blobs.items():
        room = next(r for r in rooms if r[1] - r[0] >= len(blob))
        out.append((room[0], blob))
        moved[addr] = room[0]
        room[0] += len(blob)
    table = {}
    for entry in range(TABLE, TABLE_END, 2):
        addr = int.from_bytes(rom[base + entry:base + entry + 2], 'little')
        if addr in moved:
            table[entry] = moved.pop(addr)
    assert not moved
    return out, table


def poses(rom):
    """-> ([(address, metasprite bytes)] in POSE_ROOM, {pose table entry's address: the pose's new address})."""
    base = BANK * 0x4000 - 0x4000
    entries = lambda es: b''.join(bytes((y & 0xFF, x & 0xFF, t, at)) for y, x, t, at in es)
    blobs = {addr: entries(front) + rom[base + addr:base + pose_end(rom, addr)] + entries(behind) + b'\x80'
             for addr, (front, behind) in POSES.items()}
    out, table = place(rom, blobs, POSE_ROOM)
    assert all(set(rom[base + addr:base + addr + len(blob)]) == {0xFF} for addr, blob in out)
    return out, table
