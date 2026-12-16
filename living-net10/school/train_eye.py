"""
train_eye.py — rung 1 of the eye ladder: the network's own eye learns to see from the twin's OWN school photos only
(the 2,035 photos it is shown in its 220 days; never the 343 test photos), without labels or words. Then it writes the same
8 x 8 grids the born eye gave, so the same school run and the same scoring measure it.
usage: python school/train_eye.py <pictures dir> <prep dir> <out dir> [--minutes 150] [--batch 64]
  out: eye.pt, grids-own.npz (all photos, for the runner), log.json (loss per epoch, images per second)
The labels are never used here except for one number per epoch printed for watching (a nearest-neighbour check on the
test photos); training never sees it and the epochs are not chosen by it (the run stops at a fixed time).
"""
import sys, os, json, time, argparse, collections
import numpy as np, torch, torch.nn.functional as F
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from livingnet.eye import Eye, learn_step
ap = argparse.ArgumentParser(); ap.add_argument('pics'); ap.add_argument('prep'); ap.add_argument('out')
ap.add_argument('--minutes', type=float, default=150); ap.add_argument('--batch', type=int, default=64); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--store', type=int, default=80); ap.add_argument('--resume', action='store_true'); ap.add_argument('--d', type=int, default=256)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); torch.set_num_threads(int(os.environ.get('THREADS', '1'))); torch.manual_seed(a.seed)
T0 = time.time(); log = lambda *x: print(f'[{time.time() - T0:6.0f}s]', *x, flush=True)
meta = json.load(open(os.path.join(a.prep, 'meta2.json'))); TEST = set(meta['test']); files = sorted(meta['truth'])
cache = os.path.join(a.out, f'pixels{a.store}.npz')
if not os.path.exists(cache):
    ims = np.stack([np.asarray(Image.open(os.path.join(a.pics, f)).convert('RGB').resize((a.store, a.store), Image.BICUBIC)) for f in files])
    np.savez(cache, files=np.array(files), ims=ims)
z = np.load(cache); files = list(z['files']); IMS = z['ims']; train = np.array([i for i, f in enumerate(files) if f not in TEST])
log('photos', len(files), 'it learns from', len(train), '(test photos never)')
eye = Eye(d=a.d); opt = torch.optim.AdamW(eye.parameters(), 1e-3, weight_decay=1e-4); g = torch.Generator().manual_seed(a.seed)
if a.resume and os.path.exists(os.path.join(a.out, 'eye.pt')):          # go on from the saved eye (e.g. after the workspace restarted)
    eye.load_state_dict(torch.load(os.path.join(a.out, 'eye.pt'))); log('resumed from', os.path.join(a.out, 'eye.pt'))

# the watching number: nearest neighbour naming of the test looks (centre of each named box) from the training looks
TR = {f: meta['truth'][f] for f in files}
def box_cells(box):
    x, y, w, h = box; cx, cy = min(7, int((x + w / 2) * 8)), min(7, int((y + h / 2) * 8)); return cy * 8 + cx
def nn_check():
    G = []
    for i in range(0, len(files), 128): G.append(eye.see(IMS[i:i + 128]))
    G = F.normalize(torch.cat(G), dim=2); tr, te = [], []
    for i, f in enumerate(files):
        for t in TR[f]: (te if f in TEST else tr).append((G[i, box_cells(t['box'])], t['name']))
    A = torch.stack([v for v, _ in tr]); B = torch.stack([v for v, _ in te]); nb = (B @ A.T).argmax(1)
    return float(np.mean([tr[j][1] == te[k][1] for k, j in enumerate(nb.tolist())])), len(te)

hist = json.load(open(os.path.join(a.out, 'log.json'))) if a.resume and os.path.exists(os.path.join(a.out, 'log.json')) else []
ep = hist[-1]['epoch'] if hist else 0; seen = hist[-1]['imagesSeen'] if hist else 0; t_train = 0.0
while (time.time() - T0) / 60 < a.minutes:
    perm = train[torch.randperm(len(train), generator=g).numpy()]; L = []; t1 = time.time()
    for s in range(0, len(perm) - a.batch + 1, a.batch):
        l, inv = learn_step(eye, opt, IMS[perm[s:s + a.batch]], g); L.append(l); seen += a.batch
        if (time.time() - T0) / 60 >= a.minutes: break
    t_train += time.time() - t1; ep += 1; acc, n = nn_check()
    hist.append({'epoch': ep, 'loss': round(float(np.mean(L)), 3), 'imagesSeen': seen, 'imagesPerSecond': round(seen / t_train, 2), 'nnNames': round(acc, 3), 'nnLooks': n})
    log(hist[-1]); torch.save(eye.state_dict(), os.path.join(a.out, 'eye.pt')); json.dump(hist, open(os.path.join(a.out, 'log.json'), 'w'))
# the grids for the school run (all photos; the test photos only pass through the eye, it never learns from them)
G = [eye.see(IMS[i:i + 128]).numpy().astype(np.float16) for i in range(0, len(files), 128)]
np.savez(os.path.join(a.out, 'grids-own.npz'), files=np.array(files), grids=np.concatenate(G)); log('grids written', len(files))
