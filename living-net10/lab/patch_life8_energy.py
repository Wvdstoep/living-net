"""patch_life8_energy.py (life 8, 13 Dec 2026): the energy store and its four feelings, feeding, the bottle at the fridge, blind first days.

Idempotent: every edit checks whether it was applied already. Backups of the untouched files go to /app/local/checks/life8/pre_energy/.
Run from the living-net8 folder: python3 lab/patch_life8_energy.py
"""
import os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BK = '/app/local/checks/life8/pre_energy'
os.makedirs(BK, exist_ok=True)
changed = []

def edit(rel, pairs):
    p = os.path.join(ROOT, rel); s = open(p).read(); s0 = s
    for old, new in pairs:
        if new in s: continue
        assert s.count(old) == 1, (rel, s.count(old), old[:80])
        s = s.replace(old, new)
    if s != s0:
        b = os.path.join(BK, rel.replace('/', '__'))
        if not os.path.exists(b): shutil.copy2(p, b)
        open(p, 'w').write(s); changed.append(rel)

# ------------------------------------------------------------------ body_state: the store and the four feelings
edit('livingnet/body_state.py', [
("FEEL = 6                                             # D, S, A, g, P, B: appended to the body sense (net5.BODY = 11 + FEEL)   # (7C) B: boredom",
 "FEEL = 11                                            # D, S, A, g, P, B, H, T, W, Z, Y: appended to the body sense (net5.BODY = 11 + FEEL)   # (7C) B: boredom; (life 8) H hunger, T stress, W weakness, Z satisfaction, Y tiredness\n"
 "# (life 8, the owner, 13 Dec 2026: 'we live to eat') E  the energy store: full at birth, it drains with time, faster while it moves or cries; a feed fills half of it.\n"
 "#   H hunger        rises as the store empties (0 above 0.6, 1 at empty); a feed clears it for a few moments (satisfaction)\n"
 "#   T stress        near zero above half; climbs as the store gets low, faster after a cry nobody answered; it raises activation and the cry reflex\n"
 "#   W weakness      below a quarter: it moves slower and its voice is weaker; 1 at empty (it cannot move)\n"
 "#   Z satisfaction  1.0 the moment it is fed, gone in a few moments\n"
 "#   R  the rest store (the owner: rest is not hunger): full after a night; moving, crying and arousal drain it, keeping quiet refills it slowly, sleep refills it fully\n"
 "#   Y tiredness     rises as the rest store goes below half; a tired body moves slower, like a weak one, and its arousal settles faster\n"
 "# The stores themselves are not feelings: the network gets only these five, like the body gets balance. An empty energy store ends the day: it sleeps, and is fed in the night."),
("        self.last = {}                                                      # the events of the last step (for the viewer and the records)\n",
 "        self.last = {}                                                      # the events of the last step (for the viewer and the records)\n"
 "        self.E, self.H, self.T, self.W, self.Z = 1.0, 0.0, 0.0, 0.0, 0.0     # (life 8) the energy store and what it feels of it\n"
 "        self.drain, self.drain_move, self.drain_cry, self.meal, self.rT, self.rZ = 0.0008, 0.0008, 0.002, 0.5, 0.9, 0.8   # a day is ~900 moments: still it drains 0.7, moving all day 1.4 (two feeds); crying costs extra; a feed fills half\n"
 "        self.empty = False                                                  # (life 8) the store reached zero this moment (the day ends there)\n"
 "        self.R, self.Y = 1.0, 0.0; self.rest_drain, self.rest_move, self.rest_cry, self.rest_gain = 0.0003, 0.002, 0.0015, 0.003   # (life 8) the rest store and tiredness: ~300 moving moments tire it, quiet moments refill it\n"),
("        self.D, self.S, self.A, self.g, self.P, self.B = 0.3 * self.D, 0.5 * self.S, 0.0, 0.0, 0.0, 0.0\n",
 "        self.D, self.S, self.A, self.g, self.P, self.B = 0.3 * self.D, 0.5 * self.S, 0.0, 0.0, 0.0, 0.0\n"
 "        self.E = max(self.E, 0.9); self.T = self.Z = 0.0; self.empty = False; self.R = 1.0; self._energy_feel()   # (life 8) it is fed in the night, and a night's sleep fills the rest store: it wakes with an energy store of at least 0.9 and rested\n"),
("    def step(self, blocked=0.0, progress=0.0, contact=0.0, surprise=0.0, effort=0.0, settling=0.0, active=0.0, frozen=False, pain=0.0, change=0.0):",
 "    def _energy_feel(self):\n"
 "        \"\"\"(life 8) hunger and weakness follow the store; satisfaction hides hunger while it lasts\"\"\"\n"
 "        self.H = float(np.clip((0.6 - self.E) / 0.6, 0, 1)) * (1.0 - self.Z); self.W = float(np.clip((0.25 - self.E) / 0.25, 0, 1)); self.Y = float(np.clip((0.5 - self.R) / 0.5, 0, 1))\n\n"
 "    def step(self, blocked=0.0, progress=0.0, contact=0.0, surprise=0.0, effort=0.0, settling=0.0, active=0.0, frozen=False, pain=0.0, change=0.0, cried=0.0, fed=0.0):"),
("        b, p, c, s, e, q, pn, ch = (float(np.clip(v, 0, 1)) for v in (blocked, progress, contact, surprise, effort, settling, pain, change))\n",
 "        b, p, c, s, e, q, pn, ch = (float(np.clip(v, 0, 1)) for v in (blocked, progress, contact, surprise, effort, settling, pain, change))\n"
 "        cr, fd = float(np.clip(cried, 0, 1)), float(np.clip(fed, 0, 1))                                   # (life 8) it cried out loud; it was fed (by a person or at the bottle)\n"
 "        self.E = float(np.clip(self.E - self.drain - self.drain_move * max(float(active), e) - self.drain_cry * cr + self.meal * fd, 0, 1))\n"
 "        low = max(0.0, 0.5 - self.E) / 0.5                                                                # how far below half the store is\n"
 "        self.T = float(np.clip(self.rT * self.T + 0.1 * low + (0.1 * low if (cr > 0 and c == 0) else 0.0) + (0.05 if self.E < 0.25 else 0.0) - 0.5 * fd, 0, 1))\n"
 "        self.Z = float(np.clip(self.rZ * self.Z + fd, 0, 1)); self._energy_feel(); self.empty = self.E <= 0.0\n"
 "        quiet = 1.0 if (float(active) == 0 and e < 0.1 and cr == 0 and s < 0.1) else 0.0                   # (life 8) a quiet moment rests it\n"
 "        self.R = float(np.clip(self.R - self.rest_drain - self.rest_move * max(float(active), e) - self.rest_cry * cr - 0.001 * self.A + self.rest_gain * quiet, 0, 1)); self._energy_feel()\n"
 "        e = min(1.0, e + 0.5 * self.T) * (1.0 - 0.5 * self.Y)                                            # stress keeps it aroused; a tired body settles\n"
 "        if fd > 0: p, c = 1.0, 1.0                                                                        # a feed is progress and contact\n"),
("        self.t += 1; self.last = {'blocked': b, 'progress': p, 'contact': c, 'surprise': s, 'effort': e, 'settling': q, 'active': float(active), 'frozen': bool(frozen), 'pain': pn, 'change': ch, 'still': still}",
 "        self.t += 1; self.last = {'blocked': b, 'progress': p, 'contact': c, 'surprise': s, 'effort': e, 'settling': q, 'active': float(active), 'frozen': bool(frozen), 'pain': pn, 'change': ch, 'still': still, 'cried': cr, 'fed': fd, 'E': round(self.E, 3), 'R': round(self.R, 3)}"),
("    def feel(self): return [round(self.D, 4), round(self.S, 4), round(self.A, 4), round(self.g, 4), round(self.P, 4), round(self.B, 4)]",
 "    def feel(self): return [round(self.D, 4), round(self.S, 4), round(self.A, 4), round(self.g, 4), round(self.P, 4), round(self.B, 4), round(self.H, 4), round(self.T, 4), round(self.W, 4), round(self.Z, 4), round(self.Y, 4)]"),
("    return dict(blocked=blocked, progress=progress, contact=contact, surprise=float(np.clip(tick_surprise, 0, 1)), effort=effort, settling=settling, active=active, frozen=frozen, pain=pain, change=change)",
 "    cried = 1.0 if (r is not None and (r.get('exe') or {}).get('loud')) else 0.0                        # (life 8) its loud sound of the moment before\n"
 "    fed = 1.0 if m['check'].get('fed') else 0.0                                                        # (life 8) the milk came (a person fed it, or it drank at the bottle)\n"
 "    if fed: progress = 1.0; contact = 1.0\n"
 "    return dict(blocked=blocked, progress=progress, contact=contact, surprise=float(np.clip(tick_surprise, 0, 1)), effort=effort, settling=settling, active=active, frozen=frozen, pain=pain, change=change, cried=cried, fed=fed)"),
])

# ------------------------------------------------------------------ net5: six feelings in the change forecast, the feed reward, the diary keys
edit('livingnet/net5.py', [
("TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons', 'vctl', 'hold', 'odo', 'disc', 'surp')",
 "TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump', 'dec', 'exe', 'cons', 'vctl', 'hold', 'odo', 'disc', 'surp', 'fed', 'cried')   # (life 8) fed, cried"),
("def _f4(f):\n    \"\"\"(7C) D, S, A, B of a felt-body page (older pages without B: 0)\"\"\"\n    f = list(f); return np.asarray([f[0], f[1], f[2], f[5] if len(f) > 5 else 0.0], np.float32)",
 "NF = 7                                                       # (life 8) the feelings the change forecast covers: D, S, A, B, H, T, Y\n\ndef _f4(f):\n    \"\"\"(7C) D, S, A, B (life 8: and H hunger, T stress, Y tiredness) of a felt-body page (older pages without them: 0)\"\"\"\n    f = list(f); return np.asarray([f[0], f[1], f[2], f[5] if len(f) > 5 else 0.0, f[6] if len(f) > 10 else 0.0, f[7] if len(f) > 10 else 0.0, f[10] if len(f) > 10 else 0.0], np.float32)"),
("self.out_dfeel = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, 8));",
 "self.out_dfeel = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, 2 * NF));"),
("        self.disc_w, self.curio_w = 1.0, 0.5                                  # (7C) its own move copied too when it made something happen (disc) / when a surprise fell soon after (curio)\n",
 "        self.disc_w, self.curio_w = 1.0, 0.5                                  # (7C) its own move copied too when it made something happen (disc) / when a surprise fell soon after (curio)\n"
 "        self.stress_w, self.hunger_w, self.tired_w = 1.0, 0.5, 0.3                # (life 8) the planner: a command that will raise stress / hunger / tiredness is worth less; stress is the strongest feeling term\n"),
("                ahead = self._praise_ahead(); pr = [float(ahead[s + t + 1]) if ahead is not None and s + t + 1 < len(ahead) else 0.0 for b, s in enumerate(starts) if mv[b]]   # (2026-12-12) 'good!' heard soon after\n",
 "                ahead = self._praise_ahead(); pr = [float(ahead[s + t + 1]) if ahead is not None and s + t + 1 < len(ahead) else 0.0 for b, s in enumerate(starts) if mv[b]]   # (2026-12-12) 'good!' heard soon after\n"
 "                br = [float(x) if float(x) else max(self._dv('fed', s + t + j) for j in (1, 2, 3)) for x, s in zip(br, [s for b, s in enumerate(starts) if mv[b]])]   # (life 8) the milk within 3 moments counts like the light: what led there is learned more strongly\n"),
("de += [np.abs(q[:4] - tgo[0][:4]).mean(), np.abs(q[4:] - tgo[0][4:]).mean()]; dp += [np.abs(tgo[0][:4]).mean(), np.abs(tgo[0][4:]).mean()]; kd += 1",
 "de += [np.abs(q[:NF] - tgo[0][:NF]).mean(), np.abs(q[NF:] - tgo[0][NF:]).mean()]; dp += [np.abs(tgo[0][:NF]).mean(), np.abs(tgo[0][NF:]).mean()]; kd += 1"),
])

# ------------------------------------------------------------------ think: hunger and stress in the planner's worth
edit('livingnet/think.py', [
("gain = -(df[:, 0] + 0.5 * df[:, 4]) + 0.5 * (df[:, 1] + 0.5 * df[:, 5]) - getattr(net, 'bored_w', 0.5) * (df[:, 3] + 0.5 * df[:, 7]); v = v + net.feel_plan_w * gain;",
 "nf = df.shape[1] // 2; gain = -(df[:, 0] + 0.5 * df[:, nf]) + 0.5 * (df[:, 1] + 0.5 * df[:, nf + 1]) - getattr(net, 'bored_w', 0.5) * (df[:, 3] + 0.5 * df[:, nf + 3])\n"
 "            if nf >= 7: gain = gain - getattr(net, 'hunger_w', 0.5) * (df[:, 4] + 0.5 * df[:, nf + 4]) - getattr(net, 'stress_w', 1.0) * (df[:, 5] + 0.5 * df[:, nf + 5]) - getattr(net, 'tired_w', 0.3) * (df[:, 6] + 0.5 * df[:, nf + 6])   # (life 8) hunger, stress and tiredness ahead: worth less\n"
 "            v = v + net.feel_plan_w * gain;"),
])

# ------------------------------------------------------------------ talk: the cry reflex, weakness in the body and the voice, fed/cried in the diary
edit('school/talk.py', [
("        self.body = net.body; self.prev_r = None; self.prev_lit = None; self.prev_surprise = 0.0\n",
 "        self.body = net.body; self.prev_r = None; self.prev_lit = None; self.prev_surprise = 0.0\n"
 "        if hasattr(home, 'feed_stats'): home.body = net.body                   # (life 8) the home sees its hunger: a cry is answered with milk, the bottle at the fridge works\n"),
("        self.cons_last = self._resolve(m, feel)                            # (life 7A step 2) what came of the last decisions, written back to their pages\n",
 "        self.cons_last = self._resolve(m, feel)                            # (life 7A step 2) what came of the last decisions, written back to their pages\n"
 "        wk = max(float(getattr(self.body, 'W', 0.0)), 0.5 * float(getattr(self.body, 'Y', 0.0))); T8 = float(getattr(self.body, 'T', 0.0)); H8 = float(getattr(self.body, 'H', 0.0))   # (life 8) weakness (or half the tiredness), stress, hunger now\n"),
("        u = self.rng.random(); said = (u < self.say_rate) if self.say_rate is not None else (u < max(p, self.explore)); why = ('rate' if self.say_rate is not None else 'urge' if u < p else 'explore') if said else None   # (scene words 2) why it speaks\n",
 "        u = self.rng.random(); said = (u < self.say_rate) if self.say_rate is not None else (u < max(p, self.explore)); why = ('rate' if self.say_rate is not None else 'urge' if u < p else 'explore') if said else None   # (scene words 2) why it speaks\n"
 "        reflex = 0.7 * T8 * max(0.0, 1.0 - float(getattr(net.mem, 'day', 0) or 0) / 30.0)             # (life 8) the newborn's cry reflex: stress from an emptying store makes it cry; it fades over the first 30 days, then crying is its own choice\n"
 "        if not said and self.say_rate is None and H8 > 0.2 and u < reflex: said = True; why = 'cry'\n"),
("            vpic = picture_any(net.mouth, wave8k=wav)\n",
 "            if wk > 0 and wav is not None: wav = wav * (1.0 - 0.6 * wk)                                 # (life 8) weak: a weaker voice\n"
 "            vpic = picture_any(net.mouth, wave8k=wav)\n"),
("        self.home.cmd = cmd; self.home.cmd_explore = bool(try_press) and not bool(cmd_own[2])",
 "        if wk > 0: cmd = (cmd[0] * (1.0 - 0.7 * wk), cmd[1], cmd[2])                                  # (life 8) weak: it moves slower; at empty it hardly moves\n"
 "        self.home.cmd = cmd; self.home.cmd_explore = bool(try_press) and not bool(cmd_own[2])"),
("disc=float(ev.get('change', 0.0)), surp=float(self.prev_surprise))",
 "disc=float(ev.get('change', 0.0)), surp=float(self.prev_surprise), fed=bool(m['check'].get('fed')))   # (life 8) fed"),
("exe['vctl'] = vctl; net.note(dec=dec, exe=exe, vctl=vctl); idx", "exe['vctl'] = vctl; net.note(dec=dec, exe=exe, vctl=vctl, cried=bool(loud)); idx"),   # (life 8) cried: its loud sound of this moment
("'feel': feel, 'feelEv': dict(self.body.last), 'dec': dec, 'exe': exe, 'cons': self.cons_last}",
 "'feel': feel, 'feelEv': dict(self.body.last), 'dec': dec, 'exe': exe, 'cons': self.cons_last, 'energy': round(float(getattr(self.body, 'E', 1.0)), 3), 'rest': round(float(getattr(self.body, 'R', 1.0)), 3)}"),
])

# ------------------------------------------------------------------ homelife: feeding by the person, the bottle at the fridge, the caregiver's rhythm
edit('school/homelife.py', [
("        self.pos = {t[0]: (t[2], t[3], t[1]) for t in self.w.THINGS}; self.hidden = set()   # where each thing is now (movable things move)\n",
 "        self.pos = {t[0]: (t[2], t[3], t[1]) for t in self.w.THINGS}; self.hidden = set()   # where each thing is now (movable things move)\n"
 "        self.body = None; self.feed_q = None; self.fed_now = False; self.feed_stats = self._feed0()   # (life 8) talk gives it the felt body; a hungry cry is answered with milk after a delay\n"),
("    def _alone0(self): return {'moments': 0, 'moved': 0, 'presses': 0, 'pushes': 0, 'bumps': 0, 'calls': 0, 'lost': 0, 'answered': 0, 'lit': 0, 'newSeen': 0}\n",
 "    def _alone0(self): return {'moments': 0, 'moved': 0, 'presses': 0, 'pushes': 0, 'bumps': 0, 'calls': 0, 'lost': 0, 'answered': 0, 'lit': 0, 'newSeen': 0}\n"
 "    def _feed0(self): return {'cries': 0, 'answered': 0, 'fed': 0, 'lostCries': 0, 'selfFed': 0, 'rhythm': 0}   # (life 8) cries heard hungry, answered, feeds by a person, cries nobody heard, feeds at the bottle, feeds the caregiver gave unasked\n\n"
 "    def hungry(self, least=0.3): return self.body is not None and float(getattr(self.body, 'H', 0.0)) > least   # (life 8)\n\n"
 "    def at_fridge(self, within=0.8):\n"
 "        \"\"\"(life 8) the bottle is kept at the fridge: it is there when it stands within 0.8 m of it, facing it (within 70 degrees)\"\"\"\n"
 "        t = next((tt for tt in self.things_now() if tt[0] == 'fridge'), None)\n"
 "        if t is None: return False\n"
 "        dx, dy = t[2] - self.x, t[3] - self.y; d = math.hypot(dx, dy)\n"
 "        if d > within + t[6] / 2: return False\n"
 "        a = (math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi\n"
 "        return abs(a) < math.radians(70)\n"),
("        if not self.person_near():                                           # (7C) nobody near enough: its sound reaches no one\n            if loud or word is not None:\n                self.events.append('nobody near to hear it'); self.lost_calls += 1\n",
 "        if not self.person_near():                                           # (7C) nobody near enough: its sound reaches no one\n            if loud or word is not None:\n                self.events.append('nobody near to hear it'); self.lost_calls += 1\n"
 "                if loud and self.hungry(): self.feed_stats['lostCries'] += 1   # (life 8) a hungry cry nobody heard: it cost energy for nothing\n"),
("        if loud and self.dark_here() and self.alone_now: self.alone_stats['calls'] += 1\n",
 "        if loud and self.dark_here() and self.alone_now: self.alone_stats['calls'] += 1\n"
 "        if loud and self.hungry() and self.feed_q is None and not self.fed_now:   # (life 8) a hungry cry, a person near: 'yes', and the milk comes after the usual delay (if they were listening)\n"
 "            self.feed_stats['cries'] += 1\n"
 "            if self.rng.random() < lp: self.feed_q = int(self.rng.integers(self.circ['delay'][0], self.circ['delay'][1] + 1)); self.reply = 'yes'; self.feed_stats['answered'] += 1; self.events.append('it cried hungry: \"yes\" (the milk is coming)')\n"
 "            else: self.events.append('it cried hungry; nobody was listening')\n"),
("        if self.rolling: self._roll()                                        # (life 7A step 5) toys in motion move on before the picture is taken\n",
 "        if self.rolling: self._roll()                                        # (life 7A step 5) toys in motion move on before the picture is taken\n"
 "        self.fed_now = False                                                 # (life 8) the milk: a person's promised feed, or the bottle at the fridge when it is hungry and free\n"
 "        if self.feed_q is not None:\n"
 "            self.feed_q -= 1\n"
 "            if self.feed_q <= 0: self.feed_q = None; self.fed_now = True; self.feed_stats['fed'] += 1; self.events.append('the person feeds it'); voices = list(voices) + [('dinner', 0), ('yes', 0)]\n"
 "        elif self.driver == 'self' and self.hungry() and self.at_fridge(): self.fed_now = True; self.feed_stats['selfFed'] += 1; self.events.append('hungry at the fridge: it drinks from the bottle')\n"),
("'bump': bool(getattr(self, 'bump', False)),",
 "'bump': bool(getattr(self, 'bump', False)), 'fed': bool(self.fed_now),"),
("        self.help_stats = {'doorCalls': 0, 'doorOpened': 0, 'ballCalls': 0, 'ballFetched': 0, 'underSofa': 0}\n",
 "        self.help_stats = {'doorCalls': 0, 'doorOpened': 0, 'ballCalls': 0, 'ballFetched': 0, 'underSofa': 0}\n"
 "        self.feed_stats = self._feed0(); self.feed_q = None; self.fed_now = False   # (life 8)\n"),
("        if self.hour >= 19.0 and self.lights[r] and self.rng.random() < 0.5: self.lights[r] = False; self.events.append('the light goes off as they leave')\n",
 "        if self.hour >= 19.0 and self.lights[r] and self.rng.random() < 0.5: self.lights[r] = False; self.events.append('the light goes off as they leave')\n"
 "        if self.body is not None and float(getattr(self.body, 'E', 1.0)) < 0.7 and self.circ['family_here']: self.feed_q = 1; self.feed_stats['rhythm'] += 1; self.events.append('they feed it before they go')   # (life 8) the caregiver's rhythm\n"),
("            continue_stay += getattr(self, 'linger', 0)                    # the lab panel: a longer day, more moments at each thing\n",
 "            continue_stay += getattr(self, 'linger', 0)                    # the lab panel: a longer day, more moments at each thing\n"
 "            if self.hungry(0.5) and self.circ['family_here'] and self.feed_q is None and self.rng.random() < 0.7: self.feed_q = 1; self.feed_stats['rhythm'] += 1; self.events.append('the person sees it is hungry')   # (life 8) the caregiver's rhythm: at a visit they notice real hunger\n"),
])

# ------------------------------------------------------------------ world + homelife: things are solid (the owner, 13 Dec: it walked through the bed and the sofa); the sofa leaves the door
edit('school/world.py', [
("('sofa', 1, 5.8, 3.3, (0.2, 0.5, 0.2), 0.8, 1.6, None, None),", "('sofa', 1, 6.6, 0.8, (0.2, 0.5, 0.2), 0.8, 1.6, None, None),   # (life 8) the sofa stood on the living-bathroom door; now by the north wall"),
])
edit('school/homelife.py', [
("    def things_now(self):", "    def thing_at(self, x, y, margin=0.15):\n"
 "        \"\"\"(life 8) a solid thing stands there: every thing that is not a toy (toys are pushed). Long things (wider than 0.8 m) lie along x against a wall: 0.8 m deep.\"\"\"\n"
 "        for t in self.things_now():\n"
 "            if t[0] in self.w.movable: continue\n"
 "            hw = t[6] / 2 + margin; hd = min(t[6], 0.8) / 2 + margin\n"
 "            if abs(x - t[2]) < hw and abs(y - t[3]) < hd: return t[0]\n"
 "        return None\n\n"
 "    def free(self, x, y): return self.w.free(x, y) and self.thing_at(x, y) is None   # (life 8) floor with no wall and no solid thing\n"
 "    def toy_free(self, x, y): return self.w.free(x, y) and self.thing_at(x, y) in (None, 'sofa')   # (life 8) a toy rolls under the sofa, not into other things\n\n"
 "    def things_now(self):"),
("            if not self.w.free(nx, ny) or not self.w.free(nx + 0.15 * math.cos(self.h), ny + 0.15 * math.sin(self.h)): break\n",
 "            if not self.w.free(nx, ny) or not self.w.free(nx + 0.15 * math.cos(self.h), ny + 0.15 * math.sin(self.h)): break\n"
 "            if self.driver == 'self' and self.thing_at(nx + 0.15 * math.cos(self.h), ny + 0.15 * math.sin(self.h)) is not None: break   # (life 8) a solid thing: it bumps into it (the person steps around furniture)\n"),
])
for rel in ('school/homelife.py', 'school/tests7.py', 'school/tests7b.py'):                       # places are drawn on free floor, not inside a thing
    p = os.path.join(ROOT, rel); s = open(p).read(); s0 = s
    for a, b in (('if self.w.free(nx, ny): self.pos[name]', 'if self.toy_free(nx, ny): self.pos[name]'), ('if self.w.free(nx, ny)', 'if self.free(nx, ny)'), ('if not self.w.free(nx, ny): nx, ny = x, y', 'if not self.toy_free(nx, ny): nx, ny = x, y'),
                 ('if self.w.free(x, y)', 'if self.free(x, y)'), ('if self.w.free(tx, ty)', 'if self.free(tx, ty)'), ('if not self.w.free(tx, ty)', 'if not self.free(tx, ty)'),
                 ('if L.w.free(', 'if L.free('), ('(L.w.free(', '(L.free('), ('L.w.free(', 'L.free(')):
        s = s.replace(a, b)
    if s != s0:
        b = os.path.join(BK, rel.replace('/', '__'))
        if not os.path.exists(b): shutil.copy2(p, b)
        open(p, 'w').write(s); changed.append(rel)

# ------------------------------------------------------------------ run_life: blind first days, the day ends at an empty store, the energy record, the battery items
edit('school/run_life.py', [
("    ap.add_argument('--sound_only', action='store_true',",
 "    ap.add_argument('--blind_days', type=int, default=0, help='(life 8) its first days it sees only brightness and colour, no shapes, no depth (like a newborn)')\n"
 "    ap.add_argument('--sound_only', action='store_true',"),
("            for m in home.live_day():\n                r = tk.moment(m);",
 "            for m in home.live_day():\n"
 "                if a.blind_days and day <= a.blind_days: blind_moment(m)                             # (life 8) blind first days: brightness and colour only\n"
 "                r = tk.moment(m);"),
("                    fe['bumps'] = fe.get('bumps', 0) + int(bool(m['check'].get('bump')))   # (life 7A) how often it ran into things today\n",
 "                    fe['bumps'] = fe.get('bumps', 0) + int(bool(m['check'].get('bump')))   # (life 7A) how often it ran into things today\n"
 "                    if len(r['feel']) >= 10:                                                                   # (life 8) hunger, stress, the store\n"
 "                        fe['sumH'] = fe.get('sumH', 0.0) + r['feel'][6]; fe['sumT'] = fe.get('sumT', 0.0) + r['feel'][7]; fe['maxT'] = max(fe.get('maxT', 0.0), r['feel'][7]); fe['minE'] = min(fe.get('minE', 1.0), r.get('energy', 1.0)); fe['sumY'] = fe.get('sumY', 0.0) + r['feel'][10]; fe['minR'] = min(fe.get('minR', 1.0), r.get('rest', 1.0))\n"
 "                        fe['cries'] = fe.get('cries', 0) + int(r.get('why') == 'cry')\n"
 "                if getattr(net.body, 'empty', False):                                                     # (life 8) the store is empty: the day ends here, it sleeps (and is fed in the night)\n"
 "                    ts['emptyAt'] = n; home.events.append('its store is empty: the day ends, it sleeps'); print('EMPTY STORE on day', day, 'after', n, 'moments: the day ends', flush=True); break\n"),
("        if getattr(home, 'help_stats', None): log['days'][-1]['help'] = dict(home.help_stats, shutDoors=len(getattr(home, 'shut', ())))   # (7C)\n",
 "        if getattr(home, 'help_stats', None): log['days'][-1]['help'] = dict(home.help_stats, shutDoors=len(getattr(home, 'shut', ())))   # (7C)\n"
 "        if getattr(home, 'feed_stats', None) and getattr(net, 'body', None) is not None: log['days'][-1]['energy'] = dict(home.feed_stats, E=round(float(net.body.E), 3), R=round(float(net.body.R), 3), emptyAt=ts.get('emptyAt'), blind=bool(a.blind_days and day <= a.blind_days))   # (life 8)\n"),
("r.update(layout_tests(net, gemini, a.profile, trials=a.t7_trials)); r.update(new_thing_tests(net, gemini, a.profile, trials=a.t7_trials))",
 "r.update(layout_tests(net, gemini, a.profile, trials=a.t7_trials)); r.update(new_thing_tests(net, gemini, a.profile, trials=a.t7_trials))\n"
 "                    from school.tests8 import energy_tests; r.update(energy_tests(net, gemini, a.profile, trials=a.t7_trials))   # (life 8) cries when hungry and someone is near, waits when nobody is, goes to the bottle"),
("def words_now(net, m, gemini, ir_only=False, hour=None):",
 "def blind_moment(m):\n"
 "    \"\"\"(life 8) a newborn's eyes: the picture becomes its one mean colour (brightness and colour, no shapes); no infrared pair, no depth teacher\"\"\"\n"
 "    img = np.asarray(m['colour']); flat = np.broadcast_to(img.reshape(-1, img.shape[-1]).mean(0).astype(img.dtype), img.shape).copy() if img.ndim == 3 else np.full_like(img, img.mean())\n"
 "    m['colour'] = flat; m['eyes'] = [flat]; m['ir'] = None; m['teacher'] = dict(m.get('teacher') or {}, depth=None)\n\n"
 "def words_now(net, m, gemini, ir_only=False, hour=None):"),
])

# ------------------------------------------------------------------ liveview: the store in each frame (the viewer draws it)
edit('school/liveview.py', [
("'talkDay': rec.get('talk'), 'lab': rec.get('lab'), **self.sound(f'day-{d:03d}')}", "'talkDay': rec.get('talk'), 'lab': rec.get('lab'), 'energyDay': rec.get('energy'), 'aloneDay': rec.get('alone'), 'helpDay': rec.get('help'), **self.sound(f'day-{d:03d}')}   # (life 8) the stores' day, alone and help stats for the new viewer"),
("'understood': (rec.get('talk') or {}).get('understood'), 'test': False}]\n", "'understood': (rec.get('talk') or {}).get('understood'), 'test': False,\n                                                   'energy': rec.get('energy'), 'feel': {k: v for k, v in ((rec.get('talk') or {}).get('feel') or {}).items() if k in ('minE', 'minR', 'cries', 'bumps', 'n', 'sumH', 'sumT', 'sumY')}, 'alone': {k: v for k, v in (rec.get('alone') or {}).items() if k in ('moments', 'moved', 'calls', 'lost', 'answered', 'aloneDay')}}]   # (life 8)\n"),
("             **({'feel': talk['feel'], 'feelEv': {k: v for k, v in talk['feelEv'].items() if v}} if talk and talk.get('feel') else {}),",
 "             **({'feel': talk['feel'], 'feelEv': {k: v for k, v in talk['feelEv'].items() if v}} if talk and talk.get('feel') else {}), **({'energy': talk['energy'], 'rest': talk.get('rest')} if talk and talk.get('energy') is not None else {}),   # (life 8) the stores"),
])

print('patched:', changed if changed else 'nothing (already applied)')
