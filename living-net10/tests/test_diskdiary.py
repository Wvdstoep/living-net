"""test_diskdiary.py — the diary's raw senses on disk (livingnet/diskdiary.py): items come back exactly, memory keeps only the last
days, a save is small and does not copy the diary in memory, a self moved to another folder keeps its diary, old selves still load.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_diskdiary.py"""
import sys, os, shutil, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, torch
from livingnet.net5 import LivingNet5
from livingnet.diskdiary import SpillList, rss_mb, HEAVY

T = tempfile.mkdtemp(); rng = np.random.default_rng(0)
n = LivingNet5(31, d_eye=64, H=32, steps=2, batch=2, talk=True)
d = n.diary; DAYS, PER = 8, 40
for day in range(1, DAYS + 1):
    for t in range(PER):
        d['day'].append(day); d['look'].append(None); d['voices'].append([]); d['cell'].append(0); d['hour'].append(8.0); d['body'].append(None); d['label'].append(-1)
        for k in HEAVY: d.setdefault(k, [])
        d['ir'].append(rng.integers(0, 255, (144, 192), dtype=np.uint8)); d['ir2'].append(None if t % 3 == 0 else rng.integers(0, 255, (144, 192), dtype=np.uint8))
        d['sound'].append(rng.integers(-3000, 3000, (2, 16000), dtype=np.int16)); d['image'].append(torch.rand(3, 32, 32))
keep = {k: [None if x is None else (x.clone() if torch.is_tensor(x) else x.copy()) for x in d[k]] for k in HEAVY}

def same(a, b):
    if a is None or b is None: return a is None and b is None
    return torch.equal(a, b) if torch.is_tensor(a) else np.array_equal(a, b)

# 1. save: everything onto disk, memory keeps only the last 3 days, the self file is small
p = os.path.join(T, 'a', 'self.pt'); os.makedirs(os.path.dirname(p)); n.save_self(p + '.part'); os.replace(p + '.part', p)
assert all(isinstance(d[k], SpillList) for k in HEAVY)
first_kept = next(i for i, x in enumerate(d['day']) if x > DAYS - 3)
assert all(min(d[k].ram) >= first_kept for k in HEAVY if d[k].ram), 'older days must leave memory'
assert os.path.getsize(p) < 3e6, os.path.getsize(p)
assert all(same(d[k][i], keep[k][i]) for k in HEAVY for i in range(len(keep[k])))
# 2. load: the same items, read from disk
g = LivingNet5.load_self(p)
assert all(same(g.diary[k][i], keep[k][i]) for k in HEAVY for i in range(len(keep[k])))
assert all(len(g.diary[k].ram) == 0 for k in HEAVY)
# 3. it lives on: new days append, the next save appends only the new items
sz = os.path.getsize(os.path.join(T, 'a', 'diary', 'sound.bin'))
for t in range(PER):
    g.diary['day'].append(DAYS + 1)
    for k in ('look', 'voices', 'cell', 'hour', 'body', 'label'): g.diary[k].append(None if k in ('look', 'body') else ([] if k == 'voices' else 0))
    g.diary['ir'].append(None); g.diary['ir2'].append(None); g.diary['image'].append(None); g.diary['sound'].append(np.full((2, 16000), t, np.int16))
g.save_self(p + '.part'); os.replace(p + '.part', p)
assert os.path.getsize(os.path.join(T, 'a', 'diary', 'sound.bin')) == sz + PER * 2 * 16000 * 2
h = LivingNet5.load_self(p); assert same(h.diary['sound'][-1], np.full((2, 16000), PER - 1, np.int16)) and same(h.diary['ir'][5], keep['ir'][5])
# 4. moved to another folder (the next stage): its diary goes along as files
q = os.path.join(T, 'b', 'self.pt'); os.makedirs(os.path.dirname(q)); h.save_self(q)
k2 = LivingNet5.load_self(q); assert same(k2.diary['ir'][7], keep['ir'][7]) and same(k2.diary['sound'][-1], np.full((2, 16000), PER - 1, np.int16))
# 5. a self of the old kind (raw senses inside the file) still loads, and its next save moves them to disk
old = os.path.join(T, 'c', 'self.pt'); os.makedirs(os.path.dirname(old)); o = LivingNet5(31, d_eye=64, H=32, steps=2, batch=2)
o.diary['day'] += [1, 1]; o.diary['sound'] = [np.ones((2, 8), np.int16), None]
for k in ('look', 'voices', 'cell', 'hour', 'body', 'label'): o.diary[k] += [None, None]
torch.save({'weights': o.state_dict(), 'V': 31, 'd_eye': 64, 'H': 32, 'alpha': o.alpha, 'age_days': 1, 'nights': 0, 'trained': 0, 'h': o.h, 'shape': {},
            'home': (o.home.x0, o.home.y0, o.home.x0 + o.home.nx * 0.5, o.home.y0 + o.home.ny * 0.5), 'diary': o.diary, 'memory': {}}, old)
r = LivingNet5.load_self(old); assert isinstance(r.diary['sound'], list); r.save_self(old); assert isinstance(r.diary['sound'], SpillList)
assert same(LivingNet5.load_self(old).diary['sound'][0], np.ones((2, 8), np.int16))
# 6. its optimizer's memory is saved and comes back (else every night after a reload starts from nothing)
z = LivingNet5(31, d_eye=64, H=32, steps=2, batch=2); w = next(z.parameters()); w.grad = torch.ones_like(w); z.opt.step()
zp = os.path.join(T, 'z', 'self.pt'); os.makedirs(os.path.dirname(zp)); z.save_self(zp); z2 = LivingNet5.load_self(zp)
assert len(z2.opt.state) == 1 and torch.equal(next(iter(z2.opt.state.values()))['exp_avg'], next(iter(z.opt.state.values()))['exp_avg'])
shutil.rmtree(T); print('test_diskdiary: all ok; memory now', rss_mb()[0], 'MB, peak', rss_mb()[1], 'MB')
