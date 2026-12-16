"""test_night7b.py (7B.5): night learning that keeps what it knows, on the toy world of test_feel7.
  1. the night record carries the loss per skill (parts) before/after, and the learning rate
  2. retention: a night that ruins the place skill is undone with why 'retain:place' even when the total loss is allowed anything
  3. after an undone night the learning rate halves; a kept night grows it back, never above the base
  4. balanced replay: sleep() counts the spoken and said moments it gives their share
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_night7b.py"""
import os, sys, random, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.body_state import Body

V, D = 8, 384; YES = 7
def look(dark, rng): v = torch.randn(D, generator=rng) * 0.3; v[0] += 3 if dark else -3; return F.normalize(v, dim=0)

def live(net, day, seed=1):
    r = random.Random(seed + day); rng = torch.Generator().manual_seed(seed + day); body = net.body
    net.mem.day = day; net.new_day()
    for i in range(200):
        dark = (i // 40) % 2 == 1
        feel = body.step(blocked=dark, progress=(not dark) and i % 40 == 0, contact=(not dark) and r.random() < 0.3, surprise=r.random() * 0.3, effort=0.2, settling=dark and r.random() < 0.2, active=not dark, frozen=dark)
        net.tick(look(dark, rng), None, (r.uniform(0, 4), r.uniform(0, 2)), 12.0, body=[r.uniform(0, 1), 0.0, 0.0] + [0.0] * 8 + feel, own=[0.0] * 5, voices=[voice([YES], who=0)] if (not dark and r.random() < 0.2) else [])
        net.note(said=r.random() < 0.3, feel=feel, guess=None, wclose=0.0, bump=dark and r.random() < 0.1)

torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=6, window=6, burn=0, batch=16, carry=True, talk=True, lr=1e-3); net.yes_word = YES; net.body = Body()
live(net, 0); st = net.sleep(); n0 = st['night']; print('night 0', {k: v for k, v in n0.items() if k != 'feel'}, 'replay', st.get('replay'))
# 1. parts and lr in the record
assert 'parts' in n0 and all(k in n0['parts'] for k in ('place', 'words', 'act', 'talk')), n0['parts']
assert all(len(v) == 2 for v in n0['parts'].values())
assert n0['kept'] is True and 'lr' in n0 and abs(n0['lr'] - 1e-3) < 1e-9, n0      # the first night is always kept; the rate stays at the base
# 4. balanced replay counted
assert st['replay']['spoken'] > 0 and st['replay']['said'] > 0, st['replay']
# 2. retention: a night that ruins the place head is undone with 'retain:place', even when the total is let through (keep_tol huge)
live(net, 1)
step0 = net.opt.step; W0 = net.out_place.weight.detach().clone(); net.keep_tol = 100.0
def bad_step(*a, **k):                                                      # every step of the night also knocks the place head about
    out = step0(*a, **k)
    with torch.no_grad(): net.out_place.weight.add_(torch.randn_like(net.out_place.weight) * 0.3); net.out_place.bias.add_(torch.randn_like(net.out_place.bias) * 0.3)
    return out
net.opt.step = bad_step
st = net.sleep(); n1 = st['night']; net.opt.step = step0; net.keep_tol = 0.01; print('night 1 (ruined place head)', {k: v for k, v in n1.items() if k != 'feel'})
assert n1['kept'] is False and n1['why'] == 'retain:place', n1
assert n1['parts']['place'][1] > n1['parts']['place'][0] * 1.15
assert torch.allclose(net.out_place.weight, W0)                             # the night was undone: the head is as it was
# 3. the learning rate halves after the undone night, grows back after a kept one, never above the base
assert abs(n1['lr'] - 5e-4) < 1e-9, n1['lr']
live(net, 2); st = net.sleep(); n2 = st['night']; print('night 2', {k: v for k, v in n2.items() if k not in ('feel', 'parts')})
if n2['kept']: assert abs(n2['lr'] - 6.25e-4) < 1e-9, n2['lr']
else: assert abs(n2['lr'] - 2.5e-4) < 1e-9, n2['lr']
for _ in range(6):
    live(net, 3); st = net.sleep()
assert st['night']['lr'] <= 1e-3 + 1e-12 and st['night']['lr'] >= 2.5e-4 - 1e-12, st['night']['lr']
print('night7b ok')
