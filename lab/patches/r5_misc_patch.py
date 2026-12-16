"""(life 10 R5, launch audit 15 Dec) the smaller corrections: the consequence gate moves on held segments only; the language 'newDay'
score is taken at the start of the night, before any training; the word-progress 'bestW' is written only where a word was heard; the
empty-box probe needs a closed box; the imitation record keeps the demonstration's own lifts and how much of it was in sight; the moved
probe keeps whether the old place had been seen before; the lift reward is once per thing and day; a dark need the self made itself
(its own lamp-off) is not rewarded when it closes. Run once from living-net10."""
import ast

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

patch('livingnet/net5.py', [
("                if cr_ is None or cr_.get('changes', 0) < 5: cr_ = self.change_report(m.day) or cr_\n                g = self.change_gate\n                if cr_ and cr_.get('changes', 0) >= 5:\n",
 "                if cr_ is None or cr_.get('changes', 0) < 5: cr_ = self.change_report(m.day) or cr_   # the in-day report for the record only\n                g = self.change_gate\n                if cr_ and cr_.get('changes', 0) >= 5 and cr_.get('held'):                              # (life 10 R5) the gate moves on held segments only, never on the in-day fallback\n"),
("                else: g.update(why='thin', changes=(cr_ or {}).get('changes', 0))\n",
 "                else: g.update(why='thin' if not cr_ or cr_.get('changes', 0) < 5 else 'inday', changes=(cr_ or {}).get('changes', 0))\n"),
("        st['bank'] = len(self.word_bank); st['bound'] = getattr(self, 'bound', 0); self.bound = 0   # (8B step 6) looks named from its own ears today\n",
 "        st['bank'] = len(self.word_bank); st['bound'] = getattr(self, 'bound', 0); self.bound = 0   # (8B step 6) looks named from its own ears today\n        if getattr(self, 'lang_on', False):                                  # (life 10 R5) the new day's word score with LAST night's readout and core, before anything of tonight is trained\n            from .language9 import language_newday\n            try: self._lang_newday = language_newday(self)\n            except Exception as e: self._lang_newday = {'error': str(e)[:120]}\n"),
])
patch('livingnet/language9.py', [
("def language_night(net, steps=40, batch=32, lr=1e-3, win=WIN, seed=None):",
 """def language_newday(net, win=WIN):
    \"\"\"(life 10 R5) the readout and the tables as they were LAST night, scored on the new day's pairs; called at the START of the night, before any training\"\"\"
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


def language_night(net, steps=40, batch=32, lr=1e-3, win=WIN, seed=None):"""),
("    if getattr(net, 'lang_tables', None) and len(S_today) >= 4 and net.lang_hist and not net.lang_hist[-1].get('skipped'):",
 "    nd_ = getattr(net, '_lang_newday', None); net._lang_newday = None\n    if nd_ is not None: st['newDay'] = nd_                                      # (life 10 R5) taken at the start of the night, before tonight's training\n    elif getattr(net, 'lang_tables', None) and len(S_today) >= 4 and net.lang_hist and not net.lang_hist[-1].get('skipped'):   # (toys that call the night alone) the old in-night score, with tonight's core"),
])
patch('livingnet/progress9.py', [
("        s['bestW'] = max(s.get('bestW', 0.0), self.learn_w); s['nW'] = len(self.hist_w.get(key, []))",
 "        if err_w is not None: s['bestW'] = max(s.get('bestW', 0.0), self.learn_w)   # (life 10 R5) only where a word was heard in this context: the global word feeling does not leak into silent contexts\n        s['nW'] = len(self.hist_w.get(key, []))"),
])
patch('school/probes10.py', [
("            if c not in home.pos or not inside: home.events.append('probe empty: the box holds nothing to take out, skipped'); return False\n",
 "            if c not in home.pos or not inside: home.events.append('probe empty: the box holds nothing to take out, skipped'); return False\n            if t9.open.get(c): home.events.append('probe empty: the box stands open, skipped'); return False   # (life 10 R5) an open box shows its emptiness from afar: no probe of the memory\n"),
("                        'momentsAtNew': vis, 'random': rn, 'tidiedAway': moved_back, 'ledgerVisits': (L['things'].get(name) or {}).get('visits', 0)})",
 "                        'momentsAtNew': vis, 'random': rn, 'tidiedAway': moved_back, 'ledgerVisits': (L['things'].get(name) or {}).get('visits', 0),\n                        'seenOldBefore': ((L_prev or {}).get('things') or {}).get(name, {}).get('seen') if L_prev else None})   # (life 10 R5) had the old place been seen the day before"),
("                if de is not None:\n                    W3 = 3 * WINDOW;",
 "                n0 = T.get('nm0'); dm = T.get('demoMoments') or 0                                  # (life 10 R5) the demonstration itself: the person's block lifts during it, and how much of it was in sight\n                if n0 is not None and dm:\n                    dfr = frames[n0:n0 + dm]\n                    rec['demoLifts'] = sum(1 for f in dfr for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'person' and c.get('kind') == 'lift' and c.get('thing') in BLOCKS)\n                    rec['visibleAtDemo'] = round(sum(1 for f in dfr if any(b in str(f.get('sees')) for b in BLOCKS)) / len(dfr), 2) if dfr else None\n                if de is not None:\n                    W3 = 3 * WINDOW;"),
])
patch('livingnet/think.py', [
("    if rc and rc.get('lifted') and rc.get('by') == 'self': return 1.0         # (life 9 step 1) its own hand lifted the thing it reached for",
 "    if rc and rc.get('lifted') and rc.get('by') == 'self' and _first_today(net, i, {'thing': rc.get('thing'), 'kind': 'lift'}): return 1.0   # (life 9 step 1) its own hand lifted the thing it reached for; (life 10 R5) once per thing and day, like every other change"),
("    if any(nd and nd.get('how') in ('self', 'helped') for nd in nds): return 1.0   # (8B step 5) a need resolved, once, at the moment it closed (audit 14 Dec: any of those closed this moment)",
 "    if any(nd and nd.get('how') in ('self', 'helped') and not (nd.get('kind') == 'dark' and _self_dark(net, i)) for nd in nds): return 1.0   # (8B step 5) a need resolved, once, at the moment it closed (audit 14 Dec: any of those closed this moment); (life 10 R5) not a dark it made itself"),
("def _good(net, i):",
 """def _self_dark(net, i, back=12):
    \"\"\"(life 10 R5) did its own hand put the lamp out within `back` moments of the same day before i: then the 'dark' need that closes now was self-made, no relief to reward\"\"\"
    d = net.diary; lamps = d.get('lamp'); day = d['day'][i]
    if not lamps: return False
    for j in range(max(0, i - back), i):
        if d['day'][j] != day: continue
        lp = lamps[j] if j < len(lamps) else None
        if isinstance(lp, dict) and lp.get('by') == 'self' and not lp.get('on'): return True
    return False


def _good(net, i):"""),
])
print('R5 patch done')
