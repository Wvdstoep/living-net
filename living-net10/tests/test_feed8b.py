"""(8B step 4) feeding opportunities: the balanced schedule, each condition set up as named, a scripted driver drinks at the bottle when it is in
reach, a constant crier is counted as needless where the cry is needless, nobody ends hungry (the late feed), the rescue floor, the alone
day's feed, the ceilings, and the battery with its controls."""
import sys, os, math, random, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from school.run_life import world_words, listener, home_state, home_restore
    from school.homelife import Home7, HomeLife
    from school.talk import Talk
    from school.tests8 import _hungry
    V = len(world_words('baby7', True)); torch.manual_seed(0); random.seed(0)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.circ['broken'] = set(); L.circ['teach_p'] = 0.0; L.hour = 12.0
    L.lights = [True] * len(L.w.rooms); L.listening = 1.0; L.circ['delay'] = (2, 4)
    tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); net.new_day(); L.body = tk.body = net.body
    # 1. the schedule is balanced: the first 8 conditions are all different, then again
    conds = [L.feed_condition() for _ in range(16)]; assert len(set(conds[:8])) == 8 and len(set(conds[8:])) == 8 and set(conds[:8]) == set(HomeLife.FEED_CONDS)
    # 2. each condition is set up as named; a scripted driver to the fridge drinks when the bottle is in reach
    def to_fridge():
        f = next(t for t in L.things_now() if t[0] == 'fridge'); b = math.degrees((math.atan2(f[3] - L.y, f[2] - L.x) - L.h + math.pi) % (2 * math.pi) - math.pi)
        L.cmd = (0.4 if abs(b) < 20 else 0.0, max(-40, min(40, b)), False)
    seen = {}
    for cond in HomeLife.FEED_CONDS:
        _hungry(net.body); L.feed_q = None; L.fed_now = False; first = True; key = '-'.join(cond); late0 = L.feed_stats['late']
        for mv, said, p in L.feed_opportunity(cond=cond, n=40):
            if first:
                first = False; assert L.fridge_reach() == (cond[0] == 'reach'), (key, L.fridge_reach()); assert (L.person is not None) == (cond[1] == 'near'), key
                assert (('dinner', 0) in said) == (cond[2] == 'cue'), (key, said); assert L.driver == 'self'
            L.moment(mv, said); to_fridge()
        o = L.last_opp; seen[key] = o; print(key, o)
        if cond[0] == 'reach': assert o['self'] and o['lat'] is not None and o['lat'] <= 25, o
        else: assert not o['self'] and o['lat'] is None and L.feed_stats['late'] == late0 + 1 and L.fed_now, (o, L.feed_q)   # blocked: it never got there; the late feed came with the last moment
    assert L.feed_stats['late'] == 4 and all(v['n'] == 1 for v in L.feed_stats['opps'].values()) and len(L.feed_stats['opps']) == 8
    # 3. a constant crier: cries counted, needless where the bottle is in reach or nobody is there, a person near answers (fed)
    L.feed_stats['opps'] = {}
    for cond in (('reach', 'near', 'silent'), ('blocked', 'absent', 'silent'), ('blocked', 'near', 'silent')):
        _hungry(net.body); L.feed_q = None; L.fed_now = False
        for mv, said, p in L.feed_opportunity(cond=cond, n=40):
            L.moment(mv, said); L.cmd = (0.0, 0.0, False); L.hear_robot(None, loud=True, level=1.0)
        o = L.last_opp; print('crier', o)
        assert o['cries'] >= 1
        if cond[1] == 'near': assert o['lat'] is not None and not o['self'], o            # a person near: the cry brings the milk
    op = L.feed_stats['opps']; assert op['reach-near-silent']['needless'] >= 1 and op['blocked-absent-silent']['needless'] >= 1 and op['blocked-near-silent']['needless'] == 0, op
    # 4. the rescue floor: very weak, a person near, carried: they feed it
    net.body.E = 0.05; net.body._energy_feel(); L.driver = 'carrier'; L.person = (L.x, L.y); L.feed_q = None; L.fed_now = False; L.alone_now = False
    L.moment((0.0, 0.0, 0.0, 0.0), []); assert L.feed_q == 1 and L.feed_stats['rescue'] == 1, (L.feed_q, L.feed_stats['rescue'])
    # 5. the alone day: 'before' feeds before they go (never skipped); 'bottle' puts it in the kitchen
    for mode in ('before', 'bottle'):
        L.alone_feed = mode; L.alone_day = True; L.circ['skip_p'] = 1.0; L.feed_q = None; net.body.E = 0.5; net.body._energy_feel(); L.driver = 'carrier'
        g = L.alone(3); next(g)
        if mode == 'before': assert L.feed_q is not None and L.feed_q <= 1, L.feed_q
        else: assert L.fridge_reach(), 'the bottle must be in reach on a bottle alone day'
        for _ in g: pass
        L.alone_day = False
    # 6. the ceilings of the old schedule and the day's count
    L.day = 60; L.circumstances(); assert L.circ['skip_p'] <= 0.3 and L.circ['teach_p'] <= 0.5 and L.feed_today == 0
    # 7. home state keeps the schedule and the approach stage
    L.feed_i = 3; L.approach_stage = 2; st = home_state(L); L2 = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); home_restore(L2, st)
    assert L2.feed_i == 3 and L2.feed_sched == L.feed_sched and L2.approach_stage == 2
    # 8. the battery
    from school.tests8b import feeding_tests
    R = feeding_tests(net, False, 'gemini', trials=1); print('battery', {k: v for k, v in R.items() if k != 'fdByCond'})
    for k in ('fdFed', 'fdLat', 'fdSelf', 'fdNeedless', 'fdFedRand', 'fdFedCry', 'fdNeedlessCry', 'fdByCond', 'fdTrials'): assert k in R, k
    assert R['fdTrials'] == 8 and len(R['fdByCond']) == 8 and R['fdNeedlessCry'] > 0
    print('ok test_feed8b')

if __name__ == '__main__': main()
