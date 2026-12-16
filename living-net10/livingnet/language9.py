"""(life 9 step 8, 14 Dec) language before birth: a DETACHED next-word readout.

The self hears sound only (word_in False, as in 8B): no word id, no speaker tag ever enters it. Word ids are night targets and scores.
This module adds one more such target, kept apart from the self: a small readout on the FROZEN hidden state that predicts the next word
a person will say (the first person word heard within AHEAD moments). It is trained at night with its own optimizer, never fed back into
the core, the acting or the speaking: a diagnostic that answers whether the self's state carries the order of words at all.
Scored every night on a held-out slice against four baselines on the same samples. (life 10 F2) The held slice is WHOLE DAYS (every
HOLD_EVERY-th day of the diary) as soon as the diary holds one, so a held target can never be the word occurrence a training sample used
(the audit: 151 of 1,654 held targets leaked through the 3-moment look-ahead of the old moment blocks); the moment blocks remain the fallback
for the first days. Also: the readout as it was LAST night scored on the NEW day before tonight's training ('newDay'); the held score split into
'heldStart' (no person word in the 6 moments before: speech starts) and 'heldInside' (a person word within 3 moments: inside a sentence); and
'lastPrev', the last-word table frozen on the days BEFORE each held day (the day-time anticipation baseline that knows nothing of later days).
  freq: the most frequent next word;  last: a table from the last person word heard;  scene: a table from the look's self-label (else the cell);
  shuf: the readout on the hidden state of ANOTHER sample (the state shuffled).
"""
import math, random
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F

AHEAD, WIN, BLOCK, HOLD_EVERY, HID = 3, 10, 20, 5, 64


class NextWord(nn.Module):
    def __init__(self, H, V, hid=HID):
        super().__init__(); self.H, self.V = H, V; self.net = nn.Sequential(nn.Linear(H, hid), nn.Tanh(), nn.Linear(hid, V))
    def forward(self, h): return self.net(h)
    @torch.no_grad()
    def predict(self, h):
        """probabilities over the words, from one hidden state (the day's live state, or a probe's)"""
        return torch.softmax(self.net(h.detach().view(1, -1))[0], 0)


def _samples(d, N, ahead=AHEAD):
    """(i, target word ids with weights, last person word before or at i) for every moment i that a person's word follows within `ahead` moments"""
    out = []; last = None; day = None
    for i in range(N):
        if d['day'][i] != day: day = d['day'][i]; last = None
        pw = [(w, v['loud']) for v in d['voices'][i] if v.get('who') == 0 for w in v['words']]
        if pw: last = pw[-1][0]
        for j in range(i + 1, min(N, i + 1 + ahead)):
            if d['day'][j] != day: break
            nw = [(w, v['loud']) for v in d['voices'][j] if v.get('who') == 0 for w in v['words']]
            if nw: out.append((i, nw, last)); break
    return out


def _last_index(d, N):
    """(life 10 F2) for every moment the index of the last moment (same day, at or before it) with a person's word, else None"""
    out = [None] * N; last = None; day = None
    for i in range(N):
        if d['day'][i] != day: day = d['day'][i]; last = None
        if any(v.get('who') == 0 and v['words'] for v in d['voices'][i]): last = i
        out[i] = last
    return out


def _table(pairs, V, a=0.5):
    """a smoothed conditional table {key: distribution over V} from (key, word) pairs; None key = the marginal"""
    T = {}
    for k, w in pairs: T.setdefault(k, np.zeros(V)); T[k][w] += 1.0
    for k in T: T[k] = (T[k] + a) / (T[k] + a).sum()
    return T


def _states(net, d, N, idx, win=WIN):
    """the core's state at each moment in idx, from zero through the `win` moments before it (same day), with every sense it had"""
    B = len(idx); h = torch.zeros(B, net.H)
    starts = [max(0, i - win + 1) for i in idx]
    for b, i in enumerate(idx):                                              # not across a day boundary
        while d['day'][starts[b]] != d['day'][i]: starts[b] += 1
    for t in range(win):
        recs = [net._rec(min(i, s + t)) for s, i in zip(starts, idx)]
        with torch.no_grad(): h, _ = net._step(h, net._pack(recs))
    return h


def _score(logits, S, V):
    """top-1 and mean log-probability of the targets (loud-weighted) under a (n, V) logits / probs tensor"""
    lp = torch.log_softmax(logits, 1) if logits.dtype.is_floating_point and (logits < 0).any() or logits.max() > 1.0 else torch.log(logits.clamp_min(1e-6))
    top = lp.argmax(1); acc, ll = 0.0, 0.0; tot = 0.0
    for b, (_, nw, _) in enumerate(S):
        z = sum(l for _, l in nw)
        for w, l in nw: acc += (l / z) * float(top[b] == w); ll += (l / z) * float(lp[b, w])
        tot += 1
    return round(acc / max(1, tot), 3), round(ll / max(1, tot), 3)


def language_newday(net, win=WIN):
    """(life 10 R5) the readout and the tables as they were LAST night, scored on the new day's pairs; called at the START of the night, before any training"""
    d = net.diary; N = len(d['day']); V = net.V
    if getattr(net, 'lang', None) is None or not getattr(net, 'lang_tables', None) or not getattr(net, 'lang_hist', None) or net.lang_hist[-1].get('skipped'): return None
    S = _samples(d, N); today = d['day'][N - 1] if N else None
    S_today = [s for s in S if d['day'][s[0]] == today]
    if len(S_today) < 4: return None
    H0 = _states(net, d, N, [i for i, _, _ in S_today], win)
    with torch.no_grad(): lg0 = net.lang(H0)
    tb = net.lang_tables; f0 = np.asarray(tb['freq']); pl0 = torch.tensor(np.stack([tb['last'].get(l, f0) for _, _, l in S_today]), dtype=torch.float32)
    sc0 = {'read': _score(lg0, S_today, V), 'freq': _score(torch.tensor(np.stack([f0] * len(S_today)), dtype=torch.float32), S_today, V), 'last': _score(pl0, S_today, V)}
    return {'day': today, 'n': len(S_today), 'top1': {k: v[0] for k, v in sc0.items()}, 'lp': {k: v[1] for k, v in sc0.items()}, 'beats': [k for k in ('freq', 'last') if sc0['read'][1] > sc0[k][1]], 'before': True}


def language_night(net, steps=40, batch=32, lr=1e-3, win=WIN, seed=None):
    """train the readout on the diary's (state, next person word) pairs; score it and the baselines on the held-out blocks; nothing of the self changes"""
    d = net.diary; N = len(d['day']); V = net.V
    if getattr(net, 'lang', None) is None: net.lang = NextWord(net.H, V); net.lang_opt = torch.optim.Adam(net.lang.parameters(), lr); net.lang_hist = []
    S = _samples(d, N)
    days = sorted(set(d['day'][:N])); today = d['day'][N - 1] if N else None
    st = {'n': len(S)}
    S_today = [s for s in S if d['day'][s[0]] == today]                        # (life 10 F2) the new day, before tonight's training: last night's readout and tables on words it never saw
    nd_ = getattr(net, '_lang_newday', None); net._lang_newday = None
    if nd_ is not None: st['newDay'] = nd_                                      # (life 10 R5) taken at the start of the night, before tonight's training
    elif getattr(net, 'lang_tables', None) and len(S_today) >= 4 and net.lang_hist and not net.lang_hist[-1].get('skipped'):   # (toys that call the night alone) the old in-night score, with tonight's core
        H0 = _states(net, d, N, [i for i, _, _ in S_today], win)
        with torch.no_grad(): lg0 = net.lang(H0)
        tb = net.lang_tables; f0 = np.asarray(tb['freq']); pl0 = torch.tensor(np.stack([tb['last'].get(l, f0) for _, _, l in S_today]), dtype=torch.float32)
        sc0 = {'read': _score(lg0, S_today, V), 'freq': _score(torch.tensor(np.stack([f0] * len(S_today)), dtype=torch.float32), S_today, V), 'last': _score(pl0, S_today, V)}
        st['newDay'] = {'day': today, 'n': len(S_today), 'top1': {k: v[0] for k, v in sc0.items()}, 'lp': {k: v[1] for k, v in sc0.items()}, 'beats': [k for k in ('freq', 'last') if sc0['read'][1] > sc0[k][1]]}
    held = [s for s in S if d['day'][s[0]] % HOLD_EVERY == 0]; train = [s for s in S if d['day'][s[0]] % HOLD_EVERY != 0]; split = 'days'   # (life 10 F2) whole days held
    if len(days) < 3 or len(held) < 4 or len(train) < 8:                        # the first days: the old moment blocks
        held = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY == 0]; train = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY != 0]; split = 'blocks'
    st.update(nHeld=len(held), nTrain=len(train), split=split, heldDays=sorted({d['day'][s[0]] for s in held}) if split == 'days' else [])
    if len(train) < 8 or len(held) < 4: st['skipped'] = 'too few words'; net.lang_hist.append(st); del net.lang_hist[:-200]; return st
    rng = random.Random(net.rng.randrange(1 << 30) if seed is None else seed)
    labs = d.get('label', [])
    def scene_key(i): return ('l', labs[i]) if i < len(labs) and labs[i] is not None and labs[i] >= 0 else ('c', d['cell'][i])
    freq = _table([(None, w) for _, nw, _ in train for w, _ in nw], V)[None]
    lastT = _table([(l, w) for _, nw, l in train for w, _ in nw], V); sceneT = _table([(scene_key(i), w) for i, nw, _ in train for w, _ in nw], V)
    loss_sum = 0.0
    for _ in range(steps):
        bt = [train[rng.randrange(len(train))] for _ in range(batch)]
        h = _states(net, d, N, [i for i, _, _ in bt], win).detach()
        tgt = torch.zeros(len(bt), V)
        for b, (_, nw, _) in enumerate(bt):
            z = sum(l for _, l in nw)
            for w, l in nw: tgt[b, w] += l / z
        net.lang_opt.zero_grad(); loss = -(tgt * torch.log_softmax(net.lang(h), 1)).sum(1).mean(); loss.backward(); net.lang_opt.step(); loss_sum += float(loss)
    st['loss'] = round(loss_sum / steps, 4)
    H = _states(net, d, N, [i for i, _, _ in held], win)
    with torch.no_grad(): lg = net.lang(H)
    perm = torch.randperm(len(held), generator=torch.Generator().manual_seed(rng.randrange(1 << 30)))
    pf = torch.tensor(np.stack([freq] * len(held)), dtype=torch.float32)
    pl = torch.tensor(np.stack([lastT.get(l, freq) for _, _, l in held]), dtype=torch.float32)
    ps = torch.tensor(np.stack([sceneT.get(scene_key(i), freq) for i, _, _ in held]), dtype=torch.float32)
    sc = {'read': _score(lg, held, V), 'shuf': _score(lg[perm], held, V), 'freq': _score(pf, held, V), 'last': _score(pl, held, V), 'scene': _score(ps, held, V)}
    if split == 'days':                                                            # (life 10 F2) the last-word table frozen on the days before each held day
        prevT = {hd: _table([(l, w) for i, nw, l in train if d['day'][i] < hd for w, _ in nw], V) for hd in st['heldDays']}
        pp = torch.tensor(np.stack([prevT[d['day'][i]].get(l, freq) for i, _, l in held]), dtype=torch.float32); sc['lastPrev'] = _score(pp, held, V)
    st['top1'] = {k: v[0] for k, v in sc.items()}; st['lp'] = {k: v[1] for k, v in sc.items()}
    st['beats'] = [k for k in ('freq', 'last', 'scene', 'shuf', 'lastPrev') if k in sc and sc['read'][1] > sc[k][1]]   # the baselines the readout beats in log-probability
    li = _last_index(d, N)                                                          # (life 10 F2) three places to be right: speech starting, inside a sentence (and all)
    for name, keep in (('heldStart', lambda i: li[i] is None or i - li[i] >= 2), ('heldInside', lambda i: li[i] is not None and i - li[i] <= 1)):   # start: a pause of 2+ moments before; inside: a person word this moment or the one before
        ks = [k for k, (i, _, _) in enumerate(held) if keep(i)]
        if len(ks) >= 4:
            sub = [held[k] for k in ks]; r_ = _score(lg[ks], sub, V); l_ = _score(pl[ks], sub, V)
            st[name] = {'n': len(ks), 'top1': {'read': r_[0], 'last': l_[0]}, 'lp': {'read': r_[1], 'last': l_[1]}}
    net.lang_tables = {'freq': freq, 'last': lastT}                                            # for the test days' probes (scene is diary-specific)
    net.lang_hist.append(st); del net.lang_hist[:-200]
    return st


def lang_state(net):
    """what goes into the self file (apart from the weights: the readout is not one of the self's parameters)"""
    if getattr(net, 'lang', None) is None: return None
    return {'sd': net.lang.state_dict(), 'opt': net.lang_opt.state_dict(), 'hist': net.lang_hist, 'V': net.lang.V, 'tables': getattr(net, 'lang_tables', None)}


def lang_restore(net, s):
    if not s: return
    net.lang = NextWord(net.H, net.V); net.lang_opt = torch.optim.Adam(net.lang.parameters(), 1e-3); net.lang_hist = list(s.get('hist') or []); net.lang_tables = s.get('tables')
    if s.get('V') == net.V:
        net.lang.load_state_dict(s['sd'])
        try: net.lang_opt.load_state_dict(s['opt'])
        except (ValueError, KeyError): pass
    else: net.lang_hist.append({'restart': 'vocabulary grew: the readout starts fresh', 'V0': s.get('V'), 'V': net.V})
