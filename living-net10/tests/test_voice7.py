"""life 7A step 3: the four voice controls do what they say on a synthetic sound: python3 tests/test_voice7.py"""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.voice_shape import shape
rng = np.random.default_rng(0); sr = 8000; t = np.arange(4000) / sr
wav = (0.6 * np.sin(2 * np.pi * 220 * t) * np.hanning(4000)).astype(np.float32)
rms = lambda x: float(np.sqrt((x ** 2).mean()))
def centroid(x):
    S = np.abs(np.fft.rfft(x)); f = np.fft.rfftfreq(len(x), 1 / sr); return float((S * f).sum() / (S.sum() + 1e-9))
mid = shape(wav, [0.5, 0.5, 1.0, 0.0], rng)
loud, quiet = shape(wav, [1.0, 0.5, 1.0, 0.0], rng), shape(wav, [0.0, 0.5, 1.0, 0.0], rng)
assert rms(loud) > 2.5 * rms(quiet), (rms(loud), rms(quiet))
hi, lo = shape(wav, [0.5, 1.0, 1.0, 0.0], rng), shape(wav, [0.5, 0.0, 1.0, 0.0], rng)
assert centroid(hi) > centroid(lo) * 1.3, (centroid(hi), centroid(lo))
short = shape(wav, [0.5, 0.5, 0.0, 0.0], rng); nz = np.nonzero(np.abs(short) > 1e-4)[0]
assert nz.max() < 0.45 * 4000, nz.max()
rough = shape(wav, [0.5, 0.5, 1.0, 1.0], rng)
env_r = np.abs(rough).reshape(-1, 100).max(1); env_m = np.abs(mid).reshape(-1, 100).max(1)
assert np.std(env_r[5:35] / (env_m[5:35] + 1e-6)) > 0.08                          # the flutter shows in the envelope
assert len(rough) == 4000 and np.abs(rough).max() <= 1.0
print('voice ok: loud/quiet rms %.3f/%.3f, centroid hi/lo %.0f/%.0f Hz, short ends at %d' % (rms(loud), rms(quiet), centroid(hi), centroid(lo), nz.max()))
