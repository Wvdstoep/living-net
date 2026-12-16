"""echo_eval.py - is the echo game's 'closeness' a fair score? old (similar to the word) vs new (more like this word than any other or mumble)"""
import sys, os, wave, json, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'living-net'))
from school.run_life import listener, life_class
from school.listener import _norm, loudest
from livingnet.mouth import picture, picture_wave
L = listener('train', 'baby'); W = L.words; M = len(W); print('words', W)
def scores(P):
    P = _norm(P); out = []
    for c in range(M + 1):
        s = L.X[L.Y == c] @ P; out.append(float(torch.topk(s, min(L.k, len(s))).values.mean()))
    return np.array(out)
def new(P, w, tau=0.01):
    s = scores(P); e = np.exp((s - s.max()) / tau); return float(e[W.index(w)] / e.sum())
def old(P, w): return float(scores(P)[W.index(w)])
T = life_class('baby')(0, 'phone', real='test').spoken     # speakers the listener never heard
rows = {}
for w in ('on', 'yes', 'no'):
    ps = [picture(np.stack([loudest(c)] * 2).astype(np.int16)) for c in T[w][:40]]
    rows[f'real "{w}" (new speakers)'] = (np.mean([old(p, w) for p in ps]), np.mean([new(p, w) for p in ps]))
    other = [x for x in W if x != w][:3]; ps2 = [picture(np.stack([loudest(c)] * 2).astype(np.int16)) for o in other for c in T[o][:10]]
    rows[f'other words, scored as "{w}"'] = (np.mean([old(p, w) for p in ps2]), np.mean([new(p, w) for p in ps2]))
rng = np.random.default_rng(1); raw = L.X[L.Y < M]
mum = [raw[rng.choice(len(raw), 6, replace=False)].mean(0).view(L.X.shape[1]) for _ in range(40)]
rows['mumble (blend of words), as "on"'] = (np.mean([float((L.X[L.Y == W.index('on')] @ _norm(m)).topk(7).values.mean()) for m in mum]), np.mean([new(m, 'on') for m in mum]))
noise = [picture_wave((rng.normal(0, 0.3, 4000)).astype(np.float32)) for _ in range(20)]
rows['noise, as "on"'] = (np.mean([old(p, 'on') for p in noise]), np.mean([new(p, 'on') for p in noise]))
# its own voice today (live view: one 0.5 s piece per moment, its spoken moments only)
f = os.path.join(os.path.dirname(__file__), '..', 'viewer', 'data', 'live', 'curriculum_1-life', 'now-voice.wav')
w_ = wave.open(f); x = np.frombuffer(w_.readframes(w_.getnframes()), '<i2').astype(np.float32) / 32768; n = len(x) // 4000
own = [x[i * 4000:(i + 1) * 4000] for i in range(n) if np.abs(x[i * 4000:(i + 1) * 4000]).max() > 0.01]
P_own = [picture_wave(v / max(1e-6, np.abs(v).max()) * 0.6) for v in own]
for w in ('on', 'yes', 'no'): rows[f'its own voice today, as "{w}" ({len(own)} tries)'] = (np.mean([old(p, w) for p in P_own]), np.mean([new(p, w) for p in P_own]))
heard = [L.hear(v / max(1e-6, np.abs(v).max()) * 0.6)[0] for v in own]
print('the person understood', sum(h is not None for h in heard), 'of', len(own), 'of its tries today:', {h: heard.count(h) for h in set(heard) if h})
for k, (a, b) in rows.items(): print(f'{k:48s} old {a:.2f}   new {b:.2f}')
