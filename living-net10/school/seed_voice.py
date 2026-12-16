"""
seed_voice.py — seeds its learned decoder (mouth.Vocoder) on real sounds before it is put in a self (like the seeded eye and
ears): Speech Commands words (training speakers), the home's real sounds and voices (training clips). Then measures, on HELD-OUT
speakers' real words, how much of a word survives each way of turning a sound picture back into sound:
    v1 picture (48 x 32) + 40 rounds (the old mouth) | v1 + 100 rounds (the cheap step) | full picture (129 x 33) + 100 rounds |
    full picture + learned decoder + 8 polish rounds (voice 2)
by the spectral distance to the real word, and by the person's ears (listener.py): is the decoded word still understood?
Usage: python3 school/seed_voice.py --minutes 12 --out ../living-net-eval/seed/voice.pt
"""
import sys, os, time, json, argparse, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.mouth import Vocoder, picture2_wave, picture_wave, mrstft, NFFT, HOP, FB, FT, _WIN
from school.listener import Listener, loudest

EV = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval')
WORDS = ('dog', 'bed', 'on', 'off', 'go', 'stop', 'yes', 'no', 'house')

def w8(c16):
    x = torch.as_tensor(np.asarray(c16, np.float32)) / 32768; x = x[: len(x) // 2 * 2].view(-1, 2).mean(1)
    x = F.pad(x, (0, max(0, 4000 - len(x))))[:4000]; return x / x.abs().max().clamp(min=1e-4) * 0.5

def gl_v1(P, iters):
    """the old way: the blurred 48 x 32 picture, stretched back to all bins, phase guessed in rounds"""
    mag = torch.expm1(F.interpolate(P[None, None], size=(NFFT // 2 + 1, 4000 // HOP + 1), mode='bilinear', align_corners=False)[0, 0]).clamp(min=0) / 20
    return _gl(mag, iters)

def _gl(mag, iters):
    g = torch.Generator().manual_seed(0); ph = torch.exp(2j * np.pi * torch.rand(mag.shape, generator=g))
    for _ in range(iters):
        x = torch.istft(mag * ph, NFFT, HOP, window=_WIN, length=4000); ph = torch.exp(1j * torch.angle(torch.stft(x, NFFT, HOP, window=_WIN, return_complex=True)))
    return torch.istft(mag * ph, NFFT, HOP, window=_WIN, length=4000)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=12); ap.add_argument('--out', default=os.path.join(EV, 'seed', 'voice.pt')); a = ap.parse_args()
    torch.manual_seed(0); torch.set_num_threads(1); rng = np.random.default_rng(0)
    sp = np.load(os.path.join(EV, 'datasets', 'speech', 'words.npz')); A = np.load(os.path.join(EV, 'datasets', 'seed_assets.npz'))
    train = [w8(loudest(c)) for w in WORDS for c in sp[f'{w}_train'][:200]]
    for k in A.files:
        if (k.startswith('snd_') or k.startswith('voice')) and k.endswith('_train'):
            for c in A[k]:
                for _ in range(6): j = int(rng.integers(0, len(c) - 8000)); train.append(w8(c[j:j + 8000]))
    train = torch.stack([x for x in train if x.abs().max() > 0.05]); print('training sounds', len(train), flush=True)
    voc = Vocoder(); opt = torch.optim.Adam(voc.parameters(), 2e-3); T0 = time.time(); step = 0; hist = []
    while time.time() - T0 < a.minutes * 60:
        b = train[torch.randint(len(train), (16,))]; loss = voc.loss(b); opt.zero_grad(); loss.backward(); nn_ = torch.nn.utils.clip_grad_norm_(voc.parameters(), 1.0); opt.step(); step += 1
        hist.append(float(loss))
        if step % 100 == 0: print('step', step, 'loss', round(float(np.mean(hist[-100:])), 4), flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True); torch.save({'voc': voc.state_dict(), 'steps': step}, a.out)
    # held-out speakers: how much of a real word survives each decoder
    lis = Listener({w: sp[f'{w}_train'] for w in WORDS}); voc.eval(); R = {}
    ways = {'real word (no decoding)': None, 'v1 picture + 40 rounds': ('v1', 40), 'v1 picture + 100 rounds (cheap step)': ('v1', 100),
            'full picture + 100 rounds': ('full', 100), 'full picture + learned decoder + 8 polish (voice 2)': ('voc', 8)}
    for name, how in ways.items():
        ok, dist = 0, []; n = 0
        for i, w in enumerate(WORDS):
            for c in sp[f'{w}_test'][:12]:
                x = w8(loudest(c))
                if how is None: y = x
                elif how[0] == 'v1': y = gl_v1(picture_wave(x), how[1])
                elif how[0] == 'full': y = _gl(torch.expm1(picture2_wave(x)).clamp(min=0) / 20, how[1])
                else: y = voc.wave(picture2_wave(x), polish=how[1])
                dist.append(float(mrstft(y[None], x[None]))); g, _ = lis.hear(y.numpy()); ok += g == w; n += 1
        R[name] = {'understood': round(ok / n, 3), 'distance': round(float(np.mean(dist)), 3)}; print(name, R[name], flush=True)
    json.dump({'steps': step, 'minutes': a.minutes, 'held_out': R}, open(a.out.replace('.pt', '.json'), 'w'), indent=1)
