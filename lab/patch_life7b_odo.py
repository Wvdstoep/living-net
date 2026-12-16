"""patch_life7b_odo.py (7B.7, 2026-12-13): a self-motion sense for the eyes-closed moments, and a room loss while blind.
With its eyes closed nothing told the core how far it had gone: the body sense gives one moment's movement, and the state did not
add them up (roomEyesClosed 0.08 in life 7A, chance 0.36). Now:
  - tick(closed=True) keeps an odometer: the sum of the body's movement (forward, sideways, turn) and the count of moments since the
    eyes closed; it is one more input to the core (odemb 4 -> 16, + on-flag), on only while the eyes are closed, appended last;
    reset at the first open-eyed moment. feed() passes closed = eyes_closed.
  - at night the blind stretches (--blind) get the same odometer, summed from the diary's body sense, and the place is ALWAYS hidden
    there: the room must be filled in from the body's path (the loss that asks for a map).
  - an older self (no odometer columns) loads: the new core columns start at zero (as with the hold input).
Idempotent; backups in /app/local/checks/life7b/pre_odo/. Run: python3 lab/patch_life7b_odo.py"""
import os, shutil
NET = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_odo'; os.makedirs(BK, exist_ok=True)

def patch(rel, edits, mark):
    p = os.path.join(NET, rel); s = open(p).read()
    if mark in s: print(rel, 'already patched'); return
    shutil.copy2(p, os.path.join(BK, os.path.basename(rel)))
    for old, new in edits:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print(rel, 'patched', len(edits), 'edits')

patch('livingnet/net5.py', [
    ("HOLD_DIM, HOLD_DECAY, HOLD_MAX = 16, 0.85, 12",
     "ODO_DIM, ODO_SCALE = 16, (10.0, 10.0, 10.0, 12.0)                       # (7B.7) the odometer: summed forward, sideways, turn (body units) and moments since the eyes closed, scaled\nHOLD_DIM, HOLD_DECAY, HOLD_MAX = 16, 0.85, 12"),
    ("'cons', 'vctl', 'hold')", "'cons', 'vctl', 'hold', 'odo')"),
    ("            self.hemb = nn.Embedding(V, HOLD_DIM)                              # (7B) the held word\n",
     "            self.hemb = nn.Embedding(V, HOLD_DIM)                              # (7B) the held word\n"
     "        self.odemb = nn.Linear(4, ODO_DIM); self.odo = None                  # (7B.7) the odometer while the eyes are closed\n"),
    ("+ (HOLD_DIM + 1 if talk else 0), H)", "+ (HOLD_DIM + 1 if talk else 0) + ODO_DIM + 1, H)"),
    # pack / step
    ("'own': torch.zeros(B, OWN), 'own_on': torch.zeros(B), 'hold_id': torch.full((B,), -1, dtype=torch.long), 'hold_age': torch.zeros(B)}   # (7B)",
     "'own': torch.zeros(B, OWN), 'own_on': torch.zeros(B), 'hold_id': torch.full((B,), -1, dtype=torch.long), 'hold_age': torch.zeros(B), 'odo': torch.zeros(B, 4), 'odo_on': torch.zeros(B)}   # (7B)"),
    ("            if r.get('hold') is not None: P['hold_id'][b] = int(r['hold'][0]); P['hold_age'][b] = float(r['hold'][1])   # (7B)\n",
     "            if r.get('hold') is not None: P['hold_id'][b] = int(r['hold'][0]); P['hold_age'][b] = float(r['hold'][1])   # (7B)\n"
     "            if r.get('odo') is not None: P['odo'][b] = torch.as_tensor(np.asarray(r['odo'], np.float32)[:4]) / torch.tensor(ODO_SCALE); P['odo_on'][b] = 1   # (7B.7)\n"),
    ("            x += [self.hemb(hid.clamp(min=0)) * hon * (HOLD_DECAY ** P['hold_age'])[:, None], hon]\n        return self.core(torch.cat(x, 1), h), a",
     "            x += [self.hemb(hid.clamp(min=0)) * hon * (HOLD_DECAY ** P['hold_age'])[:, None], hon]\n"
     "        x += [self.odemb(P['odo']) * P['odo_on'][:, None], P['odo_on'][:, None]]       # (7B.7) how far it has gone since its eyes closed (only then)\n"
     "        return self.core(torch.cat(x, 1), h), a"),
    # tick
    ("ir=None, ir2=None, own=None, speech=None):\n        \"\"\"one tick of the day.",
     "ir=None, ir2=None, own=None, speech=None, closed=False):\n        \"\"\"one tick of the day."),
    ("        elif getattr(self, 'hold', None) is not None: self.hold = (self.hold[0], self.hold[1] + 1) if self.hold[1] + 1 <= HOLD_MAX else None\n",
     "        elif getattr(self, 'hold', None) is not None: self.hold = (self.hold[0], self.hold[1] + 1) if self.hold[1] + 1 <= HOLD_MAX else None\n"
     "        if closed:                                                           # (7B.7) eyes closed: the odometer adds up the body's movement\n"
     "            bv = np.zeros(3, np.float32) if body is None else np.asarray(body, np.float32).flatten()[:3]\n"
     "            self.odo = (np.zeros(4, np.float32) if self.odo is None else self.odo) + np.concatenate([bv, [1.0]]).astype(np.float32)\n"
     "        else: self.odo = None\n"),
    ("'own': own, 'speech': speech.half() if speech is not None else None, 'hold': getattr(self, 'hold', None)}",
     "'own': own, 'speech': speech.half() if speech is not None else None, 'hold': getattr(self, 'hold', None), 'odo': None if self.odo is None else [float(v) for v in self.odo]}"),
    ("    def new_day(self):\n        self.h = torch.zeros(self.H); self.hold = None",
     "    def new_day(self):\n        self.h = torch.zeros(self.H); self.hold = None; self.odo = None"),
    # the night: blind stretches carry the odometer and must name the place
    ("            if self.blind > 0:\n                bl = on & (t >= st0) & (t < st0 + ln)\n                for k in ('look', 'ir', 'depth'):\n                    if k in hide: hide[k] = hide[k] | bl\n            P = self._pack(recs, hide); h, _ = self._step(h, P)",
     "            if self.blind > 0:\n                bl = on & (t >= st0) & (t < st0 + ln)\n                for k in ('look', 'ir', 'depth'):\n                    if k in hide: hide[k] = hide[k] | bl\n"
     "                hide['place'] = hide['place'] | bl                            # (7B.7) blind: the room must come from the body's path\n"
     "                odo_acc = (odo_acc if t > 0 else torch.zeros(B, 4)) * bl[:, None].float()   # the odometer since the eyes closed (zero again when they open)\n"
     "                bvs = torch.stack([torch.as_tensor(np.asarray(r['body'], np.float32).flatten()[:3]) if r.get('body') is not None else torch.zeros(3) for r in recs])\n"
     "                odo_acc = odo_acc + torch.cat([bvs, torch.ones(B, 1)], 1) * bl[:, None].float()\n"
     "                for b in range(B): recs[b] = dict(recs[b], odo=odo_acc[b].tolist() if bl[b] else None)\n"
     "            P = self._pack(recs, hide); h, _ = self._step(h, P)"),
    ("        if self.blind > 0:                                                   # eyes-closed stretches: all seeing hidden for 3-8 ticks in a row,",
     "        odo_acc = None\n        if self.blind > 0:                                                   # eyes-closed stretches: all seeing hidden for 3-8 ticks in a row,"),
    # load: pad the core for the new columns; the odometer head starts fresh
    ("if w.shape[1] < need: sd['core.weight_ih'] = torch.cat([w, torch.zeros(w.shape[0], need - w.shape[1])], 1); new.append('hemb.')",
     "if w.shape[1] < need: sd['core.weight_ih'] = torch.cat([w, torch.zeros(w.shape[0], need - w.shape[1])], 1); new += ['hemb.', 'odemb.']"),
    ("        for head in ('out_voice.', 'out_feel.', 'out_dfeel.'):", "        for head in ('out_voice.', 'out_feel.', 'out_dfeel.', 'odemb.'):"),
], '(7B.7)')

patch('school/run_life.py', [
    ("            return net.tick(image=np.zeros_like(m['colour']), voices=vs, hour=m['hour'], body=bd, sound=sound, **kw)",
     "            return net.tick(image=np.zeros_like(m['colour']), voices=vs, hour=m['hour'], body=bd, sound=sound, closed=True, **kw)   # (7B.7) the odometer runs"),
], 'closed=True, **kw')
print('done')
