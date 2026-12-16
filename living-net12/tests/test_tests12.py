"""life 12 W5: the organ battery part runs on a fresh self (1 trial, 6 moments) and writes its rows. Run from living-net12."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
T0 = time.time()
from school.run_life import world_words
from school.tests9 import _fresh
from livingnet.language12 import organ_on
from school.tests12 import organ_tests
WORDS = world_words('baby9', True); WID = {w: i for i, w in enumerate(WORDS)}
net = _fresh(type('N', (), {'V': len(WORDS), 'yes_word': None, 'no_word': None})(), 'baby9'); net.diary = {k: [] for k in net.diary}; net.mem._new = []
assert net.V == 117, net.V
R0 = organ_tests(net, None, 'gemini', trials=1, n=3); assert R0.get('organ') is False, R0   # no organ: the part says so
organ_on(net, WID)
R = organ_tests(net, None, 'gemini', trials=1, n=6)
print({k: v for k, v in R.items() if not k.startswith('organHeld') or k in ('organHeldHit', 'organHeldOther', 'organHeldContrast')})
for k in ('organHeldHit', 'organHeldOther', 'organHeldContrast', 'organSaidHit', 'organWhereHit', 'organWhereOther', 'organWhereContrast', 'organRate', 'organMin', 'organWords'):
    assert k in R, (k, sorted(R))
assert 0 <= R['organHeldHit'] <= 1 and 0 <= R['organRate'] <= 1 and len(R['organWords']) >= 3
print(f'TESTS12 OK ({time.time() - T0:.0f}s)')
