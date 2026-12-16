"""
test_talk.py — the talk parts of N5 on a toy world (no home, no assets):
  1. whose movement: in 'held' stretches the body moves by itself (someone else) while its commands differ; in 'free' stretches the body
     does what it commanded. After some nights, out_agency must be higher on its own movements than on the held ones (held-out moments).
  2. say + answered: speaking in 'dark' moments is answered ('yes' from the person near), elsewhere not: it must want to speak more in the dark.
  3. a self keeps talk and the answer word across save/load.
"""
import os, sys, random, tempfile, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, Home, voice

V, D = 8, 384; YES = 7
def look(dark, rng): v = torch.randn(D, generator=rng) * 0.3; v[0] += 3 if dark else -3; return F.normalize(v, dim=0)

def live(net, days, seed=1, explore=0.3):
    r = random.Random(seed); rng = torch.Generator().manual_seed(seed); pc, pf, said, pdark = None, False, False, False
    for d in range(days):
        net.mem.day = d
        for _ in range(240):
            dark = r.random() < 0.5
            body = (pc if pf else [r.uniform(0, 1), 0.0, r.uniform(-1, 1)]) if pc else [0.0, 0.0, 0.0]   # held: someone else moves it
            own = (pc + [0.0, 1.0 if said else 0.0]) if pc else [0.0] * 5
            ans = said and pdark                                                                     # speaking in the dark is answered
            net.tick(look(dark, rng), None, None, 12.0, body=body + [0.0] * 8, own=own, voices=[voice([YES], who=0)] if ans else [])
            said = r.random() < max(net.say_p(), explore); net.note(said=said)
            pc, pf, pdark = [r.uniform(0, 1), 0.0, r.uniform(-1, 1)], r.random() < 0.5, dark
        net.sleep()

def test_talk():
    torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=60, window=6, burn=0, batch=32, carry=True, talk=True); net.yes_word = YES; net._dark_prev = False
    live(net, 8)   # (8B step 2) the held windows are honest: the overfitting night 1 is undone, so the toy needs two more days for its agency margin (6 days gave 0.60 vs 0.53; 8 give 0.62 vs 0.27)
    r = random.Random(9); rng = torch.Generator().manual_seed(9); a_own, a_held, s_dark, s_lit = [], [], [], []; pc, pf = None, False
    for _ in range(300):
        dark = r.random() < 0.5
        body = (pc if pf else [r.uniform(0, 1), 0.0, r.uniform(-1, 1)]) if pc else [0.0, 0.0, 0.0]
        net.tick(look(dark, rng), None, None, 12.0, body=body + [0.0] * 8, own=(pc + [0.0, 0.0]) if pc else [0.0] * 5)
        if pc: (a_own if pf else a_held).append(net.agency())
        (s_dark if dark else s_lit).append(net.say_p()); pc, pf = [r.uniform(0, 1), 0.0, r.uniform(-1, 1)], r.random() < 0.5
    print('agency own %.2f held %.2f | say dark %.2f lit %.2f' % (np.mean(a_own), np.mean(a_held), np.mean(s_dark), np.mean(s_lit)))
    assert np.mean(a_own) > np.mean(a_held) + 0.15
    assert np.mean(s_dark) > np.mean(s_lit)
    p = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(p); n2 = LivingNet5.load_self(p)
    assert n2.talk and n2.yes_word == YES

if __name__ == '__main__':
    test_talk(); print('ok test_talk')
