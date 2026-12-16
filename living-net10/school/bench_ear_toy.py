"""does the own ear learn WHAT it hears from raw sound alone (no labels)? nearest-neighbour kind accuracy, random vs learned"""
import sys, os, time, json, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.ear import Ear, learn_step, _wave
from school import soundworld as sw

def test_set():
    """400 sounds, each with ANOTHER kind playing under it (0-6 dB softer), as in a real room; the kind asked is the louder one"""
    r = np.random.default_rng(99); s, k = sw.batch(r, 400); b, kb = sw.batch(r, 400)
    out = []
    for x, y, kx, ky in zip(s, b, k, kb):
        while ky == kx: ky = r.integers(0, 8); y = sw.make(sw.KINDS[ky], r)
        x = x.astype(np.float32); y = y.astype(np.float32); y = y * np.sqrt((x ** 2).mean() / ((y ** 2).mean() + 1e-9)) * 10 ** (-r.uniform(0, 6) / 20)
        out.append(np.clip(x + y, -32768, 32767).astype(np.int16))
    return out, k
TEST = test_set()

def nn_acc(ear, rng):
    s, k = TEST
    with torch.no_grad(): ear.eval(); z = torch.nn.functional.normalize(ear.content([_wave(sw.at(x, rng.uniform(0.5, 4))) for x in s]), dim=1); ear.train()
    S = z @ z.T; S.fill_diagonal_(-9); return float((torch.tensor(k)[S.argmax(1)] == torch.tensor(k)).float().mean())

def raw_acc():                                               # yardstick: a fixed spectrum (FFT magnitudes) with no learning
    s, k = TEST
    z = torch.stack([torch.log1p(torch.from_numpy(np.abs(np.fft.rfft(x.astype(np.float32) / (np.abs(x).max() + 1)))[:8000].reshape(64, -1).mean(1)).float()) for x in s])
    z = torch.nn.functional.normalize(z - z.mean(0), dim=1); S = z @ z.T; S.fill_diagonal_(-9); return float((torch.tensor(k)[S.argmax(1)] == torch.tensor(k)).float().mean())

if __name__ == '__main__':
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 400; torch.manual_seed(0); rng = np.random.default_rng(0)
    e = Ear(); opt = torch.optim.AdamW(e.parameters(), 1e-3); g = torch.Generator().manual_seed(0)
    res = {'chance': 1 / 8, 'fixedSpectrum': raw_acc(), 'randomEar': nn_acc(e, rng)}; print(res, flush=True); t = time.time()
    for i in range(steps):
        s, _ = sw.batch(rng, 32); l = learn_step(e, opt, s, g)
        if (i + 1) % 100 == 0: print(i + 1, 'loss', round(l, 2), 'nn', nn_acc(e, rng), round(time.time() - t), 's', flush=True)
    res['learnedEar'] = nn_acc(e, rng); res['steps'] = steps; print(json.dumps(res), flush=True)
    torch.save(e.state_dict(), os.path.join(os.path.dirname(__file__), 'ear-toy.pt'))
