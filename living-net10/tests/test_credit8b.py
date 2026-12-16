"""(8B step 1) action credit: every press is an attempt with an id and a settled record (contact, switch, worked, actor, lamp before/after);
every lamp change names its actor; the diary carries both; the night's credit for a light (press guard, wasted-press cost, the
planner's 'good') comes from its OWN contact that flipped the lamp, never from pixel brightness. Scripted positive and negative cases:
the simulator, the settled diary and the counts must agree."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from livingnet.think import _good, _G
    from school.run_life import world_words, listener
    from school.homelife import Home7
    from school.talk import Talk
    V = len(world_words('baby7', True)); torch.manual_seed(0)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=False); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.circ['broken'] = set(); L.driver = 'self'; L.hour = 21.0
    tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); net.new_day(); net._settled_from = net.mem.day
    d = net.diary
    def rec(mv=(0.0, 0.0, 0.0, 0.0)):
        tk.moment(L.moment(mv, [])); i = len(d['day']) - 1; return i, d['press'][i], d['lamp'][i]
    r = L.w.room_of(L.x, L.y); sx, sy, face = L.STAND[r]; L.x, L.y, L.h = sx, sy, face; L.lights = [False] * len(L.w.rooms); L._lights_prev = None
    i0, p, lp = rec(); assert p is None and lp is None, (p, lp)                         # a quiet moment: no attempt, no lamp change
    # 1. its own press at the working switch, lamp off -> on
    mv, pressed = L.step(0, 0, press=True); assert pressed and L.lights[r]
    i1, p, lp = rec((0, 0, 0, 1.0)); print('1 own press', p, lp)
    assert p['contact'] and p['worked'] and p['by'] == 'self' and p['before'] is False and p['after'] is True and p['id'] == 1
    assert lp == {'room': r, 'on': True, 'by': 'self'} and net._own_lit(i1) == 1.0 and net._lit_ahead(i1 - 1) == 1.0 and _good(net, i1) == 1.0
    # 2. pressed again: the lamp goes off: an attempt, contact, no credit, not good
    L.step(0, 0, press=True); i2, p, lp = rec((0, 0, 0, 1.0)); assert p['id'] == 2 and p['contact'] and p['after'] is False and lp['on'] is False and net._own_lit(i2) == 0.0 and _good(net, i2) == 0.0
    # 3. a broken switch: contact, nothing happens, one attempt counted
    L.circ['broken'] = {r}; L.step(0, 0, press=True); i3, p, lp = rec((0, 0, 0, 1.0)); print('3 broken', p, lp)
    assert p['id'] == 3 and p['contact'] and not p['worked'] and lp is None and net._own_lit(i3) == 0.0 and not L.lights[r]; L.circ['broken'] = set()
    # 4. a missed press (facing away), then the person puts the light on: ZERO own credit, although the pixels got brighter
    L.h = face + math.pi; L.step(0, 0, press=True); i4, p, lp = rec((0, 0, 0, 1.0)); assert p['id'] == 4 and not p['contact'] and lp is None
    L.person_light(); i5, p, lp = rec(); print('4 missed press then the person:', lp)
    assert p is None and lp == {'room': r, 'on': True, 'by': 'person'} and net._lit_ahead(i4) == 0.0 and net._own_lit(i5) == 0.0
    assert net._brighter(net._rec(i4), net._rec(i5)) == 1.0, 'the pixel heuristic would have credited this press'
    assert _good(net, i5) == 1.0, 'a lamp going on is still a good thing for the worth, whoever did it'
    # 5. crossing into a lit room: no lamp change -> no switch credit, even if the view got brighter
    other = next(rr for rr in range(len(L.w.rooms)) if rr != r); L.lights = [False] * len(L.w.rooms); L.lights[other] = True; L._lights_prev = list(L.lights); rec()
    ox, oy, _ = L.STAND[other]; L.x, L.y = ox, oy; i6, p, lp = rec((0.5, 0, 0, 0)); assert p is None and lp is None and net._own_lit(i6) == 0.0 and net._lit_ahead(i6 - 1) == 0.0
    assert _good(net, i6) == 1.0 and d['need'][i6] and d['need'][i6]['kind'] == 'dark' and d['need'][i6]['how'] == 'self', d['need'][i6]   # (8B step 5) good: its dark need ended by its own walk, no switch credit
    # 6. the person's way (light_on): the lamp record names the person, no attempt of its own
    L.lights[other] = False; L._lights_prev = list(L.lights); n0 = L.press_n
    for mv_, said, pr in L.light_on(): tk.moment(L.moment(mv_, said))
    lps = [x for x in d['lamp'][i6 + 1:] if x]; print('6 light_on by the person:', lps, 'own attempts since', L.press_n - n0)
    assert lps and lps[-1]['on'] and lps[-1]['by'] == 'person' and L.press_n - n0 == 1 and d['press'][-1]['by'] == 'person'
    # counts agree: simulator attempts == diary records; own-lit credits == 1
    recs = [x for x in d['press'] if x]; assert len(recs) == L.press_n == 5, (len(recs), L.press_n)
    assert sum(net._own_lit(i) for i in range(len(d['day']))) == 1.0
    # a night runs with the new records in the diary
    for _ in range(30): rec((0.3, 0, 10, 0))
    net.keep_tol = 100; st = net.sleep(); assert st['night'].get('kept') is not None; print('night ok; press stat', st['night'].get('press'))
    # save / load keeps the settled-from day
    import tempfile; pth = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(pth); n2 = LivingNet5.load_self(pth); assert n2._settled_from == net._settled_from
    print('ok test_credit8b')

if __name__ == '__main__': main()
