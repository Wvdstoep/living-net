"""
mouth.py — the network's own sound output. Nothing is picked from a library and no voice is borrowed: the core state goes
through a learned layer to a sound picture (how loud each pitch is, moment by moment), and that picture is turned into a
waveform. It learns at night the way a baby's babbling becomes speech: by trying to make, from its own state, the sound it
heard at that moment (also when its ears were hidden, so it has to imagine it). What comes out is the network's own sound.

sound picture: 0.5 s, 8 kHz, 48 pitch bands x 32 time steps of log loudness; waveform back by phase reconstruction
(Griffin-Lim: the network gives how loud each pitch is, the phase is found by fitting, nothing is looked up).
"""
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F

SR, NFFT, HOP, FB, FT = 8000, 256, 125, 48, 32
_WIN = torch.hann_window(NFFT)

def picture(sound):
    """what was heard (2, n) int16 at 16 kHz (or (n,)) -> its sound picture (FB, FT): log loudness per pitch band and time"""
    x = torch.as_tensor(np.asarray(sound, np.float32)) / 32768
    if x.dim() == 2: x = x.mean(0)
    x = x[: x.shape[0] // 2 * 2].view(-1, 2).mean(1)                                  # 16 kHz -> 8 kHz
    return _pic(x)

def picture_wave(x):
    """a sound already at 8 kHz, mono, -1..1 (what its mouth makes) -> its sound picture (FB, FT)"""
    return _pic(torch.as_tensor(np.asarray(x, np.float32)))

def _pic(x):
    S = torch.stft(x, NFFT, HOP, window=_WIN, return_complex=True).abs()            # (129, frames)
    return F.interpolate(torch.log1p(S * 20)[None, None], size=(FB, FT), mode='area')[0, 0]

class Mouth(nn.Module):
    def __init__(self, H=256):
        super().__init__(); self.net = nn.Sequential(nn.Linear(H, 512), nn.GELU(), nn.Linear(512, FB * FT))
    def forward(self, h): return F.softplus(self.net(h)).view(-1, FB, FT)                # its sound picture, from its own state

    def loss(self, h, pictures):
        return F.mse_loss(self(h), pictures)

    @torch.no_grad()
    def waveform(self, h, iters=100, n=4000):
        """its own sound for one state h (H,) -> 0.5 s of audio at 8 kHz (float, -1..1)"""
        P = self(h[None])[0]
        mag = torch.expm1(F.interpolate(P[None, None], size=(NFFT // 2 + 1, n // HOP + 1), mode='bilinear', align_corners=False)[0, 0]).clamp(min=0) / 20
        ph = torch.exp(2j * np.pi * torch.rand(mag.shape))
        for _ in range(iters):                                                            # find a phase that fits the loudness it made
            x = torch.istft(mag * ph, NFFT, HOP, window=_WIN, length=n)
            ph = torch.exp(1j * torch.angle(torch.stft(x, NFFT, HOP, window=_WIN, return_complex=True)))
        x = torch.istft(mag * ph, NFFT, HOP, window=_WIN, length=n)
        return x.clamp(-1, 1).numpy()


# ======================================================================================================================
# voice 2 (owner 2026-12-11: "a finer sound picture, and a learned decoder the network trains itself, as state of the art as
# possible"): the full-resolution sound picture (every one of the 129 pitch bins, 33 time steps, nothing blurred) and a learned
# decoder (Vocoder) that predicts how the waves line up (the phase) from the loudness picture, trained at night on what it heard
# (multi-resolution spectral loss, as in modern neural vocoders), then polished with a few phase corrections. The mouth also
# learns THROUGH the decoder: what comes out of it is heard again (its picture of the decoded sound) and must match the target,
# so the mouth learns to make sounds that can really be made (like a child adjusting its voice to what it hears itself say).
# ======================================================================================================================
F2, T2 = NFFT // 2 + 1, 4000 // HOP + 1                                                    # 129 pitch bins x 33 time steps

def picture2_wave(x):
    """8 kHz mono -1..1 (n=4000) -> full sound picture (129, 33): log1p(20 |S|)"""
    x = torch.as_tensor(np.asarray(x, np.float32)) if not torch.is_tensor(x) else x
    x = F.pad(x, (0, max(0, 4000 - x.shape[-1])))[..., :4000]
    return torch.log1p(torch.stft(x, NFFT, HOP, window=_WIN, return_complex=True).abs() * 20)

def to8k(sound):
    """(2, n) or (n,) int16 at 16 kHz -> 8 kHz mono float -1..1, 4000 samples"""
    x = torch.as_tensor(np.asarray(sound, np.float32)) / 32768
    if x.dim() == 2: x = x.mean(0)
    x = x[: x.shape[0] // 2 * 2].view(-1, 2).mean(1); return F.pad(x, (0, max(0, 4000 - len(x))))[:4000]

def picture2(sound): return picture2_wave(to8k(sound))

def mrstft(y, x, sizes=((128, 32), (256, 64), (512, 128))):
    """multi-resolution spectral distance between made (y) and real (x) waves (B, n): convergence + log loudness"""
    tot = 0
    for n, h in sizes:
        w = torch.hann_window(n); Y = torch.stft(y, n, h, window=w, return_complex=True).abs(); X = torch.stft(x, n, h, window=w, return_complex=True).abs()
        tot = tot + (Y - X).norm() / X.norm().clamp(min=1e-6) + (torch.log(Y + 1e-5) - torch.log(X + 1e-5)).abs().mean()
    return tot / len(sizes)

class Vocoder(nn.Module):
    """its learned decoder: from the loudness picture (B, 129, 33), how the waves line up (phase) -> waveform (B, 4000)"""
    def __init__(self, ch=48):
        super().__init__()
        self.net = nn.Sequential(nn.Conv2d(1, ch, 3, padding=1), nn.GELU(),
                                 nn.Conv2d(ch, ch, 3, padding=(1, 2), dilation=(1, 2)), nn.GELU(),
                                 nn.Conv2d(ch, ch, 3, padding=(2, 4), dilation=(2, 4)), nn.GELU(),
                                 nn.Conv2d(ch, ch, 3, padding=(1, 8), dilation=(1, 8)), nn.GELU(),
                                 nn.Conv2d(ch, 2, 3, padding=1))
    def forward(self, P):
        z = F.normalize(self.net(P[:, None]), dim=1, eps=1e-6); mag = torch.expm1(P).clamp(min=0) / 20
        return torch.istft(torch.complex(mag * z[:, 0], mag * z[:, 1]), NFFT, HOP, window=_WIN, length=4000)
    @torch.no_grad()
    def wave(self, P, polish=8):
        """decode, then a few phase corrections keeping the loudness picture (P: (129, 33) or (B, 129, 33))"""
        one = P.dim() == 2; P = P[None] if one else P; x = self(P); mag = torch.expm1(P).clamp(min=0) / 20
        for _ in range(polish):
            ph = torch.exp(1j * torch.angle(torch.stft(x, NFFT, HOP, window=_WIN, return_complex=True))); x = torch.istft(mag * ph, NFFT, HOP, window=_WIN, length=4000)
        return x[0] if one else x
    def loss(self, waves):
        """waves (B, 4000) it heard: rebuild them from their own loudness pictures"""
        return mrstft(self(picture2_wave(waves)), waves)

class Mouth2(nn.Module):
    """its own voice: state -> full sound picture (129 x 33) -> its own learned decoder -> sound"""
    version, FB, FT = 2, F2, T2
    def __init__(self, H=256, V=0):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(H, 512), nn.GELU(), nn.Linear(512, 512), nn.GELU(), nn.Linear(512, F2 * T2)); self.voc = Vocoder()
        self.V = int(V); self.wemb = nn.Embedding(V + 1, H) if V > 0 else None      # (life 12 W3) a word it chooses to say (V = none: its free sound)
        if self.wemb is not None:
            with torch.no_grad(): self.wemb.weight[V].zero_()
    def _in(self, h, word=None):
        if word is None or self.wemb is None: return h
        w = torch.as_tensor(word, dtype=torch.long).view(-1); return h + self.wemb(w.expand(len(h)) if w.numel() == 1 else w)
    def forward(self, h, word=None): return F.softplus(self.net(self._in(h, word))).view(-1, F2, T2)
    def loss(self, h, pictures, w=None, hear=0.5, word=None):
        """make the target picture; and hear itself: the decoded sound's picture must match too (sounds it can really make)"""
        P = self(h, word); per = ((P - pictures) ** 2).mean((1, 2))
        k = (w >= 1).nonzero()[:, 0] if w is not None else torch.arange(len(P))           # hearing itself: only where it really tries a sound
        if hear > 0 and len(k): per = per.index_add(0, k, hear * ((picture2_wave(self.voc(P[k])) - pictures[k]) ** 2).mean((1, 2)))
        return (per * w).sum() / w.sum() if w is not None else per.mean()
    @torch.no_grad()
    def waveform(self, h, n=4000, word=None):
        return self.voc.wave(self(h[None], word)[0], polish=100).clamp(-1, 1).numpy()   # learned start + 100 polish: closest to real words (seed_voice / eval_voc: 0.71 vs 0.75 without the learned start)

Mouth.version, Mouth.FB, Mouth.FT = 1, FB, FT
def picture_any(mouth, sound=None, wave8k=None):
    """the sound picture this mouth uses (v1: 48 x 32, v2: 129 x 33)"""
    if getattr(mouth, 'version', 1) == 2: return picture2(sound) if sound is not None else picture2_wave(wave8k)
    return picture(sound) if sound is not None else picture_wave(wave8k)
