"""run the four locked tests of life 7A on the smoke self (a 2-day baby-home self), 2 trials each: python3 lab/check_tests7.py"""
import os, sys, json, time, torch
sys.path.insert(0, '/app/workspace/living-net7'); os.chdir('/app/workspace/living-net7')
from livingnet.net5 import LivingNet5
from school.run_life import world_words, disposable
from school.tests7 import tests7
t0 = time.time()
net = LivingNet5.load_self('/app/local/runs/life7a-smoke/self.pt', steps=1, batch=4, seed=1, lr=6e-4, V=len(world_words('baby', True)), mouth=2, think=True)
print('loaded', round(time.time() - t0), 's; V', net.V, 'age', net.age_days, flush=True)
with disposable(net): R = tests7(net, True, 'gemini', trials=2)
print(json.dumps(R, indent=0)); print('took %.1f min' % ((time.time() - t0) / 60))
""""""
