#!/usr/bin/env python3
"""Structure check of the scenes the stage tour doesn't reach: every stage's boss (fight,
defeat, stage clear, ranking), the four bonus games, and the ending and credits. Both runs
(DX and the CGB-header original) are driven in step by reach.py through a mirror that sends
every button and poke to both. Reports go to project-data/kbb/tour-check/ (scene_*.png,
summary.txt).

The HI-SCORE AWARD ($2B) comes after THE END when stage 11's score is high enough (award.py).

usage: scenes.py boss STAGE... | bonus GAME... | ending | award
"""

import sys

import award as award_route
import reach
import tour


class _Mem:
    def __init__(self, p):
        self.p = p

    def __getitem__(self, a):
        return self.p.dx.m[a]

    def __setitem__(self, a, v):
        self.p.dx.m[a] = v
        self.p.ref.m[a] = v


class _Pad:
    def __init__(self, p):
        self.p = p

    def button_press(self, b):
        self.p.dx.pb.button_press(b)
        self.p.ref.pb.button_press(b)

    def button_release(self, b):
        self.p.dx.pb.button_release(b)
        self.p.ref.pb.button_release(b)


class Mirror:
    """reach.py's view of one emulator, driving both runs of a tour.Pair."""

    def __init__(self, p):
        self.p, self.m, self.pb = p, _Mem(p), _Pad(p)

    def tick(self, n=1):
        self.p.tick(n)

    def press(self, b, hold=6, wait=40):
        self.p.press(b, hold, wait)

    def screen_id(self):
        return self.p.screen_id()

    def screen(self):
        return self.p.dx.screen()


BURST = (0, 7, 23, 61)


def check(p, name, results):
    tour.check(p, 'scene_' + name, frames=BURST, results=results)


def boss(stage, results):
    p = tour.Pair()
    e = Mirror(p)
    reach.to_boss_fight(e, stage)
    check(p, 's%02d_boss_fight' % stage, results)
    if stage == 11:
        reach.defeat_boss(e, 'defeat')
        check(p, 's11_boss_defeat', results)
        for scene in ('ending_art', 'ending', 'credits'):
            reach.defeat_boss(e, scene)
            p.tick(90)
            check(p, 'ending_' + scene, results)
        for i in range(4):
            p.tick(1500)
            check(p, 'ending_credits_%d' % i, results)
        for scene in ('credits_end', 'the_end', 'ranking'):
            reach.defeat_boss(e, scene)
            p.tick(90)
            check(p, 'ending_' + scene, results)
    else:
        for scene in ('defeat', 'clear', 'ranking'):
            reach.defeat_boss(e, scene)
            if scene != 'defeat':
                p.tick(60)
            check(p, 's%02d_boss_%s' % (stage, scene), results)

    p.dx.stop()
    p.ref.stop()


def bonus(game, results):
    p = tour.Pair()
    e = Mirror(p)
    reach.to_bonus(e, game)
    check(p, 'bonus_%02X_start' % game, results)
    p.tick(240)
    check(p, 'bonus_%02X_later' % game, results)
    p.dx.stop()
    p.ref.stop()


def award(results):
    p = tour.Pair()
    e = Mirror(p)
    award_route.to_award(e)
    p.tick(60)
    check(p, 'award_in', results)
    for i in range(3):          # the joystick's three poses come and go over ~400 frames
        p.tick(130)
        check(p, 'award_%d' % i, results)
    p.dx.stop()
    p.ref.stop()


def main(kind, args):
    results = []
    try:
        if kind == 'boss':
            for s in args:
                boss(int(s), results)
        elif kind == 'bonus':
            for g in args:
                bonus(int(g, 16), results)
        elif kind == 'award':
            award(results)
        else:
            boss(11, results)
    finally:
        with open(tour.OUT / 'summary.txt', 'a') as fp:
            fp.write('\n'.join(results) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
