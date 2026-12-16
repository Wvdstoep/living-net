"""language12.py (life 12, step W2, 16 Dec 2026): the LANGUAGE ORGAN inside the self.

The eye was added as a module whose output enters the core and that learns at night from what it saw. The organ is the same shape for
words. It lives on the self's OWN ears: no word id from the world ever enters it during the day. Its day-time token stream is
  (a) the word its own ears are sure of while a person speaks (net5: the sound-only candidate, BIND_P), who = person,
  (b) the word the family listener's guess gives for its OWN sound when it spoke (what its sound came closest to), who = self,
  (c) a pause token for every other moment,
over the last CTX moments of the day, each with its who; the core state of the current moment is added to the last position. A small
causal transformer (LAYERS layers, width D) reads that and gives two things: the NEXT word a person will say (the readout's question,
now with the order of words), and what it should SAY now (V words or silence).

Trained at night only, with its own optimizer, never by the core's night (it is an attribute module, filtered from the self's weights):
  next-word: the first person word within AHEAD moments (word ids are night targets, as in life 9/10; never day inputs),
  say: its own word that earned praise within 2 moments (the understood word, weight 1); a person word heard 1-3 moments before
       (imitation, weight 0.5); silence where it spoke and was warned (weight 1) or where nobody spoke for 3 moments (weight 0.2).
Scored every night on held-out WHOLE DAYS against the frequency and last-word tables and, when present, the detached readout of life 9.

Step W3 (the mouth that says a chosen word), W4 (the caregiver's richer speech), W5 (the tests) follow; see lab/LIFE12-PLAN.md.
"""
import random
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from .language9 import _samples, _states, _score, _table, WIN, HOLD_EVERY, BLOCK

CTX, D, LAYERS, HEADS, AHEAD = 32, 128, 4, 4, 3
PERSON, SELF, NONE = 0, 1, 2


class LanguageOrgan(nn.Module):
    def __init__(self, H, V, d=D, layers=LAYERS, heads=HEADS, ctx=CTX):
        super().__init__(); self.H, self.V, self.d, self.ctx = H, V, d, ctx; self.PAD, self.PAUSE = V, V + 1
        self.wemb = nn.Embedding(V + 2, d); self.who = nn.Embedding(3, d); self.pos = nn.Embedding(ctx, d); self.state = nn.Linear(H, d)
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout=0.1, batch_first=True, norm_first=True)
        self.tf = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False); self.norm = nn.LayerNorm(d)
        self.next = nn.Linear(d, V); self.say = nn.Linear(d, V + 1)                 # say: V words, index V = silence
    def forward(self, toks, whos, h):
        """toks (B, T) in 0..V+1, whos (B, T) in 0..2, h (B, H) the core's state at the last position -> (next-word logits (B, V), say logits (B, V+1))"""
        B, T = toks.shape
        x = self.wemb(toks) + self.who(whos) + self.pos(torch.arange(T))[None]
        last = torch.zeros(B, T, 1); last[:, -1] = 1.0; x = x + last * self.state(h)[:, None]
        mask = torch.triu(torch.ones(T, T, dtype=torch.bool), 1)
        y = self.norm(self.tf(x, mask=mask))[:, -1]
        return self.next(y), self.say(y)
    def n_params(self): return sum(p.numel() for p in self.parameters())


def stream(d, N, wid=None):
    """the organ's token per moment from the diary: (token, who). tok: its own ears' sure word while a person spoke (person); said + the listener's
    guess of its own sound (self; a word string is mapped through wid, an int taken as is); else the pause."""
    V = None; tk = d.get('tok', []); sd = d.get('said', []); gs = d.get('guess', [])
    T = np.full(N, -1, np.int64); W = np.full(N, NONE, np.int64)
    for i in range(N):
        t = tk[i] if i < len(tk) else None
        if t is not None and int(t) >= 0: T[i] = int(t); W[i] = PERSON; continue
        if i < len(sd) and sd[i]:
            g = gs[i] if i < len(gs) else None
            g = wid.get(g) if (isinstance(g, str) and wid) else (int(g) if isinstance(g, (int, np.integer)) and int(g) >= 0 else None)
            if g is not None: T[i] = int(g); W[i] = SELF
    return T, W


def context(T, W, days, idx, ctx, pad, pause):
    """left-padded windows of the last ctx moments up to and including each i in idx, never across a day boundary"""
    B = len(idx); toks = torch.full((B, ctx), pad, dtype=torch.long); whos = torch.full((B, ctx), NONE, dtype=torch.long)
    for b, i in enumerate(idx):
        s = max(0, i - ctx + 1)
        while days[s] != days[i]: s += 1
        seg = T[s:i + 1]; seg = np.where(seg < 0, pause, seg); n = len(seg)
        toks[b, ctx - n:] = torch.as_tensor(seg); whos[b, ctx - n:] = torch.as_tensor(W[s:i + 1])
    return toks, whos


def say_samples(d, N, V, wid=None, rng=None):
    """(i, target word or V for silence, weight) for the say head"""
    out = []; sd = d.get('said', []); ex = d.get('exe', []); pr = d.get('praised', []); wn = d.get('warned', [])
    day = None; last_pw = None; last_i = None; rng = rng or random.Random(0)
    for i in range(N):
        if d['day'][i] != day: day = d['day'][i]; last_pw = None; last_i = None
        said = i < len(sd) and bool(sd[i]); e = ex[i] if i < len(ex) and isinstance(ex[i], dict) else {}
        w = e.get('word'); w = wid.get(w) if (isinstance(w, str) and wid) else (w if isinstance(w, (int, np.integer)) else None)
        praised = any(j < len(pr) and pr[j] and d['day'][j] == day for j in range(i + 1, min(N, i + 3)))
        warned = any(j < len(wn) and wn[j] and d['day'][j] == day for j in range(i + 1, min(N, i + 3)))
        if said and w is not None and 0 <= int(w) < V and praised: out.append((i, int(w), 1.0))
        elif said and warned: out.append((i, V, 1.0))
        elif last_pw is not None and last_i is not None and 1 <= i - last_i <= 3: out.append((i, int(last_pw), 0.5))
        elif (last_i is None or i - last_i > 3) and rng.random() < 0.2: out.append((i, V, 0.2))
        pw = [w_ for v in d['voices'][i] for w_ in v['words'] if v.get('who') == 0]
        if pw: last_pw = pw[-1]; last_i = i
    return out


def organ_on(net, wid=None, lr=5e-4):
    """give the self its organ (once); wid: word -> id of the world's words (for the listener's string guesses)"""
    if getattr(net, 'organ', None) is None:
        torch.manual_seed(net.rng.randrange(1 << 30)); net.organ = LanguageOrgan(net.H, net.V); net.organ_opt = torch.optim.Adam(net.organ.parameters(), lr); net.organ_hist = []
    if wid is not None: net.organ_wid = wid   # (S2) the growing table itself, not a copy
    return net.organ


def organ_night(net, steps=60, batch=32, lr=None, seed=None):
    """train the organ on the diary; score the next-word head on held-out whole days against freq, last and the readout; nothing of the self changes"""
    d = net.diary; N = len(d['day']); V = net.V; org = organ_on(net); wid = getattr(net, 'organ_wid', None)
    if lr is not None:
        for g in net.organ_opt.param_groups: g['lr'] = lr
    T, W = stream(d, N, wid); days = d['day']
    S = _samples(d, N, AHEAD); Y = say_samples(d, N, V, wid, random.Random(net.rng.randrange(1 << 30) if seed is None else seed))
    st = {'n': len(S), 'nSay': len(Y), 'tokens': {'person': int((W == PERSON).sum()), 'self': int((W == SELF).sum())}, 'params': org.n_params()}
    dl = sorted(set(days[:N]))
    held = [s for s in S if days[s[0]] % HOLD_EVERY == 0]; train = [s for s in S if days[s[0]] % HOLD_EVERY != 0]; split = 'days'
    if len(dl) < 3 or len(held) < 4 or len(train) < 8:
        held = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY == 0]; train = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY != 0]; split = 'blocks'
    st.update(nHeld=len(held), nTrain=len(train), split=split)
    if len(train) < 8 or len(held) < 4: st['skipped'] = 'too few words'; net.organ_hist.append(st); del net.organ_hist[:-200]; return st
    rng = random.Random(net.rng.randrange(1 << 30) if seed is None else seed)
    Ytr = [y for y in Y if (days[y[0]] % HOLD_EVERY != 0) if split == 'days' or (y[0] // BLOCK) % HOLD_EVERY != 0] or Y
    org.train(); ls_n = ls_s = 0.0
    for _ in range(steps):
        bt = [train[rng.randrange(len(train))] for _ in range(batch)]; by = [Ytr[rng.randrange(len(Ytr))] for _ in range(batch)] if Ytr else []
        idx = [i for i, _, _ in bt] + [i for i, _, _ in by]
        h = _states(net, d, N, idx, WIN).detach(); toks, whos = context(T, W, days, idx, org.ctx, org.PAD, org.PAUSE)
        nxt, say = org(toks, whos, h)
        tgt = torch.zeros(len(bt), V)
        for b, (_, nw, _) in enumerate(bt):
            z = sum(l for _, l in nw)
            for w, l in nw: tgt[b, w] += l / z
        loss_n = -(tgt * torch.log_softmax(nxt[:len(bt)], 1)).sum(1).mean(); loss = loss_n
        if by:
            yt = torch.tensor([w for _, w, _ in by]); yw = torch.tensor([wt for _, _, wt in by])
            loss_s = (F.cross_entropy(say[len(bt):], yt, reduction='none') * yw).sum() / yw.sum(); loss = loss + loss_s; ls_s += float(loss_s.detach())
        net.organ_opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(org.parameters(), 1.0); net.organ_opt.step(); ls_n += float(loss_n)
    org.eval(); st['loss'] = {'next': round(ls_n / steps, 4), 'say': round(ls_s / steps, 4) if Ytr else None}
    idx = [i for i, _, _ in held]; h = _states(net, d, N, idx, WIN); toks, whos = context(T, W, days, idx, org.ctx, org.PAD, org.PAUSE)
    with torch.no_grad(): lg, _ = org(toks, whos, h)
    freq = _table([(None, w) for _, nw, _ in train for w, _ in nw], V)[None]; lastT = _table([(l, w) for _, nw, l in train for w, _ in nw], V)
    pf = torch.tensor(np.stack([freq] * len(held)), dtype=torch.float32); pl = torch.tensor(np.stack([lastT.get(l, freq) for _, _, l in held]), dtype=torch.float32)
    sc = {'organ': _score(lg, held, V), 'freq': _score(pf, held, V), 'last': _score(pl, held, V)}
    if getattr(net, 'lang', None) is not None and getattr(net.lang, 'V', None) == V:
        with torch.no_grad(): sc['read'] = _score(net.lang(h), held, V)
    st['top1'] = {k: v[0] for k, v in sc.items()}; st['lp'] = {k: v[1] for k, v in sc.items()}
    st['beats'] = [k for k in ('freq', 'last', 'read') if k in sc and sc['organ'][1] > sc[k][1]]
    net.organ_hist.append(st); del net.organ_hist[:-200]
    return st


@torch.no_grad()
def propose(net):
    """the organ's word for this moment, from the day so far and the state of this moment: {'pSay', 'word', 'pWord', 'next'}"""
    org = getattr(net, 'organ', None); d = net.diary; N = len(d['day'])
    if org is None or N == 0 or getattr(net, 'h_last', None) is None: return None
    T, W = stream(d, N, getattr(net, 'organ_wid', None)); toks, whos = context(T, W, d['day'], [N - 1], org.ctx, org.PAD, org.PAUSE)
    org.eval(); nxt, say = org(toks, whos, net.h_last.view(1, -1)); ps = torch.softmax(say[0], 0); pn = torch.softmax(nxt[0], 0)
    w = int(ps[:org.V].argmax())
    return {'pSay': round(1.0 - float(ps[org.V]), 3), 'word': w, 'pWord': round(float(ps[w]), 3), 'next': int(pn.argmax()), 'pNext': round(float(pn.max()), 3)}


def organ_state(net):
    org = getattr(net, 'organ', None)
    if org is None: return None
    return {'sd': org.state_dict(), 'opt': net.organ_opt.state_dict(), 'hist': net.organ_hist, 'V': org.V, 'H': org.H, 'wid': (dict(net.organ_wid) if getattr(net, 'organ_wid', None) is not None else None)}


def organ_restore(net, s):
    if not s: return
    organ_on(net, s.get('wid'))
    if s.get('V') == net.V and s.get('H') == net.H:
        net.organ.load_state_dict(s['sd']); net.organ_hist = list(s.get('hist') or [])
        try: net.organ_opt.load_state_dict(s['opt'])
        except (ValueError, KeyError): pass
    else: net.organ_hist = list(s.get('hist') or []) + [{'restart': 'vocabulary or state grew: the organ starts fresh', 'V0': s.get('V'), 'V': net.V}]
