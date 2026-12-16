"""test_feel7b.py (7B.6): the action-conditioned feel forecast on a toy diary where its own command decides its need.
  Toy rule: driving forward (own fwd > 0.5) raises need D by 0.08 a moment; waiting lowers it by 0.04. S and A drift a little.
  1. the night loss has a 'dfeel' part; feel_report gives dmae1/dper1, dmae4/dper4
  2. after some nights the forecast beats 'no change' at both horizons and feel_plan turns on
  3. with feel_plan on, plan() weighs the forecast: forward candidates lose worth against waiting (feelGain lower for forward)
  4. save/load keeps feel_plan and the head; a self saved without the head loads (the head starts fresh)
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_feel7b.py"""
import os, sys, random, tempfile, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.body_state import Body
from livingnet.think import plan, own_of

V, D = 8, 384
def look(rng): return F.normalize(torch.randn(D, generator=rng), dim=0)

def live(net, day, seed=1, n=240):
    r = random.Random(seed + day); rng = torch.Generator().manual_seed(seed + day); net.mem.day = day; net.new_day()
    Dn, S, A = 0.5, 0.2, 0.1; own = [0.0] * 5
    for i in range(n):
        feel = [round(Dn, 4), round(S, 4), round(A, 4), 0.0]
        net.tick(look(rng), None, (r.uniform(0, 4), r.uniform(0, 2)), 12.0, body=[own[0] / 2, 0.0, 0.0] + [0.0] * 8 + feel, own=own, voices=[])
        net.note(said=False, feel=feel, guess=None, wclose=0.0, bump=False, selfdrive=True)
        fwd = r.random() < 0.5; own = own_of(0.4 if fwd else 0.0, 0.0, False)       # the command decided now: the own of the next moment
        Dn = min(1.0, max(0.0, Dn + (0.08 if fwd else -0.04))); S = min(1.0, max(0.0, S + r.uniform(-0.01, 0.01))); A = min(1.0, max(0.0, A + r.uniform(-0.01, 0.01)))

torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=40, window=6, burn=0, batch=16, carry=True, talk=True, think=True, lr=2e-3); net.body = Body(); net.feel_detach = False
rep = None
for day in range(10):
    live(net, day); st = net.sleep(); rep = st['night'].get('feel'); print("night", day, "feel", rep, "feelPlan", st["night"].get("feelPlan"), "gate", st["night"].get("feelGate"), 'dfeel part', st['night']['parts'].get('dfeel'))
    if st['night'].get('feelPlan'): break
# 1.
assert 'dfeel' in st['night']['parts'] and rep and all(k in rep for k in ('dmae1', 'dper1', 'dmae4', 'dper4', 'dn')), (st['night']['parts'], rep)
# 2.
g = st['night']['feelGate']; assert net.feel_plan is True and g['open'] and (g['margin1'] > 0 if g['why'] == 'held' else rep['dmae1'] < rep['dper1']), (g, rep)   # (life 10 D3) judged on held segments, +1 horizon; +4 has its own gate (open4)
# 3. the planner: forward candidates forecast more need -> lower gain than waiting
net.new_day(); rng = torch.Generator().manual_seed(5)
for _ in range(5): net.tick(look(rng), None, (1.0, 1.0), 12.0, body=[0.0] * 11 + [0.5, 0.2, 0.1, 0.0], own=[0.0] * 5, voices=[])
choice, say, out = plan(net, net.h_last, (0.4, 0.0, False), move=True, speak=False)
g = dict(zip([(c['fwd'], c['press']) for c in out['cands']], out['feelGain'])); print('feelGain per candidate', [(c['fwd'], c['turn'], c['press'], v) for c, v in zip(out['cands'], out['feelGain'])])
wait = [v for (f, p), v in g.items() if f == 0 and not p]; fwd = [v for (f, p), v in g.items() if f > 0.2 and not p]
assert wait and fwd and max(fwd) < min(wait), (wait, fwd)
net.feel_plan = False; _, _, out0 = plan(net, net.h_last, (0.4, 0.0, False), move=True, speak=False); assert 'feelGain' not in out0; net.feel_plan = True
# 4. save / load; an old self without the head
p = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(p); net2 = LivingNet5.load_self(p, talk=True, think=True)
assert net2.feel_plan is True and torch.allclose(net2.out_dfeel[0].weight, net.out_dfeel[0].weight)
s = torch.load(p, weights_only=False); s['weights'] = {k: v for k, v in s['weights'].items() if not k.startswith('out_dfeel.')}; s['feel'].pop('plan'); torch.save(s, p + '2')
from livingnet.diskdiary import to_disk
net3 = LivingNet5.load_self(p + '2', talk=True, think=True); assert net3.feel_plan is False and net3.out_dfeel is not None
print('feel7b ok')
