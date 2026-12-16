"""Life 7B step 2: the signal fixes. Run from living-net7b with PYTHONPATH=../living-net-eval/pylib."""
import sys, os, math, inspect, copy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_lit_reaches_body():
    from school.homelife import Home7
    from livingnet.body_state import lit_of, events_of
    L = Home7(1, 'gemini', real='test', ir_width=64, talk=True); L.day = 5; L.circumstances(); L.driver = 'self'
    L.hour = 12.0; L.lights = [False] * len(L.w.rooms); L.curtains = {}
    m = L.moment((0, 0, 0, 0), [])
    assert lit_of(m) == m['check']['lit'] and lit_of(m) > 0.8, lit_of(m)              # noon, curtains open: bright
    ev = events_of(m, None, L, None, 0.0); assert not ev['frozen'], ev                 # free and lit: the activity trace decays
    L.curtains = {i: 0.0 for i in range(len(L.w.rooms))}; m2 = L.moment((0, 0, 0, 0), [])
    assert lit_of(m2) < 0.3; assert events_of(m2, None, L, None, 0.0)['frozen']       # curtains closed by day: dark
    ev3 = events_of(m2, None, L, 0.0, 0.0); assert ev3['progress'] == 0.0
    L.curtains = {}; m3 = L.moment((0, 0, 0, 0), []); assert events_of(m3, None, L, lit_of(m2), 0.0)['progress'] == 1.0   # the light came
    try: lit_of({'check': {}}); raise AssertionError('missing brightness must fail')
    except KeyError: pass


def test_say_weight_chain():
    """the 0.1 fallback hangs on the reply chain, the relief check comes after it"""
    from livingnet import net5
    src = inspect.getsource(net5.LivingNet5._talk_loss).splitlines()
    i_word = next(i for i, l in enumerate(src) if "k == 'word'" in l); i_fb = next(i for i, l in enumerate(src) if "speech') is None: sw_[b] = 0.1" in l)
    i_rel = next(i for i, l in enumerate(src) if 'self._relief(r, nxt[b])' in l)
    assert i_word < i_fb < i_rel, (i_word, i_fb, i_rel)
    assert src[i_fb].strip().startswith('elif') and src[i_rel].strip().startswith('if ')


def test_disposable_keeps_body():
    from school.run_life import disposable
    from livingnet.body_state import Body
    class N:
        pass
    import torch
    n = N(); n.diary = {'day': [1, 2]}; n.h = torch.zeros(2); n.h_last = None; n.mem = {}; n.body = Body(); n.body.D = 0.42
    with disposable(n):
        n.body.step(blocked=1.0); n.body.D = 0.9; n.diary['day'].append(3)
    assert abs(n.body.D - 0.42) < 1e-9 and n.body.t == 0 and len(n.diary['day']) == 2


def test_t7_interruption_is_dark():
    from school.homelife import Home7
    from school.tests7 import _dark
    L = Home7(3, 'gemini', real='test', ir_width=64, talk=True); L.day = 5; L.circumstances(); L.hour = 15.0; L.lights = [True] * len(L.w.rooms)
    r = L.w.room_of(L.x, L.y); assert L.light(r) >= 0.9
    _dark(L); assert L.light(r) < 0.3, L.light(r)


def test_answered_not_misunderstood():
    from school import run_life
    src = inspect.getsource(run_life)
    assert "'understood' in e and 'misunderstood' not in e" in src and src.count("sum('understood' in e for e") == 0


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
