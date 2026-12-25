#!/usr/bin/env python3
"""Capture the original file select screen's BG index image (no sprites) for its design, with a used FILE 1: the
Kirby on its card is one of the drawings the design needs. Writes project-data/kbb/snapshots/file_select_idx.json.
"""

from kbbemu import Emu, ORIG_ROM, SCREEN_MAP, record
import tour


def button_reset(e):
    """A+B+SELECT+START: back to the title, with what's saved."""
    buttons = ('a', 'b', 'select', 'start')
    for b in buttons:
        e.pb.button_press(b)
    e.tick(4)
    for b in buttons:
        e.pb.button_release(b)
    e.tick(1500)


def main():
    e = Emu(ORIG_ROM, cgb=False)
    tour.until(tour.Solo(e), 0x28, 'start')
    tour.until(tour.Solo(e), SCREEN_MAP)        # FILE 1 is a used one from here on
    e.tick(60)
    button_reset(e)
    tour.until(tour.Solo(e), 0x28, 'start')
    e.tick(120)
    m = [[e.m[0x9800 + r * 32 + c] for c in range(32)] for r in range(32)]
    lcdc = e.m[0xFF40]
    img = []

    for y in range(144):
        row = []
        for x in range(160):
            t = m[y // 8][x // 8]
            a = (0x8000 + t * 16) if (lcdc & 0x10 or t >= 0x80) else 0x9000 + t * 16
            lo, hi = e.m[a + (y % 8) * 2], e.m[a + (y % 8) * 2 + 1]
            b = 7 - x % 8
            row.append(((lo >> b) & 1) | (((hi >> b) & 1) << 1))
        img.append(row)

    e.stop()
    record("file_select_idx", {"scx": 0, "scy": 0, "img": img})


if __name__ == "__main__":
    main()
