"""Life 7B step 1: a saved self and house continue exactly where they were (dice, toys, curtains, echo state)."""
import sys, os, json, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch


def test_home_state_round_trip():
    from school.homelife import Home7
    from school.run_life import home_state, home_restore
    A = Home7(11, 'gemini', real='test', ir_width=64, talk=True); A.day = 5; A.circumstances(); A.driver = 'self'; A.hour = 10.0
    for i in range(30): A.moment((0.3, 0, 5.0, 0), [('play', 0)] if i % 7 == 0 else [])
    A.move_thing('ball', A.pos['ball'][0] + 0.3, A.pos['ball'][1]); A.curtains[A.w.room_of(A.x, A.y)] = 0.0
    s = json.loads(json.dumps(home_state(A)))
    assert 'ball' in s['toys'] and 'teddy' in s['toys'] and s['nm'] == A.nm and s['curtains']
    B = Home7(11, 'gemini', real='test', ir_width=64, talk=True); B.day = 5; B.circumstances(); B.driver = 'self'; B.hour = A.hour; B.x, B.y, B.h = A.x, A.y, A.h; B.lights = list(A.lights)
    home_restore(B, s)
    assert B.pos['ball'] == A.pos['ball'] and B.curtains == A.curtains and B.nm == A.nm and B.recent_words == A.recent_words and B.sayback == A.sayback
    ra = [float(A.rng.random()) for _ in range(5)]; rb = [float(B.rng.random()) for _ in range(5)]; assert ra == rb


def test_self_rng_round_trip():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from school.run_life import world_words
    V = len(world_words('baby7', True))
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=3, steps=2, window=4, burn=0, batch=4, carry=True, talk=True); net.body = Body()
    for _ in range(7): net.rng.random(); torch.rand(1); np.random.rand()
    d = tempfile.mkdtemp(); p = os.path.join(d, 'self.pt'); net.save_self(p)
    a = (net.rng.random(), float(torch.rand(1)), float(np.random.rand()))
    net2 = LivingNet5.load_self(p)
    b = (net2.rng.random(), float(torch.rand(1)), float(np.random.rand()))
    assert a == b, (a, b)


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
