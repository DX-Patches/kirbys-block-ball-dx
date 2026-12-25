"""Title screen colors, drawn pixel by pixel inside the original logo.

label() picks each pixel's color from what it belongs to (letter, ribbon, burst, background), and solve() fits each
8x8 cell into one of the window's palettes, with a bank-1 copy where the palette's order differs from the original's.
"""

from collections import deque

from gbtile import beside, bg_addr, bg_tile, decode, encode, flood, obj_tile
from sources import snapshot

W, H = 160, 144

COLORS = {
    'bg':        0xFFEC9C,
    'outline':   0x201030,
    'pink':      0xFF8CCC,
    'pink_dark': 0xD83C8C,
    'blue':      0x2C6CE8,
    'ray':       0xFFF070,
    'shoe':      0xE02848,
    'ribbon':    0xFF9C30,
    'ribbon_sh': 0xC04C18,
    'face':      0xFFFFFF,
}

# The light around Kirby and the drawn Kirby behind his sprite are white in the original too, so they take the
# background; the letters' light edge pixels glow with the rays.
MERGE = {'flash': 'bg', 'kirby': 'bg', 'copy': 'outline', 'blue_aa': 'ray'}

# Window palettes BG1..BG7 (slot order = color index); BG0 stays the intro's sky.
PALETTES = [
    ('bg', 'pink', 'pink_dark', 'outline'),     # KIRBY'S
    ('bg', 'ray', 'blue', 'outline'),           # BLOCK and the O
    ('bg', 'ray', 'shoe', 'outline'),           # Kirby's feet, DX mark, copyright
    ('bg', 'shoe', 'blue', 'outline'),          # feet over the O's lower spikes
    ('face', 'ribbon', 'ribbon_sh', 'outline'), # ribbon inside
    ('bg', 'ribbon', 'ribbon_sh', 'outline'),   # ribbon edge
    ('bg', 'ribbon', 'face', 'outline'),        # ribbon edge with a letter
]
INTRO_BG0 = (0xF4FBFF, 0x80D4FF, 0x2484E8, 0x101C48)


def load():
    snap = snapshot('title_orig')
    return snap['win_map'], bytes.fromhex(snap['vram_8000'])


def load_poses():
    """The O's sprite poses [[x, y, tile, flags]], and $8000-$8FFF."""
    snap = snapshot('title_obj')
    return snap['poses'], bytes.fromhex(snap['vram_8000'])


def index_image(win, vram):
    img = [[0] * W for _ in range(H)]
    for r in range(18):
        for c in range(20):
            g = decode(bg_tile(vram, win[r][c]))
            for y in range(8):
                img[r * 8 + y][c * 8:c * 8 + 8] = g[y]
    return img


# Seeds (x, y) of the enclosed white areas that aren't holes in letters.
FLASH_SEEDS = ((60, 56), (66, 75))      # the light inside the O, left of and below Kirby
KIRBY_SEEDS = ((79, 56), (81, 74))
FACE_SEEDS = ((45, 92), (70, 86), (93, 86), (117, 92))
O_BOX = (56, 48, 96, 82)                # x0, y0, x1, y1: the O and the light around Kirby
FEET_BOX = (72, 67, 92, 78)
SPARK = ((76, 76), (77, 77))            # the burst's light under his left foot, which touches it at a corner
RIBBON_Y = (82, 117)


def _gray_components(img, box):
    """[[(x, y)]]: the runs of light gray in the box, joined at corners too."""
    seen = set()
    comps = []
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            if img[y][x] != 1 or (x, y) in seen:
                continue
            q = deque([(x, y)])
            seen.add((x, y))
            pts = []
            while q:
                cx, cy = q.popleft()
                pts.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        p = (cx + dx, cy + dy)
                        if (box[0] <= p[0] < box[2] and box[1] <= p[1] < box[3]
                                and p not in seen and img[p[1]][p[0]] == 1):
                            seen.add(p)
                            q.append(p)

            comps.append(pts)

    return comps


def _o_gray(img, x, y, feet):
    if (x, y) in feet:
        return 'shoe'
    return 'blue_aa' if any(img[py][px] == 2 for px, py in beside((x, y))) else 'ray'


def label(img):
    def white(p):
        return 0 <= p[0] < W and 0 <= p[1] < H and not img[p[1]][p[0]]

    flash = flood(FLASH_SEEDS, white)
    kirby = flood(KIRBY_SEEDS, white)
    faces = flood(FACE_SEEDS, white)
    feet = {(x, y) for x, y in max(_gray_components(img, O_BOX), key=len)
            if FEET_BOX[0] <= x < FEET_BOX[2] and FEET_BOX[1] <= y < FEET_BOX[3]
            and (y >= 70 or x < 88) and (x, y) not in SPARK}
    out = [[None] * W for _ in range(H)]

    for y in range(H):
        for x in range(W):
            v = img[y][x]
            in_o = O_BOX[0] <= x < O_BOX[2] and O_BOX[1] <= y < O_BOX[3]
            if v == 0:
                if (x, y) in flash and y >= 48:
                    out[y][x] = 'flash'
                elif (x, y) in kirby:
                    out[y][x] = 'kirby'
                elif (x, y) in faces:
                    out[y][x] = 'face'
                else:
                    out[y][x] = 'bg'
            elif y >= 128 or (y >= 100 and x >= 136):
                out[y][x] = 'copy'
            elif RIBBON_Y[0] <= y < RIBBON_Y[1]:
                out[y][x] = ('ribbon', 'ribbon_sh', 'outline')[v - 1]
            elif in_o and v == 1:
                out[y][x] = _o_gray(img, x, y, feet)
            elif y < 48:
                out[y][x] = ('pink', 'pink_dark', 'outline')[v - 1]
            else:
                out[y][x] = ('blue_aa', 'blue', 'outline')[v - 1]

    for x, y in K_TIP:
        out[y][x] = ('pink', 'pink_dark')[img[y][x] - 1]
    return out


# The K of KIRBY'S reaches below y 48, where label() takes everything for BLOCK.
K_TIP = [(47, 48), (48, 48), (48, 49), (49, 48), (49, 49), (50, 48), (50, 49), (51, 48),
         (57, 48), (58, 48), (59, 48)]

# Cell row 6 under the K needs three color sets no palette has. BG4, BG6 and BG7 are first used at
# row 9, so the engine gives them these colors down to row 8 (TitleKSplit): (slot, palette).
K_CELLS = {(6, 5): (4, ('bg', 'pink_dark', 'blue', 'outline')),
           (6, 6): (7, ('bg', 'pink', 'blue', 'outline')),
           (6, 7): (6, ('bg', 'ray', 'pink_dark', 'pink'))}
# Colors the engine copies, in OBJ5-7 (no title sprite uses them): OBJ7 holds the K's, OBJ5 and OBJ6 what the BG
# palettes hold from row 9.
K_OBJ7 = ('ray', 'pink_dark', 'pink', 'blue')
K_OBJ6 = ('ribbon', 'ribbon_sh', 'outline', 'shoe')
K_OBJ5 = ('ribbon', 'face', 'ribbon', 'face')
# BG palette, first color, how many, their first in OBJ7; then where its own come from: OBJ palette, first
K_RUNS = ((6, 1, 3, 0, 6, 0), (4, 1, 1, 1, 6, 3), (7, 1, 2, 2, 5, 0))


def _k_check():
    base = {4: PALETTES[3], 6: PALETTES[5], 7: PALETTES[6]}
    objs = {5: K_OBJ5, 6: K_OBJ6}
    for slot, k in K_CELLS.values():
        slot_run = [r for r in K_RUNS if r[0] == slot][0]
        _, first, n, ksrc, rpal, rsrc = slot_run
        p = list(base[slot])
        for i in range(n):
            assert base[slot][first + i] == objs[rpal][rsrc + i], (slot, i)
            p[first + i] = K_OBJ7[ksrc + i]
        assert tuple(p) == k, (slot, p, k)


def k_split_objs():
    return tuple(tuple(COLORS[n] for n in pal) for pal in (K_OBJ5, K_OBJ6, K_OBJ7))


# Cells with one color more than a palette holds: their few light edge pixels take the color they sit against.
CELL_MERGE = {
    (9, 9): {'ray': 'bg'}, (9, 10): {'ray': 'bg'}, (9, 11): {'ray': 'bg'},
    (10, 8): {'ray': 'ribbon'}, (10, 9): {'ray': 'ribbon'}, (10, 10): {'ray': 'ribbon'},
    (10, 11): {'ray': 'ribbon'}, (10, 12): {'ray': 'ribbon'},
    (11, 14): {'ribbon_sh': 'outline'}, (13, 6): {'ribbon_sh': 'outline'},
    (13, 13): {'ribbon_sh': 'outline'},
}

# The DX mark (bank-1 tiles $A0..$A7) sits centered under the logo, 4 px into these cells.
DX_CELLS = [(r, c) for r in (14, 15) for c in range(8, 12)]
DX_X = 4
DX_PALETTE = 3


def merged_labels(img):
    out = [[MERGE.get(v, v) for v in row] for row in label(img)]
    for (r, c), m in CELL_MERGE.items():
        for y in range(r * 8, r * 8 + 8):
            for x in range(c * 8, c * 8 + 8):
                out[y][x] = m.get(out[y][x], out[y][x])
    return out


def _cell(labels, r, c):
    return [labels[y][c * 8:c * 8 + 8] for y in range(r * 8, r * 8 + 8)]


def solve(labels, img, win):
    """Fit every cell into a palette. Returns (attrs 32x18, bank-1 tiles {vaddr: 16 bytes}, misfits)."""
    attrs = [[0] * 32 for _ in range(18)]
    bank1 = {}
    misfits = []
    _k_check()
    for r in range(18):
        for c in range(20):
            cell = _cell(labels, r, c)
            used = {v for row in cell for v in row}
            if (r, c) in K_CELLS:
                slot, p = K_CELLS[(r, c)]
                assert used <= set(p), ((r, c), used)
                tid = win[r][c]
                assert sum(win[rr][cc] == tid for rr in range(18) for cc in range(20)) == 1, 'K tile shared'
                bank1[bg_addr(tid)] = encode([[p.index(cell[y][x]) for x in range(8)] for y in range(8)])
                attrs[r][c] = slot | 0x08
                continue

            fits = [i for i, p in enumerate(PALETTES) if used <= set(p)]
            if not fits:
                misfits.append(((r, c), sorted(used)))
                continue

            def remap_cost(i):
                p = PALETTES[i]
                return sum(p.index(cell[y][x]) != img[r * 8 + y][c * 8 + x]
                           for y in range(8) for x in range(8))

            best = min(fits, key=remap_cost)
            attrs[r][c] = best + 1
            if remap_cost(best):
                p = PALETTES[best]
                g = [[p.index(cell[y][x]) for x in range(8)] for y in range(8)]
                tid = win[r][c]
                vaddr = bg_addr(tid)
                raw = encode(g)
                if bank1.get(vaddr, raw) != raw:
                    misfits.append(((r, c), 'shared tile %02X needs two bank-1 copies' % tid))
                bank1[vaddr] = raw
                attrs[r][c] |= 0x08

    for r in range(18):
        for c in range(20, 32):
            attrs[r][c] = attrs[r][19]
    return attrs, bank1, misfits


def bg_palettes():
    return [INTRO_BG0] + [tuple(COLORS[n] for n in p) for p in PALETTES]


def window():
    """Attrs (32x18) and bank-1 tiles {vaddr: bytes} for the title's window."""
    win, vram = load()
    img = index_image(win, vram)
    labels = merged_labels(img)
    attrs, bank1, misfits = solve(labels, img, win)
    assert not misfits, misfits
    for r, c in DX_CELLS:
        assert win[r][c] == 0
        attrs[r][c] = DX_PALETTE | 0x08
    return attrs, bank1


# Kirby in the O. Raw 1 is his body, 2 his rim, cheeks and feet, 3 the outline and one of the burst's frames. Raw 1
# outside him is the burst's other frame, or white that hides the drawn Kirby behind a smaller pose: that turns
# see-through, as the drawn one is gone by then (engine: TitleKirbySwap).
POSE_NAMES = ('rest', 'armsA', 'armsB', 'squish', 'burstA', 'burstB')
BODY_SEEDS = ((80, 64), (80, 68))
OBJ_REMAP = {'body': 1, 'rose': 2, 'dark': 3, 'patch': 0, 'burst': 2}


def _pose_classes():
    poses, vram = load_poses()
    tiles = {}
    for name, pose in zip(POSE_NAMES, poses):
        canvas, owner = {}, {}
        for x, y, t, a in reversed(pose):
            g = decode(obj_tile(vram, t))
            for yy in range(8):
                for xx in range(8):
                    sy = 7 - yy if a & 0x40 else yy
                    sx = 7 - xx if a & 0x20 else xx
                    if g[sy][sx]:
                        canvas[(x + xx, y + yy)] = g[sy][sx]
                        owner[(x + xx, y + yy)] = (t, sx, sy)

        body = flood({s for s in BODY_SEEDS if canvas.get(s) in (1, 2)}, lambda p: canvas.get(p) in (1, 2))
        for p, v in canvas.items():
            if v == 1:
                cls = 'body' if p in body else ('burst' if name == 'burstB' else 'patch')
            else:
                cls = 'rose' if v == 2 else 'dark'
            t, sx, sy = owner[p]
            seen = tiles.setdefault(t, {})
            assert seen.get((sx, sy), cls) == cls, 'tile %02X used two ways' % t
            seen[(sx, sy)] = cls

    return tiles, vram


def obj_tiles():
    """{vaddr: 16 bytes}: bank-1 copies of the O's sprite tiles whose raw-1 pixels aren't Kirby's body."""
    tiles, vram = _pose_classes()
    bank1 = {}
    for t, px in tiles.items():
        g = decode(obj_tile(vram, t))
        new = [row[:] for row in g]
        for (sx, sy), cls in px.items():
            new[sy][sx] = OBJ_REMAP[cls]
        if new != g:
            bank1[0x8000 + t * 16] = encode(new)
    return bank1


def _pose_cover():
    """Per pose: {pixel: opaque class} of the O's sprites, with the patches see-through."""
    poses, vram = load_poses()
    tiles, _ = _pose_classes()
    out = []
    for pose in poses:
        cover, patches = set(), set()
        for x, y, t, a in pose:
            g = decode(obj_tile(vram, t))
            for yy in range(8):
                for xx in range(8):
                    sy = 7 - yy if a & 0x40 else yy
                    sx = 7 - xx if a & 0x20 else xx
                    if not g[sy][sx]:
                        continue
                    if tiles[t][(sx, sy)] == 'patch':
                        patches.add((x + xx, y + yy))
                    else:
                        cover.add((x + xx, y + yy))

        out.append((cover, patches - cover))

    return out


def slide_overlay():
    """[(window y, window x, tile, 16 bytes)] of the rest pose, top row first, as the rows come in that order. It
    matches the drawn Kirby pixel for pixel, so the engine shows it over the O while the logo slides in."""
    poses, vram = load_poses()
    bank1 = obj_tiles()
    out = []
    for x, y, t, a in poses[0]:
        assert a == 0
        out.append((y, x, t, bank1.get(0x8000 + t * 16, obj_tile(vram, t))))
    return sorted(out)


SWAP_CELLS = [(r, c) for r in range(6, 10) for c in range(8, 12)]
SWAP_FIRST_TILE = 0x60      # bank-1 tiles $60.. ($9600..) hold the O without the drawn Kirby


def swap_window(labels):
    """The O's cells once the sprite Kirby is up: the drawn Kirby goes wherever a pose's patch would show him and
    stays where a pose leaves the background in view. -> [(map addr, tile id, attr)], {vaddr: bytes}, conflicts."""
    poses = _pose_cover()
    every = {(x, y) for x in range(W) for y in range(H)}
    seen = set().union(*(every - c - p for c, p in poses))
    patched = set().union(*(p for _, p in poses))
    new = [row[:] for row in labels]
    conflicts = []

    for r, c in SWAP_CELLS:
        for y in range(r * 8, r * 8 + 8):
            for x in range(c * 8, c * 8 + 8):
                if (x, y) in patched:
                    if (x, y) in seen and labels[y][x] != 'bg':
                        conflicts.append((x, y, labels[y][x]))
                    new[y][x] = 'bg'
                elif (x, y) not in seen:
                    new[y][x] = 'bg'

    entries, bank1 = [], {}
    tid = SWAP_FIRST_TILE
    for r, c in SWAP_CELLS:
        cell = _cell(new, r, c)
        used = {v for row in cell for v in row}
        fits = [i for i, p in enumerate(PALETTES) if used <= set(p)]
        if not fits:
            conflicts.append(((r, c), sorted(used)))
            continue
        p = PALETTES[fits[0]]
        g = [[p.index(cell[y][x]) for x in range(8)] for y in range(8)]
        bank1[0x9000 + tid * 16] = encode(g)
        entries.append((0x9C00 + r * 32 + c, tid, (fits[0] + 1) | 0x08))
        tid += 1

    return entries, bank1, conflicts


def swap():
    win, vram = load()
    labels = merged_labels(index_image(win, vram))
    for x, y in SPARK:      # its cell has room for the burst's yellow once the drawn feet are gone
        labels[y][x] = 'ray'
    entries, bank1, conflicts = swap_window(labels)
    assert not conflicts, conflicts
    return entries, bank1


# The DX mark, 24x16: color 1 with a color-2 rim on its lower and right sides, the way KIRBY'S is shaded.
_DX_FILL = {
    2: ((1, 6), (13, 15), (20, 22)),
    3: ((1, 8), (13, 15), (20, 22)),
    4: ((1, 3), (6, 9), (14, 16), (19, 21)),
    5: ((1, 3), (7, 9), (15, 20)),
    6: ((1, 3), (7, 9), (16, 19)),
    7: ((1, 3), (7, 9), (16, 19)),
    8: ((1, 3), (7, 9), (16, 19)),
    9: ((1, 3), (7, 9), (15, 20)),
    10: ((1, 3), (6, 9), (14, 16), (19, 21)),
    11: ((1, 8), (13, 15), (20, 22)),
    12: ((1, 6), (13, 15), (20, 22)),
}


def dx_mark():
    fill = {(x, y) for y, spans in _DX_FILL.items() for x0, x1 in spans for x in range(x0, x1 + 1)}
    g = [[0] * 24 for _ in range(16)]
    for y in range(16):
        for x in range(24):
            if (x, y) in fill:
                rim = (x, y + 1) not in fill or (x + 1, y) not in fill
                g[y][x] = 2 if rim else 1
            elif any((x + dx, y + dy) in fill for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                g[y][x] = 3
    return g


def dx_tiles():
    g = [[0] * DX_X + row + [0] * (8 - DX_X) for row in dx_mark()]
    out = []
    for i, (mr, mc) in enumerate((r, c) for r in range(2) for c in range(4)):
        sub = [g[mr * 8 + y][mc * 8:mc * 8 + 8] for y in range(8)]
        out.append((0x8000 + (0xA0 + i) * 16, encode(sub)))
    return out


if __name__ == '__main__':
    win, vram = load()
    img = index_image(win, vram)
    labels = merged_labels(img)
    _, bank1, misfits = solve(labels, img, win)
    print('bank-1 tiles', len(bank1))
    for m in misfits:
        print('misfit', m)
