"""one-off (2026-12-12): the ladder - the switch skill taught in the order a child develops it (5 stages), praise as a reward
it hears, a fairer press rule, things named in the dark, a test per stage from day 1, and the baby gate asking stages 1-3.
Each edit must match exactly once."""
import os
NET = '/app/workspace/living-net'; EV = '/app/workspace/living-net-eval'

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    open(path + '.tmp', 'w').write(s); os.replace(path + '.tmp', path); print('patched', path)

LADDER = r'''
    # ------------------------------------------------------------ (2026-12-12) the ladder: the switch in the order a child develops it
    LADDER = {1: 'my press makes the light (put at the switch, facing it)', 2: 'go to what I see ("come to the dog!")',
              3: 'find the switch at dusk (it can see it) and press', 4: 'the switch in the dark, from close by',
              5: 'the switch in the dark, from anywhere in the room (the full test)'}
    LADDER_STEPS = {1: 3, 2: 9, 3: 10, 4: 10, 5: 16}

    def ladder_place(self, stage, rng=None):
        """where a try of this stage starts -> dict(x, y, h, room, hour, target, steps, words); rng: the tests bring their own"""
        rg = rng if rng is not None else self.rng
        if stage == 2:                                                       # a thing in this room (tests: any room), 1-2.5 m away, roughly facing it
            here = self.w.room_of(self.x, self.y) if rng is None else int(rg.integers(len(self.w.rooms)))
            ts = [t for t in self.things_now() if t[1] == here] or self.things_now()
            t = ts[int(rg.integers(len(ts)))]
            for _ in range(60):
                a = rg.uniform(-math.pi, math.pi); d = rg.uniform(1.0, 2.5); x, y = t[2] - d * math.cos(a), t[3] - d * math.sin(a)
                if self.w.free(x, y) and self.w.room_of(x, y) == t[1]: break
            else: return None
            w = [('come', 0), (t[0], 0)] if self.family else [(t[0], 0)]
            return {'x': x, 'y': y, 'h': a + rg.uniform(-0.5, 0.5), 'room': t[1], 'hour': 15.0, 'target': (t[0], t[2], t[3]), 'steps': self.LADDER_STEPS[2], 'words': w}
        r = int(rg.integers(len(self.w.rooms))); sx, sy, face = self.w.STAND[r]
        if stage == 1: x, y, h = sx, sy, face
        else:
            for _ in range(60):
                if stage == 5:
                    x0, y0 = self.w.rooms[r]['rect'][:2]; x, y = x0 + rg.uniform(0.4, 3.6), y0 + rg.uniform(0.4, 3.6); h = rg.uniform(-math.pi, math.pi)
                else:
                    d = rg.uniform(1.0, 2.0) if stage == 3 else rg.uniform(0.6, 1.5); o = rg.uniform(-0.9, 0.9)
                    x, y = sx - d * math.cos(face + o), sy - d * math.sin(face + o)
                    want = math.atan2(sy - y, sx - x); h = want + rg.uniform(-1, 1) * math.radians(40 if stage == 3 else 60)
                if self.w.free(x, y) and self.w.room_of(x, y) == r: break
            else: x, y, h = sx, sy, face
        return {'x': x, 'y': y, 'h': h, 'room': r, 'hour': 19.0 if stage == 3 else 21.0, 'target': None, 'steps': self.LADDER_STEPS[stage], 'words': [('light', 0)]}

    def ladder_won(self, stage, P):
        if stage == 2: return math.hypot(P['target'][1] - self.x, P['target'][2] - self.y) < 0.75
        return bool(self.lights[P['room']])

    def ladder_lesson(self, stage):
        """one try: carried to the start, put down, "light" / "come to the dog"; its own commands move it. It did it -> "good!"
        (praise it hears: a reward, like the light it sees). Not -> the guided hand (carried there; its arm pressed)."""
        P = self.ladder_place(stage)
        if P is None: return
        if stage != 2: self.hour = P['hour']; self.lights[P['room']] = False
        for t in self.walk(P['x'], P['y'], stop=0.2, listen=False, light=False): yield t
        a = math.degrees((P['h'] - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); yield (0.0, 0.0, a, 0.0), P['words'], False
        self.events.append(f'ladder {stage}: ' + self.LADDER[stage]); self.driver = 'self'; won = False
        st = self.ladder_stats.setdefault(str(stage), [0, 0]); st[0] += 1
        for _ in range(P['steps']):
            fwd, turn, press = self.cmd
            if stage == 1: fwd = 0.0                                         # at the switch: no need to drive
            mv, p = self.step(fwd, turn, press); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p
            if self.ladder_won(stage, P): won = True; break
        self.driver = 'carrier'; praise = ('good', 0) if self.family else ('yes', 0)
        if won:
            st[1] += 1; self.events.append(f'ladder {stage}: did it - good!')
            yield (0.0, 0.0, 0.0, 0.0), [praise, ('yes', 0), (P['target'][0], 0) if stage == 2 else ('light', 0)], False
        elif stage == 2:                                                     # carried to it and shown: "there is the dog"
            for t in self.walk(P['target'][1], P['target'][2], stop=0.6, listen=False, light=False): yield t
            yield (0.0, 0.0, 0.0, 0.0), [(P['target'][0], 0)], False
        else: yield from self.light_on()
        if stage == self.ladder:                                             # only tries at its stage now move it on (reviews and peeks do not)
            h = self.ladder_hist.setdefault(stage, []); h.append(int(won)); del h[:-12]
            if stage < 5 and len(h) >= 6 and sum(h[-6:]) >= 4: self.ladder += 1; self.events.append(f'ladder: next stage {self.ladder}')
            elif stage > 1 and len(h) >= 12 and sum(h) == 0: self.ladder -= 1; self.ladder_hist[self.ladder] = []; self.events.append(f'ladder: back to stage {self.ladder}')

    def ladder_evening(self):
        """the rhythm: most tries at its stage now, one review of an earlier stage, one peek at the next (stage 2 is a day game)"""
        f = self.ladder
        if f == 2: plan = [1, 3, 1]
        else:
            plan = [f] * 4; low = [s for s in (1, 3, 4) if s < f]
            if low: plan.append(int(self.rng.choice(low)))
            if f < 5 and f + 1 != 2: plan.append(f + 1)
        return plan[:max(1, self.lessons)]
'''

patch(f'{NET}/school/homelife.py', [
    ("        self.lesson_steps, self.lesson_step, self.lesson_streak = False, 1, 0",
     "        self.ladder_on, self.ladder, self.ladder_hist, self.ladder_stats = False, 1, {}, {}   # (2026-12-12) the ladder (ladder_lesson)\n        self.lesson_steps, self.lesson_step, self.lesson_streak = False, 1, 0"),
    ("    ECHO_WORDS = ('on', 'yes', 'no')", LADDER.lstrip('\n') + "\n    ECHO_WORDS = ('on', 'yes', 'no')"),
    ("        for _ in range(self.lessons if self.talk else 0):               # evening lessons at the switch\n            self.hour = self.rng.uniform(20.0, 22.3)\n            for mv, said, p in self.switch_lesson(): yield self.moment(mv, said)\n",
     "        if self.ladder_on and self.talk:                                 # (2026-12-12) the ladder's evening: its stage, a review, a peek\n            for s in self.ladder_evening():\n                for mv, said, p in self.ladder_lesson(s): yield self.moment(mv, said)\n        else:\n            for _ in range(self.lessons if self.talk else 0):           # evening lessons at the switch\n                self.hour = self.rng.uniform(20.0, 22.3)\n                for mv, said, p in self.switch_lesson(): yield self.moment(mv, said)\n"),
    ("            for mv, said, p in self.walk(tx, ty, stop=0.5): yield self.moment(mv, said)\n            for k in range(2): turn = float(self.rng.uniform(-30, 30)); self.step(0, turn); yield self.moment((0.0, 0.0, turn, 0.0), [])\n",
     "            ts = [t for t in self.things_now() if t[1] == r] if self.ladder_on else []\n            if ts: t = ts[int(self.rng.integers(len(ts)))]; tx, ty = t[2], t[3]   # (2026-12-12) to a thing in the dark, and it is named there\n            for mv, said, p in self.walk(tx, ty, stop=1.0 if ts else 0.5, light=not ts): yield self.moment(mv, said)\n            for k in range(3 if ts else 2):\n                turn = float(self.rng.uniform(-30, 30)) if not ts or k else math.degrees((math.atan2(ty - self.y, tx - self.x) - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, turn)\n                s = self.sees() if ts else None; said = ([(s, 0)] if s and self.rng.random() < 0.8 else []) + ([(self.w.ROOMS[r], 0)] if ts and self.rng.random() < 0.3 else [])\n                yield self.moment((0.0, 0.0, turn, 0.0), said)\n"),
    ("        if self.echo and self.talk and 7.5 < self.hour < 21.0 and self.rng.random() < self.echo / 8: yield from self.echo_game()",
     "        if self.echo and self.talk and 7.5 < self.hour < 21.0 and self.rng.random() < self.echo / 8: yield from self.echo_game()\n        if self.ladder_on and self.talk and 7.5 < self.hour < 18.0 and self.rng.random() < (0.7 if self.ladder == 2 else 0.15): yield from self.ladder_lesson(2)   # 'come to it' games by day"),
])

# learning: praise heard counts as a reward for the moves before it; a lucky press weighs at most 1.5x
patch(f'{NET}/livingnet/net5.py', [
    ("                rw = torch.tensor([(0.0 if m and not x else 1.0) + self.reward_w * x for x, m in zip(br, me)])\n                pa = self.out_act(h[mv]); per = F.mse_loss(pa[:, :3], tg[:, :3], reduction='none').mean(1) + F.binary_cross_entropy_with_logits(pa[:, 3], tg[:, 3], pos_weight=torch.tensor(self.press_w), reduction='none')\n                if rw.sum() > 0: total = total + 0.5 * (per * rw).sum() / rw.sum()\n",
     "                ahead = self._praise_ahead(); pr = [float(ahead[s + t + 1]) if ahead is not None and s + t + 1 < len(ahead) else 0.0 for b, s in enumerate(starts) if mv[b]]   # (2026-12-12) 'good!' heard soon after\n                rw = torch.tensor([(0.0 if m and not (x or q > 0) else 1.0) + self.reward_w * x + self.praise_w * q for x, m, q in zip(br, me, pr)])\n                pa = self.out_act(h[mv]); mse = F.mse_loss(pa[:, :3], tg[:, :3], reduction='none').mean(1); bce = F.binary_cross_entropy_with_logits(pa[:, 3], tg[:, 3], pos_weight=torch.tensor(self.press_w), reduction='none')\n                rp = rw.clamp(max=1.5)                                     # (2026-12-12) a lucky press counted 12x (reward 6 x press 2): it pressed everywhere\n                if rw.sum() > 0: total = total + 0.5 * (mse * rw).sum() / rw.sum() + 0.5 * (bce * rp).sum() / rp.sum()\n"),
    ("        self.press_cost = 0.0 ",
     "        self.praise_w, self.praise_word, self._praise = 3.0, None, (0, None)   # (2026-12-12) praise it hears ('good') rewards the moves before it\n        self.press_cost = 0.0 "),
    ("    @staticmethod\n    def _brighter(r, n, k=5):",
     "    def _praise_ahead(self, k=6):\n        \"\"\"per diary moment: praise heard in the next k moments of the same day (1 next, 0.8 after that, ...); cached per diary length\"\"\"\n        if self.praise_word is None: return None\n        d = self.diary; N = len(d['day'])\n        if self._praise[0] == N: return self._praise[1]\n        heard = np.array([any(self.praise_word in v['words'] and v.get('who', 0) == 0 for v in (vs or [])) for vs in d['voices']], np.float32)\n        day = np.asarray(d['day']); out = np.zeros(N, np.float32)\n        for j in range(1, k + 1):\n            same = np.zeros(N, bool); same[:N - j] = day[j:] == day[:N - j]; v = np.zeros(N, np.float32); v[:N - j] = heard[j:]\n            out = np.maximum(out, np.where(same, v * 0.8 ** (j - 1), 0))\n        self._praise = (N, out); return out\n\n    @staticmethod\n    def _brighter(r, n, k=5):"),
])

# run_life: --ladder, its state kept across restarts, per-day counts, a test per stage (net vs a random walker pressing as often)
TESTS = r'''
    # 5b. (2026-12-12) the ladder: each stage on its own, its own act(), the same starts every test; yardstick: random moves pressing as often
    def ladder_eps(stage, policy, n=12):
        rng = np.random.default_rng(70 + stage); prng = np.random.default_rng(80 + stage); wins = presses = steps = 0
        for e in range(n):
            L = HomeLife(2000 + 31 * stage + e, profile, real=tr, ir_width=IRW); L.family = False; P = L.ladder_place(stage, rng=rng)
            if P is None: continue
            L.hour = P['hour']; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = P['x'], P['y'], P['h']; net.new_day(); mv = (0.0, 0.0, 0.0, 0.0)
            said = ([('come', 0)] if stage == 2 and WID.get('come', 1 << 30) < net.out_words.out_features else []) + list(P['words'])   # its cue, as in its life
            for t in range(P['steps']):
                m = L.moment(mv, said); said = []; fwd, turn, press = policy(m, prng)
                if stage == 1: fwd = 0.0
                moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0); presses += int(press); steps += 1
                if L.ladder_won(stage, P): wins += 1; break
        return round(wins / n, 3), presses / max(1, steps)
    for stage in range(1, 6):
        w, q = ladder_eps(stage, net_policy); q = max(q, 0.02)
        wr, _ = ladder_eps(stage, lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < q)))
        R[f'ladder{stage}Net'], R[f'ladder{stage}Random'] = w, wr
'''

patch(f'{NET}/school/run_life.py', [
    ("    R['lightOnSkill'] = round(N['win'] - Q['win'], 3)                        # > 0 only if it finds the switch better than pressing at random\n",
     "    R['lightOnSkill'] = round(N['win'] - Q['win'], 3)                        # > 0 only if it finds the switch better than pressing at random\n" + TESTS.lstrip('\n')),
    ("ap.add_argument('--family', action='store_true', help='the talking family (school/family.py): sentences in many voices, subtitles that fade'); a = ap.parse_args()",
     "ap.add_argument('--family', action='store_true', help='the talking family (school/family.py): sentences in many voices, subtitles that fade'); ap.add_argument('--ladder', action='store_true', help='(2026-12-12) the switch in 5 stages, the way a child develops it (homelife.ladder_lesson)'); a = ap.parse_args()"),
    ("    net.press_cost = a.press_cost; home.lesson_steps = a.lesson_steps;",
     "    home.ladder_on = a.ladder; net.praise_word = (WID['good'] if a.family else WID['yes']) if a.ladder else None   # (2026-12-12)\n    net.press_cost = a.press_cost; home.lesson_steps = a.lesson_steps;"),
    ("        if a.family: log['days'][-1]['family'] = dict(home.family_stats, subP=home.sub_p)\n",
     "        if a.family: log['days'][-1]['family'] = dict(home.family_stats, subP=home.sub_p)\n        if a.ladder: log['days'][-1]['ladder'] = {'stage': home.ladder, 'tries': dict(home.ladder_stats), 'hist': {str(k): v for k, v in home.ladder_hist.items()}}\n"),
    ("            log.setdefault('familyFrom', day); home.family_stats =",
     "            home.ladder_stats = {}; log.setdefault('familyFrom', day); home.family_stats ="),
])
# restore the ladder after the old log is read (the same self goes on)
s = open(f'{NET}/school/run_life.py').read()
old = "        old = json.load(open(lp)); log['days'], log['tests'] = "
assert s.count(old) == 1
i = s.index(old); j = s.index('\n', i)
line = s[i:j]
s = s[:j] + "\n        lad = next((d['ladder'] for d in reversed(log['days']) if d.get('ladder')), None)\n        if lad: home.ladder = lad['stage']; home.ladder_hist = {int(k): v for k, v in lad.get('hist', {}).items()}   # (2026-12-12) the ladder goes on where it was" + s[j:]
open(f'{NET}/school/run_life.py', 'w').write(s); print('patched run_life restore')

# mastery: a skill per stage; the baby gate asks stages 1-3 (a baby does not yet find the switch in the dark from anywhere)
patch(f'{NET}/school/mastery.py', [
    ("    ('mine',         'knows a movement is its own',",
     "    ('ladder1',      'ladder 1: its press makes the light',         _d('ladder1Net', 'ladder1Random'),          0.25, True),\n"
     "    ('ladder2',      'ladder 2: goes to what it sees',              _d('ladder2Net', 'ladder2Random'),          0.25, True),\n"
     "    ('ladder3',      'ladder 3: finds the switch at dusk',          _d('ladder3Net', 'ladder3Random'),          0.25, True),\n"
     "    ('ladder4',      'ladder 4: the switch in the dark, near',      _d('ladder4Net', 'ladder4Random'),          0.25, False),\n"
     "    ('ladder5',      'ladder 5: the switch in the dark, anywhere',  _d('ladder5Net', 'ladder5Random'),          0.25, False),\n"
     "    ('mine',         'knows a movement is its own',"),
    ("CORE = ('namesLit', 'namesDark', 'roomLit', 'roomDark', 'roomBlind', 'depth', 'lightSwitch')",
     "CORE = ('namesLit', 'namesDark', 'roomLit', 'roomDark', 'roomBlind', 'depth', 'ladder1', 'ladder2', 'ladder3')   # (2026-12-12) was lightSwitch: the full dark switch is a toddler goal\nLATER = ('ladder4', 'ladder5', 'lightSwitch')   # measured from day 1, not asked for the move to the toddler world"),
    ("rest = [s for s in need if s['skill'] not in CORE]",
     "rest = [s for s in need if s['skill'] not in CORE and s['skill'] not in LATER]"),
])

patch(f'{EV}/lab/controller.py', [
    ("'--save_every', '1', '--family']", "'--save_every', '1', '--family', '--ladder']"),
])
print('all patched')
