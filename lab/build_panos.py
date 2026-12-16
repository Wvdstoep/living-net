"""(2026-12-13, life 8 level 2) the rooms as real 360-degree panoramas: Poly Haven indoor HDRIs (CC0), fetched as 1k Radiance .hdr
by /app/local/datasets/polyhaven/fetch.sh, decoded here without any image library (RGBE, run-length), tonemapped, and stored as
  living-net-eval/datasets/panos.npz      kind_train / kind_test: (n, 256, 512, 3) uint8 equirectangular, kinds kitchen living bedroom bathroom
  living-net-eval/viewer/v2/tex/pano_<name>.png   the same pictures for the 3D viewer
run:  python3 living-net-eval/lab/build_panos.py
"""
import os, sys, json, zlib, struct
import numpy as np

SRC = '/app/local/datasets/polyhaven'
HERE = os.path.dirname(os.path.abspath(__file__)); EV = os.path.join(HERE, '..')
OUT_NPZ = os.path.join(EV, 'datasets', 'panos.npz'); OUT_TEX = os.path.join(EV, 'viewer', 'v2', 'tex')
KINDS = {'kitchen': (['blinds', 'glasshouse_interior'], ['kiara_interior']),
         'living': (['lythwood_lounge', 'wooden_lounge', 'anniversary_lounge', 'old_room', 'fireplace'], ['reading_room', 'combination_room']),
         'bedroom': (['hotel_room', 'lythwood_room', 'cabin'], ['relax_inn_seaview_suite']),
         'bathroom': (['bathroom', 'en_suite'], ['modern_bathroom']),
         'playroom': (['empty_play_room'], ['empty_play_room'])}
W, H = 512, 256

def read_hdr(path):
    """Radiance RGBE -> float32 (H, W, 3) linear"""
    b = open(path, 'rb').read(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); res = b[i:j].decode().split(); h, w = int(res[1]), int(res[3])
    d = np.frombuffer(b, np.uint8, offset=j + 1); out = np.zeros((h, w, 4), np.uint8); p = 0
    for y in range(h):
        if d[p] == 2 and d[p + 1] == 2 and (int(d[p + 2]) << 8 | int(d[p + 3])) == w:   # new RLE: per channel
            p += 4
            for c in range(4):
                x = 0
                while x < w:
                    n = int(d[p]); p += 1
                    if n > 128: n -= 128; out[y, x:x + n, c] = d[p]; p += 1; x += n
                    else: out[y, x:x + n, c] = d[p:p + n]; p += n; x += n
        else: out[y] = d[p:p + 4 * w].reshape(w, 4); p += 4 * w
    e = out[..., 3].astype(np.int32); scale = np.where(e > 0, np.ldexp(1.0, e - 136), 0.0).astype(np.float32)
    return out[..., :3].astype(np.float32) * scale[..., None]

def tonemap(img):
    """a simple camera: exposure on the median, Reinhard, sRGB gamma"""
    img = img / np.maximum(1e-6, img.reshape(-1, 3).mean(0)) * img.mean()                      # grey-world white balance (the HDRIs are often warm)
    lum = img.mean(2); m = max(1e-6, float(np.median(lum))); x = img / m * 0.35; x = x / (1 + x)
    return (np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)

def resize(img, w, h):
    H0, W0 = img.shape[:2]; fy, fx = H0 // h, W0 // w
    return img[:fy * h, :fx * w].reshape(h, fy, w, fx, 3).mean((1, 3)).astype(np.float32)

def png(path, a):
    a = np.ascontiguousarray(a, np.uint8); h, w, _ = a.shape; raw = b''.join(b'\x00' + a[i].tobytes() for i in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f: f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))

def main():
    os.makedirs(OUT_TEX, exist_ok=True); A = {}; names = {}
    for kind, (train, test) in KINDS.items():
        for split, lst in (('train', train), ('test', test)):
            ims = []
            for n in lst:
                raw = read_hdr(os.path.join(SRC, n + '.hdr')); im = tonemap(resize(raw, W, H)); ims.append(im); png(os.path.join(OUT_TEX, f'pano_{n}.png'), tonemap(resize(raw, 2 * W, 2 * H)))   # the viewer gets the sharper copy
            A[f'{kind}_{split}'] = np.stack(ims); names[f'{kind}_{split}'] = lst; print(kind, split, A[f'{kind}_{split}'].shape)
    np.savez_compressed(OUT_NPZ, **A); json.dump(names, open(os.path.join(EV, 'datasets', 'panos.json'), 'w'), indent=1)
    print('wrote', OUT_NPZ, os.path.getsize(OUT_NPZ) // 1024, 'KB; names ->', os.path.join(EV, 'datasets', 'panos.json'))

if __name__ == '__main__': main()
