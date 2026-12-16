"""
looks.py — seeing as a person does, not as a camera (owner 2026-12-11: "not 30 frames a second but the way a person does";
"low sharpness first, sharper later, automatic the more it learns").

LookSampler: from a stream of frames (any rate) it takes a LOOK only when a person would: at most about 3 a second (a person
makes about 3 fixations a second), and only when something changed or after a while of nothing (it then looks somewhere else
that stands out, never twice at the same spot in a row: inhibition of return). Each look is FOVEATED: a sharp crop around
where it fixes (the fovea) plus the whole view small and blurry (the periphery).

Acuity: the eye starts blurry (32 x 32) and goes one step sharper each time its learning stops improving at the current
sharpness (a plateau), up to 128 x 128. Nothing is scheduled by the calendar: the eye's own progress decides.
"""
import math, numpy as np


class Acuity:
    LEVELS = (32, 48, 64, 96, 128)
    def __init__(self, level=0, window=300, min_steps=600, gain=0.01, top=None):
        self.level, self.window, self.min_steps, self.gain = level, window, min_steps, gain; self.hist = []; self.steps = 0; self.changes = []
        self.top = len(self.LEVELS) - 1 if top is None else max(i for i, v in enumerate(self.LEVELS) if v <= top)   # never sharper than its camera's pixels
    @property
    def size(self): return self.LEVELS[self.level]
    def step(self, loss):
        """tell it one learning step's loss; returns True when it has just become sharper"""
        self.hist.append(float(loss)); self.steps += 1
        if self.level >= self.top or self.steps < self.min_steps or len(self.hist) < 2 * self.window: return False
        old, new = np.mean(self.hist[-2 * self.window:-self.window]), np.mean(self.hist[-self.window:])
        if (old - new) / max(1e-9, abs(old)) < self.gain:                       # learning at this sharpness has stopped improving
            self.level += 1; self.changes.append({'step': self.steps, 'size': self.size}); self.hist = []; self.steps = 0; return True
        return False
    def state(self): return {'level': self.level, 'size': self.size, 'changes': self.changes}


def _grey(img, n=32):
    """a tiny grey copy (n x n) of an (H, W, 3) uint8 image"""
    H, W = img.shape[:2]; ys = (np.arange(n) * H // n); xs = (np.arange(n) * W // n)
    return img[ys][:, xs].astype(np.float32).mean(2) / 255


def _resize(img, size):
    H, W = img.shape[:2]; ys = np.minimum(H - 1, (np.arange(size) + 0.5) * H / size).astype(int); xs = np.minimum(W - 1, (np.arange(size) + 0.5) * W / size).astype(int)
    return img[ys][:, xs]


class LookSampler:
    def __init__(self, max_per_s=3.0, idle_s=1.0, change=0.01, fovea=0.4, fovea_px=128, periphery_px=64):
        self.min_gap, self.idle_s, self.change, self.fovea, self.fovea_px, self.periphery_px = 1.0 / max_per_s, idle_s, change, fovea, fovea_px, periphery_px
        self.last_t, self.last_g, self.last_fix = -1e9, None, None
    def offer(self, t, img):
        """a frame at time t (seconds). Returns a look {t, fix (x, y in 0..1), why, fovea (px x px x 3), periphery} or None"""
        if t - self.last_t < self.min_gap: return None
        g = _grey(img); why = None
        if self.last_g is None: why = 'first'
        else:
            d = np.abs(g - self.last_g)
            if (d > 0.08).mean() > self.change: why = 'change'           # more than 1 % of the view changed clearly
            elif t - self.last_t >= self.idle_s: why = 'look around'
        if why is None: return None
        # where to fix: where it changed most; otherwise what stands out most (a region unlike its surroundings), not the last spot
        if why == 'change': sal = np.abs(g - self.last_g)
        else:
            m = g.mean(); sal = np.abs(g - m) + np.abs(g - np.roll(g, 3, 0)) + np.abs(g - np.roll(g, 3, 1))
        sal = sal.copy()
        if self.last_fix is not None:
            fy, fx = int(self.last_fix[1] * 32), int(self.last_fix[0] * 32); sal[max(0, fy - 5):fy + 6, max(0, fx - 5):fx + 6] *= 0.1   # inhibition of return
        k = int(np.argmax(sal)); fy, fx = (k // 32 + 0.5) / 32, (k % 32 + 0.5) / 32
        H, W = img.shape[:2]; s = int(min(H, W) * self.fovea); cy = int(min(max(fy * H, s / 2), H - s / 2)); cx = int(min(max(fx * W, s / 2), W - s / 2))
        fov = _resize(img[cy - s // 2: cy - s // 2 + s, cx - s // 2: cx - s // 2 + s], self.fovea_px); per = _resize(img, self.periphery_px)
        self.last_t, self.last_g, self.last_fix = t, g, (fx, fy)
        return {'t': t, 'fix': (round(fx, 3), round(fy, 3)), 'why': why, 'fovea': fov, 'periphery': per}
