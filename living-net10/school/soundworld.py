"""
soundworld.py — a toy world of household sounds as RAW waveforms (16 kHz), each one made fresh every time (other pitch,
rhythm, length, loudness), so the ears must learn the KIND of sound, not one recording. Used by the ear tests.
"""
import numpy as np
SR = 16000
KINDS = ('kettle', 'fridge', 'knock', 'voice', 'dog', 'tap', 'phone', 'tv')

def _band(rng, n, lo, hi):
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); X[(f < lo) | (f > hi)] = 0; x = np.fft.irfft(X, n); return x / (np.abs(x).max() + 1e-9)

def _harm(t, f0, k=8, tilt=1.0):
    return sum(np.sin(2 * np.pi * f0 * (i + 1) * t) / (i + 1) ** tilt for i in range(k))

def make(kind, rng, sec=1.0):
    n = int(sec * SR); t = np.arange(n) / SR
    if kind == 'kettle':                                       # hiss that rises
        lo = rng.uniform(2500, 4000); x = _band(rng, n, lo, lo + 2500) * np.linspace(0.4, 1, n)
    elif kind == 'fridge':                                     # low hum
        x = _harm(t, rng.uniform(50, 120), 5, 1.5) + 0.2 * _band(rng, n, 50, 400)
    elif kind == 'knock':                                      # a few dull knocks
        x = np.zeros(n); f = rng.uniform(150, 300); s = rng.uniform(0.05, 0.25); gap = rng.uniform(0.15, 0.3)
        for k in range(int(rng.integers(2, 5))):
            i = int((s + k * gap) * SR)
            if i < n: m = min(n - i, 2400); tt = np.arange(m) / SR; x[i:i + m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 40)
    elif kind == 'voice':                                      # a speaking voice: pitch glides, syllables at ~4/s, formants
        f0 = rng.uniform(100, 240) * (1 + 0.1 * np.sin(2 * np.pi * rng.uniform(0.5, 2) * t)); ph = 2 * np.pi * np.cumsum(f0) / SR
        x = sum(np.sin(ph * (i + 1)) * (1.0 if 3 <= i + 1 <= 6 else 0.3) / (i + 1) ** 0.5 for i in range(15)) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(3, 5) * t) ** 2)
    elif kind == 'dog':                                        # barks: short high harmonic bursts
        x = np.zeros(n)
        for k in range(int(rng.integers(1, 4))):
            i = int(rng.uniform(0, 0.7) * n); m = max(2, min(n - i, int(0.15 * SR))); tt = np.arange(m) / SR
            x[i:i + m] += _harm(tt, rng.uniform(400, 800), 6, 0.7) * np.sin(np.pi * tt / tt[-1])
    elif kind == 'tap':                                        # running water: broadband noise that flickers
        x = _band(rng, n, 300, 6000) * (0.6 + 0.4 * np.abs(_band(rng, n, 1, 30)))
    elif kind == 'phone':                                      # two tones that alternate
        a, b = rng.uniform(900, 1100), rng.uniform(1200, 1500); r = rng.uniform(10, 20)
        x = np.where(np.sin(2 * np.pi * r * t) > 0, np.sin(2 * np.pi * a * t), np.sin(2 * np.pi * b * t))
    elif kind == 'tv':                                         # a voice over music
        x = 0.6 * make('voice', rng, sec) / 32767 + 0.5 * sum(np.sin(2 * np.pi * rng.uniform(200, 600) * k * t) for k in (1, 1.25, 1.5))
    x = x / (np.abs(x).max() + 1e-9) * 0.5 + 0.003 * rng.standard_normal(n)
    return (np.clip(x, -1, 1) * 32767).astype(np.int16)

def at(x, dist=1.0, pan=0.0):
    """the same sound heard from dist metres (1/r loudness) and from the side (pan -1 left .. 1 right): two ears, (2, T)"""
    x = x.astype(np.float32) / max(dist, 0.1); d = int(round(abs(pan) * 10))   # up to 10 samples (0.6 ms) later at the far ear
    near, far = x, np.concatenate([np.zeros(d, np.float32), x[:len(x) - d]]) * (1 - 0.5 * abs(pan))
    L, R = (near, far) if pan < 0 else (far, near)
    return np.clip(np.stack([L, R]), -32768, 32767).astype(np.int16)

def batch(rng, n, sec=1.0):
    ks = rng.integers(0, len(KINDS), n); return [make(KINDS[k], rng, sec) for k in ks], ks
