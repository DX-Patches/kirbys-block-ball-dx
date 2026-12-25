#!/usr/bin/env python3
"""Capture the original title screen (window map and all tile data) for the title design.

Writes project-data/kbb/snapshots/title_orig.json.
"""

from kbbemu import Emu, ORIG_ROM, record


def main():
    e = Emu(ORIG_ROM, cgb=False)
    e.tick(700)
    assert e.screen_id() == 0x2A and e.m[0xFF40] == 0xE3
    win = [[e.m[0x9C00 + r * 32 + c] for c in range(32)] for r in range(18)]
    vram = bytes(e.m[a] for a in range(0x8000, 0x9800))
    e.stop()
    record("title_orig", {"win_map": win, "vram_8000": vram.hex()})


if __name__ == "__main__":
    main()
