#!/usr/bin/env python3
"""Capture each stage's BG tiles, maps and sprite tiles across its rounds (original ROM): a bot clears rounds 1 to 4
through the game's own round-clear state and plays the boss round a while.

Writes project-data/kbb/snapshots/gameplay-sNN.json: {"rounds": [{"hud": round digit, "screen": id, "map": 32x18,
"tiles": $8000-$97FF, "lcdc": n}], "screens": {id: count}, "sprites": [[screen, tile]]}

usage: snap_gameplay.py [stage ...]    (default 1..11)
"""

import random
import sys

from kbbemu import (CLEAR, Emu, HUD_ROUND, ORIG_ROM, PLAYING, ROUND_SCREENS, SCREEN_MAP, SNAPSHOTS, W_BLOCKS, W_LIVES,
                    W_STAGE, W_STATE, oam_dump, record)

SHOTS = SNAPSHOTS / "gameplay-shots"


def to_stage(e, stage):
    e.tick(700)
    e.press('start', 6, 80)
    for _ in range(80):
        if e.screen_id() == SCREEN_MAP:
            break
        e.press('a', 6, 50)
    e.tick(30)
    e.press('a', 6, 2)
    e.m[W_STAGE] = stage


def capture(e):
    return {
        "screen": e.screen_id(),
        "hud": e.m[HUD_ROUND],
        "lcdc": e.m[0xFF40],
        "map": [[e.m[0x9800 + r * 32 + c] for c in range(32)] for r in range(18)],
        "tiles": bytes(e.m[a] for a in range(0x8000, 0x9800)).hex(),
    }


def run_stage(stage, frames=12000, seed=1):
    """{"rounds", "screens", "sprites"} of one stage's file."""
    e = Emu(ORIG_ROM, cgb=False)
    to_stage(e, stage)

    rng = random.Random(seed)
    rounds, screens, sprites = [], {}, set()
    seen = set()
    pending = None
    playing_since = None

    for f in range(frames):
        s = e.screen_id()
        rnd = e.m[HUD_ROUND] - 0x60
        in_round = s in ROUND_SCREENS

        if e.m[W_LIVES] < 3:
            e.m[W_LIVES] = 3

        if in_round and e.m[W_STATE] == PLAYING:
            playing_since = f if playing_since is None else playing_since
            if rnd < 5 and f - playing_since > 240:
                e.m[W_BLOCKS] = 0
                e.m[W_STATE] = CLEAR
        else:
            playing_since = None

        if f % 18 == 0:
            e.pb.button_press(rng.choice(('left', 'right', 'a', 'a', 'b')))
        elif f % 18 == 8:
            for b in ('left', 'right', 'a', 'b'):
                e.pb.button_release(b)

        e.tick(1)
        s = e.screen_id()
        screens[s] = screens.get(s, 0) + 1
        key = (s, e.m[HUD_ROUND])
        if key not in seen:
            seen.add(key)
            pending = (f + 90, key)

        if pending and f == pending[0]:
            rounds.append(capture(e))
            SHOTS.mkdir(parents=True, exist_ok=True)
            e.screen().save(SHOTS / f"s{stage:02d}_{len(rounds):02d}_{s:02X}.png")
            pending = None

        if f % 4 == 0:
            sprites.update((s, tile) for y, _, tile, _ in oam_dump(e) if 0 < y < 160)

        if in_round and rnd == 5 and playing_since is not None and f - playing_since > 1500:
            break

    e.stop()
    return {"rounds": rounds, "screens": {f"{k:02X}": v for k, v in screens.items()},
            "sprites": sorted([f"{s:02X}", t] for s, t in sprites)}


def main(stages):
    for st in stages:
        record(f"gameplay-s{st:02d}", run_stage(st))


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or list(range(1, 12)))
