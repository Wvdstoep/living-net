"""replay the echo-game tries of saved days: how many tries each praise rule would praise"""
import sys, json, wave, numpy as np
sys.path.insert(0, '.')
from school.run_life import listener
L = listener('train', 'baby'); D = '../living-net-eval/viewer/data/live/curriculum_1-life/'
tries = []                                   # (day, word, close) in order
for d in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
    try: J = json.load(open(D + f'day-{d:03d}.json')); w = wave.open(D + f'day-{d:03d}-voice.wav')
    except FileNotFoundError: continue
    V = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    fr = J['episodes'][0]['frames']
    for k, f in enumerate(fr):
        for e in f.get('events') or []:
            if e.startswith('echo game: "'):
                word = e.split('"')[1]; i = k + 1
                while i < len(fr) and word in [x[0] if isinstance(x, list) else x for x in (fr[i].get('words') or [])]: i += 1
                for j in range(i, min(i + 3, len(fr))):
                    p = V[j * 4000:(j + 1) * 4000]
                    if np.abs(p).max() > 0: tries.append((d, word, L.closeness(p / np.abs(p).max() * 0.6, word)))
def old(ts):
    best, n = {}, 0
    for _, w, c in ts:
        b = best.get(w, 0.0); n += c >= 0.01 and c >= 0.97 * b; best[w] = max(b, c)
    return n
def new(ts, keep=6, clear=0.3):
    rec, n = {}, 0
    for _, w, c in ts:
        r = rec.setdefault(w, []); bar = float(np.median(r[-keep:])) if r else 0.0
        n += c >= 0.01 and (c >= clear or c >= bar); r.append(c)
    return n
print('tries', len(tries), '| praised, old rule (best ever):', old(tries), '| new rule (recent tries):', new(tries))
for w in ('on', 'yes', 'no'):
    c = [x[2] for x in tries if x[1] == w]
    if c: print(f'"{w}": {len(c)} tries, closeness >= 0.01: {sum(x >= 0.01 for x in c)}, >= 0.3: {sum(x >= 0.3 for x in c)}, top {sorted(c)[-3:]}')
