"""(audit 13 Dec) the three larger items before the continue of life 8:
1. hunger trials: the caregiver sometimes skips the feed before leaving; hungry then, it may be left in the kitchen with the bottle in reach;
   a hungry cry heard while alone is answered late; back with it, a hungry one is fed and a dark room gets its light.
2. act / ask / wait: a call with the switch in reach, a hungry cry with the bottle in reach: 'no' (teach_p), go yourself.
3. consequence training: the milk is 'good'; worth looks 8 moments ahead, discounted; the imagination is rolled along the lived commands."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.body_state import Body
    from school.homelife import Home7
    L = Home7(seed=3, talk=True, family=False); L.day = 20; L.circumstances(); print('day 20: skip_p', L.circ['skip_p'], 'teach_p', L.circ['teach_p'])
    assert abs(L.circ['skip_p'] - 0.3) < 1e-9 and abs(L.circ['teach_p'] - 0.5) < 1e-9   # (8B step 4) ceilings 0.3 / 0.5 (were 0.5 / 0.7: the day-21 starvation)
    L.day = 3; L.circumstances(); assert L.circ['skip_p'] == 0 and L.circ['teach_p'] == 0, 'days 1-4 unchanged'
    L.day = 10; L.skip_p0, L.teach_p0 = 1.0, 0.0; L.circumstances(); L.circ['family_here'] = True; L.listening = 1.0
    b = Body(); L.body = b; room0 = L.w.room_of(1.2, 6.6)
    # 1. hunger trials over 12 stretches: the feed is skipped, a trial starts, in about half it is left in the kitchen, it waits, back: fed
    kitchen = 0
    for seed in range(12):
        L.rng = np.random.default_rng(seed); L.feed_stats = L._feed0(); L.feed_q = None; L.fed_now = False; L.trial = None; L.lights = [True] * len(L.w.rooms); L.hour = 10.0
        b.E = 0.4; b._energy_feel(); assert L.hungry(); L.x, L.y, L.h = 1.2, 6.6, 0.0
        for mv, said, p in L.alone(5): L.moment(mv, said)
        st = L.feed_stats; assert st['skipped'] == 1 and st['rhythm'] == 0 and st['trials'] == 1, st
        assert st['trialWaited'] == 1 and st['atReturn'] == 1 and st['fed'] == 1, st
        kitchen += int(L.fridge_reach())
    print('left in the kitchen with the bottle in reach:', kitchen, 'of 12')
    assert 2 <= kitchen <= 10, kitchen
    f = next(t for t in L.things_now() if t[0] == 'fridge')
    # it goes itself: at the fridge, hungry and free, it drinks
    L.driver = 'self'; L.x, L.y, L.h = f[2] + 0.9, f[3], math.pi; b.E = 0.4; b._energy_feel(); L.fed_now = False; L.feed_q = None
    m = L.moment((0, 0, 0, 0), []); assert m['check']['fed'] and L.feed_stats['selfFed'] == 1
    # 2a. the bottle in reach, it cries instead: 'no'
    L.teach_p0 = 1.0; L.circumstances(); L.circ['family_here'] = True; L.listening = 1.0; L.driver = 'self'
    L.x, L.y = f[2] + 2.0, f[3]
    if not L.free(L.x, L.y) or not L.fridge_reach(): L.x, L.y = f[2], f[3] + 2.0
    assert L.fridge_reach(), (L.x, L.y); L.person = (L.x + 0.5, L.y); b.E = 0.4; b._energy_feel(); L.fed_now = False; L.feed_q = None; L.reply = None
    L.hear_robot(None, None, 0.0, loud=True, level=1.0); assert L.reply == 'no' and L.feed_q is None and L.feed_stats['refusedNear'] == 1, (L.reply, L.feed_q, L.feed_stats)
    # 2b. far from the bottle, alone: 'yes', but late (twice the delay)
    fr = L.w.room_of(f[2], f[3]); far = next((rr for rr in range(len(L.w.rooms)) if rr != fr)); L.x, L.y = L.STAND[far][:2]; assert not L.fridge_reach(); L.person = (L.x + 0.5, L.y); L.alone_now = True; L.reply = None; L.circ['delay'] = (2, 2)
    L.hear_robot(None, None, 0.0, loud=True, level=1.0); assert L.reply == 'yes' and L.feed_q == 4 and L.feed_stats['late'] == 1, (L.reply, L.feed_q, L.feed_stats)
    L.alone_now = False; L.feed_q = None
    # 2c. the light: a call with the working switch in reach gets 'no'; with teach_p 0 the usual 'yes'
    L.lights = [False] * len(L.w.rooms); r = L.w.room_of(L.x, L.y); sx, sy, _ = L.STAND[r]
    for dx, dy in ((0.6, 0.0), (-0.6, 0.0), (0.0, 0.6), (0.0, -0.6), (0.9, 0.9)):
        if L.free(sx + dx, sy + dy) and L.w.room_of(sx + dx, sy + dy) == r: L.x, L.y = sx + dx, sy + dy; break
    L.person = (L.x + 0.3, L.y); L.driver = 'self'; L.called = True; L.answer_q = None; S = L.situation(); assert S['near'] and not S['dead'] and S['dSw'] < 2.5, S
    mv, said, p = L._free_step(); assert ('no', 0) in said and L.answer_q is None and L.call_stats['refusedNear'] == 1 and L.asked_log[-1] == (L.day, 'self'), (said, L.answer_q)
    L.circ['teach_p'] = 0.0; L.called = True; mv, said, p = L._free_step(); assert ('yes', 0) in said and L.answer_q is not None, said
    # 2d. waiting pays: alone in the dark, quiet; back with it, the light comes on
    L.rng = np.random.default_rng(5); L.circ['skip_p'] = 0.0; L.answer_q = None; b.E = 0.95; b._energy_feel(); L.lights = [False] * len(L.w.rooms); L.hour = 21.0
    for mv, said, p in L.alone(4): L.moment(mv, said)
    assert L.lights[L.w.room_of(L.x, L.y)] and L.call_stats['answered'] >= 1, (L.lights, L.call_stats)   # (the events list is cleared by the last moment)
    print('world ok: trials, no-with-reach, late answers, light on return')
    # 3. consequence training
    from livingnet.net5 import LivingNet5, Home
    from livingnet.think import _G, _good, K_CONS, G_GAMMA
    from school.run_life import world_words
    from school.talk import Talk
    from school.run_life import listener
    V = len(world_words('baby7', True)); torch.manual_seed(0)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L2 = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=False); L2.day = 5; L2.circumstances(); L2.circ['family_here'] = True; L2.driver = 'self'; L2.hour = 10.0; L2.lights = [True] * len(L2.w.rooms)
    tk = Talk(net, L2, False, listener('train', 'baby7', True), seed=3); net.new_day()
    for i in range(40): tk.moment(L2.moment((0.0, 0.0, 0.0, 0.0), []))
    N = len(net.diary['day']); assert N == 40 and net.diary.get('fed') is not None
    k = 30; net.diary['fed'][k] = 1.0
    assert _good(net, k) == 1.0 and _G(net, k) == 1.0 and abs(_G(net, k - 3) - G_GAMMA ** 3) < 1e-9 and _G(net, k - 9) == 0.0 and _G(net, k + 1) == 0.0, [_G(net, j) for j in range(k - 9, k + 2)]
    net.keep_tol = 100; st = net.sleep(); parts = st['night'].get('parts') or {}
    print('night parts:', {k_: v for k_, v in parts.items() if k_ in ('cons', 'act', 'feel')}, 'K_CONS', K_CONS)
    assert 'cons' in parts and all(np.isfinite(parts['cons'])), parts
    print('ok test_teach8')

if __name__ == '__main__': main()
