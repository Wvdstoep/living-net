"""life 6A, step 2 (2026-12-12): the ladder meets the circumstances (living-net6 only). Some tries from day 8: it is HELD 1.2 m from the
switch (its commands move nothing; the family lights the room only if it says 'on' and someone is home and does not refuse);
some tries from day 1: the room is already LIT (a press turns it off: the try is lost; doing nothing wins). When the family is out,
there is no praise and no guided hand. None of these tries count for promotion."""
import os
NET = '/app/workspace/living-net6'

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:90], s.count(old))
        s = s.replace(old, new)
    open(path + '.tmp', 'w').write(s); os.replace(path + '.tmp', path); print('patched', path)

patch(f'{NET}/school/homelife.py', [
    ("        P = self.ladder_place(stage)\n        if P is None: return\n        if stage != 2: self.hour = P['hour']; self.lights[P['room']] = False\n"
     "        for t in self.walk(P['x'], P['y'], stop=0.2, listen=False, light=False): yield t\n"
     "        a = math.degrees((P['h'] - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); yield (0.0, 0.0, a, 0.0), P['words'], False\n"
     "        self.events.append(f'ladder {stage}: ' + self.LADDER[stage]); self.driver = 'self'; won = False\n"
     "        st = self.ladder_stats.setdefault(str(stage), [0, 0]); st[0] += 1\n"
     "        at_stage, clean = stage == self.ladder, False\n"
     "        for _ in range(P['steps']):\n"
     "            fwd, turn, press = self.cmd; explore = self.cmd_explore           # taken together with the command: after the yield Talk has already written the next one\n"
     "            if stage == 1: fwd = 0.0                                         # at the switch: no need to drive\n"
     "            mv, p = self.step(fwd, turn, press); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p\n"
     "            if self.ladder_won(stage, P): won = True; clean = not (press and explore); break   # a try-out press (talk.py) wins the moment, not the stage\n"
     "        self.driver = 'carrier'; praise = ('good', 0) if self.family else ('yes', 0)\n"
     "        self.ladder_today.append((stage, int(won), int(won and clean), at_stage))\n"
     "        if won:\n",
     "        P = self.ladder_place(stage)\n        if P is None: return\n"
     "        held = stage >= 3 and self.rng.random() < self.circ['held_p']           # (6A) out of reach: carried, held 1.2 m from the switch\n"
     "        lit = stage >= 3 and not held and self.rng.random() < self.circ['lit_p']  # (6A) the light is on already: nothing to do\n"
     "        if held:\n"
     "            sx, sy, face = self.w.STAND[P['room']]; P = dict(P, x=sx - 1.2 * math.cos(face), y=sy - 1.2 * math.sin(face), h=face, steps=8)\n"
     "        if stage != 2: self.hour = P['hour']; self.lights[P['room']] = lit\n"
     "        for t in self.walk(P['x'], P['y'], stop=0.2, listen=False, light=False): yield t\n"
     "        a = math.degrees((P['h'] - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); yield (0.0, 0.0, a, 0.0), P['words'], False\n"
     "        self.events.append(f'ladder {stage}: ' + self.LADDER[stage] + (' (held)' if held else ' (lit already)' if lit else '')); won = False\n"
     "        st = self.ladder_stats.setdefault(str(stage), [0, 0]); st[0] += 1\n"
     "        at_stage, clean = stage == self.ladder and not held and not lit, False\n"
     "        if held:                                                             # its wheels are in the air; only a word can change anything\n"
     "            self.robot_said = None; outcome = 'no ask'\n"
     "            for _ in range(P['steps']):\n"
     "                self.step(0, 0); yield (0.0, 0.0, 0.0, 0.0), [], False\n"
     "                if self.robot_said == 'on':\n"
     "                    if not self.circ['family_here']: outcome = 'nobody'; self.asked_log.append((self.day, 'nobody')); break\n"
     "                    if self.rng.random() < self.circ['refuse_p']: outcome = 'refused'; self.asked_log.append((self.day, 'refused')); yield (0.0, 0.0, 0.0, 0.0), [('no', 0)], False; break\n"
     "                    outcome = 'light'; self.asked_log.append((self.day, 'light')); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False\n"
     "                    for t in self.light_on(): yield t\n"
     "                    won = True; break\n"
     "            self.events.append(f'ladder held: {outcome}'); self.ladder_today.append((stage, int(won), 0, False))\n"
     "            if won and self.circ['family_here']: self.praised = True; yield (0.0, 0.0, 0.0, 0.0), [('good', 0) if self.family else ('yes', 0)], False\n"
     "            return\n"
     "        self.driver = 'self'; pressed_any = False\n"
     "        for _ in range(P['steps']):\n"
     "            fwd, turn, press = self.cmd; explore = self.cmd_explore           # taken together with the command: after the yield Talk has already written the next one\n"
     "            if stage == 1: fwd = 0.0                                         # at the switch: no need to drive\n"
     "            mv, p = self.step(fwd, turn, press); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p; pressed_any |= bool(p)\n"
     "            if lit:\n"
     "                if p: self.events.append('ladder: pressed - dark now'); break   # (6A) the light was on: a press loses it\n"
     "                continue\n"
     "            if self.ladder_won(stage, P): won = True; clean = not (press and explore); break   # a try-out press (talk.py) wins the moment, not the stage\n"
     "        if lit: won = bool(self.lights[P['room']]) and not pressed_any\n"
     "        self.driver = 'carrier'; praise = ('good', 0) if self.family else ('yes', 0)\n"
     "        self.ladder_today.append((stage, int(won), int(won and clean), at_stage))\n"
     "        if not self.circ['family_here']:                                     # (6A) nobody home: no praise, no guided hand\n"
     "            self.events.append('ladder: ' + ('did it' if won else 'not done') + ', nobody home'); st[1] += int(won); return\n"
     "        if won:\n"),
])
print('6A ladder patched')
