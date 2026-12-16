"""(2026-12-13) export what the eye really sees onto the viewer: the real room photos that cover the walls per metre,
and the tinted photo crops the things wear, as small PNG sheets under viewer/v2/tex/ (written once, read by the 3D viewer).

run from a life code copy:  PYTHONPATH=../living-net-eval/pylib PYTHONHASHSEED=0 python3 ../living-net-eval/lab/export_textures.py
PYTHONHASHSEED=0: a thing's photo is chosen with hash(name) in homelife.py, which Python salts per process; the life's own
choice is not knowable, so the viewer shows one fixed choice (the crop differs, the kind of photo and the tint are the same).
"""
import os, sys, zlib, struct, json
import numpy as np
sys.path.insert(0, os.getcwd())
from school.seed_assets import load
from school import world as W

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'viewer', 'v2', 'tex')

def png(path, a):
    """write an (H, W, 3) uint8 array as a PNG without PIL"""
    a = np.ascontiguousarray(a, np.uint8); h, w, _ = a.shape
    raw = b''.join(b'\x00' + a[i].tobytes() for i in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))

def main():
    A = load(); os.makedirs(OUT, exist_ok=True); idx = {'rooms': {}, 'photos': {}, 'things': {}, 'cols': 8}
    for k in range(4):
        ims = A[f'room{k}_train']; n, S = len(ims), ims.shape[1]; cols = 8; rows = (n + cols - 1) // cols
        sheet = np.zeros((rows * S, cols * S, 3), np.uint8)
        for i, im in enumerate(ims): r, c = divmod(i, cols); sheet[r * S:(r + 1) * S, c * S:(c + 1) * S] = im
        png(os.path.join(OUT, f'room{k}.png'), sheet); idx['photos'][k] = {'n': n, 'rows': rows, 'size': S}
    for rooms in (W.BABY_ROOMS, getattr(W, 'TODDLER_ROOMS', [])):
        for r in rooms: idx['rooms'][r['name']] = r['photos']
    things = list(W.BABY_THINGS) + list(getattr(W, 'TODDLER_THINGS', []))
    names = []; tiles = []
    for t in things:
        if t[0] in names: continue
        k = [r for r in list(W.BABY_ROOMS) + list(getattr(W, 'TODDLER_ROOMS', [])) if True][t[1]]['photos'] if t[1] < 6 else 0
        ims = A[f'room{k}_train']; im = ims[hash(t[0]) % len(ims)].astype(np.float32) / 255
        tex = 0.5 * im[32:96, 32:96] + 0.5 * np.array(t[4], np.float32); names.append(t[0]); tiles.append((np.clip(tex, 0, 1) * 255).astype(np.uint8))
    sheet = np.concatenate(tiles, 1); png(os.path.join(OUT, 'things.png'), sheet); idx['things'] = {n: i for i, n in enumerate(names)}; idx['thingSize'] = 64
    json.dump(idx, open(os.path.join(OUT, 'index.json'), 'w'))
    print('wrote', OUT, idx)

if __name__ == '__main__': main()
