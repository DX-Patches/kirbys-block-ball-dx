"""What the designs start from: the original ROM and the recordings of its screens (kbb/tools/snap_*.py)."""

import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORIG_ROM = os.path.join(REPO, 'project-data', 'roms', 'kbb', "Kirby's Block Ball (USA, Europe) (SGB Enhanced).gb")
SNAPS = os.path.join(REPO, 'project-data', 'kbb', 'snapshots')
# The tool in kbb/tools/ that makes each recording; a stage's number comes after the name.
RECORDERS = {
    'title_orig': 'snap_title.py',
    'title_obj': 'snap_title_obj.py',
    'file_select_idx': 'snap_filesel.py',
    'world_map': 'snap_map.py',
    'gameplay': 'snap_gameplay.py',
    'arena': 'snap_arena.py',
    'intro': 'snap_intro.py',
    'game_over': 'snap_gameover.py',
    'ending_ending_art': 'snap_ending.py',
    'award_2b': 'snap_ending.py',
}


def original():
    with open(ORIG_ROM, 'rb') as fp:
        return fp.read()


def snapshot(name):
    path = os.path.join(SNAPS, name + '.json')
    if not os.path.exists(path):
        tool = RECORDERS[name.partition('-')[0]]
        sys.exit(f'{path} is missing. kbb/tools/{tool} records it from the original ROM (see kbb/BUILDING.md).')
    with open(path) as fp:
        return json.load(fp)
