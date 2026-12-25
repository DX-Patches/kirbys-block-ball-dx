#!/usr/bin/env python3
"""Build Kirby's Block Ball DX into project-data/kbb/build/: the ROM, in the original's size, and its IPS and BPS
patches.
"""

import hashlib
import os
import struct
import subprocess
import sys
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(REPO, 'tools', 'dx'))
sys.path.insert(0, os.path.join(ROOT, 'design'))

import pal as dxpal
from rombuild import fix_checksums, db
import patchfmt
import bonus
import dedede
import dedede_intro
import ending
import filesel
import hidden_ending
import intros
import lockout as lockout_mod
import needle
import objects
import palettes as P
import parade
import title
from sources import ORIG_ROM, original

# the wording and spacing of the other DX notices
LOCKOUT_LINES = [
    "KIRBY'S BLOCK BALL",
    "DX",
    "",
    "",
    "THIS GAME ONLY PLAYS",
    "",
    "ON A GAME BOY COLOR.",
]

BUILD = os.environ.get('KBB_BUILD_DIR') or os.path.join(REPO, 'project-data', 'kbb', 'build')
GEN = os.path.join(BUILD, 'gen')

DX_ENGINE_BANK  = 0x08
DX_LOCKOUT_BANK = 0x09
DX_PAL_BANK1    = 0x14
DX_PAL_BANK2    = 0x17
DX_PAL_BANK3    = 0x09
PAL1_BLASTER    = 0x60C0
PAL2_BLASTER    = 0x5FA0
PAL3_BLASTER    = 0x6800
PAL_ARENA8      = 0x7A00
B1_TILE_ADDR    = 0x6AE0
RAW_ATTR_ADDR   = 0x7100
RAW_ATTR_BANK   = 0x1E     # its end ($6FED..) is unused; GdmaFar copies from there
PAL_ARENA3      = 0x7C80
PAL_PARADE      = 0x7780
STAGE_ARENA_ADDR = 0x6D00  # stages 3 to 5's arena tables
MAPS_BANK       = 0x0D     # its end ($6E6A..) is unused: attribute maps, then the hi-score award's tiles
MAPS_ADDR       = 0x7000
# bank $1F's unused end ($7424..): bank-1 tiles of the stage intros and the bonus games, the intros' palettes, a
# blaster where DEDEDE_PAL_BANK has its own, and the bonus games' window attributes
INTRO_PAL_BANK  = 0x1F
INTRO_TILE_ADDR = 0x7440
INTRO_PAL_ADDR  = 0x7780
INTRO_THEMES    = (29, 30)
BONUS_MAP_ADDR  = 0x7CE0
ART_MAP_BANK    = 0x0A     # its end ($7301..) is unused
ART_MAP_ADDR    = 0x7310
HOCKEY_PAL_ADDR = 0x7790    # AIR HOCKEY's palettes, and a blaster where DEDEDE_PAL_BANK has its own
HOCKEY_TILE_ADDR = 0x7A20
PADDLE_PAL_ADDR = 0x7CE0    # stages 2 and 4's intros'
# the attribute maps, copied by a GDMA: (bank, address) -> the maps there
RAW_ATTR_MAPS   = {(RAW_ATTR_BANK, RAW_ATTR_ADDR): ('intro_bg', 'title_win'),
                   (ending.MAP_BANK, ending.MAP_ADDR): ('ending', 'the_end_win'),
                   (MAPS_BANK, MAPS_ADDR): ('award', 'game_over', 'file_sel', 'world_map', 'border_line'),
                   (INTRO_PAL_BANK, BONUS_MAP_ADDR): ('bonus_win',),
                   (ART_MAP_BANK, ART_MAP_ADDR): ('ending_art', 'hockey_win')}
SPLIT_TABLES    = ('SprGame', 'SprStage', 'SprArena', 'SprClear', 'SprArena4', 'SprArena5')


def section(name, bank, addr):
    return f'SECTION "{name}", ROMX[${addr:04X}], BANK[${bank:02X}]'


def b1_run(source, vaddr, count):
    """A bank-1 table's entry for a run of tiles, as CopyB1Tiles reads it."""
    return f'    db ${source >> 8:02X}, ${source & 0xFF:02X}, ${vaddr >> 8:02X}, ${vaddr & 0xFF:02X}, {count - 1}'


def far_b1_table(label, tiles, addr):
    """A bank-1 table (CopyB1Tiles) beside its tiles at addr: the tiles' bytes, the count of runs, the runs."""
    data, runs = bytearray(), []
    for vaddr, raw16 in tiles:
        if runs and runs[-1][1] + 16 * runs[-1][2] == vaddr:
            runs[-1][2] += 1
        else:
            runs.append([addr + len(data), vaddr, 1])
        data += raw16
    assert addr % 16 == 0 and 0 < len(runs) < 255
    return [db(bytes(data)), f'{label}::', f'    db {len(runs)}'] + [b1_run(*run) for run in runs]


def far_b1_tables(tables, addr):
    """The same for several tables ({name: tiles}) that share tiles: all the tiles first, each once."""
    data, at, heads = bytearray(), {}, []
    for tiles in tables.values():
        for _, raw in tiles:
            if raw not in at:
                at[raw] = addr + len(data)
                data += raw

    for name, tiles in tables.items():
        runs = []
        for vaddr, raw in sorted(tiles):
            if runs and (runs[-1][0] + 16 * runs[-1][2], runs[-1][1] + 16 * runs[-1][2]) == (at[raw], vaddr):
                runs[-1][2] += 1
            else:
                runs.append([at[raw], vaddr, 1])
        assert 0 < len(runs) < 255
        heads += [f'{name}B1::', f'    db {len(runs)}'] + [b1_run(*run) for run in runs]

    assert addr % 16 == 0
    return [db(bytes(data))] + heads


def pal_bytes(colors):
    return struct.pack(f'<{len(colors)}H',
                       *(dxpal.rgb555(((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF)) for c in colors))


def by_obp(pal4):
    """A sprite palette's colors as the game's OBP0 and OBP1 ($D0) order them."""
    return pal4[0], pal4[0], pal4[1], pal4[3]


def fade_rgb(rgb, step):
    """A color at a fade's step: 0 as it is, 1 and 2 a third and two thirds white, 3 white, 4 at 45%."""
    r = (rgb >> 16) & 0xFF
    g = (rgb >> 8) & 0xFF
    b = rgb & 0xFF
    if step == 0:
        return rgb
    elif step == 1:
        r = r + (0xF8 - r) // 3
        g = g + (0xF8 - g) // 3
        b = b + (0xF8 - b) // 3
    elif step == 2:
        r = r + ((0xF8 - r) * 2) // 3
        g = g + ((0xF8 - g) * 2) // 3
        b = b + ((0xF8 - b) * 2) // 3
    elif step == 3:
        return 0xF8F8F8
    elif step == 4:
        r = (r * 45) // 100
        g = (g * 45) // 100
        b = (b * 45) // 100

    return (r << 16) | (g << 8) | b


def build_theme_fade_block(theme):
    """A theme's 128 bytes of BG and OBJ palettes at each of the five fade steps."""
    objs = [p if i in theme.get('raw_obj', ()) else by_obp(p) for i, p in enumerate(theme['obj'])]
    out = b''.join(pal_bytes([fade_rgb(c, step) for c in p]) for step in range(5) for p in [*theme['bg'], *objs])
    assert len(out) == 640
    return out


def palette_set(label, theme):
    return [f'{label}::', db(build_theme_fade_block(theme))]


def write_pal_bank_asm(path, bank_id, blaster_addr, theme_ids):
    """A bank's palette blaster and its themes. [$4000] stays alone: it holds the bank's id."""
    lines = ['INCLUDE "common.inc"'] + blaster_asm(bank_id, blaster_addr) + [
        section(f'pal tables {bank_id:02X}', bank_id, blaster_addr + 0x60),
    ]
    for tid in theme_ids:
        lines += palette_set(f'PalTheme_{tid}', P.THEMES[tid])
    with open(path, 'w') as fp:
        fp.write('\n'.join(lines) + '\n')


def blaster_asm(bank_id, blaster_addr):
    """The 128-byte palette blaster (HL = a fade step's BG then OBJ palettes) at blaster_addr."""
    return [
        section(f'pal blaster {bank_id:02X}', bank_id, blaster_addr),
        f'WritePal128_{bank_id:02X}::',
        '    ld a, $80',
        '    ldh [rBCPS], a',
        '    ld c, LOW(rBCPD)',
        '    ld b, 8',
        '.bg_pal:',
        '.bg_wait:',
        '    ldh a, [rSTAT]',
        '    and $02',
        '    jr nz, .bg_wait',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    dec b',
        '    jr nz, .bg_pal',
        '    ld a, $80',
        '    ldh [rOCPS], a',
        '    ld c, LOW(rOCPD)',
        '    ld b, 8',
        '.obj_pal:',
        '.obj_wait:',
        '    ldh a, [rSTAT]',
        '    and $02',
        '    jr nz, .obj_wait',
        '    REPT 8',
        '        ld a, [hl+]',
        '        ldh [c], a',
        '    ENDR',
        '    dec b',
        '    jr nz, .obj_pal',
        '    ret',
        '',
    ]


def b1_far_entry(name):
    """B1Tiles_NAME for a table in another bank: $FF, the bank and the table there (B1Count)."""
    return [f'\nB1Tiles_{name}::', f'    db $FF, BANK({name}B1), LOW({name}B1), HIGH({name}B1)']


def table_256(label, table):
    assert len(table) == 256
    # Bit 4 marks a sprite tile drawn by two sprites (SplitPass); only the gameplay tables have them.
    assert label in SPLIT_TABLES or not label.startswith('Spr') or not any(v & 0x10 for v in table), label
    return [f'{label}:', db(table)]


def write_gen_files(orig_rom):
    os.makedirs(GEN, exist_ok=True)

    with open(os.path.join(GEN, 'banks.inc'), 'w') as fp:
        fp.writelines(f'DEF {name} EQU {value}\n' for name, value in {
            'THEME_PARADE': P.THEME_PARADE,
            'HORN_TILE': parade.HORN_TILE,
            'HORN_BG': parade.HORN_BG,
            'OV_FIRST': P.overlay_ids()[0],
            'OV_TILES': P.OV_TILES,
            'OV_COUNT': P.OV_COUNT,
            'KING_TILE': filesel.KING_TILE,
            'KING_MAP': 0x9800 + filesel.KIRBY_CELL[0] * 32 + filesel.KIRBY_CELL[1],
            'CROWN_Y': filesel.CROWN_AT[0],
            'CROWN_X': filesel.CROWN_AT[1],
            'CROWN_TILE': min(filesel.CROWN),
            'CROWN_STAR_X': filesel.CROWN_STAR_X,
            'THEME_RING': P.THEME_RING,
            'RING_KIRBY': bonus.KIRBY,
            'RING_FACES': bonus.RING_FACES[0],
            'RING_FACES_END': bonus.RING_FACES[1],
            'RING_MAP': 0x9800 + bonus.RING_CELL[0] * 32 + bonus.RING_CELL[1],
            'RING_END_LINE': bonus.RING_CELL[0] * 8 + 24,
            'RING_BG': bonus.RING_BG,
            'WARP_SPLIT_ATTR': P.WARP_SPLIT_ATTR,
            'WARP_FALLBACK_ATTR': P.WARP_FALLBACK_ATTR,
            'DEDEDE_BLASTER': P.DEDEDE_BLASTER,
        }.items())

    with open(os.path.join(GEN, 'warp_star.inc'), 'w') as fp:
        fp.write('\n'.join([
            'WarpColors:',
            db(pal_bytes(by_obp(P.OBJ_WARP_SPLIT)[1:])),
            '.end:',
            'WarpRounds:',
            *(f'    db ${stage + 2:X}{rnd - 1:X}, {pal}' for (stage, rnd), pal in P.WARP_ROUND_PAL.items()),
            '    db 0',
            '',
        ]))

    # the notice on other Game Boys
    with open(os.path.join(GEN, 'lockout_data.inc'), 'w') as fp:
        fp.write(lockout_mod.data(LOCKOUT_LINES))

    lockout_inc = os.path.join(REPO, 'tools', 'dx', 'lockout.inc')
    with open(os.path.join(GEN, 'lockout_wrap.asm'), 'w') as fp:
        fp.write('INCLUDE "common.inc"\n')
        fp.write('SECTION "dx lockout", ROMX[$6640], BANK[DX_LOCKOUT_BANK]\n')
        fp.write('EXPORT Lockout\n')
        fp.write(f'INCLUDE "{lockout_inc}"\n')

    # The palettes: most themes are in DX_PAL_BANK1 and 2, the others wherever a bank has room, beside a copy of the
    # blaster.
    bank1_ids = list(range(0, 11)) + [23]
    # STAR CATCHER shares UP DOWN's palettes, the ranking the clear's
    pal_alias = {24: 20, 26: 18}
    bank2_ids = [*range(11, 19), 31, *range(20, 23)]
    art_bank_pals = {19: HOCKEY_PAL_ADDR, 32: PADDLE_PAL_ADDR}
    bank3_ids = [25]
    write_pal_bank_asm(os.path.join(GEN, 'pal_bank1.asm'), DX_PAL_BANK1, PAL1_BLASTER, bank1_ids)
    write_pal_bank_asm(os.path.join(GEN, 'pal_bank2.asm'), DX_PAL_BANK2, PAL2_BLASTER, bank2_ids)
    write_pal_bank_asm(os.path.join(GEN, 'pal_bank3.asm'), DX_PAL_BANK3, PAL3_BLASTER, bank3_ids)

    far = [('pal arena8', DX_PAL_BANK3, PAL_ARENA8, 'PalArena8', P.arena_theme(8)),
           ('pal arena3', DX_PAL_BANK3, PAL_ARENA3, 'PalArena3', P.arena_theme(3)),
           ('pal parade', DX_PAL_BANK3, PAL_PARADE, 'PalTheme_28', P.THEMES[28]),
           ('pal arena11', P.DEDEDE_PAL_BANK, P.DEDEDE_PAL_ADDR, 'PalArena11', P.arena_theme(11)),
           ('pal intro11', P.DEDEDE_PAL_BANK, P.INTRO11_PAL_ADDR, 'PalTheme_27', P.THEMES[27])]
    far += [(f'pal theme {tid}', INTRO_PAL_BANK, INTRO_PAL_ADDR + 640 * i, f'PalTheme_{tid}', P.THEMES[tid])
            for i, tid in enumerate(INTRO_THEMES)]
    far += [(f'pal theme {tid}', ART_MAP_BANK, addr, f'PalTheme_{tid}', P.THEMES[tid])
            for tid, addr in art_bank_pals.items()]
    far += [(f'pal arena{stage}', bank, addr, f'PalArena{stage}', P.arena_theme(stage))
            for bank, sets in P.ARENA_SETS.items() for addr, stage in sets]
    far_lines = []
    for name, bank, addr, label, theme in far:
        far_lines += [section(name, bank, addr), *palette_set(label, theme)]
    for bank in (P.DEDEDE_PAL_BANK, INTRO_PAL_BANK, ART_MAP_BANK, *P.ARENA_SETS):
        far_lines += blaster_asm(bank, P.DEDEDE_BLASTER)
    with open(os.path.join(GEN, 'pal_bank3.asm'), 'a') as fp:
        fp.write('\n'.join(far_lines) + '\n')

    # The tables of the engine's own bank, after engine.asm
    attr_maps = {
        'intro_bg':    P.build_intro_bg_attrs(),
        'title_win':   P.build_title_win_attrs(),
        'file_sel':    P.build_file_select_attrs(),
        'world_map':   P.build_world_map_attrs(),
        'border_line': P.build_border_line_attrs(),
        'game_over':   P.build_game_over_attrs(),
        'ending_art':  P.build_ending_art_attrs(),
        'ending':      P.build_ending_attrs(),
        'the_end_win': P.build_the_end_win_attrs(),
        'award':       P.build_award_attrs(),
        'bonus_win':   P.build_bonus_win_attrs(),
        'hockey_win':  P.build_hockey_win_attrs(),
    }

    # (spr_tbl, lut_tbl, win_mode, b1_tiles, bg_map, win_map, stamps)
    theme_cfg = {
        0:  ('SprTitle',   None,          1, 'B1Tiles_Title',    'Attr_intro_bg',    'Attr_title_win', 'Stamps_Title'),
        1:  ('SprFileSel', None,          0, 'B1Tiles_FileSel',  'Attr_file_sel',    None,             None),
        2:  ('SprWorld',   None,          0, 'B1Tiles_World',    'Attr_world_map',   None,             None),
        14: ('SprBorder',  None,          1, 'B1Tiles_IntroCap', 'Attr_border_line', 'Attr_intro_bg',  None),
        15: ('SprEndArt',  None,          0, 'B1Tiles_EndArt',   'Attr_ending_art',  None,             None),
        16: ('SprEnding',  None,          0, 'B1Tiles_Ending',   'Attr_ending',      None,             None),
        17: ('SprTheEnd',  None,          1, 'B1Tiles_TheEnd',   'Attr_intro_bg',    'Attr_the_end_win', None),
        18: ('SprClear',   None,          0, 'B1Tiles_Warp',     'Attr_intro_bg',    None,             None),
        # The bonus games ($17..$1A) reuse the blocks' tile numbers for other drawings.
        19: ('SprGame',    None,          1, 'B1Tiles_Hockey',   'Attr_intro_bg',    'Attr_hockey_win', None),
        31: ('SprGame',    None,          1, 'B1Tiles_UpCloud',  'Attr_intro_bg',    'Attr_bonus_win', None),
        20: ('SprGame',    'LutBonus19',  1, 'B1Tiles_UpDown',   None,               'Attr_bonus_win', None),
        24: ('SprGame',    None,          1, 'B1Tiles_StarCatcher', 'Attr_intro_bg', 'Attr_bonus_win', None),
        21: ('SprEnding',  None,          1, 'B1Tiles_HiddenEnd', 'Attr_intro_bg',   'Attr_intro_bg',  None),
        22: ('SprTitle',   None,          0, None,               'Attr_intro_bg',    None,             None),
        23: ('SprGame',    None,          0, 'B1Tiles_GameOver', 'Attr_game_over',   None,             None),
        25: ('SprAward',   None,          0, 'B1Tiles_Award',    'Attr_award',       None,             None),
        26: ('SprRank',    None,          0, None,               'Attr_intro_bg',    None,             None),
        27: ('SprBorder',  None,          0, 'B1Tiles_Intro11',  'Attr_border_line', None,             None),
        28: ('SprBorder',  None,          1, 'B1Tiles_Parade',   'Attr_border_line', 'Attr_intro_bg',  None),
        29: ('SprBorder',  None,          1, None,               'Attr_border_line', 'Attr_intro_bg',  None),
        30: ('SprBorder',  None,          1, 'B1Tiles_IntroEye', 'Attr_border_line', 'Attr_intro_bg',  None),
        32: ('SprBorder',  None,          1, 'B1Tiles_IntroCap', 'Attr_border_line', 'Attr_intro_bg',  None),
    }
    for tid in range(3, 14):  # stages 1..11, gameplay
        theme_cfg[tid] = ('SprStage', 'LutGame', 2, 'B1Tiles_Gameplay', None, None, None)
    theme_cfg[9] = ('SprStage', 'LutGame', 2, 'B1Tiles_Stage7', None, None, None)   # Spikey's feet

    sd = ['; Auto-generated by kbb/build.py', 'ThemeTable:']
    for tid in range(len(P.THEMES)):
        sd.append(f'    dw ThemeRec_{tid}')
    sd.append('')

    for tid in range(len(P.THEMES)):
        ptid = pal_alias.get(tid, tid)
        pbank = (DX_PAL_BANK1 if ptid in bank1_ids
                 else DX_PAL_BANK3 if ptid in (*bank3_ids, 28)
                 else P.DEDEDE_PAL_BANK if ptid == 27
                 else INTRO_PAL_BANK if ptid in INTRO_THEMES
                 else ART_MAP_BANK if ptid in art_bank_pals
                 else DX_PAL_BANK2)

        spr, lut, win_mode, tiles, bg_map, win_map, stamps = theme_cfg[tid]
        sd.append(f'ThemeRec_{tid}:')
        sd.append(f'    db ${pbank:02X}')
        sd.append(f'    dw PalTheme_{ptid}')
        sd.append(f'    db HIGH({spr})')
        sd.append(f'    db {"HIGH(" + lut + ")" if lut else "0"}')
        sd.append(f'    db {win_mode}')
        sd.append(f'    dw {tiles if tiles else "0"}')
        sd.append(f'    dw {bg_map if bg_map else "0"}')
        sd.append(f'    dw {win_map if win_map else "0"}')
        sd.append(f'    dw {stamps if stamps else "0"}')

    # Attribute maps: the bank and address of each, 16-byte aligned for a GDMA (GdmaFar).
    raw = []
    for (bank, addr), names in RAW_ATTR_MAPS.items():
        raw += ['', section(f'dx raw attr maps {bank:02X}:{addr:04X}', bank, addr)]
        for name in names:
            raw += [f'AttrRaw_{name}:', db(bytes(cell for row in attr_maps[name] for cell in row))]
    for name, grid in attr_maps.items():
        assert sum(map(len, grid)) == 32 * 18
        sd.append(f'\nAttr_{name}:')
        sd.append(f'    db BANK(AttrRaw_{name})')
        sd.append(f'    dw AttrRaw_{name}')

    # Bank-1 tiles live in DX_PAL_BANK3: tile data first (16-byte aligned for CopyB1Tiles' GDMA), then
    # per table runs of consecutive tiles: source, destination, count - 1. A run that is in the data already
    # is there once. Stage 7's is the gameplay table with runs for Spikey's tiles.
    needle_tiles = needle.b1_tiles(orig_rom)
    ability_tiles = P.ability_b1_tiles(orig_rom)
    ability_tiles[P.ABILITY_NEEDLE] = needle_tiles + ability_tiles[P.ABILITY_NEEDLE]
    data, heads = bytearray(), []
    for lbl, tlist in [
        ('B1Tiles_Title', P.build_title_b1_tiles()),
        ('B1Tiles_FileSel', P.build_file_select_b1_tiles()),
        ('B1Tiles_World', P.build_world_map_b1_tiles()),
        ('B1Tiles_Gameplay', P.build_gameplay_b1_tiles()),
        ('B1Tiles_Warp', P.build_warp_b1_tiles()),
        ('B1Tiles_EndArt', P.build_end_art_b1_tiles()),
        ('B1Tiles_Parade', [(0x9000, bytes(16))]),      # TrumpetShade draws in it
    ] + [(f'B1Tiles_Ability{i}', t) for i, t in sorted(ability_tiles.items())] + [
        ('B1Tiles_Stage7', (P.build_gameplay_b1_tiles(), P.spikey_b1_tiles(orig_rom))),
    ]:
        groups = tlist if isinstance(tlist, tuple) else (tlist,)
        tlist = [t for g in groups for t in g]
        assert all(v % 16 == 0 for v, _ in tlist), lbl
        assert len({v for v, _ in tlist}) == len(tlist), lbl

        runs = []
        for g in groups:
            first = len(runs)
            for vaddr, raw16 in sorted(g):
                if len(runs) > first and runs[-1][0] + 16 * len(runs[-1][1]) == vaddr and len(runs[-1][1]) < 128:
                    runs[-1][1].append(raw16)
                else:
                    runs.append((vaddr, [raw16]))

        assert len(runs) < 256, lbl
        heads.append(f'\n{lbl}::')
        heads.append(f'    db {len(runs)}')

        for vaddr, raws in runs:
            blob = b''.join(raws)
            at = next((i for i in range(0, len(data), 16) if data[i:i + len(blob)] == blob), len(data))
            if at == len(data):
                data += blob
            heads.append(b1_run(B1_TILE_ADDR + at, vaddr, len(raws)))

    # Game Over's, stage 11's intro (theme 27), the award's and the endings' tables are in banks with
    # room, with their tiles (CopyB1Tiles: $FF, the bank, the table there).
    for name in ('GameOver', 'Intro11', 'Ending', 'TheEnd', 'HiddenEnd', 'Award', 'IntroCap', 'IntroEye',
                 *bonus.b1_tiles()):
        heads += b1_far_entry(name)
    b1 = ['; Auto-generated by kbb/build.py',
          section('dx bank-1 tiles', DX_PAL_BANK3, B1_TILE_ADDR), db(bytes(data))] + heads

    # Big Kabu's face for bank 1, copied by the stage 3 arena itself (engine: ArenaStage, GdmaFar).
    b1 += ['', section('dx kabu face', P.KABU_B1_BANK, P.KABU_B1_ADDR),
           'KabuB1::', db(P.kabu_b1_tiles(orig_rom))]

    # The small Whispy Woods' middle row for bank 1, copied by stage 8's rounds (engine: WhispyLoad).
    tags = objects.TILE_TAGS[(0x18, P.WHISPY_POSES[0])]
    assert P.whispy_mixed(orig_rom) == [t for t in P.WHISPY_MID if next(
        (p for lo, hi, p in tags if lo <= t < hi), None) == objects.WHISPY_LEAVES]
    b1 += ['', section('dx whispy', P.WHISPY_B1_BANK, P.WHISPY_B1_ADDR),
           'WhispyB1::', db(P.whispy_b1_tiles(orig_rom))]

    # King Dedede's tiles for stage 11's arena, re-indexed for his colors (dedede.py), copied over the
    # arena's own by ArenaStage: $8600.. then $8900.., one block after the other.
    blocks = dedede.arena_blocks()
    assert [len(b) for b in blocks] == [n * 16 for _, n in dedede.BLOCKS] and P.DEDEDE_TILE_ADDR % 16 == 0
    b1 += ['', section('dx dedede tiles', P.DEDEDE_TILE_BANK, P.DEDEDE_TILE_ADDR),
           'DededeTiles::', db(b''.join(blocks))]

    # King Dedede's tiles on stage 11's intro screen ($0B) whose colors need other numbers
    # (dedede_intro.py), for bank 1 at their own tile numbers: the data, then the runs as above.
    b1 += ['', section('dx intro11 tiles', P.DEDEDE_TILE_BANK, P.INTRO11_TILE_ADDR)]
    b1 += far_b1_table('Intro11B1', dedede_intro.b1_tiles(), P.INTRO11_TILE_ADDR)

    # Game Over's, in a table of its own: with the cursor's star they outgrew bank 9.
    b1 += ['', section('dx game over tiles', P.DEDEDE_TILE_BANK, P.GAMEOVER_TILE_ADDR)]
    b1 += far_b1_table('GameOverB1', sorted(P.build_game_over_b1_tiles()), P.GAMEOVER_TILE_ADDR)

    # The hi-score award's, after the attribute maps there (award.py).
    addr = MAPS_ADDR + 32 * 18 * len(RAW_ATTR_MAPS[(MAPS_BANK, MAPS_ADDR)])
    b1 += ['', section('dx award tiles', MAPS_BANK, addr)]
    b1 += far_b1_table('AwardB1', P.build_award_b1_tiles(), addr)

    # The endings', after their attribute maps (ending.py, hidden_ending.py).
    addr = ending.MAP_ADDR + 32 * 18 * len(RAW_ATTR_MAPS[(ending.MAP_BANK, ending.MAP_ADDR)])
    for name, tiles in (('Ending', ending.sprite_tiles((ending.EYES_STAND, ending.EYES_SPIN))),
                        ('TheEnd', ending.the_end_tiles(orig_rom)),
                        ('HiddenEnd', hidden_ending.b1_tiles())):
        b1 += ['', section(f'dx {name} tiles', ending.MAP_BANK, addr)]
        b1 += far_b1_table(f'{name}B1', tiles, addr)
        addr += 0x100

    # The stage intros' and the bonus games' (intros.py, bonus.py), before the intros' palettes.
    shared = P.build_warp_b1_tiles()
    tables = {name: shared + tiles for name, tiles in bonus.b1_tiles().items()}
    b1 += ['', section('dx hockey tiles', ART_MAP_BANK, HOCKEY_TILE_ADDR)]
    b1 += far_b1_table('HockeyB1', sorted(tables.pop('Hockey')), HOCKEY_TILE_ADDR)
    b1 += ['', section('dx intro tiles', INTRO_PAL_BANK, INTRO_TILE_ADDR)]
    b1 += far_b1_tables({'IntroCap': intros.cap_tiles() + needle_tiles,
                         'IntroEye': intros.eye_and_feet_tiles(orig_rom) + needle_tiles, **tables}, INTRO_TILE_ADDR)

    with open(os.path.join(GEN, 'b1_tiles.asm'), 'w') as fp:
        fp.write('INCLUDE "common.inc"\n' + '\n'.join(b1) + '\n')

    faces = P.build_face_table()
    sd.append('\nFaceTable:')
    sd.append(f'    db {len(faces)}')
    for vaddr, src, copy in faces:
        sd.append(f'    dw ${vaddr:04X}')
        sd.append(db(src))
        sd.append(db(copy))

    overlays = P.build_overlays()
    swap_in = overlays.pop('award swap')
    assert len(overlays[0][1]) == 9     # common.inc TITLE_OVERLAY_SLOT
    sd.append('\nOverlayThemes:')
    for tid in range(len(P.THEMES)):
        lbl = f'Overlay_{tid}' if tid in overlays else 'TrumpetShade' if tid == P.THEME_PARADE else '0'
        assert tid not in P.TAIL_OVERLAYS or not overlays[tid][0] & P.OV_POSE
        sd.append(f'    dw {lbl}{" | TAIL_OVERLAY << 8" if tid in P.TAIL_OVERLAYS else ""}')
    for tid, (flags, entries, _, *pose) in sorted(overlays.items()):
        sd.append(f'Overlay_{tid}:')
        sd.append(f'    db {len(entries)}, ${flags:02X}')
        if pose:
            addr, tile, alt = pose[0]
            sd.append(f'    dw ${addr:04X}')
            sd.append(f'    db ${tile:02X}')
            sd.append(f'    dw Overlay_{tid}_alt')

        for e in entries:
            sd.append(db(e))
        if pose:
            sd.append(f'Overlay_{tid}_alt:')
            sd.append(f'    db {len(alt)}, $00')
            for e in alt:
                sd.append(db(e))

    corner, _ = P.arena8_overlay()
    sd.append('ArenaOv8:')
    sd.append(f'    db {len(corner)}, $00')
    for e in corner:
        sd.append(db(e))

    sd.append('AwardSwapIn:')
    for y, x, tile, attr in swap_in:
        sd.append(f'    db {y + 16}, {x + 8}, ${tile:02X}, ${attr:02X}')

    sd.append('AbilityLists:')
    for i in range(4):
        sd.append(f'    dw B1Tiles_Ability{i}')

    swap = P.build_title_swap()
    sd.append('\nTitleSwapTable:')
    sd.append(f'    db {len(swap)}')
    for addr, tid, attr in swap:
        sd.append(f'    dw ${addr:04X}')
        sd.append(f'    db ${tid:02X}, ${attr:02X}')

    # TitleKSplit's VBlank copy: the K's colors (title.K_OBJ7 by title.K_RUNS) at each fade step.
    sd.append('\nKSplitVb:')
    for step in range(5):
        names = [name for _, _, n, first, _, _ in title.K_RUNS for name in title.K_OBJ7[first:first + n]]
        sd.append(db(pal_bytes([fade_rgb(title.COLORS[name], step) for name in names])))

    # title stamps ($9C00 window map)
    stamps = P.build_title_stamps()
    sd.append('\nStamps_Title:')
    sd.append(f'    db {len(stamps)}')
    for addr, tid in stamps:
        sd.append(f'    dw ${addr:04X}')
        sd.append(f'    db ${tid:02X}')

    sd += raw

    # 256-byte tables, each at the start of a page
    for name, addr, tables in [
        ('dx aligned tables', 0x7800, {
            'SprTitle': P.build_title_spr_table(),
            'SprFileSel': P.build_file_sel_spr_table(),
            'SprWorld': P.build_world_map_spr_table(),
            'SprGame': P.build_gameplay_spr_table(),
            'SprBorder': P.build_border_spr_table(),
            'LutGame': P.build_gameplay_bg_lut(),
            'LutBonus19': P.build_bonus19_lut(),
            'SprStage': P.build_gameplay_spr_table(stage=True),
        }),
        ('dx clear tables', 0x7200, {
            'SprRank': P.build_rank_spr_table(),
            'SprClear': P.build_clear_spr_table(),
        }),
        ('dx ending tables', 0x6A00, {
            'SprEndArt': P.build_end_art_spr_table(),
            'SprEnding': P.build_ending_spr_table(),
            'SprTheEnd': P.build_the_end_spr_table(),
        }),
        ('dx stage arena tables', STAGE_ARENA_ADDR, {
            'ArenaLut3': P.build_arena3_lut(),
            'SprArena4': P.build_arena4_spr_table(),
            'SprArena5': P.build_arena5_spr_table(),
        }),
        ('dx arena tables', 0x7400, {
            'ArenaLut': P.build_arena_lut(),
            'SprArena': P.build_arena_spr_table(),
            'ArenaLut8': P.build_arena8_lut(),
            'SprAward': P.build_award_spr_table(),
        }),
    ]:
        sd += ['', section(name, DX_ENGINE_BANK, addr)]
        for label, table in tables.items():
            sd += table_256(label, table)

    with open(os.path.join(GEN, 'screen_data.inc'), 'w') as fp:
        fp.write('\n'.join(sd) + '\n')

    # Objects' own palettes in their metasprite entries (objects.py), one section per run of bytes.
    runs = []
    intro_tags, *intro_poses = intros.patches(orig_rom)
    bonus_tags, *bonus_poses = bonus.patches(orig_rom)
    patches = objects.patches(orig_rom) | parade.patches(orig_rom) | hidden_ending.patches(orig_rom)
    patches |= intro_tags | bonus_tags | needle.sheet_patches(orig_rom)
    for off, val in sorted(patches.items()):
        if runs and runs[-1][0] + len(runs[-1][1]) == off:
            runs[-1][1].append(val)
        else:
            runs.append((off, [val]))

    tags = ['; Auto-generated by kbb/build.py']
    for off, vals in runs:
        assert off >= 0x4000
        tags += [section(f'obj tag {off:06X}', off // 0x4000, off % 0x4000 + 0x4000), db(bytes(vals))]

    # Stage 11's intro: the three front poses with the belly's overlay sprites (dedede_intro.py), at
    # the free end of their bank, and the pose table's first three pointers moved to them.
    t0 = dedede_intro.BANK * 0x4000 + dedede_intro.TABLE - 0x4000
    table = [int.from_bytes(orig_rom[t0 + 2 * i:t0 + 2 * i + 2], 'little') for i in range(len(dedede_intro.POSES))]
    assert sorted(table) == sorted(dedede_intro.POSES) and tuple(table[:len(dedede_intro.FRONT)]) == dedede_intro.FRONT
    front = dedede_intro.poses(orig_rom)
    p0 = dedede_intro.BANK * 0x4000 + dedede_intro.POSE_ADDR - 0x4000
    assert sum(map(len, front.values())) <= 0x8000 - dedede_intro.POSE_ADDR and set(orig_rom[p0:p0 + 0x100]) == {0xFF}
    tags.append(section('dx intro11 poses', dedede_intro.BANK, dedede_intro.POSE_ADDR))
    for a, blob in front.items():
        tags.append(f'IntroPose_{a:04X}:')
        tags.append(db(blob))
    tags.append(section('dx intro11 pose table', dedede_intro.BANK, dedede_intro.TABLE))
    tags.append('    dw ' + ', '.join(f'IntroPose_{a:04X}' for a in dedede_intro.FRONT))

    # The poses with sprites of their own (ending.py, hidden_ending.py, intros.py, bonus.py, objects.py for Glunk's
    # eyes), and the pose tables' pointers to them.
    for bank, (blobs, table) in ((ending.BANK, ending.poses(orig_rom)), (ending.BANK, hidden_ending.poses(orig_rom)),
                                 (intros.BANK, intro_poses), (bonus.BANK, bonus_poses),
                                 *((bank, needle.poses(orig_rom, bank)) for bank in needle.POSES),
                                 (objects.EYES_BANK, objects.eyes_poses(orig_rom))):
        for addr, blob in blobs:
            tags += [section(f'dx pose {bank:02X}:{addr:04X}', bank, addr), db(blob)]
        for entry, addr in table.items():
            tags += [section(f'dx pose entry {bank:02X}:{entry:04X}', bank, entry), f'    dw ${addr:04X}']

    with open(os.path.join(GEN, 'obj_tags.asm'), 'w') as fp:
        fp.write('\n'.join(tags) + '\n')


def main():
    os.makedirs(BUILD, exist_ok=True)
    orig_bytes = original()
    assert len(orig_bytes) == 524288, f"Expected 512KB KBB ROM, got {len(orig_bytes)}"

    write_gen_files(orig_bytes)

    src_dir = os.path.join(ROOT, 'src')
    objs = []
    for asm in [
        os.path.join(src_dir, 'hooks.asm'),
        os.path.join(src_dir, 'engine.asm'),
        os.path.join(src_dir, 'warp_star.asm'),
        os.path.join(GEN, 'pal_bank1.asm'),
        os.path.join(GEN, 'pal_bank2.asm'),
        os.path.join(GEN, 'pal_bank3.asm'),
        os.path.join(GEN, 'b1_tiles.asm'),
        os.path.join(GEN, 'lockout_wrap.asm'),
        os.path.join(GEN, 'obj_tags.asm'),
    ]:
        obj = os.path.join(GEN, os.path.basename(asm).replace('.asm', '.o'))
        subprocess.run(['rgbasm', '-I', src_dir, '-I', GEN, '-o', obj, asm], check=True)
        objs.append(obj)

    out_gbc = os.path.join(BUILD, 'kbb-dx.gbc')
    map_file = os.path.join(GEN, 'kbb-dx.map')
    sym_file = os.path.join(GEN, 'kbb-dx.sym')
    subprocess.run(
        ['rgblink', '-O', ORIG_ROM, '-m', map_file, '-n', sym_file, '-o', out_gbc] + objs,
        check=True,
    )

    rom = bytearray(open(out_gbc, 'rb').read())
    assert len(rom) == 524288

    # [$4000] of every patched bank must still hold its bank number
    for bk in (DX_ENGINE_BANK, DX_LOCKOUT_BANK, DX_PAL_BANK1, DX_PAL_BANK2, DX_PAL_BANK3, RAW_ATTR_BANK,
               INTRO_PAL_BANK):
        assert rom[bk * 0x4000] == bk, f"Bank ${bk:02X}:$4000 corrupted (${rom[bk*0x4000]:02X})!"

    fix_checksums(rom)
    open(out_gbc, 'wb').write(rom)
    rom_bytes = bytes(rom)

    out_ips = os.path.join(BUILD, 'kbb-dx.ips')
    out_bps = os.path.join(BUILD, 'kbb-dx.bps')
    ips_bytes = patchfmt.ips(orig_bytes, rom_bytes)
    bps_bytes = patchfmt.bps(orig_bytes, rom_bytes)
    open(out_ips, 'wb').write(ips_bytes)
    open(out_bps, 'wb').write(bps_bytes)

    assert patchfmt.apply_ips(orig_bytes, ips_bytes) == rom_bytes, "IPS round-trip failed!"
    assert patchfmt.apply_bps(orig_bytes, bps_bytes) == rom_bytes, "BPS round-trip failed!"

    crc = zlib.crc32(rom_bytes) & 0xFFFFFFFF
    sha = hashlib.sha1(rom_bytes).hexdigest()
    print(f"Built {out_gbc}: {len(rom_bytes)} B, CRC32={crc:08X}, SHA1={sha}")
    print(f"  IPS: {len(ips_bytes)} B (round-trip OK)")
    print(f"  BPS: {len(bps_bytes)} B (round-trip OK)")


if __name__ == '__main__':
    main()
