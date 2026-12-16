"""(7C) the transfer items run on a small self: layout seen / new / random and the new thing named once"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
from livingnet.net5 import LivingNet5, Home
from livingnet.body_state import Body
from livingnet.ear import Ear
from school.run_life import world_words
from school.tests7b import layout_tests, new_thing_tests
V = len(world_words('baby7', True))
torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True, ears=Ear(d=32), ear_dim=32); net.body = Body()
R = layout_tests(net, False, 'gemini', trials=1, n=8); print(R)
assert {'layoutSeenWin', 'layoutNewWin', 'layoutRandomWin'} <= set(R)
R2 = new_thing_tests(net, False, 'gemini', trials=1); print(R2)
assert {'newThingNamed', 'newThingChance'} <= set(R2)
print('transfer7c ok')
