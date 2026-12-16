#!/usr/bin/env python3
"""(2026-12-13) 7C discovery mode, in the 7C code copy (/app/workspace/living-net7c):
  body_state: a 6th felt number B (boredom): rises while nothing happens, falls when something changes because of its own doing
              (a toy it pushed, a new thing in view, a new room entered) and a little with surprise. Detached like the others.
  events_of:  'change' (own-caused perceivable change) with a short memory of what it saw / where it was.
  talk:       notes disc (change) and surp (its surprise) on every diary page; the consequence record gets the situation (home.situation()).
  net5 night: its OWN moves are copied also when they made something happen (disc_w) and when a surprise fell soon after (curio_w);
              the feel forecast covers D,S,A,B (8 outputs); the planner reads boredom too (think: bored_w).
  load_self:  a saved tensor with fewer input columns is padded with zeros; a head of another shape starts fresh."""
import io, os, re, shutil
ROOT = '/app/workspace/living-net7c'
BK = '/app/local/checks/life7c/pre_discovery'; os.makedirs(BK, exist_ok=True)

def patch(path, edits, bk):
    s = io.open(path, encoding='utf-8').read()
    if any(new in s for old, new in edits if new != old): print('already:', path); return
    shutil.copy(path, os.path.join(BK, bk))
    for old, new in edits:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new)
    io.open(path, 'w', encoding='utf-8').write(s); print('patched', path)

# ---------------- body_state.py
B = os.path.join(ROOT, 'livingnet', 'body_state.py')
patch(B, [
  ("FEEL = 5                                             # D, S, A, g, P: appended to the body sense (net5.BODY = 11 + FEEL)",
   "FEEL = 6                                             # D, S, A, g, P, B: appended to the body sense (net5.BODY = 11 + FEEL)   # (7C) B: boredom"),
  ("    def __init__(self, rD=0.97, rS=0.98, rA=0.80, rise=0.10, recover=0.20, lonely=0.02, gdecay=0.95):\n"
   "        self.rD, self.rS, self.rA, self.rise, self.recover, self.lonely, self.gdecay = rD, rS, rA, rise, recover, lonely, gdecay\n"
   "        self.D = self.S = self.A = 0.0; self.g = 0.0; self.P = 0.0; self.rP = 0.5; self.t = 0",
   "    def __init__(self, rD=0.97, rS=0.98, rA=0.80, rise=0.10, recover=0.20, lonely=0.02, gdecay=0.95, rB=0.99, bore=0.03):\n"
   "        self.rD, self.rS, self.rA, self.rise, self.recover, self.lonely, self.gdecay = rD, rS, rA, rise, recover, lonely, gdecay\n"
   "        self.rB, self.bore = rB, bore                                       # (7C) boredom: rises 0.03 a moment while nothing happens; a change it caused takes 0.2 away\n"
   "        self.D = self.S = self.A = 0.0; self.g = 0.0; self.P = 0.0; self.rP = 0.5; self.t = 0; self.B = 0.0"),
  ("        self.D, self.S, self.A, self.g, self.P = 0.3 * self.D, 0.5 * self.S, 0.0, 0.0, 0.0",
   "        self.D, self.S, self.A, self.g, self.P, self.B = 0.3 * self.D, 0.5 * self.S, 0.0, 0.0, 0.0, 0.0"),
  ("    def step(self, blocked=0.0, progress=0.0, contact=0.0, surprise=0.0, effort=0.0, settling=0.0, active=0.0, frozen=False, pain=0.0):\n"
   "        \"\"\"one moment; every input 0..1 (bools are fine). frozen: held or in the dark -> the activity trace keeps its value\"\"\"\n"
   "        b, p, c, s, e, q, pn = (float(np.clip(v, 0, 1)) for v in (blocked, progress, contact, surprise, effort, settling, pain))",
   "    def step(self, blocked=0.0, progress=0.0, contact=0.0, surprise=0.0, effort=0.0, settling=0.0, active=0.0, frozen=False, pain=0.0, change=0.0):\n"
   "        \"\"\"one moment; every input 0..1 (bools are fine). frozen: held or in the dark -> the activity trace keeps its value.\n"
   "        change (7C): something it could perceive changed because of its own doing (a toy moved, a new thing in view, a new room)\"\"\"\n"
   "        b, p, c, s, e, q, pn, ch = (float(np.clip(v, 0, 1)) for v in (blocked, progress, contact, surprise, effort, settling, pain, change))\n"
   "        still = 1.0 if (c == 0 and float(active) == 0 and ch == 0 and s < 0.1) else 0.0                 # (7C) nothing happens to it and it does nothing\n"
   "        self.B = float(np.clip(self.rB * self.B + self.bore * still - self.recover * ch - 0.5 * self.rise * s, 0, 1))"),
  ("'active': float(active), 'frozen': bool(frozen), 'pain': pn}",
   "'active': float(active), 'frozen': bool(frozen), 'pain': pn, 'change': ch, 'still': still}"),
  ("    def feel(self): return [round(self.D, 4), round(self.S, 4), round(self.A, 4), round(self.g, 4), round(self.P, 4)]",
   "    def feel(self): return [round(self.D, 4), round(self.S, 4), round(self.A, 4), round(self.g, 4), round(self.P, 4), round(self.B, 4)]"),
  ("def events_of(m, r, home, prev_lit, tick_surprise):",
   "def events_of(m, r, home, prev_lit, tick_surprise, mem=None):"),
  ("    push = m['check'].get('push')\n    if push and push[1] == 'self': active = 1.0; progress = max(progress, 0.3)              # (life 7A step 5) it moved a toy itself: its own doing, and a small want met\n"
   "    return dict(blocked=blocked, progress=progress, contact=contact, surprise=float(np.clip(tick_surprise, 0, 1)), effort=effort, settling=settling, active=active, frozen=frozen, pain=pain)",
   "    push = m['check'].get('push')\n    if push and push[1] == 'self': active = 1.0; progress = max(progress, 0.3)              # (life 7A step 5) it moved a toy itself: its own doing, and a small want met\n"
   "    change = 1.0 if (push and push[1] == 'self') else 0.0                                     # (7C) a change it caused and can perceive\n"
   "    if mem is not None:                                                                       # a short memory of what it saw and where it was (the caller keeps it)\n"
   "        seen = m['check'].get('sees'); room = m['check'].get('room'); rs = mem.setdefault('seen', []); r0 = mem.get('room')\n"
   "        if free and seen is not None and seen not in rs: change = max(change, 0.7)             # a thing it had not seen for a while came into view by its own moving\n"
   "        if free and r0 is not None and room is not None and room != r0: change = max(change, 0.7)   # it drove into another room\n"
   "        if seen is not None: rs.append(seen)\n"
   "        del rs[:-12]; mem['room'] = room\n"
   "    return dict(blocked=blocked, progress=progress, contact=contact, surprise=float(np.clip(tick_surprise, 0, 1)), effort=effort, settling=settling, active=active, frozen=frozen, pain=pain, change=change)"),
], 'body_state.py')

# ---------------- talk.py
T = os.path.join(ROOT, 'school', 'talk.py')
patch(T, [
  ("        ev = events_of(m, self.prev_r, self.home, self.prev_lit, self.prev_surprise); feel = self.body.step(**ev)",
   "        if not hasattr(self, 'mem'): self.mem = {}\n"
   "        ev = events_of(m, self.prev_r, self.home, self.prev_lit, self.prev_surprise, self.mem); feel = self.body.step(**ev)"),
  ("        net.note(feel=feel, guess=guess, wclose=float(close) if (wav is not None and guess is not None) else 0.0, bump=bool(m['check'].get('bump')))",
   "        net.note(feel=feel, guess=guess, wclose=float(close) if (wav is not None and guess is not None) else 0.0, bump=bool(m['check'].get('bump')), disc=float(ev.get('change', 0.0)), surp=float(self.prev_surprise))   # (7C) disc: a change it caused; surp: its surprise this moment"),
  ("net.note(cons={'id': self.cons_id, 'actor': 'self' if free else 'carrier', 'expires': idx + self.HORIZON})",
   "net.note(cons={'id': self.cons_id, 'actor': 'self' if free else 'carrier', 'expires': idx + self.HORIZON, 'ctx': (self.home.situation() if hasattr(self.home, 'situation') else None)})"),
], 'talk.py')

# ---------------- net5.py
N = os.path.join(ROOT, 'livingnet', 'net5.py')
patch(N, [
  ("'cons', 'vctl', 'hold', 'odo')", "'cons', 'vctl', 'hold', 'odo', 'disc', 'surp')"),
  ("        self.press_cost = 0.0 ",
   "        self.disc_w, self.curio_w = 1.0, 0.5                                  # (7C) its own move copied too when it made something happen (disc) / when a surprise fell soon after (curio)\n"
   "        self.press_cost = 0.0 "),
  ("self.out_dfeel = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, 6))",
   "self.out_dfeel = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, 8))"),
  ("        f0 = np.asarray(list(fl[i])[:3], np.float32); f1 = np.asarray(list(fl[i + 1])[:3], np.float32); f4 = np.asarray(list(fl[i + 4])[:3], np.float32)",
   "        f0, f1, f4 = (_f4(fl[j]) for j in (i, i + 1, i + 4))                 # (7C) D, S, A, B"),
  ("                    q = torch.tanh(self.out_dfeel(torch.cat([h, torch.tensor(tgo[1])[None]], 1)))[0].numpy() / self.dfeel_scale; de += [np.abs(q[:3] - tgo[0][:3]).mean(), np.abs(q[3:] - tgo[0][3:]).mean()]; dp += [np.abs(tgo[0][:3]).mean(), np.abs(tgo[0][3:]).mean()]; kd += 1",
   "                    q = torch.tanh(self.out_dfeel(torch.cat([h, torch.tensor(tgo[1])[None]], 1)))[0].numpy() / self.dfeel_scale; de += [np.abs(q[:4] - tgo[0][:4]).mean(), np.abs(q[4:] - tgo[0][4:]).mean()]; dp += [np.abs(tgo[0][:4]).mean(), np.abs(tgo[0][4:]).mean()]; kd += 1"),
  ("                rw = torch.tensor([(0.0 if m and not (x or q > 0) else 1.0) + self.reward_w * x + self.praise_w * q for x, m, q in zip(br, me, pr)])",
   "                dsc = [self._dv('disc', s + t + 1) for b, s in enumerate(starts) if mv[b]]                                  # (7C) a change it caused the next moment\n"
   "                cur = [float(self._dv('surp', s + t + 1) > 0.15 and self._dv('surp', s + t + 3) < 0.5 * self._dv('surp', s + t + 1)) for b, s in enumerate(starts) if mv[b]]   # (7C) surprised, then understood\n"
   "                rw = torch.tensor([(0.0 if m and not (x or q > 0 or dd > 0 or cc > 0) else 1.0) + self.reward_w * x + self.praise_w * q + self.disc_w * dd + self.curio_w * cc for x, m, q, dd, cc in zip(br, me, pr, dsc, cur)])"),
  ("    def _dfeel_target(self, i):",
   "    def _dv(self, key, i):\n"
   "        \"\"\"(7C) a number noted on diary page i (disc, surp), 0.0 where the page has none (older pages)\"\"\"\n"
   "        l = self.diary.get(key); v = l[i] if (l is not None and 0 <= i < len(l)) else None\n"
   "        return float(v) if v is not None else 0.0\n\n"
   "    def _dfeel_target(self, i):"),
  ("        w = sd['core.weight_ih']; need = net.core.weight_ih.shape[1]\n",
   "        cur = net.state_dict()                                               # (7C) a saved tensor with fewer input columns is padded; a head of another shape starts fresh\n"
   "        for k in list(sd):\n"
   "            if k in cur and tuple(sd[k].shape) != tuple(cur[k].shape) and k != 'core.weight_ih':\n"
   "                if sd[k].dim() == 2 and sd[k].shape[0] == cur[k].shape[0] and sd[k].shape[1] < cur[k].shape[1]: sd[k] = torch.cat([sd[k], torch.zeros(sd[k].shape[0], cur[k].shape[1] - sd[k].shape[1])], 1)\n"
   "                else:\n"
   "                    del sd[k]; pfx = k.split('.')[0] + '.'\n"
   "                    if pfx not in new: new.append(pfx)\n"
   "        w = sd['core.weight_ih']; need = net.core.weight_ih.shape[1]\n"),
], 'net5.py')
s = io.open(N, encoding='utf-8').read()
if 'def _f4(' not in s:
    s = s.replace("\nclass LivingNet5(", "\ndef _f4(f):\n    \"\"\"(7C) D, S, A, B of a felt-body page (older pages without B: 0)\"\"\"\n    f = list(f); return np.asarray([f[0], f[1], f[2], f[5] if len(f) > 5 else 0.0], np.float32)\n\n\nclass LivingNet5(", 1)
    assert 'def _f4(' in s; io.open(N, 'w', encoding='utf-8').write(s); print('added _f4')

# ---------------- think.py
K = os.path.join(ROOT, 'livingnet', 'think.py')
patch(K, [
  ("            gain = -(df[:, 0] + 0.5 * df[:, 3]) + 0.5 * (df[:, 1] + 0.5 * df[:, 4]); v = v + net.feel_plan_w * gain; out['feelGain'] = [round(float(x), 3) for x in gain]",
   "            gain = -(df[:, 0] + 0.5 * df[:, 4]) + 0.5 * (df[:, 1] + 0.5 * df[:, 5]) - getattr(net, 'bored_w', 0.5) * (df[:, 3] + 0.5 * df[:, 7]); v = v + net.feel_plan_w * gain; out['feelGain'] = [round(float(x), 3) for x in gain]   # (7C) D,S,A,B at +1 then +4: less need, more contact, less boredom"),
], 'think.py')
print('done')
