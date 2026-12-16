"""life 6A, step 1 (2026-12-12): the changing world, in the living-net6 copy only (life 5 runs on living-net, untouched).
A second switch in every room, a switch that can be broken for a day, a family that can be away or say no, the day's circumstances
drawn each morning (steady until day 8 / 12), and three new diary flags from talk.py: blocked, asked, failpress.
Nothing here tells the network what to conclude."""
import os
NET = '/app/workspace/living-net6'

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:90], s.count(old))
        s = s.replace(old, new)
    open(path + '.tmp', 'w').write(s); os.replace(path + '.tmp', path); print('patched', path)

patch(f'{NET}/school/homelife.py', [
    # state
    ("        self.ladder_today, self.cmd_explore, self.praised = [], False, False",
     "        self.ladder_today, self.cmd_explore, self.praised = [], False, False\n"
     "        self.circ = {'broken': set(), 'family_here': True, 'refuse_p': 0.0, 'held_p': 0.0, 'lit_p': 0.0}   # (6A) today's circumstances (circumstances())\n"
     "        self.last_press = None; self.asked_log = []                            # (6A) (room, which switch, worked); (day, outcome) of every 'on' it asked\n"
     "        self.SWITCH2 = {i: self._switch2(r) for i, r in enumerate(self.w.rooms)}; self.STAND2 = {i: self._stand2(i) for i in self.SWITCH2}   # (6A) a second switch per room"),
    # helpers + circumstances, placed before visible()
    ("    def visible(self, t):",
     "    def _switch2(self, r):\n"
     "        \"\"\"(6A) the room's second switch: on the opposite wall from the first, the other way along it\"\"\"\n"
     "        x0, y0, x1, y1 = r['rect']; sx, sy = r['switch']\n"
     "        return ((x1 - 0.1) if sx < (x0 + x1) / 2 else (x0 + 0.1), (y0 + 3.0) if sy < y0 + 2 else (y0 + 1.0))\n\n"
     "    def _stand2(self, i):\n"
     "        sx, sy = self.SWITCH2[i]; x0, x1 = self.w.rooms[i]['rect'][0], self.w.rooms[i]['rect'][2]; face = 0.0 if sx > (x0 + x1) / 2 else math.pi\n"
     "        return (sx - 0.5 * math.cos(face), sy - 0.5 * math.sin(face), face)\n\n"
     "    def circumstances(self):\n"
     "        \"\"\"(6A) drawn once a morning. The first week the world is steady; then a switch can be broken for the day (20%), from day 12 the\n"
     "        family can be out for the day (20%) or say no to 'on' (15% of asks). Nothing else changes; nothing is announced.\"\"\"\n"
     "        c, d, rg = self.circ, self.day, self.rng\n"
     "        c['broken'] = {int(rg.integers(len(self.w.rooms)))} if d >= 8 and rg.random() < 0.2 else set()\n"
     "        c['family_here'] = not (d >= 12 and rg.random() < 0.2); c['refuse_p'] = 0.15 if d >= 12 else 0.0\n"
     "        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1\n"
     "        self.events.append('today: ' + ('switch broken in ' + self.w.ROOMS[next(iter(c['broken']))] if c['broken'] else 'switches work') + (', family out' if not c['family_here'] else ''))\n\n"
     "    def visible(self, t):"),
    # the morning draws the day
    ("        self.day += 1; plan = list(self.PLAN)\n", "        self.day += 1; plan = list(self.PLAN); self.circumstances()                 # (6A)\n"),
    # the second switch is drawn
    ("for r, (sx, sy) in self.w.SWITCH.items()]",
     "for r, (sx, sy) in self.w.SWITCH.items()] + [(sx, sy, (1.0, 1.0, 1.0), (1.05, 1.35), 0.15, r, None) for r, (sx, sy) in self.SWITCH2.items()]   # (6A) both switches"),
    # a press: the nearest switch it faces; a broken one is felt but does nothing
    ("        if press:\n            r = self.w.room_of(self.x, self.y); sx, sy = self.w.SWITCH[r]; dx, dy = sx - self.x, sy - self.y\n"
     "            a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)\n"
     "            if math.hypot(dx, dy) < 0.8 and a < math.radians(50): self.lights[r] = not self.lights[r]; pressed = True\n",
     "        if press:                                                            # (6A) the nearest switch it faces, of the room's two; a broken one does nothing\n"
     "            r = self.w.room_of(self.x, self.y); best = None\n"
     "            for which, (sx, sy) in ((1, self.w.SWITCH[r]), (2, self.SWITCH2[r])):\n"
     "                dx, dy = sx - self.x, sy - self.y; a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi); d = math.hypot(dx, dy)\n"
     "                if d < 0.8 and a < math.radians(50) and (best is None or d < best[0]): best = (d, which)\n"
     "            if best is not None:\n"
     "                pressed = True; worked = not (best[1] == 1 and r in self.circ['broken'])\n"
     "                if worked: self.lights[r] = not self.lights[r]\n"
     "                else: self.events.append('press: nothing happens (broken switch)')\n"
     "                self.last_press = (r, best[1], worked)\n"),
    # the person knows which switch works today
    ("        r = self.w.room_of(self.x, self.y); sx, sy, face = self.w.STAND[r]\n        for _ in range(30):",
     "        r = self.w.room_of(self.x, self.y); sx, sy, face = self.STAND2[r] if r in self.circ['broken'] else self.w.STAND[r]   # (6A) the other switch when this one is broken\n        for _ in range(30):"),
    # the dark wait: nobody home, or no
    ("        asked = False; self.speak('dark', p=0.4)\n        for _ in range(most or int(self.rng.integers(2, 6))):\n            if self.robot_said == 'on': asked = True; break\n"
     "            turn = float(self.rng.uniform(-10, 10)); self.step(0, turn); yield (0.0, 0.0, turn, 0.0), [], False\n"
     "        if not asked and self.robot_said == 'on': asked = True\n"
     "        if asked: self.events.append('understood on: light'); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False\n"
     "        if asked or (most is None and self.rng.random() < 0.5): yield from self.light_on()\n",
     "        asked = False; self.speak('dark', p=0.4)\n        for _ in range(most or int(self.rng.integers(2, 6))):\n            if self.robot_said == 'on': asked = True; break\n"
     "            turn = float(self.rng.uniform(-10, 10)); self.step(0, turn); yield (0.0, 0.0, turn, 0.0), [], False\n"
     "        if not asked and self.robot_said == 'on': asked = True\n"
     "        if asked and not self.circ['family_here']:                           # (6A) nobody is there to hear it\n"
     "            self.events.append('asked on: nobody home'); self.asked_log.append((self.day, 'nobody')); return\n"
     "        if asked and self.rng.random() < self.circ['refuse_p']:              # (6A) 'no' - and nothing happens\n"
     "            self.events.append('asked on: refused'); self.asked_log.append((self.day, 'refused')); yield (0.0, 0.0, 0.0, 0.0), [('no', 0)], False; return\n"
     "        if asked: self.events.append('understood on: light'); self.asked_log.append((self.day, 'light')); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False\n"
     "        if asked or (most is None and self.circ['family_here'] and self.rng.random() < 0.5): yield from self.light_on()\n"),
    # a family that is out says nothing and echoes nothing
    ("    def speak(self, kind, room=None, p=1.0):\n",
     "    def speak(self, kind, room=None, p=1.0):\n        if not self.circ['family_here']: return                                  # (6A) nobody home today\n"),
    ("            if word not in ('stop', 'go', 'on'): self.reply = word",
     "            if word not in ('stop', 'go', 'on') and self.circ['family_here']: self.reply = word"),
])

patch(f'{NET}/school/talk.py', [
    ("        net.note(said=bool(said), vpic=vpic.half() if vpic is not None else None, selfdrive=bool(free), praised=bool(m.get('praised')))",
     "        blocked = bool(free and self.home.cmd[0] > 0.1 and m['move'][0] < 0.02)   # (6A) it wanted forward and did not move (a wall, or held)\n"
     "        lp = getattr(self.home, 'last_press', None); failpress = bool(lp is not None and not lp[2]); self.home.last_press = None\n"
     "        net.note(said=bool(said), vpic=vpic.half() if vpic is not None else None, selfdrive=bool(free), praised=bool(m.get('praised')),\n"
     "                 blocked=blocked, asked=bool(word == 'on'), failpress=failpress)"),
])
print('6A world patched')
