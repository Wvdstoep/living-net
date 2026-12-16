"""life 7A step 2 (12 Dec 2026): decision / execution / consequence records, one chain per moment. living-net7 only.
  net5:  note_at(i, **kv): write to an older diary page (a consequence is known only moments later); TAIL carries dec, exe, cons
  talk:  at every moment a decision record (what it drew, what the planner said, why) and an execution record (what it did);
         at the next moments the consequence of earlier moments is written back: the family's reply kind, a bump, praise,
         the light within 5 moments, the body after. A silent or still moment is a record too (an opportunity not taken).
  run_life: the day summary counts chains: opportunities, spoke, answered, presses, lit within 5, bumps
  liveview: frames carry dec and the last resolved cons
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

if 'def note_at' in open(os.path.join(R, 'livingnet/net5.py')).read(): sys.exit('already applied')
for f in ('livingnet/net5.py', 'school/talk.py', 'school/run_life.py', 'school/liveview.py'):
    shutil.copy(os.path.join(R, f), os.path.join(CK, os.path.basename(f) + '.pre_records'))

patch('livingnet/net5.py', [
    ("TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump')",
     "TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons')   # (life 7A step 2) the three records of a moment"),
    ("    def note(self, **kv):\n",
     "    def note_at(self, i, **kv):\n"
     "        \"\"\"(life 7A) write to an OLDER diary page i: a consequence is only known moments after the decision\"\"\"\n"
     "        d = self.diary; n = len(d['day'])\n"
     "        if i < 0 or i >= n: return\n"
     "        for k, v in kv.items(): L = d.setdefault(k, []); L += [None] * (n - len(L)); L[i] = v\n"
     "    def note(self, **kv):\n"),
])

patch('school/talk.py', [
    ("        self.body = net.body; self.prev_r = None; self.prev_lit = None; self.prev_surprise = 0.0\n",
     "        self.body = net.body; self.prev_r = None; self.prev_lit = None; self.prev_surprise = 0.0\n"
     "        self.open = []                                                  # (life 7A step 2) chains waiting for their consequence: (diary index, lit then, pressed, moments left)\n"),
    ("        ev = events_of(m, self.prev_r, self.home, self.prev_lit, self.prev_surprise); feel = self.body.step(**ev)   # (life 7A) what happened to it -> what it feels now\n",
     "        ev = events_of(m, self.prev_r, self.home, self.prev_lit, self.prev_surprise); feel = self.body.step(**ev)   # (life 7A) what happened to it -> what it feels now\n"
     "        self.cons_last = self._resolve(m, feel)                            # (life 7A step 2) what came of the last decisions, written back to their pages\n"),
    ("                if say_i is not None: u2 = self.rng.random();",
     "                th['say'] = say_i   # (life 7A step 2) the planner's say vote, for the record\n"
     "                if say_i is not None: u2 = self.rng.random();"),
    ("        if hasattr(self.home, 'hear_robot'): self.home.hear_robot(word, guess, close, loud=loud)\n        else: self.home.robot_said = word\n",
     "        if hasattr(self.home, 'hear_robot'): self.home.hear_robot(word, guess, close, loud=loud)\n        else: self.home.robot_said = word\n"
     "        dec = {'free': bool(free), 'p': round(float(p), 3), 'u': round(float(u), 3), 'why': why, 'plan': (None if th is None else {'say': bool(th.get('say')) if 'say' in th else None, 'wish': [round(v, 2) if not isinstance(v, bool) else v for v in th['_wish']] if '_wish' in th else None, 'steps': th.get('steps')}),\n"
     "               'try': bool(try_press)}                                           # (life 7A step 2) the decision: its draw against its urge, what the planner wished, why it speaks\n"
     "        exe = {'cmd': [round(cmd[0], 2), round(cmd[1], 1), bool(cmd[2])], 'said': bool(said), 'word': word, 'guess': guess, 'wclose': round(float(close), 3) if guess is not None else None, 'loud': bool(loud)}   # the execution: what left its body and mouth\n"
     "        net.note(dec=dec, exe=exe); idx = len(net.diary['day']) - 1\n"
     "        self.open.append([idx, float(m.get('lit', 0.0)), bool(cmd[2]) and free, bool(said), 5])   # the consequence comes later: light within 5 moments, a reply next moment\n"),
    ("        self.prev_r = {'tick': t, 'act': a, 'sayP': round(p, 3), 'said': bool(said), 'word': word, 'own': own, 'why': why, 'close': close, 'wav': wav, 'cmd': cmd,\n"
     "                'agency': net.agency(), 'free': free, 'think': th, 'feel': feel, 'feelEv': dict(self.body.last)}\n"
     "        return self.prev_r",
     "        self.prev_r = {'tick': t, 'act': a, 'sayP': round(p, 3), 'said': bool(said), 'word': word, 'own': own, 'why': why, 'close': close, 'wav': wav, 'cmd': cmd,\n"
     "                'agency': net.agency(), 'free': free, 'think': th, 'feel': feel, 'feelEv': dict(self.body.last), 'dec': dec, 'exe': exe, 'cons': self.cons_last}\n"
     "        return self.prev_r\n\n"
     "    def _resolve(self, m, feel):\n"
     "        \"\"\"(life 7A step 2) the consequence of earlier moments, from what this moment brought: the family's reply to the LAST moment's sound\n"
     "        (kind: yes / no / word / None), a bump, praise, the body now; and for each open chain whether the light came within 5 moments\"\"\"\n"
     "        net = self.net; lit = float(m.get('lit', 0.0)); words = [w for w, who in (m.get('words') or []) if who == 0]\n"
     "        kind = 'yes' if 'yes' in words else 'no' if 'no' in words else ('word' if words else None)\n"
     "        last = None; keep = []\n"
     "        for ch in self.open:\n"
     "            idx, lit0, pressed, said, left = ch; came = lit > lit0 + 0.3\n"
     "            if left == 5:                                                   # the moment right after: reply, bump, praise, feel\n"
     "                last = {'reply': kind if said else None, 'bump': bool(m['check'].get('bump')), 'praise': bool(m.get('praised')), 'feel': [round(v, 2) for v in feel[:3]], 'lit': came}\n"
     "                net.note_at(idx, cons=last)\n"
     "            if came or left == 1:                                           # settled: the light came, or 5 moments passed\n"
     "                d = net.diary.get('cons', []); c = dict(d[idx]) if idx < len(d) and d[idx] else {}; c['lit5'] = bool(came); c['after'] = 6 - left; net.note_at(idx, cons=c)\n"
     "            else: ch[4] -= 1; keep.append(ch)\n"
     "        self.open = keep; return last"),
])

patch('school/run_life.py', [
    ("                    fe['bumps'] = fe.get('bumps', 0) + int(bool(m['check'].get('bump')))   # (life 7A) how often it ran into things today",
     "                    fe['bumps'] = fe.get('bumps', 0) + int(bool(m['check'].get('bump')))   # (life 7A) how often it ran into things today\n"
     "                if r.get('dec'):                                                                     # (life 7A step 2) the chains of the day\n"
     "                    ch = ts.setdefault('chains', {'n': 0, 'free': 0, 'spoke': 0, 'answered': 0, 'pressed': 0, 'lit5': 0, 'plannerSay': 0}); ch['n'] += 1; ch['free'] += int(r['dec']['free']); ch['spoke'] += int(r['exe']['said'])\n"
     "                    ch['pressed'] += int(r['exe']['cmd'][2] and r['dec']['free']); ch['plannerSay'] += int(bool((r['dec'].get('plan') or {}).get('say')))\n"
     "                    c = r.get('cons') or {}; ch['answered'] += int(c.get('reply') is not None); ch['lit5'] += int(bool(c.get('lit5')))"),
])

patch('school/liveview.py', [
    ("             **({'feel': talk['feel'], 'feelEv': {k: v for k, v in talk['feelEv'].items() if v}} if talk and talk.get('feel') else {})}   # (life 7A) D,S,A,g and what moved them",
     "             **({'feel': talk['feel'], 'feelEv': {k: v for k, v in talk['feelEv'].items() if v}} if talk and talk.get('feel') else {}),   # (life 7A) D,S,A,g and what moved them\n"
     "             **({'dec': talk['dec'], 'exe': talk['exe'], 'cons': talk.get('cons')} if talk and talk.get('dec') else {})}   # (life 7A step 2) this moment's decision and execution; cons = what came of the LAST moment"),
])
print('applied')
