#!/usr/bin/env python3
"""Capture two of the original's screens after stage 11's boss for their design, in one play: the ending's map art
($10), and the HI-SCORE AWARD ($2B), which the game shows after THE END when the score is high enough. Writes
project-data/kbb/snapshots/ending_ending_art.json and award_2b.json.
"""

from award import from_the_end
from kbbemu import Emu, ORIG_ROM, record
import reach


def capture(e, screen):
    """The BG map and tile data, once the screen has loaded."""
    e.tick(60)
    if e.screen_id() != screen:
        raise RuntimeError('screen %02X is gone again (at %02X)' % (screen, e.screen_id()))
    return [[e.m[0x9800 + r * 32 + c] for c in range(32)] for r in range(32)], e.vram(0, 0x8000, 0x1800).hex()


def main():
    e = Emu(ORIG_ROM, cgb=False)
    reach.to_ending(e, 'ending_art')
    bg_map, tiles = capture(e, 0x10)
    record('ending_ending_art', {"map": bg_map, "vram_8000": tiles})

    reach.defeat_boss(e, 'the_end')
    from_the_end(e)
    bg_map, tiles = capture(e, 0x2B)
    record('award_2b', {"map": bg_map, "tiles": tiles})
    e.stop()


if __name__ == "__main__":
    main()
