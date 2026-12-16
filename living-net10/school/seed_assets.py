"""
seed_assets.py — real pieces for the whole-life seed (homelife.py, real=True). Built once from living-net-eval/datasets:
  rooms   NYU Depth v2 real photos per room type (kitchen, living room, bedroom, bathroom): the walls and things are covered
          with them, so its eye sees real textures, not paint
  sounds  ESC-50 real recordings for what the things do: water pouring (kettle, tea), water drops + toilet flush (bathroom),
          a clock alarm (phone), a dog, footsteps (its own steps), snoring (bed at night), a door knock, laughing (TV)
  voices  LibriSpeech real voices: three speakers as the family member who carries it, another family member, the TV
Everything is split: 'train' pieces for living, 'test' pieces (other photos, other recordings, ESC fold 1) only for the tests.
Out: living-net-eval/datasets/seed_assets.npz
"""
import os, io, re, tarfile, collections, numpy as np
DS = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets')
ROOM_SCENE = {0: 'kitchen', 1: 'living_room', 2: 'bedroom', 3: 'bathroom'}
KIND_ESC = {'kettle': ['pouring_water'], 'tap': ['water_drops', 'toilet_flush'], 'phone': ['clock_alarm'], 'dog': ['dog'],
            'steps': ['footsteps'], 'bed': ['snoring'], 'door': ['door_wood_knock'], 'tv': ['laughing', 'clapping']}

def build(out=os.path.join(DS, 'seed_assets.npz'), per_room=40, voices=3, utt=30, sec=4.0):
    A = {}
    z = np.load(os.path.join(DS, 'nyu', 'nyu128.npz')); rgb, scene = z['rgb'], z['scene']
    for r, sc in ROOM_SCENE.items():
        idx = np.where(scene == sc)[0]; np.random.default_rng(r).shuffle(idx); k = len(idx) // 4
        A[f'room{r}_train'] = rgb[idx[k:k + per_room]]; A[f'room{r}_test'] = rgb[idx[:min(k, per_room // 2)]]
    e = np.load(os.path.join(DS, 'esc', 'esc50.npz')); snd, lab, fold = e['sound'], e['label'], e['fold']
    for kind, labs in KIND_ESC.items():
        m = np.isin(lab, labs); A[f'snd_{kind}_train'] = snd[m & (fold != 1)]; A[f'snd_{kind}_test'] = snd[m & (fold == 1)]
    import soundfile as sf
    byspk = collections.defaultdict(list)
    with tarfile.open(os.path.join(DS, 'libri', 'dev-clean.tar.gz'), 'r:gz') as tf:
        for m in tf:
            if not m.name.endswith('.flac'): continue
            spk = m.name.split('/')[-3]
            if len(byspk) >= voices + 3 and spk not in byspk: continue
            if len(byspk[spk]) >= utt: continue
            a, sr = sf.read(io.BytesIO(tf.extractfile(m).read()), dtype='int16'); byspk[spk].append(a[:int(sec * sr)])
            if len([s for s in byspk.values() if len(s) >= utt]) >= voices: break
    spks = [s for s in byspk if len(byspk[s]) >= utt][:voices]
    for i, s in enumerate(spks):
        u = byspk[s]; pad = lambda x: np.pad(x, (0, int(sec * 16000) - len(x)))
        A[f'voice{i}_train'] = np.stack([pad(x) for x in u[:utt * 2 // 3]]); A[f'voice{i}_test'] = np.stack([pad(x) for x in u[utt * 2 // 3:]])
    A['voice_speakers'] = np.array(spks)
    np.savez(out, **A); print({k: v.shape for k, v in A.items()}); return out

def load(path=os.path.join(DS, 'seed_assets.npz')):
    return dict(np.load(path)) if os.path.exists(path) else None

if __name__ == '__main__':
    build()
