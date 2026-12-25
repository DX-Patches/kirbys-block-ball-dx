#!/usr/bin/env python3
"""Capture the original world map (BG map and tiles) for the map design (worldmap.py).

Writes project-data/kbb/snapshots/world_map.json.
"""

from kbbemu import Emu, ORIG_ROM, SCREEN_MAP, record


def main():
    e = Emu(ORIG_ROM, cgb=False)
    e.tick(700)
    e.press('start', 6, 80)
    for _ in range(80):
        if e.screen_id() == SCREEN_MAP:
            break
        e.press('a', 6, 50)
    e.tick(40)
    assert e.screen_id() == SCREEN_MAP
    out = {"lcdc": e.m[0xFF40],
           "map": [[e.m[0x9800 + r * 32 + c] for c in range(32)] for r in range(18)],
           "vram_8000": bytes(e.m[a] for a in range(0x8000, 0x9800)).hex()}
    e.stop()
    record("world_map", out)


if __name__ == "__main__":
    main()
