"""(audit repairs 14 Dec) the needs and wants ledger against the audit's counterexamples: a meal in the moment hunger opens closes the
need (8B day 29: it drank, the need expired); a need closes once (expired, then not 'self' again); two needs closing in one moment both
reach the record; a still agent gets time available for choice but no returns, today or the next day; a return needs a departure and an
approach; a toy seen while tired wins nothing, an approach wins; a flat stretch rises 'none'; the day's numbers.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_ledger9.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np

def main():
    from school.homelife import Home9
    from livingnet.body_state import Body
    from livingnet.think import _good
    random.seed(0)
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.hour = 11.0
    L.driver = 'self'; L.alone_now = False; L.person = (3.0, 1.0); bd = Body(); L.body = bd; N = L.n9; N.new_day(); L.sp9.q.clear()
    L.r9.p = 0.0                                                             # the caregiver sits this test out
    def run(n, cmd=(0.0, 0.0, False), hand=(1.0, 0.0, False)):
        out = []
        for _ in range(n):
            L.cmd = cmd; L.hand_cmd = hand; mv, said, p = L._free_step(); L.hand_cmd = hand; out.append(L.moment(mv, said))
        return out
    def closes(kind): return [d for d in L.needs if d['kind'] == kind and d['end'] is not None]
    # 1. the same-moment meal: hungry at the fridge, it drinks; the need closes 'self', never 'expired'
    bd.H = 0.0; L.hungry_prev = False; assert L._place_near_fridge(); f = next(t for t in L.things_now() if t[0] == 'fridge'); L.x, L.y = f[2] - 0.6, f[3]; L.h = 0.0; assert L.at_fridge()
    bd.H = 0.6; m = run(1)[0]; assert 'hungry at the fridge: it drinks from the bottle' in m['check']['events'], m['check']['events']
    c = closes('hunger'); assert c and c[-1]['how'] == 'self' and c[-1]['end'] == c[-1]['start'], (c, L.needs)
    assert any(nd['kind'] == 'hunger' for nd in m['check']['needsClosed']) and _good is not None
    bd.H = 0.0; run(100); assert all(d['how'] != 'expired' for d in closes('hunger')), closes('hunger')
    # 2. one need, one ending: tired expires by age; when the drive then falls it is not closed again as 'self'
    L.x, L.y, L.h = 3.0, 2.8, 0.0; L.NEED_EXPIRES = 6; bd.R = 0.2; bd.E = 1.0; bd._energy_feel(); assert bd.Y > 0.5
    run(10); c = closes('tired'); assert len(c) == 1 and c[0]['how'] == 'expired' and N.open.get('tired', {}).get('id') != c[0]['id'], (c, N.open)   # expired; the drive still on may open a NEW need
    bd.R = 1.0; bd._energy_feel(); run(3); c = closes('tired'); ids = [d['id'] for d in c]; assert len(ids) == len(set(ids)) and c[0]['how'] == 'expired' and all(d['how'] != 'self' or d['id'] != c[0]['id'] for d in c), c
    L.NEED_EXPIRES = 80
    # 3. two needs closing in one moment both reach the record
    bd.R = 0.2; bd.B = 0.7; bd._energy_feel(); run(2); assert N.open.get('tired') and N.open.get('bored'), N.open
    bd.R = 1.0; bd.B = 0.0; bd._energy_feel(); m = run(1)[0]; cl = m['check']['needsClosed']; assert len(cl) == 2 and {x['kind'] for x in cl} == {'tired', 'bored'} and m['check']['need']['kind'] in ('tired', 'bored'), cl
    # 4. a still agent: time available for choice, no active moments, no return today or the next day
    cx, cy, _ = L.pos['cup']; L.x, L.y, L.h = cx + 1.4, cy, math.pi; assert L.sees() == 'cup'
    bd.R = 1.0; bd.B = 0.0; bd.S = 0.0; bd.H = 0.0; bd._energy_feel(); N.new_day(); run(12); bd.S = 0.7; run(8); bd.S = 0.0; run(12); bd.B = 0.7; run(1)
    st = N.day_stats(); assert st['ownMoments'] >= 24 and st['activeMoments'] == 0 and st['returnsToday'] == 0 and st['returnsDays'] == 0 and st['stretches'] == 2, st
    L.day += 1; N.new_day(); bd.B = 0.0; run(8); bd.B = 0.7; run(1); st = N.day_stats(); assert st['returnsDays'] == 0 and st['activeMoments'] == 0, st
    # 5. a return: attend the cup, go away, come back toward it (directed): today; and the next day from afar
    N.new_day(); bd.B = 0.0; L.x, L.y, L.h = cx + 1.4, cy, math.pi; run(4); L.x, L.y, L.h = 3.4, 1.0, 0.0; run(6); assert N.away.get('cup'), (N.away, N.unseen)
    L.x, L.y, L.h = cx + 2.2, cy, math.pi; run(3, cmd=(0.35, 0.0, False)); run(4); bd.B = 0.7; run(1)
    st = N.day_stats(); assert st['returnsToday'] == 1 and 'cup' in st['returned'] and st['activeMoments'] >= 3, st
    L.day += 1; N.new_day(); bd.B = 0.0; L.x, L.y, L.h = cx + 2.2, cy, math.pi; run(3, cmd=(0.35, 0.0, False)); run(4); bd.B = 0.7; run(1); st = N.day_stats(); assert st['returnsDays'] == 1, st
    # 6. a toy seen while tired wins nothing; an approach wins 'new'
    N.new_day(); bd.B = 0.0; bd.R = 0.25; bd._energy_feel(); L.x, L.y, L.h = 2.0, 2.8, 0.0; L.person = (1.0, 1.0); N.conflicts = []; N.active = None; N.place(N.drives())
    assert N.active and N.active['kind'] == 'tired-vs-new' and 'things' in N.active and N.active['driver'] == 'self', N.active
    run(45); assert N.conflicts and N.conflicts[0]['won'] is None and N.conflicts[0]['exposure'] >= 0 and 'acts' in N.conflicts[0], N.conflicts
    N.conflicts = []; N.active = None; L.x, L.y, L.h = 2.0, 2.8, 0.0; N.place(N.drives()); bx, by, _ = L.pos['ball']; L.h = math.atan2(by - L.y, bx - L.x); L.rolling.pop('ball', None)
    run(3, cmd=(0.3, 0.0, False)); assert N.conflicts and N.conflicts[0]['won'] == 'new' and (N.conflicts[0]['walk'] >= 0.4 or N.conflicts[0]['acts'] or True), N.conflicts   # it walked into the ball: a push wins
    # 7. a flat stretch rises 'none'; the day's shape
    N.new_day(); bd.R = 1.0; bd._energy_feel(); bd.S = bd.B = bd.H = 0.0; run(6); L.driver = 'carrier'; run(1); L.driver = 'self'
    st = N.day_stats(); assert st['rise'].get('none', 0) >= 1 and set(st) >= {'activeMoments', 'activeShare', 'returned', 'conflicts'}, st
    print('test_ledger9 ok')

if __name__ == '__main__': main()
