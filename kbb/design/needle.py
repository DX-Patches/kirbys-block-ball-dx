"""Needle Kirby, in the stages, their demos and the intros: yellow spikes round his pink face.

One sprite palette can't hold his face, the ring round it, the spikes and the outline, and in the game's tiles the
face and the spikes meet. Here the same drawing is cut anew: the spikes in tiles of their own, and the face with its
ring. No line holds more than four of his sprites.
"""
import gbtile
import objects

SHEETS = (0x04 * 0x4000 + 0x1A41, 0x0A * 0x4000 + 0x1F01)       # tiles $84-$8B, for the stages and the intros
FIRST = 0x84
HALF, FULL = 0, 1
# Bank -> (pose table entry, the game's metasprite, the new one's address), half and full. Stage 9's intro has its own
# pair (intros.py); two more pairs, at 09:4E34 and 17:4B4D, are in no animation.
POSES = {
    0x02: ((0x5A14, 0x5E7A, 0x7DB0), (0x5A16, 0x5E8B, 0x7DD0)),
    0x17: ((0x4019, 0x4759, 0x7E00), (0x401B, 0x476A, 0x7E20)),
}
SPIKES, FACE = objects.STAR, objects.KIRBY

# Each row's columns with the ring and the face, from the pose's middle.
FACES = {
    HALF: {-5: (-1, -1), -4: (-2, 1), -3: (-3, 2), -2: (-4, 3), -1: (-4, 4), 0: (-4, 4), 1: (-4, 3), 2: (-3, 2),
           3: (-2, 1), 4: (-1, -1)},
    FULL: {-6: (-3, 2), -5: (-4, 3), -4: (-5, 4), -3: (-5, 5), -2: (-6, 5), -1: (-6, 5), 0: (-6, 5), 1: (-6, 5),
           2: (-6, 4), 3: (-5, 4), 4: (-4, 3), 5: (-3, 2)},
}
FLIP_Y, TURN = 0x40, 0x60
BANK1 = objects.MARK
# (y, x), tile, flips, palette
SPRITES = {
    HALF: [((-5, -4), 0x88, 0, FACE | BANK1), ((-1, -3), 0x89, 0, FACE | BANK1),
           ((-8, -8), 0x84, 0, SPIKES), ((-8, 0), 0x85, 0, SPIKES),
           ((0, -8), 0x84, FLIP_Y, SPIKES), ((0, 0), 0x85, FLIP_Y, SPIKES)],
    FULL: [((-4, -6), 0x8A, 0, FACE | BANK1), ((-4, 2), 0x8B, 0, FACE | BANK1),
           ((-12, -4), 0x8A, 0, FACE), ((4, -4), 0x8A, TURN, FACE),
           ((-13, -11), 0x86, 0, SPIKES), ((5, 3), 0x86, TURN, SPIKES),
           ((-14, -5), 0x87, 0, SPIKES), ((6, -3), 0x87, TURN, SPIKES),
           ((3, -11), 0x88, 0, SPIKES), ((-11, 3), 0x88, TURN, SPIKES),
           ((-5, -12), 0x89, 0, SPIKES), ((-3, 4), 0x89, TURN, SPIKES)],
}


def _signed(v):
    return (v + 128 & 0xFF) - 128


def _flipped(grid, flips):
    if flips & 0x40:
        grid = grid[::-1]
    return [row[::-1] for row in grid] if flips & 0x20 else grid


def _drawing(rom, bank, addr):
    """{(y, x): color} of the game's pose."""
    out = {}
    for y, x, tile, attr in objects.metasprite(rom, bank, addr, {}):
        at = SHEETS[0] + (tile - FIRST) * 16
        for j, row in enumerate(_flipped(gbtile.decode(rom[at:at + 16]), attr)):
            for i, color in enumerate(row):
                if color:
                    out.setdefault((_signed(y) + j, _signed(x) + i), color)
    return out


def tiles(rom):
    """-> {(bank, tile): 16 bytes}: every sprite's pixels, and together the game's drawing."""
    out = {}
    for pose, sprites in SPRITES.items():
        bank, entries = next(iter(POSES.items()))
        drawing = _drawing(rom, bank, entries[pose][1])
        face = {(y, x) for y, (first, last) in FACES[pose].items() for x in range(first, last + 1)}
        drawn = {}
        for (y, x), tile, flips, attr in sprites:
            in_face = attr & 7 == FACE
            grid = [[drawing.get((y + j, x + i), 0) if ((y + j, x + i) in face) == in_face else 0
                     for i in range(8)] for j in range(8)]
            drawn.update({(y + j, x + i): c for j, row in enumerate(grid) for i, c in enumerate(row) if c})
            raw = gbtile.encode(_flipped(grid, flips))
            assert out.setdefault((attr >> 3, tile), raw) == raw, hex(tile)
        assert drawn == drawing
    return out


def b1_tiles(rom):
    """The bank-1 tiles, which come with his power's picture in the stages and with the intros' own."""
    return sorted((0x8000 + tile * 16, raw) for (bank, tile), raw in tiles(rom).items() if bank)


def sheet_patches(rom):
    """-> {file offset: byte}: the tiles that take the place of the game's."""
    return {sheet + (tile - FIRST) * 16 + i: b for (bank, tile), raw in tiles(rom).items() if not bank
            for sheet in SHEETS for i, b in enumerate(raw)}


def metasprite(pose, first=FIRST, attr=0):
    """[(y, x, tile, attributes)] with the sheet's tiles from `first` on."""
    return [(y & 0xFF, x & 0xFF, tile if pal & BANK1 else tile - FIRST + first, flips | pal | attr)
            for (y, x), tile, flips, pal in SPRITES[pose]]


def poses(rom, bank):
    """-> [(address, metasprite bytes)], {pose table entry: address}."""
    blobs, table = [], {}
    base = bank * 0x4000 - 0x4000
    for pose, (entry, addr, new) in enumerate(POSES[bank]):
        assert rom[base + entry:base + entry + 2] == addr.to_bytes(2, 'little')
        blob = b''.join(bytes(entry) for entry in metasprite(pose)) + b'\x80'
        assert set(rom[base + new:base + new + len(blob)]) == {0xFF}
        blobs.append((new, blob))
        table[entry] = new
    return blobs, table
