"""patch_life7b_night.py (7B.5, 2026-12-13): night learning that keeps what it knows.
  1. retention across skills: the held-out loss is also read PER PART (place, words, act, talk, feel, look); a night that makes one of
     the key parts (place, words, act, talk) more than retain_tol (15%) worse is undone, whatever the total says ('why': 'retain:<parts>').
  2. a smaller shared update after a rejection: after an undone night the learning rate halves (floor 0.25 x base); kept nights grow it back x1.25.
  3. balanced replay: moments with speech near it (15%) and moments it spoke itself (10%) get their share of the replay windows.
  4. the night record gets 'parts' {name: [before, after]}, 'lr', and sleep() 'replay' counts.
Idempotent; backups in /app/local/checks/life7b/pre_night/. Run: python3 lab/patch_life7b_night.py"""
import os, shutil, sys
NET = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_night'; os.makedirs(BK, exist_ok=True)

def patch(rel, edits):
    p = os.path.join(NET, rel); s = open(p).read()
    if '(7B.5)' in s: print(rel, 'already patched'); return
    shutil.copy2(p, os.path.join(BK, os.path.basename(rel)))
    for old, new in edits:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print(rel, 'patched', len(edits), 'edits')

patch('livingnet/net5.py', [
    # 1. settings
    ("        self.keep_tol = 0.01                                                 # a night is undone only when the held-out loss is > 1% worse\n",
     "        self.keep_tol = 0.01                                                 # a night is undone only when the held-out loss is > 1% worse\n"
     "        self.retain_tol, self.retain_abs, self.retain_parts, self._parts = 0.15, 0.02, ('place', 'words', 'act', 'talk'), None   # (7B.5) retention: a night that makes one skill clearly worse is undone, whatever the total says\n"
     "        self.lr_back, self.lr_base = (0.5, 1.25, 0.25), lr                 # (7B.5) after an undone night the next takes smaller steps (x0.5, floor 0.25 x base); kept nights grow back x1.25\n"),
    # 2. the parts of the loss
    ("    def _rec(self, i):",
     "    def _part(self, k, v):\n"
     "        \"\"\"(7B.5) while judging, the loss is also read per skill\"\"\"\n"
     "        if self._parts is not None: self._parts[k] = self._parts.get(k, 0.0) + float(v)\n\n"
     "    def _rec(self, i):"),
    ("            if mw.sum() > 0: total = total + (-(tgt * torch.log_softmax(self.out_words(h), 1)).sum(1) * mw).sum() / mw.sum()",
     "            if mw.sum() > 0: lw_ = (-(tgt * torch.log_softmax(self.out_words(h), 1)).sum(1) * mw).sum() / mw.sum(); total = total + lw_; self._part('words', lw_)"),
    ("            if mp.any(): total = total + F.cross_entropy(self.out_place(h[mp]), P['cells'][mp])",
     "            if mp.any(): lp_ = F.cross_entropy(self.out_place(h[mp]), P['cells'][mp]); total = total + lp_; self._part('place', lp_)"),
    ("            if ml.any(): total = total + (1 - F.cosine_similarity(self.out_look(h[ml]), P['looks'][ml], dim=1)).mean()",
     "            if ml.any(): ll_ = (1 - F.cosine_similarity(self.out_look(h[ml]), P['looks'][ml], dim=1)).mean(); total = total + ll_; self._part('look', ll_)"),
    ("                if rw.sum() > 0: total = total + 0.5 * (mse * rw).sum() / rw.sum() + 0.5 * (bce * rp).sum() / rp.sum()",
     "                if rw.sum() > 0: la_ = 0.5 * (mse * rw).sum() / rw.sum() + 0.5 * (bce * rp).sum() / rp.sum(); total = total + la_; self._part('act', la_)"),
    ("            if self.talk: total = total + self._talk_loss(h, recs, nxt)",
     "            if self.talk: lt_ = self._talk_loss(h, recs, nxt); total = total + lt_; self._part('talk', lt_)"),
    ("                    total = total + self.feel_w * F.smooth_l1_loss(torch.sigmoid(self.out_feel(hf)), ftg)",
     "                    lf_ = self.feel_w * F.smooth_l1_loss(torch.sigmoid(self.out_feel(hf)), ftg); total = total + lf_; self._part('feel', lf_)"),
    # 3. judge returns the parts
    ("        self._press_stats = [0, 0, 0, 0, 0, 0]\n        try: loss = self._judge(held)\n        finally: ho, no, fh, nf, ha, na = self._press_stats; self._press_stats = None\n",
     "        self._press_stats = [0, 0, 0, 0, 0, 0]; self._parts = {}\n        try: loss = self._judge(held)\n        finally: ho, no, fh, nf, ha, na = self._press_stats; self._press_stats = None; parts = self._parts; self._parts = None\n"),
    ("        return loss, ((hit / n) if n else None, n, (fh / nf) if nf else None, nf, who)",
     "        return loss, ((hit / n) if n else None, n, (fh / nf) if nf else None, nf, who), parts"),
    # 4. the night: retention, backoff, records
    ("        before, pb = self._judge2(held); snap", "        before, pb, parts0 = self._judge2(held); snap"),
    ("        after, pa_ = self._judge2(held)\n",
     "        after, pa_, parts1 = self._judge2(held)\n"
     "        lost = [k for k in self.retain_parts if parts0.get(k, 0) > 1e-6 and parts1.get(k, 0) > parts0[k] * (1 + self.retain_tol) + self.retain_abs]   # (7B.5) a skill clearly worse than before the night\n"),
    ("        if self.trained and (after > before * (1 + self.keep_tol) or lost_press or over_press):",
     "        if self.trained and (after > before * (1 + self.keep_tol) or lost_press or over_press or lost):"),
    ("'why': 'loss' if after > before * (1 + self.keep_tol) else 'press' if lost_press else 'overpress'}",
     "'why': 'loss' if after > before * (1 + self.keep_tol) else 'press' if lost_press else 'overpress' if over_press else 'retain:' + ','.join(lost)}"),
    ("        if self.feel_on: st['night']['feel'] = self.feel_report(m.day)",
     "        st['night']['parts'] = {k: [round(parts0.get(k, 0.0), 4), round(parts1.get(k, 0.0), 4)] for k in sorted(set(parts0) | set(parts1))}   # (7B.5) each skill before / after\n"
     "        if self.feel_on: st['night']['feel'] = self.feel_report(m.day)"),
    ("        if fresh:\n            for g in self.opt.param_groups: g['lr'] = g.pop('lr0')\n        self.forget(); self.new_day()",
     "        if fresh:\n            for g in self.opt.param_groups: g['lr'] = g.pop('lr0')\n"
     "        if self.trained:                                                     # (7B.5) smaller shared steps after an undone night; kept nights grow back to the base rate\n"
     "            for g in self.opt.param_groups: g['lr'] = min(self.lr_base, g['lr'] * self.lr_back[1]) if st['night']['kept'] else max(self.lr_back[2] * self.lr_base, g['lr'] * self.lr_back[0])\n"
     "            st['night']['lr'] = round(float(self.opt.param_groups[0]['lr']), 7)\n"
     "        self.forget(); self.new_day()"),
    # 5. balanced replay
    ("        if hot: base = pick; pick = (lambda: hot[self.rng.randrange(len(hot))] if self.rng.random() < 0.25 else base()); st['hot'] = len(hot)\n",
     "        if hot: base = pick; pick = (lambda: hot[self.rng.randrange(len(hot))] if self.rng.random() < 0.25 else base()); st['hot'] = len(hot)\n"
     "        sd_ = d.get('said', []); sp_ = [i for i in range(N) if d['voices'][i] and (ok is None or d['day'][i] in avail)]; ow_ = [i for i in range(N) if i < len(sd_) and sd_[i] and (ok is None or d['day'][i] in avail)]   # (7B.5) balanced replay\n"
     "        if sp_ or ow_:                                                       # moments with speech near it (15%) and moments it spoke (10%) get their share, whatever their number\n"
     "            base2 = pick\n"
     "            def pick(b2=base2, sp=sp_, ow=ow_):\n"
     "                u = self.rng.random()\n"
     "                if sp and u < 0.15: return sp[self.rng.randrange(len(sp))]\n"
     "                if ow and u < 0.25: return ow[self.rng.randrange(len(ow))]\n"
     "                return b2()\n"
     "            st['replay'] = {'spoken': len(sp_), 'said': len(ow_)}\n"),
])
print('done')
