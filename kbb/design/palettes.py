"""Kirby's Block Ball DX: palettes and themes, attribute maps, tile and sprite tables, bank-1 tile copies.

Kirby is pink with rose shading and ink; the Warp Star is gold. Each stage has its own wall and block colors.
"""

import award
import bonus
import ending
import filesel
import gameover
import gameplay
import gbtile
import title
import worldmap
from sources import snapshot


def _pad8(pals):
    out = list(pals)
    while len(out) < 8:
        out.append(out[0])
    return out


# Sprite palettes, as the game's OBP0 and OBP1 ($D0) order them: raw 1 (the body, white on the Game Boy), raw 2 (the
# shade), a color that never shows, raw 3 (the outline).
OBJ_KIRBY   = (0xFFA8DC, 0xE05090, 0xA82060, 0x180820)  # Kirby: pink body, rose cheeks and feet, black outline
OBJ_PADDLE  = (0xFFFFFF, 0x48A8FF, 0x1858D0, 0x101848)  # star paddles: white and royal blue
OBJ_STAR    = (0xFFE838, 0xF08000, 0xC05000, 0x201008)  # Warp Star and star items: gold
OBJ_WADDLE  = (0xFFB858, 0xE04810, 0x982808, 0x201008)  # Waddle Dee, Poppy Bros.: orange
# Bronto Burt: coral pink, white wings and eye whites
OBJ_BRONTO  = (0xFFFFFF, 0xF85474, 0xC02044, 0x180820)
OBJ_ITEM    = (0x78F088, 0x189038, 0x0C6020, 0x082410)  # items and icons: mint green
OBJ_BOSS    = (0xFFE048, 0xDC1830, 0x881020, 0x180820)  # King Dedede and bosses: gold and crimson
OBJ_CLOUD   = (0xFFFFFF, 0x88D8FF, 0x2880E0, 0x102050)  # clouds: white with sky-cyan shading
OBJ_UFO     = (0x88D4FF, 0x2868D0, 0, 0x101848)         # the UFO: light blue dome, blue saucer, navy outline
OBJ_TRUMPET = (0xFFB858, 0xC07010, 0x804000, 0x201008)  # brass: the letters' gold, brown shading
OBJ_BOUNCY  = (0xFFA8DC, 0xE83040, 0xE05090, 0x180820)  # Bouncy: pink head, red seat, ink
# bomb: white core, steel-blue halo, near-black body
OBJ_BOMB    = (0xFFFFFF, 0x7084B0, 0x404868, 0x141424)

# Both figures of a Warp Star tile in one palette: Kirby's pink, the star's gold, ink
OBJ_WARP_SPLIT = (0xFFA8DC, 0xFFE838, 0xE05090, 0x180820)

# Bit 4 in a sprite table, the DMG palette bit, which the Game Boy Color ignores: a second sprite at tile | $80 draws
# the tile's other figure (warp_star.asm).
SPLIT = 0x10
WARP_SPLIT_ATTR = 2 | 0x08
WARP_FALLBACK_ATTR = 7 | 0x08     # OBJ_WARP_SPLIT

OBJ_STONE = (0xF4E8D4, 0x6C6470, 0x4C4450, 0x141018)    # cream face, slate gray, ink
# Rocky and Kirby's stone in stage 5, as the game's art shows him: tan, brown, ink
OBJ_ROCKY_BROWN = (0xE8B880, 0x8C5828, 0x5C3418, 0x241008)
OBJ_CAPPY   = (0xFFF4DC, 0xE83848, 0, 0x180820)         # cream and red, with Kirby's ink: he wears the cap
OBJ_BURNT   = (0xFFFFFF, 0xE05090, 0, 0x180820)         # Kirby after a bomb: white eyes, his own feet

BONUS19_MACHINE = (0xFFF8F4, 0xFFBC90, 0xD05838, 0x200C18)

# Each stage's boss: OBJ6 in that stage's theme, where the arena's table sends every boss tile.
BOSS_OBJ = {
    1: (0xFFF4DC, 0xE83848, 0, 0x300810),    # mushroom: cream and red
    2: (0xF0E0FF, 0x9060E0, 0, 0x200838),    # squid-like blob: lilac and violet
    3: (0xF4ECDC, 0xB08860, 0, 0x281808),    # stone faces: sand and stone brown
    4: (0xFFD4B0, 0x48A8FF, 0, 0x101848),    # Poppy Bros. Sr. (and Jr.): skin, light blue and navy
    5: (0xFFF8C0, 0xF0B820, 0, 0x302008),    # crescent moon: cream and gold
    6: (0xF0F8FF, 0x60B0F0, 0, 0x102048),    # Mr. Frosty: near-white and sky blue, navy lines
    7: (0xF2FCFC, 0xF8C820, 0, 0x102048),    # Kracko: the field's white, yellow spikes, navy
    8: (0xFFF2D8, 0x844C14, 0, 0x241208),    # tree: its face in the bark's browns
    9: (0xFFFCE4, 0xE8C048, 0, 0x302008),    # Kaboola: cream and golden yellow
    10: (0xF0F4F8, 0x8898B0, 0, 0x181C28),   # jar robot: silver and steel
    11: (0xFFF4E4, 0xE03040, 0, 0x1C2868),   # King Dedede: white trim, red coat and hat, navy
}

GAMEPLAY_OBJ = [
    OBJ_KIRBY,      # OBJ0: the ball, and Kirby's head on the Warp Star
    OBJ_PADDLE,     # OBJ1: the paddles
    OBJ_STAR,       # OBJ2: the Warp Star and star drops
    OBJ_WADDLE,     # OBJ3: Waddle Dee
    OBJ_BRONTO,     # OBJ4: Bronto Burt
    OBJ_ITEM,       # OBJ5: items
    OBJ_BOSS,       # OBJ6: the bosses; each stage puts its own here
    OBJ_WARP_SPLIT, # OBJ7: a Warp Star tile that shows both figures
]

SKY = 0xD0E8F8


def _make_stage_theme(wall_pal, blk1_pal, blk2_pal, bg_tint):
    """One stage's theme. Every BG palette has the playfield's color at 0, as the tiles draw the playfield's white
    with index 0 (the blocks' own white faces go to 1 in bank 1, gameplay.py)."""
    return {
        'bg': [
            (bg_tint, SKY, 0x6090C0, 0x182040),         # the playfield
            (bg_tint, *wall_pal),
            (bg_tint, *blk1_pal),                       # the blocks with white faces
            (bg_tint, *blk2_pal),                       # the ones with gray faces
            (bg_tint, 0xFFE838, 0xE88008, 0x241008),    # star block, switches, the score bar's star
            (bg_tint, 0xFFA8DC, 0xE05090, 0x180820),    # Kirby's portrait and icon
            (bg_tint, 0xFFB0B0, 0xCC2030, 0x200810),    # spikes and bumpers
            (bg_tint, 0x98C4F0, 0x2858B8, 0x101840),    # digits and text
        ],
        'obj': GAMEPLAY_OBJ,
    }


# The map's fortress colors for its overlay pixels, by original index: gold 1, red 2, ink 3.
THEMES_MAP_FORTRESS_OBJ = (0xF8C840, 0xC82030, 0, 0x1C0C18)

HIDDEN_ENDING_BG = (0xF4FBFF, 0x88D4FF, 0x247CE0, 0x101C48)
GOAL_BG = (0xF4FBFF, 0x88D4FF, 0x247CE0, 0x101C48)      # the two GOAL bonus games
GOAL_WORDS_OBJ = (GOAL_BG[0], GOAL_BG[1], 0, GOAL_BG[3])

# Themes, by number (engine.asm ThemeOfScreen); [$xx] is the game's screen

THEMES = {
    # 0: Intro Cloud Sky ($9800) + Title Screen ($9C00 Window) [$2A]
    0: {
        'bg': title.bg_palettes(),
        'obj': [
            OBJ_KIRBY,      # OBJ0: Kirby (intro, and the O's poses and burst)
            OBJ_STAR,       # OBJ1: stars
            OBJ_CLOUD,      # OBJ2: intro cloud
            OBJ_KIRBY, OBJ_KIRBY,
            *title.k_split_objs(),  # OBJ5-7: no sprites; colors TitleKSplit copies
        ],
        'raw_obj': (5, 6, 7),
    },

    # 1: File Select ("SELECT FILE") [$28]
    1: {
        # Every palette's color 0 is the same white: it's one paper across the screen in the original.
        'bg': [
            # BG0: sky header "SELECT FILE", clouds, royal-blue card frames and the FILE 3 interior
            (0xFFFFFF, 0x70C8FF, 0x2078D8, 0x101C48),
            # BG1: FILE 1 interior, pink
            (0xFFFFFF, 0xFF88CC, 0xD83088, 0x1C0820),
            # BG2: FILE 2 interior, gold
            (0xFFFFFF, 0xFFD838, 0xD87810, 0x241008),
            # BG3: bank-1 split at column 15: BG0[2]'s royal blue (FILE 3 frame, 1) and BG4[2]'s honey-oak
            # (signpost, 2)
            (0xFFFFFF, 0x2078D8, 0xA85C1C, 0x1C1018),
            # BG4: honey-oak "CLEAR SCORE / ↑+B" signpost
            (0xFFFFFF, 0xF0C068, 0xA85C1C, 0x241008),
            # BG5: checkered sandstone "IN" entrance arches
            (0xFFFFFF, 0xF4CC80, 0xB06828, 0x201008),
            # BG6: the "CLEAR" label under the bomb (white and ink) and Kirby on a used file's card
            (0xFFFFFF, 0xFFA8DC, 0xE05090, 0x200810),
            # BG7: emerald hills and the dotted sandy floor
            (0xFFFFFF, 0x70E050, 0x208828, 0x0C2810),
        ],
        'obj': [
            OBJ_KIRBY,   # OBJ0: walking Kirby
            OBJ_BOMB,    # OBJ1: bomb, charcoal-navy with a white shine and crimson spark
            OBJ_STAR,    # OBJ2: stars and cursor, gold; the bomb's explosion on a card
            (0xF4CC80,) * 4,    # OBJ3: Kirby's shadow, the color of the sand's dots
            OBJ_WADDLE,
            OBJ_BRONTO,
            OBJ_ITEM,
            filesel.OVERLAY + (0, 0),   # OBJ7: overlay pixels in column 15 (filesel.py)
        ],
    },

    # 2: World Map / Stage Select [$15]
    2: {
        'bg': [
            # BG0: sky, clouds and the "STAGE 1" box
            (0xF6FCFF, 0x98DCFF, 0x388CE0, 0x101C48),
            # BG1: King Dedede's fortress, crimson and gold (color 0 is BG0[0]'s sky white)
            (0xF6FCFF, 0xF8C840, 0xC82030, 0x1C0C18),
            # BG2: Green Greens tree, green
            (0xF6FCFF, 0x70E850, 0x1C8828, 0x0C2810),
            # BG3: sun and the golden gears
            (0xF6FCFF, 0xFFE838, 0xE87810, 0x241008),
            # BG4: circus tent, balloons and the pink hot-air balloon
            (0xF6FCFF, 0xFF84C4, 0xD81850, 0x200818),
            # BG5: terracotta mountain and canyon tower
            (0xF6FCFF, 0xF0B470, 0xA85020, 0x241008),
            # BG6: waterfall island
            (0xF6FCFF, 0x98DCFF, 0x1860D0, 0x0C1840),   # light = the sky's: the water runs off the screen into it
            # BG7: violet tower and star accents
            (0xF6FCFF, 0xC890FF, 0x6C28B8, 0x180830),
        ],
        'obj': [
            OBJ_KIRBY,                                     # OBJ0: Kirby
            # OBJ1: Warp Star and crescent moon, in OBJ6's yellow and ink
            (0xFFE838, 0xF08000, 0xC05000, 0x180820),
            OBJ_CLOUD,                                     # OBJ2: clouds and the aqua waterfall splash
            # OBJ3: coral and orange map icons (Kabu, bee, balloon flame)
            OBJ_WADDLE,
            OBJ_BRONTO,                                    # OBJ4: circus balloons, coral pink and white
            THEMES_MAP_FORTRESS_OBJ,                       # OBJ5: the fortress overlays (no map sprite uses OBJ5)
            OBJ_WARP_SPLIT,                                # OBJ6: bank-1 split Kirby (pink) and Warp Star (gold)
            (0xFFFFFF, 0x60A8FF, 0x2048A8, 0x101848),      # OBJ7: navy "STAGE 1" text
        ],
    },

    # 3..13: the 11 gameplay stages ($1B..$25)
    # Stage 1 ($1B), Green Greens: emerald walls, cherry-pink and lemon blocks
    3: _make_stage_theme(
        wall_pal=(0x70DC50, 0x1E8028, 0x0C2810),
        blk1_pal=(0xFF80C0, 0xD02878, 0x24081C),
        blk2_pal=(0xFFD838, 0xD87808, 0x281408),
        bg_tint=0xF6FCFF,
    ),
    # Stage 2 ($1C), Float Islands: azure walls, coral-orange and mint-aqua blocks
    4: _make_stage_theme(
        wall_pal=(0x68C4FF, 0x1C68C8, 0x0C1C48),
        blk1_pal=(0xFF8C40, 0xC84010, 0x281008),
        blk2_pal=(0x48D8A8, 0x108060, 0x082820),
        bg_tint=0xF4FAFF,
    ),
    # Stage 3 ($1D), Sunset Canyon: sandstone walls, turquoise and rose-magenta blocks
    5: _make_stage_theme(
        wall_pal=(0xE8A858, 0x9C4C18, 0x281208),
        blk1_pal=(0x40C0E8, 0x1068A0, 0x082038),
        blk2_pal=(0xF068A8, 0xB81860, 0x280818),
        bg_tint=0xFFFBF2,
    ),
    # Stage 4 ($1E), Solar Ruins: gold walls, cobalt and ruby-red blocks
    6: _make_stage_theme(
        wall_pal=(0xF4C838, 0xB86408, 0x281404),
        blk1_pal=(0x5098F8, 0x1848B8, 0x0C1840),
        blk2_pal=(0xF86068, 0xB81424, 0x28080C),
        bg_tint=0xFFFCF4,
    ),
    # Stage 5 ($1F), Candy Circus: berry-pink striped walls, mint-emerald and butter-gold blocks
    7: _make_stage_theme(
        wall_pal=(0xFF7CC0, 0xC81C74, 0x28081C),
        blk1_pal=(0x58E078, 0x188838, 0x082814),
        blk2_pal=(0xFFD038, 0xD07408, 0x281408),
        bg_tint=0xFFF8FC,
    ),
    # Stage 6 ($20), Twilight Tower: amethyst walls, sky-cyan and peach-coral blocks
    8: _make_stage_theme(
        wall_pal=(0xB47CF8, 0x5C24A8, 0x180830),
        blk1_pal=(0x50C8F8, 0x1470B8, 0x081C38),
        blk2_pal=(0xFF9458, 0xC84818, 0x281008),
        bg_tint=0xF8F6FF,
    ),
    # Stage 7 ($21), Sapphire Falls: ocean-teal walls, amber and lilac blocks
    9: _make_stage_theme(
        wall_pal=(0x40C8B8, 0x107474, 0x082428),
        blk1_pal=(0xFFB038, 0xC86008, 0x281208),
        blk2_pal=(0xB878F0, 0x6828A8, 0x1C0830),
        bg_tint=0xF2FCFC,
    ),
    # Stage 8 ($22), Clockwork Gear: bronze walls, emerald-jade and crimson blocks
    10: _make_stage_theme(
        wall_pal=(0xD89C44, 0x844C14, 0x241208),
        blk1_pal=(0x48D878, 0x148038, 0x082414),
        blk2_pal=(0xF85870, 0xB81430, 0x280810),
        bg_tint=0xFCF8F0,
    ),
    # Stage 9 ($23), Steel Factory: titanium-indigo walls, orange and cyan blocks
    11: _make_stage_theme(
        wall_pal=(0x88A0CC, 0x385088, 0x101830),
        blk1_pal=(0xFF8828, 0xC84008, 0x281004),
        blk2_pal=(0x38D4F8, 0x0C78B0, 0x082038),
        bg_tint=0xF4F6FC,
    ),
    # Stage 10 ($24), Balloon Sky: rose-cloud walls, sky-blue and lemon-gold blocks
    12: _make_stage_theme(
        wall_pal=(0xFF98C8, 0xC83878, 0x280C20),
        blk1_pal=(0x58B0FF, 0x1860C8, 0x0C1C44),
        blk2_pal=(0xFFE030, 0xD07C08, 0x281408),
        bg_tint=0xFFF8FA,
    ),
    # Stage 11 ($25), King Dedede's Fortress: crimson-gold walls, amethyst and gold blocks
    13: _make_stage_theme(
        wall_pal=(0xF06868, 0xA81424, 0x280810),
        blk1_pal=(0xA868F0, 0x581CA0, 0x180830),
        blk2_pal=(0xFFD438, 0xC87008, 0x281408),
        bg_tint=0xFFF8F6,
    ),

    # 14: Border Line / Stage Target Score Intro ($01..$0C)
    14: {
        'bg': [
            (0xF8FCFF, 0xB8DCFF, 0x3870C8, 0x101840),  # BG0: stage white with sky accents
            (0x283868, 0x4864A8, 0x1C2850, 0x1C2850),  # BG1: indigo outer stage curtain ($40)
            (0xF8FCFF, 0xFF80C0, 0xD02878, 0x24081C),  # BG2: white stage (0) and cherry-pink candy blocks (1..3)
            (0xF8FCFF, 0xFFD838, 0xD87808, 0x281408),  # BG3: white stage (0) and golden multi-hit blocks
            # BG4: gold and cream "BONUS CHANCE" and "BORDER LINE" on dark indigo
            (0xFFE840, 0xFFFCE8, 0xF09018, 0x1C2850),
            (0xFFFFFF, 0xFFA8DC, 0xE05090, 0x180820),  # BG5: Kirby pink
            (0xFFF4F4, 0xFFB0B0, 0xCC2030, 0x200810),  # BG6: Crimson accents
            (0xE8F4FF, 0x98C4F0, 0x2858B8, 0x101840),  # BG7: HUD neutral
        ],
        # Cards 1, 3 and 9 (intros.py): clouds of smoke in OBJ1, stone in OBJ3, Cappy's cap in OBJ6, Bouncy.
        'obj': [OBJ_KIRBY, OBJ_CLOUD, OBJ_STAR, OBJ_STONE, OBJ_BRONTO, OBJ_ITEM, OBJ_CAPPY, OBJ_BOUNCY],
    },

    # 18: stage clear [$0F]
    18: {
        'bg': _pad8([
            (0xF4FBFF, 0x80D4FF, 0x2484E8, 0x101C48),
            (0xFFFDF0, 0xFFE838, 0xE87808, 0x241008),
            (0xFFF8FC, 0xFFA8DC, 0xE05090, 0x180820),
            (0xE8FCE0, 0x70E050, 0x1C8828, 0x0C2810),
        ]),
        'obj': GAMEPLAY_OBJ,
    },
    # 19: AIR HOCKEY ($17), one palette over the whole screen (its tiles share numbers with the blocks): sky blue
    # GOAL banner, blue 1UP badges, navy outlines. BG1 to BG4: Kirby and the UFO on the POINT panels (bonus.py).
    19: {
        'bg': [
            GOAL_BG,
            (GOAL_BG[1], OBJ_KIRBY[0], OBJ_KIRBY[1], OBJ_KIRBY[3]),
            (GOAL_BG[0], OBJ_KIRBY[0], OBJ_KIRBY[1], OBJ_KIRBY[3]),
            (GOAL_BG[0], OBJ_UFO[0], OBJ_UFO[1], OBJ_UFO[3]),
            (GOAL_BG[0], 0xFFF0A0, OBJ_UFO[1], OBJ_UFO[3]),     # his cream feet
        ] + [GOAL_BG] * 3,
        'obj': GAMEPLAY_OBJ[:3] + [OBJ_UFO, GAMEPLAY_OBJ[4], OBJ_KIRBY, GOAL_WORDS_OBJ, OBJ_WARP_SPLIT],
    },
    # 31: UP CLOUD ($18): the same blues. BG5 and BG7: the score bar's star and Kirby.
    31: {
        'bg': [GOAL_BG] * 5 + [
            GOAL_BG[:1] + (0xFFE838, 0xE88008, 0x241008),
            GOAL_BG,
            GOAL_BG[:1] + (0xFFA8DC, 0xE05090, 0x180820),
        ],
        'obj': GAMEPLAY_OBJ[:5] + [OBJ_KIRBY, GOAL_WORDS_OBJ, OBJ_WARP_SPLIT],   # bonus.py
    },
    # 20: the UP/DOWN bonus game ($19), colored by tile (build_bonus19_lut): machine in rust and peach, each
    # symbol in its own colors. In the reel boxes a symbol's body is white (index 0) on the box's shades, so index 0
    # is the body there; on the prize panel the icons are lines on the paper.
    20: {
        'bg': _pad8([
            BONUS19_MACHINE,
            (0xFFA8DC,) + BONUS19_MACHINE[1:],               # Kirby in a reel box
            (0xFFE838,) + BONUS19_MACHINE[1:],               # star in a reel box
            (0xF4B070,) + BONUS19_MACHINE[1:],               # Waddle Dee in a reel box
            (BONUS19_MACHINE[0], 0xFF84C4, 0xD84890, BONUS19_MACHINE[3]),   # Kirby on the panel
            (BONUS19_MACHINE[0], 0xF8C830, 0xE07808, BONUS19_MACHINE[3]),   # star on the panel
            (BONUS19_MACHINE[0], 0xF0A868, 0xC05820, BONUS19_MACHINE[3]),   # Waddle Dee on the panel
            # Kirby in the score bar (the star: BG5) and in the star catcher's ring, so with the ring's ink
            (BONUS19_MACHINE[0], 0xFFA8DC, 0xE05090, BONUS19_MACHINE[3]),
        ]),
        # OBJ5: Kirby in the star catcher's ring; OBJ7: the ring's peach and rust beside him (bonus.py RING_RIM)
        'obj': GAMEPLAY_OBJ[:5] + [OBJ_KIRBY, OBJ_BOSS, (*BONUS19_MACHINE[1:3], 0, BONUS19_MACHINE[3])],
    },
    # 24: the brick-wall bonus game ($1A): theme 20's palettes (build.py pal_alias), BG0 only.
    24: None,
    # 21: the hidden ending ($0D, $0E): sky, cloud and the seaside in blues, the sprites by hidden_ending.py.
    21: {
        'bg': _pad8([HIDDEN_ENDING_BG]),
        'obj': [
            OBJ_KIRBY,
            (HIDDEN_ENDING_BG[0], HIDDEN_ENDING_BG[1], 0, HIDDEN_ENDING_BG[3]),    # the box over Dedede's picture
            OBJ_STAR,
            OBJ_WADDLE,                                     # the letters' gold
            (0xC0E8FF,) * 4,                                # dust, lighter than the sky
            (OBJ_STAR[0], HIDDEN_ENDING_BG[1], 0, OBJ_STAR[3]),     # the Warp Star behind the cloud's edge
            OBJ_KIRBY,                                      # for his bank-1 sprites: a tag can't be 0
            OBJ_KIRBY,
        ],
    },
    # 23: Game Over ($27): the scene's blue, Kirby in his own pinks and the cursor star in the other stars'
    # yellow (gameover.py), and OBJ7 for the overlay pixels (OBP0 $D0 order: raw 1, raw 2, -, raw 3).
    23: {
        'bg': _pad8(gameover.bg_palettes((0xF4FBFF, 0x88D4FF, 0x247CE0, 0x101C48), OBJ_STAR[0])),
        'obj': GAMEPLAY_OBJ[:7] + [tuple(gameover.COLORS[n] for n in gameover.OVERLAY[:2])
                                   + (0, gameover.COLORS[gameover.OVERLAY[2]])],
    },
    22: {
        'bg': _pad8([
            (0xF8FCFF, 0x88C8FF, 0x2060C8, 0x101840),
            (0xFFFDF0, 0xFFE840, 0xE07808, 0x241008),
            (0xFFF8FC, 0xFFA8DC, 0xE05090, 0x180820),
            (0xF8FCFF, 0xB0C0D8, 0x506080, 0x101828),
        ]),
        'obj': GAMEPLAY_OBJ,
    },
}


def build_title_b1_tiles(overlays=True):
    """Bank-1 tiles for the title: the DX mark ($A0..$A7), window cells recolored inside the
    original drawing, the O's cells without the drawn Kirby, and the O's sprite poses (title.py).
    """
    tiles = title.dx_tiles()
    tiles += sorted(title.window()[1].items())
    tiles += sorted(title.swap()[1].items())
    tiles += sorted(title.obj_tiles().items())
    if overlays:
        tiles += build_overlays()[0][2]
    addrs = [a for a, _ in tiles]
    assert len(addrs) == len(set(addrs)), "title bank-1 tiles overlap"
    return tiles


worldmap.PALETTES = THEMES[2]['bg']

# 15: the ending's map art ($10), the world map's islands in the world map's colors.
ENDING_ART_SNAP = 'ending_ending_art'
THEMES[15] = {
    'bg': THEMES[2]['bg'],
    'obj': GAMEPLAY_OBJ[:5] + [THEMES_MAP_FORTRESS_OBJ] + GAMEPLAY_OBJ[6:],
}

# 16: the ending and the credits ($11, $12): sky, greenery, Dedede's castle, the ground.
THEMES[16] = {
    'bg': _pad8([
        (0xF8FCFF, 0xC8E4FF, 0x98C8F0, 0x203060),
        (0xF8FCFF, 0xB8F0A0, 0x48B048, 0x183018),
        (0xF8FCFF, 0xF0D8B0, 0xB07848, 0x302010),
        (0xF8FCFF, 0xC0F0A8, 0x70C860, 0x204020),
    ]),
    'obj': GAMEPLAY_OBJ,
}

# 17: the star field after the credits and THE END ($13, $14): a night sky. BG1 and BG2 have Kirby's pinks
# where his back shows between the letters, and OBJ7 has the sky's navy (ending.py).
NIGHT = 0x283880
THEMES[17] = {
    'bg': _pad8([
        (0xFFFFFF, 0xB8C8F0, NIGHT, 0x080818),
        (0xFFFFFF, OBJ_KIRBY[1], NIGHT, 0x080818),
        (0xFFFFFF, OBJ_KIRBY[0], NIGHT, 0x080818),
    ]),
    'obj': GAMEPLAY_OBJ[:5] + [award.obj_palettes()[2], GAMEPLAY_OBJ[6], (NIGHT,) * 4],
}


def build_end_art_b1_tiles():
    return build_overlays()[15][2]


def build_ending_art_attrs():
    """The ending's map art ($10): worldmap.py's islands on the art's own snapshot."""
    return worldmap.attrs(ENDING_ART_SNAP)


def build_ending_attrs():
    """The ending scene ($11, $12) by band: clouds (rows 0..4), Dedede's castle (rows 5..11,
    columns 6..13), greenery and columns (rows 5..11 elsewhere and the far part, columns 20..31),
    the ground (rows 12..17)."""
    g = _grid(0)
    _fill(g, 5, 12, 0, 32, 1)
    _fill(g, 5, 12, 6, 14, 2)
    _fill(g, 12, 18, 0, 32, 3)
    return g


def build_the_end_win_attrs():
    """THE END's window: the cells where Kirby's back shows (ending.BACK_CELLS), the rest BG0."""
    g = _grid(0)
    for (r, c), attr in ending.BACK_CELLS.items():
        g[r][c] = attr
    return g


# Per-stage OBJ palettes for figures the shared ones don't cover (objects.py tags each one). OBJ7 is otherwise the
# Warp Star's; while it needs that one in these stages, warp_star.asm WarpGold loads its colors.
OBJ_LEAVES = (0xF4ECC8, 0x30A040, 0x0C6020, 0x2C1808)   # cream trunk, leaf green, bark brown
OBJ_WHISPY_SMALL = (0xD89C44, 0x844C14, 0x0C6020, 0x2C1808)   # light brown trunk, dark brown edges
OBJ_GLUNK = (OBJ_WADDLE[0], OBJ_ITEM[1], 0, OBJ_ITEM[3])      # orange spikes over the green body
OBJ_SPIKEY = (OBJ_STAR[0], OBJ_BOUNCY[1], 0, OBJ_STAR[3])     # the feet red, the face yellow (spikey_b1_tiles)
STAGE_OBJ = {
    2: {7: OBJ_GLUNK},
    3: {3: OBJ_STONE},
    4: {3: OBJ_STONE},
    5: {3: OBJ_ROCKY_BROWN},
    7: {7: OBJ_SPIKEY},
    8: {3: OBJ_STONE, 5: OBJ_LEAVES, 7: OBJ_WHISPY_SMALL},
    9: {3: OBJ_STONE, 7: OBJ_BOUNCY},
    10: {3: OBJ_STONE, 7: OBJ_BOUNCY},
    11: {3: OBJ_STONE, 6: OBJ_UFO, 7: OBJ_BOUNCY},      # King Dedede is in the arena alone, with a set of its own
}

# The rounds with an enemy in OBJ7, who can be out while the star flies: WarpGold takes this palette instead, which
# nothing in the round wears. 2-1 has none like that, so RoundPalette goes by who is out there (0). Beaten Whispy
# still flickers in OBJ7 as the star leaves his arena.
ARENA = 0x0A + 1        # the arenas' round (common.inc ARENA_ROUND)
WARP_ROUND_PAL = {(2, 1): 0, (7, 1): 5, (7, 2): 5, (8, 4): 3, (8, ARENA): 5, (9, 1): 5, (10, 2): 5, (11, 1): 5}

# The paddles' white is the playfield's own color, as on the Game Boy, so the score popups and
# sprite text that share their palette show no box over the field.
for _tid in range(3, 14):
    _field = THEMES[_tid]['bg'][0][0]
    THEMES[_tid]['obj'] = ([GAMEPLAY_OBJ[0], (_field,) + OBJ_PADDLE[1:]] + GAMEPLAY_OBJ[2:6]
                           + [BOSS_OBJ[_tid - 2]] + GAMEPLAY_OBJ[7:])
    for _slot, _pal in STAGE_OBJ.get(_tid - 2, {}).items():
        THEMES[_tid]['obj'][_slot] = _pal


def build_arena_lut():
    """The boss arenas load their own tiles over the rounds' and some bosses redraw BG tiles while
    they fight (stage 3's big face), so in an arena only the tiles every arena keeps from the rounds
    (blank, spikes, the portrait) keep their round colors; every other tile takes the playfield
    palette (walls $40..$5F the wall palette), and none uses a bank-1 copy but the portrait's."""
    base = build_gameplay_bg_lut()
    lut = bytearray(1 if 0x40 <= t < 0x60 else 0 for t in range(256))
    for t in (0x00, 0x04, 0x05, 0x06, 0x07, *range(0x80, 0x84), *range(0x8C, 0x90)):
        lut[t] = base[t]
    return bytes(lut)


# Stage 8's boss is a tree: its trunk in the bark-colored wall palette. The arena swaps in a set for its
# canopy: the leaves over it dark green, with the bark's outline, in BG3, and the shadow under them black
# in BG2 (both free in arenas); the grass tufts light green in BG0, which draws nothing else with that color.
TREE_TRUNK = (*range(0xA0, 0xAE), 0xB1, 0xB2, 0x99, 0x9A)
TREE_LEAVES = (0x9F, 0x90, 0x91, 0x92, 0x93, 0x95, 0x96)
TREE_SHADOW = range(0x30, 0x36)
SHADOW = 0x100C14


# The right wall's top block reaches into two cells of leaves: with its white, tan and brown they'd be five colors.
# The cells take the wall's palette, and two overlay sprites (OBJ4, free in this arena) put the leaves back.
CORNER_TILES = (0x9B, 0x9C)
CORNER_OBJ = 4
SCORE_BAR = 8


def arena8_corner():
    """-> [((row, col), 16-byte sprite tile)]: the leaves' pixels (index 1 reached from the open leaves
    without crossing the outline) in the two corner cells of the stage 8 arena snapshot."""
    snap = snapshot('arena-s08')
    m, vram = snap['map'], bytes.fromhex(snap['vram_8000'])
    shade = {(r * 8 + y, c * 8 + x): v for r in range(4) for c in range(32)
             for y, row in enumerate(gbtile.decode(gbtile.bg_tile(vram, m[r][c]))) for x, v in enumerate(row)}
    leaves = gbtile.flood({(2, 80)}, lambda p: shade.get(p) == 1)

    out = []
    for r in range(4):
        for c in range(32):
            if m[r][c] in CORNER_TILES:
                g = [[1 if (r * 8 + y, c * 8 + x) in leaves else 0 for x in range(8)] for y in range(8)]
                out.append(((r, c), gbtile.encode(g)))

    assert len(out) == 2, out
    return out


# The copy ability's picture in the portrait's place ($8C-$8F) comes from bank-1 copies in BG4 (yellow, orange, dark
# brown), its figure's three shades remapped. The index is the byte at offset 6 of tile $8C minus $80, which the
# engine knows it by.
ABILITY_NEEDLE = 0
ABILITY_SRC = {0: 0x5A01, 1: 0x5901, 2: 0x5B01, 3: 0x5801}       # needle, flame, stone, spark
ABILITY_REMAP = {0: {1: 1, 2: 2, 3: 3}, 1: {1: 1, 2: 1, 3: 2}, 2: {1: 1, 2: 2, 3: 3}, 3: {1: 1, 2: 2, 3: 1}}
ABILITY_ATTR = 4 | 0x08


def ability_b1_tiles(rom):
    """-> {index: [(vaddr, 16 bytes)] for tiles $8C-$8F}."""
    out = {}
    for idx, base in ABILITY_SRC.items():
        o = 4 * 0x4000 + base - 0x4000 + 0xC * 16
        g = [[0] * 16 for _ in range(16)]
        for k in range(4):
            t = gbtile.decode(rom[o + k * 16:o + k * 16 + 16])
            for y in range(8):
                for x in range(8):
                    g[(k // 2) * 8 + y][(k % 2) * 8 + x] = t[y][x]

        assert rom[o + 6] == 0x80 | idx and rom[o] == rom[o + 1] == 0xFF, idx
        ring = {(y, x) for y in range(16) for x in range(16)
                if y in (0, 15) or x in (0, 15) or (y in (1, 14) and x in (1, 14))}
        for y in range(16):
            for x in range(16):
                if (y, x) not in ring and g[y][x]:
                    g[y][x] = ABILITY_REMAP[idx][g[y][x]]
        out[idx] = [(0x88C0 + k * 16, gbtile.encode([row[(k % 2) * 8:(k % 2) * 8 + 8]
                                                       for row in g[(k // 2) * 8:(k // 2) * 8 + 8]]))
                    for k in range(4)]

    return out


def build_arena8_lut():
    lut = bytearray(build_arena_lut())
    for t in TREE_TRUNK:
        lut[t] = 1
    for t in TREE_SHADOW:
        lut[t] = 2
    for t in TREE_LEAVES:
        lut[t] = 3
    for t in CORNER_TILES:
        lut[t] = 1
    return bytes(lut)


def arena8_theme():
    """Stage 8's theme (10) with the canopy's palettes and the corner overlay's leaves."""
    t = THEMES[10]
    bg = list(t['bg'])
    field, tuft, leaves = bg[0][0], bg[2][1], bg[2][2]
    bg[0] = (field, tuft) + bg[0][2:]
    bg[2] = (field, SHADOW, SHADOW, SHADOW)
    bg[3] = (field, leaves, SHADOW, bg[1][3])
    obj = list(t['obj'])
    obj[CORNER_OBJ] = (leaves,) * 4
    return dict(t, bg=bg, obj=obj)


def arena8_overlay():
    """-> (entries (y, x, tile, attr) in the BG layer, [(vaddr, 16 bytes)]) for the corner.
    The arena is drawn SCORE_BAR lines lower than its place in the map, below the score bar."""
    used = {a for a, _ in build_gameplay_b1_tiles(corner=False)} | {a for a, _, _ in build_face_table()}
    corner = arena8_corner()
    ids = _free_obj_ids(used, build_arena_spr_table(), len(corner))
    return ([(r * 8 + SCORE_BAR, c * 8, i, CORNER_OBJ | 0x08) for ((r, c), _), i in zip(corner, ids)],
            [(0x8000 + i * 16, raw) for (_, raw), i in zip(corner, ids)])


def build_arena_spr_table():
    """In an arena every sprite tile the arena loads is the boss's (OBJ6, the stage's boss)."""
    t = bytearray(build_gameplay_spr_table(stage=True))
    for i in gameplay.arena_sprites() - set(LITTLE_STARS):
        t[i] = 6
    return bytes(t)


# Stage 3's Big Kabu ($90..$9F, 4x4 cells) in the small Kabu's sand and browns. His rim cells share the backdrop's
# white and light blue, so they come from bank-1 copies with the face's lights at 2 and its darks at 3; the four inner
# cells hold only the face and keep the game's tiles, with a tan for the shading.
KABU_FACE = range(0x90, 0xA0)
KABU_FACE_BG = 3
KABU_RIM_BG = 2
KABU_INNER = (0x95, 0x96, 0x99, 0x9A)
KABU_TILES = 0x1B * 0x4000 + 0x4A01 - 0x4000     # the face as the arena loads it ($1B:$4A01)
KABU_SAND, KABU_TAN = 0xF4ECDC, 0xE0CCAC
KABU_B1_BANK, KABU_B1_ADDR = 0x1E, 0x7600


def kabu_b1_tiles(rom):
    """The 16 face tiles for bank 1 ($8900): the rim cells re-indexed for BG2, the inner ones as they are."""
    g = [[0] * 32 for _ in range(32)]
    for k in range(16):
        t = gbtile.decode(rom[KABU_TILES + k * 16:KABU_TILES + k * 16 + 16])
        for y in range(8):
            for x in range(8):
                g[(k // 4) * 8 + y][(k % 4) * 8 + x] = t[y][x]

    inside = {(y, x) for y in range(32) for x in range(32) if g[y][x] != 3}
    # the backdrop: reached from the edge, not crossing the outline
    out = gbtile.flood({(y, x) for y, x in inside if y in (0, 31) or x in (0, 31)}, inside.__contains__)

    data = b''
    for k in range(16):
        r, c = divmod(k, 4)
        cell = [[g[r * 8 + y][c * 8 + x] for x in range(8)] for y in range(8)]
        if 0x90 + k not in KABU_INNER:
            cell = [[v if (r * 8 + y, c * 8 + x) in out or v == 3 else (2 if v < 2 else 3)
                     for x, v in enumerate(row)] for y, row in enumerate(cell)]
        else:
            assert not any((r * 8 + y, c * 8 + x) in out for y in range(8) for x in range(8))
        data += gbtile.encode(cell)

    return data


def build_arena3_lut():
    lut = bytearray(build_arena_lut())
    for t in KABU_FACE:
        lut[t] = KABU_FACE_BG if t in KABU_INNER else KABU_RIM_BG | 0x08
    return bytes(lut)


def arena3_theme():
    """Stage 3's theme (5) with Big Kabu's rim cells in BG2 and the face inside them in BG3."""
    t = THEMES[5]
    kabu = BOSS_OBJ[3]
    bg = list(t['bg'])
    bg[KABU_RIM_BG] = (bg[0][0], bg[0][1], KABU_SAND, kabu[3])
    bg[KABU_FACE_BG] = (KABU_SAND, KABU_TAN, kabu[1], kabu[3])
    return dict(t, bg=bg)


# Stage 11's arena has a set of its own: Dedede's tiles take one of five pairs of colors with navy lines (dedede.py),
# in OBJ3 to OBJ7. What wears those in the rounds never comes here.
DEDEDE_PAL_BANK, DEDEDE_PAL_ADDR = 0x1E, 0x7A00
DEDEDE_BLASTER = 0x7C80          # a palette blaster beside it (BlastPalBank0)
DEDEDE_TILE_BANK, DEDEDE_TILE_ADDR = 0x04, 0x6700


def arena11_theme():
    import dedede
    t = THEMES[13]
    obj = list(t['obj'])
    for (a, b), n in dedede.PAIRS.items():
        obj[n] = (a, b, 0, dedede.NAVY)
    assert obj[6] == BOSS_OBJ[11]
    return dict(t, obj=obj)


# The palette sets of the arenas that have none otherwise: bank -> (address, stage); each bank has a palette
# blaster at DEDEDE_BLASTER.
ARENA_SETS = {0x1C: ((0x7100, 1), (0x7380, 2), (0x7600, 4), (0x7880, 5), (0x7CD0, 6)),
              0x16: ((0x7380, 7), (0x7600, 9), (0x7880, 10))}

# A boss with two hits or less left flickers to a flat gray on the Game Boy: here to OBJ7, his darker shade alone
# (hooks.asm). Dedede needs every slot, so his is white and blue. Stage 5 has two bosses, and there the flicker sets
# the bits of 5: Mr. Shine (OBJ6) goes to OBJ7, Mr. Bright (OBJ4) to OBJ5.
ARENA_BLINK = 7
BRIGHT_BLINK = 5


def arena_theme(stage):
    t = {3: arena3_theme, 8: arena8_theme, 11: arena11_theme}.get(stage, lambda: THEMES[stage + 2])()
    obj = list(t['obj'])
    if stage == 5:
        obj[4] = OBJ_WADDLE     # Mr. Bright's flames; in the rounds it's the item boxes' coral
    if stage != 11:
        _, shade, _, line = OBJ_PADDLE if stage == 7 else BOSS_OBJ[stage]      # Kracko Jr.'s blue
        obj[ARENA_BLINK] = (shade, shade, 0, line)
    if stage == 5:
        obj[BRIGHT_BLINK] = (OBJ_WADDLE[1], OBJ_WADDLE[1], 0, OBJ_WADDLE[3])
    return dict(t, obj=obj)


# Stage 11's intro: King Dedede in four pairs of colors (dedede_intro.py). OBJ4 and OBJ5 show nothing else there, OBJ7
# is his own, and OBJ6 he shares with the lower half of the bomb's box.
INTRO11_PAL_ADDR = 0x7CD0
INTRO11_TILE_ADDR = 0x7000
GAMEOVER_TILE_ADDR = 0x7280      # Game Over's bank-1 tiles, in DEDEDE_TILE_BANK after the intro's


def _intro11_theme():
    import dedede_intro
    obj = GAMEPLAY_OBJ[:3] + [OBJ_BRONTO] + [None] * 4      # OBJ3: the bomb's box
    for (a, b), n in dedede_intro.PAIRS.items():
        obj[n] = (a, b, 0, dedede_intro.LINE)
    return dict(THEMES[14], obj=obj)


THEMES[27] = _intro11_theme()

# The intros of stage 5 (its brown stone), of 6, 7, 8 and 10 (Waddle Dee, burnt Kirby, Captain Stitch) and of 2 and 4
# (intros.py). OBJ7 is the paddle's where one shows.
THEMES[29] = dict(
    THEMES[14],
    obj=THEMES[14]['obj'][:3] + [OBJ_ROCKY_BROWN] + THEMES[14]['obj'][4:7] + [OBJ_PADDLE],
)
THEMES[30] = dict(
    THEMES[14],
    obj=THEMES[14]['obj'][:3] + [OBJ_WADDLE, OBJ_BRONTO, OBJ_BURNT, OBJ_CAPPY, OBJ_PADDLE],
)
THEMES[32] = dict(THEMES[14], obj=THEMES[14]['obj'][:7] + [OBJ_PADDLE])

# The border line parade (parade.py). BG3 is the box's white and the trumpet's shade.
THEME_PARADE = 28
THEMES[THEME_PARADE] = dict(
    THEMES[14],
    bg=THEMES[14]['bg'][:3] + [THEMES[14]['bg'][2][:1] + OBJ_TRUMPET[1:2] * 3] + THEMES[14]['bg'][4:],
    obj=[OBJ_KIRBY, OBJ_TRUMPET] + GAMEPLAY_OBJ[2:7] + [OBJ_BOUNCY],
)


# Poppy Bros. Sr.'s legs and shoes (the bottom row of tiles) are the gold star's yellow, like Poppy Bros. Jr.'s; Mr.
# Bright, stage 5's other boss, has OBJ4.
SR_FEET = (0xA5, 0xB0, 0xB1, 0xB2, 0xB4)
MR_BRIGHT = (*range(0x90, 0x95), *range(0x98, 0xA5), 0xA8, 0xA9, *range(0xAB, 0xB1), 0xB5, 0xB6, 0xC0)


def build_arena4_spr_table():
    t = bytearray(build_arena_spr_table())
    for i in SR_FEET:
        t[i] = 2
    return bytes(t)


def build_arena5_spr_table():
    t = bytearray(build_arena_spr_table())
    for i in MR_BRIGHT:
        t[i] = 4
    return bytes(t)


# =============================================================================
# Overlay sprites (engine: OverlayDraw)
# =============================================================================

OV_POSE = 0x04
OV_SPARE = 0x10         # times the game's last sprites that show nothing on this screen: the list takes their slots
THEME_RING = 24         # the star catcher's ring (bonus.py)
# The tail pass places these themes' sprites (engine: ThemeOverlay): in VBlank they'd hold up the DMA.
# Game Over's list reads VRAM, so it stays there.
TAIL_OVERLAYS = (0, 1, 2, 15, THEME_RING, 25)


def _free_obj_ids(used, spr, n):
    """Sprite tile ids whose bank-1 slot is free and that the sprite table never sends to bank 1: there a game
    sprite with that number would show the overlay's picture."""
    ids = [i for i in range(0x100) if 0x8000 + i * 16 not in used and not spr[i] & 0x08]
    assert len(ids) >= n, 'no room for overlay tiles'
    return ids[:n]


def build_overlays():
    """-> {theme: (flags, [(y, x, tile, attr)], [(vaddr, 16 bytes)])}."""
    out = {}
    spr = build_title_spr_table()
    used = {a for a, _ in build_title_b1_tiles(overlays=False)}
    slide = title.slide_overlay()
    ids = _free_obj_ids(used, spr, len(slide))
    out[0] = (0, [(y, x, i, (spr[t] & 0x07) | 0x08)
               for (y, x, t, _), i in zip(slide, ids)],
              [(0x8000 + i * 16, raw) for (_, _, _, raw), i in zip(slide, ids)])

    spr = build_file_sel_spr_table()
    used = {a for a, _ in build_file_select_b1_tiles(overlays=False)}
    ov = filesel.overlays()
    ids = _free_obj_ids(used, spr, len(ov))
    out[1] = (0, [(r * 8, c * 8, i, 7 | 0x08) for ((r, c), _), i in zip(ov, ids)],
              [(0x8000 + i * 16, raw) for (_, raw), i in zip(ov, ids)])

    # World map: the fortress where it crosses a neighbor island's cells (OBJ5), and the sign's edge over the sun's
    # (OBJ7).
    spr = build_world_map_spr_table()
    used = {a for a, _ in build_world_map_b1_tiles(overlays=False)}
    ov = ([(rc, gbtile.encode(g), 5) for rc, g in worldmap.fortress_overlays()]
          + [(rc, gbtile.encode(g), 7) for rc, g in worldmap.sign_overlays()])
    ids = _free_obj_ids(used, spr, len(ov))
    out[2] = (0, [(r * 8, c * 8, i, pal | 0x08) for ((r, c), _, pal), i in zip(ov, ids)],
              [(0x8000 + i * 16, raw) for (_, raw, _), i in zip(ov, ids)])

    # The ending's map art: the same fortress overlays on its own snapshot (OBJ5).
    ov = [(rc, gbtile.encode(g)) for rc, g in worldmap.fortress_overlays(ENDING_ART_SNAP)]
    ids = _free_obj_ids(set(), build_end_art_spr_table(), len(ov))
    out[15] = (0, [(r * 8, c * 8, i, 5 | 0x08) for ((r, c), _), i in zip(ov, ids)],
               [(0x8000 + i * 16, raw) for (_, raw), i in zip(ov, ids)])

    # Game Over: Kirby's overlays for the CONTINUE pose, and for the END pose while his eye's cell holds another tile
    # (OV_POSE).
    spr = build_gameplay_spr_table()
    attrs, bank1, ov, _ = gameover.design()
    bank1_end, ov_end, _ = gameover.design_end(attrs)
    keep = [o for o in ov if o[0] not in {c for c, _ in ov_end}]
    raws = sorted({raw for _, raw in ov + ov_end})
    ids = dict(zip(raws, _free_obj_ids(set(bank1) | set(bank1_end), spr, len(raws))))
    entries = lambda lst: [(r * 8, c * 8, ids[raw], 7 | 0x08) for (r, c), raw in lst]
    m, _ = gameover.load()
    r, c = ov_end[0][0]
    pose = (0x9800 + r * 32 + c, m[r][c], entries(keep + ov_end))
    out[23] = (OV_POSE, entries(ov), [(0x8000 + i * 16, raw) for raw, i in ids.items()], pose)

    out[THEME_RING] = (0, bonus.ring_overlay(), [])

    # HI-SCORE AWARD: Kirby's pixels (OBJ7) and the wand's star (OBJ3). The star comes first, in the two highest
    # slots, which AwardSwap takes over.
    _, bank1, ov, _, labels = award.design()
    ov = ([(o, award.STAR_OBJ) for o in award.star_sprites(labels)]
          + [(o, award.OVERLAY_OBJ) for o in sorted(ov, key=lambda o: o[:2] in award.SWAP_WINDOWS)])
    _, vram = award.load()
    fig, _ = award.figure_tiles(vram)
    spr = list(award.spr_table(vram))
    ids = _free_obj_ids(set(bank1) | {0x8000 + t * 16 for t in (*fig, *award.bubble_tiles(vram))}, spr, len(ov))
    entries = [(y, x, i, pal | 0x08) for ((y, x, _), pal), i in zip(ov, ids)]
    shown = len(entries) - len(award.SWAP_WINDOWS)

    # Kirby's pose comes from the ending, with four navy sprites (ending.py) that this screen has no use for.
    out[25] = (4 * OV_SPARE, entries[:shown], [(0x8000 + i * 16, raw) for ((_, _, raw), _), i in zip(ov, ids)])
    out['award swap'] = entries[shown:]
    return out


def build_game_over_b1_tiles():
    attrs, bank1, _, misfits = gameover.design()
    bank1_end, _, misfits_end = gameover.design_end(attrs)
    assert not misfits and not misfits_end, misfits + misfits_end
    return sorted(bank1.items()) + sorted(bank1_end.items()) + build_overlays()[23][2]


def build_title_swap():
    """(map addr, tile, attr) entries TitleKirbySwap writes once the sprite Kirby is up."""
    return title.swap()[0]


def build_title_stamps():
    """Stamp $A0..$A7 onto the title's window map ($9C00) in title.DX_CELLS, row by row."""
    return [(0x9C00 + r * 32 + c, 0xA0 + i) for i, (r, c) in enumerate(title.DX_CELLS)]


def build_file_select_b1_tiles(overlays=True):
    """Column 15 (rows 4..9), where FILE 3's card meets the CLEAR SCORE sign, for BG3: the card's royal blue at 1, the
    sign's brown at 2, and the lighter shades white, which overlay sprites draw; then the card's Kirby."""
    tiles = []
    for vaddr, g in filesel.column_cells():
        out = [[0] * 8 for _ in range(8)]
        for y in range(8):
            for x in range(8):
                v = g[y][x]
                if v in (0, 3):
                    out[y][x] = v
                elif x <= 3:
                    out[y][x] = 1 if v == 2 else 0
                else:
                    out[y][x] = 2 if v == 2 else 0
        tiles.append((vaddr, gbtile.encode(out)))

    tiles += filesel.kirby_tiles()
    if overlays:
        tiles += build_overlays()[1][2]
    return tiles


def build_world_map_b1_tiles(overlays=True):
    """The flying Kirby's tiles that also show his Warp Star, for OBJ_WARP_SPLIT."""
    tiles = []
    vram = bytes.fromhex(snapshot('world_map')['vram_8000'])

    def split(tid, is_kirby):
        """His pixels (is_kirby(x, y)) go to 1, the star's to 2."""
        g = gbtile.decode(gbtile.obj_tile(vram, tid))
        tiles.append((0x8000 + tid * 16, gbtile.encode(
            [[v if v in (0, 3) else 1 if is_kirby(x, y) else 2 for x, v in enumerate(row)]
             for y, row in enumerate(g)])))

    first_column = (5, 4, 3, 3, 5, 6, 8, 8)                     # his face, by row
    split(0x74, lambda x, y: x >= first_column[y])
    split(0x75, lambda x, y: y < 6)                             # cheek, arm and foot over the star's edge
    split(0x79, lambda x, y: 2 <= y <= 6 and x >= 1)            # flying up or down: his head
    split(0x7B, lambda x, y: y in (2, 4) and x >= 6)            # his body's edge

    if overlays:
        tiles += build_overlays()[2][2]
    return tiles


def build_face_table():
    """[(vaddr, drawing, bank-1 copy)] for the white-faced blocks and their gray twins. The attract demos load other
    drawings at these numbers, so the engine only writes a copy over the drawing it was made from (FaceCheck)."""
    def unmap(raw, m):
        return gbtile.encode([[m.get(v, v) for v in row] for row in gbtile.decode(raw)])
    faces = gameplay.block_faces()[0]
    twins = gameplay.gray_tiles(gray_blocks())
    return ([(a, unmap(c, {1: 0}), c) for a, c in sorted(faces.items())]
            + [(a, unmap(c, {1: 2, 2: 1}), c) for a, c in sorted(twins.items())])


# Spikey's tiles as stage 7 loads them at $90-$97. The feet are the face's color 1 in the last three rows of the lower
# tiles.
SPIKEY_TILES = 0x19 * 0x4000 + 0x5E01 - 0x4000
SPIKEY_FEET_TILES = (0x93, 0x96, 0x97)
SPIKEY_FEET_ROWS = range(5, 8)
SPIKEY_FEET_COLOR = 2       # OBJ7's red (OBP1 sends color 2 to its second shade)


# Figures whose tiles need a fourth color (engine: ShoePass): a tagged tile comes from a bank-1 copy without some
# pixels, and a sprite over it, at OV_FIRST + (tile - OV_TILES), has those in OBJ7.
OV_TILES = 0x93
OV_COUNT = 0xAE - OV_TILES


def overlay_ids():
    """OV_COUNT free sprite tile ids in a row for the overlay sprites' bank-1 tiles."""
    used = ({a for a, _ in build_gameplay_b1_tiles(corner=False)} | {a for a, _ in arena8_overlay()[1]}
            | {a for a, _, _ in build_face_table()})
    own = {0x8000 + t * 16 for t in range(OV_TILES, OV_TILES + OV_COUNT)}
    assert not used & own
    used |= own
    ids = _free_obj_ids(used, build_gameplay_spr_table(stage=True), OV_COUNT)
    assert ids == list(range(ids[0], ids[0] + len(ids))), ids
    return ids


def spikey_feet_ids():
    return [overlay_ids()[t - OV_TILES] for t in SPIKEY_FEET_TILES]


def spikey_whole_ids():
    return [i + OV_COUNT for i in spikey_feet_ids()]


def spikey_b1_tiles(rom):
    """Stage 7's bank-1 tiles for Spikey: each lower tile without its feet at its own number, the feet alone in red at
    spikey_feet_ids() for ShoePass, and at spikey_whole_ids() the whole tile for OBJ7, for lines with no room for the
    feet's sprite: there the orange goes to the face's yellow, or to red on the feet."""
    out, wholes = [], []
    for t, i, whole in zip(SPIKEY_FEET_TILES, spikey_feet_ids(), spikey_whole_ids()):
        o = SPIKEY_TILES + (t - 0x90) * 16
        g = gbtile.decode(rom[o:o + 16])
        feet = {(y, x) for y in SPIKEY_FEET_ROWS for x in range(8) if g[y][x] == 1}
        assert feet, hex(t)
        out.append((0x8000 + t * 16, gbtile.encode([[0 if (y, x) in feet else g[y][x] for x in range(8)]
                                                      for y in range(8)])))
        out.append((0x8000 + i * 16, gbtile.encode([[SPIKEY_FEET_COLOR if (y, x) in feet else 0
                                                       for x in range(8)] for y in range(8)])))
        shade = lambda y: SPIKEY_FEET_COLOR if y in SPIKEY_FEET_ROWS else 1
        wholes.append((0x8000 + whole * 16, gbtile.encode([[shade(y) if v in (1, 2) else v for v in row]
                                                           for y, row in enumerate(g)])))

    # Blank tiles fill the gaps, so three GDMAs load them all.
    tiles, count = dict(out + wholes), SPIKEY_FEET_TILES[-1] - SPIKEY_FEET_TILES[0] + 1
    return [(v, tiles.get(v, bytes(16)))
            for first in (SPIKEY_FEET_TILES[0], spikey_feet_ids()[0], spikey_whole_ids()[0])
            for v in range(0x8000 + first * 16, 0x8000 + (first + count) * 16, 16)]


# The small Whispy Woods as stage 8 loads it at $90-$AF. The tiles of its middle row hold leaves and trunk, one color
# too many: they draw the leaves from bank-1 copies (OBJ5), and ShoePass puts the trunk over them (OBJ7).
WHISPY_TILES = 0x19 * 0x4000 + 0x7A01 - 0x4000
WHISPY_POSES = (0x6E41, 0x6E62, 0x6E83, 0x6EA4, 0x6EC5, 0x6EE6, 0x6F07, 0x6F28, 0x6F49, 0x6F6E)
WHISPY_MID = range(0x97, 0xAE)         # the tiles that can be in the middle row (ShoePass's range)
WHISPY_B1_BANK, WHISPY_B1_ADDR = 0x1E, 0x7700


def whispy_split(rom):
    """{tile: {(row, col): 'leaf' | 'trunk'}} for color 2 in the middle and lower rows: the trunk's inside its own
    columns, unless it joins the leaves above through color 2."""
    import objects
    split = {}
    for a in WHISPY_POSES:
        g, who = {}, {}
        o = objects._offset(0x18, a)
        while rom[o] != 0x80:
            y, x, t, at = rom[o:o + 4]
            px = gbtile.decode(rom[WHISPY_TILES + (t - 0x90) * 16:][:16])
            for r in range(8):
                for c in range(8):
                    cc = 7 - c if at & 0x20 else c
                    if px[r][cc]:
                        p = ((y + 12) % 256 + r, (x + 12) % 256 + c)
                        g[p], who[p] = px[r][cc], (t, r, cc)
            o += 4

        low = [x for (y, x), v in g.items() if y >= 16 and v == 1]
        lo, hi = min(low) - 1, max(low) + 1
        leaves = gbtile.flood({p for p, v in g.items() if p[0] < 8 and v == 2}, lambda p: g.get(p) == 2)
        for p, v in g.items():
            if v == 2 and p[0] >= 8:
                t, r, c = who[p]
                k = 'trunk' if lo <= p[1] <= hi and p not in leaves else 'leaf'
                assert split.setdefault(t, {}).setdefault((r, c), k) == k, (hex(t), r, c)

    return split


def whispy_mixed(rom):
    """The tiles with leaves and trunk both (objects.WHISPY_LEAVES)."""
    split = whispy_split(rom)
    out = []
    for t in WHISPY_MID:
        g = gbtile.decode(rom[WHISPY_TILES + (t - 0x90) * 16:][:16])
        kinds = set(split.get(t, {}).values()) | ({'trunk'} if any(1 in row for row in g) else set())
        if len(kinds) == 2:
            out.append(t)
    return out


def whispy_b1_tiles(rom):
    """Bank-1 data for stage 8's rounds (engine: WhispyLoad): $97..$AD without the trunk, then the trunk alone."""
    split, mixed = whispy_split(rom), whispy_mixed(rom)
    own, over = b'', b''
    for t in WHISPY_MID:
        raw = rom[WHISPY_TILES + (t - 0x90) * 16:][:16]
        if t not in mixed:
            own += raw
            over += bytes(16)
            continue
        g = gbtile.decode(raw)
        trunk = {(r, c) for r in range(8) for c in range(8)
                 if g[r][c] == 1 or g[r][c] == 2 and split[t][(r, c)] == 'trunk'}
        own += gbtile.encode([[0 if (r, c) in trunk else g[r][c] for c in range(8)] for r in range(8)])
        over += gbtile.encode([[g[r][c] if (r, c) in trunk else 0 for c in range(8)] for r in range(8)])

    return own + over


def build_warp_b1_tiles():
    """Bank-1 tiles for the stage clear and bonus screens, where Kirby also rides the Warp Star."""
    return sorted(gameplay.warp_tiles().items())


BALL_ID = 0x00              # the ball; its bank-1 copy is the one that blinks (objects.KIRBY_BLINK)
GLUNK_EYES_ID = 0x01        # the top row of Glunk's angry eyes (objects.EYES_POSES)


def ball_blink_tiles():
    """The ball's tile for bank 1 with its body in Kirby's second color."""
    vram = bytes.fromhex(gameplay.load(1)['rounds'][1]['tiles'])
    ball = gbtile.decode(gbtile.obj_tile(vram, BALL_ID))
    return [(0x8000 + BALL_ID * 16, gbtile.encode([[2 if v == 1 else v for v in row] for row in ball]))]


def glunk_eyes_tiles():
    return [(0x8000 + GLUNK_EYES_ID * 16, gbtile.encode([[1, 0, 0, 0, 0, 0, 0, 1]] + [[0] * 8] * 7))]


def build_gameplay_b1_tiles(corner=True):
    """Bank-1 tiles for every stage; the blocks' copies are in build_face_table."""
    tiles = ball_blink_tiles() + glunk_eyes_tiles()
    if corner:
        tiles += arena8_overlay()[1]
    return tiles + gameplay.hud_tiles() + build_warp_b1_tiles()


# Attribute maps (32x18) of the static screens

def _grid(default=0):
    return [[default] * 32 for _ in range(18)]


def _fill(g, r0, r1, c0, c1, val):
    for r in range(r0, r1):
        for c in range(c0, c1):
            g[r][c] = val


def build_intro_bg_attrs():
    """Intro cloud sky ($9800): sky blue and white clouds (BG0)."""
    return _grid(0)


def build_title_win_attrs():
    """Title window ($9C00): every cell's palette comes from title.window()."""
    return title.window()[0]


def build_file_select_attrs():
    """SELECT FILE. The frames of all three cards share BG0's blues, so FILE 1 and FILE 2 color only the insides."""
    g = _grid(0)
    _fill(g, 4, 9, 1, 5, 1)
    _fill(g, 4, 9, 6, 10, 2)
    _fill(g, 4, 10, 15, 16, 0x08 | 3)

    # the CLEAR SCORE sign
    _fill(g, 4, 11, 16, 20, 4)
    g[10][15] = 4

    # the hills behind the arches
    _fill(g, 12, 15, 0, 20, 7)
    # the floor
    _fill(g, 15, 18, 0, 20, 5)

    # the sign's pole, over the floor
    _fill(g, 11, 17, 17, 18, 4)
    # the IN arches
    _fill(g, 10, 17, 1, 5, 5)
    _fill(g, 10, 17, 6, 10, 5)
    _fill(g, 10, 17, 11, 15, 5)

    # the CLEAR label under the bomb; the cell at its left is floor
    _fill(g, 17, 18, 16, 20, 6)
    for r, c in filesel.kirby_cells():
        g[r][c] = 0x08 | 6
    return g


def build_world_map_attrs():
    """World map ($15): each island in its own palette wherever its drawing reaches (worldmap.py)."""
    return worldmap.map_attrs()


def build_game_over_attrs():
    """Game Over ($27): the scene in BG0, Kirby's cells in his own palettes (gameover.py)."""
    g = _grid(0)
    attrs, _, _, _ = gameover.design()
    for (r, c), a in attrs.items():
        g[r][c] = a
    return g


def build_border_line_attrs():
    """The stage intros and the parade: the box in the middle in BG2, the text and the curtains round it in BG4."""
    g = _grid(4)
    _fill(g, 4, 14, 2, 18, 2)
    return g


# Tile-id LUTs

def gray_blocks():
    """The gray twins that share a palette with their white-faced twin (elsewhere the palettes
    already tell them apart)."""
    lut = _gameplay_lut_base()
    return {t: v for t, v in gameplay.gray_twins().items() if lut[t] == lut[v[0]]}


def build_gameplay_bg_lut():
    lut = _gameplay_lut_base()
    for t in gameplay.block_faces()[1]:
        lut[t] |= 0x08  # white face moved to color 1 in bank 1
    for t in gray_blocks():
        lut[t] |= 0x08  # gray face moved to color 2 in bank 1
    return bytes(lut)


def _gameplay_lut_base():
    """The stages' BG palettes by tile, without the bank-1 bit of the blocks."""
    lut = [0] * 256
    for t in (0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E):
        lut[t] = 6  # spikes and bumpers
    for t in range(0x10, 0x14):
        lut[t] = 2  # blocks for one hit
    for t in range(0x14, 0x26):
        lut[t] = 3  # the others
    for t in range(0x26, 0x40):
        lut[t] = 4  # star block, switches
    for t in range(0x40, 0x60):
        lut[t] = 1  # side walls
    for t in range(0x60, 0x80):
        lut[t] = 7  # digits and text
    lut[0x6C] = 4 | 0x08  # the star icon
    lut[0x6D] = 5 | 0x08  # Kirby's icon
    for t in (0x80, 0x81, 0x82, 0x83):
        lut[t] = 5 | 0x08  # his portrait
    for t in range(0x84, 0xC0):
        lut[t] = 3  # the stage's own
    for t in range(0x8C, 0x90):
        lut[t] = ABILITY_ATTR   # the copy-ability picture in the portrait's place
    for t in range(0xC0, 0x100):
        lut[t] = 7  # letters
    for t in (0xCD, 0xCE):
        lut[t] = 3  # the smiling bumper's lower half, like the upper ($BD, $BE)
    return lut


def build_bonus19_lut():
    """UP DOWN by tile: the reels' symbols and the prize panel's, two rows of three or four tiles each."""
    t = bytearray(256)
    groups = {1: (range(0x30, 0x33), range(0x40, 0x43)),        # in the reels: Kirby
              3: (range(0x33, 0x36), range(0x43, 0x46)),        # Waddle Dee
              2: (range(0x36, 0x39), range(0x46, 0x49)),        # the star
              6: (range(0xD0, 0xD3), range(0xE0, 0xE3)),        # on the panel: Waddle Dee
              5: (range(0xD3, 0xD7), range(0xE3, 0xE7)),        # the star
              4: (range(0xD7, 0xDA), range(0xE7, 0xEA))}        # Kirby
    for pal, ranges in groups.items():
        for r in ranges:
            for i in r:
                t[i] = pal
    for i, cell in ((0x6D, 0), (0x6C, 12)):         # the score bar's Kirby and star
        t[i] = bonus.HUD_CELLS[cell]
    return bytes(t)


def build_hockey_win_attrs():
    """AIR HOCKEY's window: Kirby and the UFO on the POINT panels."""
    g = _grid(0)
    for (r, c), attr in bonus.PANEL_CELLS.items():
        g[r][c] = attr
    return g


def build_bonus_win_attrs():
    """The bonus games' window: the score bar's Kirby and star in their colors, as in the stages."""
    g = _grid(0)
    for c, attr in bonus.HUD_CELLS.items():
        g[0][c] = attr
    return g


# Sprite tables: tile -> attributes

def build_title_spr_table():
    """The title and its intro: Kirby, from bank 1 where title.obj_tiles() recolors a tile, the cloud and the stars."""
    t = [0] * 256
    for i in (0x01, 0x02, 0x03, 0x10, 0x11, 0x12, 0x13, 0x20, 0x21, 0x22, 0x23):
        t[i] = 2
    for i in list(range(0x88, 0x90)) + list(range(0x98, 0xA0)):
        t[i] = 1
    for vaddr in title.obj_tiles():
        t[(vaddr - 0x8000) // 16] |= 0x08
    return bytes(t)


def build_file_sel_spr_table():
    """SELECT FILE: Kirby, but for the bomb and what comes of it."""
    t = [0] * 256
    for i in (0x00, 0x01, 0x60, 0x61, *range(0x69, 0x6D)):
        t[i] = 1  # the bomb, and shrunk before it blows up
    for i in (0x50, 0x51, 0x52):
        t[i] = 2  # its explosion
    for i in (0x2A, 0x2B):
        t[i] = 3  # Kirby's shadow
    return bytes(t)


def build_world_map_spr_table():
    """The world map: Kirby, but for these. $5E and $5F, the flag going up, stay in his colors."""
    t = [0] * 256
    for i in (0x0C, 0x0D, 0x0F, 0x1C, 0x1D, 0x1E, 0x1F):
        t[i] = 1  # solar, moon and gear sparkles
    for i in (0x73, 0x76, 0x77, 0x78, 0x7A, 0x7C, 0x7D):
        t[i] = 1  # Warp Star tiles
    for i in (0x74, 0x75, 0x79, 0x7B):
        t[i] = 6 | 0x08  # bank-1 split Kirby + Warp Star
    for i in (0x08, 0x09, 0x0A, 0x0B, 0x2C, 0x2D, 0x2E):
        t[i] = 2  # aqua waterfall splash and white clouds
    for i in range(0x12, 0x1A):
        t[i] = 2  # top cloud/windmill (all 8 top frames)
    for i in range(0x22, 0x2A):
        t[i] = 2  # top cloud/windmill (all 8 bottom frames)
    for i in (0x01, 0x02, 0x03, 0x04, 0x10, 0x1A, 0x1B, 0x2A, 0x2B, 0x2F):
        t[i] = 3  # balloon flame, Whispy bee, Kabu
    for i in (0x11, 0x20, 0x21):
        t[i] = 4  # circus balloons
    for i in (*range(0x30, 0x3E), *range(0x40, 0x5E), 0x62):
        t[i] = 7  # the sign's text
    t[0x7F] = 1   # the stars out of a ring and round a new flag
    return bytes(t)


def build_border_spr_table():
    """The stage intros and the parade ($01..$0C): Kirby and the ball are OBJ0, and what else the cards draw
    has tags (intros.py, parade.py), but for the star paddle (OBJ7), the stars and the bursts (OBJ2), stone
    Kirby's puffs (OBJ1) and his chips (OBJ3), which other screens share."""
    t = [0] * 256
    for i in (0x01, 0x02, 0x09, 0x0B, 0x0C, 0x10, 0x11, 0x19, 0x1B, 0x1C):
        t[i] = 7  # the star paddle, as in play
    for i in (0x0A, 0x1A):
        t[i] = 2  # small stars
    for i in (*range(0x4B, 0x60), 0x6C, 0x6D):
        t[i] = 2  # big stars, bursts, the arrow under the ball
    t[0x4A] = 1   # the puffs where stone Kirby lands (cards 5 and 9)
    for i in (0x6E, 0x6F):
        t[i] = 3
    return bytes(t)


# The little stars out of broken star blocks and off the arenas' edges, and the ones turning in the arenas'
# side blocks: the same tiles in two colors, so their tags (objects.py) say which. An arena adds a tag's
# palette to the table's (engine: ColorSpritesFast), so the table has none here.
LITTLE_STARS = range(0xF9, 0xFE)


def build_gameplay_spr_table(stage=False):
    """Play, by ranges of tiles; objects.py tags what a range gets wrong. `stage`: the table of the stages' rounds
    alone, as the bonus, score and ending screens draw other things at some of these numbers."""
    t = [0] * 256
    for i in range(0x00, 0x20):
        t[i] = 1  # star paddles
    t[0x0A] = 2   # Warp Star sparkle
    t[0x1A] = 2   # Warp Star sparkle
    for i in (0x00, 0x07, 0x08, 0x17, 0x18):
        t[i] = 0  # the ball is Kirby rolled up (8x8 and 16x16)
    for i in range(0x40, 0x60):
        t[i] = 2  # Warp Star and star items
    t[0x42] = 0         # Kirby's head riding the Warp Star -> OBJ0
    for i in (0x41, 0x45):
        t[i] = 0x08 | SPLIT  # Kirby's part here; the engine adds the star's (WARP_SPLIT_ATTR)
    for i in range(0x60, 0x80):
        t[i] = 5  # power-up items
    for i in range(0x80, 0xA0):
        t[i] = 3  # Waddle Dee and orange enemies
    for i in range(0xA0, 0xC0):
        t[i] = 4  # Bronto Burt and orchid enemies
    for i in range(0xC0, 0x100):
        t[i] = 6  # bosses and Dedede

    if not stage:
        return bytes(t)

    for i in (0x04, 0x05, 0x14, 0x15):
        t[i] = 0  # the 16x16 Kirby of a timed bounce
    for i in (0x24, 0x25, 0x26, 0x27, 0x35, 0x36, 0x37, 0x4D, 0xFE, 0xFF):
        t[i] = 1  # score popup digits and their bar: the paddles' palette, white = playfield
    for i in (*range(0xD4, 0xDE), *range(0xE5, 0xF9), 0x4E, 0x4F):
        t[i] = 1  # sprite text (ROUND CLEAR, SCORE, NEXT ROUND!, PERFECT), the popups' 400 and 1500
    for i in (0xDE, 0xDF):
        t[i] = 1  # the shine across a hard block, in the field's white
    t[0x49] = 0   # Kirby's ability form in the demos, over his own $33
    for i in range(0x84, 0x8C):
        t[i] = 0  # his powers' tiles: Needle Kirby; objects.py tags the other powers
    for i in LITTLE_STARS:
        t[i] = 0
    return bytes(t)


def build_clear_spr_table():
    """The stage-clear screen ($0F) loads the same sprite tiles after every stage: Kirby's dance
    poses at $01-$08, $11-$18, $1B and $20-$7F, stars at $0A, $1A and $55-$58, and the Warp Star
    he rides away on ($40-$48, split marks as in play)."""
    t = bytearray(build_gameplay_spr_table())
    for i in (*range(0x01, 0x09), *range(0x11, 0x19), 0x1B, *range(0x60, 0x80)):
        t[i] = 0
    return bytes(t)


def build_rank_spr_table():
    """The hi-score ranking ($16), also the title's SELECT viewer: every sprite is Kirby (asleep,
    or walking along YOU GOT A HI-SCORE!) but the two O letters he walks over ($10/$11 outline,
    $39/$49 solid), which take the text's white and navy. No Warp Star here, so no split marks."""
    t = bytearray(256)
    for i in (0x10, 0x11, 0x39, 0x49):
        t[i] = 1
    return bytes(t)


def _ending_base():
    """SprGame without its Warp Star split marks: no ending screen rides the Warp Star."""
    return bytearray(v & ~SPLIT & ~0x08 for v in build_gameplay_spr_table())


def build_end_art_spr_table():
    """The ending's map art ($10): a dark figure with crossed-out eyes ($70-$7F, black on the Game
    Boy) leaves the fortress in a burst of white puffs ($60-$6F); OBJ5 is the fortress overlays'."""
    t = _ending_base()
    for i in range(0x60, 0x80):
        t[i] = 1
    return bytes(t)


def build_ending_spr_table():
    """The ending scene and the credits ($11, $12) load one set of tiles, nearly all Kirby's poses
    (on the castle, on the fountain): stars, water and the castle's burst are the exceptions."""
    t = bytearray(256)
    for i in (0x01, 0x03, 0x04, 0x05, 0x10, 0x11, 0x13, 0x14, 0x15, *range(0xB4, 0xBA)):
        t[i] = 2    # the stars and their bursts, in the gold star's palette
    for i in (0x0C, 0x0D, 0x1C, 0x1D, 0x1E, 0x1F, 0x8B, 0x8C, 0x6E, 0x6F, 0x7F):
        t[i] = 1    # the fountain's spray and jet
    return bytes(t)


def build_the_end_spr_table():
    """The star field and THE END ($13, $14): Kirby peeking over END ($C0-$FF), the disc
    ($06-$09, $16-$19) in white, the stars that burst as he lands on END in the gold star's palette,
    the joystick ($70-$7F) red as on the award screen."""
    t = _ending_base()
    for i in (0x01, 0x02, 0x03, 0x04, 0x05, 0x13):
        t[i] = 2
    for i in (*range(0x06, 0x0A), *range(0x16, 0x1A)):
        t[i] = 1
    for i in range(0xC0, 0x100):
        t[i] = 0
    for i in range(0x70, 0x80):
        t[i] = 5
    for i in (ending.SLIVER_1, ending.SLIVER_2):
        t[i] = ending.BANK1
    return bytes(t)


# 25: HI-SCORE AWARD ($2B): the big Kirby in his own pinks and his red foot, the small Kirby on his
# Warp Star, Push B and the joystick in their own colors (award.py).
THEMES[25] = {
    'bg': award.bg_palettes(),
    'obj': award.obj_palettes(),
}

# 26: the hi-score ranking ($16): theme 18's palettes (build.py pal_alias) with its own sprite table.
THEMES[26] = None


def build_award_attrs():
    return award.attr_grid()


def build_award_spr_table():
    _, vram = award.load()
    return bytes(award.spr_table(vram))


def build_award_b1_tiles():
    """BG copies, the small Kirby's and the bubble's sprite copies and the overlay sprites' tiles."""
    _, bank1, _, misfits, _ = award.design()
    assert not misfits, misfits
    _, vram = award.load()
    fig = award.figure_tiles(vram)[0] | award.bubble_tiles(vram)
    tiles = sorted(bank1.items()) + sorted((0x8000 + t * 16, raw) for t, raw in fig.items())
    return tiles + build_overlays()[25][2]
