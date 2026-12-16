"""build_family_words.py: the talking family's words said alone, for the listener (the person's ear) and the word tests.
Every word of its vocabulary that has no real Speech Commands recording: 150 life voices (0-799) and 40 test voices (800-903).
-> datasets/speech/words-family.npz  (keys <word>_train, <word>_test: (n, 16000) int16, 1 s at 16 kHz, word in the middle)"""
import sys, os, time, numpy as np
sys.path.insert(0, '../living-net'); from school.family import FamilyVoices, FAMILY_NEW; from school import world as W
real = set(k.rsplit('_', 1)[0] for f in ('words.npz', 'words-toddler.npz') for k in np.load(f'datasets/speech/{f}').files)
words = [w for w in list(W.TODDLER.WORDS) + FAMILY_NEW if w not in real]
F = FamilyVoices(threads=2); rng = np.random.default_rng(1); out = {}; t = time.time()
def one(w, v):
    a = F.wave(w + '.', v, float(rng.uniform(0.9, 1.3))).astype(np.float32); F.cache.clear()
    x = np.zeros(16000, np.float32); a = a[:16000]; j = (16000 - len(a)) // 2; x[j:j + len(a)] = a; return x.astype(np.int16)
for i, w in enumerate(words):
    tr = rng.choice(list(range(0, 800)), 150, replace=False); te = rng.choice(list(range(800, 904)), 40, replace=False)
    out[w + '_train'] = np.stack([one(w, v) for v in tr]); out[w + '_test'] = np.stack([one(w, v) for v in te])
    print(f'{i + 1}/{len(words)} {w} {time.time() - t:.0f} s', flush=True)
np.savez_compressed('datasets/speech/words-family.npz.part', **out); os.replace('datasets/speech/words-family.npz.part.npz', 'datasets/speech/words-family.npz')
print('done', len(words), 'words', flush=True)
