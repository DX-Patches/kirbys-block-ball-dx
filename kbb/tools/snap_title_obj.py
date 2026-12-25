#!/usr/bin/env python3
"""Capture the title's Kirby/burst sprite poses (OAM + sprite tiles) for the title OBJ design.

Writes project-data/kbb/snapshots/title_obj.json: one entry per distinct pose, each a list of
[x, y, tile, attr] for the sprites over the O (stars excluded), plus the $8000-$8FFF tile data.
"""

import json

from kbbemu import Emu, ORIG_ROM, oam_dump, record

STARS = set(range(0x88, 0x90)) | set(range(0x98, 0xA0))


def main():
    e = Emu(ORIG_ROM, cgb=False)
    e.tick(660)
    poses = {}
    for _ in range(1400):
        e.tick(1)
        spr = [[x - 8, y - 16, t, a] for y, x, t, a in oam_dump(e)
               if 0 < y < 160 and t not in STARS and 48 <= x - 8 <= 100 and 36 <= y - 16 <= 84]
        key = json.dumps(sorted(spr))
        poses.setdefault(key, spr)
    vram = bytes(e.m[a] for a in range(0x8000, 0x9000))
    e.stop()
    record("title_obj", {"poses": list(poses.values()), "vram_8000": vram.hex()})
    print(len(poses), "poses")


if __name__ == "__main__":
    main()
