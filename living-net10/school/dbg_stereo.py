import sys, os, numpy as np, torch
sys.path.insert(0, '.')
from livingnet.stereo import StereoDepth, warp, stereo_loss
from school import stereoworld as sw
L, R, D = sw.batch(np.random.default_rng(1), 8)
def photo(disp): rec = warp(R, disp); return float((rec - L)[..., 32:].abs().mean())
print('true', photo(D), 'zero', photo(torch.zeros_like(D)), 'const14', photo(torch.full_like(D, 14.)))
m = StereoDepth(); m.load_state_dict(torch.load('school/stereo-toy.pt')) if os.path.exists('school/stereo-toy.pt') else None
with torch.no_grad(): P = m(L, R)
print('pred mean', float(P.mean()), 'std', float(P.std()), 'min', float(P.min()), 'max', float(P.max()))
