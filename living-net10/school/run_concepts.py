"""
run_concepts.py — N3 at the twin's school: the concept memory lives the same days (real photos, real parent sentences).
It looks with its born reflex only (what stands out; three looks a photo; never the same place twice). The parent names
what its gaze is on. Scored on a FIXED set of looks at photos never shown at school (the same for every run):
  understands  eyes closed: it hears a thing's word and must pick the right one of 4 looks (chance 25 %)  <- first, as with children
  names        it looks and says the word that belongs there most (among every word it has ever heard)
usage: python run_concepts.py <days dir> <prepared dir> <out json> [n_days=220]
"""
import sys, os, json, random, collections, time
import numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.concepts import ConceptMemory
days_dir, prep, out = sys.argv[1], sys.argv[2], sys.argv[3]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 220
rnd = random.Random(1); torch.manual_seed(1)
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
def gazes(tokens, n=3):
    """the born reflex: what stands out from the rest of the picture draws the eye; a place looked at is left alone after"""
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
# the fixed test: every look at a never-shown photo that lands on a thing
TL, TN, TF, TA = [], [], [], []
for f in sorted(TESTF):
    if f not in FI: continue
    for att, look in gazes(GR[FI[f]]):
        j = under(att, meta['truth'][f])
        if j is not None and meta['truth'][f][j]['name'] in W: TL.append(look); TN.append(meta['truth'][f][j]['name']); TF.append(f); TA.append(att)
TL = torch.stack(TL); print('words', V, 'test looks (fixed)', len(TL), 'kinds in the test', len(set(TN)), flush=True)
quiz = random.Random(7); QUIZ = []      # eyes closed: the word of look i, against 3 looks of other things
for i, n in enumerate(TN):
    others = [j for j in range(len(TN)) if TN[j] != n]; QUIZ.append([i] + quiz.sample(others, 3))

TRUE = []; cm = ConceptMemory(V); heard = {}; results = {'vocab': V, 'kind': 'concepts', 'looksItself': True, 'test_looks': len(TL), 'days': [], 'trace': {}}; t0 = time.time()
def score():
    S = cm.words_for(TL); top5 = S.topk(5, 1).indices; known = [i for i, n in enumerate(TN) if n in heard]
    name1 = sum(int(top5[i, 0] == W[TN[i]]) for i in range(len(TN))) / len(TN); name5 = sum(int(W[TN[i]] in top5[i]) for i in range(len(TN))) / len(TN)
    und = n_und = 0
    for i in known:
        s = cm.understands(W[TN[i]], TL[QUIZ[i]])
        if s is not None: n_und += 1; und += int(int(s.argmax()) == 0)
    K = cm.words_for_kind(TL).argmax(1); kind1 = sum(int(K[i] == W[TN[i]]) for i in range(len(TN))) / len(TN)
    # speaking THROUGH understanding: of the 20 words that belong here most, it says the one whose own picture (what the
    # word calls up with the eyes closed) is most like what it is looking at
    cand = S.topk(20, 1).indices; imgs = {}; via = 0
    for i in range(len(TN)):
        best, bs = None, -9
        for w in cand[i].tolist():
            if w not in imgs: imgs[w] = cm.looks_for(w)
            if imgs[w] is None: continue
            sc_ = float(torch.nn.functional.normalize(TL[i], dim=-1) @ imgs[w])
            if sc_ > bs: best, bs = w, sc_
        via += int(best == W[TN[i]])
    via = via / len(TN)
    # two checks of where the loss is (not the lab way: they use the truth). (a) the same scores, choosing only among the
    # thing words it has heard; (b) the ceiling for THESE looks: every school look told its true name, nearest looks vote
    ids_ = torch.tensor([W[n] for n in heard]) if heard else None
    among = sum(int(ids_[S[i, ids_].argmax()] == W[TN[i]]) for i in range(len(TN))) / len(TN) if ids_ is not None else 0
    cm._build(); L = cm.looks; lab = torch.tensor(TRUE); ok = lab >= 0; ceil = 0
    if bool(ok.any()):
        sim = torch.nn.functional.normalize(TL, dim=-1) @ L[ok].T; top = sim.topk(min(10, sim.shape[1]), 1); votes = torch.zeros(len(TL), V).scatter_add_(1, lab[ok][top.indices], torch.softmax(top.values / 0.07, 1))
        ceil = sum(int(votes[i].argmax() == W[TN[i]]) for i in range(len(TN))) / len(TN)
    return {'understands': round(und / max(1, n_und), 3), 'asked': n_und, 'names': round(name1, 3), 'names5': round(name5, 3), 'namesByKind': round(kind1, 3), 'namesVia': round(via, 3), 'namesAmongThingWords': round(among, 3), 'ceilingToldTheName': round(ceil, 3)}

for di, day in enumerate(days):
    allowed = set(day['vocab']); st = collections.Counter(); trace = []
    for e in sorted(day['events'], key=lambda e: e['t']):
        if e.get('ambient'): cm.hear([W[w] for w in e['ambient'].split() if w in W]); continue
        f = e.get('file')
        if not f or f not in FI or f in TESTF: continue
        named = set()
        for att, look in gazes(GR[FI[f]]):
            j = under(att, e['truth']); st['looks'] += 1; words = None; said = None; name = e['truth'][j]['name'] if j is not None else None
            if name is not None:
                st['onThing'] += 1
                if name in heard and len(cm._rows) > 0:
                    g = vocab[int(cm.words_for(look[None])[0].argmax())]; st['known'] += 1; st['right'] += int(g == name)
                    if len(trace) < 36: trace.append({'file': f, 'att': [round(float(a), 3) for a in att], 'truth': name, 'expects': [[vocab[int(i)], 0] for i in cm.words_for(look[None])[0].topk(3).indices], 'right': g == name, 'recalled': True, 'said': None})
                if name in allowed and day['say'].get(name) and name not in named and len(named) < 2:
                    said = rnd.choice(day['say'][name]); named.add(name); st['named'] += 1; words = [W[w] for w in said.split() if w in W]; cm.hear(words)
                    if name in said.split(): heard.setdefault(name, day['n'])
                    if trace and trace[-1]['file'] == f and trace[-1]['truth'] == name: trace[-1]['said'] = said
            cm.see(look, words); TRUE.append(W.get(name, -1) if name is not None else -1)
    night = cm.sleep() if (di % 10 == 9 or di == len(days) - 1) else None
    row = {'day': day['n'], 'ageMonths': day['ageMonths'], 'looks': st['looks'], 'onThing': st['onThing'], 'named': st['named'], 'knownLooks': st['known'], 'guessRight': st['right'], 'namesHeard': len(heard), 'night': {'kept': True, **(night or {})}}
    if di % 10 == 9 or di == len(days) - 1:
        sc = score(); row.update(sc); row['testWeights'] = [sc['namesVia'], sc['names5']]; row['testWithMemory'] = [sc['understands'], sc['understands']]
        print(f"day {day['n']:3d} age {day['ageMonths']:2d}m looks kept {len(cm.looks)} named {len(cm.named)} kinds {night['kinds']} | understands (eyes closed, 1 of 4) {sc['understands']} of {sc['asked']} | names {sc['names']} (in 5: {sc['names5']}) by kind {sc['namesByKind']} THROUGH UNDERSTANDING {sc['namesVia']} among thing words {sc['namesAmongThingWords']} ceiling {sc['ceilingToldTheName']} | school right {st['right']}/{st['known']} | {time.time()-t0:.0f}s", flush=True)
    results['days'].append(row); results['trace'][str(day['n'])] = trace
S = cm.words_for(TL); ex = []; seen = set()
for i, n in enumerate(TN):
    if n in seen or len(ex) >= 14: continue
    seen.add(n); ex.append({'thing': n, 'words': [vocab[int(j)] for j in S[i].topk(8).indices]})
results['examples'] = ex
for e in ex: print('  looks at a', e['thing'].ljust(10), '-> the words that belong there most:', ' '.join(e['words']), flush=True)
results['names'] = len(heard); json.dump(results, open(out, 'w')); print('done', flush=True)
