#!/usr/bin/env python3
"""Capture the original Game Over screen ($27) for its design: the poses of Kirby's animation
with the cursor on CONTINUE, then on END (map rows 7..13, cols 0..6 change; the tile data stays). Writes
project-data/kbb/snapshots/game_over.json."""

from kbbemu import Emu, ORIG_ROM, SCREEN_MAP, W_LIVES, record


def bg_addr(t):
    return 0x8000 + t * 16 if t >= 0x80 else 0x9000 + t * 16


def main():
    e = Emu(ORIG_ROM, cgb=False)
    e.tick(700)
    e.press('start', 6, 80)
    for _ in range(80):
        if e.screen_id() == SCREEN_MAP:
            break
        e.press('a', 6, 50)

    e.tick(30)
    e.press('a', 6, 2)

    for _ in range(60):
        e.press('a', 6, 10)
        if e.screen_id() == 0x1B:
            break

    e.m[W_LIVES] = 1
    for i in range(6000):
        e.tick(1)
        if i % 60 == 0:
            e.press('a', 4, 4)
        if e.screen_id() == 0x27:
            break

    e.tick(90)
    assert e.screen_id() == 0x27

    poses, data = [], {}
    for f in range(200):
        e.tick(1)
        m = [[e.m[0x9800 + r * 32 + c] for c in range(32)] for r in range(32)]
        if m not in poses:
            poses.append(m)
        for r in range(18):
            for c in range(20):
                t = m[r][c]
                raw = bytes(e.m[bg_addr(t) + k] for k in range(16))
                data.setdefault(t, set()).add(raw)

    e.press('down', 4, 10)
    end_poses = []
    for f in range(200):
        e.tick(1)
        m = [[e.m[0x9800 + r * 32 + c] for c in range(32)] for r in range(32)]
        if m not in end_poses:
            end_poses.append(m)
        for r in range(18):
            for c in range(20):
                t = m[r][c]
                data.setdefault(t, set()).add(bytes(e.m[bg_addr(t) + k] for k in range(16)))

    changing = sorted('%02X' % t for t, v in data.items() if len(v) > 1)
    out = {"lcdc": e.m[0xFF40], "scx": e.m[0xFF43], "scy": e.m[0xFF42], "map": poses[0],
           "poses": poses, "end_poses": end_poses,
           "vram_8000": bytes(e.m[a] for a in range(0x8000, 0x9800)).hex()}

    e.stop()
    record("game_over", out)
    print(len(poses), "+", len(end_poses), "maps; tiles whose data changes:", changing or "none")


if __name__ == "__main__":
    main()
