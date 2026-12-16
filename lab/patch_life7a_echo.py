"""life 7A step 9 (12 Dec 2026, from the day-16 reading of life 6A): the echo is not a reward.
life 6A day 16: 320 of the 394 words it heard were its own 'tomorrow' said back; the family's own talk was 74 words.
  A. homelife.hear_robot: a word that asks for nothing is said back the first two times, then with falling probability (0.6^(k-2), floor 0.05)
     while it repeats the same word within 20 moments; the echo stays likely (0.8) when the word fits the scene (the thing in view, or the family used it in the last 40 moments).
     Stats in home.sayback {'n','said','nod'}; events say '"w" again: the person just nods'.
  B. net5._talk_loss: a word said back teaches the MOUTH (clean word, as before) but the wish to speak only lightly (echo_say_w 0.3, was 1.0);
     'talking works' with full weight (reward_w) comes from the felt consequence: D fell > 0.1 or P fell > 0.2 the next moment (relief), or 'yes'.
  C. think._good (the worth target): felt better counts as good (D fell > 0.15 or P fell > 0.2); 'yes' after its sound counts only when the light came within 5 or relief followed.
  D. tests7: toy positions are read at rest (the ball rolls on after a push).
Run from living-net-eval: python3 lab/patch_life7a_echo.py"""
import shutil
N7 = '/app/workspace/living-net7/'; BK = '/app/local/checks/life7/'

def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:90]); return s.replace(old, new)

# ---- A. the home
p = N7 + 'school/homelife.py'; shutil.copy(p, BK + 'homelife.py.pre_echo'); s = open(p).read()
s = sub1(s, "            if word not in ('stop', 'go', 'on') and self.circ['family_here']: self.reply = word                 # a word that asks for nothing: the person says it back\n",
"            if word not in ('stop', 'go', 'on') and self.circ['family_here']:                                  # a word that asks for nothing: the person says it back ...\n"
"                if self._sayback_ok(word): self.reply = word\n"
"                else: self.events.append(f'\"{word}\" again: the person just nods')                        # (life 7A step 9) ... but not the 300th time in a row\n")
s = sub1(s, "    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):\n",
'''    def _sayback_ok(self, word):
        """(life 7A step 9) does the person say this word back? The first two times yes; the same word again and again within 20 moments: less and less
        (0.6 per repeat, floor 0.05), unless it fits the scene: the thing is in view or the family used the word in the last 40 moments (then 0.8)."""
        sb = self.sayback; w0, k, t0 = sb['run']; same = (word == w0) and (self.hour - t0) < 20 / 600
        k = k + 1 if same else 1; sb['run'] = [word, k, self.hour]; sb['n'] += 1
        p = 1.0 if k <= 2 else max(0.05, 0.6 ** (k - 2))
        fits = (word == self.sees()) or any(w == word and self.hour - t < 40 / 600 for w, t in self.recent_words)
        if fits: p = max(p, 0.8)
        ok = self.rng.random() < p; sb['said' if ok else 'nod'] += 1; return ok

    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):
''')
s = sub1(s, "        self.talk = talk; self.cmd = (0.0, 0.0, False); self.bump = False;",
          "        self.sayback = {'n': 0, 'said': 0, 'nod': 0, 'run': [None, 0, -1.0]}; self.recent_words = []   # (life 7A step 9) the echo habituates\n        self.talk = talk; self.cmd = (0.0, 0.0, False); self.bump = False;")
# the family's own words of the last moments (for the scene fit), recorded where the moment is built
s = sub1(s, "        m = {'t': self.hour, 'eyes': [img], 'colour': img, 'ears': self.hear(voices, moving=move[0] > 0), 'words': list(voices) + subs,",
          "        self.recent_words = [(w, t) for w, t in self.recent_words if self.hour - t < 40 / 600][-40:] + [(w, self.hour) for w, _ in list(voices) + subs if w != self.reply]   # (life 7A step 9)\n"
          "        m = {'t': self.hour, 'eyes': [img], 'colour': img, 'ears': self.hear(voices, moving=move[0] > 0), 'words': list(voices) + subs,")
open(p, 'w').write(s); print('homelife patched')

# ---- B. the talk loss
p = N7 + 'livingnet/net5.py'; shutil.copy(p, BK + 'net5.py.pre_echo'); s = open(p).read()
s = sub1(s, "                elif k in ('no', 'word'): st[b], sw_[b] = 1.0, 1.0              # understood (or nearly): talking works, even if refused\n",
"                elif k == 'no': st[b], sw_[b] = 1.0, 1.0                        # understood, refused: talking works\n"
"                elif k == 'word': st[b], sw_[b] = 1.0, self.echo_say_w          # (life 7A step 9) a word said back teaches the mouth (below), the wish to speak only lightly\n"
"                if self._relief(r, nxt[b]): st[b], sw_[b] = 1.0, rw             # (life 7A step 9) it spoke and felt better the next moment: that is what talking is for\n")
s = sub1(s, "    def _answered(self, n):\n",
'''    @staticmethod
    def _relief(r, n, dD=0.1, dP=0.2):
        """(life 7A step 9) between diary page r and the next n: its unmet need fell by dD, or its pain by dP"""
        a, b = (r or {}).get('feel'), (n or {}).get('feel')
        if not a or not b: return False
        a, b = list(a), list(b)
        return (a[0] - b[0] > dD) or (len(a) > 4 and len(b) > 4 and a[4] - b[4] > dP)

    def _answered(self, n):
''')
s = sub1(s, "self.feel_on, self.feel_detach, self.feel_w = True, True, 0.5", "self.echo_say_w = 0.3; self.feel_on, self.feel_detach, self.feel_w = True, True, 0.5")
open(p, 'w').write(s); print('net5 patched')

# ---- C. the worth target
p = N7 + 'livingnet/think.py'; shutil.copy(p, BK + 'think.py.pre_echo'); s = open(p).read()
s = sub1(s, '''    a, b = net._rec(i - 1), net._rec(i)
    if net._brighter(a, b): return 1.0
    return 1.0 if (a.get('said') and net._reply(b)[0] == 'yes') else 0.0
''',
'''    a, b = net._rec(i - 1), net._rec(i)
    if net._brighter(a, b): return 1.0
    if hasattr(net, '_relief') and net._relief(a, b, dD=0.15): return 1.0      # (life 7A step 9) it felt better: less need, less pain
    if a.get('said') and net._reply(b)[0] == 'yes':                          # (life 7A step 9) 'yes' is good when something came of it: the light within 5, or relief
        return 1.0 if (net._lit_ahead(i - 1) or (hasattr(net, '_relief') and net._relief(a, b))) else 0.0
    return 0.0
''')
open(p, 'w').write(s); print('think patched')

# ---- D. the natural-choice test reads the toys at rest
p = N7 + 'school/tests7.py'; shutil.copy(p, BK + 'tests7.py.pre_echo'); s = open(p).read()
s = sub1(s, "def _dist(L, name): x, y, _ = L.pos[name]; return math.hypot(x - L.x, y - L.y)",
          "def _dist(L, name):\n    while L.rolling: L._roll()                                              # (step 9) read the toy where it comes to rest\n    x, y, _ = L.pos[name]; return math.hypot(x - L.x, y - L.y)")
open(p, 'w').write(s); print('tests7 patched')
""""""
