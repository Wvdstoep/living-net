"""
run_school.py — the network goes to the twin's school (N1) and is scored like the twin:
  every day: the same photos and the same real parent sentences, tick by tick; at every first look at a thing it has a
  guess (the word it expects here more than anywhere) BEFORE anything is said; then the night.
  scores: its guesses on things whose word it has heard before (the twin's "guesses right"), and a TEST on photos it
  has never seen (does it know the KIND?), from weights alone and with its memory.
usage: python run_school.py <days dir> <prepared dir> <out json> [n_days]
"""
import sys, os, json, random, collections, time
import numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net1 import LivingNet1
days_dir, prep, out = sys.argv[1], sys.argv[2], sys.argv[3]; meta = json.load(open(os.path.join(prep, 'meta.json'))); N = int(sys.argv[4]) if len(sys.argv) > 4 else meta['n_days']
torch.manual_seed(1); rnd = random.Random(1)
z = np.load(os.path.join(prep, 'looks.npz')); EMB = {k: torch.from_numpy(e.astype(np.float32)) for k, e in zip(z['keys'], z['embs'])}
ids = sorted(d for d in os.listdir(days_dir) if d.startswith('day-'))[:N]; days = [json.load(open(os.path.join(days_dir, d, 'day.json'))) for d in ids]
cnt = collections.Counter()
for day in days:
    for ws in day['say'].values():
        for u in ws: cnt.update(u.split())
    for e in day['events']:
        if e.get('ambient'): cnt.update(e['ambient'].split())
vocab = [w for w, _ in cnt.most_common(3000)]; W = {w: i for i, w in enumerate(vocab)}; V = len(vocab)
names = [n for n in meta['names'] if n in W]; print('words it can hear', V, 'thing names among them', len(names), flush=True)

def build(day):
    """a day as stretches of ticks + what each first look was (for the scores and the page)"""
    stretches, looks = [], []; allowed = set(day['vocab'])
    for e in sorted(day['events'], key=lambda e: e['t']):
        eye, has, ear = [], [], []
        if e.get('ambient'):
            for w in e['ambient'].split():
                if w in W: eye.append(torch.zeros(384)); has.append(False); ear.append(W[w])
        elif e.get('file'):
            objs = sorted(range(len(e['truth'])), key=lambda j: -e['truth'][j]['box'][2] * e['truth'][j]['box'][3])[:4]; named = False
            for j in objs:
                k = f"{e['file']}#{j}"; g = e['truth'][j]
                if k not in EMB: continue
                looks.append({'stretch': len(stretches), 'tick': len(eye), 'file': e['file'], 'box': g['box'], 'truth': g['name'], 'said': None})
                eye.append(EMB[k]); has.append(True); ear.append(-1)                                   # it looks; nothing is said yet
                if not named and g['name'] in allowed and day['say'].get(g['name']):                   # she names what it looks at, in a real parent's words
                    u = rnd.choice(day['say'][g['name']]); looks[-1]['said'] = u; named = True
                    for w in u.split():
                        if w in W: eye.append(EMB[k]); has.append(True); ear.append(W[w])
        if eye: stretches.append((torch.stack(eye), torch.tensor(has), torch.tensor(ear)))
    return stretches, looks

TEST = [(torch.stack([EMB[k] for k, n in zip(meta['test'], meta['test_names']) if k in EMB and n in W]), [n for k, n in zip(meta['test'], meta['test_names']) if k in EMB and n in W])]
def test(net, with_memory):
    eye, truth = TEST[0]; T = len(eye); top1 = top5 = 0
    with torch.no_grad():
        rec, has = net.memory.read(eye) if with_memory else (None, None)
        for a in range(0, T, 256):   # each look on its own: no context, only the look
            lp = torch.cat([net.run(eye[i:i + 1], torch.tensor([True]), torch.tensor([-1]), torch.zeros(1, 1, net.d), None if rec is None else rec[i:i + 1], None if has is None else has[i:i + 1])[0] for i in range(a, min(T, a + 256))])
            sc = net.name_scores(lp); t5 = sc.topk(5, 1).indices
            for i, row in enumerate(t5): w = W[truth[a + i]]; top1 += int(row[0] == w); top5 += int(w in row)
    return round(top1 / T, 3), round(top5 / T, 3), T

net = LivingNet1(V); results = {'vocab': V, 'names': len(names), 'test_looks': len(TEST[0][1]), 'days': [], 'trace': {}}; history = []; heard_names = set(); t0 = time.time()
for di, day in enumerate(days):
    stretches, looks = build(day); outs = net.live(stretches); guesses = known = right = spoke = 0; trace = []
    for L in looks:
        logp, rec, has = outs[L['stretch']]; sc = net.name_scores(logp[L['tick']]); top = sc.topk(3); g = vocab[int(top.indices[0])]
        p = float(torch.exp(logp[L['tick']][top.indices[0]])); guesses += 1; ok = g == L['truth']
        if L['truth'] in heard_names: known += 1; right += int(ok)
        speaks = p >= 0.5 and L['truth'] in heard_names or (p >= 0.5); spoke += int(p >= 0.5)
        if len(trace) < 40: trace.append({'file': L['file'], 'box': L['box'], 'truth': L['truth'], 'expects': [[vocab[int(i)], round(float(torch.exp(logp[L['tick']][i])), 3)] for i in top.indices], 'right': ok, 'spoke': p >= 0.5, 'recalled': bool(has[L['tick']]), 'said': L['said']})
    for L in looks:
        if L['said'] and L['truth'] in L['said'].split(): heard_names.add(L['truth'])
    cat = lambda i: torch.cat([s[i] for s in stretches]); today = (cat(0), cat(1), cat(2), torch.cat([o[1] for o in outs]), torch.cat([o[2] for o in outs]))
    older = [history[i] for i in rnd.sample(range(len(history)), min(2, len(history)))]
    night = net.sleep(today, older); history.append((today[0], today[1], today[2], None, None))
    row = {'day': day['n'], 'ageMonths': day['ageMonths'], 'ticks': len(today[0]), 'looks': guesses, 'named': sum(1 for L in looks if L['said']), 'knownLooks': known, 'guessRight': right, 'spoke': spoke, 'night': night, 'memory': len(net.memory), 'namesHeard': len(heard_names)}
    if di % 3 == 2 or di == len(days) - 1: row['testWeights'] = test(net, False)[:2]; row['testWithMemory'] = test(net, True)[:2]
    results['days'].append(row); results['trace'][str(day['n'])] = trace
    print(f"day {day['n']:3d} age {day['ageMonths']:2d}m ticks {row['ticks']:4d} guesses right {right}/{known} night {night} test {row.get('testWeights')} {row.get('testWithMemory')} {time.time()-t0:.0f}s", flush=True)
    json.dump(results, open(out, 'w'))
net.save_self(os.path.join(os.path.dirname(out), 'self-n1.pt')); print('done', flush=True)
