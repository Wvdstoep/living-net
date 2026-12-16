"""stereoworld.py — toy scenes seen by two eyes: textured things at known depths (the truth is only used to grade, never to learn)"""
import numpy as np, torch

def _tex(rng, h, w):
    c = rng.random((max(2, h // 4) + 1, max(2, w // 4) + 1)); c = np.kron(c, np.ones((4, 4)))[:h, :w]
    return np.clip(0.6 * c + 0.4 * rng.random((h, w)), 0, 1)

def scene(rng, H=48, W=64):
    """-> left, right (H, W) grey 0..1 and the true disparity of the left image in pixels"""
    pad = 40; T = _tex(rng, H, W + pad); d0 = int(rng.integers(0, 3))
    L = T[:, pad // 2: pad // 2 + W].copy(); R = T[:, pad // 2 + d0: pad // 2 + d0 + W].copy(); D = np.full((H, W), float(d0))
    for d in sorted(rng.integers(4, 29, int(rng.integers(2, 5)))):
        h, w = int(rng.integers(10, H // 1.5)), int(rng.integers(10, W // 2)); y, x = int(rng.integers(0, H - h)), int(rng.integers(0, W - w))
        o = _tex(rng, h, w); L[y:y + h, x:x + w] = o; D[y:y + h, x:x + w] = d
        a, b = x - d, x + w - d; s = max(0, -a); R[y:y + h, max(0, a):max(0, b)] = o[:, s:s + max(0, b) - max(0, a)]
    return L, R, D

def batch(rng, n, H=48, W=64):
    s = [scene(rng, H, W) for _ in range(n)]; f = lambda i: torch.tensor(np.stack([x[i] for x in s]), dtype=torch.float32)[:, None]
    return f(0), f(1), f(2)
