import sys, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, '.')
from livingnet.stereo import StereoDepth, warp, stereo_loss
from school import stereoworld as sw
torch.manual_seed(0); L, R, D = sw.batch(np.random.default_rng(1), 16); m = StereoDepth(); opt = torch.optim.Adam(m.parameters(), 1e-3)
err = m.match(L, R); print('err range', float(err.min()), float(err.max()), 'mean', float(err.mean()))
am = err.argmin(1); print('argmin hist', torch.bincount(am.flatten(), minlength=16).tolist())
for i in range(60):
    loss, disp = stereo_loss(m, L, R); opt.zero_grad(); loss.backward(); opt.step()
    if i % 15 == 0:
        with torch.no_grad(): d, p = m(L, R, probs=True)
        print(i, round(float(loss), 4), 'disp mean', round(float(d.mean()), 2), 'std', round(float(d.std()), 2), 'pmax', round(float(p.max(1).values.mean()), 3), 'corr', round(float(np.corrcoef(d[..., 32:].flatten(), D[..., 32:].flatten())[0, 1]), 3))
