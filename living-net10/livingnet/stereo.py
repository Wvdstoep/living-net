"""
stereo.py — depth from the network's OWN two eyes (owner 2026-12-11: no AR as the source of depth, a baby has none; a
Gemini 2 gives two eyes, other devices other eyes).

In: the left and right eye's raw images (grey, any size; the Gemini 2's two IR eyes, or two webcams). Out: a nearness map
(disparity: how far a spot moves between the two eyes; near things move a lot, far things hardly) and an 8 x 8 grid of it for
the core. NOTHING tells it the depth: it learns because what it believes the depth is must let it REBUILD the left eye's image
from the right eye's (shift each spot by its disparity). A wrong depth rebuilds a wrong picture. This is how two eyes teach
themselves, without labels. Scale in metres is not given: it is nearness; the body (steps) can later give it metres.
With one eye (the phone) there is no stereo: the core then learns depth from the look itself at night (net5 'depth teacher').
"""
import torch, torch.nn as nn, torch.nn.functional as F


class StereoDepth(nn.Module):
    """two eyes -> nearness. Comparing the two eyes at each shift is born wiring (disparity-tuned cells in every person's
    visual cortex); what is LEARNED is how to turn those raw comparisons + the image into one clean depth (textureless walls,
    edges, spots only one eye sees)."""
    def __init__(self, max_disp=32, w=48, step=2):
        super().__init__(); self.step = step; self.K = max_disp // step; self.max_disp = max_disp      # K candidate shifts, step px apart
        self.agg = nn.Sequential(nn.Conv2d(self.K + 1, w, 3, 1, 1), nn.GELU(), nn.Conv2d(w, w, 3, 1, 2, dilation=2), nn.GELU(),
                                 nn.Conv2d(w, w, 3, 1, 4, dilation=4), nn.GELU(), nn.Conv2d(w, self.K, 3, 1, 1))
        nn.init.zeros_(self.agg[-1].weight); nn.init.zeros_(self.agg[-1].bias)           # learning starts as 'no correction'
        self.register_buffer('beta', torch.tensor(30.0))                                 # how sharply the best match wins: born, not unlearned

    def shifts(self, x): return (torch.arange(self.K, dtype=x.dtype) * self.step).view(1, -1, 1, 1)

    def match(self, left, right):
        """the born part: how badly the right eye's image fits the left one at each shift (B, K, H, W)"""
        with torch.no_grad():
            return torch.cat([F.avg_pool2d((warp(right, torch.full_like(left, float(k))) - left).abs(), 5, 1, 2) for k in self.shifts(left).flatten().tolist()], 1)

    def forward(self, left, right, probs=False, err=None):
        """left, right: (B, 1, H, W) in 0..1 -> disparity in pixels (B, 1, H, W), >= 0"""
        err = self.match(left, right) if err is None else err
        lg = -self.beta * err + self.agg(torch.cat([-err * 10, left - 0.5], 1)); p = lg.softmax(1)   # born guess + learned correction
        disp = (p * self.shifts(left)).sum(1, keepdim=True)                                              # the expected shift under its bet
        return (disp, p) if probs else disp

    @torch.no_grad()
    def nearness_grid(self, left, right, g=8):
        """(B, g*g) nearness for the core: disparity as a share of the largest it can see"""
        return F.adaptive_avg_pool2d(self(left, right), g).flatten(1) / self.max_disp


def warp(right, disp):
    """the left eye's image as rebuilt from the right eye's: each left pixel x is found at x - disp in the right image"""
    B, _, H, W = right.shape; ys, xs = torch.meshgrid(torch.arange(H, dtype=right.dtype), torch.arange(W, dtype=right.dtype), indexing='ij')
    x = xs[None] - disp[:, 0]; grid = torch.stack([2 * x / (W - 1) - 1, (2 * ys / (H - 1) - 1).expand_as(x)], -1)
    return F.grid_sample(right, grid, align_corners=True, padding_mode='border')


def stereo_loss(model, left, right):
    """it bets on a shift per spot; each candidate shift rebuilds the left image from the right one, and the bet pays the
    rebuilding error of the shifts it bet on (so it learns which shift really matches, from the two images alone); then the
    exact expected shift must rebuild it too (finer than the 2 px steps), and depth is smooth except at edges"""
    err = model.match(left, right); disp, p = model(left, right, probs=True, err=err)
    bet = (p * err).sum(1).mean()
    rec = warp(right, disp); photo = (rec - left).abs().mean()
    dx = (disp[..., 1:] - disp[..., :-1]).abs(); ex = torch.exp(-20 * (left[..., 1:] - left[..., :-1]).abs())   # smooth, except at edges
    return bet + 0.5 * photo + 0.002 * (dx * ex).mean(), disp


def learn_step(model, opt, left, right):
    loss, _ = stereo_loss(model, left, right); opt.zero_grad(); loss.backward(); opt.step(); return float(loss)


def eyes_to_tensors(eyes, size=None):
    """a device's two eye images (uint8, colour or grey, any size) -> left, right (1, 1, H, W) grey 0..1"""
    import numpy as np
    out = []
    for e in eyes[:2]:
        x = torch.as_tensor(np.asarray(e)).float() / 255
        if x.dim() == 3: x = x.mean(-1)
        out.append(F.interpolate(x[None, None], size=size, mode='bilinear', align_corners=False, antialias=True) if size else x[None, None])
    return out


@torch.no_grad()
def depth_sense(model, moment, size=(48, 64)):
    """the 'depth' sense for net5.tick from a moment with two eyes (None with one eye: then depth is taught, not seen)"""
    if not moment.get('eyes') or len(moment['eyes']) < 2: return None
    L, R = eyes_to_tensors(moment['eyes'], size); return model.nearness_grid(L, R)[0].numpy()
