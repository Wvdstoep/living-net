"""Life 7B step 4: the approach curriculum. Every level starts with the thing in view and at its distance/heading; promotion and demotion
within stage 2; the hard old test placement is untouched; the house state keeps the level."""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np


def _home(seed=5):
    from school.homelife import Home7
    L = Home7(seed, 'gemini', real='test', ir_width=64, talk=True); L.day = 5; L.circumstances(); L.ladder_on = True; L.ladder = 2; return L


def test_levels_place_in_view():
    L = _home()
    for lv, (d0, d1, amax, side, steps) in L.L2.items():
        n = 0
        for k in range(12):
            L.rng = np.random.default_rng(100 * lv + k); L.x, L.y = L.STAND[k % 4][:2]
            P = L.ladder_place(2, level=lv)
            if P is None: continue
            n += 1; tx, ty = P['target'][1:]; d = math.hypot(tx - P['x'], ty - P['y']); a = abs((math.atan2(ty - P['y'], tx - P['x']) - P['h'] + math.pi) % (2 * math.pi) - math.pi)
            assert d0 - 1e-6 <= d <= d1 + 1e-6 and a <= amax + 1e-6 and (side == 0 or a >= side - 1e-6), (lv, d, a)
            t = next(t for t in L.things_now() if t[0] == P['target'][0]); assert L._visible_from(P['x'], P['y'], P['h'], t)
            assert P['steps'] == steps and P['level'] == lv
        assert n >= 8, (lv, n)


def test_old_test_placement_unchanged():
    L = _home(); rng = np.random.default_rng(70 + 2); P = L.ladder_place(2, rng=rng)
    assert 'level' not in P and P['steps'] == 10


def test_promotion_and_demotion():
    L = _home(); assert L.l2 == 0
    for _ in range(6): L.ladder_today.append((2, 1, 1, True))
    L.ladder_decide(); assert L.l2 == 1 and L.ladder == 2
    for lv in (2, 3):
        for _ in range(6): L.ladder_today.append((2, 1, 1, True))
        L.ladder_decide(); assert L.l2 == lv
    for _ in range(6): L.ladder_today.append((2, 1, 1, True))
    L.ladder_decide(); assert L.ladder == 3 and L.l2 == 3
    for _ in range(12): L.ladder_today.append((3, 0, 0, True))
    L.ladder_decide(); assert L.ladder == 2 and L.l2 == 3                 # back from 3: the hardest level of 2
    for _ in range(12): L.ladder_today.append((2, 0, 0, True))
    L.ladder_decide(); assert L.l2 == 2
    L.l2 = 0; L.ladder_hist['2.0'] = []
    for _ in range(12): L.ladder_today.append((2, 0, 0, True))
    L.ladder_decide(); assert L.ladder == 1


def test_lesson_runs_and_counts_per_level():
    L = _home(); L.circ['family_here'] = True; L.hour = 15.0; L.x, L.y = L.STAND[0][:2]; L.rng = np.random.default_rng(3)
    L.cmd = (0.3, 0.0, False); n = 0
    for mv, said, p in L.ladder_lesson(2): m = L.moment(mv, said); n += 1
    assert n > 3 and '2.0' in L.ladder_stats and L.ladder_stats['2.0'][0] == 1, L.ladder_stats


def test_home_state_keeps_level():
    from school.run_life import home_state, home_restore
    A = _home(); A.l2 = 2; A.ladder_hist = {1: [1, 1], '2.2': [1, 0]}; s = json.loads(json.dumps(home_state(A)))
    B = _home(9); home_restore(B, s); assert B.l2 == 2 and B.ladder == 2 and B.ladder_hist == {1: [1, 1], '2.2': [1, 0]}


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
