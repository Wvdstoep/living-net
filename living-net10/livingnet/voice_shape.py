"""voice_shape.py (life 7A step 3, 12 Dec 2026): the voice before words. Four bounded controls shape the sound its mouth made:
  gain  0..1 -> loudness x0.3 .. x1.0        pitch 0..1 -> resampled x0.8 .. x1.25 (lower .. higher)
  dur   0..1 -> keeps 40% .. 100% of the 0.5 s   rough 0..1 -> amplitude flutter 0 .. 50% at 20-40 Hz (a cry is rough)
The network chooses them (net5.out_voice, from its state that holds the felt body) with a little trying-out; the night keeps
the ones that were answered (net5._talk_loss). No rule turns need into loudness: if crying loud when in need gets answers, it learns it.
"""
import numpy as np

NV = 4


def shape(wav, ctl, rng, sr=8000):
    """wav: (n,) float -1..1 at 8 kHz; ctl: 4 numbers 0..1 -> the shaped sound, same length"""
    n = len(wav); g, p, d, r = (float(np.clip(c, 0, 1)) for c in ctl[:4])
    f = 0.8 + 0.45 * p                                                                   # pitch: play it faster (higher) or slower (lower)
    src = np.arange(n, dtype=np.float32) * f; x = np.interp(src, np.arange(n, dtype=np.float32), wav.astype(np.float32), right=0.0)
    keep = int(n * (0.4 + 0.6 * d)); env = np.ones(n, np.float32)                        # duration: the tail fades out
    fade = min(400, keep // 2)
    if keep < n: env[keep:] = 0.0; env[keep - fade:keep] = np.linspace(1.0, 0.0, fade, dtype=np.float32)
    if r > 0.02:                                                                         # roughness: a 20-40 Hz flutter of random depth
        fl = 20.0 + 20.0 * rng.random(); ph = 2 * np.pi * rng.random()
        env = env * (1.0 - 0.5 * r * (0.5 + 0.5 * np.sin(2 * np.pi * fl * np.arange(n) / sr + ph)).astype(np.float32))
    y = x * env * (0.3 + 0.7 * g)
    return np.clip(y, -1, 1).astype(np.float32)
