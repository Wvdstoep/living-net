"""Life 7B step 3 (13 Dec): short-term word hold + self-correction in the echo game.
- net5: a hold register: the last word a person said near it, as a small embedding that fades (0.85/moment, gone after 12), one more
  input block to the core (appended at the END of the input, so an older self loads with zero columns for it). Written to the diary ('hold').
- _echo_loss: the prompt, then 0/0/1/2/4 silent moments, THEN the mouth must say it: the hold is trained to carry the word.
- homelife: during the three echo tries the prompt stays its mouth's target (m['speech']): each try is pulled toward the word it heard.
- think: imagination carries the current hold.
"""
import os, shutil
ROOT = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_hold'; os.makedirs(BK, exist_ok=True)

def patch(rel, pairs):
    p = os.path.join(ROOT, rel); s = open(p).read(); b = os.path.join(BK, rel.replace('/', '__'))
    if not os.path.exists(b): shutil.copy(p, b)
    for old, new in pairs:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print('patched', rel)

patch('livingnet/net5.py', [
    ("TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons', 'vctl')",
     "TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons', 'vctl', 'hold')\n"
     "HOLD_DIM, HOLD_DECAY, HOLD_MAX = 16, 0.85, 12                           # (7B) the word it holds in mind: fades by 0.85 a moment, gone after 12"),
    ("            with torch.no_grad(): self.out_say.bias.fill_(-3.0)                 # born mostly quiet; it speaks more where speaking works\n",
     "            with torch.no_grad(): self.out_say.bias.fill_(-3.0)                 # born mostly quiet; it speaks more where speaking works\n"
     "            self.hemb = nn.Embedding(V, HOLD_DIM)                              # (7B) the held word\n"),
    ("+ (33 if talk else 0) + (1 if think else 0), H)   # ONE state for all of them",
     "+ (33 if talk else 0) + (1 if think else 0) + (HOLD_DIM + 1 if talk else 0), H)   # ONE state for all of them   # (7B) + the held word, last"),
    ("        self.nights = {'kept': 0, 'rolledBack': 0}; self.trained = False; self._last = (-1, 12.0)\n",
     "        self.nights = {'kept': 0, 'rolledBack': 0}; self.trained = False; self._last = (-1, 12.0); self.hold = None   # (7B) (word id, age) it holds in mind\n"),
    ("             'own': torch.zeros(B, OWN), 'own_on': torch.zeros(B)}\n",
     "             'own': torch.zeros(B, OWN), 'own_on': torch.zeros(B), 'hold_id': torch.full((B,), -1, dtype=torch.long), 'hold_age': torch.zeros(B)}   # (7B)\n"),
    ("            if r.get('own') is not None: P['own'][b] = torch.as_tensor(np.asarray(r['own'], np.float32))[:OWN]; P['own_on'][b] = 1\n",
     "            if r.get('own') is not None: P['own'][b] = torch.as_tensor(np.asarray(r['own'], np.float32))[:OWN]; P['own_on'][b] = 1\n"
     "            if r.get('hold') is not None: P['hold_id'][b] = int(r['hold'][0]); P['hold_age'][b] = float(r['hold'][1])   # (7B)\n"),
    ("        if self.think: x += [P['imag'] if 'imag' in P else torch.zeros(lk.shape[0], 1)]       # 1 = this step is imagined, not perceived (reality monitoring)\n",
     "        if self.think: x += [P['imag'] if 'imag' in P else torch.zeros(lk.shape[0], 1)]       # 1 = this step is imagined, not perceived (reality monitoring)\n"
     "        if self.talk:                                                                          # (7B) the word it holds in mind, fading\n"
     "            hid = P['hold_id']; hon = (hid >= 0).float()[:, None]\n"
     "            x += [self.hemb(hid.clamp(min=0)) * hon * (HOLD_DECAY ** P['hold_age'])[:, None], hon]\n"),
    ("        if cell is None: cell = self.home.cell(*pos) if pos is not None else -1\n        rec = {",
     "        if cell is None: cell = self.home.cell(*pos) if pos is not None else -1\n"
     "        fam = [w for v in voices if v['who'] == 0 for w in v['words']]              # (7B) a person's word near it: held in mind, then fades\n"
     "        if fam: self.hold = (int(fam[-1]), 0)\n"
     "        elif getattr(self, 'hold', None) is not None: self.hold = (self.hold[0], self.hold[1] + 1) if self.hold[1] + 1 <= HOLD_MAX else None\n"
     "        rec = {"),
    ("               'own': own, 'speech': speech.half() if speech is not None else None}\n",
     "               'own': own, 'speech': speech.half() if speech is not None else None, 'hold': getattr(self, 'hold', None)}\n"),
    ("    def new_day(self):\n        self.h = torch.zeros(self.H)\n", "    def new_day(self):\n        self.h = torch.zeros(self.H); self.hold = None\n"),
    # load_self: zero columns for the hold input of a self saved without it
    ("        for head in ('out_voice.', 'out_feel.'):                            # (life 7A) a self saved before the voice/feel heads existed: they start fresh\n",
     "        w = sd['core.weight_ih']; need = net.core.weight_ih.shape[1]\n"
     "        if w.shape[1] < need: sd['core.weight_ih'] = torch.cat([w, torch.zeros(w.shape[0], need - w.shape[1])], 1); new.append('hemb.')   # (7B) the hold input, appended last: an older self starts it from zero\n"
     "        for head in ('out_voice.', 'out_feel.'):                            # (life 7A) a self saved before the voice/feel heads existed: they start fresh\n"),
    # echo loss with a delay
    ("    def _echo_loss(self, n):",
     "    def _echo_loss(self, n, delays=(0, 0, 1, 2, 4)):"),
    ("            recs.append({'look': None, 'voices': [voice([wid], who=0)], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st})\n",
     "            recs.append({'look': None, 'voices': [voice([wid], who=0)], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st, 'hold': (wid, 0)})\n"),
    ("        h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]\n        return self.mouth.loss(h, torch.stack(tg), torch.ones(n))",
     "        h = self._step(torch.zeros(n, self.H), self._pack(recs))[0]\n"
     "        d = delays[self.rng.randrange(len(delays))]                        # (7B) then silence: it must hold the word and say it later\n"
     "        for a in range(1, d + 1):\n"
     "            h = self._step(h, self._pack([{'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': None, 'hold': (r['hold'][0], a)} for r in recs]))[0]\n"
     "        return self.mouth.loss(h, torch.stack(tg), torch.ones(n))"),
])
patch('livingnet/think.py', [
    ("    P['imag'] = torch.ones(B, 1)\n",
     "    P['imag'] = torch.ones(B, 1)\n    if getattr(net, 'hold', None) is not None: P['hold_id'][:] = int(net.hold[0]); P['hold_age'][:] = float(net.hold[1])   # (7B) it imagines with the word still in mind\n"),
])
patch('school/homelife.py', [
    ("self.driver = 'carrier'; self.speech_now = None; self.events = []", "self.driver = 'carrier'; self.speech_now = None; self.last_speech = None; self.events = []"),
    ("m['lit'] = m['check']['lit']; m['speech'] = self.speech_now;",
     "m['lit'] = m['check']['lit']\n"
     "        if self.speech_now is not None: self.last_speech = self.speech_now\n"
     "        m['speech'] = self.speech_now if self.speech_now is not None else (self.last_speech if self.echo_target is not None else None)   # (7B) in the echo tries the word it heard stays its mouth's target: each try is pulled toward it\n"
     "        m['praised'] = self.praised;"),
])
patch('school/run_life.py', [
    ("                    from school.tests7 import tests7; r.update(tests7(net, gemini, a.profile, trials=a.t7_trials))\n",
     "                    from school.tests7 import tests7; r.update(tests7(net, gemini, a.profile, trials=a.t7_trials))\n"
     "                    from school.tests7b import hold_word_tests; r.update(hold_word_tests(net, gemini, a.profile, trials=a.t7_trials))   # (7B) can it hold a word 0/1/2/4 moments?\n"),
])
print('ok')
