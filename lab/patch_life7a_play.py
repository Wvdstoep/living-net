"""life 7A step 5 (12 Dec 2026): self-initiated play. living-net7 only.
  world.py:  BABY7 = the baby home with two toys it can push: a ball (living room) and a teddy (bedroom); words 'ball', 'teddy'
             (their ids come from the toddler list, so a family self keeps every number)
  homelife:  Home7 (HomeLife in BABY7); step(): a movable thing right in front of a mover is pushed along its heading (the ball
             0.35 m and it keeps rolling 3 more moments, slowing; the teddy 0.15 m, stays); who pushed is recorded (self / carrier);
             the ball's rolling is heard (a soft rumble); check carries push / rolling / toys
  body_state: a push by its own drive = active (the activity trace) and a little progress (the thing moved as it meant)
  run_life:  --world baby7; world_words; life_class; the day summary counts pushes per toy by itself and by the carrier
  liveview:  the map of any named world
"""
import os, sys, shutil
R = '/app/workspace/living-net7'; CK = '/app/local/checks/life7'; os.makedirs(CK, exist_ok=True)

def patch(path, pairs):
    p = os.path.join(R, path); s = open(p).read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1 and not (n == 2 and 'rumble' in new): sys.exit(f'{path}: anchor found {n}x: {old[:70]!r}')
        s = s.replace(old, new)                                           # the rumble goes into both hearing paths
    open(p, 'w').write(s)

if 'BABY7' in open(os.path.join(R, 'school/world.py')).read(): sys.exit('already applied')
for f in ('school/world.py', 'school/homelife.py', 'livingnet/body_state.py', 'school/run_life.py', 'school/liveview.py'):
    shutil.copy(os.path.join(R, f), os.path.join(CK, os.path.basename(f) + '.pre_play'))

patch('school/world.py', [
    ("WORLDS = {'baby': BABY, 'toddler': TODDLER}",
     "# ------------------------------------------------------------------ (life 7A step 5) the baby home with two toys it can push itself\n"
     "BABY7_THINGS = BABY_THINGS + [('ball', 1, 6.4, 2.4, (0.95, 0.45, 0.1), 0.3, 0.3, None, None), ('teddy', 2, 2.4, 6.4, (0.7, 0.5, 0.3), 0.5, 0.4, None, None)]\n"
     "BABY7 = World('baby home with toys', (8.0, 8.0), BABY_ROOMS, _baby_walls(), BABY_DOORS, BABY7_THINGS, BABY_WORDS + ['ball', 'teddy'], BABY_SPOKEN, movable=('ball', 'teddy'))\n"
     "PUSH = {'ball': (0.35, 3), 'teddy': (0.15, 0)}                           # how far a push moves it, and how many moments it keeps rolling\n\n"
     "WORLDS = {'baby': BABY, 'toddler': TODDLER, 'baby7': BABY7}"),
])

patch('school/homelife.py', [
    ("from school.world import BABY as BABY_WORLD, TODDLER as TODDLER_WORLD, BABY_SPOKEN",
     "from school.world import BABY as BABY_WORLD, TODDLER as TODDLER_WORLD, BABY_SPOKEN, BABY7 as BABY7_WORLD, PUSH"),
    ("        self.circ = {'broken': set(), 'family_here': True,",
     "        self.rolling = {}; self.push_stats = {}; self.pushed = None       # (life 7A step 5) toys in motion; pushes per toy by 'self' / 'carrier'\n"
     "        self.circ = {'broken': set(), 'family_here': True,"),
    ("        if self.driver == 'self' and fwd > 0.1 and moved < 0.02: self.bump = True   # (life 7A) it drove itself into a wall or a thing: felt, heard, and learned at night\n",
     "        if self.driver == 'self' and fwd > 0.1 and moved < 0.02: self.bump = True   # (life 7A) it drove itself into a wall or a thing: felt, heard, and learned at night\n"
     "        if fwd > 0.05 and self.w.movable: self._push()                        # (life 7A step 5) a toy right in front of a mover goes along\n"),
    ("    def _thud(self, mix, ms=60, loud=9000.0):",
     "    def _push(self):\n"
     "        \"\"\"(life 7A step 5) a movable thing within 0.45 m and 40 deg in front is pushed along the heading if the floor is free\"\"\"\n"
     "        for name in self.w.movable:\n"
     "            if name in self.hidden: continue\n"
     "            x, y, r = self.pos[name]; dx, dy = x - self.x, y - self.y; d = math.hypot(dx, dy)\n"
     "            a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)\n"
     "            if d > 0.45 or a > math.radians(40): continue\n"
     "            far, roll = PUSH.get(name, (0.15, 0)); nx, ny = x + far * math.cos(self.h), y + far * math.sin(self.h)\n"
     "            if not self.w.free(nx, ny): nx, ny = x, y\n"
     "            self.pos[name] = (nx, ny, self.w.room_of(nx, ny)); who = 'self' if self.driver == 'self' else 'carrier'\n"
     "            self.push_stats.setdefault(name, {'self': 0, 'carrier': 0})[who] += 1; self.pushed = (name, who); self.events.append(f'{name} pushed ({who})')\n"
     "            if roll: self.rolling[name] = [math.cos(self.h), math.sin(self.h), far, roll]\n\n"
     "    def _roll(self):\n"
     "        \"\"\"(life 7A step 5) a rolling toy goes on by itself, slowing, until it stops or meets a wall\"\"\"\n"
     "        for name, st in list(self.rolling.items()):\n"
     "            cx, cy, far, left = st; far *= 0.6; x, y, r = self.pos[name]; nx, ny = x + far * cx, y + far * cy\n"
     "            if self.w.free(nx, ny): self.pos[name] = (nx, ny, self.w.room_of(nx, ny))\n"
     "            else: left = 0\n"
     "            st[2], st[3] = far, left - 1\n"
     "            if st[3] <= 0: del self.rolling[name]\n\n"
     "    def _rumble(self, mix, ms=300, loud=2500.0):\n"
     "        \"\"\"(life 7A step 5) the soft rumble of the ball rolling\"\"\"\n"
     "        n = min(mix.shape[1], int(sw.SR * ms / 1000)); x = self.rng.standard_normal(n).astype(np.float32)\n"
     "        for _ in range(4): x = np.convolve(x, np.ones(12, np.float32) / 12, mode='same')\n"
     "        x = x / (np.abs(x).max() + 1e-6) * loud * np.hanning(n).astype(np.float32); mix[:, :n] += x[None]\n\n"
     "    def _thud(self, mix, ms=60, loud=9000.0):"),
    ("        if getattr(self, 'bump', False): self._thud(mix)                       # (life 7A) the knock of its own bump\n"
     "        return np.clip(mix, -32768, 32767).astype(np.int16)",
     "        if getattr(self, 'bump', False): self._thud(mix)                       # (life 7A) the knock of its own bump\n"
     "        if 'ball' in self.rolling or (self.pushed and self.pushed[0] == 'ball'): self._rumble(mix)   # (life 7A step 5) the ball rolls\n"
     "        return np.clip(mix, -32768, 32767).astype(np.int16)"),
    ("    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):\n",
     "    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):\n"
     "        if self.rolling: self._roll()                                        # (life 7A step 5) toys in motion move on before the picture is taken\n"),
    ("'driver': self.driver, 'events': self.events, 'bump': bool(getattr(self, 'bump', False)),   # (life 7A)",
     "'driver': self.driver, 'events': self.events, 'bump': bool(getattr(self, 'bump', False)),   # (life 7A)\n"
     "                       'push': self.pushed, 'rolling': sorted(self.rolling), 'toys': {n: [round(self.pos[n][0], 2), round(self.pos[n][1], 2)] for n in self.w.movable if n not in self.hidden},   # (life 7A step 5)"),
    ("        m['speech'] = self.speech_now; m['praised'] = self.praised; self.praised = False; self.events = []; self.bump = False   # (life 7A) the bump was felt this moment",
     "        m['speech'] = self.speech_now; m['praised'] = self.praised; self.praised = False; self.events = []; self.bump = False; self.pushed = None   # (life 7A) the bump / push was felt this moment"),
    ("class HomeLife:\n    DAY_TRIES = 16",
     "class Home7:\n"
     "    \"\"\"(life 7A step 5) the baby home with two toys it can push itself (school/world.BABY7); everything else as HomeLife\"\"\"\n"
     "    def __new__(cls, *a, **k): k.setdefault('world', BABY7_WORLD); return HomeLife(*a, **k)\n\n"
     "class HomeLife:\n    DAY_TRIES = 16"),
])

patch('livingnet/body_state.py', [
    ("    pain = 1.0 if m['check'].get('bump') else 0.0                                            # (life 7A) it ran into something\n",
     "    pain = 1.0 if m['check'].get('bump') else 0.0                                            # (life 7A) it ran into something\n"
     "    push = m['check'].get('push')\n"
     "    if push and push[1] == 'self': active = 1.0; progress = max(progress, 0.3)              # (life 7A step 5) it moved a toy itself: its own doing, and a small want met\n"),
])

patch('school/run_life.py', [
    ("    if world == 'toddler':\n        from school.toddlerlife import ToddlerLife; return ToddlerLife\n    return HomeLife",
     "    if world == 'toddler':\n        from school.toddlerlife import ToddlerLife; return ToddlerLife\n"
     "    if world == 'baby7':\n        from school.homelife import Home7; return Home7                     # (life 7A step 5) the baby home with toys\n"
     "    return HomeLife"),
    ("    return (TODDLER if world == 'toddler' else BABY).WORDS",
     "    from school.world import WORLDS; return WORLDS.get(world, BABY).WORDS"),
    ("choices=['baby', 'toddler']", "choices=['baby', 'toddler', 'baby7']"),
    ("                if r.get('dec'):                                                                     # (life 7A step 2) the chains of the day",
     "                if m['check'].get('push'):                                                           # (life 7A step 5) toys moved today, by it / by the carrier\n"
     "                    pl = ts.setdefault('play', {}); nm, who = m['check']['push']; pl.setdefault(nm, {'self': 0, 'carrier': 0})[who] += 1\n"
     "                if r.get('dec'):                                                                     # (life 7A step 2) the chains of the day"),
])

patch('school/liveview.py', [
    ("        from school.world import BABY, TODDLER\n        SE.WORLD = TODDLER if world == 'toddler' else BABY",
     "        from school.world import BABY, TODDLER, WORLDS\n        SE.WORLD = WORLDS.get(world, BABY)                                 # (life 7A step 5) any named world"),
])
print('applied')
