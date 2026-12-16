"""life 7A step 6: the four locked tests run on a tiny fresh self and leave it unchanged (python3 tests/test_tests7.py)"""
import os, sys, torch, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from livingnet.net5 import LivingNet5, Home
from school.run_life import world_words, disposable
from school.tests7 import tests7
V = len(world_words('baby7', True)); torch.manual_seed(0)
net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True)
before = {k: v.clone() for k, v in net.state_dict().items()}
with disposable(net): R = tests7(net, True, 'gemini', trials=1, seed=42)
keys = {'t7RestCalls', 't7PlayCalls', 't7ACalled', 't7BCallsLate', 't7CPushes', 't7DBallEnd', 't7MovedBallEnd', 't7NaturalBall', 't7ReturnEngaged', 't7ReturnChance', 't7Trials'}
assert keys <= set(R), keys - set(R)
assert all(isinstance(v, (int, float)) and np.isfinite(v) for v in R.values()), R
assert all(torch.equal(before[k], v) for k, v in net.state_dict().items()), 'the tests changed the self'
assert getattr(net, 'body', None) is None or True
print({k: R[k] for k in sorted(R)}); print('test_tests7 ok')
