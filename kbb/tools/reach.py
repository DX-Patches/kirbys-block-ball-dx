"""Drive Kirby's Block Ball in PyBoy to its boss fights, bonus games, ending and credits.

Every function takes a kbbemu.Emu and returns once it sits at the scene.

usage: reach.py boss N | bonus 17..1A | ending [scene]   [orig]     (writes reach.png and reach.state in the cwd)
"""

import sys

from kbbemu import (CLEAR, Emu, ORIG_ROM, PLAYING, READY, SCREEN_MAP, W_LIVES, W_ROUND, W_SCREEN, W_STAGE, W_STATE,
                    oam_dump)

W_BALL_X, W_BALL_Y = 0xC1B2, 0xC1B4
W_COUNTERS = range(0xC173, 0xC191)
W_RECORDS = [0xC2F7 + 0x13 * i for i in range(5)]
W_BOSS_PHASE, W_ARENA_HP = 0xD36D, 0xD910
W_ITEM_FLAGS, W_ITEM_X, W_ITEM_Y = 0xD36F, 0xD373, 0xD375
W_MAP_CURSOR = 0xC0A2
W_UNLOCK = range(0xDFF1, 0xDFFD)
HUD_BAR_CAP = 0x9C04

SCREEN_FILE = 0x28
SCREENS = {'clear': 0x0F, 'ranking': 0x16, 'map': SCREEN_MAP, 'ending_art': 0x10, 'ending': 0x11, 'credits': 0x12,
           'credits_end': 0x13, 'the_end': 0x14, 'title': 0x2A}
BUTTONS = ('left', 'right', 'a', 'b', 'start', 'up', 'down', 'select')
WAIT_FOR_A = (0x14, 0x16)
WAIT_FOR_B = 0x1C       # stage 11 can stop here until B is pressed

BONUS_KEYS = {0x18: ('right',), 0x19: ('left',), 0x17: ('right', 'down'), 0x1A: ('left', 'down')}


def release_all(e):
    for b in BUTTONS:
        e.pb.button_release(b)


def screen_id(e):
    return e.m[W_SCREEN]


def to_map(e):
    """Boot, press through the title and file select, stop on the world map."""
    e.tick(700)
    for _ in range(80):
        if screen_id(e) == SCREEN_FILE:
            break
        e.press('start', 6, 80)
    for _ in range(80):
        if screen_id(e) == SCREEN_MAP:
            break
        e.press('a', 6, 50)
    e.tick(30)


def to_stage(e, stage):
    """Boot to the map and enter `stage` (1-11); returns on round 1's screen."""
    to_map(e)
    e.press('a', 6, 2)
    e.m[W_STAGE] = stage
    for _ in range(80):
        if screen_id(e) == 0x1A + stage:
            return
        e.press('a', 6, 50)
    raise RuntimeError('stage %d not entered (screen %02X)' % (stage, screen_id(e)))


def _track_ball(e, f):
    """One frame of paddle play: A launches, left/right keep the paddle under the ball."""
    release_all(e)
    if e.m[W_STATE] == READY:
        if f % 20 < 6:
            e.pb.button_press('a')
        return
    sp = oam_dump(e)
    pad = [s for s in sp if s[2] == 9 and s[0] >= 130]
    ball = [s for s in sp if s[2] == 0 and 0 < s[0] < 150]
    if not pad or not ball:
        return
    px, bx = min(s[1] for s in pad) + 8, ball[0][1] + 4
    if bx < px - 3:
        e.pb.button_press('left')
    elif bx > px + 3:
        e.pb.button_press('right')


def boss_round_index(stage):
    """0-based round holding the mini-boss; the arena boss comes after it."""
    return 5 if stage == 11 else 3


def in_arena(e):
    return e.m[HUD_BAR_CAP] == 0x10


def _alive_records(e):
    return [b for b in W_RECORDS
            if e.m[b] >= 0x0F and e.m[b + 1] not in (0xFD, 0xFE, 0xFF) and e.m[b + 0x11] > 0]


def _hit_records(e):
    """Put the ball on the first living boss record, or on the dropped star once it is dead."""
    alive = _alive_records(e)
    if alive:
        e.m[W_BALL_X] = e.m[alive[0] + 3]
        e.m[W_BALL_Y] = e.m[alive[0] + 5] + 2
    elif e.m[W_ITEM_FLAGS] & 0x80:
        e.m[W_BALL_X], e.m[W_BALL_Y] = e.m[W_ITEM_X], e.m[W_ITEM_Y]


# The arena bosses differ in size and path, so sweep the ball over the arena instead of aiming.
_GRID = [(x, y) for y in (0x50, 0x60, 0x48, 0x70) for x in (0x58, 0x48, 0x68, 0x38, 0x78)]


def _hit_arena(e, f):
    e.m[W_BALL_X], e.m[W_BALL_Y] = _GRID[(f // 8) % len(_GRID)]


def to_boss_fight(e, stage, settle=90, limit=60000):
    """From boot to the stage's arena boss with the ball in flight, `settle` frames after launch.

    Rounds before the mini-boss end through the game's own clear state, the counters zeroed first so the next round
    starts clean; the mini-boss dies to real ball hits.
    """
    to_stage(e, stage)
    return to_boss_fight_from_stage(e, stage, settle, limit)


def to_boss_fight_from_stage(e, stage, settle=90, limit=60000):
    """to_boss_fight, starting on the stage's first round."""
    boss_idx = boss_round_index(stage)
    quiet = 0
    for f in range(limit):
        _track_ball(e, f)
        st = e.m[W_STATE]
        if st == PLAYING and not in_arena(e):
            rnd = e.m[W_ROUND]
            if rnd < boss_idx and quiet >= 150:
                for a in W_COUNTERS:
                    e.m[a] = 0
                e.m[W_STATE] = CLEAR
            elif rnd == boss_idx and f % 50 == 25:
                _hit_records(e)

        quiet = quiet + 1 if st == PLAYING else 0
        if e.m[W_LIVES] < 3:
            e.m[W_LIVES] = 3
        if st == WAIT_FOR_B and f % 120 == 0:
            e.press('b', 4, 0)
        e.tick(1)
        if in_arena(e) and e.m[W_STATE] == PLAYING:
            for g in range(settle):
                _track_ball(e, g)
                e.tick(1)
            release_all(e)
            return f

    raise RuntimeError('boss arena of stage %d not reached' % stage)


def defeat_boss(e, until='map', limit=40000):
    """From the arena fight on to a scene: 'defeat' (boss down), a name from SCREENS, or a screen id.

    Lives are not poked while the boss HP is 0, or the lives-bonus tally would never end.
    """
    target = SCREENS.get(until, until)
    stage = e.m[W_STAGE]
    dead_for = 0
    beaten = False
    for f in range(limit):
        if not beaten:
            _track_ball(e, f)
            if e.m[W_STATE] == PLAYING and f % 8 == 0:
                _hit_arena(e, f)
            dead_for = dead_for + 1 if e.m[W_ARENA_HP] == 0 else 0
            if e.m[W_LIVES] < 3 and not dead_for:
                e.m[W_LIVES] = 3
            # Stages 1 and 7 revive their boss 65-250 frames after the first HP 0; stage 11 never sets $D36D.
            beaten = (e.m[W_BOSS_PHASE] >= 5 or dead_for >= (60 if stage == 11 else 300)
                      or screen_id(e) != 0x1A + stage)
            if beaten:
                release_all(e)
                if until == 'defeat':
                    return f
        else:
            sid = screen_id(e)
            if sid == target:
                return f
            if sid in WAIT_FOR_A and f % 150 == 100:
                e.pb.button_press('a')
            elif f % 150 == 106:
                e.pb.button_release('a')

        e.tick(1)

    raise RuntimeError('boss not beaten / %s not reached' % (until,))


def unlock_bonus_board(e):
    """On the map: mark every stage cleared and press B on stage 11's node, which opens the bonus board."""
    for a in W_UNLOCK:
        e.m[a] = 0xFF
    e.m[W_STAGE] = 11
    e.tick(5)
    e.press('b', 6, 40)
    for _ in range(40):
        if e.m[W_STATE] == 4 and e.m[W_MAP_CURSOR] == 5:
            return
        e.tick(10)
    raise RuntimeError('bonus board did not open')


def to_bonus(e, game, settle=90):
    """From boot to a bonus game: $17 AIR HOCKEY, $18 UP CLOUD, $19 UP DOWN, $1A STAR CATCHER."""
    to_map(e)
    unlock_bonus_board(e)
    for b in BONUS_KEYS[game]:
        e.press(b, 4, 60)
    e.press('a', 6, 10)
    for _ in range(60):
        if screen_id(e) == game:
            e.tick(settle)
            return
        e.tick(10)
    raise RuntimeError('bonus game %02X not reached (screen %02X)' % (game, screen_id(e)))


def to_ending(e, until='credits'):
    """Beat stage 11's boss, then run on to an ending scene (name from SCREENS, or a screen id)."""
    to_boss_fight(e, 11)
    return defeat_boss(e, until)


def _save(e, path):
    with open(path, 'wb') as fp:
        e.pb.save_state(fp)


if __name__ == '__main__':
    import structcheck
    args = [a for a in sys.argv[1:] if a != 'orig']
    structcheck.make_ref_rom()
    emu = Emu(ORIG_ROM, cgb=False) if 'orig' in sys.argv else Emu(structcheck.REF_ROM, cgb=True)
    if args[0] == 'boss':
        to_boss_fight(emu, int(args[1]))
    elif args[0] == 'bonus':
        to_bonus(emu, int(args[1], 16))
    else:
        to_ending(emu, args[1] if len(args) > 1 else 'credits')
    emu.screen().save('reach.png')
    _save(emu, 'reach.state')
    print('screen %02X' % screen_id(emu))
