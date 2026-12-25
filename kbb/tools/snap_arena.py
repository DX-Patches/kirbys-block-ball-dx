#!/usr/bin/env python3
"""Capture each stage's boss arena in the original for its design: the tile data of the rounds
(just before the arena loads) and of the arena, and the arena's map. Writes
project-data/kbb/snapshots/arena-sNN.json.

usage: snap_arena.py [stage ...]    (default 1..11)
"""

import sys

from kbbemu import Emu, ORIG_ROM, record
import reach


def main(stages):
    for st in stages:
        e = Emu(ORIG_ROM, cgb=False)
        loads = []
        e.pb.hook_register(
            0, 0x168A, lambda c: c.append((e.m[0xC167], bytes(e.m[a] for a in range(0x8000, 0x9800)))), loads
        )
        reach.to_boss_fight(e, st)
        rounds = [v for idx, v in loads if idx != 0x0A]
        arena = bytes(e.m[a] for a in range(0x8000, 0x9800))
        m = [[e.m[0x9800 + r * 32 + c] for c in range(32)] for r in range(32)]
        out = {"lcdc": e.m[0xFF40], "map": m, "vram_8000": arena.hex(), "round_vram": rounds[-1].hex()}
        e.stop()
        record(f"arena-s{st:02d}", out)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or range(1, 12))
