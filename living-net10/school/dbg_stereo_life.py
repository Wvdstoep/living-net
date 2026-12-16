import sys, numpy as np, torch
sys.path.insert(0, '.')
from school.homelife import HomeLife
from livingnet.stereo import StereoDepth, eyes_to_tensors
from livingnet.net5 import pool_depth
for w, md, st in ((64, 32, 2), (192, 24, 1)):
    L = HomeLife(3, 'gemini', ir_width=w); m = StereoDepth(max_disp=md, step=st); S, T = [], []
    for i, mo in enumerate(L.live_day()):
        if i % 4: continue
        a, b = eyes_to_tensors(mo['ir']); S.append(m.nearness_grid(a, b)[0].numpy()); T.append(1 / np.maximum(pool_depth(mo['teacher']['depth']).ravel(), 0.1))
        if len(S) >= 40: break
    S, T = np.concatenate(S), np.concatenate(T); ok = np.isfinite(T); print('ir width', w, 'born nearness vs 1/true depth corr', round(float(np.corrcoef(S[ok], T[ok])[0, 1]), 3))
