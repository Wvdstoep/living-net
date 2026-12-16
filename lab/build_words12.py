"""build_words12.py (life 12 S1): the new words said alone by many voices, for the family's ear and the self's mouth and tests.
Run from living-net-eval: PYTHONPATH=pylib python3 lab/build_words12.py  (about 0.1 s a clip; ~250 words x 130 clips: ~1 h on one core)
-> /app/local/data/speech/words-12.npz (keys <word>_train (100, 16000) and <word>_test (30, 16000), int16, 1 s at 16 kHz, the word in
the middle; train voices 0-799, test voices 800-903). Big files live under /app/local (owner rule 1); living-net12 reads it from there."""
import sys, os, time, numpy as np
sys.path.insert(0, '../living-net12'); from school.family import FamilyVoices; from school.run_life import world_words; from school.words12 import words12
OUT = '/app/local/data/speech/words-12.npz'; os.makedirs(os.path.dirname(OUT), exist_ok=True)
have = set(k.rsplit('_', 1)[0] for f in ('words.npz', 'words-toddler.npz', 'words-family.npz', 'words-9.npz') for k in np.load(f'datasets/speech/{f}').files)
words = [w for w in words12([]) if w not in have]; print(len(words), 'new words without recordings', flush=True)   # the home's list already holds them: only those no npz has
F = FamilyVoices(threads=1); rng = np.random.default_rng(12); out = {}; t = time.time()
done = {}
if os.path.exists(OUT + '.part.npz'):   # resume
    z = np.load(OUT + '.part.npz'); done = {k: z[k] for k in z.files}; print('resuming with', len(done) // 2, 'words', flush=True)
def one(w, v):
    a = F.wave(w.replace('-', ' ') + '.', v, float(rng.uniform(0.9, 1.3))).astype(np.float32); F.cache.clear()
    x = np.zeros(16000, np.float32); a = a[:16000]; j = (16000 - len(a)) // 2; x[j:j + len(a)] = a; return x.astype(np.int16)
for i, w in enumerate(words):
    if w + '_train' in done: out[w + '_train'] = done[w + '_train']; out[w + '_test'] = done[w + '_test']; continue
    tr = rng.choice(list(range(0, 800)), 100, replace=False); te = rng.choice(list(range(800, 904)), 30, replace=False)
    out[w + '_train'] = np.stack([one(w, v) for v in tr]); out[w + '_test'] = np.stack([one(w, v) for v in te])
    print(f'{i + 1}/{len(words)} {w} {time.time() - t:.0f} s', flush=True)
    if (i + 1) % 20 == 0: np.savez_compressed(OUT + '.part', **out)
np.savez_compressed(OUT + '.part', **out); os.replace(OUT + '.part.npz', OUT)
print('done', len(words), 'words ->', OUT, f'{time.time() - t:.0f} s', flush=True)
