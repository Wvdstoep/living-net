"""
run_net5.py — N5 lives a childhood and then a home, as ONE network from start to end:
  1. the school: 220 days (real COCO photos through the born eyes, real CHILDES parent speech) — as N1 and N3
  2. the home (school/homeworld.py): rooms, places, hours and routines, the same real looks and speech, things that move
Scored against the truth it never sees, on photos it never saw; weights alone vs memory alone vs both; the self is one file.
usage: python school/run_net5.py <days dir> <prep dir> <out dir> [--seed 1] [--school 220] [--home 60] [--alpha 0.25]
(prep dir = the output of school/prepare2.py: grids.npz + meta2.json)
"""
import sys, os, json, random, collections, time, argparse
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from livingnet.net5 import LivingNet5, Home
from homeworld import HomeWorld
ap = argparse.ArgumentParser(); ap.add_argument('days_dir'); ap.add_argument('prep'); ap.add_argument('out')
ap.add_argument('--seed', type=int, default=1); ap.add_argument('--school', type=int, default=220); ap.add_argument('--home', type=int, default=60)
ap.add_argument('--alpha', type=float, default=0.25); ap.add_argument('--every', type=int, default=20); ap.add_argument('--steps', type=int, default=60); ap.add_argument('--grids', default='grids.npz')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
torch.set_num_threads(int(os.environ.get('THREADS', '1')))
rnd = random.Random(a.seed); torch.manual_seed(a.seed)
T0 = time.time(); log = lambda *x: print(f'[{time.time() - T0:5.0f}s]', *x, flush=True)

# ---------- the school's data (as run_concepts) ----------
z = np.load(a.grids if os.path.isabs(a.grids) or os.path.exists(a.grids) else os.path.join(a.prep, a.grids)); FI = {f: i for i, f in enumerate(z['files'])}; GR = torch.from_numpy(z['grids'].astype(np.float32))
meta = json.load(open(os.path.join(a.prep, 'meta2.json'))); TESTF = set(meta['test'])
ids = sorted(d for d in os.listdir(a.days_dir) if d.startswith('day-')); days = [json.load(open(os.path.join(a.days_dir, d, 'day.json'))) for d in ids]
cnt = collections.Counter()
for day in days:
    for ws in day['say'].values():
        for u in ws: cnt.update(u.split())
    for e in day['events']:
        if e.get('ambient'): cnt.update(e['ambient'].split())
vocab = [w for w, _ in cnt.most_common(4000)]; W = {w: i for i, w in enumerate(vocab)}; V = len(vocab)
CX = torch.tensor([(i % 8 + 0.5) / 8 for i in range(64)]); CY = torch.tensor([(i // 8 + 0.5) / 8 for i in range(64)])
def gazes(tokens, n=3):
    sal = (tokens - tokens.mean(0)).norm(dim=1); sal = (sal - sal.mean()) / (sal.std() + 1e-6); inhib = torch.zeros(64); out = []
    for _ in range(n):
        att = torch.softmax(2.6 * sal - 6.0 * inhib, 0); out.append((att, att @ tokens)); inhib = (inhib + att * 64).clamp(max=4.0)
    return out
def under(att, truth):
    best, bm = None, 0.35
    for j, g in enumerate(truth):
        x, y, w, h = g['box']; m = float(att[(CX >= x) & (CX <= x + w) & (CY >= y) & (CY <= y + h)].sum())
        if m >= bm: best, bm = j, m
    return best
# every look that lands on a thing: the school test (never-shown photos) and the home's pools of looks per kind
TL, TN = [], []; POOL = {'train': collections.defaultdict(list), 'test': collections.defaultdict(list)}
for f in sorted(FI):
    truth = meta['truth'].get(f) if isinstance(meta.get('truth'), dict) else None
    if not truth: continue
    for att, look in gazes(GR[FI[f]]):
        j = under(att, truth)
        if j is None: continue
        name = truth[j]['name']
        if name not in W: continue
        if f in TESTF: TL.append(look); TN.append(name); POOL['test'][name].append(look)
        else: POOL['train'][name].append(look)
TL = torch.stack(TL); log('vocab', V, 'school test looks', len(TL))
quiz = random.Random(7); QUIZ = []
for i, n in enumerate(TN):
    others = [j for j in range(len(TN)) if TN[j] != n]; QUIZ.append([i] + quiz.sample(others, 3))

net = LivingNet5(V, d_eye=GR.shape[2], alpha=a.alpha, seed=a.seed, home=Home(), steps=a.steps); heard = {}
def ci(v):
    v = np.array(v, float); b = np.random.default_rng(0).choice(v, (1000, len(v))).mean(1); return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3)]
def school_score():
    out = {}
    for use in ('weights', 'memory', 'both'):
        S = net.name_scores(TL, use); t5 = S.topk(5, 1).indices
        out[f'names_{use}'] = ci([int(t5[i, 0] == W[TN[i]]) for i in range(len(TN))]); out[f'names5_{use}'] = ci([int(W[TN[i]] in t5[i]) for i in range(len(TN))])
    und, und_w = [], []
    for i, n in enumerate(TN):
        if n not in heard: continue
        s = net.mem.understands(W[n], TL[QUIZ[i]])
        if s is not None: und.append(int(int(s.argmax()) == 0))
        und_w.append(int(int(net.name_scores(TL[QUIZ[i]], 'weights')[:, W[n]].argmax()) == 0))   # eyes closed, from the weights
    out['understands_memory'] = ci(und) if und else [0, 0, 0]; out['understands_weights'] = ci(und_w) if und_w else [0, 0, 0]
    return out

res = {'args': vars(a), 'vocab': V, 'school_test_looks': len(TL), 'school': [], 'home': []}
# ---------- phase 1: the school ----------
for di, day in enumerate(days[:a.school]):
    net.mem.day = di; allowed = set(day['vocab'])
    for e in sorted(day['events'], key=lambda e: e['t']):
        if e.get('ambient'): net.hear([W[w] for w in e['ambient'].split() if w in W]); continue
        f = e.get('file')
        if not f or f not in FI or f in TESTF: continue
        named = set()
        for att, look in gazes(GR[FI[f]]):
            j = under(att, e['truth']); name = e['truth'][j]['name'] if j is not None else None; words = None
            if name is not None and name in allowed and day['say'].get(name) and name not in named and len(named) < 2:
                said = rnd.choice(day['say'][name]); named.add(name); words = [W[w] for w in said.split() if w in W]
                if name in said.split(): heard.setdefault(name, day['n'])
            net.tick(look, words, None, 12.0)
    st = net.sleep()
    if (di + 1) % a.every == 0 or di + 1 == a.school:
        row = {'day': day['n'], 'ageMonths': day['ageMonths'], **st, **school_score(), 'nights': dict(net.nights)}; res['school'].append(row)
        log('school day', day['n'], {k: (v[0] if isinstance(v, list) else v) for k, v in row.items() if k.startswith(('names', 'underst'))}, net.nights)
        json.dump(res, open(os.path.join(a.out, 'results.json'), 'w'))
net.save_self(os.path.join(a.out, 'self-after-school.pt')); log('self saved after school')

# ---------- phase 2: the home ----------
world = HomeWorld(seed=a.seed, kinds=[k for k in POOL['train'] if len(POOL['train'][k]) >= 5 and k in W])
log('home things', [(t['kind'], t['home']) for t in world.things])
SAY = collections.defaultdict(list)                                     # what the school's parents said about each kind
for day in days:
    for k, us in day['say'].items(): SAY[k].extend(us)
CELLS = {}
def here(room, h, use):
    """what it expects in a room at an hour: the mean over the room's cells (it stood in many of them, never all)"""
    if room not in CELLS: CELLS[room] = [c for c in range(net.home.n) if world.room_at(*net.home.centre(c)) == room]
    return torch.stack([net.usual_here(c, h, use) for c in CELLS[room]]).mean(0)
def home_score(test_days=4):
    """the truth it never saw: where, routine, surprise; weights alone vs memory alone vs a baseline"""
    out = {}; known = [t for t in world.things if t['kind'] in heard]; hours = [8, 10, 14, 19]; out['known_things'] = len(known)
    for use in ('weights', 'memory'):
        ok = []
        for t in known:
            for h in hours:
                c = net.where_is(W[t['kind']], h, use); ok.append(int(c is not None and world.room_at(*net.home.centre(c)) == world.usual_room(t, h)))
        out[f'where_{use}'] = ci(ok) if ok else [0, 0, 0]
    most = world.most_room(); out['where_baseline_mostRoom'] = ci([int(world.usual_room(t, h) == most) for t in known for h in hours]) if known else [0, 0, 0]
    # routine: in each room at each hour, are the things truly there among its top expectations (of the known kinds)?
    for use in ('weights', 'memory'):
        rec = []
        for room in world.rooms:
            for h in hours:
                there = {t['kind'] for t in known if world.usual_room(t, h) == room}
                if not there: continue
                p = here(room, h, use); cand = torch.tensor([W[t['kind']] for t in known]); top = cand[p[cand].topk(min(len(there), len(cand))).indices].tolist()
                rec.append(len(there & {vocab[x] for x in top}) / len(there))
        out[f'routine_{use}'] = ci(rec) if rec else [0, 0, 0]
    # surprise: on test days a thing is moved. In its usual room at that hour, does it expect the missing thing more than
    # things that do not belong there then? (AUC; 0.5 = it does not know what belongs here)
    for use in ('weights', 'memory'):
        pos_s, neg_s = [], []
        for k in range(test_days):
            for mv in world.day(100000 + k, force_move=True)['moves']:
                t = next((t for t in known if t['name'] == mv['thing']), None)
                if t is None: continue
                for h in range(mv['from'], mv['to']):
                    room = world.usual_room(t, h); p = here(room, h + 0.5, use)
                    pos_s.append(float(p[W[t['kind']]])); neg_s += [float(p[W[o['kind']]]) for o in known if world.usual_room(o, h) != room]
        if pos_s and neg_s:
            P, Nn = np.array(pos_s), np.array(neg_s); out[f'surprise_auc_{use}'] = round(float((P[:, None] > Nn[None]).mean() + 0.5 * (P[:, None] == Nn[None]).mean()), 3); out[f'surprise_cases_{use}'] = len(pos_s)
    return out

surp = {'moved': [], 'usual': []}                                       # the day's own surprise (Tick.surprise), last 10 home days
for hd in range(a.home):
    net.mem.day = a.school + hd; wd = world.day(hd); moved = {(m['thing'], m['room']) for m in wd['moves']}
    amb = [e['ambient'] for e in days[min(len(days) - 1, 100 + hd)]['events'] if e.get('ambient')]
    for tick in wd['ticks']:
        for s in tick['sees']:
            look = rnd.choice(POOL['train'][s['kind']]); words = None
            if s['named'] and SAY.get(s['kind']):
                said = rnd.choice(SAY[s['kind']]); words = [W[w] for w in said.split() if w in W]
                if s['kind'] in said.split(): heard.setdefault(s['kind'], a.school + hd)
            out = net.tick(look, words, tick['pos'], tick['hour'])
            if hd >= a.home - 10: surp['moved' if (s['name'], tick['room']) in moved else 'usual'].append(out.surprise)
        if tick['ambient'] and amb: net.hear([W[w] for w in rnd.choice(amb).split() if w in W])
    st = net.sleep()
    if (hd + 1) % 10 == 0 or hd + 1 == a.home:
        row = {'homeDay': hd + 1, **st, **home_score(), **school_score(), 'nights': dict(net.nights)}; res['home'].append(row)
        log('home day', hd + 1, {k: (v[0] if isinstance(v, list) else v) for k, v in row.items() if k.startswith(('where', 'routine', 'surprise', 'names_w', 'names_b', 'known'))})
        json.dump(res, open(os.path.join(a.out, 'results.json'), 'w'))
res['tickSurprise'] = {k: [round(float(np.mean(v)), 4) if v else None, len(v)] for k, v in surp.items()}
net.save_self(os.path.join(a.out, 'self.pt'))
# a self is one file: load it back; the weights and the memory must answer exactly the same
net2 = LivingNet5.load_self(os.path.join(a.out, 'self.pt'))
res['selfFile'] = {'bytes': os.path.getsize(os.path.join(a.out, 'self.pt')), 'age_days': net2.age_days,
                   'sameWeightsAnswers': bool(torch.equal(net2.name_scores(TL[:50], 'weights'), net.name_scores(TL[:50], 'weights'))),
                   'sameMemoryAnswers': bool(torch.equal(net2.name_scores(TL[:50], 'memory'), net.name_scores(TL[:50], 'memory')))}
res['world'] = world.describe(); json.dump(res, open(os.path.join(a.out, 'results.json'), 'w')); log('done', res['selfFile'], res['tickSurprise'])
