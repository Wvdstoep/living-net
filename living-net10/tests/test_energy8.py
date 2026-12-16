"""(life 8) the energy store, the rest store and their five feelings; feeding; the bottle at the fridge; solid things; blind moments; the forecast dims."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np

def main():
    from livingnet.body_state import Body, FEEL, FEEL8, events_of
    assert FEEL8 == 11 and FEEL == 12
    b = Body(); assert b.E == 1.0 and b.R == 1.0 and len(b.feel()) == FEEL
    for _ in range(450): b.step(active=1.0, effort=0.5)                       # a long morning of moving
    print('after 450 moving moments: E', round(b.E, 3), 'H', round(b.H, 3), 'T', round(b.T, 3), 'R', round(b.R, 3), 'Y', round(b.Y, 3))
    assert b.E < 0.3 and b.H > 0.4 and b.T > 0.2 and b.R < 0.5 and b.Y > 0.5 and not b.empty
    b.T = 0.3; t0 = b.T
    for _ in range(5): b.step(cried=1.0)                                       # it cries, nobody answers: stress climbs faster, the store drains
    assert b.T > t0, (b.T, t0)
    e0 = b.E; b.step(fed=1.0)
    print('fed: E', round(e0, 3), '->', round(b.E, 3), 'Z', b.Z, 'H', round(b.H, 3), 'T', round(b.T, 3), 'last', {k: b.last[k] for k in ('fed', 'progress', 'contact')})
    assert b.E > e0 + 0.4 and b.Z == 1.0 and b.H == 0.0 and b.last['progress'] == 1.0 and b.last['contact'] == 1.0
    for _ in range(12): b.step()
    assert b.Z < 0.1 and b.H < 0.15                                            # satisfaction fades; the store is half full, so little hunger
    r0 = b.R
    for _ in range(100): b.step(settling=1.0)                                  # quiet: rest comes back
    assert b.R > r0 + 0.2, (b.R, r0)
    b.E = 0.001; b.step(active=1.0); assert b.empty and b.W == 1.0, (b.E, b.W)   # empty: weak to the full, the day ends
    b.new_day(); assert b.E >= 0.9 and b.R == 1.0 and not b.empty and b.Y == 0.0
    # events_of: fed and cried
    mk = lambda **c: {'check': {'driver': 'self', 'lit': 1.0, 'sees': None, 'room': 0, 'bump': False, 'push': None, **c}, 'move': [0.0, 0, 0, 0], 'ears': np.zeros((2, 100), np.int16), 'words': []}
    class H: cmd = (0.0, 0.0, False); last_press = None
    e = events_of(mk(fed=True), {'exe': {'loud': True}}, H, 1.0, 0.0, {}); assert e['fed'] == 1.0 and e['cried'] == 1.0 and e['progress'] == 1.0 and e['contact'] == 1.0
    e = events_of(mk(), None, H, 1.0, 0.0, {}); assert e['fed'] == 0.0 and e['cried'] == 0.0
    # net5: the body sense and the change forecast grew; the planner reads seven feelings
    from livingnet.net5 import LivingNet5, Home, BODY, NF, _f4
    from school.run_life import world_words, blind_moment
    from livingnet.net5 import HAND; assert BODY == 24 + HAND and NF == 8 and len(_f4(b.feel())) == 8   # (life 9 step 1) the hand's 6 columns; (step 6) + L in the body and the forecast
    n = LivingNet5(len(world_words('baby7', True)), home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=2, carry=True, talk=True, mouth=2, think=True)
    assert n.out_dfeel[-1].out_features == 16 and n.stress_w == 1.0 and n.hunger_w == 0.5 and n.tired_w == 0.3
    # the home: solid things, the sofa off the door, the bottle at the fridge, a cry answered with milk
    from school.homelife import Home7
    L = Home7(seed=3, talk=True, family=False); L.day = 1; L.circumstances(); L.lights = [True] * 4; L.driver = 'self'; L.circ['family_here'] = True; L.listening = 1.0; L.circ['delay'] = (1, 1)
    sofa = next(t for t in L.things_now() if t[0] == 'sofa'); assert L.thing_at(sofa[2], sofa[3]) == 'sofa' and L.free(6.0, 3.6), 'the door to the bathroom must be free'
    bed = next(t for t in L.things_now() if t[0] == 'bed'); L.x, L.y, L.h = bed[2], bed[3] - 1.0, math.pi / 2; L.bump = False
    mv, p = L.step(0.5, 0); assert mv < 0.4, mv; mv, p = L.step(0.5, 0); assert mv < 0.02 and L.bump, (mv, L.bump)   # it drives up to the bed, then into it: felt like a wall
    L.driver = 'carrier'; L.x, L.y = bed[2], bed[3] - 1.0; L.h = math.pi / 2; L.step(0.5, 0); mv, p = L.step(0.5, 0); assert mv < 0.02, mv   # the person cannot pass through it either
    L.x, L.y, L.h = sofa[2], sofa[3] + 1.2, -math.pi / 2; tx, ty = sofa[2], sofa[3] - 0.0   # the person walks to the far side of the sofa: around it, never through it
    for mv_, voices, pr in L.walk(sofa[2] + 1.3, sofa[3], stop=0.3, light=False): assert L.thing_at(L.x, L.y, margin=0.0) is None, (L.x, L.y)
    assert math.hypot(L.x - sofa[2] - 1.3, L.y - sofa[3]) < 0.5, (L.x, L.y)
    L.driver = 'self'; L.body = b; b.E = 0.3; b._energy_feel(); assert L.hungry()
    f = next(t for t in L.things_now() if t[0] == 'fridge'); L.x, L.y = f[2] + 0.9, f[3]; L.h = math.pi; assert L.at_fridge()
    m = L.moment((0, 0, 0, 0), []); assert m['check']['fed'] and L.feed_stats['selfFed'] == 1
    L.x, L.y = 2.0, 2.0; L.person = (2.5, 2.0); L.fed_now = False; L.hear_robot(None, None, 0.0, loud=True, level=1.0)
    assert L.feed_q is not None and L.feed_stats['cries'] == 1 and L.reply == 'yes', (L.feed_q, L.feed_stats)
    m = L.moment((0, 0, 0, 0), []); assert m['check']['fed'] and L.feed_stats['fed'] == 1 and ('dinner', 0) in m['words']
    L.person = None; L.fed_now = False; L.hear_robot(None, None, 0.0, loud=True, level=1.0); assert L.feed_stats['lostCries'] == 1
    # blind moment: one flat colour, no infrared pair, no depth teacher
    m = L.moment((0, 0, 0, 0), []); blind_moment(m); img = np.asarray(m['colour']); assert img.ndim == 3 and float(img.reshape(-1, 3).std(0).max()) == 0.0 and m['ir'] is None and m['teacher']['depth'] is None
    print('ok test_energy8')

if __name__ == '__main__': main()
