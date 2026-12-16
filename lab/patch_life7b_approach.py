"""Life 7B step 4 (13 Dec): the approach curriculum. Stage 2 ('come to it') gets four levels, each starting with the thing really in view:
  0 ahead     0.8-1.2 m, facing it within 10 deg        (recognize: forward is enough)
  1 turn      1.0-1.5 m, 30-60 deg off to one side      (turn toward it, then forward)
  2 approach  1.5-2.5 m, within 40 deg                  (the old stage 2, but in view)
  3 far       2.5-3.5 m, within 90 deg                  (find it, go, arrive)
Promotion: 4 clean wins in the last 6 at the level -> next level; level 3 passed -> stage 3. 12 tries without a win -> a level down (level 0 -> stage 1).
The battery keeps the old hard stage-2 test and adds ladder2a (level 0) and ladder2b (level 1). The audit found only 20% of stage-2 cues had the
target in view; here every start is checked with visible().
"""
import os, shutil
ROOT = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_approach'; os.makedirs(BK, exist_ok=True)

def patch(rel, pairs):
    p = os.path.join(ROOT, rel); s = open(p).read(); b = os.path.join(BK, rel.replace('/', '__'))
    if not os.path.exists(b): shutil.copy(p, b)
    for old, new in pairs:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print('patched', rel)

OLD_PLACE = """        if stage == 2:                                                       # a thing in this room (tests: any room), 1-2.5 m away, roughly facing it
            here = self.w.room_of(self.x, self.y) if rng is None else int(rg.integers(len(self.w.rooms)))
            ts = [t for t in self.things_now() if t[1] == here] or self.things_now()
            t = ts[int(rg.integers(len(ts)))]
            for _ in range(60):
"""
NEW_PLACE = """        if stage == 2 and (rng is None or level is not None):                # (7B) the approach curriculum: a level of stage 2, the thing IN VIEW at the start
            lv = self.l2 if level is None else int(level); d0, d1, amax, side, steps = self.L2[max(0, min(3, lv))]
            here = self.w.room_of(self.x, self.y) if rng is None else int(rg.integers(len(self.w.rooms)))
            ts = [t for t in self.things_now() if t[1] == here] or self.things_now()
            for _ in range(200):
                t = ts[int(rg.integers(len(ts)))]; a = rg.uniform(-math.pi, math.pi); d = rg.uniform(d0, d1); x, y = t[2] - d * math.cos(a), t[3] - d * math.sin(a)
                off = rg.uniform(side, amax) * (1 if rg.random() < 0.5 else -1) if side > 0 else rg.uniform(-amax, amax); h = a + off
                if self.w.free(x, y) and self.w.room_of(x, y) == t[1] and self._visible_from(x, y, h, t): break
            else: return None
            w = [('come', 0), (t[0], 0)] if self.family else [(t[0], 0)]
            return {'x': x, 'y': y, 'h': h, 'room': t[1], 'hour': 15.0, 'target': (t[0], t[2], t[3]), 'steps': steps, 'words': w, 'level': lv}
        if stage == 2:                                                       # a thing in this room (tests: any room), 1-2.5 m away, roughly facing it (the old hard test, kept)
            here = self.w.room_of(self.x, self.y) if rng is None else int(rg.integers(len(self.w.rooms)))
            ts = [t for t in self.things_now() if t[1] == here] or self.things_now()
            t = ts[int(rg.integers(len(ts)))]
            for _ in range(60):
"""
OLD_DECIDE = """        s = self.ladder; h = self.ladder_hist.setdefault(s, [])
        for stage, won, clean, at in self.ladder_today:
            if at and stage == s: h.append(clean)
        del h[:-12]; self.ladder_today = []
        if s < 5 and len(h) >= 6 and sum(h[-6:]) >= 4: self.ladder += 1; self.events.append(f'ladder: next stage {self.ladder}')
        elif s > 1 and len(h) >= 12 and sum(h) == 0: self.ladder -= 1; self.ladder_hist[self.ladder] = []; self.events.append(f'ladder: back to stage {self.ladder}')
"""
NEW_DECIDE = """        s = self.ladder; key = f'2.{self.l2}' if s == 2 else s; h = self.ladder_hist.setdefault(key, [])
        for stage, won, clean, at in self.ladder_today:
            if at and stage == s: h.append(clean)
        del h[:-12]; self.ladder_today = []
        if s == 2:                                                           # (7B) the four levels of 'come to it'
            if len(h) >= 6 and sum(h[-6:]) >= 4:
                if self.l2 < 3: self.l2 += 1; self.events.append(f'ladder 2: level {self.l2} ({self.L2_NAME[self.l2]})')
                else: self.ladder = 3; self.events.append('ladder: next stage 3')
            elif len(h) >= 12 and sum(h) == 0:
                if self.l2 > 0: self.l2 -= 1; self.ladder_hist[f'2.{self.l2}'] = []; self.events.append(f'ladder 2: back to level {self.l2}')
                else: self.ladder = 1; self.ladder_hist[1] = []; self.events.append('ladder: back to stage 1')
            return
        if s < 5 and len(h) >= 6 and sum(h[-6:]) >= 4:
            self.ladder += 1; self.events.append(f'ladder: next stage {self.ladder}')
            if self.ladder == 2: self.l2 = 0
        elif s > 1 and len(h) >= 12 and sum(h) == 0:
            self.ladder -= 1; self.ladder_hist[self.ladder] = []; self.events.append(f'ladder: back to stage {self.ladder}')
            if self.ladder == 2: self.l2 = 3; self.ladder_hist['2.3'] = []     # back from stage 3: the hardest level of 2
"""
patch('school/homelife.py', [
    ("self.ladder_on, self.ladder, self.ladder_hist, self.ladder_stats = False, 1, {}, {}", "self.ladder_on, self.ladder, self.ladder_hist, self.ladder_stats = False, 1, {}, {}; self.l2 = 0   # (7B) l2: the level of stage 2"),
    ("    LADDER_STEPS = {1: 3, 2: 10, 3: 10, 4: 10, 5: 16}\n",
     "    LADDER_STEPS = {1: 3, 2: 10, 3: 10, 4: 10, 5: 16}\n"
     "    L2 = {0: (0.8, 1.2, math.radians(10), 0.0, 4), 1: (1.0, 1.5, math.radians(60), math.radians(30), 6), 2: (1.5, 2.5, math.radians(40), 0.0, 10), 3: (2.5, 3.5, math.radians(90), 0.0, 14)}   # (7B) level: (d min, d max, heading max, heading min (one side), steps)\n"
     "    L2_NAME = {0: 'ahead', 1: 'turn', 2: 'approach', 3: 'far'}\n\n"
     "    def _visible_from(self, x, y, h, t):\n"
     "        x0, y0, h0 = self.x, self.y, self.h; self.x, self.y, self.h = x, y, h\n"
     "        try: return self.visible(t)\n"
     "        finally: self.x, self.y, self.h = x0, y0, h0\n"),
    ("    def ladder_place(self, stage, rng=None, room=None):", "    def ladder_place(self, stage, rng=None, room=None, level=None):"),
    (OLD_PLACE, NEW_PLACE),
    ("        st = self.ladder_stats.setdefault(str(stage), [0, 0]); st[0] += 1", "        st = self.ladder_stats.setdefault(f'2.{P.get(\"level\", self.l2)}' if stage == 2 else str(stage), [0, 0]); st[0] += 1   # (7B) stage 2 counted per level"),
    (OLD_DECIDE, NEW_DECIDE),
])
patch('school/run_life.py', [
    ("    def ladder_eps(stage, policy, n=12):\n        rng = np.random.default_rng(70 + stage); prng = np.random.default_rng(80 + stage); wins = presses = steps = 0\n        for e in range(n):\n            L = HomeLife(2000 + 31 * stage + e, profile, real=tr, ir_width=IRW); L.family = False; P = L.ladder_place(stage, rng=rng)\n",
     "    def ladder_eps(stage, policy, n=12, level=None):\n        rng = np.random.default_rng(70 + stage + 7 * (level or 0)); prng = np.random.default_rng(80 + stage); wins = presses = steps = 0\n        for e in range(n):\n            L = HomeLife(2000 + 31 * stage + e, profile, real=tr, ir_width=IRW); L.family = False; P = L.ladder_place(stage, rng=rng, level=level)\n"),
    ("        R[f'ladder{stage}Net'], R[f'ladder{stage}Random'] = w, wr\n",
     "        R[f'ladder{stage}Net'], R[f'ladder{stage}Random'] = w, wr\n"
     "    for lv, tag in ((0, 'a'), (1, 'b')):                                   # (7B) the easy levels of 'come to it': the thing ahead / off to one side, in view\n"
     "        w, q = ladder_eps(2, net_policy, level=lv); q = max(q, 0.02)\n"
     "        wr, _ = ladder_eps(2, lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < q)), level=lv)\n"
     "        R[f'ladder2{tag}Net'], R[f'ladder2{tag}Random'] = w, wr\n"),
    ("log['days'][-1]['ladder'] = {'stage': home.ladder, 'tries': dict(home.ladder_stats), 'hist': {str(k): v for k, v in home.ladder_hist.items()}}",
     "log['days'][-1]['ladder'] = {'stage': home.ladder, 'level2': getattr(home, 'l2', None), 'tries': dict(home.ladder_stats), 'hist': {str(k): v for k, v in home.ladder_hist.items()}}"),
    ("'sayback': home.sayback, 'recent_words': home.recent_words, 'nm': home.nm}", "'sayback': home.sayback, 'recent_words': home.recent_words, 'nm': home.nm, 'l2': getattr(home, 'l2', 0), 'ladder': home.ladder, 'ladder_hist': {str(k): v for k, v in home.ladder_hist.items()}}"),
    ("    if 'recent_words' in s: home.recent_words = [(w, int(t)) for w, t in s['recent_words']]; home.nm = int(s.get('nm', 0))\n",
     "    if 'recent_words' in s: home.recent_words = [(w, int(t)) for w, t in s['recent_words']]; home.nm = int(s.get('nm', 0))\n"
     "    if 'l2' in s: home.l2 = int(s['l2']); home.ladder = int(s.get('ladder', home.ladder)); home.ladder_hist = {(int(k) if k.isdigit() else k): v for k, v in s.get('ladder_hist', {}).items()}   # (7B)\n"),
])
print('ok')
