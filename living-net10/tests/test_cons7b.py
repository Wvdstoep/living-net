"""test_cons7b.py (7B): consequence records with id, actor, expiry and who brought the light.
A small self lives 30 carried moments in the family home; at moment 8 a light elsewhere in its room is switched on by the family (no press).
  - every page has cons {id (1, 2, 3 ...), actor 'carrier', expires = idx + 20}
  - the page before the light got lit True, lit5 True, after 1, by 'other'
  - a page whose chain expired (20 moments) has lit5 False, after 20, by None
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_cons7b.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home
from livingnet.body_state import Body
from school.run_life import world_words, listener
from school.homelife import Home7
from school.talk import Talk

V = len(world_words('baby7', True)); torch.manual_seed(0)
net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['broken'] = set(); L.driver = 'carrier'; L.hour = 21.5
L.lights = [False] * len(L.w.rooms); L.curtains = {r: True for r in range(len(L.w.rooms))} if isinstance(getattr(L, 'curtains', None), dict) else L.curtains
tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); net.new_day()
lits = []
for i in range(30):
    if i == 8: L.lights[L.w.room_of(L.x, L.y)] = True                         # the family switches the light on (nobody near pressed)
    m = L.moment((0.0, 0.0, 0.0, 0.0), []); lits.append(round(m['check']['lit'], 2)); tk.moment(m)
C = net.diary['cons']; assert len(C) == 30, len(C)
ids = [c['id'] for c in C]; assert ids == list(range(1, 31)), ids
assert all(c['actor'] == 'carrier' and c['expires'] == i + 20 for i, c in enumerate(C)), C[:2]
print('lit by moment', lits); print('cons 7, 8:', C[7], C[8])
lit_up = [i for i in range(1, 30) if lits[i] > lits[i - 1] + 0.3]; assert lit_up and lit_up[0] == 8, lit_up
assert C[7]['lit'] is True and C[7]['lit5'] is True and C[7]['after'] == 1 and C[7]['by'] == 'other', C[7]
assert C[0]['lit5'] is True and C[0]['after'] == 8 and C[0]['by'] == 'other', C[0]      # the light within its 20 moments, 8 moments after
assert C[9].get('lit5') is False and C[9]['after'] == 20 and C[9]['by'] is None, C[9]   # expired, no light came after moment 9
assert 'lit5' not in C[29] and 'reply' not in C[29] and 'reply' in C[28] and 'lit5' not in C[28]   # the last page: only opened; the one before: its next moment known, the light not yet
print('cons7b ok')
