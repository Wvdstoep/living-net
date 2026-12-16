"""
fetch_words.py — more real spoken words for the toddler world: Google Speech Commands v0.02 (CC BY 4.0), streamed; only the
words asked for are kept, 1 s at 16 kHz; a speaker is either train or test (by the hash in the file name), never both.
Writes living-net-eval/datasets/speech/words-toddler.npz (keys '<word>_train' / '<word>_test'), next to the baby's words.npz.
Usage: python3 school/fetch_words.py
"""
import os, io, sys, tarfile, time, urllib.request, numpy as np

WORDS = ('cat', 'bird', 'tree', 'happy', 'wow', 'one', 'two', 'three', 'four', 'five', 'follow', 'forward')
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets', 'speech', 'words-toddler.npz')
URL = 'https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_v0.02.tar.gz'


def main(per_word=400):
    import soundfile as sf
    if os.path.exists(OUT): print('already there', OUT); return
    keep = {w: [] for w in WORDS}; spk = {w: [] for w in WORDS}
    req = urllib.request.Request(URL, headers={'User-Agent': 'living-net-research'})
    with tarfile.open(fileobj=urllib.request.urlopen(req, timeout=120), mode='r|gz') as tf:
        for m in tf:
            parts = m.name.split('/')
            if not m.isfile() or len(parts) < 2 or not m.name.endswith('.wav'): continue
            w = parts[-2]
            if w not in keep or len(keep[w]) >= per_word: continue
            a, sr = sf.read(io.BytesIO(tf.extractfile(m).read()), dtype='int16'); a = np.pad(a[:16000], (0, max(0, 16000 - len(a))))
            keep[w].append(a); spk[w].append(parts[-1].split('_')[0])
            if all(len(v) >= per_word for v in keep.values()): break
    A = {}
    for w in WORDS:
        if not keep[w]: continue
        test = np.array([int(x, 16) % 5 == 0 for x in spk[w]]); X = np.stack(keep[w])
        A[f'{w}_train'], A[f'{w}_test'] = X[~test], X[test]
    np.savez(OUT + '.part.npz', **A); os.replace(OUT + '.part.npz', OUT)
    print(time.strftime('%H:%M:%S'), 'words', {k: v.shape[0] for k, v in A.items()}, flush=True)


if __name__ == '__main__':
    main()
