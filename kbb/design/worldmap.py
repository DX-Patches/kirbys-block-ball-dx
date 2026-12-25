"""World map attributes from the original drawing: every cell takes the palette of the island it shows, so an island
never changes color at a cell border.

An island is a connected run of dark pixels with the light ones touching it, named by the box it fits in. The sun's
outline touches the STAGE box and the moon, so the sun is the part of that run inside SUN.
"""

from collections import deque

from gbtile import beside, bg_tile, decode, flood
from sources import snapshot

SNAP = 'world_map'
W, H = 160, 144
PALETTES = None     # the map's BG palettes: palettes.py sets them, as it imports this file
SUN = (95, 14, 131, 47)

# (palette, x0, y0, x1, y1): an outline component whose box lies inside this box is that island.
ISLANDS = [
    (1, 44, 42, 116, 117),     # King Dedede's fortress
    (2, 15, 43, 44, 79),       # Whispy's tree
    (4, 117, 43, 142, 73),     # circus tent and balloons
    (4, 18, 87, 41, 117),      # hot-air balloon
    (5, 65, 10, 93, 35),       # mountain
    (5, 117, 88, 142, 120),    # tower
    (3, 37, 111, 64, 139),     # gear
    (3, 44, 116, 57, 129),     # gear's corner
    (3, 66, 119, 93, 144),     # cog
    (6, 96, 111, 120, 144),    # waterfall
]


def load(name=SNAP):
    snap = snapshot(name)
    vram = bytes.fromhex(snap['vram_8000'])
    img = [[0] * W for _ in range(H)]
    for r in range(18):
        for c in range(20):
            for y, row in enumerate(decode(bg_tile(vram, snap['map'][r][c]))):
                img[r * 8 + y][c * 8:c * 8 + 8] = row
    return img


def owners(img):
    """Palette owner of every non-white pixel (0 = sky)."""
    comp = [[-1] * W for _ in range(H)]
    pal = []
    for y0 in range(H):
        for x0 in range(W):
            if img[y0][x0] < 2 or comp[y0][x0] >= 0:
                continue
            cid = len(pal)
            q = deque([(x0, y0)])
            comp[y0][x0] = cid
            pts = []
            while q:
                x, y = q.popleft()
                pts.append((x, y))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < W and 0 <= ny < H and img[ny][nx] >= 2 and comp[ny][nx] < 0:
                            comp[ny][nx] = cid
                            q.append((nx, ny))

            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            box = (min(xs), min(ys), max(xs), max(ys))

            p = 0
            for pi, x0b, y0b, x1b, y1b in ISLANDS:
                if x0b <= box[0] and y0b <= box[1] and box[2] <= x1b and box[3] <= y1b:
                    p = pi
                    break
            pal.append(p)

    own = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if comp[y][x] >= 0:
                own[y][x] = pal[comp[y][x]]
                if SUN[0] <= x <= SUN[2] and SUN[1] <= y <= SUN[3] and own[y][x] == 0:
                    own[y][x] = 3

    # Light pixels take the island of the dark pixel they touch (sky hatching touches none).
    for y in range(H):
        for x in range(W):
            if img[y][x] == 1:
                near = {own[y + dy][x + dx] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                        if 0 <= x + dx < W and 0 <= y + dy < H and img[y + dy][x + dx] >= 2}
                near.discard(None)
                own[y][x] = max(near) if near else 0

    # Light pixels closed in by an island's outline belong to it even far from the outline (the mountain's hatching):
    # each region the sky can't reach takes the island that borders it most.
    light = {(x, y) for y in range(H) for x in range(W) if img[y][x] < 2}
    light -= flood({(x, y) for x, y in light if x in (0, W - 1) or y in (0, H - 1)}, light.__contains__)
    while light:
        region = flood({min(light)}, light.__contains__)
        light -= region
        border = [own[y][x] for p in region for x, y in beside(p) if img[y][x] >= 2]
        islands = [o for o in border if o]
        if islands:
            island = max(sorted(set(islands)), key=islands.count)
            for x, y in region:
                if img[y][x] == 1:
                    own[y][x] = island
    return own


def attrs(name=SNAP):
    """32x18 attribute grid: where a cell shows two islands, the palette that changes the fewest pixels."""
    img = load(name)
    own = owners(img)
    grid = [[0] * 32 for _ in range(18)]
    for r in range(18):
        for c in range(20):
            seen = {}
            for y in range(r * 8, r * 8 + 8):
                for x in range(c * 8, c * 8 + 8):
                    if own[y][x] is not None:
                        seen[own[y][x]] = seen.get(own[y][x], 0) + 1
            if not seen:
                continue

            def cost(p):
                return sum(1 for y in range(r * 8, r * 8 + 8) for x in range(c * 8, c * 8 + 8)
                           if own[y][x] is not None and img[y][x] and
                           PALETTES[own[y][x]][img[y][x]] != PALETTES[p][img[y][x]])

            grid[r][c] = min(sorted(seen, key=lambda k: (k == 0, -seen[k])), key=cost)

    return grid


FORTRESS = 1

# A cleared stage's marker (ring and flag) is drawn over cells that only hold paper before, so it takes its island's
# palette there. The bottom edge of the STAGE sign keeps the sign's navy where no ray of the sun reaches it.
MARKER_CELLS = {(10, 16): 5, (12, 16): 5, (4, 13): 3, (10, 3): 4, (2, 15): 0, (2, 16): 0}
SIGN_CELLS = ((2, 13), (2, 14))     # the sign's edge and the sun's rays in one cell


def map_attrs():
    grid = attrs()
    for (r, c), pal in MARKER_CELLS.items():
        grid[r][c] = pal
    return grid


def sign_overlays():
    """[((r, c), 8x8 sprite)]: the sign's edge in the cells it shares with the sun."""
    img = load()
    return [((r, c), [[v if v == 3 else 0 for v in img[r * 8 + y][c * 8:c * 8 + 8]] for y in range(8)])
            for r, c in SIGN_CELLS]


def fortress_overlays(name=SNAP):
    """[((r, c), 8x8 sprite)] for the cells that draw part of the fortress in another island's
    palette: its pixels there, by their original index, for an overlay in the fortress's colors."""
    img = load(name)
    own = owners(img)
    grid = attrs(name)
    out = []
    for r in range(18):
        for c in range(20):
            if grid[r][c] == FORTRESS:
                continue
            g = [[0] * 8 for _ in range(8)]
            for y in range(8):
                for x in range(8):
                    v = img[r * 8 + y][c * 8 + x]
                    if (own[r * 8 + y][c * 8 + x] == FORTRESS and v and
                            PALETTES[FORTRESS][v] != PALETTES[grid[r][c]][v]):
                        g[y][x] = v
            if any(any(row) for row in g):
                out.append(((r, c), g))

    return out
