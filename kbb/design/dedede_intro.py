"""King Dedede on stage 11's intro screen ($0B), in the boss fight's colors (dedede.py).

The intro has tiles of its own for him, so its poses are named by hand here too; mirrors and poses that only reuse
tiles need no names. The re-indexed tiles go to VRAM bank 1 at the same numbers (b1_tiles).

The front poses' belly tiles (D9, DA) hold four colors and the lines, and the feet's (C8, C9) too: each takes one
pair, and a second sprite at the same place draws the color that's left (OVERLAY). Those three poses get longer, so
they move to the free end of their bank. No line of the intro gets more than ten sprites that way.
"""
import functools

import dedede
import gbtile
import sources

BANK = 0x09
POSES = (0x5A42, 0x5A83, 0x5AC4, 0x5B05, 0x5B73, 0x5B3A, 0x5BA8, 0x5BE1, 0x5C1A, 0x5C53, 0x5C8C, 0x5CB9)

# parts() numbers -> E, F or Y, as in dedede.py. Poses that share a tile share its names.
PARTS = {
    # arms up
    0x5A42: {'E': (12, 13, 17, 18), 'F': (15, 21, 22, 23, 24, 26, 27), 'Y': (7, 10, 20, 25, 35, 36)},
    0x5A83: {'E': (11, 12, 16, 17), 'F': (15, 20, 21, 23, 24), 'Y': (5, 18, 19, 35, 36)},
    # walking
    0x5B3A: {'E': (3, 4), 'F': (7,), 'Y': (6, 13, 17, 20, 22)},
    0x5B05: {'E': (4, 6, 7), 'F': (5,), 'Y': (10, 11, 13, 20, 21)},
    # the hat's pom flying
    0x5BE1: {'E': (3, 7), 'F': (6,), 'Y': (9, 12, 14)},
    # surprised, the beak open
    0x5C1A: {'E': (3, 8), 'Y': (4, 10)},
    # lying down
    0x5C8C: {'Y': (12, 13, 14, 15)},
}

WHITE, RED, BLUE, YELLOW, LINE = dedede.WHITE, dedede.RED, dedede.BLUE, dedede.YELLOW, dedede.NAVY
COLOR = dedede.COLOR
WEIGHT = dedede.WEIGHT
PAIRS = {(WHITE, RED): 7, (YELLOW, RED): 6, (WHITE, BLUE): 4, (WHITE, YELLOW): 5}
MARK = 0x08                                                # the bank-1 bit (objects.MARK)

# The tiles with an overlay sprite: their pair, and tile -> (the overlay's tile in bank 1, its OBJ palette, its
# color).
FORCE = {0xD9: 7, 0xDA: 7, 0xC8: 5, 0xC9: 5}
OVERLAY = {0xD9: (0xCB, 6, YELLOW), 0xDA: (0xCC, 6, YELLOW), 0xC8: (0xCD, 7, RED), 0xC9: (0xDC, 7, RED)}
FRONT = (0x5A42, 0x5A83, 0x5AC4)                           # the poses with D9 or DA
TABLE = 0x4329                                             # bank $09: dw the 12 POSES, FRONT first
POSE_ADDR = 0x7F00                                         # bank $09: free to $7FFF (0xFF in the original)


def vram():
    return bytes.fromhex(sources.snapshot('intro-s11')['vram_8000'])


def labels(vr):
    out = {}
    for a in POSES:
        g, who = dedede.grid(a, vr, BANK)
        lab = dedede.parts(g)
        name = {i: part for part, ids in PARTS.get(a, {}).items() for i in ids}
        for p, v in g.items():
            if v == 3 or lab[p] not in name:
                continue
            k, l = who[p], name[lab[p]]
            assert out.get(k, l) == l, ('two names for one pixel', hex(a), p, k, out.get(k), l)
            out[k] = l
    return out


def tiles_used():
    return sorted({t for a in POSES for _, _, t, _ in dedede.entries(a, BANK)})


def solve(vr=None):
    """-> {tile: (OBJ number, 8x8 raw pixels for that palette, 8x8 colors wanted)}."""
    return _solve(vr or vram())


@functools.lru_cache(maxsize=None)
def _solve(vr):
    names = labels(vr)
    out = {}
    for t in tiles_used():
        px = gbtile.decode(gbtile.obj_tile(vr, t))
        want = [[None if not v else LINE if v == 3 else COLOR[names.get((t, r, c), 'C')][v]
                 for c, v in enumerate(row)] for r, row in enumerate(px)]

        def cost(pair):
            pal = pair + (LINE,)
            return sum(min(dedede._dist(w, q) for q in pal) * WEIGHT.get(names.get((t, r, c), 'C'), 1)
                       for r, row in enumerate(want) for c, w in enumerate(row) if w is not None)

        pair = next((p for p in PAIRS if PAIRS[p] == FORCE.get(t)), None) or min(sorted(PAIRS), key=cost)
        pal = pair + (LINE,)
        shown = [[None if w is None else min(pal, key=lambda q: dedede._dist(w, q)) for w in row] for row in want]
        raw = [[0 if s is None else pal.index(s) + 1 if s != LINE else 3 for s in row] for row in shown]
        if t in OVERLAY:
            lift = OVERLAY[t][2]
            for r in range(8):
                for c in range(8):
                    if want[r][c] == lift:
                        raw[r][c] = 0

        out[t] = (PAIRS[pair], raw, want)

    return out


def overlay_tiles(vr=None):
    """{base tile: (overlay tile number, OBJ palette, 8x8 raw pixels)}"""
    vr = vr or vram()
    out = {}
    for t, (ov, obj, color) in OVERLAY.items():
        pair = next(p for p, n in PAIRS.items() if n == obj)
        want = solve(vr)[t][2]
        out[t] = (ov, obj, [[pair.index(color) + 1 if w == color else 0 for w in row] for row in want])
    return out


def poses(rom):
    """{pose address: metasprite bytes} for FRONT: the game's entries with their tags, and before them the overlay
    sprites, with the same places, flips and priority."""
    tags = tile_tags()
    ovs = overlay_tiles()
    out = {}
    for a in FRONT:
        o = BANK * 0x4000 + a - 0x4000
        ents = []
        while rom[o] != 0x80:
            ents.append(bytes(rom[o:o + 4]))
            o += 4
        assert all(e[3] & 0x0F == 0 for e in ents)
        front = [bytes((y, x, ovs[t][0], at | ovs[t][1] | MARK)) for y, x, t, at in ents if t in ovs]
        out[a] = b''.join(front + [bytes((y, x, t, at | tags[t])) for y, x, t, at in ents]) + b'\x80'
    return out


def b1_tiles():
    """[(VRAM address, 16 bytes)]: the tiles whose colors need other numbers than the game's own,
    for VRAM bank 1 at the same tile numbers."""
    vr = vram()
    out = []
    for t, (_, raw, _) in sorted(solve(vr).items()):
        data = gbtile.encode(raw)
        if data != gbtile.obj_tile(vr, t):
            out.append((0x8000 + t * 16, data))
    out += [(0x8000 + ov * 16, gbtile.encode(raw)) for ov, _, raw in overlay_tiles(vr).values()]
    assert len({a for a, _ in out}) == len(out)
    return sorted(out)


def tile_tags():
    """{tile: attribute low bits} for objects.TILE_TAGS: the OBJ palette, and the bank-1 bit where
    the tile is drawn from its copy there (b1_tiles)."""
    copied = {a for a, _ in b1_tiles()}
    return {t: v[0] | (MARK if 0x8000 + t * 16 in copied else 0) for t, v in solve().items()}
