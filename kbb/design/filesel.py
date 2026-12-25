"""SELECT FILE ($28): the light pixels in column 15, where FILE 3's card meets the CLEAR SCORE sign, as sprites, and
the Kirby on a used file's card.
"""

from gbtile import bg_addr, drawn_sprites, encode, flood
from sources import snapshot

COLUMN = 15
ROWS = range(4, 10)
COLUMN_TILES = (0x70, 0x75, 0x7A, 0xF0, 0xF5, 0xFA)     # by row
SIGN_X = 124
TAN, LIGHT_BLUE = 0xF0C068, 0x70C8F8
OVERLAY = (TAN, LIGHT_BLUE)      # raw 1, raw 2


def column_cells():
    """-> [(vaddr, 8x8 cell)] of the column's tiles, by row."""
    img = snapshot('file_select_idx')['img']
    x0 = COLUMN * 8
    return [(bg_addr(t), [row[x0:x0 + 8] for row in img[r * 8:r * 8 + 8]]) for r, t in zip(ROWS, COLUMN_TILES)]


def overlays():
    """-> [((row, col), sprite tile)]: the light pixels of the column's cells."""
    img = snapshot('file_select_idx')['img']
    out = []
    for r in ROWS:
        g = [[0] * 8 for _ in range(8)]
        for y in range(8):
            for x in range(8):
                px = COLUMN * 8 + x
                if img[r * 8 + y][px] == 1:
                    g[y][x] = 1 if px >= SIGN_X else 2
        if any(any(row) for row in g):
            out.append(((r, COLUMN), encode(g)))
    return out


# The Kirby on a used file's card is a white drawing: his cells use bank-1 copies with his body on color 1 and his
# shade on 2 (1 outside his outline). A new file has tile 0 there, so bank 1 gets a blank one too.
KIRBY_CELL = (4, 2)                     # FILE 1's first, of 2x3; the other cards are 5 and 10 columns on
KIRBY_TILES = ((0x0D, 0x0E), (0x1D, 0x1E))

# Once a file has seen the ending he wears a crown and holds a wand with a star, whose tops share cells with "FILE 1":
# two sprites, from the last tile numbers, draw them whole (engine.asm FileCrowns).
KING = {
    0xA3: ('..333331', '.3113233', '31121111', '31111131', '32111131', '31111131', '31111111', '32111133'),
    0xA4: ('....333.', '3.....13', '133..31.', '3113333.', '31111333', '31111133', '11111123', '31111113'),
    0xA5: ('...13', '..13', '1.13', '31.3', '1333', '.3', '.3', '13'),
    0xA6: ('.3111132', '.3211113', '.3211111', '..321111', '.3332111', '32223322', '32222233', '.33333..'),
    0xA7: ('31111113', '11112133', '11133333', '11322233', '13222233', '23222233', '332223..', '..333...'),
    0xA8: ('13', '.3', '.3', '13', '13', '.3', '3'),
}
KING_TILE = 0xA3                        # in his first cell
CROWN_AT = (29, 22)                     # y, x on FILE 1's card
CROWN = {
    0xFE: ('33...33.', '323.313.', '32131133', '32111133', '33311111', '...33113', '.....333'),
    0xFF: ('...3....', '..313...', '3321233.', '33111123', '.231123.', '3212123.', '3313213.', '333.333.'),
}
CROWN_STAR_X = 7                        # the star's sprite is this much to the right of the crown's


def kirby_cells():
    r, c = KIRBY_CELL
    return [(r + i, c + j + card) for card in (0, 5, 10) for i in range(2) for j in range(3)]


def kirby_tiles():
    """-> [(vaddr, 16 bytes)]: the walking Kirby's from FILE 1's card in the recording, the king's and the crown."""
    img = snapshot('file_select_idx')['img']
    y0, x0 = KIRBY_CELL[0] * 8, KIRBY_CELL[1] * 8
    g = [img[y0 + y][x0:x0 + 16] for y in range(16)]
    light = {(y, x) for y in range(16) for x in range(16) if g[y][x] <= 1}
    outside = flood({(y, x) for y, x in light if y in (0, 15) or x in (0, 15)}, light.__contains__)
    new = [[v if (y, x) in outside else (1, 2, 2, 3)[v] for x, v in enumerate(row)] for y, row in enumerate(g)]
    return [(0x9000, bytes(16))] + [
        (0x9000 + KIRBY_TILES[i][j] * 16, encode([row[j * 8:j * 8 + 8] for row in new[i * 8:i * 8 + 8]]))
        for i in range(2) for j in range(2)] + drawn_sprites(KING) + drawn_sprites(CROWN)
