"""Play: the score bar's icons, the Kirby portrait and the blocks, colored inside the original tiles."""

from gbtile import beside, bg_addr, bg_tile, decode, encode, flood, obj_tile
from sources import snapshot

STAGES = range(1, 12)
PLAYFIELD_ROUNDS = (0x1B, 0x25)     # screen ids of the stages' rounds


def load(stage):
    return snapshot('gameplay-s%02d' % stage)


def _enclosed(g, w, h):
    """0-pixels not 4-connected to the grid's border through 0-pixels."""
    white = {(x, y) for y in range(h) for x in range(w) if g[y][x] == 0}
    return white - flood({(x, y) for x, y in white if x in (0, w - 1) or y in (0, h - 1)}, white.__contains__)


def hud_tiles():
    """Bank-1 copies of the score bar's Kirby portrait ($80..$83), life icon ($6D) and star icon ($6C).

    Inside the drawn outline white becomes color 1. The portrait keeps its two edge shades apart: light edge pixels
    outside the face take 1, dark ones and the light ones inside it 2.
    """
    vram = bytes.fromhex(load(1)['rounds'][1]['tiles'])
    out = []
    grid = [[0] * 16 for _ in range(16)]
    for k, t in enumerate((0x80, 0x81, 0x82, 0x83)):
        g = decode(obj_tile(vram, t))
        for y in range(8):
            for x in range(8):
                grid[(k // 2) * 8 + y][(k % 2) * 8 + x] = g[y][x]

    inner = [row[1:15] for row in grid[1:15]]
    face = {(x + 1, y + 1) for x, y in _enclosed(inner, 14, 14)}
    inside = flood(face, lambda p: grid[p[1]][p[0]] in (0, 1))
    new = [row[:] for row in grid]
    for y in range(16):
        for x in range(16):
            v = grid[y][x]
            if (x, y) in face:
                new[y][x] = 1
            elif v == 1:
                new[y][x] = 2 if (x, y) in inside else 1

    for k, t in enumerate((0x80, 0x81, 0x82, 0x83)):
        sub = [new[(k // 2) * 8 + y][(k % 2) * 8:(k % 2) * 8 + 8] for y in range(8)]
        out.append((0x8800 + (t - 0x80) * 16, encode(sub)))
    for t in (0x6C, 0x6D):
        g = decode(bg_tile(vram, t))
        for x, y in _enclosed(g, 8, 8):
            g[y][x] = 1
        out.append((bg_addr(t), encode(g)))

    return out


def _canvas(snap):
    vram = bytes.fromhex(snap['tiles'])
    cache = {}
    img = [[0] * 256 for _ in range(144)]
    for r in range(18):
        for c in range(32):
            t = snap['map'][r][c]
            if t not in cache:
                cache[t] = decode(bg_tile(vram, t))
            for y in range(8):
                img[r * 8 + y][c * 8:c * 8 + 8] = cache[t][y]
    return img


def round_snaps(stage):
    return [s for s in load(stage)['rounds'] if PLAYFIELD_ROUNDS[0] <= s['screen'] <= PLAYFIELD_ROUNDS[1]]


def enclosed_white(stage):
    """{tile id: (enclosed 0-pixels, open 0-pixels)} over the stage's captured rounds: the white that the playfield's
    can't reach is a block's face, or a hole in another drawing."""
    out = {}
    for snap in round_snaps(stage):
        img = _canvas(snap)
        reach = flood({(c * 8, r * 8) for r in range(1, 17) for c in range(32) if snap['map'][r][c] == 0},
                      lambda p: 0 <= p[0] < 256 and 0 <= p[1] < 144 and img[p[1]][p[0]] == 0)

        for r in range(18):
            for c in range(32):
                t = snap['map'][r][c]
                enc, opn = out.setdefault(t, (set(), set()))
                for y in range(8):
                    for x in range(8):
                        if img[r * 8 + y][c * 8 + x] == 0:
                            (opn if (c * 8 + x, r * 8 + y) in reach else enc).add((x, y))

    return out


WALLS = range(0x40, 0x60)
HUD = range(0x60, 0x80)
PORTRAIT = range(0x80, 0x84)


def block_faces():
    """({vaddr: bytes}, ids): bank-1 copies of the blocks whose faces are drawn in white, with the enclosed white at
    color 1, so the playfield's white around them stays color 0.

    Left out: a tile that differs between stages, one whose white is enclosed in one place and open in another, and
    one that has color 1 already.
    """
    data, faces = {}, {}
    for st in STAGES:
        vram = bytes.fromhex(round_snaps(st)[0]['tiles'])
        for t, (enc, opn) in enclosed_white(st).items():
            if t in WALLS or t in HUD or t in PORTRAIT or not enc:
                continue
            raw = bg_tile(vram, t)
            data.setdefault(t, set()).add(raw)
            faces.setdefault(t, [set(), set()])
            faces[t][0] |= enc
            faces[t][1] |= opn

    out, ids = {}, []
    for t in sorted(faces):
        enc, opn = faces[t]
        raws = data[t]
        g = decode(next(iter(raws)))
        if len(raws) > 1 or enc & opn or any(1 in row for row in g):
            continue
        for x, y in enc:
            g[y][x] = 1
        out[bg_addr(t)] = encode(g)
        ids.append(t)

    return out, ids


def gray_twins():
    """{gray block tile: (its white-faced twin, raw)} for blocks drawn exactly like a white-faced
    block after its face moved to color 1 (the original's gray blocks), the same in every stage."""
    out, ids = block_faces()
    faces = {tuple(map(tuple, decode(out[bg_addr(t)]))): t for t in ids}
    twins, raws = {}, {}
    for st in STAGES:
        for snap in round_snaps(st):
            vram = bytes.fromhex(snap['tiles'])
            for t in {t for row in snap['map'] for t in row}:
                if t in ids or t in WALLS or t in HUD or t in PORTRAIT:
                    continue
                raw = bg_tile(vram, t)
                w = faces.get(tuple(map(tuple, decode(raw))))
                if w is not None:
                    twins[t] = w
                    raws.setdefault(t, set()).add(raw)

    return {t: (w, next(iter(raws[t]))) for t, w in twins.items() if len(raws[t]) == 1}


def gray_tiles(twins):
    """Bank-1 copies of the gray blocks with colors 1 and 2 swapped: a darker face with a light rim keeps them apart
    from their white-faced twins."""
    return {bg_addr(t): encode([[{1: 2, 2: 1}.get(v, v) for v in row] for row in decode(raw)])
            for t, (_, raw) in twins.items()}


WARP_KIRBY_SEED = (19, 3)      # inside Kirby's head, from the pose's top-left corner


def warp_tiles():
    """{vaddr: bytes}: the bank-1 tiles for Kirby riding the Warp Star ($40..$48, 3x3 sprites), where one tile shows
    both.

    They share color 1, split by the outline. Such a tile is drawn by two sprites: a copy with his pixels, and one at
    tile | $80 with the star's; each outline pixel goes with the figure it borders. Without room for the second
    sprite, tile + $A0 has both figures in one palette (WARP_FALLBACK_ATTR), each figure's edge in its body color.
    """
    vram = bytes.fromhex(load(1)['rounds'][1]['tiles'])
    canvas, owner = {}, {}
    for i in range(9):
        t = 0x40 + i
        for y, row in enumerate(decode(obj_tile(vram, t))):
            for x, v in enumerate(row):
                if v:
                    p = (i % 3 * 8 + x, i // 3 * 8 + y)
                    canvas[p] = v
                    owner[p] = (t, x, y)

    kirby = flood({WARP_KIRBY_SEED}, lambda p: canvas.get(p) in (1, 2))

    def who(p):
        if canvas[p] != 3:
            return 'kirby' if p in kirby else 'star'
        near = {who(n) for n in beside(p) if canvas.get(n) in (1, 2)}
        return 'star' if near == {'star'} else 'kirby'

    tiles = {}
    for p, v in canvas.items():
        t, sx, sy = owner[p]
        tiles.setdefault(t, {})[(sx, sy)] = (v, who(p), v != 3)
    out = {}
    for t, px in tiles.items():
        if len({w for _, w, body in px.values() if body}) < 2:
            continue
        base = [[0] * 8 for _ in range(8)]
        extra = [[0] * 8 for _ in range(8)]
        for (sx, sy), (v, w, _) in px.items():
            (base if w == 'kirby' else extra)[sy][sx] = v
        out[0x8000 + t * 16] = encode(base)
        out[0x8000 + (t | 0x80) * 16] = encode(extra)
        both = decode(obj_tile(vram, t))
        for (sx, sy), (v, w, body) in px.items():
            if body:
                both[sy][sx] = 1 if w == 'kirby' else 2
        out[0x8000 + (t + 0xA0) * 16] = encode(both)

    return out


def arena_sprites():
    """The sprite tiles that any stage's boss arena loads over the rounds'."""
    out = set()
    for st in STAGES:
        snap = snapshot('arena-s%02d' % st)
        arena, rounds = bytes.fromhex(snap['vram_8000']), bytes.fromhex(snap['round_vram'])
        out |= {t for t in range(256) if obj_tile(arena, t) != obj_tile(rounds, t)}
    return out
