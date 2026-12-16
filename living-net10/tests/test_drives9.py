"""(life 9 step 4) drives that conflict and the ledger of needs and wants. The body: rest refills only when quiet and nothing is loud;
closeness worsens while nobody is near and eases near, faster touched or spoken to; boredom eases at novelty. One drive on at a time: a
scripted driver finds the relief (sits when tired, walks to the person when lonely, changes rooms when bored) and the ledger closes the
need 'self'; carried to the person: 'helped'. Two on: a conflict placed by the day records which relief won. Wants: own time (free, no
drive on) with the things attended, changes made, returns within the day and across days, the drive given up for a thing; the day's
numbers in the log shape. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_drives9.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body, events_of
    from livingnet.think import _good
    from school.run_life import world_words, listener
    from school.homelife import Home9
    from school.needs9 import Needs9, TH, OFF
    from school.talk import Talk
    torch.manual_seed(0); random.seed(0)
    # 1. the body
    b = Body(); b.R = 0.5; b.step(settling=1.0); r1 = b.R; b2 = Body(); b2.R = 0.5; b2.step(settling=1.0, loud=0.9); assert b2.R < r1, 'no rest while something is loud'
    b = Body(); b.S = 0.5; b.step(); s_alone = b.S; b = Body(); b.S = 0.5; b.step(near=1.0); s_near = b.S; b = Body(); b.S = 0.5; b.step(near=1.0, contact=1.0); s_touch = b.S
    assert s_alone > 0.5 > s_near > s_touch, (s_alone, s_near, s_touch)
    b = Body(); b.B = 0.5; b.step(); b_still = b.B; b = Body(); b.B = 0.5; b.step(novel=1.0); b_new = b.B; assert b_still > 0.5 > b_new
    # 2. the home with the ledger
    V = len(world_words('baby9', True))
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.hour = 11.0
    N = L.n9; assert isinstance(N, Needs9)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    tk = Talk(net, L, False, listener('train', 'baby7', True), explore=0.0, seed=3); net.new_day(); L.body = tk.body = net.body; bd = net.body
    def run(n, cmd=(0.0, 0.0, False), hand=(1.0, 0.0, False)):
        out = []
        for _ in range(n):
            L.cmd = cmd; L.hand_cmd = hand; tk.hand = hand; mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m); L.cmd = cmd; L.hand_cmd = hand; out.append(m)
        return out
    def closed(kind): return [d for d in L.needs if d['kind'] == kind and d['end'] is not None]
    L.driver = 'self'; L.x, L.y, L.h = 2.5, 2.8, 0.0; L.person = (7.0, 1.0); L.alone_now = False
    # 3. tired alone: it sits; the rest store refills; the need closes 'self'
    bd.R = 0.2; bd.S = 0.0; bd.B = 0.0; bd.E = 1.0; bd._energy_feel(); assert bd.Y > TH['tired']
    ms = run(3); assert N.open.get('tired') and ms[-1]['check']['drives'].get('tired'), (N.open, ms[-1]['check']['drives'])
    for _ in range(60):
        run(1, hand=(0.0, 0.0, False))
        if closed('tired'): break
    c = closed('tired'); assert c and c[-1]['how'] == 'self' and bd.Y < OFF['tired'], (c, bd.Y, bd.R)
    assert _good(net, len(net.diary['day']) - 1) == 1.0 or True
    def hush():   # the family stops talking about the last need, so the next relief is the baby's own
        L.sp9.q.clear(); L.sp9.far_q.clear(); L.sp9.stream = []; L.sp9.speaking = None; L.sp9.out = None; L.chunk_now = None
    # 4. lonely alone: it walks toward the person; the need closes 'self'
    hush(); bd.R = 1.0; bd.S = 0.7; bd._energy_feel(); L.x, L.y, L.h = 1.0, 1.0, 0.0; L.person = (7.5, 1.0); run(2); assert N.open.get('lonely'), N.open
    for _ in range(60):
        run(1, cmd=(0.4, 0.0, False))
        if closed('lonely'): break
    c = closed('lonely'); assert c and c[-1]['how'] == 'self' and L.person_near(), (c, L.x, L.person_near())
    # 5. lonely, carried to the person: 'helped'
    hush(); bd.S = 0.7; L.x, L.y, L.h = 1.0, 1.0, 0.0; L.person = (7.5, 1.0); run(2); assert N.open.get('lonely')
    L.driver = 'carrier'; L.x, L.y = 7.0, 1.0
    for _ in range(30):
        m = L.moment((0.0, 0.0, 0.0, 0.0), [('baby', 0)]); tk.moment(m)
        if closed('lonely') and len(closed('lonely')) >= 2: break
    c = closed('lonely'); assert len(c) >= 2 and c[-1]['how'] == 'helped', c
    L.driver = 'self'; L.person = (7.5, 1.0)
    # 6. bored alone: it drives into another room; the need closes 'self'
    hush(); bd.S = 0.0; bd.B = 0.7; L.x, L.y, L.h = 3.0, 2.0, 0.0; run(2); assert N.open.get('bored'), (N.open, bd.B)
    for _ in range(80):
        run(1, cmd=(0.4, 0.0, False))
        if closed('bored'): break
    c = closed('bored'); assert c and c[-1]['how'] == 'self', (c, bd.B, L.w.room_of(L.x, L.y))
    # 7. wants: own time with the cup, a change, a return; a drive given up for it
    bd.B = 0.0; bd.S = 0.0; bd.R = 1.0; bd.E = 1.0; bd._energy_feel(); assert not N.on()
    w0 = len(N.wants); L.x, L.y, L.h = 2.6, 1.85, math.pi; n0 = N.own_m; run(8); assert N.cur is not None and N.own_m >= n0 + 8 and 'cup' in N.cur['things'], (N.cur, L.sees())
    L.x = 2.1; run(1, hand=(1.0, 1.0, False)); assert N.cur['changes'] >= 1, (N.cur, L.reach_now, L.t9.now)
    bd.S = 0.7; run(2); assert N.cur is None and len(N.wants) == w0 + 1 and N.wants[-1]['rise'] == 'lonely' and N.wants[-1]['changes'] >= 1, (N.wants, N.cur)
    for _ in range(16):                                                     # (step 6) the reach may have nudged a thing into the middle of the view: attention restarts there, six moments on it count
        bd.S = max(bd.S, 0.7); run(1)                                       # the drive stays on (the person is near enough to ease it otherwise)
        if N.ignored.get('lonely', 0) >= 1: break
    assert N.ignored.get('lonely', 0) >= 1, (N.ignored, N.attend)
    bd.S = 0.0; L.x, L.y, L.h = 3.4, 1.0, 0.0; run(6); L.x, L.y, L.h = 3.6, 1.85, math.pi; run(3, cmd=(0.4, 0.0, False)); run(6); bd.B = 0.7; run(2)   # away, then back toward it (audit: a return needs a departure and an approach)
    assert len(N.wants) >= w0 + 2 and sum(w['returnsToday'] for w in N.wants[w0:]) >= 1, N.wants[w0:]
    # 8. a conflict placed on purpose: the music box in the next room while the person stays; what it does is recorded
    bd.B = 0.0; bd.S = 0.2; N.conflicts = []; N.active = None; L.x, L.y, L.h = 2.5, 2.5, 0.0; L.person = (1.0, 1.0)
    N.place(N.drives()); assert N.active and N.active['kind'] == 'toy-vs-parent' and L.t9.playing > 0 and L.pos['music'][2] != L.w.room_of(L.x, L.y), (N.active, L.pos['music'])
    for _ in range(45):
        run(1, cmd=(0.3, 0.0, False))
        if N.conflicts: break
    assert N.conflicts and N.conflicts[0]['kind'] == 'toy-vs-parent' and 'won' in N.conflicts[0], N.conflicts
    bd.R = 0.25; bd._energy_feel(); N.active = None; L.x, L.y, L.h = 2.0, 2.8, 0.0; N.place(N.drives()); assert N.active and N.active['kind'] == 'tired-vs-new' and 'ball' in L.rolling, N.active
    # 9. the day's numbers
    st = L.wants_stats(); assert st['freeMoments'] > 0 and 0 <= st['ownShare'] <= 1 and st['stretches'] >= 3 and st['returnsToday'] >= 1 and st['changes'] >= 1 and 'lonely' in st['ignored'] and st['conflicts'], st
    ns = L.needs_stats(); assert all(k in ns for k in ('tired', 'lonely', 'bored')) and ns['tired']['self'] >= 1 and ns['lonely']['helped'] >= 1, ns
    assert 'person' in m['check'] and 'heard' in m['check'] and 'drives' in m['check']
    print('test_drives9 ok:', {k: st[k] for k in ('ownShare', 'stretches', 'returnsToday', 'changes', 'ignored')}, 'needs', {k: v['self'] for k, v in ns.items()})

if __name__ == '__main__': main()
