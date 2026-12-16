"""(life 10 R2, launch audit 15 Dec) the place memory gets an address the self can have: its own place guess. The true position reaches the
network only as a TEACHER at night (diary 'cellLabel', never an input: the place input stays off under sound-only); the out_place head learns
it; at every lived moment the memory is read and written at the head's argmax from the last state when it is sure (p >= PLACE_SURE), else
nothing is read or written and the uncertainty is recorded ('memoCell' -1, 'memoP'). The night reports the guess's accuracy on held segments
(st['night']['place']). A given cell (the toys' GPS) still works as before. Run once from living-net10."""
import ast

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

N = 'livingnet/net5.py'
patch(N, [
("'who9', 'turn9', 'ans9', 'memo', 'tilt')", "'who9', 'turn9', 'ans9', 'memo', 'tilt', 'cellLabel', 'memoCell', 'memoP')   # (life 10 R2) the true cell as a teacher, the memory's address = its own guess, and how sure"),
("GAZE_COST, TILT_MAX = 0.05, 1.0", "PLACE_SURE = 0.5                                                          # (life 10 R2) the memory is addressed only when the place guess is at least this sure\nGAZE_COST, TILT_MAX = 0.05, 1.0"),
("ir=None, ir2=None, own=None, speech=None, closed=False):", "ir=None, ir2=None, own=None, speech=None, closed=False, pos_label=None):"),
("        if cell is None: cell = self.home.cell(*pos) if pos is not None else -1\n",
"""        if cell is None: cell = self.home.cell(*pos) if pos is not None else -1
        cell_label = self.home.cell(*pos_label) if pos_label is not None else -1      # (life 10 R2) the true place: a teacher for out_place at night, never an input
        memo_cell, memo_p = cell, 1.0
        if cell < 0:                                                                    # (R2) no given place: the memory's address is its own guess from the last state, when sure
            with torch.no_grad(): pl = torch.softmax(self.out_place(self.h[None] if self.carry else torch.zeros(1, self.H)), 1)[0]
            pk = int(pl.argmax()); memo_p = float(pl[pk]); memo_cell = pk if (memo_p >= PLACE_SURE and self.trained) else -1
"""),
("        rec = {'memo': self._memo_read(cell), 'look':", "        rec = {'cellLabel': cell_label, 'memoCell': memo_cell, 'memoP': round(memo_p, 3), 'memo': self._memo_read(memo_cell), 'look':"),
("self._memo_write(cell, body, P1['sound'][0] if float(P1['sound_on'][0]) > 0 else None)", "self._memo_write(memo_cell, body, P1['sound'][0] if float(P1['sound_on'][0]) > 0 else None)"),
("            if r['cell'] is not None and r['cell'] >= 0: P['cells'][b] = r['cell']; P['place_on'][b] = 1\n",
 "            if r['cell'] is not None and r['cell'] >= 0: P['cells'][b] = r['cell']; P['place_on'][b] = 1\n            elif r.get('cellLabel') is not None and r['cellLabel'] >= 0: P['cells'][b] = r['cellLabel']       # (life 10 R2) the true cell as a target only: the place input stays off\n"),
("    @torch.no_grad()\n    def memo_report(self, day, n=400):",
"""    @torch.no_grad()
    def place_report(self, day, n=400):
        \"\"\"(life 10 R2) how good is its own place guess (out_place) against the true cell, on today's held segments (else the last n moments): n, acc, the share
        of moments it was sure (p >= PLACE_SURE) and the accuracy of those, cells with memory, and the share of today's moments whose memory was addressed\"\"\"
        d = self.diary; N = len(d['day']); dd = d['day']; cl = d.get('cellLabel', []); mc = d.get('memoCell', [])
        held = self._segmented(); lo = next((i for i in range(N) if dd[i] == day), N) if held else max(0, N - n)
        use = (lambda i: self._held_seg(i) and dd[i] == day) if held else (lambda i: i % 10 == 0 and dd[i] == day)
        idx = [i for i in range(lo, N) if use(i) and i < len(cl) and cl[i] is not None and cl[i] >= 0]
        today = [i for i in range(lo, N) if dd[i] == day]; addressed = sum(1 for i in today if i < len(mc) and mc[i] is not None and mc[i] >= 0)
        out = {'n': len(idx), 'cells': int((self.memo_n > 0).sum()), 'addressed': round(addressed / len(today), 3) if today else None}
        if len(idx) < 10: return out
        h = torch.zeros(1, self.H); hit = sure = hit_sure = 0
        for i in range(idx[0], idx[-1] + 1):
            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            h, _ = self._step(h, self._pack([r]))
            if use(i) and i < len(cl) and cl[i] is not None and cl[i] >= 0:
                pl = torch.softmax(self.out_place(h), 1)[0]; pk = int(pl.argmax()); ok = pk == int(cl[i]); hit += int(ok)
                if float(pl[pk]) >= PLACE_SURE: sure += 1; hit_sure += int(ok)
        out.update(acc=round(hit / len(idx), 3), sure=round(sure / len(idx), 3), accSure=round(hit_sure / sure, 3) if sure else None, chance=round(1 / max(1, self.home.n), 4))
        return out

    @torch.no_grad()
    def memo_report(self, day, n=400):"""),
("        try: st['night']['memo'] = self.memo_report(m.day)",
 "        try: st['night']['place'] = self.place_report(m.day)                 # (life 10 R2) its own place guess against the truth; how much of the day the memory was addressed\n        except Exception as e: st['night']['place'] = {'error': str(e)[:120]}\n        try: st['night']['memo'] = self.memo_report(m.day)"),
])
R = 'school/run_life.py'
patch(R, [
("    feel = list(kw.pop('feel', None) or []); bd = body_of(m) + feel",
 "    ck_ = m.get('check') or {}\n    if 'x' in ck_ and 'y' in ck_: kw.setdefault('pos_label', (float(ck_['x']), float(ck_['y'])))   # (life 10 R2) the true place as the night's teacher for its own place guess (never an input)\n    feel = list(kw.pop('feel', None) or []); bd = body_of(m) + feel"),
])
print('R2 patch done')
