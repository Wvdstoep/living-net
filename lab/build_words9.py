"""build_words9.py (life 9 step 3): the new words of the baby9 home (the things and the talk about them) said alone by the TTS voices,
for the listener (the person's ear), the speech scheduler and the word tests. Like build_family_words.py: 150 life voices (0-799) and
40 test voices (800-903) -> datasets/speech/words-9.npz (keys <word>_train, <word>_test: (n, 16000) int16, 1 s at 16 kHz, word in the middle)."""
import sys, os, time, numpy as np
sys.path.insert(0, '../living-net9'); from school.family import FamilyVoices
from school.things9 import NEW_WORDS as W1; from school.speech9 import NEW_WORDS as W2
have = set(k.rsplit('_', 1)[0] for f in ('words.npz', 'words-toddler.npz', 'words-family.npz') for k in np.load(f'datasets/speech/{f}').files)
words = [w for w in W1 + W2 if w not in have]
F = FamilyVoices(threads=2); rng = np.random.default_rng(9); out = {}; t = time.time()
def one(w, v):
    a = F.wave(w + '.', v, float(rng.uniform(0.9, 1.3))).astype(np.float32); F.cache.clear()
    x = np.zeros(16000, np.float32); a = a[:16000]; j = (16000 - len(a)) // 2; x[j:j + len(a)] = a; return x.astype(np.int16)
for i, w in enumerate(words):
    tr = rng.choice(list(range(0, 800)), 150, replace=False); te = rng.choice(list(range(800, 904)), 40, replace=False)
    out[w + '_train'] = np.stack([one(w, v) for v in tr]); out[w + '_test'] = np.stack([one(w, v) for v in te])
    print(f'{i + 1}/{len(words)} {w} {time.time() - t:.0f} s', flush=True)
np.savez_compressed('datasets/speech/words-9.npz.part', **out); os.replace('datasets/speech/words-9.npz.part.npz', 'datasets/speech/words-9.npz')
print('done', len(words), 'words', flush=True)
