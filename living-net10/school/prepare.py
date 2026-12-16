"""
prepare.py — the twin's school days made ready for the network (N1).
The photos of the first N days are fetched; every named object is cut out and seen by the net's BORN EYES: a frozen
image encoder that learned without any words or labels (DINOv2 ViT-S/14, self-supervised) -> 384 numbers per look.
Photos that only appear in LATER days give the test: things of the same kinds it has never seen.
usage: python prepare.py <days dir> <out dir> [n_days=60]
"""
import sys, os, json, io, urllib.request, concurrent.futures as cf
import numpy as np, torch
from PIL import Image
days_dir, out, N = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60
os.makedirs(out, exist_ok=True); pics = os.path.join(out, 'pictures'); os.makedirs(pics, exist_ok=True)
ids = sorted(d for d in os.listdir(days_dir) if d.startswith('day-'))
load = lambda d: json.load(open(os.path.join(days_dir, d, 'day.json')))
train_days = [load(d) for d in ids[:N]]; later = [load(d) for d in ids[N:]]
truth = {}
for day in train_days + later:
    for e in day['events']:
        if e.get('file'): truth[e['file']] = e['truth']
train_files = {e['file'] for day in train_days for e in day['events'] if e.get('file')}
names = sorted({g['name'] for t in truth.values() for g in t})
test = []   # (file, object index): up to 25 big-enough things per word, from photos the first N days never show
per = {w: 0 for w in names}
for day in later:
    for e in day['events']:
        f = e.get('file')
        if not f or f in train_files: continue
        for j, g in enumerate(e['truth']):
            if g['box'][2] * g['box'][3] >= 0.03 and per[g['name']] < 25 and (f, j) not in test: test.append((f, j)); per[g['name']] += 1
files = sorted(train_files | {f for f, _ in test})
def fetch(f):
    p = os.path.join(pics, f)
    if os.path.exists(p) and os.path.getsize(p) > 1000: return
    for _ in range(3):
        try: open(p, 'wb').write(urllib.request.urlopen(f'http://images.cocodataset.org/val2017/{f}', timeout=30).read()); return
        except Exception as ex: err = ex
    print('could not fetch', f, err)
with cf.ThreadPoolExecutor(12) as ex: list(ex.map(fetch, files))
print('photos', len(files), 'train', len(train_files), 'test looks', len(test), flush=True)
eyes = torch.hub.load('facebookresearch/dinov2', 'dinov2_vits14', verbose=False).eval()
mean = np.array([0.485, 0.456, 0.406], np.float32); std = np.array([0.229, 0.224, 0.225], np.float32)
def crop(im, box):
    W, H = im.size; x, y, w, h = box; m = 0.08
    return im.crop((max(0, (x - m * w) * W), max(0, (y - m * h) * H), min(W, (x + w + m * w) * W), min(H, (y + h + m * h) * H))).resize((224, 224), Image.BICUBIC)
keys, embs, batch, bkeys = [], [], [], []
def flush():
    if not batch: return
    with torch.no_grad(): e = eyes(torch.from_numpy(np.stack(batch)))
    embs.append(e.numpy().astype(np.float16)); keys.extend(bkeys); batch.clear(); bkeys.clear()
want = {(f, j) for f in train_files for j in range(len(truth[f]))} | set(test)
for n, f in enumerate(files):
    try: im = Image.open(os.path.join(pics, f)).convert('RGB')
    except Exception: continue
    for j, g in enumerate(truth[f]):
        if (f, j) not in want: continue
        a = (np.asarray(crop(im, g['box']), np.float32) / 255 - mean) / std; batch.append(a.transpose(2, 0, 1)); bkeys.append(f'{f}#{j}')
        if len(batch) == 64: flush()
    if n % 300 == 0: print('seen', n, 'of', len(files), flush=True)
flush()
np.savez_compressed(os.path.join(out, 'looks.npz'), keys=np.array(keys), embs=np.concatenate(embs))
json.dump({'n_days': N, 'names': names, 'test': [f'{f}#{j}' for f, j in test], 'test_names': [truth[f][j]['name'] for f, j in test]}, open(os.path.join(out, 'meta.json'), 'w'))
print('looks', len(keys), 'done')
