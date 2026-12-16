#!/usr/bin/env python3
"""(2026-12-13) 7C alone stretches and the near-or-far person, in the 7C code copy.
  homelife: self.person (where the person is when it is not carried), person_near() (same room or the next room within 5 m),
            situation() for the records; its sound reaches a person only when near (hear_robot); a call in the dark heard by a person near
            is answered after 2-6 moments: they come and put the light on (keep_p), else the promise is missed;
            alone(n): the person leaves (another room, or out) for n moments, in the evening often with the light off; alone_stats per day;
            an alone day: the person leaves after the second visit and comes back for the evening.
  run_life: --alone N (the first stretch), --alone_grow G (more each day, up to 150), --alone_day K (every K-th day alone from the 2nd week);
            log['days'][-1]['alone'].
  liveview/viewer: f.person (the person's place when away), f.alone; the 3D person stands where they are."""
import io, os, re, shutil
ROOT = '/app/workspace/living-net7c'; EV = '/app/workspace/living-net-eval'
BK = '/app/local/checks/life7c/pre_alone'; os.makedirs(BK, exist_ok=True)

def patch(path, edits, bk):
    s = io.open(path, encoding='utf-8').read()
    if any(new in s for old, new in edits if new != old): print('already:', path); return
    shutil.copy(path, os.path.join(BK, bk))
    for old, new in edits:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new)
    io.open(path, 'w', encoding='utf-8').write(s); print('patched', path)

H = os.path.join(ROOT, 'school', 'homelife.py')
patch(H, [
  ("        self.last_press = None; self.asked_log = []\n",
   "        self.last_press = None; self.asked_log = []\n"
   "        self.person, self.alone_now, self.alone_len, self.alone_day, self.answer_q, self.lost_calls = None, False, 0, False, None, 0   # (7C) the person when it is not carried; alone stretches\n"
   "        self.alone_stats = self._alone0()\n"),
  ("    def hear_robot(self, word, guess=None, close=0.0, loud=False, level=1.0):\n",
   "    # ------------------------------------------------------------ (7C) the person near or far; alone stretches\n"
   "    def _alone0(self): return {'moments': 0, 'moved': 0, 'presses': 0, 'pushes': 0, 'bumps': 0, 'calls': 0, 'lost': 0, 'answered': 0, 'lit': 0, 'newSeen': 0}\n\n"
   "    def person_xy(self):\n"
   "        \"\"\"where the person is: with it while they carry it, else where they stood or went; None: out of the house\"\"\"\n"
   "        return (self.x, self.y) if self.driver == 'carrier' else self.person\n\n"
   "    def person_near(self):\n"
   "        \"\"\"a person is near enough to hear it: at home, in this room or the next one (through a door) within 5 m\"\"\"\n"
   "        if not self.circ['family_here']: return False\n"
   "        p = self.person_xy()\n"
   "        if p is None: return False\n"
   "        r0, r1 = self.w.room_of(self.x, self.y), self.w.room_of(p[0], p[1])\n"
   "        return r0 == r1 or (math.hypot(p[0] - self.x, p[1] - self.y) < 5.0 and len(self.w.path(r0, r1)) <= 1)\n\n"
   "    def situation(self):\n"
   "        \"\"\"(7C) the situation of a decision, for its records: dark, the distance to a working switch, a dead switch here, a person near, free, alone\"\"\"\n"
   "        r = self.w.room_of(self.x, self.y); sx, sy, _ = self.STAND2[r] if r in self.circ['broken'] else self.STAND[r]\n"
   "        return {'dark': bool(self.dark_here()), 'dSw': round(math.hypot(sx - self.x, sy - self.y), 2), 'dead': r in self.circ['broken'], 'near': bool(self.person_near()), 'free': self.driver == 'self', 'alone': bool(self.alone_now)}\n\n"
   "    def person_light(self):\n"
   "        \"\"\"(7C) the person comes and puts the light on (a working switch; they know the other one)\"\"\"\n"
   "        r = self.w.room_of(self.x, self.y); self.lights[r] = True; self.person = tuple(self.STAND[r][:2]); self.events.append('the person came and put the light on')\n"
   "        self.call_stats['answered'] += 1; self.asked_log.append((self.day, 'light'))\n"
   "        if self.alone_now: self.alone_stats['answered'] += 1\n\n"
   "    def _free_step(self):\n"
   "        \"\"\"(7C) one moment on its own commands, with the call-and-answer: a call heard by a person near gets 'yes' and, 2-6 moments later, the light\"\"\"\n"
   "        c = self.circ; said = []\n"
   "        if self.called and self.answer_q is None:\n"
   "            self.called = False; self.answer_q = int(self.rng.integers(c['delay'][0], c['delay'][1] + 1)); self.events.append('called: \"yes\" (they are coming)'); self.ack_log.append((self.day, 'called')); said.append(('yes', 0))\n"
   "        elif self.answer_q is not None:\n"
   "            self.answer_q -= 1\n"
   "            if self.answer_q <= 0:\n"
   "                self.answer_q = None\n"
   "                if self.rng.random() < c['keep_p'] and self.dark_here(): self.person_light(); said += [('light', 0), ('on', 0)]\n"
   "                elif self.dark_here(): self.events.append('called: the promise is missed, nothing follows'); self.asked_log.append((self.day, 'missed'))\n"
   "        fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press)\n"
   "        if self.alone_now:\n"
   "            st = self.alone_stats; st['moments'] += 1; st['moved'] += int(mv > 0.02); st['presses'] += int(bool(p)); st['pushes'] += int(self.pushed is not None and self.pushed[1] == 'self'); st['bumps'] += int(bool(self.bump)); st['lit'] += int(not self.dark_here())\n"
   "        return (mv, 0.0, turn, 1.0 if press else 0.0), said, p\n\n"
   "    def alone(self, n):\n"
   "        \"\"\"(7C) the person leaves it for n moments: to another room (70%) or out of the house; in the evening the light often goes off as they leave.\n"
   "        Its own commands move it; a call reaches them only if they are near. Then they are back where it is.\"\"\"\n"
   "        if n <= 0: return\n"
   "        r = self.w.room_of(self.x, self.y); here = (self.x, self.y)\n"
   "        if self.rng.random() < 0.7:\n"
   "            others = [i for i in range(len(self.w.rooms)) if i != r]; r2 = int(self.rng.choice(others)); self.person = tuple(self.STAND[r2][:2]); self.events.append(f'the person leaves it alone and goes to the {self.w.ROOMS[r2]}')\n"
   "        else: self.person = None; self.events.append('the person leaves the house; it is alone')\n"
   "        if self.hour >= 19.0 and self.lights[r] and self.rng.random() < 0.5: self.lights[r] = False; self.events.append('the light goes off as they leave')\n"
   "        self.driver = 'self'; self.alone_now = True; h0 = self.hour; self.answer_q = None; self.called = False\n"
   "        for k in range(n):\n"
   "            self.hour = min(22.4, h0 + k * 0.035)\n"
   "            yield self._free_step()\n"
   "        self.alone_now = False; self.driver = 'carrier'; self.person = None; self.answer_q = None; self.events.append('the person is back with it')\n"
   "        self.speak('up', p=0.8); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False\n\n"
   "    def hear_robot(self, word, guess=None, close=0.0, loud=False, level=1.0):\n"),
  ("        self.robot_said = None; lp = self.listening * min(1.0, 0.4 + 0.6 * max(0.0, float(level)))\n",
   "        self.robot_said = None; lp = self.listening * min(1.0, 0.4 + 0.6 * max(0.0, float(level)))\n"
   "        if not self.person_near():                                           # (7C) nobody near enough: its sound reaches no one\n"
   "            if loud or word is not None:\n"
   "                self.events.append('nobody near to hear it'); self.lost_calls += 1\n"
   "                if loud and self.dark_here() and self.alone_now: self.alone_stats['lost'] += 1\n"
   "            return\n"
   "        if loud and self.dark_here() and self.alone_now: self.alone_stats['calls'] += 1\n"),
  ("        self.driver = 'self'; self.speak('down', p=0.5)\n"
   "        for _ in range(n):\n"
   "            if self.robot_said == 'go': break\n"
   "            fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press)\n"
   "            yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p\n",
   "        self.driver = 'self'; self.speak('down', p=0.5); self.person = (x0, y0)   # (7C) the person stands where they put it down\n"
   "        for _ in range(n):\n"
   "            if self.robot_said == 'go': break\n"
   "            yield self._free_step()                                            # (7C) with the call-and-answer\n"),
  ("        self.press_boost = 0.5 if d <= 10 else 0.25 if d <= 20 else 0.0; self.day_tries = 0; self.curtains = {}   # (6A day)\n",
   "        self.press_boost = 0.5 if d <= 10 else 0.25 if d <= 20 else 0.0; self.day_tries = 0; self.curtains = {}   # (6A day)\n"
   "        self.alone_stats = self._alone0(); self.lost_calls = 0; self.person = None; self.alone_now = False; self.answer_q = None   # (7C)\n"),
  ("        self.x, self.y, self.h = 1.2, 6.6, -math.pi / 2; self.lights = [False] * len(self.w.rooms)\n"
   "        self.speak('morning', p=0.8)\n"
   "        for hour, thing, word in plan:\n",
   "        self.x, self.y, self.h = 1.2, 6.6, -math.pi / 2; self.lights = [False] * len(self.w.rooms)\n"
   "        self.speak('morning', p=0.8)\n"
   "        alone_at = int(self.rng.integers(1, max(2, len(plan) - 1))) if self.alone_len > 0 else -1   # (7C) after which visit the person leaves it alone\n"
   "        if self.alone_day and self.alone_len > 0: alone_at = 1; plan = plan[:2] + plan[-2:]      # (7C) an alone day: after the second visit until the evening\n"
   "        for vi, (hour, thing, word) in enumerate(plan):\n"
   "            if vi == alone_at + 1 and alone_at >= 0:\n"
   "                for mv, said, p in self.alone(self.alone_len * (3 if self.alone_day else 1)): yield self.moment(mv, said)\n"),
], 'homelife.py')

R = os.path.join(ROOT, 'school', 'run_life.py')
s = io.open(R, encoding='utf-8').read()
m = re.search(r"    ap\.add_argument\('--sound_only'", s); assert m, 'sound_only flag missing (apply patch_life7b_soundonly first)'
line = s[m.start():s.index('\n', m.start()) + 1]
patch(R, [
  (line, "    ap.add_argument('--alone', type=int, default=0, help='(7C) moments the person leaves it alone on the first day of this run (0: never); grows by --alone_grow a day up to 150'); ap.add_argument('--alone_grow', type=int, default=10); ap.add_argument('--alone_day', type=int, default=7, help='(7C) from the second week every K-th day is an alone day (3x the stretch, the middle of the day skipped)')\n" + line),
  ("        if a.family: log['days'][-1]['family'] = dict(home.family_stats, subP=home.sub_p, calls=getattr(home, 'call_stats', None))",
   "        if getattr(home, 'alone_stats', None) and home.alone_len > 0: log['days'][-1]['alone'] = dict(home.alone_stats, len=home.alone_len, aloneDay=bool(home.alone_day), lostCalls=home.lost_calls)   # (7C)\n"
   "        if a.family: log['days'][-1]['family'] = dict(home.family_stats, subP=home.sub_p, calls=getattr(home, 'call_stats', None))"),
], 'run_life.py')
# where a day starts: set the alone length for the day (needs the day loop's 'day' and the first day of this process)
s = io.open(R, encoding='utf-8').read()
if 'home.alone_len = ' not in s:
    m = re.search(r"\n(\s+)for m in home\.live_day\(\):\s*\n", s)
    assert m, 'live_day loop not found'
    # find the talk branch's day loop: the line that creates Talk for the day
    k = s.index("tk = Talk(net, home, gemini, listener('train', a.world, a.family), seed=a.seed * 1000 + day)")
    ls = s.rfind('\n', 0, k) + 1; ind = s[ls:k]
    ins = f"{ind}if not hasattr(home, '_day0'): home._day0 = day                                   # (7C) the first day of this process\n{ind}home.alone_len = (min(150, a.alone + a.alone_grow * (day - home._day0)) if a.alone > 0 else 0); home.alone_day = bool(a.alone > 0 and a.alone_day > 0 and day - home._day0 >= 7 and (day - home._day0) % a.alone_day == 3)\n"
    s = s[:ls] + ins + s[ls:]; io.open(R, 'w', encoding='utf-8').write(s); print('run_life: alone length per day')

L = os.path.join(ROOT, 'school', 'liveview.py')
patch(L, [
  ("             'sounding': list(getattr(L, 'heard_now', []) or []), 'place': [pk, round(float(pl[pk]), 3)],",
   "             'sounding': list(getattr(L, 'heard_now', []) or []), 'place': [pk, round(float(pl[pk]), 3)],\n"
   "             **({'person': [round(L.person[0], 2), round(L.person[1], 2)]} if (L is not None and driver != 'carried' and getattr(L, 'person', None) is not None) else {}), **({'alone': True} if getattr(L, 'alone_now', False) else {}),   # (7C)"),
], 'liveview.py')

V = os.path.join(EV, 'viewer', 'index.html')
patch(V, [
  ("  S.objs.man.visible = carried;\n  if (carried) { S.objs.man.position.copy(P(x - Math.cos(h) * 0.45, y - Math.sin(h) * 0.45)); S.objs.man.rotation.y = -h; }",
   "  S.objs.man.visible = carried || !!f.person;                                   // (7C) the person stands where they are while it is on its own\n"
   "  if (carried) { S.objs.man.position.copy(P(x - Math.cos(h) * 0.45, y - Math.sin(h) * 0.45)); S.objs.man.rotation.y = -h; }\n"
   "  else if (f.person) { S.objs.man.position.copy(P(f.person[0], f.person[1])); S.objs.man.rotation.y = -Math.atan2(y - f.person[1], x - f.person[0]); }"),
], 'index.html')
print('done')
