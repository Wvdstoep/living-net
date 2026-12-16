"""(8B step 3) the approach lesson: paired starts mirror each other (same spot, the switch left then right), a scripted driver that turns
to the switch and rolls wins both sides with firstRight on both, the records and the day's stats agree, the evening runs the pairs, and
the test battery reports its keys with the controls."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from school.run_life import world_words, listener
    from school.homelife import Home7
    from school.talk import Talk
    V = len(world_words('baby7', True)); torch.manual_seed(0); random.seed(0)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.circ['broken'] = set(); L.hour = 21.0
    tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); net.new_day(); net._settled_from = net.mem.day
    rng = np.random.default_rng(5)
    # 1. geometry: the pair shares the spot and the angle, the side flips, the heading differs by 2 * th
    P = L.approach_place(rng, stage=2); assert P is not None
    Q = dict(P, side=-P['side'], h=(P['h'] + 2 * P['side'] * math.radians(P['th']) + math.pi) % (2 * math.pi) - math.pi)
    sx, sy, _ = L.STAND[P['room']]
    for T in (P, Q):
        bearing = math.degrees((math.atan2(sy - T['y'], sx - T['x']) - T['h'] + math.pi) % (2 * math.pi) - math.pi)
        assert abs(abs(bearing) - T['th']) < 1e-6 and (bearing > 0) == (T['side'] > 0), (bearing, T)
    print('pair', {k: round(v, 2) if isinstance(v, float) else v for k, v in P.items()}, 'mirror side', Q['side'])
    # 2. a scripted driver: turn to the switch (at most 30 deg a moment), roll when facing it, press when close: wins both sides, first turn to the side
    def drive():
        b = math.degrees((math.atan2(sy - L.y, sx - L.x) - L.h + math.pi) % (2 * math.pi) - math.pi); d = math.hypot(sx - L.x, sy - L.y)
        turn = max(-30, min(30, b)); fwd = 0.3 if abs(b) < 15 and d > 0.25 else 0.0; press = abs(b) < 15 and d <= 0.3
        L.cmd = (fwd, turn, press)
    for T in (P, Q):
        L.lights = [False] * len(L.w.rooms); L.driver = 'carrier'
        for mv, said, p in L.approach_try(T, guide=False):
            tk.moment(L.moment(mv, said)); drive()
        r = L.approach_log[-1]; print('scripted', r)
        assert r['lit'] and r['facing'] and r['reached'] and r['contact'] and r['firstRight'] and r['wasted'] == 0, r
    a, b = L.approach_log[-2:]; assert a['first'] == -b['first'] and a['side'] == -b['side']
    st = L.approach_stats(); print('stats', st); assert st['tries'] == 2 and st['lit'] == 1.0 and st['firstRight'] == 1.0 and st['left'] == 1.0 and st['right'] == 1.0
    # 3. the net drives a pair itself (no guidance at stage 3): records exist, nothing crashes; at stage 1 a loss brings the guided hand (a lamp by the person)
    L.approach_stage = 3; n0 = len(L.approach_log)
    for mv, said, p in L.approach_pair(): tk.moment(L.moment(mv, said))
    assert len(L.approach_log) == n0 + 2 and all(k in L.approach_log[-1] for k in ('facing', 'reached', 'contact', 'lit', 'wasted', 'bumps', 'firstRight', 'presses'))
    L.approach_stage = 1; L.cmd = (0.0, 0.0, False); lamps = 0
    for mv, said, p in L.approach_pair():
        m = L.moment(mv, said); tk.moment(m); L.cmd = (0.0, 0.0, False); lamps += int(bool((m['check'].get('lamp') or {}).get('on')) and (m['check']['lamp'].get('by') == 'person'))
    print('stage 1, still: lit', [r['lit'] for r in L.approach_log[-2:]], 'guided lamps', lamps)
    assert not any(r['lit'] for r in L.approach_log[-2:]) and lamps >= 1, 'the guided hand must light the lamp for it'
    # 4. the day's stats and the battery
    from school.tests8b import approach_tests
    R = approach_tests(net, False, 'gemini', trials=3, seed=8300); print('battery', {k: v for k, v in R.items() if k != 'apByWhy'})
    for k in ('apFacing', 'apReached', 'apContact', 'apLit', 'apWasted', 'apFirstRight', 'apPairFlip', 'apLitRot', 'apLitRand', 'apLitLeft', 'apLitRight', 'apTrials'): assert k in R, k
    assert R['apTrials'] == 6
    print('ok test_approach8b')

if __name__ == '__main__': main()
