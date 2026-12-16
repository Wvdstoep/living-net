"""
train_ear.py — the ears' ladder on REAL sound (as train_eye.py for the eye). The ear learns with NO labels from:
  ESC-50 folds 2-5 (household/world sounds, labels thrown away) + Charades-Ego home videos' own sound (+ LibriSpeech later).
Test (watch only, never trained on): ESC-50 fold 1, 400 sounds of 50 kinds: is the nearest other test sound the same kind?
Yardsticks: chance 2 %, a fixed hand-made spectrum (no learning) and the same ear untrained.
Usage: python3 train_ear.py --minutes 60 [--out DIR]
"""
import sys, os, glob, time, json, argparse, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.ear import Ear, learn_step, _wave

DS = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets')

def load():
    z = np.load(os.path.join(DS, 'esc', 'esc50.npz')); snd, lab, fold = z['sound'], z['label'], z['fold']
    train = [snd[i] for i in np.where(fold != 1)[0]]; test = (snd[fold == 1], lab[fold == 1])
    for f in sorted(glob.glob(os.path.join(DS, 'ego', '*.npz'))):
        s = np.load(f)['sound']
        for j in range(0, len(s) - 32000, 32000): train.append(s[j:j + 32000])            # 2 s pieces of home sound
    return train, test

def spectrum(x):
    """rung 0 for ears: a fixed spectrum (64 bands, log, mean and spread over time); nothing learned"""
    x = x.astype(np.float32) / 32768; fr = np.lib.stride_tricks.sliding_window_view(x, 400)[::160] * np.hanning(400)
    S = np.log1p(100 * np.abs(np.fft.rfft(fr, axis=1))[:, :192].reshape(len(fr), 64, 3).mean(2))
    return np.concatenate([S.mean(0), S.std(0)])

def nn_acc(z, lab):
    z = F.normalize(torch.as_tensor(z).float() - torch.as_tensor(z).float().mean(0), dim=1); S = z @ z.T; S.fill_diagonal_(-9)
    return float((torch.as_tensor(np.unique(lab, return_inverse=True)[1])[S.argmax(1)] == torch.as_tensor(np.unique(lab, return_inverse=True)[1])).float().mean())

@torch.no_grad()
def ear_acc(ear, test):
    ear.eval(); z = torch.cat([ear.content([_wave(x) for x in test[0][i:i + 50]]) for i in range(0, len(test[0]), 50)]); ear.train(); return nn_acc(z, test[1])

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=60); ap.add_argument('--batch', type=int, default=32)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'results-ears', 'rung1')); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); torch.manual_seed(0); rng = np.random.default_rng(0); g = torch.Generator().manual_seed(0)
    train, test = load(); e = Ear(); opt = torch.optim.AdamW(e.parameters(), 1e-3, weight_decay=0.01)
    res = {'trainClips': len(train), 'testSounds': len(test[0]), 'kinds': int(len(set(test[1]))), 'chance': 1 / 50,
           'fixedSpectrum': nn_acc(np.stack([spectrum(x) for x in test[0]]), test[1]), 'untrainedEar': ear_acc(e, test), 'log': []}
    print(json.dumps({k: v for k, v in res.items() if k != 'log'}), flush=True); t0 = time.time(); step = 0
    while time.time() - t0 < a.minutes * 60:
        idx = rng.integers(0, len(train), a.batch); l = learn_step(e, opt, [train[i] for i in idx], g); step += 1
        if step % 200 == 0:
            r = {'step': step, 'minutes': round((time.time() - t0) / 60, 1), 'loss': round(l, 2), 'nnKinds': ear_acc(e, test)}; res['log'].append(r); print(r, flush=True)
            torch.save(e.state_dict(), os.path.join(a.out, 'ear.pt')); json.dump(res, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
    res['learnedEar'] = ear_acc(e, test); res['steps'] = step; torch.save(e.state_dict(), os.path.join(a.out, 'ear.pt')); json.dump(res, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != 'log'}), flush=True)
