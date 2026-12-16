"""round T (16 Dec, the user): the parents' word on the light game. No pulse from the switch: when its own hand puts the light out with a parent
near and it is dark, the parent explains calmly the first 3 times a day and puts the light back on; from the 4th time the same in a sharper
tone ('no!'), and that moment is marked warned. The night reads 'warned' as it reads 'praised': the moves before a sharp no are not copied,
and the press that earned it is pushed toward 'do not press'. A lamp going on right after its own switch-off is no longer 'good' (think)."""
import ast, re, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net10-S'
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:80], s.count(old)); s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

# ---- homelife ----
H = ROOT + '/school/homelife.py'
patch(H, [
 ("self.press_n = 0; self.press_now = None; self.light_by = None; self._lights_prev = None",
  "self.press_n = 0; self.press_now = None; self.light_by = None; self._lights_prev = None; self.lesson = {'explained': 0, 'warned': 0}; self.warned = False; self.relight_q = None   # (life 10 T) the parents' word on the light game"),
 ("self.alone_stats = self._alone0(); self.lost_calls = 0; self.person = None; self.alone_now = False; self.answer_q = None; self.called_for = None; self.called = False",
  "self.alone_stats = self._alone0(); self.lost_calls = 0; self.person = None; self.alone_now = False; self.answer_q = None; self.called_for = None; self.called = False; self.lesson = {'explained': 0, 'warned': 0}; self.relight_q = None   # (life 10 T) a new day, the parents' patience is back"),
 ("        lamp = None                                                          # (8B step 1) a lamp changed this moment",
  "        if self.relight_q is not None and self.driver == 'self':             # (life 10 T) after the word, the parent comes and puts the light back on\n"
  "            self.relight_q -= 1\n"
  "            if self.relight_q <= 0:\n"
  "                self.relight_q = None\n"
  "                if self.circ.get('family_here') and self.dark_here() and self.person_near():\n"
  "                    r = self.w.room_of(self.x, self.y); self.lights[r] = True; self.light_by = 'person'; self.person = tuple(self.STAND[r][:2]); self.events.append('light lesson: the parent puts the light back on')\n"
  "        lamp = None                                                          # (8B step 1) a lamp changed this moment"),
 ("        if self.sp9 is not None and lamp: self.sp9.request('lamp', on=lamp['on'], by_self=lamp['by'] == 'self', p=0.5, prio=2)",
  "        lesson = self._light_lesson(lamp)                                    # (life 10 T) its own switch-off in the dark with a parent near: the parent's word, not a pulse\n"
  "        if self.sp9 is not None and lamp and not lesson: self.sp9.request('lamp', on=lamp['on'], by_self=lamp['by'] == 'self', p=0.5, prio=2)"),
 ("m['praised'] = self.praised; m['praised'] = self.praised; self.praised = False;",
  "m['praised'] = self.praised; m['warned'] = self.warned; self.warned = False; self.praised = False;"),
 ("    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):",
  "    def _light_lesson(self, lamp):\n"
  "        \"\"\"(life 10 T, the user 16 Dec) its own hand put the light out, a parent is near and now it is dark: no shock from the switch, the parent's word.\n"
  "        The first 3 times a day the parent explains calmly ('dark. we can't see.') and comes to put the light back on; from the 4th the same\n"
  "        in a sharper tone ('no! dark.'), and the moment is marked warned: a bad thing heard, as praise is a good one (talk.py notes it, the night reads it).\n"
  "        Playing with the light alone, or with the daylight in the room, is nobody's business: discovery.\"\"\"\n"
  "        if not (lamp and lamp.get('by') == 'self' and not lamp.get('on') and self.driver == 'self' and self.circ.get('family_here')): return False\n"
  "        r = self.w.room_of(self.x, self.y)\n"
  "        if lamp.get('room') != r or self.light(r) >= 0.3 or not self.person_near(): return False\n"
  "        from school.sentences9 import max_words, nwords\n"
  "        n = self.lesson['explained'] + self.lesson['warned']\n"
  "        if n < 3:\n"
  "            texts = ['dark. we can\\'t see.', 'the light. dark. we can\\'t see.', 'oh, dark. we can\\'t see.', 'the light, baby. we can\\'t see.']\n"
  "            ok = [t for t in texts if nwords(t) <= max_words(self.day) + 1]; text = str(self.rng.choice(ok or texts[:1])); kind = 'explain'; self.lesson['explained'] += 1\n"
  "            self.events.append(f'light lesson: the parent explains ({n + 1}) - \"{text}\"')\n"
  "        else:\n"
  "            text = 'no! dark.'; kind = 'warn'; self.lesson['warned'] += 1; self.warned = True\n"
  "            self.events.append(f'light lesson: \"no!\" in a sharper tone ({n + 1})')\n"
  "        if self.sp9 is not None: self.sp9.request(kind, text=text, p=1.0, prio=3)\n"
  "        elif self.reply is None and kind == 'warn': self.reply = ['no']\n"
  "        if self.relight_q is None: self.relight_q = int(self.rng.integers(2, 5))\n"
  "        return True\n\n"
  "    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):"),
])

# ---- talk ----
T = ROOT + '/school/talk.py'
patch(T, [
 ("selfdrive=bool(free), praised=bool(m.get('praised')),", "selfdrive=bool(free), praised=bool(m.get('praised')), warned=bool(m.get('warned')),"),
 ("'praise': bool(m.get('praised')), 'feel':", "'praise': bool(m.get('praised')), 'warn': bool(m.get('warned')), 'feel':"),
])

# ---- net5 ----
N = ROOT + '/livingnet/net5.py'
patch(N, [
 ("        self.praise_w, self.praise_on, self._praise = 3.0, False, (0, None)",
  "        self.praise_w, self.praise_on, self._praise = 3.0, False, (0, None)\n"
  "        self.warn_w, self.warn_on, self._warn = 3.0, False, (0, None)       # (life 10 T) a parent's sharp 'no' (diary 'warned'): the moves before it are not copied, the press that earned it is unlearned"),
 ("                ahead = self._praise_ahead(); pr = [float(ahead[s + t + 1]) if ahead is not None and s + t + 1 < len(ahead) else 0.0 for b, s in enumerate(starts) if mv[b]]",
  "                ahead = self._praise_ahead(); pr = [float(ahead[s + t + 1]) if ahead is not None and s + t + 1 < len(ahead) else 0.0 for b, s in enumerate(starts) if mv[b]]\n"
  "                wa = self._warn_ahead(); wn = [float(wa[s + t + 1]) if wa is not None and s + t + 1 < len(wa) else 0.0 for b, s in enumerate(starts) if mv[b]]   # (life 10 T) a sharp 'no' heard soon after"),
 ("rw = torch.tensor([(0.0 if m and not (x or f or q > 0 or dd > 0 or cc > 0) else 1.0) + self.reward_w * x + self.reward_w * f + self.praise_w * q + self.disc_w * dd + self.curio_w * cc for x, f, m, q, dd, cc in zip(br, fd, me, pr, dsc, cur)])",
  "rw = torch.tensor([(0.0 if m and not (x or f or q > 0 or dd > 0 or cc > 0) else 1.0) + self.reward_w * x + self.reward_w * f + self.praise_w * q + self.disc_w * dd + self.curio_w * cc for x, f, m, q, dd, cc in zip(br, fd, me, pr, dsc, cur)])\n"
  "                wq = torch.tensor([float(w) if m else 0.0 for w, m in zip(wn, me)])   # (life 10 T) its own move that a sharp 'no' followed: not copied\n"
  "                if (wq > 0).any(): rw = (rw - getattr(self, 'warn_w', 3.0) * wq).clamp(min=0.0)"),
 ("                if self.press_cost > 0:                                      # its own press that brought no light (nothing, or the light off again): not here",
  "                if (wq > 0).any():                                           # (life 10 T) the press the parent said 'no!' to: pushed toward 'do not press', as strongly as the no was close\n"
  "                    wp = wq * (tg[:, 3] > 0.5).float()\n"
  "                    if (wp > 0).any(): total = total + getattr(self, 'warn_w', 3.0) * (F.binary_cross_entropy_with_logits(pa[:, 3], torch.zeros(len(wp)), reduction='none') * wp).sum() / wp.sum()\n"
  "                if self.press_cost > 0:                                      # its own press that brought no light (nothing, or the light off again): not here"),
 ("    # ---------------- (8B step 2) evaluation hygiene ----------------",
  "    def _warn_ahead(self, k=6):\n"
  "        \"\"\"(life 10 T) per diary moment: a parent's sharp 'no' heard in the next k moments of the same day (1 next, 0.8 after that, ...); cached per diary length\"\"\"\n"
  "        if not getattr(self, 'warn_on', False): return None\n"
  "        d = self.diary; N = len(d['day']); c = getattr(self, '_warn', (0, None))\n"
  "        if c[0] == N: return c[1]\n"
  "        pr = d.get('warned', []); heard = np.array([bool(pr[i]) if i < len(pr) else False for i in range(N)], np.float32)\n"
  "        day = np.asarray(d['day']); out = np.zeros(N, np.float32)\n"
  "        for j in range(1, k + 1):\n"
  "            same = np.zeros(N, bool); same[:N - j] = day[j:] == day[:N - j]; v = np.zeros(N, np.float32); v[:N - j] = heard[j:]\n"
  "            out = np.maximum(out, np.where(same, v * 0.8 ** (j - 1), 0))\n"
  "        self._warn = (N, out); return out\n\n"
  "    # ---------------- (8B step 2) evaluation hygiene ----------------"),
])

# ---- run_life: the gate beside praise ----
R = ROOT + '/school/run_life.py'
patch(R, [
 ("home.ladder_on = a.ladder; net.praise_on = bool(a.ladder)",
  "home.ladder_on = a.ladder; net.praise_on = bool(a.ladder); net.warn_on = bool(a.ladder)   # (life 10 T) and the parents' sharp 'no'"),
])

# ---- think: a lamp back on after its own switch-off is not the good thing ----
K = ROOT + '/livingnet/think.py'
patch(K, [
 ("        if lp and lp.get('on'): return 1.0",
  "        if lp and lp.get('on') and not _self_dark(net, i): return 1.0        # (life 10 T) unless its own hand put it out just before: undoing is not the good thing"),
])

# ---- ledger: the lesson counted per day and per week ----
L = ROOT + '/school/ledger10.py'
patch(L, [
 ("'releasesLanding': {'in': 0, 'on': 0, 'given': 0, 'floor': 0}, 'switchRunMax': 0,",
  "'releasesLanding': {'in': 0, 'on': 0, 'given': 0, 'floor': 0}, 'switchRunMax': 0, 'lesson': {'explained': 0, 'warned': 0, 'relit': 0},   # (T) the parents' word on the light game"),
 ("            if s.startswith('today:'): day['today'].append(s[7:]); day['familyHere'] = day['familyHere'] and 'family out' not in s",
  "            if s.startswith('today:'): day['today'].append(s[7:]); day['familyHere'] = day['familyHere'] and 'family out' not in s\n"
  "            elif s.startswith('light lesson:'): day['lesson']['explained' if 'explains' in s else 'warned' if 'sharper' in s else 'relit'] += 1   # (T)"),
 ("'landIn': 0, 'landOn': 0, 'landGiven': 0, 'switchRunMax': 0}",
  "'landIn': 0, 'landOn': 0, 'landGiven': 0, 'switchRunMax': 0, 'explained': 0, 'warned': 0, 'relit': 0}"),
 ("        hw = hands.setdefault(w, {'opportunities': 0,",
  "        w = (d - 1) // 7                                                     # (T) also on a day without things (the loop above left w unset)\n        hw = hands.setdefault(w, {'opportunities': 0,"),
 ("hw['switchRunMax'] = max(hw['switchRunMax'], L.get('switchRunMax', 0))",
  "hw['switchRunMax'] = max(hw['switchRunMax'], L.get('switchRunMax', 0)); ls = L.get('lesson') or {}; hw['explained'] += ls.get('explained', 0); hw['warned'] += ls.get('warned', 0); hw['relit'] += ls.get('relit', 0)"),
 ("longest run of its own lamp toggles {L.get('switchRunMax', 0)}\")",
  "longest run of its own lamp toggles {L.get('switchRunMax', 0)}\")\n"
  "        ls = L.get('lesson') or {}\n"
  "        if sum(ls.values()): out.append(f\"  light lesson: explained {ls.get('explained', 0)}, sharp no {ls.get('warned', 0)}, relit by the parent {ls.get('relit', 0)}\")"),
])
print('T1 OK')
