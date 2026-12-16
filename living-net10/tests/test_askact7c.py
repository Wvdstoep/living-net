"""(7C) the ask-or-act battery runs on a small self and reports the four situations with chance"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
from livingnet.net5 import LivingNet5, Home
from livingnet.body_state import Body
from livingnet.ear import Ear
from school.run_life import world_words
from school.tests7b import ask_act_tests
V = len(world_words('baby7', True))
torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True, ears=Ear(d=32), ear_dim=32); net.body = Body()
R = ask_act_tests(net, False, 'gemini', trials=1, win=6, after=6)
print(R)
for k in ('aaRight', 'aaNearAct', 'aaFarAsk', 'aaDeadAsk', 'aaNooneAct', 'aaChance'): assert k in R and 0 <= R[k] <= 1, k
print('askact7c ok')
