"""
real_days.py — stage 3 of the curriculum: the SAME self (one file) lives through real recorded days of other people.
Charades-Ego (600 real first-person videos, their own looks + their own sound) and EPIC-Kitchens (looks only) are fed
moment by moment into the network: its own eye on the fovea of each look, its own two ears on the sound at that moment.
Nobody names anything, no body sense, no clock (unknown): it can only learn how the world looks and sounds together.
Every 'day' is a batch of videos, then it sleeps (with rollback if it got worse).

Test: sight <-> sound pairing on videos it never lived (held out): hearing 0.5 s of a video, which of two looks does it
expect - the look of that same moment, or a look of another video? (chance 0.5). Plus the life battery (run_life.battery)
so we see whether living real days kept or broke what it knew at home.
Usage: python3 school/real_days.py --init_self X/self.pt --days 10 --out DIR [--profile gemini]
"""
import sys, os, glob, json, time, argparse, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5
from school import soundworld as sw

DS = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets')
WIN = 8000                                                              # 0.5 s of sound at 16 kHz, like a home moment

def videos(split):
    fs = sorted(glob.glob(os.path.join(DS, 'ego', '*.npz')))
    test = [f for f in fs if sum(map(ord, os.path.basename(f)[:5])) % 10 == 0]   # whole videos (and their EGO twin) held out
    return test if split == 'test' else [f for f in fs if f not in test]

def moments(f, max_n=60):
    z = np.load(f); snd = z['sound'] if 'sound' in z.files else None; out = []
    for i in range(min(len(z['t']), max_n)):
        s = None
        if snd is not None:
            j = int(z['t'][i] * sw.SR) - WIN // 2; j = min(max(0, j), max(0, len(snd) - WIN)); c = snd[j:j + WIN]
            if len(c) == WIN: s = sw.at(c.astype(np.int16), 0.7, 0.0)
        out.append({'image': z['fovea'][i], 'sound': s})
    return out

@torch.no_grad()
def pairing(net, n_videos=40, per=4, seed=3):
    rng = np.random.default_rng(seed); fs = videos('test')[:n_videos]; S, Lk = [], []
    for f in fs:
        ms = [m for m in moments(f) if m['sound'] is not None and np.abs(m['sound']).mean() > 50]
        for m in [ms[i] for i in rng.choice(len(ms), min(per, len(ms)), replace=False)] if ms else []:
            S.append(m['sound']); Lk.append(F.normalize(net.eyes.see(m['image'][None]).mean(1), dim=1)[0])
    exp = torch.cat([net.from_sound(S[i:i + 16])[1] for i in range(0, len(S), 16)]); exp = F.normalize(exp, dim=1); Lk = torch.stack(Lk)
    sim = exp @ Lk.T; ok = []
    for i in range(len(S)):
        j = int(rng.integers(len(S)))
        while j == i: j = int(rng.integers(len(S)))
        ok.append(float(sim[i, i] > sim[i, j]))
    return round(float(np.mean(ok)), 3), len(S)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--init_self', required=True); ap.add_argument('--days', type=int, default=10); ap.add_argument('--per_day', type=int, default=40)
    ap.add_argument('--out', required=True); ap.add_argument('--steps', type=int, default=25); ap.add_argument('--seed', type=int, default=1); ap.add_argument('--profile', default='gemini')
    ap.add_argument('--battery', action='store_true', help='also run the home battery at the end (did it keep what it knew?)'); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); torch.set_num_threads(int(os.environ.get('THREADS', '1'))); rng = np.random.default_rng(a.seed)
    net = LivingNet5.load_self(a.init_self, steps=a.steps, batch=16, seed=a.seed); log = {'from': a.init_self, 'days': [], 'tests': []}; T0 = time.time()
    r = {'day': net.age_days, 'stage': 'before'}; r['pairing'], r['n'] = pairing(net); log['tests'].append(r); print('TEST', r, flush=True)
    train = videos('train'); born = net.age_days
    for day in range(born + 1, born + a.days + 1):
        net.new_day(); net.mem.day = day; n = 0
        for f in rng.choice(train, a.per_day, replace=False):
            net.new_day()                                               # another person's day: its state starts fresh
            for m in moments(f): net.tick(image=m['image'], sound=m['sound'], hour=None); n += 1
        st = net.sleep(); log['days'].append({'day': day, 'moments': n, 'night': st.get('night'), 'sharper': st.get('sharper'), 'min': round((time.time() - T0) / 60, 1)}); print(log['days'][-1], flush=True)
        json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
    r = {'day': net.age_days, 'stage': 'after'}; r['pairing'], r['n'] = pairing(net)
    if a.battery:
        from school import run_life; run_life.IRW = 192; r.update(run_life.battery(net, a.profile == 'gemini', a.profile, real=True))
    log['tests'].append(r); print('TEST', json.dumps(r), flush=True)
    json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1); net.save_self(os.path.join(a.out, 'self.pt'))
    print('real days done', round((time.time() - T0) / 60, 1), 'min', flush=True)
