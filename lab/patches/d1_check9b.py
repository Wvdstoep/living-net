import sys, time, json, resource
sys.path.insert(0, '/app/workspace/living-net10')
import torch; torch.set_num_threads(1)
from school import run_life as RL
from livingnet.net5 import LivingNet5, MEMO_DIM
T0 = time.time()
net = LivingNet5.load_self('/app/local/runs/life9b/self.pt', steps=12, batch=16, seed=0, lr=6e-4, V=len(RL.world_words('baby9', True)), mouth=2, think=True)
print(f'loaded 9B self in {time.time()-T0:.0f} s; core in {net.core.weight_ih.shape[1]}; memb cols zero: {float(net.core.weight_ih[:, -(MEMO_DIM + 1):].abs().sum()) == 0.0}; memo cells {int((net.memo_n > 0).sum())} of {len(net.memo_n)}; d_memo {net.d_memo}', flush=True)
d = net.diary; N = len(d['day']); last = d['day'][N - 1]
print('diary memo key:', len(d.get('memo', [])), 'of', N, flush=True)
t = time.time(); rep = net.memo_report(last); print('memo_report on 9B (no memo lived yet):', json.dumps(rep), f'{time.time()-t:.0f} s', flush=True)
# a few lived moments with the memory: read None at first, then a row
from livingnet.net5 import BODY
b = [0.0] * BODY; b[11] = 1.0; b[12] = 1.0; b[13] = 1.0; b[14] = 1.0; b[15] = 0.5
for k in range(4): net.tick(None, None, (1.0, 1.0), 12.0, body=b, own=[0.0] * 8)
print('after 4 touches at one cell: memo rows', int((net.memo_n > 0).sum()), 'read', (d['memo'][-1] or [None])[:6], flush=True)
n0 = N
for key in d: 
    try: del d[key][n0:]
    except Exception: pass
print('read-only: diary cut back to', len(d['day']), '(nothing saved)', flush=True)
print('maxrss MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, flush=True)
