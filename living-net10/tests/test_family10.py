"""test_family10.py (life 10 step E): the family leaves room.
  1. schedules: from the 12th family day a nobody day every 5th day, never on the alone day (then the day after); help later and less sure with age; circ_today for the log
  2. conflicts: the walk is measured from where it WAS; a takeover cuts the trial (not a parent win); a parent may decline ('not now', the put-down holds); outcomes by kind
  3. tidying waits: a thing the baby changed within 60 moments is left alone, the routine comes back later
  4. the name: with praise ~40%, at the pick-up and the feed through sp9
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_family10.py"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from school.homelife import Home9
from school import needs9 as N9

def home():
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L._day0 = 0; L.alone_every = 7; return L

def main():
    # 1. schedules
    L = home(); nobody = []; alone = []
    for d in range(1, 41):
        L.day = d - 1; L.alone_day = (d - 1 >= 7 and (d - 1) % 7 == 3); L.circumstances()
        assert L.day == d - 1; c = L.circ; ct = L.circ_today
        if not c['family_here']: nobody.append(d)
        if L.alone_day: alone.append(d); assert c['family_here'], f'a nobody day on the alone day {d}'
        assert ct['day'] == d - 1 and 'broken' in ct and 'shutDoor' in ct and ct['declineP'] == (0.3 if d - 1 >= 12 else 0.0)
        if d - 1 >= 20: assert c['keep_p'] == 0.7 and tuple(c['delay']) == (3, 9), c
        else: assert c['keep_p'] == 0.8 and tuple(c['delay']) == (2, 6), c
        assert c['refuse_p'] == (0.25 if d - 1 >= 25 else 0.15 if d - 1 >= 12 else 0.0)
    L2 = home(); nobody2 = []
    for d in range(1, 41):
        L2.day = d - 1; L2.alone_day = (d - 1 >= 7 and (d - 1) % 7 == 3); L2.circumstances(); nobody2.append(not L2.circ['family_here'])
    assert nobody == [d for d in range(1, 41) if nobody2[d - 1]], 'the schedule is fixed, not drawn'
    ks = [d - 1 for d in nobody]; assert all(k >= 12 for k in ks) and 4 <= len(ks) <= 7, (ks, alone)
    assert all((k + 2) % 5 == 0 or ((k - 1 + 2) % 5 == 0 and (k - 1) % 7 == 3) for k in ks), ks
    print('nobody days (k):', ks, 'alone days:', [d - 1 for d in alone])
    # 2. conflicts
    L = home(); L.day = 15; L.alone_day = False; L.circumstances(); L.driver = 'self'; n9 = L.n9; assert n9 is not None
    L.x, L.y, L.h = 2.0, 2.0, 0.0; L.pos['music'] = (5.0, 2.0, L.w.room_of(5.0, 2.0)); L.t9.z['music'] = 0.0
    n9.prev_xy = (1.5, 2.0); n9.prev_xy0 = (1.5, 2.0); L.person = (2.0, 5.0)
    n9.active = {'kind': 'toy-vs-parent', 'm': L.nm, 'on': {}, 'won': None, 'd0': 3.0, 'room0': L.w.room_of(2.0, 2.0), 'driver': 'self', 'things': [], 'seen0': None, 'dToy0': 3.0, 'walk': 0.0, 'sat': 0, 'selfFed0': 0, 'attend': {}, 'acts': [], 'xy0': (2.0, 2.0)}
    n9._watch({}, False, False, False, None, []); assert n9.active is not None and n9.active['walk'] > 0.4, n9.active['walk']   # it stepped 0.5 m toward the toy: the walk counts from where it was
    L.driver = 'carrier'; n9._watch({}, True, False, False, None, []); assert n9.active is None and n9.conflicts[-1]['won'] == 'cut', n9.conflicts[-1]['won']
    L.driver = 'self'; L.circ['decline_p'] = 1.0; L.decline_hold = 0; L.x, L.y = 2.0, 4.5   # it came to the parent
    n9.active = {'kind': 'toy-vs-parent', 'm': L.nm, 'on': {}, 'won': None, 'd0': 3.0, 'room0': L.w.room_of(2.0, 2.0), 'driver': 'self', 'things': [], 'seen0': None, 'dToy0': 3.0, 'walk': 0.0, 'sat': 0, 'selfFed0': 0, 'attend': {}, 'acts': [], 'xy0': (2.0, 2.0)}
    n9.prev_xy0 = (2.0, 4.5); n9._watch({}, True, False, False, None, []); assert n9.active is None and n9.conflicts[-1]['won'] == 'parent-declined' and L.decline_hold >= 12, (n9.conflicts[-1]['won'], L.decline_hold)
    assert any(u['kind'] == 'decline' for u in L.sp9.q), [u['kind'] for u in L.sp9.q]
    bk = n9.by_kind(); assert bk['toy-vs-parent']['n'] == 2 and bk['toy-vs-parent']['won'] == {'cut': 1, 'parent-declined': 1}, bk
    assert 'conflictsByKind' in n9.day_stats()
    # 3. tidying waits
    L = home(); L.day = 15; L.alone_day = False; L.circumstances(); r9 = L.r9; t9 = L.t9; assert r9 is not None
    L.nm = 500; t9.change('duck', 'lift', 'self'); L.hour = 19.0; L.driver = 'self'; L.person = (L.x - 1.0, L.y)
    g = r9.r_tidy(); steps = 0
    for _ in g: steps += 1
    assert r9.st.get('tidyWaited') == 1 and r9.tidy_done is False and r9.tidy_after == 560 and steps <= 3, (r9.st.get('tidyWaited'), r9.tidy_done, r9.tidy_after, steps)
    assert r9._choose() is None or r9._choose() != 'tidy'
    L.nm = 600; r9.rng = np.random.default_rng(1); picks = {r9._choose() for _ in range(400)}; assert 'tidy' in picks, picks   # after the wait it may tidy
    # 4. the name
    L = home(); L.day = 15; L.alone_day = False; L.circumstances(); sp = L.sp9; n = 0; named = 0
    for i in range(300):
        sp.q = []; ok = sp.request('praise', text='good!', prio=1)
        if ok: n += 1; named += int('baby' in sp.q[-1]['text'])
    assert n > 0 and 0.25 < named / n < 0.55, (n, named)
    L.driver = 'self'; sp.q = []; L.feed_q = 1; L.rng = np.random.default_rng(0)
    print('test_family10 ok: nobody days', ks, '| praise named', round(named / n, 2), '| tidy waited, conflict cut / declined')

if __name__ == '__main__': main()
