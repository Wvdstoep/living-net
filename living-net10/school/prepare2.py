"""
prepare2.py — N2: the WHOLE photo for the net's born eyes (no cut-outs). Every photo of the school is seen by the frozen
self-supervised encoder (DINOv2 ViT-S/14) as a grid of 8 x 8 regions, 384 numbers each; the net itself decides where in
that grid it looks. One photo in seven is held out of every school day: the test (photos it never sees at school).
usage: python prepare2.py <days dir> <out dir>
"""
import sys, os, json, urllib.request, concurrent.futures as cf
import numpy as np, torch
from PIL import Image
days_dir, out = sys.argv[1], sys.argv[2]; pics = os.path.join(out, 'pictures'); os.makedirs(pics, exist_ok=True)
truth = {}
for d in sorted(x for x in os.listdir(days_dir) if x.startswith('day-')):
    for e in json.load(open(os.path.join(days_dir, d, 'day.json')))['events']:
        if e.get('file'): truth[e['file']] = e['truth']
files = sorted(truth)
def fetch(f):
    p = os.path.join(pics, f)
    if os.path.exists(p) and os.path.getsize(p) > 1000: return
    for _ in range(3):
        try: open(p, 'wb').write(urllib.request.urlopen(f'http://images.cocodataset.org/val2017/{f}', timeout=30).read()); return
        except Exception: pass
with cf.ThreadPoolExecutor(12) as ex: list(ex.map(fetch, files))
print('photos', len(files), flush=True)
eyes = torch.hub.load('facebookresearch/dinov2', 'dinov2_vits14', verbose=False).eval()
mean = np.array([0.485, 0.456, 0.406], np.float32); std = np.array([0.229, 0.224, 0.225], np.float32); keep, grids, batch, bk = [], [], [], []
def flush():
    if not batch: return
    with torch.no_grad(): t = eyes.forward_features(torch.from_numpy(np.stack(batch)))['x_norm_patchtokens']       # (B, 256, 384): 16 x 16 patches
    t = t.reshape(len(batch), 16, 16, 384).permute(0, 3, 1, 2); t = torch.nn.functional.avg_pool2d(t, 2).permute(0, 2, 3, 1).reshape(len(batch), 64, 384)
    grids.append(t.numpy().astype(np.float16)); keep.extend(bk); batch.clear(); bk.clear()
for n, f in enumerate(files):
    try: im = Image.open(os.path.join(pics, f)).convert('RGB').resize((224, 224), Image.BICUBIC)
    except Exception: continue
    batch.append(((np.asarray(im, np.float32) / 255 - mean) / std).transpose(2, 0, 1)); bk.append(f)
    if len(batch) == 32: flush()
    if n % 500 == 0: print('seen', n, 'of', len(files), flush=True)
flush()
np.savez(os.path.join(out, 'grids.npz'), files=np.array(keep), grids=np.concatenate(grids))
json.dump({'truth': {f: truth[f] for f in keep}, 'test': [f for f in keep if int(f.split('.')[0]) % 7 == 0]}, open(os.path.join(out, 'meta2.json'), 'w'))
print('grids', len(keep), 'test photos', sum(1 for f in keep if int(f.split('.')[0]) % 7 == 0), 'done')
