"""life 7A: the felt body through the network on a toy world (no home, no assets): python3 tests/test_feel7.py
  1. ticks take body 11 + feel 4; the night runs the feel loss and reports mae vs persistence on held moments
  2. the body state and its settings survive save/load
  3. the voice fix: an answered sound is a mouth target only with a guessed word and wclose >= lenient_w
"""
import os, sys, random, tempfile, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, Home, voice, BODY
from livingnet.body_state import Body, FEEL

V, D = 8, 384; YES = 7
assert BODY == 11 + FEEL
def look(dark, rng): v = torch.randn(D, generator=rng) * 0.3; v[0] += 3 if dark else -3; return F.normalize(v, dim=0)

def live(net, days, seed=1):
    r = random.Random(seed); rng = torch.Generator().manual_seed(seed); body = net.body
    for d in range(days):
        net.mem.day = d; net.new_day()
        for i in range(200):
            dark = (i // 40) % 2 == 1                                        # dark stretches: it is blocked, nobody answers -> D climbs; lit: progress, contact
            feel = body.step(blocked=dark, progress=(not dark) and i % 40 == 0, contact=(not dark) and r.random() < 0.3, surprise=r.random() * 0.3, effort=0.2, settling=dark and r.random() < 0.2, active=not dark, frozen=dark)
            net.tick(look(dark, rng), None, None, 12.0, body=[r.uniform(0, 1), 0.0, 0.0] + [0.0] * 8 + feel, own=[0.0] * 5, voices=[voice([YES], who=0)] if (not dark and r.random() < 0.2) else [])
            net.note(said=r.random() < 0.3, feel=feel, guess=None, wclose=0.0, bump=dark and r.random() < 0.1)
        st = net.sleep()
    return st

torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=8, window=6, burn=0, batch=16, carry=True, talk=True); net.yes_word = YES; net.body = Body()
st = live(net, 3)
fr = st['night'].get('feel'); print('night', st['night'])
assert fr is not None and fr['n'] >= 10 and 'mae' in fr and 'persist' in fr and fr['detached'] is True
assert net.body.D > 0 or net.body.S > 0                                   # it lived through dark stretches: the body is not at rest
# 2. save / load
p = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.feel_w = 0.7; net.lenient_w = 0.2; net.save_self(p); net2 = LivingNet5.load_self(p, talk=True)
assert net2.body.feel() == net.body.feel() and net2.feel_w == 0.7 and net2.lenient_w == 0.2 and net2.feel_detach is True, (net2.body.feel(), net.body.feel())
net2.new_day(); assert net2.body.A == 0.0 and net2.body.g == 0.0
# 3. the voice fix, on a v1 mouth
net3 = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=True); net3.yes_word = YES
FB, FT = net3.mouth.FB, net3.mouth.FT; vp = torch.rand(FB, FT); h = torch.randn(2, net3.H)
nx = [{'voices': [voice([YES], who=0)], 'look': None, 'cell': None, 'hour': 12.0, 'body': None}] * 2
def L(guess, wclose):
    recs = [{'own': None, 'body': None, 'said': True, 'vpic': vp, 'speech': None, 'guess': guess, 'wclose': wclose, 'look': None, 'voices': [], 'cell': None, 'hour': 12.0}] * 2
    return float(net3._talk_loss(h, recs, nx))
open_, gated, far = L('on', 0.5), L(None, 0.9), L('on', 0.05)
print('talk loss answered: near a word %.4f | no guessed word %.4f | guessed but far %.4f' % (open_, gated, far))
assert abs(gated - far) < 1e-6 and abs(open_ - gated) > 1e-6             # only a guessed word that is near enough makes its own sound the target
print('feel ok')
