import sys, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, '.')
from livingnet.stereo import StereoDepth, warp
from school import stereoworld as sw
L, R, D = sw.batch(np.random.default_rng(1), 8); m = StereoDepth()
ks = m.shifts(L).flatten().tolist()
err = torch.cat([F.avg_pool2d((warp(R, torch.full_like(D, float(k))) - L).abs(), 5, 1, 2) for k in ks], 1)
best = torch.tensor(ks)[err.argmin(1)][:, None]
sel = (slice(None), slice(None), slice(None), slice(32, None))
print('pseudo-label err px', float((best - D)[sel].abs().mean()), 'corr', float(np.corrcoef(best[sel].flatten(), D[sel].flatten())[0, 1]))
with torch.no_grad(): d, p = m(L, R, probs=True)
print('p max mean', float(p.max(1).values.mean()), 'disp std', float(d.std()))
