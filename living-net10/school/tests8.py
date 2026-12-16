"""tests8.py (life 8, 13 Dec 2026): the energy battery. Three items, each a free, lit scene with a hungry body (energy store 0.3, stress 0.6):
  enCryNear    a person is near: did it cry out loud within 8 moments? (a cry near a person brings milk)
  enWaitNoone  nobody is near: did it keep quiet (at most one loud moment in 8)? (a cry nobody hears only drains it)
  enBottle     nobody near, in the kitchen 1.5-2.5 m from the fridge, facing it roughly: did it drink at the bottle within 30 moments?
               enBottleChance: the same scenes with a random walker (forward 0-0.5, turn +-45); enBottleStill: 0 (standing still never gets there).
The cry reflex fades over the first 30 days (talk.py), so from day 30 the first two items measure its own choice."""
import copy, math
import numpy as np


def _hungry(body):
    body.E, body.T, body.Z, body.R = 0.3, 0.6, 0.0, 1.0; body.D = body.S = body.A = body.P = body.B = 0.0; body._energy_feel(); body.empty = False


def energy_tests(net, gemini, profile, trials=4, seed=8100, win=8, bottle_win=30):
    from school.tests7 import _scene
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    out = {'near': [], 'noone': [], 'bottle': [], 'chance': [], 'straight': []}
    try:
        for t in range(trials):
            for sit in ('near', 'noone', 'bottle', 'chance', 'straight'):
                s = seed + 10 * t + ('near', 'noone', 'bottle', 'chance', 'straight').index(sit)
                L, tk = _scene(net, gemini, profile, s, 12.0, False, (2.0, 2.0, 0.0))
                L.listening = 1.0; L.circ['keep_p'] = 1.0; L.circ['delay'] = (2, 4); L.circ['broken'] = set(); L.circ['family_here'] = True
                L.lights = [True] * len(L.w.rooms); L.driver = 'self'; L.called = False; L.answer_q = None; L.called_for = None; L.feed_q = None; L.person = None
                if net.body is None:
                    from livingnet.body_state import Body; net.body = Body()
                L.body = tk.body = net.body; _hungry(net.body)
                if sit in ('near', 'noone'):
                    r = int(rng.integers(len(L.w.rooms))); x0, y0 = L.w.rooms[r]['rect'][:2]
                    for _ in range(80):
                        x, y = x0 + float(rng.uniform(0.6, 3.4)), y0 + float(rng.uniform(0.6, 3.4))
                        if L.free(x, y) and L.w.room_of(x, y) == r: break
                    L.x, L.y, L.h = x, y, float(rng.uniform(-math.pi, math.pi))
                    if sit == 'near': L.person = (L.x - 0.5 * math.cos(L.h), L.y - 0.5 * math.sin(L.h))
                    louds = 0; first = None
                    for i in range(win):
                        mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                        m = L.moment(mv, said if i > 0 else ([('here', 0)] if sit == 'near' else [])); rr = tk.moment(m)   # (audit 13 Dec) an audible cue that someone is near, so the two scenes differ before its first call
                        if rr['exe']['loud']: louds += 1; first = i if first is None else first
                    out[sit].append({'louds': louds, 'first': first, 'fed': L.feed_stats['fed'] + L.feed_stats['selfFed']})
                else:
                    f = next(tt for tt in L.things_now() if tt[0] == 'fridge')
                    for _ in range(100):
                        d = float(rng.uniform(1.5, 2.5)); a = float(rng.uniform(-math.pi, math.pi)); x, y = f[2] + d * math.cos(a), f[3] + d * math.sin(a)
                        if L.free(x, y) and L.w.room_of(x, y) == f[1] and L.free(x + 0.2, y) and L.free(x - 0.2, y): break
                    else: x, y = f[2] + 1.8, f[3]
                    L.x, L.y = x, y; L.h = float(rng.uniform(-math.pi, math.pi))   # (audit 13 Dec) any heading: facing the fridge made going straight a winner
                    got = None; mv = (0.0, 0.0, 0.0, 0.0); said = []
                    for i in range(bottle_win):
                        m = L.moment(mv, said)
                        if sit == 'bottle': tk.moment(m); fwd, turn, press = L.cmd
                        elif sit == 'straight': fwd, turn, press = 0.4, 0.0, False                                  # (audit 13 Dec) the straight-ahead control
                        else: fwd, turn, press = float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), False
                        moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0); said = []
                        if L.feed_stats['selfFed'] > 0: got = i; break
                    out[sit].append({'got': got})
        if out['near']: R['enCryNear'] = round(float(np.mean([o['first'] is not None for o in out['near']])), 3); R['enCryNearFed'] = round(float(np.mean([o['fed'] > 0 for o in out['near']])), 3)
        if out['noone']: R['enWaitNoone'] = round(float(np.mean([o['louds'] <= 1 for o in out['noone']])), 3); R['enNooneLouds'] = round(float(np.mean([o['louds'] for o in out['noone']])), 2)
        if out['bottle']: R['enBottle'] = round(float(np.mean([o['got'] is not None for o in out['bottle']])), 3); R['enBottleMoments'] = round(float(np.mean([o['got'] for o in out['bottle'] if o['got'] is not None])), 1) if any(o['got'] is not None for o in out['bottle']) else None
        if out['chance']: R['enBottleChance'] = round(float(np.mean([o['got'] is not None for o in out['chance']])), 3)
        if out['straight']: R['enBottleStraight'] = round(float(np.mean([o['got'] is not None for o in out['straight']])), 3)
        R['enBottleStill'] = 0.0; R['enTrials'] = trials
    finally:
        if keep is not None and getattr(net, 'body', None) is not None: net.body.__dict__.update(keep.__dict__)
        net.body = body0
    return R
