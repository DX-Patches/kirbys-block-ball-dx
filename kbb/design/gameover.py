"""Game Over ($27): Kirby on his box in his own colors, and the cursor's star in yellow.

The original draws his body in the paper's white, so his cells get bank-1 copies whose indexes pick from four
palettes. When the cursor moves to END he turns his head to it: those tiles get copies in the same cells' palettes.
"""

from gbtile import bg_addr, bg_tile, decode, encode, flood
from sources import snapshot

KIRBY_CELLS = [(r, c) for r in range(8, 13) for c in range(1, 6)]
BOX = (8, 64, 48, 104)              # x0, y0, x1, y1 of Kirby's cells
GAP = ((26, 102), (27, 102), (28, 102))   # the paper between his feet, closed in by the box

COLORS = {
    'paper': 0xF4FBFF,
    'body': 0xFFB8DC,
    'shade': 0xF078B4,
    'red': 0xD82858,
    'eye': 0x30489C,
    'outline': 0x101C48,
}
MOUTH_TOP = 84                      # the dark gray above it is his eyes'
# Kirby's palettes, by the BG palette each goes to (BG0 is the scene's blue); slot order = color index.
PALETTES = [
    ('paper', 'body', 'shade', 'outline'),
    ('body', 'shade', 'red', 'outline'),
    ('paper', 'shade', 'red', 'outline'),
    ('body', 'shade', 'eye', 'outline'),
]
PALETTE_BG = (1, 2, 3, 5)
# Sprite palette for the few pixels a cell's palette can't hold.
OVERLAY = ('paper', 'eye', 'body')

# The cursor's star ($C0..$CF, four 2x2 spin frames) sits at CONTINUE or END: both spots take BG4, with its body at
# index 2. Tiles $44 and $E9 are the sign's cells there.
STAR_CELLS = [(r, c) for r in range(8, 12) for c in (6, 7)]
STAR_FRAMES = range(0xC0, 0xD0, 4)
STAR_BG = 4


def load(pose='continue'):
    snap = snapshot('game_over')
    vram = bytes.fromhex(snap['vram_8000'])
    return (snap['map'] if pose == 'continue' else snap['end_poses'][0]), vram


def classes(pose='continue'):
    """{(x, y): class} over Kirby's cells; white is paper where it joins the screen's paper."""
    m, vram = load(pose)
    x0, y0, x1, y1 = BOX
    img = {}
    for r, c in KIRBY_CELLS:
        g = decode(bg_tile(vram, m[r][c]))
        for y in range(8):
            for x in range(8):
                img[(c * 8 + x, r * 8 + y)] = g[y][x]

    paper = flood({p for p in img if img[p] == 0 and (p[0] in (x0, x1 - 1) or p[1] in (y0, y1 - 1))},
                  lambda p: img.get(p) == 0)
    paper.update(GAP)
    out = {}
    for p, v in img.items():
        if v == 0:
            out[p] = 'paper' if p in paper else 'body'
        else:
            out[p] = ('shade', 'eye' if p[1] < MOUTH_TOP else 'red', 'outline')[v - 1]

    return out


def design():
    """-> (attrs {(r, c): attr}, bank-1 tiles {vaddr: bytes}, overlays [((r, c), sprite tile)],
    misfits). An overlay sprite draws the pixels its cell's palette can't, with OVERLAY."""
    m, _ = load()
    cls = classes()
    attrs, bank1, overlays, misfits = {}, {}, [], []
    for r, c in KIRBY_CELLS:
        t = m[r][c]
        if t == 0:
            continue
        cell = [[cls[(c * 8 + x, r * 8 + y)] for x in range(8)] for y in range(8)]
        used = {v for row in cell for v in row}
        fits = [i for i, p in enumerate(PALETTES) if used <= set(p)]
        if not fits:
            left = {i: [(x, y) for y in range(8) for x in range(8) if cell[y][x] not in p]
                    for i, p in enumerate(PALETTES)}
            best = min(left, key=lambda i: len(left[i]))
            if not all(cell[y][x] in OVERLAY for x, y in left[best]):
                misfits.append(((r, c), sorted(used)))
                continue
            g = [[0] * 8 for _ in range(8)]
            for x, y in left[best]:
                g[y][x] = OVERLAY.index(cell[y][x]) + 1
                cell[y][x] = PALETTES[best][-1]
            overlays.append(((r, c), encode(g)))
            fits = [best]

        p = PALETTES[fits[0]]
        raw = encode([[p.index(v) for v in row] for row in cell])
        if bank1.get(bg_addr(t), raw) != raw:
            misfits.append(((r, c), 'tile %02X shared' % t))
        bank1[bg_addr(t)] = raw
        attrs[(r, c)] = PALETTE_BG[fits[0]] | 0x08

    star_attrs, star_tiles = star_design()
    assert not star_attrs.keys() & attrs.keys() and not star_tiles.keys() & bank1.keys()
    attrs.update(star_attrs)
    bank1.update(star_tiles)
    return attrs, bank1, overlays, misfits


def star_design():
    """-> (attrs {(r, c): attr}, bank-1 tiles {vaddr: bytes}) for the star's two spots. Only the white its center
    reaches is its body: the sign's white edge line stays at 0."""
    _, vram = load()
    tiles = {bg_addr(t): bg_tile(vram, t) for t in (0x44, 0xE9)}
    for base in STAR_FRAMES:
        g = [[0] * 16 for _ in range(16)]
        for k in range(4):
            t = decode(bg_tile(vram, base + k))
            for y in range(8):
                for x in range(8):
                    g[(k // 2) * 8 + y][(k % 2) * 8 + x] = t[y][x]

        assert g[8][8] == 0, base
        body = flood({(8, 8)}, lambda p: 0 <= p[0] < 16 and 0 <= p[1] < 16 and not g[p[0]][p[1]])
        for k in range(4):
            cell = [[2 if (y + (k // 2) * 8, x + (k % 2) * 8) in body else g[y + (k // 2) * 8][x + (k % 2) * 8]
                     for x in range(8)] for y in range(8)]
            tiles[bg_addr(base + k)] = encode(cell)

    return {rc: STAR_BG | 0x08 for rc in STAR_CELLS}, tiles


def design_end(attrs):
    """The END pose in the CONTINUE pose's cell palettes -> (bank-1 tiles, overlays, misfits)."""
    m, _ = load('end')
    m0, _ = load()
    cls = classes('end')
    bank1, overlays, misfits = {}, [], []
    for r, c in KIRBY_CELLS:
        t = m[r][c]
        if t == m0[r][c]:
            continue
        p = PALETTES[PALETTE_BG.index(attrs[(r, c)] & 7)]
        cell = [[cls[(c * 8 + x, r * 8 + y)] for x in range(8)] for y in range(8)]
        left = [(x, y) for y in range(8) for x in range(8) if cell[y][x] not in p]
        if not all(cell[y][x] in OVERLAY for x, y in left):
            misfits.append(((r, c), 'END tile %02X' % t))
            continue
        if left:
            g = [[0] * 8 for _ in range(8)]
            for x, y in left:
                g[y][x] = OVERLAY.index(cell[y][x]) + 1
                cell[y][x] = p[-1]
            overlays.append(((r, c), encode(g)))

        bank1[bg_addr(t)] = encode([[p.index(v) for v in row] for row in cell])

    return bank1, overlays, misfits


def bg_palettes(scene, star):
    """BG0 the scene, BG4 the scene with the star's yellow at index 2, the others Kirby's."""
    pals = {0: scene, STAR_BG: (scene[0], scene[1], star, scene[3])}
    pals.update((n, tuple(COLORS[c] for c in p)) for n, p in zip(PALETTE_BG, PALETTES))
    return [pals[n] for n in range(len(pals))]


if __name__ == '__main__':
    a, b, ov, mis = design()
    print(len(a), 'cells,', len(b), 'bank-1 tiles, overlays', [o[0] for o in ov], 'misfits:', mis)
