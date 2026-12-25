"""HI-SCORE AWARD ($2B): the big pointing Kirby in his own pinks, the small one on his Warp Star, the Push B bubble,
the joystick, and a yellow star on the big Kirby's wand.

The original draws the big Kirby's body in the paper's white and his shading in the grays of the sky around him.
label() tells them apart (his body is a closed white area, his shading the gray inside his outline), and solve() fits
each cell into a palette.
"""

from gbtile import beside, bg_addr, bg_tile, decode, encode, flood, obj_tile
from sources import snapshot

W, H = 160, 144
KIRBY_SEED = (130, 100)        # a pixel of the big Kirby's body
FOOT_SEED = (144, 130)         # his foot, dark gray under him
STAR_SEED = (95, 71)           # the star on his wand
# One sky pixel touches his shading where dark gray stands in for the outline: the fill stops there.
SKY_PIXELS = {(145, 121)}
INSIDE_LIMIT = 900

COLORS = {
    'white': 0xF4FBFF,
    'light': 0x88D4FF,
    'mid': 0x247CE0,
    'outline': 0x101C48,
    'body': 0xFFB8DC,
    'shade': 0xF078B4,
    'deep': 0xC83C88,
    'foot': 0xD82858,
}
# BG0..: slot order = color index.
PALETTES = [
    ('white', 'light', 'mid', 'outline'),       # sky, machine, text, letters
    ('body', 'shade', 'deep', 'outline'),       # Kirby inside
    ('white', 'body', 'shade', 'outline'),      # Kirby by the white rays and the text box
    ('light', 'body', 'shade', 'outline'),      # Kirby by the sky
    ('light', 'shade', 'deep', 'outline'),      # Kirby's rim by the sky
    ('body', 'shade', 'foot', 'outline'),       # his foot under him
    ('light', 'mid', 'foot', 'outline'),        # his foot by the floor
    ('light', 'deep', 'mid', 'outline'),
]

# Cells with five colors: these labels go to overlay sprites. A sprite can sit at any pixel, so one serves neighboring
# cells; the screen's own sprites leave five slots, and the wand's star shares the last two (engine: AwardSwap).
OVERLAY = ('shade', 'deep', 'mid')
OVERLAY_TAKE = {
    (11, 12): {'shade', 'deep'}, (12, 12): {'shade', 'deep'}, (13, 13): {'mid'},
    (15, 18): {'shade', 'deep'}, (11, 13): {'deep'}, (11, 17): {'deep'}, (12, 13): {'deep'},
    (13, 18): {'deep'}, (15, 17): {'deep'}, (11, 14): {'deep'},
}
OVERLAY_WINDOWS = [(120, 138), (90, 98), (102, 144), (88, 134), (99, 97)]   # (y, x) of each sprite
SWAP_WINDOWS = [(102, 144), (120, 138)]
STAR_WINDOWS = [(68, 93), (72, 91)]
# Taken pixels no window covers (no sixth slot): Kirby's dark rim takes his shading there.
FALLBACK = {'deep': 'shade'}
# One rim pixel by his foot takes the foot's red, as no palette holds both with the floor.
CELL_MERGE = {(16, 17): {'deep': 'foot'}}

# Sprites. OBP0 is $D0: raw index 1 is white and 2 light gray on the Game Boy.
OBJ_COLORS = {
    'star': 0xFFE040, 'star_edge': 0xF09820, 'head': 0xFFA0D0, 'outline': 0x101C48,
    'bubble': 0xFFFFFF, 'bubble_text': 0xE02848, 'stick': 0xE83048, 'stick_shade': 0x982040,
}
FIGURE = [(0x00, 78, 44, 0), (0x01, 69, 52, 0), (0x02, 77, 52, 0), (0x03, 85, 52, 0),
          (0x04, 72, 60, 0), (0x04, 80, 60, 0x20)]      # tile, x, y, flips (one frame of its bob)
HEAD_SEED = (86, 55)            # a pixel of the small Kirby's face, inside his head's outline
BUBBLE_TILES = tuple(range(0x05, 0x15))
BUBBLE_EDGE = (0x05, 0x06, 0x08, 0x09, 0x0B, 0x10)
BUBBLE_EDGE_B = (0x0F, 0x14)
BUBBLE_B_END = 3
STICK_TILES = tuple(range(0x70, 0x80))
# OBJ palettes: (raw 1, raw 2, -, raw 3) as OBP0 $D0 lays them out.
OBJ_PALETTES = [
    ('star', 'head', 'outline'),                # OBJ0: the Warp Star around the small Kirby's head
    ('bubble', 'bubble_text', 'outline'),       # OBJ1: Push B
    ('stick', 'stick_shade', 'outline'),        # OBJ2: the joystick
    ('star', 'star_edge', 'outline'),           # OBJ3: the star's points
]
OVERLAY_OBJ = 7
STAR = ('star', 'star_edge')
STAR_OBJ = 3


def load():
    snap = snapshot('award_2b')
    return snap['map'], bytes.fromhex(snap['tiles'])


def index_image(m, vram):
    img = [[0] * W for _ in range(H)]
    for r in range(18):
        for c in range(20):
            g = decode(bg_tile(vram, m[r][c]))
            for y in range(8):
                img[r * 8 + y][c * 8:c * 8 + 8] = g[y]
    return img


def label(img):
    def shows(*indexes):
        return lambda p: 0 <= p[0] < W and 0 <= p[1] < H and img[p[1]][p[0]] in indexes

    body = flood({KIRBY_SEED}, shows(0))
    foot = flood({FOOT_SEED}, shows(2))
    star = flood({STAR_SEED}, shows(0, 1, 2))
    gray = shows(1, 2)

    def shading(p):
        return gray(p) and p not in foot and p not in SKY_PIXELS

    inside = flood({p for q in body for p in beside(q) if shading(p)}, shading)

    assert len(inside) < INSIDE_LIMIT and len(foot) < 200, (len(inside), len(foot))
    assert len(star) < 60, len(star)
    out = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            v = img[y][x]
            if v == 3:
                out[y][x] = 'outline'
            elif (x, y) in star:
                out[y][x] = 'star_edge' if v else 'star'
            elif (x, y) in body:
                out[y][x] = 'body'
            elif (x, y) in foot:
                out[y][x] = 'foot'
            elif (x, y) in inside:
                out[y][x] = 'shade' if v == 1 else 'deep'
            else:
                out[y][x] = ('white', 'light', 'mid')[v]

    return out


def overlay_pixels(labels):
    """{(x, y): label} of the pixels OVERLAY_TAKE sends to sprites."""
    out = {}
    for (r, c), take in OVERLAY_TAKE.items():
        for y in range(r * 8, r * 8 + 8):
            for x in range(c * 8, c * 8 + 8):
                if labels[y][x] in take:
                    out[(x, y)] = labels[y][x]
    return out


def _in_window(x, y):
    return any(wx <= x < wx + 8 and wy <= y < wy + 8 for wy, wx in OVERLAY_WINDOWS)


def bg_labels(labels):
    """The labels the BG cells draw: None under an overlay sprite (any color the cell holds),
    the fallback where a taken pixel has no sprite."""
    out = [[None if v in STAR else v for v in row] for row in labels]
    for (x, y), v in overlay_pixels(labels).items():
        out[y][x] = None if _in_window(x, y) else FALLBACK[v]
    for (r, c), merge in CELL_MERGE.items():
        for y in range(r * 8, r * 8 + 8):
            for x in range(c * 8, c * 8 + 8):
                out[y][x] = merge.get(out[y][x], out[y][x])
    return out


def overlay_sprites(labels):
    """[(y, x, 16 bytes)] in BG coordinates, one per OVERLAY_WINDOWS entry."""
    ov = overlay_pixels(labels)
    out = []
    for wy, wx in OVERLAY_WINDOWS:
        g = [[0] * 8 for _ in range(8)]
        for (x, y), v in ov.items():
            if wx <= x < wx + 8 and wy <= y < wy + 8:
                g[y - wy][x - wx] = OVERLAY.index(v) + 1
        out.append((wy, wx, encode(g)))
    return out


def star_sprites(labels):
    """[(y, x, 16 bytes)] of the wand's star, one per STAR_WINDOWS entry."""
    left = {(x, y): v for y, row in enumerate(labels) for x, v in enumerate(row) if v in STAR}
    out = []
    for wy, wx in STAR_WINDOWS:
        g = [[0] * 8 for _ in range(8)]
        for y in range(8):
            for x in range(8):
                v = left.pop((wx + x, wy + y), None)
                if v:
                    g[y][x] = STAR.index(v) + 1
        out.append((wy, wx, encode(g)))
    assert not left, left
    return out


def solve(labels, img, m):
    """-> attrs {(r, c): attr}, bank-1 tiles {vaddr: bytes}, misfits."""
    attrs, bank1, misfits = {}, {}, []
    for r in range(18):
        for c in range(20):
            cell = [labels[y][c * 8:c * 8 + 8] for y in range(r * 8, r * 8 + 8)]
            used = {v for row in cell for v in row} - {None}
            fits = [i for i, p in enumerate(PALETTES) if used <= set(p)]
            if not fits:
                misfits.append(((r, c), sorted(used)))
                continue

            def index(i, x, y):
                v = cell[y][x]
                return img[r * 8 + y][c * 8 + x] if v is None else PALETTES[i].index(v)

            def cost(i):
                return sum(index(i, x, y) != img[r * 8 + y][c * 8 + x] for y in range(8) for x in range(8))

            best = min(fits, key=cost)
            attrs[(r, c)] = best
            if cost(best):
                raw = encode([[index(best, x, y) for x in range(8)] for y in range(8)])
                vaddr = bg_addr(m[r][c])
                if bank1.get(vaddr, raw) != raw:
                    misfits.append(((r, c), 'tile %02X shared' % m[r][c]))
                bank1[vaddr] = raw
                attrs[(r, c)] |= 0x08

    return attrs, bank1, misfits


def figure_tiles(vram):
    """Bank-1 copies of the small Kirby on his Warp Star: raw 1 = star, 2 = his head (or the
    star's soft edge in the star-only tiles), 3 = outline -> ({tile: 16 bytes}, {tile: OBJ pal})."""
    pix = {}
    for t, x, y, fl in FIGURE:
        g = decode(obj_tile(vram, t))
        for yy in range(8):
            for xx in range(8):
                v = g[yy][7 - xx if fl & 0x20 else xx]
                if v:
                    pix[(x + xx, y + yy)] = v

    head = flood({HEAD_SEED}, lambda p: pix.get(p) in (1, 2))
    assert len(head) < 40, len(head)

    tiles, pals = {}, {}
    for t, x, y, fl in FIGURE:
        if t in tiles:
            continue
        mixed = any((x + xx, y + yy) in head for yy in range(8) for xx in range(8))

        g = [[0] * 8 for _ in range(8)]
        for yy in range(8):
            for xx in range(8):
                p = (x + xx, y + yy)
                v = pix.get(p, 0)
                if v == 3:
                    nv = 3
                elif v == 0:
                    nv = 0
                elif p in head:
                    nv = 2
                elif v == 2 and not mixed:
                    nv = 2          # the star's soft edge
                else:
                    nv = 1
                g[yy][7 - xx if fl & 0x20 else xx] = nv

        tiles[t] = encode(g)
        pals[t] = 0 if mixed else 3

    return tiles, pals


def bubble_tiles(vram):
    """Bank-1 copies of the Push B bubble's edge -> {tile: 16 bytes}: the light gray that rounds it is the B's
    shade too, so it goes white; the two tiles that also hold the B keep it left of BUBBLE_B_END."""
    out = {}
    for t in BUBBLE_EDGE + BUBBLE_EDGE_B:
        first = BUBBLE_B_END if t in BUBBLE_EDGE_B else 0
        out[t] = encode([[1 if v == 2 and x >= first else v for x, v in enumerate(row)]
                         for row in decode(obj_tile(vram, t))])
    return out


def spr_table(vram):
    tbl = [0] * 256
    _, pals = figure_tiles(vram)
    for t, p in pals.items():
        tbl[t] = p | 0x08
    for t in BUBBLE_TILES:
        tbl[t] = 1
    for t in bubble_tiles(vram):
        tbl[t] |= 0x08
    for t in STICK_TILES:
        tbl[t] = 2
    return tbl


def obj_palettes():
    pals = [tuple(OBJ_COLORS[n] for n in (a, b)) + (0, OBJ_COLORS[c]) for a, b, c in OBJ_PALETTES]
    ov = tuple(COLORS[n] for n in OVERLAY)
    pals += [(0xFFFFFF, 0xC0C0C0, 0, 0x101C48)] * (OVERLAY_OBJ - len(pals))
    return pals + [(ov[0], ov[1], 0, ov[2])]


def bg_palettes():
    return [tuple(COLORS[n] for n in p) for p in PALETTES]


def design():
    """-> (attrs {(r, c): attr}, bank-1 BG tiles {vaddr: bytes}, overlays [(y, x, raw)],
    misfits, labels)."""
    m, vram = load()
    img = index_image(m, vram)
    labels = label(img)
    attrs, bank1, misfits = solve(bg_labels(labels), img, m)
    return attrs, bank1, overlay_sprites(labels), misfits, labels


def attr_grid():
    attrs = design()[0]
    return [[attrs.get((r, c), 0) if c < 20 else 0 for c in range(32)] for r in range(18)]


if __name__ == '__main__':
    a, b, ov, mis, _ = design()
    print(len(a), 'cells,', len(b), 'bank-1 tiles,', len(ov), 'overlays, misfits:', mis)
