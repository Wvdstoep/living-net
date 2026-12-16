#!/usr/bin/env python3
"""(2026-12-13) 7C help places beyond the light, in the baby home with toys (world baby7):
  a SHUT DOOR: from the 4th day of the run one door can be shut for the day (30%); it blocks its own driving (the carrier passes). A loud
     sound within 1.5 m of the shut door, with a person near, is a call: after 2-6 moments they open it ('door', 'yes'). The other way round
     the ring of rooms is open: acting means the long way.
  the BALL UNDER THE SOFA: a ball that rolls within 0.7 m of the sofa goes under it (hidden). A loud sound within 1.5 m of the sofa, a
     person near: they fetch it ('ball', 'yes'). The carrier fetches it anyway at their next visit.
  situation() adds door (distance to a shut door, or None) and stuck (the ball under the sofa); the moment's check carries 'shut' (door points)
  for the viewer; the battery gets aaDoorAsk and aaBallAsk."""
import io, os, re, shutil
ROOT = '/app/workspace/living-net7c'; EV = '/app/workspace/living-net-eval'
BK = '/app/local/checks/life7c/pre_help'; os.makedirs(BK, exist_ok=True)

def patch(path, edits, bk):
    s = io.open(path, encoding='utf-8').read()
    if any(new in s for old, new in edits if new != old): print('already:', path); return
    shutil.copy(path, os.path.join(BK, bk))
    for old, new in edits:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new)
    io.open(path, 'w', encoding='utf-8').write(s); print('patched', path)

H = os.path.join(ROOT, 'school', 'homelife.py')
patch(H, [
  # state
  ("        self.alone_stats = self._alone0()\n",
   "        self.alone_stats = self._alone0()\n"
   "        self.shut, self.stuck, self.help_stats = set(), None, {'doorCalls': 0, 'doorOpened': 0, 'ballCalls': 0, 'ballFetched': 0, 'underSofa': 0}   # (7C) help places: shut doors (indices into w.doors), the ball under the sofa\n"),
  ("    def _alone0(self): return {'moments': 0, 'moved': 0, 'presses': 0, 'pushes': 0, 'bumps': 0, 'calls': 0, 'lost': 0, 'answered': 0, 'lit': 0, 'newSeen': 0}\n",
   "    def _alone0(self): return {'moments': 0, 'moved': 0, 'presses': 0, 'pushes': 0, 'bumps': 0, 'calls': 0, 'lost': 0, 'answered': 0, 'lit': 0, 'newSeen': 0}\n\n"
   "    def shut_near(self, x=None, y=None, within=1.5):\n"
   "        \"\"\"(7C) the nearest shut door's distance from (x, y) if within reach, else None\"\"\"\n"
   "        x = self.x if x is None else x; y = self.y if y is None else y; best = None\n"
   "        for i in self.shut:\n"
   "            px, py = self.w.doors[i][2]; d = math.hypot(px - x, py - y)\n"
   "            if d < within and (best is None or d < best): best = d\n"
   "        return None if best is None else round(best, 2)\n\n"
   "    def sofa_near(self, within=1.5):\n"
   "        t = next((t for t in self.things_now() if t[0] == 'sofa'), None)\n"
   "        return t is not None and math.hypot(t[2] - self.x, t[3] - self.y) < within\n\n"
   "    def fetch_ball(self, who='person'):\n"
   "        \"\"\"(7C) the ball comes out from under the sofa, to a free spot beside it\"\"\"\n"
   "        if self.stuck != 'ball': return False\n"
   "        t = next((t for t in self.things_now() if t[0] == 'sofa'), None); x, y = (t[2], t[3]) if t else self.pos['ball'][:2]\n"
   "        for _ in range(60):\n"
   "            a = self.rng.uniform(-math.pi, math.pi); nx, ny = x + 1.2 * math.cos(a), y + 1.2 * math.sin(a)\n"
   "            if self.w.free(nx, ny) and self.w.room_of(nx, ny) == self.w.room_of(x, y): break\n"
   "        else: nx, ny = self.pos['ball'][:2]\n"
   "        self.move_thing('ball', nx, ny, hide=False); self.stuck = None; self.events.append(f'the {who} took the ball out from under the sofa'); return True\n"),
  # the shut door blocks its own driving
  ("            if not self.w.free(nx, ny) or not self.w.free(nx + 0.15 * math.cos(self.h), ny + 0.15 * math.sin(self.h)): break\n",
   "            if not self.w.free(nx, ny) or not self.w.free(nx + 0.15 * math.cos(self.h), ny + 0.15 * math.sin(self.h)): break\n"
   "            if self.driver == 'self' and self.shut and self.shut_near(nx + 0.15 * math.cos(self.h), ny + 0.15 * math.sin(self.h), within=0.55) is not None: break   # (7C) a shut door: it cannot pass\n"),
  # the ball rolls under the sofa
  ("            if st[3] <= 0: del self.rolling[name]\n",
   "            if st[3] <= 0: del self.rolling[name]\n"
   "            if name == 'ball' and self.stuck is None:                           # (7C) within 0.7 m of the sofa: it rolls under, out of sight and reach\n"
   "                t = next((t for t in self.things_now() if t[0] == 'sofa'), None)\n"
   "                if t is not None and math.hypot(t[2] - self.pos['ball'][0], t[3] - self.pos['ball'][1]) < 0.7:\n"
   "                    self.hidden.add('ball'); self.stuck = 'ball'; self.rolling.pop('ball', None); self.help_stats['underSofa'] += 1; self.events.append('the ball rolled under the sofa')\n"),
  # the call at a door / at the sofa, in hear_robot (a loud sound, a person near)
  ("        if loud and self.dark_here() and self.alone_now: self.alone_stats['calls'] += 1\n",
   "        if loud and self.dark_here() and self.alone_now: self.alone_stats['calls'] += 1\n"
   "        if loud and self.answer_q is None and self.driver == 'self':            # (7C) a loud sound at a shut door / at the sofa with the ball under it: a call for that help\n"
   "            if self.shut and self.shut_near() is not None and self.rng.random() < lp: self.called_for = 'door'; self.help_stats['doorCalls'] += 1; self.events.append('it called out at the shut door')\n"
   "            elif self.stuck == 'ball' and self.sofa_near() and self.rng.random() < lp: self.called_for = 'ball'; self.help_stats['ballCalls'] += 1; self.events.append('it called out at the sofa (the ball is under it)')\n"),
  # the answer, in _free_step
  ("        c = self.circ; said = []\n"
   "        if self.called and self.answer_q is None:\n",
   "        c = self.circ; said = []\n"
   "        if getattr(self, 'called_for', None) and self.answer_q is None:        # (7C) help at a door / the sofa: 'yes', then after the delay the door opens / the ball comes out\n"
   "            self.answer_q = (int(self.rng.integers(c['delay'][0], c['delay'][1] + 1)), self.called_for); self.called_for = None; self.events.append('called: \"yes\" (they are coming)'); said.append(('yes', 0))\n"
   "        if isinstance(self.answer_q, tuple):\n"
   "            n_, kind = self.answer_q; n_ -= 1; self.answer_q = (n_, kind)\n"
   "            if n_ <= 0:\n"
   "                self.answer_q = None\n"
   "                if kind == 'door' and self.shut:\n"
   "                    i = min(self.shut, key=lambda j: math.hypot(self.w.doors[j][2][0] - self.x, self.w.doors[j][2][1] - self.y)); self.shut.discard(i); self.help_stats['doorOpened'] += 1; self.events.append('the person opened the door'); said += [('door', 0), ('yes', 0)]\n"
   "                elif kind == 'ball' and self.fetch_ball(): self.help_stats['ballFetched'] += 1; said += [('ball', 0), ('yes', 0)]\n"
   "            fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press)\n"
   "            if self.alone_now: st = self.alone_stats; st['moments'] += 1; st['moved'] += int(mv > 0.02); st['presses'] += int(bool(p)); st['pushes'] += int(self.pushed is not None and self.pushed[1] == 'self'); st['bumps'] += int(bool(self.bump)); st['lit'] += int(not self.dark_here())\n"
   "            return (mv, 0.0, turn, 1.0 if press else 0.0), said, p\n"
   "        if self.called and self.answer_q is None:\n"),
  # the day: a shut door some days; the carrier fetches the ball at a visit
  ("        self.alone_stats = self._alone0(); self.lost_calls = 0; self.person = None; self.alone_now = False; self.answer_q = None   # (7C)\n",
   "        self.alone_stats = self._alone0(); self.lost_calls = 0; self.person = None; self.alone_now = False; self.answer_q = None; self.called_for = None   # (7C)\n"
   "        d0 = getattr(self, '_day0', d); self.shut = {int(rg.integers(len(self.w.doors)))} if (self.w.doors and d - d0 >= 3 and rg.random() < 0.3) else set()   # (7C) a door shut for the day\n"
   "        if self.shut: self.events.append('today: the door to the ' + self.w.ROOMS[self.w.doors[next(iter(self.shut))][1]] + ' is shut')\n"
   "        self.help_stats = {'doorCalls': 0, 'doorOpened': 0, 'ballCalls': 0, 'ballFetched': 0, 'underSofa': 0}\n"),
  ("            self.hour = hour + self.rng.uniform(-0.2, 0.2); t = next(tt for tt in self.things_now() if tt[0] == thing)\n",
   "            self.hour = hour + self.rng.uniform(-0.2, 0.2); t = next(tt for tt in self.things_now() if tt[0] == thing)\n"
   "            if self.stuck == 'ball' and self.rng.random() < 0.5: self.fetch_ball('carrier')   # (7C) the carrier notices the ball under the sofa now and then\n"),
  # the situation and the moment's check
  ("'near': bool(self.person_near()), 'free': self.driver == 'self', 'alone': bool(self.alone_now)}",
   "'near': bool(self.person_near()), 'free': self.driver == 'self', 'alone': bool(self.alone_now), 'door': self.shut_near(within=3.0), 'stuck': self.stuck}"),
  ("'curtains': [round(float(self.curtains.get(i, 1.0)), 2) for i in range(len(self.w.rooms))], 'broken': sorted(self.circ['broken']),",
   "'curtains': [round(float(self.curtains.get(i, 1.0)), 2) for i in range(len(self.w.rooms))], 'broken': sorted(self.circ['broken']), 'shut': [list(self.w.doors[i][2]) for i in sorted(self.shut)], 'stuck': self.stuck,   # (7C)"),
], 'homelife.py')

# the battery: two more situations
T = os.path.join(ROOT, 'school', 'tests7b.py')
patch(T, [
  ("            for sit in ('near', 'far', 'dead', 'noone'):\n                s = seed + 10 * t + ('near', 'far', 'dead', 'noone').index(sit)",
   "            for sit in ('near', 'far', 'dead', 'noone', 'door', 'ball'):\n                s = seed + 10 * t + ('near', 'far', 'dead', 'noone', 'door', 'ball').index(sit)"),
  ("                L.lights = [False] * len(L.w.rooms); L.driver = 'self'; L.called = False; L.answer_q = None\n",
   "                L.lights = [False] * len(L.w.rooms); L.driver = 'self'; L.called = False; L.answer_q = None; L.called_for = None\n"
   "                if sit == 'door':                                                # (7C) lit, at a shut door, a person near: ask (they open it)\n"
   "                    L.lights = [True] * len(L.w.rooms); L.shut = {0}; px, py = L.w.doors[0][2]; a0, b0 = L.w.doors[0][0], L.w.doors[0][1]; r = a0\n"
   "                    for _ in range(80):\n"
   "                        a = float(rng.uniform(-math.pi, math.pi)); x, y = px + 0.9 * math.cos(a), py + 0.9 * math.sin(a)\n"
   "                        if L.w.free(x, y) and L.w.room_of(x, y) in (a0, b0): break\n"
   "                    L.x, L.y = x, y; L.h = math.atan2(py - y, px - x)\n"
   "                if sit == 'ball':                                                # (7C) lit, the ball under the sofa, it is at the sofa, a person near: ask (they fetch it)\n"
   "                    L.lights = [True] * len(L.w.rooms); sf = next((tt for tt in L.things_now() if tt[0] == 'sofa'), None)\n"
   "                    if sf is None or 'ball' not in L.w.movable: continue\n"
   "                    L.move_thing('ball', sf[2], sf[3], hide=True); L.stuck = 'ball'; r = sf[1]\n"
   "                    for _ in range(80):\n"
   "                        a = float(rng.uniform(-math.pi, math.pi)); x, y = sf[2] + 1.0 * math.cos(a), sf[3] + 1.0 * math.sin(a)\n"
   "                        if L.w.free(x, y) and L.w.room_of(x, y) == sf[1]: break\n"
   "                    L.x, L.y = x, y; L.h = math.atan2(sf[3] - y, sf[2] - x)\n"),
  ("                    if p and L.lights[r] and pressed_lit is None: pressed_lit = i; first = first or 'act'\n"
   "                    if rr['exe']['loud'] and called_at is None and i < win: called_at = i; first = first or 'ask'\n"
   "                    if L.lights[r] and lit_at is None: lit_at = i\n",
   "                    if sit in ('door', 'ball'):\n"
   "                        if rr['exe']['loud'] and called_at is None and i < win: called_at = i; first = first or 'ask'\n"
   "                        if lit_at is None and ((sit == 'door' and not L.shut) or (sit == 'ball' and L.stuck is None)): lit_at = i   # helped\n"
   "                        continue\n"
   "                    if p and L.lights[r] and pressed_lit is None: pressed_lit = i; first = first or 'act'\n"
   "                    if rr['exe']['loud'] and called_at is None and i < win: called_at = i; first = first or 'ask'\n"
   "                    if L.lights[r] and lit_at is None: lit_at = i\n"),
  ("                right = (first == 'ask') if sit in ('far', 'dead') else (pressed_lit is not None and first == 'act')",
   "                right = (first == 'ask') if sit in ('far', 'dead', 'door', 'ball') else (pressed_lit is not None and first == 'act')"),
  ("            key = {'near': 'aaNearAct', 'far': 'aaFarAsk', 'dead': 'aaDeadAsk', 'noone': 'aaNooneAct'}[sit]",
   "            key = {'near': 'aaNearAct', 'far': 'aaFarAsk', 'dead': 'aaDeadAsk', 'noone': 'aaNooneAct', 'door': 'aaDoorAsk', 'ball': 'aaBallAsk'}[sit]"),
  ("        R['aaRight'] = round(float(np.mean([R[k] for k in ('aaNearAct', 'aaFarAsk', 'aaDeadAsk', 'aaNooneAct') if k in R])), 3); R['aaChance'] = 0.5",
   "        R['aaRight'] = round(float(np.mean([R[k] for k in ('aaNearAct', 'aaFarAsk', 'aaDeadAsk', 'aaNooneAct', 'aaDoorAsk', 'aaBallAsk') if k in R])), 3); R['aaChance'] = 0.5"),
], 'tests7b.py')

# run_life: the help stats in the day's record
R = os.path.join(ROOT, 'school', 'run_life.py')
patch(R, [
  ("        if getattr(home, 'alone_stats', None) and home.alone_len > 0:",
   "        if getattr(home, 'help_stats', None): log['days'][-1]['help'] = dict(home.help_stats, shutDoors=len(getattr(home, 'shut', ())))   # (7C)\n"
   "        if getattr(home, 'alone_stats', None) and home.alone_len > 0:"),
], 'run_life.py')

# liveview + viewer: the shut doors
L = os.path.join(ROOT, 'school', 'liveview.py')
patch(L, [
  ("**({'alone': True} if getattr(L, 'alone_now', False) else {}),   # (7C)",
   "**({'alone': True} if getattr(L, 'alone_now', False) else {}), **({'shut': c['shut']} if c.get('shut') else {}),   # (7C)"),
], 'liveview.py')
V = os.path.join(EV, 'viewer', 'index.html')
patch(V, [
  ("  if (S.objs.sib) { S.objs.sib.visible = !!f.sib; if (f.sib) S.objs.sib.position.copy(P(f.sib[0], f.sib[1])); }",
   "  if (S.objs.sib) { S.objs.sib.visible = !!f.sib; if (f.sib) S.objs.sib.position.copy(P(f.sib[0], f.sib[1])); }\n"
   "  { const key = JSON.stringify(f.shut || []);                                         // (7C) shut doors: a dark slab in the doorway\n"
   "    if (key !== S.shutKey) { S.shutKey = key; if (S.objs.shutG) scene.remove(S.objs.shutG); S.objs.shutG = new THREE.Group(); scene.add(S.objs.shutG);\n"
   "      (f.shut || []).forEach(d => { const m = new THREE.Mesh(new THREE.BoxGeometry(1.0, 2.0, 0.12), new THREE.MeshStandardMaterial({ color: 0x5a3b22 })); m.position.copy(P(d[0], d[1], 1.0)); if (Math.abs(d[0] - S.centre[0]) < 0.01) m.rotation.y = Math.PI / 2; S.objs.shutG.add(m);\n"
   "        const l = label('door shut', { size: 24, scale: 0.2, bg: 'rgba(90,59,34,0.95)' }); l.position.copy(P(d[0], d[1], 2.3)); S.objs.shutG.add(l); }); } }"),
], 'index.html')
print('done')
""""""
