"""life 6A, the day restructure (2026-12-12 13:10, living-net6 only). Measured in life 5: 7% of its moments are its own, 4 switch tries a
day, no own press in 8 days, the same 30 floor cells every day. This patch:
  free blocks   after almost every visit it is put down for 15-30 moments (was 40% of visits, 4 moments)
  day tries     up to 16 ladder tries by day: the curtains of the room it is in are closed (dark, or dusk-dim for stage 3), it tries,
                the curtains open again; the evening keeps its 6
  press boost   during a try, a try-out press 50% of free moments in the first 10 days, 25% to day 20, then the usual 20%: its diary
                gets its own presses with the light that follows (a try-out press is never a clean win: promotion stays honest)
  varied rooms  the switch of each room is placed once per life (any wall, away from the doors); the second switch and the viewer
                follow; the tests use the life's layout (homelife.LAYOUT)
"""
import os
NET = '/app/workspace/living-net6'

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:90], s.count(old))
        s = s.replace(old, new)
    open(path + '.tmp', 'w').write(s); os.replace(path + '.tmp', path); print('patched', path)

patch(f'{NET}/school/homelife.py', [
    ("def room_of(x, y): return (1 if x >= 4 else 0) + (2 if y >= 4 else 0)\n",
     "def room_of(x, y): return (1 if x >= 4 else 0) + (2 if y >= 4 else 0)\n"
     "LAYOUT = {}   # (6A) the life's switch layout {'switch': {room: (x, y)}, 'stand': {room: (x, y, face)}}; run_life fills it from its home so every test home is the same house\n"),
    ("    def __init__(self, seed=0, profile='gemini', sec=0.5, real=None, assets=None, ir_width=64, practice=0, talk=False, lessons=0, world=None, family=False):",
     "    DAY_TRIES = 16                                                           # (6A day) ladder tries by day, on top of the evening's\n\n"
     "    def __init__(self, seed=0, profile='gemini', sec=0.5, real=None, assets=None, ir_width=64, practice=0, talk=False, lessons=0, world=None, family=False, vary=True):"),
    ("        self.SWITCH2 = {i: self._switch2(r) for i, r in enumerate(self.w.rooms)}; self.STAND2 = {i: self._stand2(i) for i in self.SWITCH2}   # (6A) a second switch per room",
     "        self.SWITCH, self.STAND = dict(self.w.SWITCH), dict(self.w.STAND)      # (6A day) this life's switches: drawn once per life, any wall, away from the doors\n"
     "        if LAYOUT: self.SWITCH.update(LAYOUT['switch']); self.STAND.update(LAYOUT['stand'])\n"
     "        elif vary: self._vary_switches()\n"
     "        self.layout = {'switch': dict(self.SWITCH), 'stand': dict(self.STAND)}\n"
     "        self.SWITCH2 = {i: self._switch2(i) for i in range(len(self.w.rooms))}; self.STAND2 = {i: self._stand_for(i, *self.SWITCH2[i]) for i in self.SWITCH2}   # (6A) a second switch per room\n"
     "        self.curtains = {}; self.in_try = False; self.press_boost = 0.0; self.day_tries = 0   # (6A day) room -> daylight left (curtains closed); a ladder try is on; try-out press rate in a try"),
    ("    def _switch2(self, r):\n"
     "        \"\"\"(6A) the room's second switch: on the opposite wall from the first, the other way along it\"\"\"\n"
     "        x0, y0, x1, y1 = r['rect']; sx, sy = r['switch']\n"
     "        return ((x1 - 0.1) if sx < (x0 + x1) / 2 else (x0 + 0.1), (y0 + 3.0) if sy < y0 + 2 else (y0 + 1.0))\n\n"
     "    def _stand2(self, i):\n"
     "        sx, sy = self.SWITCH2[i]; x0, x1 = self.w.rooms[i]['rect'][0], self.w.rooms[i]['rect'][2]; face = 0.0 if sx > (x0 + x1) / 2 else math.pi\n"
     "        return (sx - 0.5 * math.cos(face), sy - 0.5 * math.sin(face), face)\n",
     "    def _wall_of(self, i, sx, sy):\n"
     "        \"\"\"which wall of room i a switch at (sx, sy) is on: 'E', 'W', 'N' or 'S'\"\"\"\n"
     "        x0, y0, x1, y1 = self.w.rooms[i]['rect']\n"
     "        return min((abs(sx - x1), 'E'), (abs(sx - x0), 'W'), (abs(sy - y1), 'N'), (abs(sy - y0), 'S'))[1]\n\n"
     "    def _switch2(self, i):\n"
     "        \"\"\"(6A) the room's second switch: on the opposite wall from the first, the other way along it\"\"\"\n"
     "        x0, y0, x1, y1 = self.w.rooms[i]['rect']; sx, sy = self.SWITCH[i]; w = self._wall_of(i, sx, sy)\n"
     "        if w in 'EW': return ((x0 + 0.1) if w == 'E' else (x1 - 0.1), (y0 + 3.0) if sy < y0 + 2 else (y0 + 1.0))\n"
     "        return ((x0 + 3.0) if sx < x0 + 2 else (x0 + 1.0), (y0 + 0.1) if w == 'N' else (y1 - 0.1))\n\n"
     "    def _stand_for(self, i, sx, sy):\n"
     "        \"\"\"where a person stands to press a switch at (sx, sy) of room i: 0.5 m in front of it, facing the wall\"\"\"\n"
     "        face = {'E': 0.0, 'W': math.pi, 'N': math.pi / 2, 'S': -math.pi / 2}[self._wall_of(i, sx, sy)]\n"
     "        return (sx - 0.5 * math.cos(face), sy - 0.5 * math.sin(face), face)\n\n"
     "    def _vary_switches(self):\n"
     "        \"\"\"(6A day) once per life: each room's switch on a wall drawn at random, near a corner (0.6-1.0 m or 3.0-3.4 m along the wall:\n"
     "        the doors are in the middle of the inner walls). The rooms of the toddler wing keep theirs.\"\"\"\n"
     "        for i in range(min(4, len(self.w.rooms))):\n"
     "            x0, y0, x1, y1 = self.w.rooms[i]['rect']; w = str(self.rng.choice(['E', 'W', 'N', 'S'])); u = float(self.rng.uniform(0.6, 1.0) if self.rng.random() < 0.5 else self.rng.uniform(3.0, 3.4))\n"
     "            sx, sy = {'E': (x1 - 0.1, y0 + u), 'W': (x0 + 0.1, y0 + u), 'N': (x0 + u, y1 - 0.1), 'S': (x0 + u, y0 + 0.1)}[w]\n"
     "            self.SWITCH[i] = (sx, sy); self.STAND[i] = self._stand_for(i, sx, sy)\n"),
    # every use of the room's switch goes through the life's layout
    ("for r, (sx, sy) in self.w.SWITCH.items()]", "for r, (sx, sy) in self.SWITCH.items()]"),
    ("            for which, (sx, sy) in ((1, self.w.SWITCH[r]), (2, self.SWITCH2[r])):", "            for which, (sx, sy) in ((1, self.SWITCH[r]), (2, self.SWITCH2[r])):"),
    ("sx, sy, face = self.STAND2[r] if r in self.circ['broken'] else self.w.STAND[r]", "sx, sy, face = self.STAND2[r] if r in self.circ['broken'] else self.STAND[r]"),
    ("        r = int(self.rng.integers(len(self.w.rooms))); sx, sy, face = self.w.STAND[r]; self.lights[r] = False; d = max(self.les",
     "        r = int(self.rng.integers(len(self.w.rooms))); sx, sy, face = self.STAND[r]; self.lights[r] = False; d = max(self.les"),
    ("        r = int(self.rng.integers(len(self.w.rooms))); sx, sy, face = self.w.STAND[r]; self.lights[r] = False; step = self.less",
     "        r = int(self.rng.integers(len(self.w.rooms))); sx, sy, face = self.STAND[r]; self.lights[r] = False; step = self.less"),
    ("        r = int(rg.integers(len(self.w.rooms))); sx, sy, face = self.w.STAND[r]\n",
     "        r = room if room is not None else int(rg.integers(len(self.w.rooms))); sx, sy, face = self.STAND[r]   # (6A day) room given: a try by day where it is\n"),
    ("            sx, sy, face = self.w.STAND[P['room']]; P = dict(P, x=sx - 1.2 * math.cos(face)", "            sx, sy, face = self.STAND[P['room']]; P = dict(P, x=sx - 1.2 * math.cos(face)"),
    # curtains: no daylight in that room
    ("        h = self.hour; day = max(0.0, min(1.0, (h - 6) / 1.5, (19.5 - h) / 1.5))   # daylight through the windows, dusk ~18-19.5\n",
     "        h = self.hour; day = max(0.0, min(1.0, (h - 6) / 1.5, (19.5 - h) / 1.5))   # daylight through the windows, dusk ~18-19.5\n"
     "        if room in self.curtains: day = min(day, self.curtains[room])       # (6A day) curtains closed: dark by day (or dusk-dim)\n"),
    # ladder_place / ladder_lesson take a room; the hour stays by day
    ("    def ladder_place(self, stage, rng=None):", "    def ladder_place(self, stage, rng=None, room=None):"),
    ("        return {'x': x, 'y': y, 'h': h, 'room': r, 'hour': 19.0 if stage == 3 else 21.0, 'target': None, 'steps': self.LADDER_STEPS[stage], 'words': [('light', 0)]}",
     "        return {'x': x, 'y': y, 'h': h, 'room': r, 'hour': self.hour if room is not None else (19.0 if stage == 3 else 21.0), 'target': None, 'steps': self.LADDER_STEPS[stage], 'words': [('light', 0)]}"),
    ("    def ladder_lesson(self, stage):", "    def ladder_lesson(self, stage, room=None):"),
    ("        P = self.ladder_place(stage)\n        if P is None: return\n        held = ", "        P = self.ladder_place(stage, room=room)\n        if P is None: return\n        held = "),
    ("        self.driver = 'self'; pressed_any = False\n        for _ in range(P['steps']):\n",
     "        self.driver = 'self'; pressed_any = False; self.in_try = True           # (6A day) talk.py may press more often in a try (press_boost)\n        for _ in range(P['steps']):\n"),
    ("        if lit: won = bool(self.lights[P['room']]) and not pressed_any; clean = won   # (6A) leaving a lit room alone is the clean win here\n",
     "        self.in_try = False\n        if lit: won = bool(self.lights[P['room']]) and not pressed_any; clean = won   # (6A) leaving a lit room alone is the clean win here\n"),
    # the day: tries by day with the curtains closed, free blocks after visits, the boost by age
    ("        if self.ladder_on and self.talk and 7.5 < self.hour < 18.0 and self.rng.random() < (0.7 if self.ladder == 2 else 0.15): yield from self.ladder_lesson(2)   # 'come to it' games by day\n",
     "        if self.ladder_on and self.talk and 7.5 < self.hour < 18.0 and self.rng.random() < (0.7 if self.ladder == 2 else 0.15): yield from self.ladder_lesson(2)   # 'come to it' games by day\n"
     "        if self.ladder_on and self.talk and 8.0 < self.hour < 18.5 and self.day_tries < self.DAY_TRIES:   # (6A day) the curtains close, it tries, they open\n"
     "            for _ in range(2 if self.ladder == 1 else 1):\n"
     "                s = self.ladder if self.rng.random() < 0.8 else max(1, self.ladder - 1)\n"
     "                if s == 2: yield from self.ladder_lesson(2); self.day_tries += 1; continue\n"
     "                r = self.w.room_of(self.x, self.y); self.curtains[r] = 0.33 if s == 3 else 0.0; self.lights[r] = False; self.events.append('the curtains are closed'); self.day_tries += 1\n"
     "                yield from self.ladder_lesson(s, room=r)\n"
     "                self.curtains.pop(r, None); self.events.append('the curtains are open')\n"),
    ("            if self.talk and self.rng.random() < 0.4:                   # puts it down a while: its own commands move it\n"
     "                self.events.append('put down')\n"
     "                yield from (self.moment(mv, said) for mv, said, p in self.put_down(back=False, asked=False))\n",
     "            if self.talk and self.rng.random() < 0.9:                   # (6A day) puts it down for a good while: its own commands move it (was 40%, 4 moments)\n"
     "                self.events.append('put down')\n"
     "                yield from (self.moment(mv, said) for mv, said, p in self.put_down(n=int(self.rng.integers(15, 31)), back=False, asked=False))\n"),
    ("        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1\n",
     "        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1\n"
     "        self.press_boost = 0.5 if d <= 10 else 0.25 if d <= 20 else 0.0; self.day_tries = 0; self.curtains = {}   # (6A day)\n"),
])

patch(f'{NET}/school/talk.py', [
    ("        try_press = free and self.explore > 0 and self.rng.random() < self.press_try       # and now and then it just presses, like a child (only in its life, not in tests)",
     "        pt = max(self.press_try, getattr(self.home, 'press_boost', 0.0)) if getattr(self.home, 'in_try', False) else self.press_try   # (6A day) more try-out presses in a try while young\n"
     "        try_press = free and self.explore > 0 and self.rng.random() < pt       # and now and then it just presses, like a child (only in its life, not in tests)"),
])

patch(f'{NET}/school/run_life.py', [
    ("            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); sx, sy = SWITCH[r]; d0 = math.hypot(sx - x, sy - y); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None",
     "            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); sx, sy = L.SWITCH[r]; d0 = math.hypot(sx - x, sy - y); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None"),
    ("            rr = room_of(L.x, L.y); closer.append(d0 - math.hypot(SWITCH[rr][0] - L.x, SWITCH[rr][1] - L.y))",
     "            rr = room_of(L.x, L.y); closer.append(d0 - math.hypot(L.SWITCH[rr][0] - L.x, L.SWITCH[rr][1] - L.y))"),
    ("x0, y0 = L.w.rooms[r]['rect'][:2]; sx, sy, face = L.w.STAND[r]\n", "x0, y0 = L.w.rooms[r]['rect'][:2]; sx, sy, face = L.STAND[r]\n"),
    ("ir_width=a.ir_width, practice=a.practice, talk=net.talk, lessons=a.lessons, family=a.family); log",
     "ir_width=a.ir_width, practice=a.practice, talk=net.talk, lessons=a.lessons, family=a.family)\n"
     "    from school import homelife as _HL; _HL.LAYOUT.update(home.layout); print('switch layout:', {r: tuple(round(v, 1) for v in s) for r, s in home.SWITCH.items()}, flush=True)   # (6A day) the tests live in the same house\n"
     "    log"),
])

patch(f'{NET}/school/world.py', [
    ("                           'switch': r['switch'], 'stand': r['stand'][:2]} for r in self.rooms],",
     "                           'switch': _lay('switch', i, r['switch']), 'stand': _lay('stand', i, r['stand'])[:2]} for i, r in enumerate(self.rooms)],   # (6A day) the life's layout, for the viewer"),
    ("RES = 0.1                                                              # 10 cm cells\n",
     "RES = 0.1                                                              # 10 cm cells\n\n\n"
     "def _lay(kind, i, default):\n"
     "    \"\"\"(6A day) the running life's switch layout if there is one (school.homelife.LAYOUT), else the world's default\"\"\"\n"
     "    try:\n"
     "        from school.homelife import LAYOUT\n"
     "        return LAYOUT[kind].get(i, default) if LAYOUT else default\n"
     "    except Exception: return default\n"),
])
print('6A day restructure patched')
""""""
