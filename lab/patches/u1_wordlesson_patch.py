"""round U (16 Dec, life 11): the word lesson. How a parent gives a child the word for the thing in its hand, on a copy (living-net11).
  1. child-led naming: the moment its own hand lifts a thing with a parent near, the parent names it plainly ('keys. the keys.'), every time
     (before: the narration of a self-made change played 50% of the time, among other sentences);
  2. answering its voice: when it makes a sound while holding the thing and a parent is near, the parent answers with the name (cooldown 6 moments);
  3. praise: when the sound it made IS the thing's word, 'yes! keys!' in the praise tone and the moment is marked praised (the night reads it);
  4. the ledger counts the three per day; a battery part 'nameHeld' measures the contrast P(says X | holds X) - P(says X | holds another thing).
Nothing else changes: the body, the self, the night, the family schedule, the other lessons are life 10's round T."""
import ast, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/app/workspace/living-net11'
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:80], s.count(old)); s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

# ---- homelife ----
H = ROOT + '/school/homelife.py'
patch(H, [
 ("self.lesson = {'explained': 0, 'warned': 0}; self.warned = False; self.relight_q = None",
  "self.lesson = {'explained': 0, 'warned': 0}; self.warned = False; self.relight_q = None; self.wl = self._wl0()   # (life 11 U) the word lesson"),
 ("self.answer_q = None; self.called_for = None; self.called = False; self.lesson = {'explained': 0, 'warned': 0}",
  "self.answer_q = None; self.called_for = None; self.called = False; self.lesson = {'explained': 0, 'warned': 0}; self.wl = self._wl0()"),
 ("        reach_rec = self.reach_now; self.reach_now = None",
  "        self._word_lesson()                                                  # (life 11 U) the thing in its hand gets its word: named, answered, praised\n"
  "        reach_rec = self.reach_now; self.reach_now = None"),
 ("    def _light_lesson(self, lamp):",
  "    def _wl0(self): return {'named': 0, 'answered': 0, 'praised': 0, 'last': -99, 'prevHeld': None}\n"
  "\n"
  "    def _word_lesson(self):\n"
  "        \"\"\"(life 11 U, 16 Dec) the word lesson: how a parent gives a child the word for the thing in its hand.\n"
  "        1. child-led naming: the moment its own hand lifts a thing with a parent near, the parent names it plainly ('keys. the keys.'), every time;\n"
  "        2. answering its voice: a sound of its own while it holds the thing, a parent near: the parent answers with the name (a cooldown of 6 moments);\n"
  "        3. praise: when the sound it made IS the thing's word, 'yes! keys!' in the praise tone and the moment is marked praised (the night reads it).\n"
  "        Nothing when nobody is near, when it is carried, when the family is out, or past 40 lessons a day. Returns what happened, or None.\"\"\"\n"
  "        wl = self.wl; held = self.held if self.driver == 'self' else None; new = held is not None and held != wl['prevHeld']; wl['prevHeld'] = held\n"
  "        if held is None or self.sp9 is None or not self.circ.get('family_here') or not self.person_near(): return None\n"
  "        if wl['named'] + wl['answered'] + wl['praised'] >= 40: return None\n"
  "        from school.sentences9 import max_words, nwords, name\n"
  "        w = name(held); said = self.robot_said; sound = bool(getattr(self, 'babbling', False)) or said is not None\n"
  "        if said is not None and said in (held, w):\n"
  "            wl['praised'] += 1; wl['last'] = self.nm; self.praised = True\n"
  "            if self.reply == said: self.reply = None                             # the plain say-back gives way to the praise\n"
  "            self.sp9.request('praise', text=f'yes! {w}!', p=1.0, prio=3); self.events.append(f'word lesson: it said \"{said}\" with the {held} in its hand - \"yes! {w}!\"'); return 'praised'\n"
  "        if new:\n"
  "            texts = [f'{w}.', f'{w}. the {w}.', f'the {w}, baby.', f'look, {w}.']\n"
  "            ok = [x for x in texts if nwords(x) <= max_words(self.day) + 1]; text = str(self.rng.choice(ok or texts[:1]))\n"
  "            wl['named'] += 1; wl['last'] = self.nm; self.sp9.request('thing', text=text, thing=held, p=1.0, prio=3); self.events.append(f'word lesson: the parent names the {held} in its hand - \"{text}\"'); return 'named'\n"
  "        if sound and self.nm - wl['last'] >= 6:\n"
  "            text = f'{w}. the {w}.' if max_words(self.day) >= 3 else f'{w}.'\n"
  "            wl['answered'] += 1; wl['last'] = self.nm; self.sp9.request('thing', text=text, thing=held, p=1.0, prio=3); self.events.append(f'word lesson: answers its sound with the name - \"{text}\"'); return 'answered'\n"
  "        return None\n"
  "\n"
  "    def _light_lesson(self, lamp):"),
])

# ---- ledger ----
G = ROOT + '/school/ledger10.py'
patch(G, [
 ("'lesson': {'explained': 0, 'warned': 0, 'relit': 0},",
  "'lesson': {'explained': 0, 'warned': 0, 'relit': 0}, 'wordLesson': {'named': 0, 'answered': 0, 'praised': 0},"),
 ("            elif s.startswith('light lesson:'): day['lesson']['explained' if 'explains' in s else 'warned' if 'sharper' in s else 'relit'] += 1   # (T)\n",
  "            elif s.startswith('light lesson:'): day['lesson']['explained' if 'explains' in s else 'warned' if 'sharper' in s else 'relit'] += 1   # (T)\n"
  "            elif s.startswith('word lesson:'): day['wordLesson']['praised' if 'yes!' in s else 'named' if 'names the' in s else 'answered'] += 1   # (life 11 U)\n"),
 ("    if L.get('presence'):\n",
  "    wl = L.get('wordLesson') or {}\n"
  "    if sum(wl.values()): out.append(f\"  word lesson: named in its hand {wl.get('named', 0)}, answered its sound {wl.get('answered', 0)}, praised the word {wl.get('praised', 0)}\")\n"
  "    if L.get('presence'):\n"),
])

# ---- the battery: nameHeld after askAct ----
T = ROOT + '/school/test_child.py'
patch(T, [
 ("    part('askAct', lambda: ask_act_tests(net, gemini, a.profile, trials=a.t7_trials))\n",
  "    part('askAct', lambda: ask_act_tests(net, gemini, a.profile, trials=a.t7_trials))\n"
  "    if a.world == 'baby9':\n"
  "        from school.tests11 import name_held_tests\n"
  "        part('nameHeld', lambda: name_held_tests(net, gemini, a.profile, trials=a.t7_trials, world=a.world))   # (life 11 U) the word for the thing in its hand\n"),
])
print('U1 OK')
