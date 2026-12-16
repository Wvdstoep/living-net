import ast
root = '/app/workspace/living-net10/'
p = root + 'livingnet/net5.py'; s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (s.count(old), old[:80]); s = s.replace(old, new)

# constants and the diary key
rep("""ODO_DIM, ODO_SCALE = 16, (10.0, 10.0, 10.0, 12.0)""",
    """MEMO_RAW, MEMO_DIM, MEMO_A, MEMO_DAYS = 6, 32, 0.15, 30.0                 # (life 10 D1) the memory per place of what the hand and the ears met there: 6 raw columns (contact, load, lift, sound heard, days since, how often) + the ear vector; read into the core through memb
ODO_DIM, ODO_SCALE = 16, (10.0, 10.0, 10.0, 12.0)""")
rep("""'who9', 'turn9', 'ans9')   # (life 8) fed, cried""", """'who9', 'turn9', 'ans9', 'memo')   # (life 8) fed, cried   # (life 10 D1) memo: what it remembered of this place when it came""")

# the module: memb into the core (appended last), the table
rep("""        self.odemb = nn.Linear(4, ODO_DIM); self.odo = None                  # (7B.7) the odometer while the eyes are closed""",
    """        self.odemb = nn.Linear(4, ODO_DIM); self.odo = None                  # (7B.7) the odometer while the eyes are closed
        self.d_memo = MEMO_RAW + d_sound; self.memb = nn.Linear(self.d_memo, MEMO_DIM)   # (life 10 D1) the place memory, read into the core
        self.memo, self.memo_n, self.memo_day = torch.zeros(C, self.d_memo), torch.zeros(C), torch.full((C,), -1.0)""")
rep("""+ (HOLD_DIM + 1 if talk else 0) + ODO_DIM + 1, H)""", """+ (HOLD_DIM + 1 if talk else 0) + ODO_DIM + 1 + MEMO_DIM + 1, H)""")

# _pack: the memo as a sense
rep("""'odo': torch.zeros(B, 4), 'odo_on': torch.zeros(B)}   # (7B)""", """'odo': torch.zeros(B, 4), 'odo_on': torch.zeros(B), 'memo': torch.zeros(B, self.d_memo), 'memo_on': torch.zeros(B)}   # (7B); (life 10 D1) memo""")
rep("""            if r.get('odo') is not None: P['odo'][b] = torch.as_tensor(np.asarray(r['odo'], np.float32)[:4]) / torch.tensor(ODO_SCALE); P['odo_on'][b] = 1   # (7B.7)""",
    """            if r.get('odo') is not None: P['odo'][b] = torch.as_tensor(np.asarray(r['odo'], np.float32)[:4]) / torch.tensor(ODO_SCALE); P['odo_on'][b] = 1   # (7B.7)
            if r.get('memo') is not None:                                   # (life 10 D1) what it remembered of this place
                mv_ = torch.as_tensor(np.asarray(r['memo'], np.float32)).flatten()[:self.d_memo]; P['memo'][b, :len(mv_)] = mv_; P['memo_on'][b] = 1""")
rep("""            if 'sound' in hide: P['sound_seen'] = P['sound_on'].clone(); P['sound_on'] = P['sound_on'] * (~hide['sound']).float()
        return P""",
    """            if 'sound' in hide: P['sound_seen'] = P['sound_on'].clone(); P['sound_on'] = P['sound_on'] * (~hide['sound']).float()
            if 'memo' in hide: P['memo_on'] = P['memo_on'] * (~hide['memo']).float()   # (life 10 D1)
        return P""")
rep("""        x += [self.odemb(P['odo']) * P['odo_on'][:, None], P['odo_on'][:, None]]       # (7B.7) how far it has gone since its eyes closed (only then)
        return self.core(torch.cat(x, 1), h), a""",
    """        x += [self.odemb(P['odo']) * P['odo_on'][:, None], P['odo_on'][:, None]]       # (7B.7) how far it has gone since its eyes closed (only then)
        x += [self.memb(P['memo']) * P['memo_on'][:, None], P['memo_on'][:, None]]   # (life 10 D1) what it remembers of this place: what the hand and the ears met here before
        return self.core(torch.cat(x, 1), h), a""")

# the night hides it like a sense
rep("""            for k, p in (('sound', 0.3), ('depth', 0.3), ('body', 0.3), ('ir', 0.3)):""", """            for k, p in (('sound', 0.3), ('depth', 0.3), ('body', 0.3), ('ir', 0.3), ('memo', 0.3)):""")

# tick: read before the step, write after it
rep("""        rec = {'look': F.normalize(look.float(), dim=0) if look is not None else None, 'voices': voices, 'cell': cell, 'hour': hour, 'body': body, 'sound': sound, 'depth': depth,""",
    """        rec = {'memo': self._memo_read(cell), 'look': F.normalize(look.float(), dim=0) if look is not None else None, 'voices': voices, 'cell': cell, 'hour': hour, 'body': body, 'sound': sound, 'depth': depth,""")
rep("""        h1, a = self._step(h0, self._pack([rec]))""", """        P1 = self._pack([rec]); h1, a = self._step(h0, P1); self._memo_write(cell, body, P1['sound'][0] if float(P1['sound_on'][0]) > 0 else None)   # (life 10 D1) the place remembers what the hand and the ears met""")

# the memory's own methods, before _ask
rep("""    # ---------------- questions, from a fresh state with only the senses given ----------------""",
    """    # ---------------- (life 10 D1) the memory per place ----------------
    def _memo_read(self, cell):
        \"\"\"what it remembers of this cell when it arrives: the raw columns (contact, load, lift, sound, days since, how often) and the ear vector it met here; None when nothing yet\"\"\"
        if cell is None or cell < 0 or cell >= len(self.memo_n) or float(self.memo_n[cell]) <= 0: return None
        v = self.memo[cell].clone(); v[4] = min(1.0, max(0.0, (float(getattr(self.mem, 'day', 0) or 0) - float(self.memo_day[cell])) / MEMO_DAYS)); v[5] = min(1.0, math.log1p(float(self.memo_n[cell])) / 5.0)
        return [round(float(x), 4) for x in v]
    def _memo_write(self, cell, body, ear):
        \"\"\"after the moment: the hand's columns when the hand reached or touched (contact, load, lifted), the ear vector when there was sound; a slow average per cell\"\"\"
        if cell is None or cell < 0 or cell >= len(self.memo_n): return
        b = body_pad(body) if body is not None else None; touched = b is not None and len(b) >= 11 + HAND and (b[12] > 0.5 or b[14] > 0.5)
        if not touched and ear is None: return
        a = MEMO_A; m = self.memo[cell]
        if touched: m[0] = (1 - a) * m[0] + a * float(b[14] > 0.5); m[1] = (1 - a) * m[1] + a * float(b[15]); m[2] = (1 - a) * m[2] + a * float(b[14] > 0.5 and b[13] > 0.5 and b[15] > 0.1)
        m[3] = (1 - a) * m[3] + a * float(ear is not None)
        if ear is not None: m[MEMO_RAW:] = (1 - a) * m[MEMO_RAW:] + a * ear.detach().float()[:self.d_memo - MEMO_RAW]
        self.memo_n[cell] += 1; self.memo_day[cell] = float(getattr(self.mem, 'day', 0) or 0)

    @torch.no_grad()
    def memo_report(self, day, n=400):
        \"\"\"(life 10 D1) does the place memory help it fill in what the hand and the ears meet? On the held segments of today (else the last n moments):
        at each judged moment the body and the sound are hidden; the fill-in of the hand's contact and load (out_body) and of the ear vector (out_sound)
        with the memory read vs with the memory shut -> {n, handErr [with, without], soundCos [with, without], gainHand, gainSound, cells}\"\"\"
        d = self.diary; N = len(d['day']); dd = d['day']; mm = d.get('memo', [])
        held = self._segmented(); lo = next((i for i in range(N) if dd[i] == day), N) if held else max(0, N - n)
        use = (lambda i: self._held_seg(i) and dd[i] == day) if held else (lambda i: i % 10 == 0 and dd[i] == day)
        idx = [i for i in range(lo, N) if use(i) and i < len(mm) and mm[i] is not None and d['body'][i] is not None]
        cells = int((self.memo_n > 0).sum())
        if len(idx) < 10: return {'n': len(idx), 'cells': cells}
        h = torch.zeros(1, self.H); eh = [0.0, 0.0]; sc = [0.0, 0.0]; k = ks = 0
        for i in range(lo, idx[-1] + 1):
            r = self._rec(i); r['look'] = F.normalize(r['look'].float(), dim=0) if r['look'] is not None else None
            if use(i) and r.get('memo') is not None and r.get('body') is not None:
                P = self._pack([r], {'body': torch.tensor([True]), 'sound': torch.tensor([True])}); tb = P['body'][0]
                for q, on in enumerate((1.0, 0.0)):
                    P['memo_on'] = torch.tensor([on]); hq, _ = self._step(h, P); pb = self.out_body(hq)[0]
                    eh[q] += float((pb[14:16] - tb[14:16]).abs().mean())
                    if float(P.get('sound_seen', P['sound_on'])[0]) > 0: sc[q] += float(F.cosine_similarity(self.out_sound(hq)[0], P['sound'][0], dim=0)); ks += (q == 0)
                k += 1
            h, _ = self._step(h, self._pack([r]))
        out = {'n': k, 'cells': cells, 'handErr': [round(eh[0] / k, 4), round(eh[1] / k, 4)], 'gainHand': round((eh[1] - eh[0]) / k, 4)}
        if ks: out.update(soundCos=[round(sc[0] / ks, 4), round(sc[1] / ks, 4)], gainSound=round((sc[0] - sc[1]) / ks, 4), nSound=ks)
        return out

    # ---------------- questions, from a fresh state with only the senses given ----------------""")

# the night report
rep("""            st['night']['learnPlan'] = bool(getattr(self, 'learn_plan', False))""",
    """            st['night']['learnPlan'] = bool(getattr(self, 'learn_plan', False))
        try: st['night']['memo'] = self.memo_report(m.day)                 # (life 10 D1) does the place memory help the fill-in of hand and ears
        except Exception as e: st['night']['memo'] = {'error': str(e)[:120]}""")

# save and load
rep("""                    'rng': {'py': self.rng.getstate(), 'torch': torch.get_rng_state(), 'np': np.random.get_state()},   # (7B) the dice go on where they were""",
    """                    'rng': {'py': self.rng.getstate(), 'torch': torch.get_rng_state(), 'np': np.random.get_state()},   # (7B) the dice go on where they were
                    'memo': {'table': self.memo, 'n': self.memo_n, 'day': self.memo_day},   # (life 10 D1) the memory per place""")
rep("""        if w.shape[1] < need: sd['core.weight_ih'] = torch.cat([w, torch.zeros(w.shape[0], need - w.shape[1])], 1); new += ['hemb.', 'odemb.']""",
    """        if w.shape[1] < need: sd['core.weight_ih'] = torch.cat([w, torch.zeros(w.shape[0], need - w.shape[1])], 1); new += ['hemb.', 'odemb.', 'memb.']   # (life 10 D1) memb: the newest input, last""")
rep("""        if s.get('rng'):                                                     # (7B) continue with the same dice""",
    """        q = s.get('memo')                                                    # (life 10 D1) the memory per place goes on (an older self, or another house: it starts empty)
        if q and tuple(q['table'].shape) == tuple(net.memo.shape): net.memo, net.memo_n, net.memo_day = q['table'].clone(), q['n'].clone(), q['day'].clone()
        if s.get('rng'):                                                     # (7B) continue with the same dice""")
ast.parse(s); open(p, 'w').write(s); print('D1 patched')
