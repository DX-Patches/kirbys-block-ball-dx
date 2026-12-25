"""King Dedede in stage 11's boss arena: blue face, yellow beak, mittens and feet, red coat and hat with white fur
trim, navy lines, white eyes.

The game draws the eyes, the face, the beak, the mittens, the feet and the trim in one light shade, so PARTS names
each pose's parts by hand: the runs of light pixels between the dark lines, numbered by parts(). BOXES mends the few
places where one run holds two parts.

A sprite tile shows three colors and every tile needs the navy, so each takes the pair of the others that serves it
best (solve()), re-indexed; the engine copies those over the arena's own (ArenaStage). Where a tile would need three,
the weaker part takes the nearest color of the pair, but never the eyes.
"""
import functools

import gbtile
import sources

BANK = 0x1D

# Dedede's poses in the arena, and the bomb, the missiles and his shadow, which are drawn from its tiles but keep the
# boss palette.
POSES = (0x5CD1, 0x5D1A, 0x5D5B, 0x5DA0, 0x5DE5, 0x5E06, 0x5E3F, 0x5E78, 0x5EC1, 0x5F06, 0x5F4B, 0x5F94,
         0x5FDD, 0x601A, 0x605B, 0x6094, 0x60D1, 0x610E, 0x6153, 0x619C, 0x61E1, 0x6232, 0x627B, 0x62D4,
         0x631D, 0x635E, 0x6397, 0x63D4, 0x640D, 0x6446, 0x647F, 0x64D9)
OTHERS = (0x4BBC, 0x4BD6, 0x4BDF, 0x4BE8, 0x64C8)

# parts() numbers -> E (the whites of his eyes), F (face) or Y (beak, mittens, feet). Poses that share a tile share
# its names (6094's face is 5E06's turned around).
PARTS = {
    0x5D1A: {'E': (7, 8, 11, 12), 'F': (9, 14, 16), 'Y': (15, 17, 18, 19, 23, 24, 34, 36)},
    0x5CD1: {'E': (9, 10, 15, 16), 'F': (11, 18, 20), 'Y': (7, 8, 19, 21, 22, 23, 40, 43)},
    0x647F: {'Y': (40, 43)},
    0x5DE5: {'Y': (4, 6)},
    0x5E06: {'E': (3, 5, 8), 'F': (7, 9), 'Y': (13, 14, 23)},
    0x5E3F: {'E': (4, 5, 8), 'F': (3, 7), 'Y': (9, 11, 15, 16, 20)},
    0x5E78: {'Y': (3, 4, 5, 8, 9, 10)},
    0x5F06: {'E': (13, 14), 'F': (16, 19, 21), 'Y': (20, 22, 23, 24)},
    0x5F94: {'E': (9, 10, 11, 12), 'F': (16, 17), 'Y': (13, 18, 19, 20, 33, 36)},
    0x5FDD: {'E': (25, 26), 'F': (18, 19, 20, 21, 22, 23, 24, 27, 28, 31, 32), 'Y': (33, 34, 35, 36, 37, 47, 48)},
    0x601A: {'E': (17, 18, 23, 24), 'F': (13, 14, 16, 19, 21, 27), 'Y': (15, 20, 29)},
    0x605B: {'E': (6, 7, 9), 'Y': (13,)},
    0x6094: {'E': (5, 6, 11)},
    0x60D1: {'Y': (13,)},
    0x64D9: {'Y': (4, 5, 16, 18)},
    0x631D: {'Y': (13, 16)},
}
# (pose, run, part, (y0, y1, x0, x1)): the beak in 5E06, one run with the face below his cheek, and the hat's band in
# 5E78, one run with the beak's rim.
BOXES = ((0x5E06, 9, 'Y', (-7, -1, 8, 20)), (0x5E78, 3, 'C', (-19, -10, -15, 14)))

WHITE, RED, NAVY = 0xFFF4E4, 0xE03040, 0x1C2868          # the arena's boss palette (palettes.BOSS_OBJ[11])
BLUE, YELLOW = 0x5888E8, 0xF8D038
COLOR = {'C': {1: WHITE, 2: RED}, 'E': {1: WHITE, 2: WHITE}, 'F': {1: BLUE, 2: BLUE},
         'Y': {1: YELLOW, 2: YELLOW}}
WEIGHT = {'E': 100, 'F': 2, 'Y': 4}
# The pairs (with navy) and their OBJ numbers in the arena's palette set (palettes.arena11_theme).
PAIRS = {(WHITE, RED): 6, (YELLOW, RED): 3, (WHITE, YELLOW): 4, (BLUE, YELLOW): 5, (WHITE, BLUE): 7}
EYE_PAIR = (WHITE, BLUE)   # only for the tiles that hold the whites of his eyes

rom = functools.lru_cache(maxsize=None)(sources.original)


def entries(addr, bank=BANK):
    o = bank * 0x4000 + addr - 0x4000
    out = []
    r = rom()
    while r[o] != 0x80:
        y, x, t, at = r[o:o + 4]
        out.append((y - 256 if y > 127 else y, x - 256 if x > 127 else x, t, at))
        o += 4
    return out


def arena_vram():
    return bytes.fromhex(sources.snapshot('arena-s11')['vram_8000'])


def grid(addr, vr, bank=BANK):
    """{(y, x): shade}, {(y, x): (tile, row, col)} of one pose as drawn."""
    g, who = {}, {}
    for y, x, t, at in entries(addr, bank):
        px = gbtile.decode(gbtile.obj_tile(vr, t))
        for r in range(8):
            for c in range(8):
                rr, cc = 7 - r if at & 0x40 else r, 7 - c if at & 0x20 else c
                if px[rr][cc]:
                    g[(y + r, x + c)] = px[rr][cc]
                    who[(y + r, x + c)] = (t, rr, cc)
    return g, who


def parts(g):
    """{(y, x): number}: the runs of light and middle shade between the dark lines, in the order of their first pixel
    (top to bottom, then left to right)."""
    lab, n = {}, 0
    for p, v in sorted(g.items()):
        if v == 3 or p in lab:
            continue
        lab.update(dict.fromkeys(gbtile.flood({p}, lambda q: g.get(q, 3) != 3), n))
        n += 1

    return lab


def labels(vr):
    """{(tile, row, col): 'E', 'F', 'Y' or 'C'} for every pixel a pose names."""
    out = {}
    for a in POSES:
        g, who = grid(a, vr)
        lab = parts(g)
        spec = PARTS.get(a, {})
        name = {}
        for part, ids in spec.items():
            for i in ids:
                name[i] = part
        boxes = [(run, part, b) for p, run, part, b in BOXES if p == a]
        for p, v in g.items():
            if v == 3:
                continue
            l = name.get(lab[p])
            for run, part, (y0, y1, x0, x1) in boxes:
                if y0 <= p[0] <= y1 and x0 <= p[1] <= x1 and run in (None, lab[p]):
                    l = part
            if l is None:
                continue
            k = who[p]
            assert out.get(k, l) == l, ('two names for one pixel', hex(a), p, k)
            out[k] = l

    return out


def tiles_used():
    return sorted({t for a in POSES for _, _, t, _ in entries(a)})


def _rgb(c):
    return (c >> 16) & 255, (c >> 8) & 255, c & 255


def _dist(a, b):
    return sum((p - q) ** 2 for p, q in zip(_rgb(a), _rgb(b)))


def solve(vr=None):
    """-> {tile: (OBJ number, 8x8 raw pixels for that palette)}."""
    return _solve(vr or arena_vram())


@functools.lru_cache(maxsize=None)
def _solve(vr):
    names = labels(vr)
    out = {}
    for t in tiles_used():
        px = gbtile.decode(gbtile.obj_tile(vr, t))
        want = [[None if not v else NAVY if v == 3 else COLOR[names.get((t, r, c), 'C')][v]
                 for c, v in enumerate(row)] for r, row in enumerate(px)]

        def cost(pair):
            pal = pair + (NAVY,)
            return sum(min(_dist(w, q) for q in pal) * WEIGHT.get(names.get((t, r, c), 'C'), 1)
                       for r, row in enumerate(want) for c, w in enumerate(row) if w is not None)

        eyes = any(names.get((t, r, c)) == 'E' for r in range(8) for c in range(8))
        pair = min((p for p in PAIRS if eyes or p != EYE_PAIR), key=cost)
        pal = pair + (NAVY,)
        shown = [[None if w is None else min(pal, key=lambda q: _dist(w, q)) for w in row] for row in want]
        raw = [[0 if s is None else pal.index(s) + 1 if s != NAVY else 3 for s in row] for row in shown]
        assert all(shown[r][c] == WHITE for r in range(8) for c in range(8) if names.get((t, r, c)) == 'E')
        out[t] = (PAIRS[pair], raw)

    return out


def tile_tags():
    """{tile: OBJ number} for objects.TILE_TAGS."""
    return {t: obj for t, (obj, _) in solve().items()}


# The runs of tiles that hold every one whose pixels change; the tiles between them are the arena's own.
BLOCKS = ((0x60, 32), (0x90, 101))


def arena_blocks():
    vr = bytearray(arena_vram())
    for t, (_, raw) in solve(bytes(vr)).items():
        vr[t * 16:t * 16 + 16] = gbtile.encode(raw)
    return [bytes(vr[t * 16:(t + n) * 16]) for t, n in BLOCKS]
