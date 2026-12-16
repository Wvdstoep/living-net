"""test_odo7b.py (7B.7): the odometer while the eyes are closed.
  1. tick(closed=True) adds up the body's movement and counts the moments; open eyes reset it; the diary page keeps it
  2. the state differs with and without the odometer (it is an input); imagined steps carry none
  3. a night with --blind runs (the blind stretches carry the odometer and hide the place) and is kept
  4. an older self (saved without odometer columns) loads: the core is padded, the odometer head fresh
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_odo7b.py"""
import os, sys, random, tempfile, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, Home, voice, ODO_DIM
from livingnet.body_state import Body

V, D = 8, 384
def look(rng): return F.normalize(torch.randn(D, generator=rng), dim=0)
torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=4, window=8, burn=0, batch=8, carry=True, talk=True, blind=0.5); net.body = Body(); net.new_day()
rng = torch.Generator().manual_seed(1)
# 1.
net.tick(look(rng), None, (1.0, 1.0), 12.0, body=[0.4, 0.0, 0.5] + [0.0] * 12, own=[0.0] * 5, voices=[]); assert net.odo is None and net.diary['odo'][-1] is None
net.tick(look(rng), None, (1.0, 1.0), 12.0, body=[0.4, 0.0, 0.5] + [0.0] * 12, own=[0.0] * 5, voices=[], closed=True); assert np.allclose(net.odo, [0.4, 0.0, 0.5, 1.0]), net.odo
net.tick(look(rng), None, (1.0, 1.0), 12.0, body=[0.2, 0.1, -0.5] + [0.0] * 12, own=[0.0] * 5, voices=[], closed=True); assert np.allclose(net.odo, [0.6, 0.1, 0.0, 2.0]), net.odo
assert np.allclose(net.diary['odo'][-1], [0.6, 0.1, 0.0, 2.0]) and np.allclose(net.diary['odo'][-2], [0.4, 0.0, 0.5, 1.0])
net.tick(look(rng), None, (1.0, 1.0), 12.0, body=[0.2, 0.1, -0.5] + [0.0] * 12, own=[0.0] * 5, voices=[]); assert net.odo is None and net.diary['odo'][-1] is None
# 2.
r = {'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None}
h0 = torch.zeros(1, net.H); ha = net._step(h0, net._pack([dict(r)]))[0]; hb = net._step(h0, net._pack([dict(r, odo=[3.0, 0.0, 2.0, 5.0])]))[0]
assert not torch.allclose(ha, hb)
from livingnet.think import imag_P
assert float(imag_P(net, 2)['odo_on'].sum()) == 0
# 3. a night with blind stretches
net.new_day(); rr = random.Random(2)
for day in range(2):
    net.mem.day = day; net.new_day()
    for i in range(120): net.tick(look(rng), None, (rr.uniform(0, 4), rr.uniform(0, 2)), 12.0, body=[rr.uniform(0, 0.5), 0.0, rr.uniform(-1, 1)] + [0.0] * 12, own=[0.0] * 5, voices=[voice([3], who=0)] if rr.random() < 0.2 else []); net.note(said=False, feel=[0.3, 0.2, 0.1, 0.0])
    st = net.sleep()
print('night', {k: v for k, v in st['night'].items() if k not in ('feel',)})
assert st['night']['kept'] is True and 'place' in st['night']['parts']
# 4. an older self without the odometer
p = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(p); s = torch.load(p, weights_only=False)
w = s['weights']; w['core.weight_ih'] = w['core.weight_ih'][:, :-(ODO_DIM + 1)]; s['weights'] = {k: v for k, v in w.items() if not k.startswith('odemb.')}; torch.save(s, p)
net2 = LivingNet5.load_self(p, talk=True, blind=0.5); assert net2.core.weight_ih.shape[1] == net.core.weight_ih.shape[1]
assert torch.all(net2.core.weight_ih[:, -(ODO_DIM + 1):] == 0) and torch.allclose(net2.core.weight_ih[:, :-(ODO_DIM + 1)], net.core.weight_ih[:, :-(ODO_DIM + 1)])
print('odo7b ok')
