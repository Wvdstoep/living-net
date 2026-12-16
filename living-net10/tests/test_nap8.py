"""test_nap8.py (life 8): the nap. A small self in the family home with an empty rest store falls asleep: eyes closed, no commands,
no sound, the rest store refills (4x a quiet moment) and it wakes at 80%; a nap is a small night (nap_learn: a few steps on today).
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_nap8.py"""
import sys, os, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from livingnet.net5 import LivingNet5, Home
from livingnet.body_state import Body
from school.run_life import world_words, listener
from school.homelife import Home7
from school.talk import Talk
V = len(world_words('baby7', True)); torch.manual_seed(0)
net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.driver = 'self'; L.hour = 10.0
tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); tk.nap_on = True; net.new_day()   # (audit 13 Dec) the nap is switched on by the life only; this test switches it on itself
for i in range(20): tk.moment(L.moment((0.0, 0.0, 0.0, 0.0), []))          # awake: 20 moments of diary for the nap to learn from
assert tk.nap == 0 and tk.naps == 0
net.body.R = 0.0; net.body._energy_feel(); assert net.body.Y == 1.0
rest = []; naps = []; cmds = []; saids = []
for i in range(120):
    r = tk.moment(L.moment((0.0, 0.0, 0.0, 0.0), [])); rest.append(r['rest']); naps.append(r['nap']); cmds.append(r['exe']['cmd']); saids.append(r['said'])
    if not r['nap'] and i > 5: break
print('fell asleep at moment', naps.index(True), 'woke after', sum(naps), 'moments; rest', rest[0], '->', rest[-1], '; nap learning steps', tk.nap_steps)
assert naps[0] is True and tk.naps == 1, (naps[:3], tk.naps)
k = sum(naps); assert 20 <= k <= 150, k
assert all(c == [0.0, 0.0, False] for c, n in zip(cmds, naps) if n), cmds[:5]
assert not any(s for s, n in zip(saids, naps) if n), 'it spoke asleep'
assert rest[k - 1] >= 0.8 and naps[k] is False, (rest[k - 1], naps[k:k + 2])
assert tk.nap_steps >= 1, tk.nap_steps
ex = net.diary['exe'][-k - 1:-1]; assert all(e.get('nap') for e in ex), 'the diary pages do not carry the nap'
looks = net.diary['look'][-k - 1:-1]; assert all(l is None or float(l.float().abs().sum()) == 0 for l in looks), 'it saw with its eyes closed'
print('nap8 ok')
