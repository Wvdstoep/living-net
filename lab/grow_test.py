"""grow_test.py: grow a copy of life 4 and check that at the moment of growth it acts, speaks and fills in words exactly as before"""
import sys, os, time, numpy as np, torch; sys.path.insert(0, '.')
sys.argv = sys.argv[:1] + sys.argv[1:]
from lab_grow import grow
from school.run_life import feed, life_class
src, dst = sys.argv[1], sys.argv[2]
t = time.time(); n0, n1 = grow(src, dst); print('grow took %.0f s' % (time.time() - t), flush=True)
home = life_class('baby')(5, 'gemini', real='train', ir_width=64, talk=True, family=True)
from school.talk import own_vec
diff = {'words': 0.0, 'act': 0.0, 'say': 0.0, 'voice': 0.0}; n = 0
for m in home.live_day():
    outs = []
    for net in (n0, n1):
        with torch.no_grad():
            feed(net, m, True, own=own_vec((0.0, 0.0, False), False))
            w = net.out_words(net.h_last[None])[0, :n0.V]; a = net.act(); p = net.say_p(); torch.manual_seed(0); v = net.mouth.waveform(net.h_last)
        outs.append((w, torch.tensor([float(a['move'][0]), float(a['move'][2]), float(a['press'])]), p, torch.as_tensor(np.asarray(v, np.float32))))
    for k, (x, y) in zip(diff, zip(outs[0], outs[1])): diff[k] = max(diff[k], float((torch.as_tensor(x) - torch.as_tensor(y)).abs().max()))
    n += 1
    if n >= 40: break
print('moments compared', n, '| largest difference old vs grown:', {k: f'{v:.2e}' for k, v in diff.items()}, flush=True)
print('family sentences heard', home.family_stats, flush=True)
