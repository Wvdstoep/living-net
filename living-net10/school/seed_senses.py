"""
seed_senses.py — the senses' seed: the network's OWN eye and ears learn from all the seed datasets at once, without labels,
before (and later between) the lived days, so the life does not start from zero (like a newborn whose eyes and ears already
work a little). The eye grows sharper by itself (looks.Acuity: 32 -> 48 -> 64 px when learning stops improving).
  eye   COCO scenes, Charades-Ego looks (people's own view of their homes), EPIC-KITCHENS looks, NYU real rooms
  ears  ESC-50 sounds (fold 1 held back), Charades-Ego home sound, LibriSpeech voices, Speech Commands spoken words
Yardsticks it never learns from: NYU room type of held-back photos (nearest neighbour, 4 kinds) for the eye; ESC-50 fold 1
(50 kinds) for the ears. Out: living-net-eval/seed/eye.pt, ear.pt, log.json
Usage: python3 school/seed_senses.py --minutes 90
"""
import sys, os, glob, time, json, argparse, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.eye import Eye, learn_step as eye_step
from livingnet.ear import Ear, learn_step as ear_step, _wave
from livingnet.looks import Acuity
DS = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets')
HELD = lambda f: sum(map(ord, os.path.basename(f)[:5])) % 10 == 0     # Charades videos real_days.py keeps for its test
ROOMS = ('kitchen', 'living_room', 'bedroom', 'bathroom')

def eye_sources():
    S = {}
    ch = sorted(glob.glob(os.path.join(DS, 'coco', 'chunk_*.npz')))
    if ch: S['coco'] = np.concatenate([np.load(c)['images'] for c in ch])
    for name, pat in (('ego', 'ego/*.npz'), ('epic', 'epic/*.npz')):
        fs = [f for f in sorted(glob.glob(os.path.join(DS, pat))) if name != 'ego' or not HELD(f)]
        if fs: S[name] = np.concatenate([np.load(f)['fovea'] for f in fs if len(np.load(f)['t'])])
    z = np.load(os.path.join(DS, 'nyu', 'nyu128.npz')); held = np.arange(len(z['rgb'])) % 5 == 0
    S['nyu'] = z['rgb'][~held]; test = (z['rgb'][held], z['scene'][held])
    return S, test

def ear_sources():
    S = {}; e = np.load(os.path.join(DS, 'esc', 'esc50.npz')); S['esc'] = list(e['sound'][e['fold'] != 1]); test = (e['sound'][e['fold'] == 1], e['label'][e['fold'] == 1])
    ego = []
    for f in sorted(glob.glob(os.path.join(DS, 'ego', '*.npz'))):
        if HELD(f): continue
        s = np.load(f)['sound']; ego += [s[j:j + 32000] for j in range(0, len(s) - 32000, 32000)]
    if ego: S['ego'] = ego
    a = os.path.join(DS, 'seed_assets.npz')
    if os.path.exists(a):
        A = np.load(a); S['voices'] = [u for k in A.files if k.startswith('voice') and k.endswith('_train') for u in A[k]]
    sp = os.path.join(DS, 'speech', 'words.npz')
    if os.path.exists(sp):
        Z = np.load(sp); S['words'] = [u for k in Z.files if k.endswith('_train') for u in Z[k]]
    return S, test

def nn_acc(z, lab):
    z = F.normalize(z - z.mean(0), dim=1); S = z @ z.T; S.fill_diagonal_(-9); y = torch.as_tensor(np.unique(lab, return_inverse=True)[1])
    return float((y[S.argmax(1)] == y).float().mean())

@torch.no_grad()
def eye_test(eye, test):
    ims, sc = test; m = np.isin(sc, ROOMS); ims, sc = ims[m], sc[m]
    z = torch.cat([eye.see(ims[i:i + 64]).mean(1) for i in range(0, len(ims), 64)]); return nn_acc(z, sc), len(sc)

@torch.no_grad()
def ear_test(ear, test):
    ear.eval(); z = torch.cat([ear.content([_wave(x) for x in test[0][i:i + 50]]) for i in range(0, len(test[0]), 50)]); ear.train(); return nn_acc(z, test[1])

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=90); ap.add_argument('--out', default=os.path.join(DS, '..', 'seed')); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); torch.manual_seed(0); torch.set_num_threads(int(os.environ.get('THREADS', '1'))); rng = np.random.default_rng(0); g = torch.Generator().manual_seed(0)
    ES, etest = eye_sources(); AS, atest = ear_sources(); acu = Acuity(window=150, min_steps=300)
    eye = Eye(size=acu.size); ear = Ear(); eo = torch.optim.AdamW(eye.parameters(), 1e-3, weight_decay=1e-4); ao = torch.optim.AdamW(ear.parameters(), 1e-3, weight_decay=0.01)
    rooms_raw = nn_acc(torch.as_tensor(etest[0][np.isin(etest[1], ROOMS)].reshape(-1, 128 * 128 * 3)[:, ::97].astype(np.float32)), etest[1][np.isin(etest[1], ROOMS)])
    log = {'eyeSources': {k: len(v) for k, v in ES.items()}, 'earSources': {k: len(v) for k, v in AS.items()},
           'eyeYardstick': 'NYU room type of held-back photos, nearest neighbour', 'roomsRawPixels': round(rooms_raw, 3),
           'roomsUntrainedEye': round(eye_test(eye, etest)[0], 3), 'escUntrainedEar': round(ear_test(ear, atest), 3), 'escChance': 0.02, 'curve': []}
    print(json.dumps({k: v for k, v in log.items() if k != 'curve'}), flush=True); t0 = time.time(); step = 0
    ek, ak = list(ES), list(AS)
    while time.time() - t0 < a.minutes * 60:
        src = ek[step % len(ek)]; X = ES[src]; idx = rng.integers(0, len(X), 32); el, _ = eye_step(eye, eo, X[idx], g)
        if acu.step(el): eye.sharpen(acu.size); print('sharper', acu.size, 'at step', step, flush=True)
        src = ak[step % len(ak)]; Y = AS[src]; idx = rng.integers(0, len(Y), 32); al = ear_step(ear, ao, [Y[i] for i in idx], g)
        step += 1
        if step % 300 == 0:
            r = {'step': step, 'min': round((time.time() - t0) / 60, 1), 'eyeSize': eye.size, 'eyeLoss': round(el, 2), 'earLoss': round(al, 2),
                 'rooms': round(eye_test(eye, etest)[0], 3), 'esc': round(ear_test(ear, atest), 3)}; log['curve'].append(r); print(r, flush=True)
            torch.save({'eye': eye.state_dict(), 'size': eye.size, 'acuity': acu.state()}, os.path.join(a.out, 'eye.pt')); torch.save(ear.state_dict(), os.path.join(a.out, 'ear.pt'))
            json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
    torch.save({'eye': eye.state_dict(), 'size': eye.size, 'acuity': acu.state()}, os.path.join(a.out, 'eye.pt')); torch.save(ear.state_dict(), os.path.join(a.out, 'ear.pt'))
    log['final'] = {'rooms': eye_test(eye, etest)[0], 'esc': ear_test(ear, atest), 'eyeSize': eye.size, 'steps': step}; json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
    print('seed done', json.dumps(log['final']), flush=True)
