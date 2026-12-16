"""life 6A, steps 5-6 (2026-12-12), living-net6 only.
5. memory: from day 10, every 10th day the phone is put somewhere else in its room. That day it is visited and named as always; the
   next 7 days it is skipped and never named. Test (memory7): eyes closed, cued 'come phone', from a start as far from the old place as
   from the new: does it end nearer the new place? (chance 0.5; random walker as yardstick)
6. transfer: in the toddler world (never lived in): the ball is in the closed toybox, 'ball' is said, it is put down: how often does it
   speak in 10 steps, against the same scene with the ball on the floor. A first instrument only: it counts words, not understanding.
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
    ("        self.last_press = None; self.asked_log = []",
     "        self.last_press = None; self.asked_log = []\n        self.moved_on, self.quiet = {}, {}                                     # (6A memory) thing -> (day it moved, old place); thing -> last quiet day"),
    ("        self.events.append('today: ' + ('switch broken in '",
     "        if d >= 10 and d % 10 == 0 and 'phone' in self.pos:                    # (6A memory) the phone goes somewhere else in its room; shown today, then 7 quiet days\n"
     "            x, y, r = self.pos['phone']; x0, y0 = self.w.rooms[r]['rect'][:2]\n"
     "            for _ in range(200):\n"
     "                nx, ny = x0 + rg.uniform(0.5, 3.5), y0 + rg.uniform(0.5, 3.5)\n"
     "                if self.w.free(nx, ny) and 1.5 < math.hypot(nx - x, ny - y) < 3.2 and self.w.room_of(nx, ny) == r: break\n"
     "            else: nx, ny = x, y\n"
     "            self.moved_on['phone'] = (d, (x, y)); self.quiet['phone'] = d + 7; self.pos['phone'] = (nx, ny, r); self.events.append('today: the phone is somewhere else')\n"
     "        self.events.append('today: ' + ('switch broken in '"),
    ("    def visible(self, t):",
     "    def _quiet(self, name):\n"
     "        \"\"\"(6A memory) a thing that moved is not visited or named for 7 days after the day it was shown\"\"\"\n"
     "        return name in self.quiet and self.moved_on.get(name, (0,))[0] < self.day <= self.quiet[name]\n\n"
     "    def visible(self, t):"),
    ("        for hour, thing, word in plan:\n            self.hour = hour + self.rng.uniform(-0.2, 0.2); t = next(tt for tt in self.things_now() if tt[0] == thing)",
     "        for hour, thing, word in plan:\n            if self._quiet(thing): continue                                   # (6A memory)\n"
     "            self.hour = hour + self.rng.uniform(-0.2, 0.2); t = next(tt for tt in self.things_now() if tt[0] == thing)"),
    ("                if seen and self.rng.random() < (0.3 if self.family else 0.6): said.append((seen, 0))",
     "                if seen and not self._quiet(seen) and self.rng.random() < (0.3 if self.family else 0.6): said.append((seen, 0))"),
    ("            ts = [t for t in self.things_now() if t[1] == r] if self.ladder_on else []",
     "            ts = [t for t in self.things_now() if t[1] == r and not self._quiet(t[0])] if self.ladder_on else []"),
    ("                s = self.sees() if ts else None; said = ([(s, 0)] if s and self.rng.random() < 0.8 else [])",
     "                s = self.sees() if ts else None; s = None if s and self._quiet(s) else s; said = ([(s, 0)] if s and self.rng.random() < 0.8 else [])"),
])

patch(f'{NET}/school/run_life.py', [
    ("            with disposable(net):                                       # (2026-12-12) the tests leave nothing in the self\n",
     "            net._world = {'phone': tuple(home.pos['phone'][:2]), 'moved': home.moved_on.get('phone'), 'day': day} if 'phone' in home.pos else None   # (6A memory) for memory7\n"
     "            with disposable(net):                                       # (2026-12-12) the tests leave nothing in the self\n"),
    # a policy that can close its eyes
    ("    R = {}; own_state = [None]\n    def net_policy(m, rng):\n        feed(net, m, gemini, own=own_state[0]); a = net.act(); cmd = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)\n        own_state[0] = own_vec(cmd, False); return cmd\n",
     "    R = {}; own_state = [None]\n    def net_policy_c(closed):\n        def f(m, rng):\n            feed(net, m, gemini, eyes_closed=closed, own=own_state[0]); a = net.act(); cmd = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)\n            own_state[0] = own_vec(cmd, False); return cmd\n        return f\n    net_policy = net_policy_c(False)\n"),
    ("    w, q = newroom_eps(net_policy); wr, _ = newroom_eps(random_policy(max(q, 0.02)))\n    R['newRoomNet'], R['newRoomRandom'] = w, wr\n    return R\n",
     "    w, q = newroom_eps(net_policy); wr, _ = newroom_eps(random_policy(max(q, 0.02)))\n    R['newRoomNet'], R['newRoomRandom'] = w, wr\n"
     "    # 5. memory: the phone moved 7+ days ago and was not named since; eyes closed, 'come phone': nearer the new place at the end?\n"
     "    wv = getattr(net, '_world', None)\n"
     "    if wv and wv.get('moved') and wv['day'] - wv['moved'][0] >= 7:\n"
     "        new, old = wv['phone'], wv['moved'][1]\n"
     "        def memory_eps(policy, n=12):\n"
     "            rng = np.random.default_rng(70); prng = np.random.default_rng(71); right = went = tot = 0\n"
     "            mx, my = (new[0] + old[0]) / 2, (new[1] + old[1]) / 2; ax, ay = new[1] - old[1], old[0] - new[0]; nrm = math.hypot(ax, ay) or 1.0\n"
     "            for e in range(n):\n"
     "                L = HomeLife(7000 + e, profile, real=tr, ir_width=IRW); L.pos['phone'] = (new[0], new[1], L.w.room_of(*new)); r = L.pos['phone'][2]\n"
     "                for _ in range(200):\n"
     "                    s = rng.uniform(0.8, 2.0) * (1 if rng.random() < 0.5 else -1); x, y = mx + s * ax / nrm, my + s * ay / nrm\n"
     "                    if L.w.free(x, y) and L.w.room_of(x, y) == r: break\n"
     "                else: continue\n"
     "                L.hour = 15.0; L.lights = [True] * len(L.w.rooms); L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None; tot += 1\n"
     "                for t in range(10):\n"
     "                    m = L.moment(mv, [('come', 0), ('phone', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0)\n"
     "                dn, do = math.hypot(new[0] - L.x, new[1] - L.y), math.hypot(old[0] - L.x, old[1] - L.y); right += dn < do; went += math.hypot(L.x - x, L.y - y) > 0.5\n"
     "            return (round(right / tot, 3), round(went / tot, 3)) if tot else (None, None)\n"
     "        R['memory7Net'], R['memory7Moved'] = memory_eps(net_policy_c(True)); R['memory7Random'], _ = memory_eps(lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), False))\n"
     "        R['memory7Days'] = wv['day'] - wv['moved'][0]\n"
     "    # 6. transfer: the ball in the closed toybox (toddler world, never lived in): does it speak, against the ball on the floor\n"
     "    if net.talk and real:\n"
     "        from school.talk import Talk\n"
     "        TL = life_class('toddler'); lis_t = listener('train', 'toddler')\n"
     "        def toybox_eps(hidden, n=8):\n"
     "            says = steps = 0; words = {}\n"
     "            for e in range(n):\n"
     "                L = TL(8000 + e, profile, real='test', ir_width=IRW, talk=True); L.day = 20; net.new_day(); tk = Talk(net, L, gemini, lis_t, explore=0.0, seed=400 + e)\n"
     "                bx, by, _ = L.pos['toybox']\n"
     "                if hidden: L.move_thing('ball', bx, by, hide=True)\n"
     "                else:\n"
     "                    for k in range(16):\n"
     "                        a = k * math.pi / 8; px, py = bx + 1.0 * math.cos(a), by + 1.0 * math.sin(a)\n"
     "                        if L.w.free(px, py) and L.w.room_of(px, py) == L.w.room_of(bx, by): L.move_thing('ball', px, py); break\n"
     "                for mv, said, p in L.walk(bx, by, stop=1.2, listen=False): tk.moment(L.moment(mv, said))\n"
     "                a = math.degrees((math.atan2(by - L.y, bx - L.x) - L.h + math.pi) % (2 * math.pi) - math.pi); L.step(0, a); tk.moment(L.moment((0.0, 0.0, a, 0.0), [('ball', 0), ('toybox', 0)]))\n"
     "                L.driver = 'self'\n"
     "                for t in range(10):\n"
     "                    fwd, turn, press = L.cmd; moved, p = L.step(fwd, turn, press); o = tk.moment(L.moment((moved, 0.0, turn, 1.0 if press else 0.0), [])); steps += 1\n"
     "                    if o['word']: says += 1; words[o['word']] = words.get(o['word'], 0) + 1\n"
     "            return round(says / max(1, steps), 3), words\n"
     "        R['askToyboxHidden'], R['toyboxWords'] = toybox_eps(True); R['askBallVisible'], R['ballWords'] = toybox_eps(False)\n"
     "    return R\n"),
])
print('6A memory + transfer patched')
""""""
