"""test_firstreply7b.py (7B): the first-reply battery item runs on a small self and gives its keys.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_firstreply7b.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
from livingnet.net5 import LivingNet5, Home
from livingnet.body_state import Body
from school.run_life import world_words
from school.tests7b import first_reply_tests

V = len(world_words('baby7', True)); torch.manual_seed(0)
net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
net.out_say.bias.data.fill_(3.0)                                                 # a chatty small self: it answers, so the scores are defined
R = first_reply_tests(net, False, 'gemini', trials=1, words=['on', 'play'], wait=4); print(R)
for k in ('firstReplyRate', 'firstReplyStrict', 'firstReplyUnseen', 'firstReplyHead', 'firstReplyConf', 'firstReplyChance'): assert k in R, k
assert R['firstReplyChance'] == 0.5 and 0 <= R['firstReplyStrict'] <= 1 and R['firstReplyRate'] == 1.0, R
assert set(R['firstReplyConf']) == {'on', 'play'} and all(sum(v.values()) == 1 for v in R['firstReplyConf'].values()), R['firstReplyConf']
print('firstreply7b ok')
