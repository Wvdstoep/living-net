"""
eye.py — the network's OWN eye (owner 2026-12-11: "the eyes should be included in the network", "raw input").

Raw pixels in (3 x 64 x 64: low acuity, as a baby's first months), an 8 x 8 grid of feature vectors out (the same shape the
born eye gave, so the gaze, the memory and the core work unchanged). It starts from NOTHING (random weights) and learns to
see without labels and without words, from its own images only:
    two views of the same moment (another crop, a flip, other light) must look alike to it, while different moments must
    stay different (VICReg: invariance + variance + covariance; no negatives, works with small batches).
It is part of the network and the self file; at night it trains on the images of its diary (see school/train_eye.py for the
ladder that measures it). Later: two eyes (depth), motion (what moves together is one thing), and the core's own losses
flowing back into it, so that words can shape what it sees.
"""
import math, numpy as np, torch, torch.nn as nn, torch.nn.functional as F

MEAN = torch.tensor([0.485, 0.456, 0.406])[:, None, None]; STD = torch.tensor([0.229, 0.224, 0.225])[:, None, None]


def _blk(i, o, s):
    return nn.Sequential(nn.Conv2d(i, o, 3, s, 1, bias=False), nn.GroupNorm(8, o), nn.GELU(), nn.Conv2d(o, o, 3, 1, 1, bias=False), nn.GroupNorm(8, o), nn.GELU())


class Eye(nn.Module):
    def __init__(self, d=256, w=32, size=64):
        super().__init__(); self.d, self.size = d, size
        self.net = nn.Sequential(_blk(3, w, 2), _blk(w, 2 * w, 2), _blk(2 * w, d, 2))           # 64 -> 32 -> 16 -> 8
        self.proj = nn.Sequential(nn.Linear(d, 512), nn.BatchNorm1d(512), nn.GELU(), nn.Linear(512, 512))   # only for learning
    def forward(self, x):
        """x: (B, 3, S, S) normalised pixels, any S >= 32 -> (B, 64, d) grid tokens. The same weights see at every sharpness:
        a sharper image gives a finer map that is pooled to the same 8 x 8 grid, so the gaze, memory and core never change."""
        h = self.net(x)
        if h.shape[-1] != 8: h = F.adaptive_avg_pool2d(h, 8)
        return h.flatten(2).transpose(1, 2)
    def sharpen(self, size):
        """acuity grows (looks.Acuity decides when): only the input size changes, every weight is kept"""
        self.size = int(size)
    @torch.no_grad()
    def see(self, img_u8):
        """img_u8: (B, H, W, 3) uint8 -> grid tokens (B, 64, d)"""
        self.eval(); x = to_input(img_u8, self.size); g = self(x); self.train(); return g


def to_input(img_u8, size):
    x = torch.as_tensor(img_u8).permute(0, 3, 1, 2).float() / 255
    if x.shape[-1] != size: x = F.interpolate(x, size=(size, size), mode='bilinear', align_corners=False, antialias=True)
    return (x - MEAN) / STD


def views(img_u8, size, g):
    """one random view per image: a crop (30-100 % of the area), maybe mirrored, other light and colour, sometimes grey"""
    xs = [torch.as_tensor(np.asarray(i)).permute(2, 0, 1)[None].float() / 255 for i in img_u8]; B = len(xs); out = []   # images may differ in size
    for b in range(B):
        x = xs[b]; _, _, H, W = x.shape
        area = float(torch.empty(1).uniform_(0.3, 1.0, generator=g)) * H * W; ar = math.exp(float(torch.empty(1).uniform_(math.log(3 / 4), math.log(4 / 3), generator=g)))
        h = int(min(H, round(math.sqrt(area / ar)))); w = int(min(W, round(math.sqrt(area * ar))))
        i = int(torch.randint(0, H - h + 1, (1,), generator=g)); j = int(torch.randint(0, W - w + 1, (1,), generator=g))
        c = F.interpolate(x[:, :, i:i + h, j:j + w], size=(size, size), mode='bilinear', align_corners=False, antialias=True)[0]
        if torch.rand(1, generator=g) < 0.5: c = c.flip(2)
        if torch.rand(1, generator=g) < 0.8:                                                    # light and colour
            r = lambda: 1 + float(torch.empty(1).uniform_(-0.4, 0.4, generator=g))
            c = c * r(); m = c.mean(); c = (c - m) * r() + m; gr = c.mean(0, keepdim=True); c = (c - gr) * r() + gr
        if torch.rand(1, generator=g) < 0.2: c = c.mean(0, keepdim=True).expand(3, -1, -1)
        out.append(c.clamp(0, 1))
    return (torch.stack(out) - MEAN) / STD


def vicreg(z1, z2):
    inv = F.mse_loss(z1, z2)
    def var(z): return F.relu(1 - torch.sqrt(z.var(0) + 1e-4)).mean()
    def cov(z):
        z = z - z.mean(0); c = (z.T @ z) / (len(z) - 1); off = c - torch.diag(torch.diag(c)); return (off ** 2).sum() / z.shape[1]
    return 25 * inv + 25 * (var(z1) + var(z2)) + (cov(z1) + cov(z2)), float(inv)


def learn_step(eye, opt, img_u8, g):
    """one step of learning to see from a batch of its own images (no labels, no words)"""
    a, b = views(img_u8, eye.size, g), views(img_u8, eye.size, g)
    z1 = eye.proj(eye(a).mean(1)); z2 = eye.proj(eye(b).mean(1))
    loss, inv = vicreg(z1, z2); opt.zero_grad(); loss.backward(); opt.step(); return float(loss), inv
