#!/usr/bin/env python3
"""The HI-SCORE AWARD screen ($2B): after THE END, the game shows it when stage 11's score is at least the threshold
in the table at $268A (230,000; 1F:$5804 calls $263A), else the ranking.

Beats stage 11 in a tour.Pair, raises the score during THE END and presses on. Saves both runs' states at the screen's
first frame in project-data/kbb/award/states/, and shots every STEP frames.

usage: award.py [STEP]
"""

import sys

import reach
import scenes
import tour
from kbbemu import ROOT

W_SCORE = range(0xC1C0, 0xC1C6)    # six digits, most significant at $C1C5
AWARD = 0x2B
STATES = ROOT / "project-data/kbb/award/states"
SHOTS = ROOT / "project-data/kbb/award/shots"


def to_award(e):
    """From boot through stage 11's boss and the ending to the award screen's first frame."""
    reach.to_ending(e, 'the_end')
    return from_the_end(e)


def from_the_end(e):
    """From THE END on to the award screen's first frame (raises the score first)."""
    for a in W_SCORE:
        e.m[a] = 9
    seen = []
    for f in range(20000):
        sid = e.screen_id()
        if not seen or seen[-1] != sid:
            seen.append(sid)
        if sid == AWARD:
            return seen
        if sid in reach.WAIT_FOR_A and f % 150 == 100:
            e.pb.button_press('a')
        elif f % 150 == 106:
            e.pb.button_release('a')
        e.tick(1)
    raise RuntimeError('award screen not reached: ' + ' '.join('%02X' % s for s in seen))


def main(step=8):
    STATES.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    p = tour.Pair()
    e = scenes.Mirror(p)
    seen = to_award(e)
    print('screens after THE END:', ' '.join('%02X' % s for s in seen))
    for name, emu in (('dx', p.dx), ('orig', p.ref)):
        with open(STATES / ('award_%s.state' % name), 'wb') as fp:
            emu.pb.save_state(fp)
    n = 0
    while p.screen_id() == AWARD and n < 2000:
        if n % step == 0:
            p.dx.screen().save(SHOTS / ('dx_%04d.png' % n))
            p.ref.screen().save(SHOTS / ('orig_%04d.png' % n))
        p.tick(1)
        n += 1

    print('award screen shown for %d frames; next screen %02X' % (n, p.screen_id()))
    p.dx.stop()
    p.ref.stop()


if __name__ == '__main__':
    main(*(int(a) for a in sys.argv[1:]))
