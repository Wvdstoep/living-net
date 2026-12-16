"""
fetch.py — seed and test data for the own eye and ears, fetched slowly in the background (nice 19, network-bound).
  coco     COCO unlabeled2017 (CC BY 4.0 per image owner; Flickr terms): N images, short side -> 128, centre 128 x 128, in
           chunks of 2,000 (coco/chunk_XX.npz, uint8). Rung 2: many different scenes, no labels used.
  epic     EPIC-KITCHENS rgb frame tars (CC BY-NC 4.0: research only), STREAMED: never on disk whole. Frames are offered to
           the LookSampler (about 3 looks/s, on change, foveated): epic/<video>.npz with fovea 128, periphery 64, fix, t.
  dinosay  Orhan & Lake's eye trained on one child's video (MIT), for rung 4 (a comparison, not part of our net).
  libri    LibriSpeech dev-clean (CC BY 4.0): speech, for the ears (raw waveforms, 16 kHz).
  cvcl     Vong et al. 2024 baby model (MIT): eye + words learned from one child's video, the yardstick for word learning.
  esc      ESC-50 (CC BY-NC): 2,000 household and world sounds (dog, door knock, kettle, crying baby ...), raw 16 kHz.
  nyu      NYU Depth v2 labelled (research use): 1,449 moments in real homes as colour + depth + room, 128 px.
  ego      Charades-Ego (non-commercial research): people in their own homes, filmed from their own eyes AND from outside,
           WITH SOUND. Streamed: per video the looks (LookSampler) + raw sound 16 kHz together, so sight and sound are one moment.
All of it is for seeding and testing the ONE network (living-net); none of it replaces the family's own recordings.
Usage: python3 fetch.py coco 20000 | epic | dinosay | libri | all
"""
import sys, os, io, json, time, zipfile, tarfile, urllib.request, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'living-net'))
from livingnet.looks import LookSampler

UA = {'User-Agent': 'living-net-research/0.1'}
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def get(url, timeout=60): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)
def free_gb(): s = os.statvfs(HERE); return s.f_bavail * s.f_frsize / 1e9

def square(img, n):
    w, h = img.size; s = n / min(w, h); img = img.resize((max(n, round(w * s)), max(n, round(h * s))), Image.BILINEAR, reducing_gap=2.0)
    w, h = img.size; l, t = (w - n) // 2, (h - n) // 2; return np.asarray(img.crop((l, t, l + n, t + n)).convert('RGB'))

def coco(n=20000, size=128, chunk=2000):
    d = os.path.join(HERE, 'coco'); os.makedirs(d, exist_ok=True)
    lst = os.path.join(d, 'files.json')
    if not os.path.exists(lst):
        z = zipfile.ZipFile(io.BytesIO(get('http://images.cocodataset.org/annotations/image_info_unlabeled2017.zip').read()))
        info = json.load(z.open([m for m in z.namelist() if m.endswith('.json')][0]))
        files = sorted(im['file_name'] for im in info['images']); np.random.default_rng(0).shuffle(files); json.dump(files, open(lst, 'w'))
    files = json.load(open(lst))[:n]
    for c in range(0, n, chunk):
        out = os.path.join(d, f'chunk_{c // chunk:02d}.npz')
        if os.path.exists(out): continue
        if free_gb() < 3: log('coco: stop, disk below 3 GB'); return
        from concurrent.futures import ThreadPoolExecutor
        def one(f):
            for tr in range(3):
                try: return f, square(Image.open(io.BytesIO(get('http://images.cocodataset.org/unlabeled2017/' + f).read())), size)
                except Exception: time.sleep(2 * (tr + 1))
            return f, None
        with ThreadPoolExecutor(8) as ex: got = [g for g in ex.map(one, files[c:c + chunk]) if g[1] is not None]
        imgs, names = [g[1] for g in got], [g[0] for g in got]
        np.savez(out, images=np.stack(imgs), names=np.array(names)); log('coco', out, len(imgs))

EPIC = [('P01_01', 'https://data.bris.ac.uk/datasets/3h91syskeag572hl6tvuovwv4d/frames_rgb_flow/rgb/train/P01/P01_01.tar', 60),
        ('P01_101', 'https://data.bris.ac.uk/datasets/2g1n6qdydwa9u22shpxqzp0t8m/P01/rgb_frames/P01_101.tar', 50)]

def epic(every=6):
    d = os.path.join(HERE, 'epic'); os.makedirs(d, exist_ok=True)
    for vid, url, fps in EPIC:
        out = os.path.join(d, vid + '.npz')
        if os.path.exists(out): continue
        s = LookSampler(fovea_px=64, periphery_px=32); keep = {'fovea': [], 'periphery': [], 'fix': [], 't': [], 'why': []}; seen = 0; small = []
        with tarfile.open(fileobj=get(url, 120), mode='r|*') as tf:                # streamed: one frame at a time
            for m in tf:
                if not m.isfile() or not m.name.endswith('.jpg'): continue
                k = int(''.join(ch for ch in os.path.basename(m.name) if ch.isdigit()) or 0); seen += 1
                if k % every: continue                                               # 60 fps -> 10 offered/s; the sampler keeps <= 3/s
                img = Image.open(tf.extractfile(m)); img.draft('RGB', (img.size[0] // 4, img.size[1] // 4))
                small.append((k, np.asarray(img.convert('RGB').resize((160, 90)))))  # the archive is not in time order: keep, sort, then look
                if seen % 20000 == 0: log(vid, 'frames', seen)
        small.sort(key=lambda x: x[0])
        for k, im in small:
            l = s.offer(k / fps, im)
            if l:
                for key in keep: keep[key].append(l[key])
        np.savez(out, **{k: np.array(v) for k, v in keep.items()}); log('epic', vid, 'frames', seen, 'looks', len(keep['t']))

def download(url, path, tries=30):
    """resumes after a broken connection (HTTP Range) and checks the full size before it counts as saved"""
    if os.path.exists(path): return
    tmp = path + '.part'
    for k in range(tries):
        have = os.path.getsize(tmp) if os.path.exists(tmp) else 0
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={**UA, 'Range': f'bytes={have}-'}), timeout=120)
            total = int(r.headers.get('Content-Range', '/0').split('/')[-1] or 0) or int(r.headers.get('Content-Length') or 0)
            if r.status == 200: have = 0                                    # the server ignored the range: start again
            with open(tmp, 'ab' if have else 'wb') as f:
                while (b := r.read(1 << 20)): f.write(b)
            if not total or os.path.getsize(tmp) >= total: os.rename(tmp, path); log('saved', path, os.path.getsize(path) // 1e6, 'MB'); return
        except Exception as e: log('download retry', k, os.path.basename(path), os.path.getsize(tmp) // 1e6 if os.path.exists(tmp) else 0, 'MB', repr(e)[:80]); time.sleep(min(60, 5 * (k + 1)))
    raise IOError('download failed ' + url)

def cvcl(): os.makedirs(os.path.join(HERE, 'models'), exist_ok=True); download('https://huggingface.co/wkvong/cvcl_s_dino_resnext50_embedding/resolve/main/cvcl_s_dino_resnext50_embedding.ckpt', os.path.join(HERE, 'models', 'cvcl_s_dino_resnext50_embedding.ckpt'))

def to16k(data, sr):
    import av
    if data.ndim > 1: data = data.mean(1)
    n = int(len(data) * 16000 / sr); return np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data)

def esc():
    import soundfile as sf
    d = os.path.join(HERE, 'esc'); os.makedirs(d, exist_ok=True); out = os.path.join(d, 'esc50.npz')
    if os.path.exists(out): return
    z = os.path.join(d, 'esc.zip'); download('https://github.com/karoldvl/ESC-50/archive/master.zip', z); zf = zipfile.ZipFile(z)
    meta = [l.split(',') for l in zf.read([n for n in zf.namelist() if n.endswith('meta/esc50.csv')][0]).decode().strip().split('\n')[1:]]
    wav = {os.path.basename(n): n for n in zf.namelist() if n.endswith('.wav')}; snd, lab, fold = [], [], []
    for m in meta:
        a, sr = sf.read(io.BytesIO(zf.read(wav[m[0]])), dtype='float32'); snd.append((np.clip(to16k(a, sr), -1, 1) * 32767).astype(np.int16)); lab.append(m[3]); fold.append(int(m[1]))
    np.savez(out, sound=np.stack(snd), label=np.array(lab), fold=np.array(fold)); os.remove(z); log('esc', len(snd))

def nyu(size=128):
    import h5py
    d = os.path.join(HERE, 'nyu'); os.makedirs(d, exist_ok=True); out = os.path.join(d, 'nyu128.npz')
    if os.path.exists(out): return
    if free_gb() < 6: log('nyu: skip, needs 3 GB free for a while'); return
    m = os.path.join(d, 'nyu.mat'); download('http://horatio.cs.nyu.edu/mit/silberman/nyu_depth_v2/nyu_depth_v2_labeled.mat', m)
    f = h5py.File(m, 'r'); rgb, dep = f['images'], f['depths']; scenes = [''.join(map(chr, f[r][:].ravel())) for r in f['sceneTypes'][0]]
    R, D = [], []
    for i in range(rgb.shape[0]):
        im = Image.fromarray(np.ascontiguousarray(rgb[i].transpose(2, 1, 0))); R.append(square(im, size))
        dp = Image.fromarray(dep[i].T.astype(np.float32)); w, h = dp.size; s_ = size / min(w, h); dp = dp.resize((round(w * s_), round(h * s_)), Image.NEAREST)
        w, h = dp.size; l, t = (w - size) // 2, (h - size) // 2; D.append(np.asarray(dp.crop((l, t, l + size, t + size))).astype(np.float16))
    np.savez(out, rgb=np.stack(R), depth_m=np.stack(D), scene=np.array(scenes)); f.close(); os.remove(m); log('nyu', len(R))

def ego(max_videos=600, every=3):
    import av
    d = os.path.join(HERE, 'ego'); os.makedirs(d, exist_ok=True); done = set(os.listdir(d)); n = len(done)
    url = 'https://ai2-public-datasets.s3-us-west-2.amazonaws.com/charades/CharadesEgo_v1.tar'
    with tarfile.open(fileobj=get(url, 120), mode='r|*') as tf:
        for m in tf:
            if n >= max_videos: break
            if not m.isfile() or not m.name.endswith('.mp4'): continue
            vid = os.path.basename(m.name)[:-4]
            if vid + '.npz' in done: continue
            if free_gb() < 3: log('ego: stop, disk below 3 GB'); break
            try:
                c = av.open(io.BytesIO(tf.extractfile(m).read())); s = LookSampler(fovea_px=64, periphery_px=32); keep = {'fovea': [], 'periphery': [], 'fix': [], 't': [], 'why': []}; snd = []
                rs = av.AudioResampler(format='s16', layout='mono', rate=16000); vs = c.streams.video[0]; k = 0
                for pkt in c.demux():
                    for fr in pkt.decode():
                        if isinstance(fr, av.AudioFrame):
                            for o in rs.resample(fr): snd.append(o.to_ndarray().ravel())
                        elif isinstance(fr, av.VideoFrame):
                            k += 1
                            if k % every: continue
                            l = s.offer(float(fr.time or 0), fr.to_ndarray(format='rgb24', width=fr.width // 2, height=fr.height // 2))
                            if l:
                                for key in keep: keep[key].append(l[key])
                np.savez(os.path.join(d, vid + '.npz'), sound=np.concatenate(snd) if snd else np.zeros(0, np.int16), **{kk: np.array(v) for kk, v in keep.items()}); n += 1
                if n % 25 == 0: log('ego', n, vid, 'looks', len(keep['t']), 'sound s', round(sum(map(len, snd)) / 16000, 1))
            except Exception as e: log('ego skip', vid, repr(e)[:120])
    log('ego videos', n)

SPEECH_WORDS = ('dog', 'bed', 'on', 'off', 'go', 'stop', 'left', 'right', 'yes', 'no', 'house', 'up', 'down')

def speech(per_word=400):
    """Google Speech Commands v0.02 (CC BY 4.0): real spoken single words by thousands of people, streamed; only the home's
    words are kept, 1 s at 16 kHz; a speaker is either train or test (by the hash in the file name), never both"""
    import soundfile as sf
    d = os.path.join(HERE, 'speech'); os.makedirs(d, exist_ok=True); out = os.path.join(d, 'words.npz')
    if os.path.exists(out): return
    keep = {w: [] for w in SPEECH_WORDS}; spk = {w: [] for w in SPEECH_WORDS}
    url = 'https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_v0.02.tar.gz'
    with tarfile.open(fileobj=get(url, 120), mode='r|gz') as tf:
        for m in tf:
            parts = m.name.split('/')
            if not m.isfile() or len(parts) < 2 or not m.name.endswith('.wav'): continue
            w = parts[-2]
            if w not in keep or len(keep[w]) >= per_word: continue
            a, sr = sf.read(io.BytesIO(tf.extractfile(m).read()), dtype='int16'); a = np.pad(a[:16000], (0, max(0, 16000 - len(a))))
            keep[w].append(a); spk[w].append(parts[-1].split('_')[0])
            if all(len(v) >= per_word for v in keep.values()): break
    A = {}
    for w in SPEECH_WORDS:
        if not keep[w]: continue
        test = np.array([int(x, 16) % 5 == 0 for x in spk[w]]); X = np.stack(keep[w])
        A[f'{w}_train'], A[f'{w}_test'] = X[~test], X[test]
    np.savez(out, **A); log('speech', {k: v.shape[0] for k, v in A.items()})

def dinosay(): os.makedirs(os.path.join(HERE, 'models'), exist_ok=True); download('https://huggingface.co/eminorhan/dino_say_vitb14/resolve/main/dino_say_vitb14.pth', os.path.join(HERE, 'models', 'dino_say_vitb14.pth'))
def libri(): os.makedirs(os.path.join(HERE, 'libri'), exist_ok=True); download('https://openslr.trmal.net/resources/12/dev-clean.tar.gz' if os.environ.get('LIBRI_MIRROR') else 'https://www.openslr.org/resources/12/dev-clean.tar.gz', os.path.join(HERE, 'libri', 'dev-clean.tar.gz'))

if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'; log('start', what, 'free GB', round(free_gb(), 1))
    for name, f in [('speech', speech), ('dinosay', dinosay), ('cvcl', cvcl), ('libri', libri), ('esc', esc), ('nyu', nyu), ('ego', ego), ('epic', epic), ('coco', lambda: coco(int(sys.argv[2]) if len(sys.argv) > 2 else 20000))]:
        if what in (name, 'all'):
            try: f()
            except Exception as e: log(name, 'FAILED', repr(e))
    log('fetch done', 'free GB', round(free_gb(), 1))
