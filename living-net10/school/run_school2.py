"""
run_school2.py — N2a at the twin's school: the net looks for itself; the parent names what its gaze is ON (follow-in).
Scores: of its looks, how many land on a thing; of its guesses on things whose word it heard, how many are right;
the TEST: photos never shown at school (one in seven), three looks each, the guess for every look that lands on a thing;
and forgetting: the test split by when a thing's word was first heard.
usage: python run_school2.py <days dir> <prepared dir> <out json> [n_days=220] [seed=1]
"""
import sys, os, json, random, collections, time
import numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net2 import LivingNet2
days_dir, prep, out = sys.argv[1], sys.argv[2], sys.argv[3]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 220; seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
torch.manual_seed(seed); rnd = random.Random(seed); torch.set_num_threads(4)
z = np.load(os.path.join(prep, 'grids.npz')); FI = {f: i for i, f in enumerate(z['files'])}; GR = torch.from_numpy(z['grids'].astype(np.float32)); meta = json.load(open(os.path.join(prep, 'meta2.json'))); TESTF = set(meta['test'])
ids = sorted(d for d in os.listdir(days_dir) if d.startswith('day-'))[:N]; days = [json.load(open(os.path.join(days_dir, d, 'day.json'))) for d in ids]
cnt = collections.Counter()
for day in days:
    for ws in day['say'].values():
        for u in ws: cnt.update(u.split())
    for e in day['events']:
        if e.get('ambient'): cnt.update(e['ambient'].split())
vocab = [w for w, _ in cnt.most_common(4000)]; W = {w: i for i, w in enumerate(vocab)}; V = len(vocab)
CX = torch.tensor([(i % 8 + 0.5) / 8 for i in range(64)]); CY = torch.tensor([(i // 8 + 0.5) / 8 for i in range(64)])
def under(att, truth):
    """what the gaze is on: the thing holding most of the attention (at least 35 %), or None"""
    best, bm = None, 0.35
    for j, g in enumerate(truth):
        x, y, w, h = g['box']; m = float(att[(CX >= x) & (CX <= x + w) & (CY >= y) & (CY <= y + h)].sum())
        if m >= bm: best, bm = j, m
    return best
net = LivingNet2(V); heard_names = {}; history = []; results = {'vocab': V, 'seed': seed, 'looksItself': True, 'days': [], 'trace': {}}; t0 = time.time()

@torch.no_grad()
def look_at(photo, truth, h, speak_rows=None, with_memory=True):
    """three looks at a photo, nothing said: [(k, inhib, att, look, thing index | None, logp, recalled)]"""
    inhib = torch.zeros(64); rows = []
    for k in range(3):
        att, look = net.gaze(GR[photo], h, k, inhib); rec, has = net.memory.read(look[None]) if with_memory else (None, None)
        r = rec[0] if (rec is not None and bool(has[0])) else None
        logp, h2 = net.tick(look, -1, h, r); rows.append((k, inhib.clone(), att, look, under(att, truth), logp, r)); inhib = (inhib + att * 64).clamp(max=4.0); h = h2
    return rows, h

def test(with_memory):
    hits = n = on = looks = 0; per = collections.defaultdict(lambda: [0, 0])
    for f in sorted(TESTF):
        if f not in FI: continue
        rows, _ = look_at(FI[f], meta['truth'][f], torch.zeros(net.d), with_memory=with_memory)
        for k, inhib, att, look, j, logp, r in rows:
            looks += 1
            if j is None: continue
            name = meta['truth'][f][j]['name']; on += 1
            if name not in W: continue
            ok = int(net.name_scores(logp).argmax()) == W[name]; n += 1; hits += int(ok); per[name][0] += int(ok); per[name][1] += 1
    return round(hits / max(1, n), 3), n, round(on / max(1, looks), 3), per

for di, day in enumerate(days):
    allowed = set(day['vocab']); ticks = []; trace = []; st = collections.Counter()
    for e in sorted(day['events'], key=lambda e: e['t']):
        if e.get('ambient'):
            for w in e['ambient'].split():
                if w in W:
                    with torch.no_grad(): _, net.h = net.tick(None, W[w], net.h)
                    ticks.append((-1, 0, None, W[w], None)); net.heard[W[w]] += 1
            continue
        f = e.get('file')
        if not f or f not in FI or f in TESTF: continue
        truth = e['truth']; inhib = torch.zeros(64); named = set()
        for k in range(3):
            with torch.no_grad():
                att, look = net.gaze(GR[FI[f]], net.h, k, inhib); rec, has = net.memory.read(look[None]); r = rec[0] if bool(has[0]) else None
                logp, net.h = net.tick(look, -1, net.h, r)
            ticks.append((FI[f], k, inhib.clone(), -1, r)); j = under(att, truth); st['looks'] += 1; said = None
            if j is not None:
                name = truth[j]['name']; st['onThing'] += 1; top = net.name_scores(logp).topk(3); guess = vocab[int(top.indices[0])]
                if name in heard_names: st['known'] += 1; st['right'] += int(guess == name)
                if name in allowed and day['say'].get(name) and name not in named and len(named) < 2:      # she names what its gaze is on
                    said = rnd.choice(day['say'][name]); named.add(name); st['named'] += 1
                    if name in said.split(): heard_names.setdefault(name, day['n'])
                    for w in said.split():
                        if w in W:
                            with torch.no_grad(): _, net.h = net.tick(look, W[w], net.h)
                            ticks.append((FI[f], k, inhib.clone(), W[w], None)); net.heard[W[w]] += 1; net.memory.write(look[None], torch.tensor([W[w]]))
                if len(trace) < 36: trace.append({'file': f, 'att': [round(float(a), 3) for a in att], 'truth': name, 'expects': [[vocab[int(i)], round(float(torch.exp(logp[i])), 3)] for i in top.indices], 'right': guess == name, 'recalled': r is not None, 'said': said})
            elif len(trace) < 36 and k == 0: trace.append({'file': f, 'att': [round(float(a), 3) for a in att], 'truth': None, 'expects': [], 'right': False, 'recalled': False, 'said': None})
            inhib = (inhib + att * 64).clamp(max=4.0)
    older = [history[i] for i in rnd.sample(range(len(history)), min(2, len(history)))]
    night = net.sleep(ticks, GR, older); history.append([(p, k, ih, ear, None) for p, k, ih, ear, _ in ticks])
    row = {'day': day['n'], 'ageMonths': day['ageMonths'], 'ticks': len(ticks), 'looks': st['looks'], 'onThing': st['onThing'], 'named': st['named'], 'knownLooks': st['known'], 'guessRight': st['right'], 'night': night, 'namesHeard': len(heard_names)}
    if di % 5 == 4 or di == len(days) - 1:
        a, n, on, per = test(False); b, _, _, _ = test(True); row['testWeights'] = [a, a]; row['testWithMemory'] = [b, b]; row['testLooksOnThing'] = on; results['test_looks'] = n
    results['days'].append(row); results['trace'][str(day['n'])] = trace
    print(f"day {day['n']:3d} age {day['ageMonths']:2d}m looks on a thing {st['onThing']}/{st['looks']} named {st['named']} right {st['right']}/{st['known']} night {night} test {row.get('testWeights', [''])[0]} {row.get('testWithMemory', [''])[0]} {time.time()-t0:.0f}s", flush=True)
    results['names'] = len([n for n in heard_names]); json.dump(results, open(out, 'w'))
# forgetting: the test by when a thing's word was first heard (early third / late third of the names)
_, _, _, per = test(False); order = sorted(heard_names, key=heard_names.get); third = max(1, len(order) // 3)
acc = lambda ws: round(sum(per[w][0] for w in ws) / max(1, sum(per[w][1] for w in ws)), 3)
results['forgetting'] = {'earlyNames': order[:third], 'earlyAcc': acc(order[:third]), 'lateNames': order[-third:], 'lateAcc': acc(order[-third:])}
json.dump(results, open(out, 'w')); net.save_self(out.replace('.json', '.pt')); print('forgetting', results['forgetting']['earlyAcc'], results['forgetting']['lateAcc'], 'done', flush=True)
