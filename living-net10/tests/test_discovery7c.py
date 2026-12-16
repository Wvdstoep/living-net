"""(7C) discovery mode: boredom rises while nothing happens and falls when it makes something happen; events_of marks own-caused change;
the night copies an own move that led to a change (disc) even without any light; the feel forecast has 8 outputs; a 7B self (5 feelings,
6 forecast outputs) loads with the body embedding padded and a fresh forecast head."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, voice, _f4
from livingnet.body_state import Body, FEEL, events_of
from school.run_life import world_words
V = len(world_words('baby7', True))

def small(**kw):
    torch.manual_seed(0); n = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=16, window=4, burn=0, batch=8, carry=True, talk=True, mouth=2, think=True, lr=3e-3, **kw); n.body = Body(); return n

def main():
    from livingnet.body_state import FEEL8; assert FEEL8 == 11 and FEEL == 12   # (life 8: was 6; life 9 step 6: + L)
    b = Body()
    for _ in range(40): b.step(settling=1.0)                                 # nothing happens, it does nothing
    bored = b.B; assert bored > 0.5, bored
    b.step(change=1.0, active=1.0); assert b.B < bored - 0.15, (bored, b.B)   # it made something happen: boredom drops
    f = b.feel(); assert len(f) == FEEL   # (life 8: was 6; life 9 step 6: 12)
    print('boredom after 40 still moments', round(bored, 3), '-> after one own change', round(b.B, 3))
    # events_of: a self-push, a new thing in view, a new room (with the memory)
    mk = lambda **c: {'check': {'driver': 'self', 'lit': 1.0, 'sees': None, 'room': 0, 'bump': False, 'push': None, **c}, 'move': [0.3, 0, 0, 0], 'ears': np.zeros((2, 100), np.int16), 'words': []}
    class H: cmd = (0.3, 0.0, False); last_press = None
    mem = {}
    e0 = events_of(mk(), None, H, 1.0, 0.0, mem); e1 = events_of(mk(sees='dog'), None, H, 1.0, 0.0, mem); e2 = events_of(mk(sees='dog'), None, H, 1.0, 0.0, mem)
    e3 = events_of(mk(room=1), None, H, 1.0, 0.0, mem); e4 = events_of(mk(room=1, push=('ball', 'self')), None, H, 1.0, 0.0, mem)
    print('change: nothing', e0['change'], 'new thing', e1['change'], 'same thing again', e2['change'], 'new room', e3['change'], 'own push', e4['change'])
    assert e0['change'] == 0.3 and e1['change'] == 0.7 and e2['change'] == 0.3 and e3['change'] == 0.7 and e4['change'] == 1.0   # (7C.2) moving freely itself counts 0.3
    # the night: an own move that led to a change is copied (no light anywhere)
    net = small(); net.new_day(); rng = np.random.default_rng(1)
    for i in range(60):
        own = [0.4, 0.0, 30.0, 0.0, 0.0] if i % 3 == 0 else [0.0, 0.0, 0.0, 0.0, 0.0]
        net.tick(None, None, (1.0, 1.0), 12.0, body=[0.4 if i % 3 == 1 else 0.0, 0.0, 30.0 if i % 3 == 1 else 0.0, 0.0] + [0.0] * 7 + [0.1, 0.2, 0.0, 0.0, 0.0, 0.5], own=own, voices=[], cell=-1)
        net.note(selfdrive=True, feel=[0.1, 0.2, 0.0, 0.0, 0.0, 0.5], disc=1.0 if i % 3 == 1 else 0.0, surp=0.0)   # the move at i%3==0 -> a change at i%3==1
    def probe():                                                         # (life 9 step 6) the act head on the lived moments where it moved (i%3==0), in their own context, not from a blank state
        with torch.no_grad():
            h = torch.zeros(1, net.H); fw, tn = [], []
            for i in range(len(net.diary['day'])):
                h, _ = net._step(h, net._pack([net._rec(i)]))
                if i % 3 == 0: a = net.out_act(h)[0]; fw.append(float(a[0])); tn.append(float(a[2]))
        return torch.tensor([np.mean(fw), 0.0, np.mean(tn)])
    pa0 = probe()
    assert net.out_dfeel[-1].out_features == 16   # (life 8) 7 feelings forecast, mean and spread; (life 9 step 6) 8 with L
    net.keep_tol = 100; st = net.sleep(); n0 = st['night']; print('night with disc rewards:', {k: n0.get(k) for k in ('kept', 'before', 'after')}, 'act part', (n0.get('parts') or {}).get('act'))
    pa1 = probe()
    print('act head forward / turn before and after the night', round(float(pa0[0]), 3), round(float(pa1[0]), 3), '/', round(float(pa0[2]), 3), round(float(pa1[2]), 3))
    assert float(pa1[0]) > float(pa0[0]) and float(pa1[2]) > float(pa0[2]), 'the own move that made something happen was not copied'   # (step 6) on the lived moments: forward and the turn both move toward what it did (0.4, 30)
    # a 7B-shaped self (5 feelings, 6 forecast outputs) loads into the 7C shape
    p = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(p); s = torch.load(p, weights_only=False)
    w = s['weights']; w['bemb.weight'] = w['bemb.weight'][:, :-1].clone(); w['out_dfeel.2.weight'] = w['out_dfeel.2.weight'][:6].clone(); w['out_dfeel.2.bias'] = w['out_dfeel.2.bias'][:6].clone(); torch.save(s, p)
    net2 = LivingNet5.load_self(p); assert net2.bemb.weight.shape[1] == 11 + 6 + FEEL and float(net2.bemb.weight[:, -1].abs().sum()) == 0.0 and net2.out_dfeel[-1].out_features == 16
    print('a 7B self loads: body embedding padded (last column 0), forecast head fresh')
    assert list(_f4([1, 2, 3, 4, 5]))[:4] == [1, 2, 3, 0] and list(_f4([1, 2, 3, 4, 5, 6])) == [1, 2, 3, 6, 0, 0, 0, 0]   # (life 8) seven felt values; (life 9 step 6) eight with L; old pages: zeros
    print('discovery7c ok')

if __name__ == '__main__': main()
