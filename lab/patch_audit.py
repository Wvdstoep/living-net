"""one-off (2026-12-12, after the independent audit): disposable tests, the un-mirrored renderer, names only in view, the clock out of
the naming test, promotion from real wins, praise as its own channel, press weight 1, the light reward over 5 moments, tests with its own
last command and always recorded, 97-word selves everywhere, the imagine sign, the room-test index, a balanced own-movement score.
Each edit must match exactly once."""
import os
NET = '/app/workspace/living-net'; EV = '/app/workspace/living-net-eval'

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new)
    open(path + '.tmp', 'w').write(s); os.replace(path + '.tmp', path); print('patched', path)

# ---------------------------------------------------------------- homelife.py
patch(f'{NET}/school/homelife.py', [
    # 1. the renderer was mirrored (columns grew to the LEFT): the two eyes' shift had the wrong sign for the stereo matcher
    ("u = (np.arange(W) + 0.5) / W * 2 - 1; ang = h + np.arctan(u * math.tan(FOV / 2)); cosr = np.cos(ang - h)",
     "u = (np.arange(W) + 0.5) / W * 2 - 1; ang = h - np.arctan(u * math.tan(FOV / 2)); cosr = np.cos(ang - h)   # (2026-12-12 audit) columns grow to the RIGHT, as in a camera"),
    ("            c = (math.tan(a) / math.tan(FOV / 2) + 1) / 2 * W; half = wd / 2 / zz / math.tan(FOV / 2) * W / 2",
     "            c = (-math.tan(a) / math.tan(FOV / 2) + 1) / 2 * W; half = wd / 2 / zz / math.tan(FOV / 2) * W / 2   # (2026-12-12) right-handed like the walls"),
    # 2. names only for what is in the picture (the camera is 1.4 m up: a low thing vanishes below the image when it is close)
    ("    def sees(self):\n        \"\"\"the thing most in the middle of the view (for grading names only)\"\"\"\n        best, ba = None, 0.35\n        for t in self.things_now():\n            dx, dy = t[2] - self.x, t[3] - self.y; a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)\n            if a < ba and math.hypot(dx, dy) < 5 and self.w.room_of(t[2], t[3]) == self.w.room_of(self.x, self.y): best, ba = t[0], a\n        return best",
     "    def visible(self, t):\n        \"\"\"(2026-12-12 audit) does this thing project into the picture from here: the same geometry as render (in front, inside the view,\n        some of it above the bottom edge of the image), same room; occlusion is not checked\"\"\"\n        dx, dy = t[2] - self.x, t[3] - self.y; a = (math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi; zz = math.hypot(dx, dy) * math.cos(a)\n        if zz < 0.2 or abs(a) > FOV / 2 or self.w.room_of(t[2], t[3]) != self.w.room_of(self.x, self.y): return False\n        return t[5] >= CAM_H - math.tan(FOV / 2) * H / W * zz\n\n    def view_stop(self, t):\n        \"\"\"how far from a thing the carrier stops so that it is still in the picture (a 0.6 m bed needs 1.7 m, a 1.8 m fridge 0.6 m)\"\"\"\n        return max(0.6, (CAM_H - t[5]) / (math.tan(FOV / 2) * H / W) + 0.15)\n\n    def sees(self):\n        \"\"\"the thing most in the middle of the view (for grading names only); only things that are really in the picture (2026-12-12)\"\"\"\n        best, ba = None, 0.35\n        for t in self.things_now():\n            dx, dy = t[2] - self.x, t[3] - self.y; a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)\n            if a < ba and math.hypot(dx, dy) < 5 and self.visible(t): best, ba = t[0], a\n        return best"),
    ("            for mv, said, p in self.walk(t[2], t[3], stop=0.9 if thing != 'bed' else 0.7):",
     "            for mv, said, p in self.walk(t[2], t[3], stop=self.view_stop(t)):       # (2026-12-12) stops where the thing is still in the picture"),
    ("                if self.rng.random() < (0.15 if self.family else 0.5): said.append((thing, 0))",
     "                seen = self.sees()                                           # (2026-12-12) the name goes with what is in the picture now (the dog too)\n                if seen and self.rng.random() < (0.3 if self.family else 0.6): said.append((seen, 0))"),
    # 3. the day plan: a fuller shuffle, so the clock predicts less (the first and last visit, bed, stay)
    ("        if self.rng.random() < 0.3: i, j = self.rng.choice(len(plan), 2, replace=False); plan[i], plan[j] = (plan[j][0], plan[i][1], plan[i][2]), (plan[i][0], plan[j][1], plan[j][2]); plan.sort()",
     "        if self.rng.random() < 0.6:                                     # (2026-12-12 audit) most days the middle of the day is shuffled: the clock alone told 83% of the names\n            mid = plan[1:-1]; perm = self.rng.permutation(len(mid)); plan = [plan[0]] + [(mid[i][0], mid[perm[i]][1], mid[perm[i]][2]) for i in range(len(mid))] + [plan[-1]]"),
    # 4. the dark trip stops where the thing is in the picture
    ("            for mv, said, p in self.walk(tx, ty, stop=1.0 if ts else 0.5, light=not ts): yield self.moment(mv, said)",
     "            for mv, said, p in self.walk(tx, ty, stop=self.view_stop(t) if ts else 0.5, light=not ts): yield self.moment(mv, said)"),
    # 5. the ladder: a win by an exploring press is a try, not a win; promotion once per evening; praise as its own channel
    ("        self.ladder_on, self.ladder, self.ladder_hist, self.ladder_stats = False, 1, {}, {}   # (2026-12-12) the ladder (ladder_lesson)",
     "        self.ladder_on, self.ladder, self.ladder_hist, self.ladder_stats = False, 1, {}, {}   # (2026-12-12) the ladder (ladder_lesson)\n        self.ladder_today, self.cmd_explore, self.praised = [], False, False       # today's tries (stage, won, clean win, at its stage); the last press was a try-out; praise this moment"),
    ("        for _ in range(P['steps']):\n            fwd, turn, press = self.cmd\n            if stage == 1: fwd = 0.0                                         # at the switch: no need to drive\n            mv, p = self.step(fwd, turn, press); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p\n            if self.ladder_won(stage, P): won = True; break\n        self.driver = 'carrier'; praise = ('good', 0) if self.family else ('yes', 0)\n        if won:\n            st[1] += 1; self.events.append(f'ladder {stage}: did it - good!')\n",
     "        at_stage, clean = stage == self.ladder, False\n        for _ in range(P['steps']):\n            fwd, turn, press = self.cmd\n            if stage == 1: fwd = 0.0                                         # at the switch: no need to drive\n            mv, p = self.step(fwd, turn, press); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p\n            if self.ladder_won(stage, P): won = True; clean = not (press and self.cmd_explore); break   # a try-out press (talk.py) wins the moment, not the stage\n        self.driver = 'carrier'; praise = ('good', 0) if self.family else ('yes', 0)\n        self.ladder_today.append((stage, int(won), int(won and clean), at_stage))\n        if won:\n            st[1] += 1; self.events.append(f'ladder {stage}: did it - good!' + ('' if clean else ' (a try-out press)')); self.praised = True\n"),
    ("        if stage == self.ladder:                                             # only tries at its stage now move it on (reviews and peeks do not)\n            h = self.ladder_hist.setdefault(stage, []); h.append(int(won)); del h[:-12]\n            if stage < 5 and len(h) >= 6 and sum(h[-6:]) >= 4: self.ladder += 1; self.events.append(f'ladder: next stage {self.ladder}')\n            elif stage > 1 and len(h) >= 12 and sum(h) == 0: self.ladder -= 1; self.ladder_hist[self.ladder] = []; self.events.append(f'ladder: back to stage {self.ladder}')\n",
     "\n    def ladder_decide(self):\n        \"\"\"(2026-12-12 audit) once per evening, from today's tries AT its stage: 4 clean wins in the last 6 -> the next stage;\n        no win at all in 12 -> back one. Reviews, peeks and try-out presses never move it.\"\"\"\n        s = self.ladder; h = self.ladder_hist.setdefault(s, [])\n        for stage, won, clean, at in self.ladder_today:\n            if at and stage == s: h.append(clean)\n        del h[:-12]; self.ladder_today = []\n        if s < 5 and len(h) >= 6 and sum(h[-6:]) >= 4: self.ladder += 1; self.events.append(f'ladder: next stage {self.ladder}')\n        elif s > 1 and len(h) >= 12 and sum(h) == 0: self.ladder -= 1; self.ladder_hist[self.ladder] = []; self.events.append(f'ladder: back to stage {self.ladder}')\n"),
    ("            for s in self.ladder_evening():\n                for mv, said, p in self.ladder_lesson(s): yield self.moment(mv, said)\n",
     "            for s in self.ladder_evening():\n                for mv, said, p in self.ladder_lesson(s): yield self.moment(mv, said)\n            self.ladder_decide()\n"),
    ("        m['speech'] = self.speech_now; self.events = []\n",
     "        m['speech'] = self.speech_now; m['praised'] = self.praised; self.praised = False; self.events = []   # (2026-12-12) praise is its own signal (talk.py notes it)\n"),
    # 6. one list of all word names by id (the viewer, play and C1 meet 97-word selves)
    ("from school.family import FAMILY_NEW as _FN; WID.update({w: len(WID) + i for i, w in enumerate([w for w in _FN if w not in WID])})   # the talking family's words come after all of them",
     "from school.family import FAMILY_NEW as _FN; WID.update({w: len(WID) + i for i, w in enumerate([w for w in _FN if w not in WID])})   # the talking family's words come after all of them\nALL_WORDS = [w for w, _ in sorted(WID.items(), key=lambda kv: kv[1])]           # (2026-12-12) every word by its id: baby, toddler, family"),
])

# ---------------------------------------------------------------- toddlerlife.py: the walk override takes the ladder's light= too
patch(f'{NET}/school/toddlerlife.py', [
    ("    def walk(self, tx, ty, face=None, say=None, stop=0.6, listen=True):\n        for t in super().walk(tx, ty, face=face, say=say, stop=stop, listen=listen):",
     "    def walk(self, tx, ty, face=None, say=None, stop=0.6, listen=True, light=True):\n        for t in super().walk(tx, ty, face=face, say=say, stop=stop, listen=listen, light=light):"),
])

# ---------------------------------------------------------------- talk.py: the try-out press is known to the home; praise is noted in the diary
patch(f'{NET}/school/talk.py', [
    ("        net.note(said=bool(said), vpic=vpic.half() if vpic is not None else None, selfdrive=bool(free))   # whose movement this moment was\n        self.home.cmd = cmd",
     "        net.note(said=bool(said), vpic=vpic.half() if vpic is not None else None, selfdrive=bool(free), praised=bool(m.get('praised')))   # whose movement this moment was; praise heard\n        self.home.cmd = cmd; self.home.cmd_explore = bool(try_press)        # (2026-12-12) the ladder counts a try-out press as a try, not a win"),
])

# ---------------------------------------------------------------- net5.py: praise from the diary's own channel; the light within 5 moments
patch(f'{NET}/livingnet/net5.py', [
    ("        self.praise_w, self.praise_word, self._praise = 3.0, None, (0, None)   # (2026-12-12) praise it hears ('good') rewards the moves before it",
     "        self.praise_w, self.praise_on, self._praise = 3.0, False, (0, None)   # (2026-12-12) praise it got (the ladder's 'good', diary 'praised') rewards the moves before it"),
    ("        if self.praise_word is None: return None\n        d = self.diary; N = len(d['day'])\n        if self._praise[0] == N: return self._praise[1]\n        heard = np.array([any(self.praise_word in v['words'] and v.get('who', 0) == 0 for v in (vs or [])) for vs in d['voices']], np.float32)",
     "        if not getattr(self, 'praise_on', False): return None\n        d = self.diary; N = len(d['day'])\n        if self._praise[0] == N: return self._praise[1]\n        pr = d.get('praised', []); heard = np.array([bool(pr[i]) if i < len(pr) else False for i in range(N)], np.float32)   # only real praise, never 'good morning'"),
    ("                br = [self._brighter(recs[b], nxt[b]) for b in range(B) if mv[b]]; me = [bool(nxt[b].get('selfdrive')) for b in range(B) if mv[b]]",
     "                br = [self._lit_ahead(min(N - 1, s + t)) for b, s in enumerate(starts) if mv[b]]; me = [bool(nxt[b].get('selfdrive')) for b in range(B) if mv[b]]   # (2026-12-12) the light within 5 moments, as meant"),
    ("    @staticmethod\n    def _brighter(r, n, k=5):",
     "    def _lit_ahead(self, i, k=5):\n        \"\"\"1 if within the next k moments of the same day its own eye saw the world get much brighter than at moment i (a light came on)\"\"\"\n        d = self.diary; N = len(d['day']); im = d.get('image')\n        if im is None or i >= len(im) or im[i] is None: return 0.0\n        base = float(np.asarray(im[i], np.float32).mean())\n        for j in range(i + 1, min(N, i + k + 1)):\n            if d['day'][j] != d['day'][i]: break\n            x = im[j] if j < len(im) else None\n            if x is not None and float(np.asarray(x, np.float32).mean()) > 1.8 * base + 10: return 1.0\n        return 0.0\n\n    @staticmethod\n    def _brighter(r, n, k=5):"),
])

# ---------------------------------------------------------------- diskdiary.py: a SpillList can be cut back (disposable tests)
patch(f'{NET}/livingnet/diskdiary.py', [
    ("    def evict(self, keep_from):",
     "    def truncate(self, n):\n        \"\"\"(2026-12-12) forget every item from n on (the tests' moments, never saved)\"\"\"\n        del self.idx[n:]\n        for i in [i for i in self.ram if i >= n]: del self.ram[i]\n\n    def evict(self, keep_from):"),
])

# ---------------------------------------------------------------- run_life.py
patch(f'{NET}/school/run_life.py', [
    # disposable tests: nothing a test does stays in the self
    ("IRW = 192\ndef battery(net, gemini, profile, seed=900, real=None):",
     "IRW = 192\n\n\nclass disposable:\n    \"\"\"(2026-12-12 audit) the tests run on the living self but leave no trace: the diary is cut back to its length before, its state and\n    fast memory are restored. Life 4's saved diary was 61.5% test moments, and its nights learned from them.\"\"\"\n    def __init__(self, net): self.net = net\n    def __enter__(self):\n        import copy; n = self.net; d = n.diary\n        self.n0 = len(d['day']); self.h = n.h.clone(); self.hl = n.h_last.clone() if getattr(n, 'h_last', None) is not None else None\n        self.mem = copy.deepcopy(n.mem); self.last = getattr(n, '_last', None); self.praise = getattr(n, '_praise', None); return self\n    def __exit__(self, *a):\n        n = self.net; d = n.diary; n0 = self.n0\n        for k, L in d.items():\n            if hasattr(L, 'truncate'): L.truncate(n0)\n            else: del L[n0:]\n        n.h = self.h\n        if self.hl is not None: n.h_last = self.hl\n        n.mem = self.mem; n._last = self.last\n        if self.praise is not None: n._praise = self.praise\n        bad = [k for k, L in d.items() if len(L) > n0]\n        assert not bad and len(d['day']) == n0, f'tests left a trace in the diary: {bad}'\n        print(f'tests left no trace: diary {n0} moments before and after', flush=True)\n\n\ndef battery(net, gemini, profile, seed=900, real=None):"),
    ("            r = battery(net, gemini, a.profile, real=a.real); r['day'] = day\n            if a.family: r.update(family_tests(net, a.world)); r['wordsSaid'] = sorted({w for d in log['days'][-4:] for w in ((d.get('talk') or {}).get('words') or {})}); log['tests'].append(r); live('mark_test', day); print('TEST', json.dumps(r), flush=True); mem['test'] = rss_mb()[0]\n",
     "            with disposable(net):                                       # (2026-12-12) the tests leave nothing in the self\n                r = battery(net, gemini, a.profile, real=a.real); r['day'] = day\n                if a.family: r.update(family_tests(net, a.world))\n            r['wordsSaid'] = sorted({w for d in log['days'][-4:] for w in ((d.get('talk') or {}).get('words') or {})})\n            log['tests'].append(r); live('mark_test', day); print('TEST', json.dumps(r), flush=True); mem['test'] = rss_mb()[0]   # always recorded (was under 'if a.family')\n"),
    # the naming test without the clock (the hour alone told most names)
    ("def words_now(net, m, gemini, ir_only=False):\n    rec = {'look': None, 'voices': [], 'cell': -1, 'hour': m['hour'],",
     "def words_now(net, m, gemini, ir_only=False, hour=None):\n    rec = {'look': None, 'voices': [], 'cell': -1, 'hour': m['hour'] if hour is None else hour,"),
    ("    L = HomeLife(seed, profile, real=tr, ir_width=IRW); lit, dark = [], []\n    for m in L.live_day():\n        s = m['check']['sees']\n        if s is None: continue\n        sc = words_now(net, m, gemini)[tid]; ok = things[int(sc.argmax())] == s",
     "    L = HomeLife(seed, profile, real=tr, ir_width=IRW); lit, dark = [], []; hrng = np.random.default_rng(seed + 7)   # (2026-12-12) a random hour: no clock shortcut\n    for m in L.live_day():\n        s = m['check']['sees']\n        if s is None: continue\n        sc = words_now(net, m, gemini, hour=float(hrng.uniform(6, 23)))[tid]; ok = things[int(sc.argmax())] == s"),
    ("        sc = words_now(net, m, gemini)[tid]; dark.append(things[int(sc.argmax())] == s)",
     "        sc = words_now(net, m, gemini, hour=float(hrng.uniform(6, 23)))[tid]; dark.append(things[int(sc.argmax())] == s)"),
    # the room test: 'moved' per stream (the global index was wrong after concatenating three days)
    ("    parts = [states(sd, closed=True) for sd in (seed + 3, seed + 6, seed + 7)]                 # (G) three days: ~20 moved moments instead of ~5\n    Xc, Yc, Cc = torch.cat([q[0] for q in parts]), torch.cat([q[1] for q in parts]), torch.cat([q[3] for q in parts]); pc = (Xc @ W).argmax(1)\n    moved = torch.zeros_like(Cc)\n    for i in range(len(Cc)):\n        if Cc[i]: j = i - (i % 40 - 27); moved[i] = Yc[i] != Yc[j]      # its room now differs from where it closed its eyes",
     "    parts = [states(sd, closed=True) for sd in (seed + 3, seed + 6, seed + 7)]                 # (G) three days: ~20 moved moments instead of ~5\n    mv_parts = []\n    for q in parts:                                                       # (2026-12-12) 'moved' per day, before the days are joined (the joined index was wrong)\n        Yq, Cq = q[1], q[3]; mq = torch.zeros_like(Cq)\n        for i in range(len(Cq)):\n            if Cq[i]: j = i - (i % 40 - 27); mq[i] = Yq[i] != Yq[j]        # its room now differs from where it closed its eyes\n        mv_parts.append(mq)\n    Xc, Yc, Cc = torch.cat([q[0] for q in parts]), torch.cat([q[1] for q in parts]), torch.cat([q[3] for q in parts]); pc = (Xc @ W).argmax(1); moved = torch.cat(mv_parts)"),
    # the switch tests get its own last command, as in life
    ("    def net_policy(m, rng):\n        feed(net, m, gemini); a = net.act(); return float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0",
     "    from school.talk import own_vec; own_state = [None]\n    def net_policy(m, rng):                                                # (2026-12-12) with its own last command (efference copy), as Talk gives it in life\n        feed(net, m, gemini, own=own_state[0]); a = net.act(); cmd = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)\n        own_state[0] = own_vec(cmd, False); return cmd"),
    ("            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); sx, sy = SWITCH[r]; d0 = math.hypot(sx - x, sy - y); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0)",
     "            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); sx, sy = SWITCH[r]; d0 = math.hypot(sx - x, sy - y); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None"),
    ("            L.hour = P['hour']; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = P['x'], P['y'], P['h']; net.new_day(); mv = (0.0, 0.0, 0.0, 0.0)",
     "            L.hour = P['hour']; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = P['x'], P['y'], P['h']; net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None"),
    # a balanced own-movement score (always 'carried' scored 94.5%)
    ("    R['agencyRight'] = round(float(np.mean([a < 0.5 for a in car] + [a >= 0.5 for a in own])), 3) if car and own else None",
     "    R['agencyRight'] = round(float(np.mean([a < 0.5 for a in car] + [a >= 0.5 for a in own])), 3) if car and own else None\n    R['agencyBalanced'] = round(0.5 * (float(np.mean([a < 0.5 for a in car])) + float(np.mean([a >= 0.5 for a in own]))), 3) if car and own else None   # (2026-12-12) each class counts the same"),
    # the ladder's learning signal: press weight 1 (was 2 inside the loss), praise channel on
    ("    home.ladder_on = a.ladder; net.praise_word = (WID['good'] if a.family else WID['yes']) if a.ladder else None   # (2026-12-12)",
     "    home.ladder_on = a.ladder; net.praise_on = bool(a.ladder)             # (2026-12-12) the ladder's own praise rewards the moves before it\n    if a.ladder: net.press_w = 1.0                                          # (2026-12-12 audit) a press no longer counts double inside the loss"),
])

# ---------------------------------------------------------------- mastery.py: 'imagine' is a similarity (higher is better); the gate had it the other way
patch(f'{NET}/school/mastery.py', [
    ("LOWER_BETTER = {'imagine'}", "LOWER_BETTER = set()   # (2026-12-12 audit) imagineLook is a cosine similarity: higher is better (was wrongly 'lower')"),
])

# ---------------------------------------------------------------- 97-word selves: play, C1, the viewer and the snapshot watcher
patch(f'{NET}/school/play.py', [
    ("net = LivingNet5.load_self(a.self, steps=2, batch=16, seed=7, V=len(world_words(a.world)), mouth=2, think=True)",
     "net = LivingNet5.load_self(a.self, steps=2, batch=16, seed=7, mouth=2, think=True)   # (2026-12-12) the self's own word count (a family self has 97)"),
])
patch(f'{NET}/school/real_probe.py', [
    ("net = LivingNet5.load_self(a.self, steps=2, batch=16, seed=11, V=len(world_words('baby')), mouth=2, think=True)",
     "net = LivingNet5.load_self(a.self, steps=2, batch=16, seed=11, mouth=2, think=True)   # (2026-12-12) the self's own word count"),
    ("    W = list(world_words('baby')); age = net.age_days; sofa = W.index('sofa')",
     "    from school.homelife import ALL_WORDS; W = list(ALL_WORDS)[:net.V]; age = net.age_days; sofa = W.index('sofa')   # (2026-12-12) names for every id the self has"),
])
patch(f'{NET}/school/liveview.py', [
    ("             'words': [[self.W_.WORDS[int(j)], round(float(math.exp(v)), 3)] for v, j in zip(top.values.tolist(), top.indices.tolist())],",
     "             'words': [[self.NAMES[int(j)] if int(j) < len(self.NAMES) else f'#{int(j)}', round(float(math.exp(v)), 3)] for v, j in zip(top.values.tolist(), top.indices.tolist())],"),
    ("        self.SE, self.W_ = SE, SE.WORLD;",
     "        from school.homelife import ALL_WORDS; self.NAMES = ALL_WORDS         # (2026-12-12) every word by id (a family self has 97)\n        self.SE, self.W_ = SE, SE.WORLD;"),
])
patch(f'{NET}/school/show_episodes.py', [
    ("             'words': [[WORLD.WORDS[int(i)], round(float(math.exp(v)), 3)] for v, i in zip(top.values.tolist(), top.indices.tolist())],",
     "             'words': [[_name(int(i)), round(float(math.exp(v)), 3)] for v, i in zip(top.values.tolist(), top.indices.tolist())],"),
    ("    net = LivingNet5.load_self(a.self, steps=1, batch=4, V=len(WORLD.WORDS)); W = probe(net, gemini, a.profile, 902)",
     "    net = LivingNet5.load_self(a.self, steps=1, batch=4); W = probe(net, gemini, a.profile, 902)   # (2026-12-12) the self's own word count"),
    ("WORLD = BABY; LIFE = HomeLife ",
     "def _name(i):\n    from school.homelife import ALL_WORDS\n    return ALL_WORDS[i] if i < len(ALL_WORDS) else f'#{i}'\n\n\nWORLD = BABY; LIFE = HomeLife "),
])
print('all patched')
