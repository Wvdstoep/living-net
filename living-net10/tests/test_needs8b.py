"""(8B step 5) the needs ledger: hunger / dark / door / ball open when they arise and close with how they ended (self, helped, expired), 'no'
counts as a refusal, a loud sound as a call, the closed record reaches the diary and the planner's 'good' fires once at the resolution,
'yes' alone leaves it open on settled days, and the branched battery reports its keys."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from livingnet.think import _good
    from school.run_life import world_words, listener
    from school.homelife import Home7
    from school.talk import Talk
    from school.tests8 import _hungry
    V = len(world_words('baby7', True)); torch.manual_seed(0); random.seed(0)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.circ['broken'] = set(); L.circ['teach_p'] = 0.0; L.hour = 21.0
    L.listening = 1.0; L.circ['delay'] = (2, 3); L.circ['keep_p'] = 1.0
    tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); net.new_day(); net._settled_from = net.mem.day; L.body = tk.body = net.body
    d = net.diary
    def rec(mv=(0.0, 0.0, 0.0, 0.0), said=()):
        m = L.moment(mv, list(said)); tk.moment(m); return m['check'].get('need'), len(d['day']) - 1
    # 1. hunger: opens at the crossing, 'no' is a refusal, a cry a call, the bottle closes it as 'self'
    r = L.w.room_of(L.x, L.y); L.lights = [True] * len(L.w.rooms); L.driver = 'self'; L.person = (L.x, L.y)
    rec(); _hungry(net.body); L.hungry_prev = False; nd, _ = rec(); assert nd is None and L.needs and L.needs[-1]['kind'] == 'hunger' and L.needs[-1]['end'] is None, L.needs
    L.reply = 'no'; rec(); assert L.needs[-1]['refused'] == 1
    c0 = L.needs[-1]['calls']; L.hear_robot(None, loud=True, level=1.0); assert L.needs[-1]['calls'] == c0 + 1   # (its own spontaneous sounds may have counted already)
    L.feed_q = None; L.fed_now = False; f = next(t for t in L.things_now() if t[0] == 'fridge'); L.x, L.y, L.h = f[2] + 0.5, f[3], math.pi
    nd, i_fed = rec(); print('hunger closed', nd); assert nd and nd['kind'] == 'hunger' and nd['how'] == 'self' and nd['calls'] >= 1 and nd['refused'] == 1
    assert d['need'][i_fed] == nd and _good(net, i_fed) == 1.0
    # 2. dark while free: opens; the person's light closes it 'helped'; its own press 'self'
    L.lights = [False] * len(L.w.rooms); nd, _ = rec(); assert L.needs[-1]['kind'] == 'dark' and L.needs[-1]['end'] is None
    L.person_light(); nd, i1 = rec(); assert nd and nd['kind'] == 'dark' and nd['how'] == 'helped' and _good(net, i1) == 1.0, nd
    sx, sy, face = L.STAND[r]; L.x, L.y, L.h = sx, sy, face; L.lights = [False] * len(L.w.rooms); L._lights_prev = list(L.lights); rec()
    assert L.needs[-1]['kind'] == 'dark' and L.needs[-1]['end'] is None
    L.step(0, 0, press=True); nd, i2 = rec((0, 0, 0, 1.0)); assert nd and nd['how'] == 'self', nd
    # 3. 'yes' alone (no light) leaves the need open: not good on a settled day; it expires after NEED_EXPIRES moments
    L.lights = [False] * len(L.w.rooms); L._lights_prev = list(L.lights); rec(); assert L.needs[-1]['end'] is None
    net.note(said=True); nd, i3 = rec(said=[('yes', 0)]); assert nd is None and _good(net, i3) == 0.0
    ex = None
    for _ in range(L.NEED_EXPIRES + 2):
        nd, _ = rec(); ex = ex or nd
    assert ex and ex['kind'] == 'dark' and ex['how'] == 'expired' and ex['age'] > L.NEED_EXPIRES, ex; L.lights = [True] * len(L.w.rooms); rec()
    # 4. the door: at a shut door it opens; the person opening it closes 'helped'
    if L.w.doors:
        L.shut = {0}; px, py = L.w.doors[0][2]; L.x, L.y = px + 0.5, py; L.driver = 'self'
        if L.shut_near() is not None:
            rec(); assert L.needs[-1]['kind'] == 'door' and L.needs[-1]['end'] is None
            L.shut = set(); L.help_stats['doorOpened'] += 1; nd, _ = rec(); assert nd and nd['kind'] == 'door' and nd['how'] == 'helped', nd
    # 5. the ball: under the sofa, it at the sofa: opens; the person fetches: 'helped'
    sf = next((t for t in L.things_now() if t[0] == 'sofa'), None)
    if sf is not None and 'ball' in L.w.movable:
        L.move_thing('ball', sf[2], sf[3], hide=True); L.stuck = 'ball'; L.x, L.y = sf[2] + 0.8, sf[3]
        if L.sofa_near():
            rec(); assert L.needs[-1]['kind'] == 'ball' and L.needs[-1]['end'] is None
            L.fetch_ball('person'); nd, _ = rec(); assert nd and nd['kind'] == 'ball' and nd['how'] == 'helped', nd
    st = L.needs_stats(); print('ledger', st); assert st['hunger']['self'] == 1 and st['dark']['helped'] >= 1 and st['dark']['self'] == 1 and st['dark']['expired'] == 1
    # 6. the battery
    from school.tests8b import need_tests
    R = need_tests(net, False, 'gemini', trials=1, n=12); print('battery', R)
    for k in ('ndCallsBoth', 'ndRecallsBoth', 'ndLitBoth', 'ndCallsReply', 'ndLitReply', 'ndCallsHelp', 'ndCallsNeither', 'ndCallsCry', 'ndRecallsCry', 'ndNeedless'): assert k in R, k
    assert R['ndCallsCry'] >= 10 and R['ndLitReply'] == 0.0
    print('ok test_needs8b')

if __name__ == '__main__': main()
