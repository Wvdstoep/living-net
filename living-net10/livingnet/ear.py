"""
ear.py — the network's OWN ears on raw sound (owner 2026-12-11: "sound should be raw input", "processed and trained by the
network itself"; "sound strength is how a human knows something is far away or close by").

In: the raw waveform, 16 kHz, one ear (mono) or two (left, right). Nothing is given: no mel scale, no speech recogniser, no
pretrained model. Out: one vector per moment for the core = WHAT it hears (learned) + WHERE/HOW FAR (the cues an inner ear and
brainstem compute in every person from birth):
    level   how loud, in dB of the raw signal (falls about 6 dB each time the distance doubles)
    ild     left minus right level (a sound on the left is louder in the left ear)
    itd     which ear heard it first (cross-correlation lag, at most ~0.7 ms between two ears)
WHAT it hears is learned:
    a learned filterbank (Conv1d on the raw samples, 25 ms windows every 10 ms, random at birth: it finds its own frequencies)
    -> log compression (as the cochlea) -> two conv layers over time (50 Hz, 25 Hz) -> attention pooling -> d numbers.
    The input is scaled to the same loudness first, so WHAT does not change with distance; HOW FAR is in the level cue.
Learning to hear without labels (learn_step): two pieces of the same moment (another stretch, other gain, another sound mixed
under it as background) must sound alike to it, different moments different (VICReg, as the eye). In the network the core's
own night losses also flow into the ear (hearing the kettle must help fill in the look of the kettle and its word).
"""
import math, numpy as np, torch, torch.nn as nn, torch.nn.functional as F

SR = 16000


def _wave(x):
    """int16 / float numpy or tensor, (T,) or (C, T) -> float tensor (C, T) in -1..1"""
    x = torch.as_tensor(np.asarray(x) if not torch.is_tensor(x) else x)
    x = x.float() / 32768 if x.dtype in (torch.int16, torch.int32) else x.float()
    return x[None] if x.dim() == 1 else x


def cues(w):
    """w: (C, T) float -> [level dB/20, ild dB/20, itd ms] (what an inner ear and brainstem give, not learned)"""
    rms = w.pow(2).mean(1).clamp(min=1e-10).sqrt(); db = 20 * torch.log10(rms)
    level = float(db.max()) / 20 + 3                                     # ~0 for very quiet (-60 dB), ~3 at full scale
    if w.shape[0] < 2: return torch.tensor([level, 0.0, 0.0])
    ild = float(db[0] - db[1]) / 20
    L, R = w[0], w[1]; m = 12                                            # lags up to 12 samples = 0.75 ms
    xs = torch.stack([(L[m:-m] * R[m + k: len(R) - m + k]).sum() for k in range(-m, m + 1)])
    itd = float(int(xs.argmax()) - m) / 16                                # > 0: the left ear heard it first
    return torch.tensor([level, ild, itd])


class Ear(nn.Module):
    def __init__(self, d=64, w=64, win=401, hop=160, ch=128):
        super().__init__(); self.d, self.d_out, self.hop, self.w, self.ch = d, d + 3, hop, w, ch
        self.fb = nn.Conv1d(1, w, win, hop, win // 2, bias=False)       # its own filterbank, random at birth
        self.net = nn.Sequential(nn.Conv1d(w, ch, 5, 2, 2), nn.GroupNorm(8, ch), nn.GELU(), nn.Conv1d(ch, ch, 5, 2, 2), nn.GroupNorm(8, ch), nn.GELU())
        self.att = nn.Conv1d(ch, 1, 1); self.out = nn.Linear(ch, d)
        self.proj = nn.Sequential(nn.Linear(d, 256), nn.BatchNorm1d(256), nn.GELU(), nn.Linear(256, 256))   # only for learning

    def content(self, waves):
        """waves: list of (C, T) float tensors -> (B, d) what is heard (the ears' channels averaged), any lengths"""
        flat = [(i, (c / c.pow(2).mean().clamp(min=1e-8).sqrt() * 0.1)) for i, w in enumerate(waves) for c in w]   # same loudness in
        T = max(len(c) for _, c in flat); x = torch.zeros(len(flat), 1, T); mask = torch.zeros(len(flat), T)
        for j, (_, c) in enumerate(flat): x[j, 0, :len(c)] = c; mask[j, :len(c)] = 1
        h = self.net(torch.log1p(self.fb(x).abs() * 10))                   # cochlea-like compression, then time layers
        fm = F.interpolate(mask[:, None], size=h.shape[-1], mode='nearest')
        a = self.att(h).masked_fill(fm < 0.5, -1e9).softmax(-1); v = self.out((h * a).sum(-1))
        idx = torch.tensor([i for i, _ in flat]); out = torch.zeros(len(waves), self.d).index_add(0, idx, v)
        return out / torch.bincount(idx, minlength=len(waves)).clamp(min=1)[:, None].float()

    def forward(self, sounds):
        """sounds: list of raw clips (int16 / float, (T,) or (C, T)) -> (B, d + 3): what it hears + level, ild, itd"""
        waves = [_wave(s) for s in sounds]
        return torch.cat([self.content(waves), torch.stack([cues(w) for w in waves])], 1)


def views(sounds, g, sec=0.8):
    """one random view per clip: another stretch of it, another loudness, and another clip of the batch mixed under it"""
    ws = [_wave(s).mean(0) for s in sounds]; n = int(sec * SR); out = []
    for i, w in enumerate(ws):
        if len(w) > n: j = int(torch.randint(0, len(w) - n + 1, (1,), generator=g)); w = w[j:j + n]
        o = ws[int(torch.randint(0, len(ws), (1,), generator=g))]
        if len(o) > len(w): j = int(torch.randint(0, len(o) - len(w) + 1, (1,), generator=g)); o = o[j:j + len(w)]
        o = F.pad(o, (0, len(w) - len(o)))
        snr = float(torch.empty(1).uniform_(5, 20, generator=g)); rw, ro = w.pow(2).mean().sqrt() + 1e-6, o.pow(2).mean().sqrt() + 1e-6
        x = w + o * rw / ro * 10 ** (-snr / 20)
        out.append((x * 10 ** (float(torch.empty(1).uniform_(-20, 0, generator=g)) / 20))[None])
    return out


def vicreg(z1, z2):
    inv = F.mse_loss(z1, z2)
    def var(z): return F.relu(1 - torch.sqrt(z.var(0) + 1e-4)).mean()
    def cov(z):
        z = z - z.mean(0); c = (z.T @ z) / (len(z) - 1); off = c - torch.diag(torch.diag(c)); return (off ** 2).sum() / z.shape[1]
    return 25 * inv + 25 * (var(z1) + var(z2)) + (cov(z1) + cov(z2))


def ear_loss(ear, sounds, g):
    a, b = views(sounds, g), views(sounds, g)
    return vicreg(ear.proj(ear.content(a)), ear.proj(ear.content(b)))


def learn_step(ear, opt, sounds, g):
    """one step of learning to hear from a batch of its own sounds (no labels, no words)"""
    loss = ear_loss(ear, sounds, g); opt.zero_grad(); loss.backward(); opt.step(); return float(loss)


class WideEar(nn.Module):
    """(2026-12-12) its ears grown: the ear it had (a) and a new, bigger one beside it (b), like more hearing cortex.
    What it hears is a's vector (d + 3: content, level, ild, itd) followed by b's content (b.d). Nothing of a changes."""
    def __init__(self, a, b):
        super().__init__(); self.a, self.b = a, b; self.d = a.d; self.d_out = a.d_out + b.d; self.parts = (a, b)
    def config(self): return {'d': self.a.d, 'wide': {'d': self.b.d, 'w': self.b.w, 'ch': self.b.ch}}
    def forward(self, sounds):
        waves = [_wave(s) for s in sounds]
        return torch.cat([self.a.content(waves), torch.stack([cues(w) for w in waves]), self.b.content(waves)], 1)
