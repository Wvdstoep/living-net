"""life 10 step F2: the language readout held out by whole days, scored on the new day before its night, three scores (run once from living-net10)"""
import ast
ROOT = '/app/workspace/living-net10/'

def patch(path, pairs):
    p = ROOT + path; s = open(p).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:80])
        s = s.replace(old, new)
    ast.parse(s); open(p, 'w').write(s); print('patched', path, len(pairs))

patch('livingnet/language9.py', [
    ("Scored every night on a held-out slice (deterministic blocks of the diary) against four baselines on the same samples:",
     "Scored every night on a held-out slice against four baselines on the same samples. (life 10 F2) The held slice is WHOLE DAYS (every\n"
     "HOLD_EVERY-th day of the diary) as soon as the diary holds one, so a held target can never be the word occurrence a training sample used\n"
     "(the audit: 151 of 1,654 held targets leaked through the 3-moment look-ahead of the old moment blocks); the moment blocks remain the fallback\n"
     "for the first days. Also: the readout as it was LAST night scored on the NEW day before tonight's training ('newDay'); the held score split into\n"
     "'heldStart' (no person word in the 6 moments before: speech starts) and 'heldInside' (a person word within 3 moments: inside a sentence); and\n"
     "'lastPrev', the last-word table frozen on the days BEFORE each held day (the day-time anticipation baseline that knows nothing of later days)."),
    ("def _table(pairs, V, a=0.5):",
     "def _last_index(d, N):\n"
     "    \"\"\"(life 10 F2) for every moment the index of the last moment (same day, at or before it) with a person's word, else None\"\"\"\n"
     "    out = [None] * N; last = None; day = None\n"
     "    for i in range(N):\n"
     "        if d['day'][i] != day: day = d['day'][i]; last = None\n"
     "        if any(v.get('who') == 0 and v['words'] for v in d['voices'][i]): last = i\n"
     "        out[i] = last\n"
     "    return out\n\n\n"
     "def _table(pairs, V, a=0.5):"),
    ("    S = _samples(d, N)\n"
     "    held = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY == 0]; train = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY != 0]\n"
     "    st = {'n': len(S), 'nHeld': len(held), 'nTrain': len(train)}\n",
     "    S = _samples(d, N)\n"
     "    days = sorted(set(d['day'][:N])); today = d['day'][N - 1] if N else None\n"
     "    st = {'n': len(S)}\n"
     "    S_today = [s for s in S if d['day'][s[0]] == today]                        # (life 10 F2) the new day, before tonight's training: last night's readout and tables on words it never saw\n"
     "    if getattr(net, 'lang_tables', None) and len(S_today) >= 4 and net.lang_hist and not net.lang_hist[-1].get('skipped'):\n"
     "        H0 = _states(net, d, N, [i for i, _, _ in S_today], win)\n"
     "        with torch.no_grad(): lg0 = net.lang(H0)\n"
     "        tb = net.lang_tables; f0 = np.asarray(tb['freq']); pl0 = torch.tensor(np.stack([tb['last'].get(l, f0) for _, _, l in S_today]), dtype=torch.float32)\n"
     "        sc0 = {'read': _score(lg0, S_today, V), 'freq': _score(torch.tensor(np.stack([f0] * len(S_today)), dtype=torch.float32), S_today, V), 'last': _score(pl0, S_today, V)}\n"
     "        st['newDay'] = {'day': today, 'n': len(S_today), 'top1': {k: v[0] for k, v in sc0.items()}, 'lp': {k: v[1] for k, v in sc0.items()}, 'beats': [k for k in ('freq', 'last') if sc0['read'][1] > sc0[k][1]]}\n"
     "    held = [s for s in S if d['day'][s[0]] % HOLD_EVERY == 0]; train = [s for s in S if d['day'][s[0]] % HOLD_EVERY != 0]; split = 'days'   # (life 10 F2) whole days held\n"
     "    if len(days) < 3 or len(held) < 4 or len(train) < 8:                        # the first days: the old moment blocks\n"
     "        held = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY == 0]; train = [s for s in S if (s[0] // BLOCK) % HOLD_EVERY != 0]; split = 'blocks'\n"
     "    st.update(nHeld=len(held), nTrain=len(train), split=split, heldDays=sorted({d['day'][s[0]] for s in held}) if split == 'days' else [])\n"),
    ("    sc = {'read': _score(lg, held, V), 'shuf': _score(lg[perm], held, V), 'freq': _score(pf, held, V), 'last': _score(pl, held, V), 'scene': _score(ps, held, V)}\n"
     "    st['top1'] = {k: v[0] for k, v in sc.items()}; st['lp'] = {k: v[1] for k, v in sc.items()}\n"
     "    st['beats'] = [k for k in ('freq', 'last', 'scene', 'shuf') if sc['read'][1] > sc[k][1]]   # the baselines the readout beats in log-probability\n",
     "    sc = {'read': _score(lg, held, V), 'shuf': _score(lg[perm], held, V), 'freq': _score(pf, held, V), 'last': _score(pl, held, V), 'scene': _score(ps, held, V)}\n"
     "    if split == 'days':                                                            # (life 10 F2) the last-word table frozen on the days before each held day\n"
     "        prevT = {hd: _table([(l, w) for i, nw, l in train if d['day'][i] < hd for w, _ in nw], V) for hd in st['heldDays']}\n"
     "        pp = torch.tensor(np.stack([prevT[d['day'][i]].get(l, freq) for i, _, l in held]), dtype=torch.float32); sc['lastPrev'] = _score(pp, held, V)\n"
     "    st['top1'] = {k: v[0] for k, v in sc.items()}; st['lp'] = {k: v[1] for k, v in sc.items()}\n"
     "    st['beats'] = [k for k in ('freq', 'last', 'scene', 'shuf', 'lastPrev') if k in sc and sc['read'][1] > sc[k][1]]   # the baselines the readout beats in log-probability\n"
     "    li = _last_index(d, N)                                                          # (life 10 F2) three places to be right: speech starting, inside a sentence (and all)\n"
     "    for name, keep in (('heldStart', lambda i: li[i] is None or i - li[i] >= 2), ('heldInside', lambda i: li[i] is not None and i - li[i] <= 1)):   # start: a pause of 2+ moments before; inside: a person word this moment or the one before\n"
     "        ks = [k for k, (i, _, _) in enumerate(held) if keep(i)]\n"
     "        if len(ks) >= 4:\n"
     "            sub = [held[k] for k in ks]; r_ = _score(lg[ks], sub, V); l_ = _score(pl[ks], sub, V)\n"
     "            st[name] = {'n': len(ks), 'top1': {'read': r_[0], 'last': l_[0]}, 'lp': {'read': r_[1], 'last': l_[1]}}\n"),
])
print('ok')
