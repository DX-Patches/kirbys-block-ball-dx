#!/usr/bin/env python3
"""Tour of Kirby's Block Ball DX with the structure check at every stop.

The DX and the original (structcheck.RefEmu) run in lockstep in PyBoy with the same buttons and pokes. At each stop a
burst of frames is compared; the one with the most marks is saved in project-data/kbb/tour-check/, and summary.txt
lists the counts. A stop whose two runs fall out of step (different screens) is reported, not compared.

usage: tour.py [stop ...]     menus, s1..s11 (a stage's start), r1..r11 (its other rounds), b1..b11 (the bonus game);
default all
"""

import random
import sys

from kbbemu import (CLEAR, DX_ROM, Emu, HUD_ROUND, PLAYING, ROOT, ROUND_SCREENS, SCREEN_MAP, W_BLOCKS, W_FRAME, W_LIVES,
                    W_STAGE, W_STATE)
import structcheck as S

OUT = ROOT / "project-data/kbb/tour-check"


class Pair:
    def __init__(self):
        self.dx = Emu(DX_ROM)
        self.ref = S.RefEmu()
        self.rng = random.Random(1)
        self.moves, self.gf, self.last = [], {}, {}
        self.playing = False
        self.clear_until, self.calm = 0, {}

    def screen_id(self):
        return self.dx.screen_id()

    def poke(self, addr, value):
        self.dx.m[addr] = value
        self.ref.m[addr] = value

    def tick(self, n=1):
        # DX turns the screen off for each screen's setup, so the runs drift a frame or two
        # apart; the original is held or advanced by the game's own frame counter.
        for _ in range(n):
            self._step(self.dx)
            for _ in range(4):
                if (self.ref.m[W_FRAME] - self.dx.m[W_FRAME]) & 0xFF < 0x80:
                    break
                self._step(self.ref)

    def press(self, btn, hold=6, wait=40):
        """Held until each run has read it on `hold` of its own frames: a run held back while the
        other finishes a longer load would otherwise miss a short press."""
        runs = (self.dx, self.ref)
        for e in runs:
            e.pb.button_press(btn)
        start = {e: e.m[W_FRAME] for e in runs}
        for _ in range(hold + 300):
            self.tick(1)
            if all((e.m[W_FRAME] - start[e]) & 0xFF >= hold for e in runs):
                break
        for e in runs:
            e.pb.button_release(btn)
        self.tick(wait)

    def play(self, n=1):
        """Random play keyed to each run's own game frames, so both runs see the same buttons on
        the same game frame. Keeps lives up."""
        self.playing = True
        self.tick(n)
        self.playing = False
        for e in (self.dx, self.ref):
            for b in ('left', 'right', 'a', 'b'):
                e.pb.button_release(b)

    def _step(self, e):
        e.tick(1)
        if not self.playing:
            return
        if e.m[W_LIVES] < 3:
            e.m[W_LIVES] = 3
        cnt = e.m[W_FRAME]
        if cnt == self.last.get(e):
            return
        self.last[e] = cnt
        self.gf[e] = gf = self.gf.get(e, 0) + 1
        rnd = e.m[HUD_ROUND] - 0x60
        if self.clear_until and e.screen_id() in ROUND_SCREENS and e.m[W_STATE] == PLAYING:
            self.calm[e] = self.calm.get(e, 0) + 1
            if rnd < self.clear_until and self.calm[e] > 120:
                e.m[W_BLOCKS] = 0
                e.m[W_STATE] = CLEAR   # the game's own round-clear state
        else:
            self.calm[e] = 0

        while len(self.moves) <= gf // 18:
            self.moves.append(self.rng.choice(('left', 'right', 'a', 'a', 'b')))
        if gf % 18 == 0:
            e.pb.button_press(self.moves[gf // 18])
        elif gf % 18 == 8:
            for b in ('left', 'right', 'a', 'b'):
                e.pb.button_release(b)

    def in_step(self):
        return self.dx.screen_id() == self.ref.screen_id()

    def stop(self):
        self.dx.stop()
        self.ref.stop()


class Solo:
    """A single emulator for until(), to_map() and to_stage()."""

    def __init__(self, e):
        self.e = e

    def screen_id(self):
        return self.e.screen_id()

    def tick(self, n=1):
        self.e.tick(n)

    def press(self, b, hold=6, wait=40):
        self.e.press(b, hold, wait)

    def poke(self, a, v):
        self.e.m[a] = v


def until(p, screen, btn='a', tries=80):
    for _ in range(tries):
        if p.screen_id() == screen:
            return
        p.press(btn, 6, 50)
    raise RuntimeError('screen %02X not reached (at %02X)' % (screen, p.screen_id()))


def to_map(p):
    until(p, 0x28, 'start')
    until(p, SCREEN_MAP)


def to_stage(p, stage):
    """press() holds buttons for pair ticks, not game frames, so the stage is poked once both runs
    show the border line screen (which takes the stage number from $C1BD), not on the map."""
    to_map(p)
    p.tick(30)
    p.press('a', 6, 2)
    runs = (p.dx, p.ref) if hasattr(p, 'ref') else (p,)
    for _ in range(600):
        if all(1 <= e.screen_id() <= 0x0C for e in runs):
            break
        p.tick(1)
    p.tick(10)
    p.poke(W_STAGE, stage)
    until(p, 0x1A + stage)


def check(p, name, frames=(0, 7, 23, 61), advance=None, results=None):
    """Structure check over a burst of frames; saves the frame with the most marks."""
    worst = None
    tl = ta = 0
    last = 0
    for f in frames:
        (advance or p.tick)(f - last)
        last = f
        if not p.in_step():
            line = f"{name:24s} OUT OF STEP dx {p.dx.screen_id():02X} ref {p.ref.screen_id():02X}"
            print(line)
            if results is not None:
                results.append(line)
            return

        ref, dx = p.ref.screen(), p.dx.screen()
        lost, added = S.compare(ref, dx)
        tl += len(lost)
        ta += len(added)
        if worst is None or len(lost) + len(added) > worst[0]:
            worst = (len(lost) + len(added), ref, dx, lost, added)

    OUT.mkdir(parents=True, exist_ok=True)
    _, ref, dx, lost, added = worst
    S.report_image(ref, dx, lost, added).save(OUT / f"{name}.png")
    line = f"{name:24s} screen {p.screen_id():02X}  lost {tl:5d}  added {ta:5d}"
    print(line)
    if results is not None:
        results.append(line)


def stop_menus(results):
    p = Pair()
    p.tick(560)
    check(p, 'title_slide', frames=(0, 20, 40), results=results)
    p.tick(200)
    check(p, 'title', frames=(0, 13, 29, 41, 57, 90, 133), results=results)
    until(p, 0x28, 'start')
    p.tick(60)
    check(p, 'file_select', results=results)
    until(p, SCREEN_MAP)
    check(p, 'world_map', frames=(0, 13, 37, 71, 119), results=results)
    p.stop()


def stop_stage(stage, results):
    p = Pair()
    to_stage(p, stage)
    check(p, f's{stage:02d}_r1_start', frames=(20, 60, 90), results=results)
    p.play(60)
    check(p, f's{stage:02d}_r1_play', frames=(0, 31, 97, 211, 400), advance=p.play, results=results)
    p.press('start', 6, 30)
    check(p, f's{stage:02d}_pause', frames=(0, 9), results=results)
    p.press('start', 6, 10)
    p.stop()


def stop_rounds(stage, results):
    """Rounds 2..4 and the boss round, reached through the game's round-clear state."""
    p = Pair()
    to_stage(p, stage)
    p.clear_until = 5
    for rnd in (2, 3, 4, 5):
        for _ in range(400):
            p.play(30)
            if (p.screen_id() in ROUND_SCREENS and p.dx.m[HUD_ROUND] - 0x60 == rnd
                    and p.dx.m[W_STATE] == PLAYING):
                break
            if p.screen_id() == SCREEN_MAP:
                p.press('a', 6, 30)
        else:
            results.append(f"s{stage:02d}_r{rnd} not reached")
            print(results[-1])
            break

        p.play(60)
        check(p, f's{stage:02d}_r{rnd}', frames=(0, 41, 160, 400, 900) if rnd == 5 else (0, 41, 160),
              advance=p.play, results=results)

    p.stop()


def stop_bonus(stage, results):
    """The bonus game after round 2."""
    p = Pair()
    to_stage(p, stage)
    p.clear_until = 3
    for _ in range(600):
        p.play(20)
        sid = p.screen_id()
        if sid == SCREEN_MAP:
            p.press('a', 6, 30)
        elif sid not in ROUND_SCREENS and sid not in range(0x01, 0x0D):
            break
    else:
        results.append(f"b{stage:02d} no bonus game reached")
        print(results[-1])
        p.stop()
        return

    p.tick(120)
    check(p, f'b{stage:02d}_bonus_{p.screen_id():02X}', frames=(0, 30, 90, 200, 400, 700),
          advance=p.play, results=results)
    p.stop()


STOPS = {'menus': stop_menus}
STOPS.update({f'b{n}': (lambda n: lambda r: stop_bonus(n, r))(n) for n in range(1, 12)})
STOPS.update({f'r{n}': (lambda n: lambda r: stop_rounds(n, r))(n) for n in range(1, 12)})
STOPS.update({f's{n}': (lambda n: lambda r: stop_stage(n, r))(n) for n in range(1, 12)})


def main(names):
    results = []
    for n in names or list(STOPS):
        STOPS[n](results)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / 'summary.txt', 'a') as fp:
        fp.write('\n'.join(results) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
