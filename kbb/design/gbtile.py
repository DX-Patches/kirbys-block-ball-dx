"""Game Boy 2bpp tiles: 16 bytes to an 8x8 grid of color indices, and back; and the flood fill the designs find
the parts of a drawing with."""


def decode(raw):
    return [[((raw[y * 2] >> (7 - x)) & 1) | (((raw[y * 2 + 1] >> (7 - x)) & 1) << 1)
             for x in range(8)] for y in range(8)]


def encode(g):
    out = bytearray()
    for y in range(8):
        lo = hi = 0
        for x in range(8):
            lo |= (g[y][x] & 1) << (7 - x)
            hi |= ((g[y][x] >> 1) & 1) << (7 - x)
        out += bytes((lo, hi))
    return bytes(out)


def bg_addr(tile):
    """VRAM address of a BG tile while LCDC bit 4 is clear."""
    return 0x8000 + tile * 16 if tile >= 0x80 else 0x9000 + tile * 16


def bg_tile(vram, tile):
    """The 16 bytes of a BG tile in a recording's $8000-$97FF."""
    at = bg_addr(tile) - 0x8000
    return vram[at:at + 16]


def obj_tile(vram, tile):
    return vram[tile * 16:tile * 16 + 16]


def beside(point):
    a, b = point
    return (a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)


def flood(seeds, passes):
    """The seeds, and every point reached from them in steps to the side, up or down over points where
    passes(point) holds."""
    seen = set(seeds)
    todo = list(seen)
    while todo:
        for p in beside(todo.pop()):
            if p not in seen and passes(p):
                seen.add(p)
                todo.append(p)
    return seen


def drawn(rows):
    """A tile drawn as up to 8 rows of color indices, '.' for 0; what's left off at the end is 0."""
    grid = [[int(c) if c != '.' else 0 for c in row.ljust(8, '.')] for row in rows]
    return encode(grid + [[0] * 8] * (8 - len(grid)))


def drawn_sprites(tiles):
    """{tile number: rows} -> [(VRAM address, 16 bytes)]."""
    return [(0x8000 + t * 16, drawn(rows)) for t, rows in tiles.items()]
