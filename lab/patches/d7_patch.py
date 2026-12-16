"""(life 10 D7) the manipulation-consequence forecast: a head on the core state + the command that says what its own hand will change next
(none / lift / place / open / sound), trained at night on its own moments (a change weighs 5x), judged on the held segments against the hand
rule (reach and grasp -> lift), with a gate like D3's; saved and loaded with a fallback for older selves. Run once from living-net10."""
import ast

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

N = 'livingnet/net5.py'
patch(N, [
# the classes and the mapping of the world's change kinds
("def own_pad(v):",
"""CHANGE_K = ('none', 'lift', 'place', 'open', 'sound')                     # (life 10 D7) what its own hand changes next, in five classes
_CHMAP = {'lift': 1, 'put': 2, 'in': 2, 'stack': 2, 'on': 2, 'drop': 2, 'fall': 2, 'release': 2, 'give': 2, 'out': 2, 'topple': 2, 'transfer': 2, 'nudge': 2, 'spill': 2, 'open': 3, 'close': 3, 'play': 4, 'fill': 4, 'squeak': 4}
def change_class(recs):
    \"\"\"(life 10 D7) the class of the first change its own hand made in a moment's change records (0: none)\"\"\"
    for r in (recs or []):
        if isinstance(r, dict) and r.get('by') == 'self' and r.get('kind') in _CHMAP: return _CHMAP[r['kind']]
    return 0
def hand_rule(own):
    \"\"\"(life 10 D7) the yardstick without a brain: reach and grasp -> a lift, else nothing\"\"\"
    o = own_pad(own); return 1 if (len(o) >= 8 and o[6] > 0.5 and o[7] > 0.5) else 0

def own_pad(v):"""),
# the head
("        self.out_voice = nn.Linear(H, 4); self.voice_w = 0.3",
 "        self.out_change = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, len(CHANGE_K))); self.change_on, self.change_w, self.change_plan, self.change_gate = True, 0.3, False, {'open': False, 'streak': 0}   # (life 10 D7) what its hand will change next, given the command; detached from the core\n        self.out_voice = nn.Linear(H, 4); self.voice_w = 0.3"),
# the loss
("            if self.think:                                                   # worth, pondering, and imagining the next moment from its own command",
"""            if getattr(self, 'change_on', False):                             # (life 10 D7) what its own hand changes next, given the command it gave: a change weighs 5x the many 'none'
                rows = [(b, r) for b, r in ((b, self._change_target(min(N - 1, starts[b] + t))) for b in range(B)) if r is not None]
                if rows:
                    hb = h[[b for b, _ in rows]].detach(); ow = torch.tensor(np.stack([r[1] for _, r in rows])); tg = torch.tensor([r[0] for _, r in rows], dtype=torch.long)
                    wc = 1.0 + 4.0 * (tg > 0).float()
                    lc_ = self.change_w * (wc * F.cross_entropy(self.out_change(torch.cat([hb, ow], 1)), tg, reduction='none')).sum() / wc.sum(); total = total + lc_; self._part('change', lc_)
            if self.think:                                                   # worth, pondering, and imagining the next moment from its own command"""),
# the target and the report
("    @torch.no_grad()\n    def feel_report(self, day, n=400, held=False, days=1):",
"""    def _change_target(self, i):
        \"\"\"(life 10 D7) for diary moment i: (the class of what its own hand changed at i+1, the command decided at i = own of i+1), or None when i+1 was not its own moment\"\"\"
        d = self.diary; ol = d.get('own', []); ch = d.get('change', []); sd = d.get('selfdrive', []); dd = d['day']; N = len(dd)
        if i + 1 >= N or i + 1 >= len(ol) or ol[i + 1] is None or dd[i + 1] != dd[i]: return None
        if i + 1 < len(sd) and sd[i + 1] is not None and not sd[i + 1]: return None
        return change_class(ch[i + 1] if i + 1 < len(ch) else None), own_pad(ol[i + 1])[:OWN]

    @torch.no_grad()
    def change_report(self, day, n=400, held=False, days=1):
        \"\"\"(life 10 D7) the hand's consequence forecast against the hand rule (reach and grasp -> lift): accuracy, and recall / precision / F1 over the
        moments where something changed (a hit = the right class). held=True: on the held segments of the last `days` days (never trained on)\"\"\"
        d = self.diary; N = len(d['day']); dd = d['day']
        if held and self._segmented(): lo = next((i for i in range(N) if dd[i] > day - days), N); use = lambda i: self._held_seg(i) and day - days < dd[i] <= day
        else: lo = max(0, N - n); use = lambda i: dd[i] == day
        idx = [i for i in range(lo, N - 1) if use(i) and self._change_target(i) is not None]
        if len(idx) < 20: return None
        h = torch.zeros(1, self.H); K = len(CHANGE_K); conf = np.zeros((K, K), int); rconf = np.zeros((K, K), int)
        for i in range(idx[0], idx[-1] + 1):
            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            h, _ = self._step(h, self._pack([r]))
            if use(i):
                tg = self._change_target(i)
                if tg is None: continue
                p = int(self.out_change(torch.cat([h, torch.tensor(tg[1])[None]], 1))[0].argmax()); conf[tg[0], p] += 1; rconf[tg[0], hand_rule(tg[1])] += 1
        def score(c):
            n = int(c.sum()); acc = float(np.trace(c)) / max(n, 1); ch = int(c[1:].sum()); hit = int(np.trace(c[1:, 1:])); pred = int(c[:, 1:].sum())
            rec = hit / ch if ch else None; pre = hit / pred if pred else None; f1 = (2 * rec * pre / (rec + pre)) if (rec and pre) else 0.0
            return n, round(acc, 4), ch, rec, pre, round(f1, 4)
        n, acc, ch, rec, pre, f1 = score(conf); _, racc, _, rrec, rpre, rf1 = score(rconf)
        return {'n': n, 'acc': acc, 'majority': round(float(conf[0].sum()) / max(n, 1), 4), 'changes': ch, 'recall': None if rec is None else round(rec, 4), 'precision': None if pre is None else round(pre, 4), 'f1': f1,
                'ruleAcc': racc, 'ruleRecall': None if rrec is None else round(rrec, 4), 'rulePrecision': None if rpre is None else round(rpre, 4), 'ruleF1': rf1,
                'byClass': {CHANGE_K[k]: [int(conf[k].sum()), int(conf[k, k])] for k in range(K) if conf[k].sum()}, 'held': bool(held and self._segmented())}

    @torch.no_grad()
    def feel_report(self, day, n=400, held=False, days=1):"""),
# the night: report and gate
("        try: st['night']['memo'] = self.memo_report(m.day)",
"""        if getattr(self, 'change_on', False):                                 # (life 10 D7) the hand's consequence forecast, judged on held segments against the hand rule; a gate like the feeling's
            try:
                cr_ = self.change_report(m.day, held=True, days=2) if self._segmented() else None
                if cr_ is None or cr_.get('changes', 0) < 5: cr_ = self.change_report(m.day) or cr_
                g = self.change_gate
                if cr_ and cr_.get('changes', 0) >= 5:
                    win = cr_['f1'] > cr_['ruleF1']; g['streak'] = g.get('streak', 0) + 1 if win else 0
                    g['open'] = win if g.get('open') else g['streak'] >= 2
                    g.update(n=cr_['n'], changes=cr_['changes'], f1=cr_['f1'], ruleF1=cr_['ruleF1'], held=cr_['held'], why='held' if cr_['held'] else 'inday')
                    self.change_plan = bool(g['open'])
                else: g.update(why='thin', changes=(cr_ or {}).get('changes', 0))
                st['night']['change'] = cr_; st['night']['changeGate'] = dict(g)
            except Exception as e: st['night']['change'] = {'error': str(e)[:120]}
        try: st['night']['memo'] = self.memo_report(m.day)"""),
# save / load
("'feel': {'state': self.body.feel(),",
 "'change': {'gate': dict(getattr(self, 'change_gate', {})), 'plan': bool(getattr(self, 'change_plan', False))}, 'feel': {'state': self.body.feel(),"),
("        for head in ('out_voice.', 'out_feel.', 'out_dfeel.', 'odemb.', 'out_who.', 'out_turn.'):",
 "        for head in ('out_voice.', 'out_feel.', 'out_dfeel.', 'odemb.', 'out_who.', 'out_turn.', 'out_change.'):"),
("        net._think_new = net.think and not s.get('think')",
 "        net._think_new = net.think and not s.get('think')\n        if s.get('change'): net.change_gate = dict(s['change'].get('gate') or {'open': False, 'streak': 0}); net.change_plan = bool(s['change'].get('plan'))   # (life 10 D7)"),
])
print('D7 patch done')
