#!/usr/bin/env python3
"""Capture stage 11's intro screen ($0B, King Dedede walking out before the stage) in the original
for its design: the tile data once the screen has loaded. Writes
project-data/kbb/snapshots/intro-s11.json, which kbb/design/dedede_intro.py reads.
"""

from kbbemu import Emu, ORIG_ROM, record
import reach

SCREEN_INTRO11 = 0x0B


def main():
    e = Emu(ORIG_ROM, cgb=False)
    reach.to_map(e)
    e.press('a', 6, 2)
    e.m[reach.W_STAGE] = 11
    for f in range(600):
        if f % 60 == 10:
            e.pb.button_press('a')
        if f % 60 == 16:
            e.pb.button_release('a')
        e.tick(1)
        if e.screen_id() == SCREEN_INTRO11:
            break

    e.pb.button_release('a')
    e.tick(30)
    if e.screen_id() != SCREEN_INTRO11:
        raise RuntimeError('stage 11 intro not reached (screen %02X)' % e.screen_id())
    out = {"lcdc": e.m[0xFF40], "vram_8000": bytes(e.vram(0, 0x8000, 0x1800)).hex()}
    e.stop()
    record("intro-s11", out)


if __name__ == "__main__":
    main()
