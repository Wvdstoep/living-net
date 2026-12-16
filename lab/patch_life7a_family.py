"""life 7A step 4 (12 Dec 2026): the family that can acknowledge without helping. living-net7 only.
  homelife.dark_wait: in a dark room its clear 'on' OR a loud call (a cry) reaches the person (if home, if listening).
    They acknowledge first ('yes'), then follow through after a delay of 2-6 moments with keep_p (0.8), else the promise is
    missed and nothing more happens. A clear word says WHAT is wanted; after a call alone they come and must guess: with
    guess_p (0.5) they put the light on, else they misunderstand (say a word back, pick it up). 'no' and 'nobody home' as before.
    The word's advantage is being understood, never a faster reply.
  homelife.hear_robot: a loud unformed sound in the dark with family home = a call (self.called)
  circumstances: keep_p, guess_p, delay from day 1 (a later life varies them per caregiver)
  talk: the consequence horizon 5 -> 8 moments (a kept promise comes after the delay)
"""
import os, sys, shutil
R = '/app/workspace/living-net7'; CK = '/app/local/checks/life7'; os.makedirs(CK, exist_ok=True)

def patch(path, pairs):
    p = os.path.join(R, path); s = open(p).read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1: sys.exit(f'{path}: anchor found {n}x: {old[:70]!r}')
        s = s.replace(old, new)
    open(p, 'w').write(s)

if 'keep_p' in open(os.path.join(R, 'school/homelife.py')).read(): sys.exit('already applied')
for f in ('school/talk.py', 'school/homelife.py', 'tests/test_records7.py'):
    shutil.copy(os.path.join(R, f), os.path.join(CK, os.path.basename(f) + '.pre_family'))

OLD_DW = '''    def dark_wait(self, most=None):
        """in a dark room the person waits a little: 'on' from it -> 'yes' and the light goes on; else only sometimes"""
        asked = False; self.speak('dark', p=0.4)
        for _ in range(most or int(self.rng.integers(2, 6))):
            if self.robot_said == 'on': asked = True; break
            turn = float(self.rng.uniform(-10, 10)); self.step(0, turn); yield (0.0, 0.0, turn, 0.0), [], False
        if not asked and self.robot_said == 'on': asked = True
        if asked and not self.circ['family_here']:                           # (6A) nobody is there to hear it
            self.events.append('asked on: nobody home'); self.asked_log.append((self.day, 'nobody')); return
        if asked and self.rng.random() < self.circ['refuse_p']:              # (6A) 'no' - and nothing happens
            self.events.append('asked on: refused'); self.asked_log.append((self.day, 'refused')); yield (0.0, 0.0, 0.0, 0.0), [('no', 0)], False; return
        if asked: self.events.append('understood on: light'); self.asked_log.append((self.day, 'light')); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False
        if asked or (most is None and self.circ['family_here'] and self.rng.random() < 0.5): yield from self.light_on()
'''
NEW_DW = '''    def dark_wait(self, most=None):
        """(life 7A step 4) in a dark room the person waits a little. Its clear 'on' or a loud call reaches them (if home, if listening).
        They acknowledge first ('yes'), then follow through after a delay (2-6 moments) with keep_p; else the promise is missed and
        nothing more happens. A word says WHAT it wants; after a call alone they come and must guess (guess_p): light, or they
        misunderstand (a word back, picked up). 'no' (refuse_p) and nobody home as before. The word wins by being understood, not by speed."""
        asked = called = False; self.speak('dark', p=0.4); self.called = False; c = self.circ
        for _ in range(most or int(self.rng.integers(2, 6))):
            if self.robot_said == 'on': asked = True; break
            if self.called: called = True; break
            turn = float(self.rng.uniform(-10, 10)); self.step(0, turn); yield (0.0, 0.0, turn, 0.0), [], False
        if not asked and self.robot_said == 'on': asked = True
        if not asked and self.called: called = True
        if not (asked or called):
            if most is None and c['family_here'] and self.rng.random() < 0.5: yield from self.light_on()
            return
        kind = 'asked on' if asked else 'called'
        if not c['family_here']:                                             # (6A) nobody is there to hear it
            self.events.append(kind + ': nobody home'); self.asked_log.append((self.day, 'nobody')); return
        if self.rng.random() < c['refuse_p']:                                # (6A) 'no' - and nothing happens
            self.events.append(kind + ': refused'); self.asked_log.append((self.day, 'refused')); yield (0.0, 0.0, 0.0, 0.0), [('no', 0)], False; return
        self.events.append(kind + ': "yes" (acknowledged)'); self.ack_log.append((self.day, kind)); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False
        delay = int(self.rng.integers(c['delay'][0], c['delay'][1] + 1)); kept = self.rng.random() < c['keep_p']
        for _ in range(delay):                                               # the promise takes a while (it may call again meanwhile: the records see that)
            turn = float(self.rng.uniform(-10, 10)); self.step(0, turn); yield (0.0, 0.0, turn, 0.0), [], False
        if not kept:
            self.events.append(kind + ': the promise is missed, nothing follows'); self.asked_log.append((self.day, 'missed')); return
        if called and self.rng.random() >= c['guess_p']:                     # they came, but what does it want? a guess that misses
            w = str(self.rng.choice(['up', 'dog', 'tea'])); self.events.append(kind + ': misunderstood ("' + w + '")'); self.asked_log.append((self.day, 'misread'))
            yield (0.0, 0.0, 0.0, 0.0), [(w, 0)], False; return
        self.events.append(kind + ': the light (promise kept)'); self.asked_log.append((self.day, 'light')); yield from self.light_on()
'''
patch('school/homelife.py', [
    (OLD_DW, NEW_DW),
    ("        self.circ = {'broken': set(), 'family_here': True, 'refuse_p': 0.0, 'held_p': 0.0, 'lit_p': 0.0}",
     "        self.circ = {'broken': set(), 'family_here': True, 'refuse_p': 0.0, 'held_p': 0.0, 'lit_p': 0.0, 'keep_p': 0.8, 'guess_p': 0.5, 'delay': (2, 6)}; self.called = False; self.ack_log = []   # (life 7A step 4)"),
    ("        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1\n",
     "        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1\n"
     "        c['keep_p'], c['guess_p'], c['delay'] = 0.8, 0.5, (2, 6)                 # (life 7A step 4) a promise is mostly kept, after a while; a call alone is a guess\n"),
    ("        if word is None and self.lenient is not None and guess in self.ECHO_WORDS and close >= self.lenient:\n",
     "        if word is None and loud and self.dark_here() and self.circ['family_here'] and self.rng.random() < lp:   # (life 7A step 4) a loud sound in the dark: a call; dark_wait answers it\n"
     "            self.called = True; self.call_stats['calls'] += 1; self.events.append('it called out in the dark')\n"
     "        if word is None and self.lenient is not None and guess in self.ECHO_WORDS and close >= self.lenient:\n"),
])

patch('school/talk.py', [
    ("        self.open.append([idx, float(m.get('lit', 0.0)), bool(cmd[2]) and free, bool(said), 5])   # the consequence comes later: light within 5 moments, a reply next moment",
     "        self.open.append([idx, float(m.get('lit', 0.0)), bool(cmd[2]) and free, bool(said), self.HORIZON])   # the consequence comes later: light within HORIZON moments, a reply next moment"),
    ("        self.open = []                                                  # (life 7A step 2)",
     "        self.open = []; self.HORIZON = 8                                # (life 7A step 2; step 4: a kept promise comes 2-6 moments after the 'yes')"),
    ("            if left == 5:                                                   # the moment right after: reply, bump, praise, feel",
     "            if left == self.HORIZON:                                        # the moment right after: reply, bump, praise, feel"),
    ("c['lit5'] = bool(came); c['after'] = 6 - left; net.note_at(idx, cons=c)",
     "c['lit5'] = bool(came); c['after'] = self.HORIZON + 1 - left; net.note_at(idx, cons=c)"),
])

patch('tests/test_records7.py', [
    ("res = [c for c in cons[:N - 6] if c is not None]; print('resolved cons', len(res), 'of', N - 6)\nassert len(res) == N - 6",
     "res = [c for c in cons[:N - 9] if c is not None]; print('resolved cons', len(res), 'of', N - 9)\nassert len(res) == N - 9"),
    ("print('chains still open', len(tk.open), '(<= 5)'); assert len(tk.open) <= 5",
     "print('chains still open', len(tk.open), '(<= 8)'); assert len(tk.open) <= 8"),
])
print('applied')
