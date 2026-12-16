"""the kept life 7A self (day 52) in the 7B code: loads with the hold columns, then the hold battery (how well does 7A hold a word today?).
ulimit -v 6000000; run from living-net7b with PYTHONPATH=../living-net-eval/pylib"""
import sys, os, json, time, resource
sys.path.insert(0, '/app/workspace/living-net7b')
import torch
from livingnet.net5 import LivingNet5, HOLD_DIM
KEEP = '/app/local/checks/life7a-keep/day52'
t = time.time(); net = LivingNet5.load_self(os.path.join(KEEP, 'self.pt')); net.eval()
print('loaded', round(time.time() - t, 1), 's; core in', net.core.weight_ih.shape[1], 'hold cols zero:', float(net.core.weight_ih[:, -(HOLD_DIM + 1):].abs().sum()) == 0.0, flush=True)
from school.tests7b import hold_word_tests
with torch.no_grad(): R = hold_word_tests(net, True, 'gemini', trials=4)
print(json.dumps(R)); print('maxrss MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, 'HOLD-PROBE-OK')
