"""life 7A step 1b (12 Dec 2026, the owner: 'when it walks against a wall it needs to hurt and learn of it from day 1'):
the world pushes back. living-net7 only.
  homelife: a self-driven forward command into a wall sets bump; the moment carries check['bump'] and a thud in its ears
  body_state: a fifth felt number P (pain): jumps on a bump, decays fast; a bump also raises activation and need
  talk: notes bump in the diary; events_of feeds pain
  net5: bump_cost (like press_cost): the forward command that led into a wall is learned as 'not forward here' from night 1
  run_life: --bump_cost (default 0.5); the day summary counts bumps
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

if 'bump_cost' in open(os.path.join(R, 'livingnet/net5.py')).read(): sys.exit('already applied')
for f in ('livingnet/net5.py', 'livingnet/body_state.py', 'school/talk.py', 'school/run_life.py', 'school/homelife.py'):
    shutil.copy(os.path.join(R, f), os.path.join(CK, os.path.basename(f) + '.pre_bump'))

patch('school/homelife.py', [
    ("            self.x, self.y = nx, ny; moved += abs(s)\n        pressed = False",
     "            self.x, self.y = nx, ny; moved += abs(s)\n"
     "        if self.driver == 'self' and fwd > 0.1 and moved < 0.02: self.bump = True   # (life 7A) it drove itself into a wall or a thing: felt, heard, and learned at night\n"
     "        pressed = False"),
    ("        mix += 30 * self.rng.standard_normal(mix.shape)\n",
     "        mix += 30 * self.rng.standard_normal(mix.shape)\n"
     "        if getattr(self, 'bump', False): self._thud(mix)                       # (life 7A) the knock of its own bump\n"),
    ("        mix += 30 * self.rng.standard_normal(mix.shape); return np.clip(mix, -32768, 32767).astype(np.int16)",
     "        mix += 30 * self.rng.standard_normal(mix.shape)\n"
     "        if getattr(self, 'bump', False): self._thud(mix)                       # (life 7A) the knock of its own bump\n"
     "        return np.clip(mix, -32768, 32767).astype(np.int16)\n\n"
     "    def _thud(self, mix, ms=60, loud=9000.0):\n"
     "        \"\"\"(life 7A) a short dull knock at the start of the moment: low-passed noise with a fast decay, in both ears\"\"\"\n"
     "        n = min(mix.shape[1], int(sw.SR * ms / 1000)); x = self.rng.standard_normal(n).astype(np.float32)\n"
     "        for _ in range(3): x = np.convolve(x, np.ones(8, np.float32) / 8, mode='same')     # dull\n"
     "        x = x / (np.abs(x).max() + 1e-6) * loud * np.exp(-np.arange(n, dtype=np.float32) / (n / 4)); mix[:, :n] += x[None]"),
    ("                       'lit': self.light(self.w.room_of(self.x, self.y)), 'sees': self.sees(), 'driver': self.driver, 'events': self.events,",
     "                       'lit': self.light(self.w.room_of(self.x, self.y)), 'sees': self.sees(), 'driver': self.driver, 'events': self.events, 'bump': bool(getattr(self, 'bump', False)),   # (life 7A)"),
    ("        m['speech'] = self.speech_now; m['praised'] = self.praised; self.praised = False; self.events = []",
     "        m['speech'] = self.speech_now; m['praised'] = self.praised; self.praised = False; self.events = []; self.bump = False   # (life 7A) the bump was felt this moment"),
])

patch('livingnet/body_state.py', [
    ("FEEL = 4                                             # D, S, A, g: appended to the body sense (net5.BODY = 11 + FEEL)",
     "FEEL = 5                                             # D, S, A, g, P: appended to the body sense (net5.BODY = 11 + FEEL)\n"
     "# P  pain          (12 Dec, the owner: the world must push back) a bump into a wall or a thing: a sharp number that fades in a few\n"
     "#                  moments; a bump also raises activation and need. The night learns the move that led into the wall as 'not here'."),
    ("        self.D = self.S = self.A = 0.0; self.g = 0.0; self.t = 0",
     "        self.D = self.S = self.A = 0.0; self.g = 0.0; self.P = 0.0; self.rP = 0.5; self.t = 0"),
    ("        self.D, self.S, self.A, self.g = 0.3 * self.D, 0.5 * self.S, 0.0, 0.0",
     "        self.D, self.S, self.A, self.g, self.P = 0.3 * self.D, 0.5 * self.S, 0.0, 0.0, 0.0"),
    ("    def step(self, blocked=0.0, progress=0.0, contact=0.0, surprise=0.0, effort=0.0, settling=0.0, active=0.0, frozen=False):",
     "    def step(self, blocked=0.0, progress=0.0, contact=0.0, surprise=0.0, effort=0.0, settling=0.0, active=0.0, frozen=False, pain=0.0):"),
    ("        b, p, c, s, e, q = (float(np.clip(v, 0, 1)) for v in (blocked, progress, contact, surprise, effort, settling))\n"
     "        self.D = float(np.clip(self.rD * self.D + self.rise * b - self.recover * p, 0, 1))",
     "        b, p, c, s, e, q, pn = (float(np.clip(v, 0, 1)) for v in (blocked, progress, contact, surprise, effort, settling, pain))\n"
     "        self.P = float(np.clip(self.rP * self.P + pn, 0, 1)); s = min(1.0, s + pn); b = min(1.0, b + 0.5 * pn)   # it hurts: sharp, then fades; and it startles and frustrates\n"
     "        self.D = float(np.clip(self.rD * self.D + self.rise * b - self.recover * p, 0, 1))"),
    ("        self.t += 1; self.last = {'blocked': b, 'progress': p, 'contact': c, 'surprise': s, 'effort': e, 'settling': q, 'active': float(active), 'frozen': bool(frozen)}",
     "        self.t += 1; self.last = {'blocked': b, 'progress': p, 'contact': c, 'surprise': s, 'effort': e, 'settling': q, 'active': float(active), 'frozen': bool(frozen), 'pain': pn}"),
    ("    def feel(self): return [round(self.D, 4), round(self.S, 4), round(self.A, 4), round(self.g, 4)]",
     "    def feel(self): return [round(self.D, 4), round(self.S, 4), round(self.A, 4), round(self.g, 4), round(self.P, 4)]"),
    ("    active = 1.0 if (free and cmd[0] > 0.1 and moved >= 0.02) else 0.0\n    frozen = (not free) or dark\n"
     "    return dict(blocked=blocked, progress=progress, contact=contact, surprise=float(np.clip(tick_surprise, 0, 1)), effort=effort, settling=settling, active=active, frozen=frozen)",
     "    active = 1.0 if (free and cmd[0] > 0.1 and moved >= 0.02) else 0.0\n    frozen = (not free) or dark\n"
     "    pain = 1.0 if m['check'].get('bump') else 0.0                                            # (life 7A) it ran into something\n"
     "    return dict(blocked=blocked, progress=progress, contact=contact, surprise=float(np.clip(tick_surprise, 0, 1)), effort=effort, settling=settling, active=active, frozen=frozen, pain=pain)"),
])

patch('school/talk.py', [
    ("        net.note(feel=feel, guess=guess, wclose=float(close) if (wav is not None and guess is not None) else 0.0)",
     "        net.note(feel=feel, guess=guess, wclose=float(close) if (wav is not None and guess is not None) else 0.0, bump=bool(m['check'].get('bump')))   # (life 7A) bump: this moment it hit something it drove into"),
])

patch('livingnet/net5.py', [
    ("TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose')",
     "TAIL = ('sound', 'depth', 'teacher', 'gaze', 'image', 'ir', 'ir2', 'own', 'speech', 'said', 'vpic', 'selfdrive', 'feel', 'guess', 'wclose', 'bump')"),
    ("        self.press_cost = 0.0                                                # (C, run_life --press_cost) its own press that brought no light is learned as 'do not press here'",
     "        self.press_cost = 0.0                                                # (C, run_life --press_cost) its own press that brought no light is learned as 'do not press here'\n"
     "        self.bump_cost = 0.5                                                 # (life 7A) its own forward command that ran it into a wall is learned as 'not forward here' (the world pushes back)"),
    ("                    if wasted.any(): total = total + self.press_cost * F.binary_cross_entropy_with_logits(pa[wasted, 3], torch.zeros(int(wasted.sum())))",
     "                    if wasted.any(): total = total + self.press_cost * F.binary_cross_entropy_with_logits(pa[wasted, 3], torch.zeros(int(wasted.sum())))\n"
     "                if self.bump_cost > 0:                                       # (life 7A) the move that hit the wall: forward -> 0 there (its own drive only)\n"
     "                    bumped = torch.tensor([bool(nxt[b].get('bump')) and bool(nxt[b].get('selfdrive')) for b in range(B) if mv[b]])\n"
     "                    if bumped.any(): total = total + self.bump_cost * (pa[bumped, 0].clamp(min=0) ** 2).mean()"),
])

patch('school/run_life.py', [
    ("    net.press_cost = a.press_cost;",
     "    net.press_cost = a.press_cost; net.bump_cost = a.bump_cost;"),
    ("ap.add_argument('--press_cost', type=float, default=0.0, help='(C) its own press that brought no light is learned as do-not-press-here');",
     "ap.add_argument('--press_cost', type=float, default=0.0, help='(C) its own press that brought no light is learned as do-not-press-here'); ap.add_argument('--bump_cost', type=float, default=0.5, help='(life 7A) its own forward move into a wall is learned as not-forward-here');"),
    ("                    if r['feel'][0] > 0.5: fe['highD'] += 1; fe['saidHighD'] += int(bool(r['said']))",
     "                    if r['feel'][0] > 0.5: fe['highD'] += 1; fe['saidHighD'] += int(bool(r['said']))\n"
     "                    fe['bumps'] = fe.get('bumps', 0) + int(bool(m['check'].get('bump')))   # (life 7A) how often it ran into things today"),
])
print('applied')
