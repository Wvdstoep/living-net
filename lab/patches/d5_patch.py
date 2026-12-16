"""life 10 step D5: the world executes its decisions (run once from /app/workspace/living-net10)"""
import ast, sys
ROOT = '/app/workspace/living-net10/'

def patch(path, pairs):
    p = ROOT + path; s = open(p).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:70])
        s = s.replace(old, new)
    ast.parse(s); open(p, 'w').write(s); print('patched', path, len(pairs))

# (a) the hand goes through the drills too
patch('school/homelife.py', [
    ("fwd, turn, press = self.cmd; mv, p = self.step(0.0 if step == 1 else min(fwd, 0.1), turn, press)   # at the switch: no need to drive",
     "fwd, turn, press = self.cmd; mv, p = self.step(0.0 if step == 1 else min(fwd, 0.1), turn, press, **self.hand_kw())   # at the switch: no need to drive; (life 10 D5) the hand too"),
    ("fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press); rec['steps'] += 1",
     "fwd, turn, press = self.cmd; mv, p = self.step(fwd, turn, press, **self.hand_kw()); rec['steps'] += 1   # (life 10 D5) the hand too"),
    ("mv, p = self.step(fwd, turn, press); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p; pressed_any |= bool(p)",
     "mv, p = self.step(fwd, turn, press, **self.hand_kw()); yield (mv, 0.0, turn, 1.0 if press else 0.0), [], p; pressed_any |= bool(p)   # (life 10 D5) the hand too"),
    # (c, d) a push moves the contents along; a blocked push is counted apart and moves nothing
    ("            if not self.toy_free(nx, ny): nx, ny = x, y\n            self.pos[name] = (nx, ny, self.w.room_of(nx, ny)); who = 'self' if self.driver == 'self' else 'carrier'\n            self.push_stats.setdefault(name, {'self': 0, 'carrier': 0})[who] += 1; self.pushed = (name, who); self.events.append(f'{name} pushed ({who})')\n",
     "            who = 'self' if self.driver == 'self' else 'carrier'; ps = self.push_stats.setdefault(name, {'self': 0, 'carrier': 0, 'blocked': 0})\n"
     "            if not self.toy_free(nx, ny):                                        # (life 10 D5) a blocked push is no push: counted apart, nothing moves, no roll\n"
     "                ps['blocked'] = ps.get('blocked', 0) + 1; self.events.append(f'{name} push blocked ({who})'); continue\n"
     "            self.pos[name] = (nx, ny, self.w.room_of(nx, ny))\n"
     "            ps[who] += 1; self.pushed = (name, who); self.events.append(f'{name} pushed ({who})')\n"
     "            if self.t9 is not None: self.t9._carry(name); self.t9._sync_hidden()    # (life 10 D5) what is inside a pushed container goes along\n"),
])

# (b) one owner per thing
patch('school/routines9.py', [
    ("    def _take(self, name):\n        \"\"\"a person's hand is precise: it lifts this very thing (the baby's hand takes the nearest)\"\"\"\n        h = self.h; t9 = h.t9\n        if self.held is not None or name not in h.pos or name in h.hidden: return None\n",
     "    def _take(self, name, transfer=False):\n        \"\"\"a person's hand is precise: it lifts this very thing (the baby's hand takes the nearest).\n"
     "        (life 10 D5) one owner per thing: what the baby holds is not taken unless this is a transfer (asked for and given); then the baby's hand lets go first\"\"\"\n"
     "        h = self.h; t9 = h.t9\n        if self.held is not None or name not in h.pos or name in h.hidden: return None\n"
     "        if h.held == name:\n"
     "            if not transfer: self.st['takeRefused'] = self.st.get('takeRefused', 0) + 1; h.events.append(f'person leaves the {word_of(name)} in the hand'); return None\n"
     "            h.held = None; h.reach_now = None; t9.change(name, 'give', 'self', to='person')   # the transfer record: out of the baby's hand into the person's\n"),
    ("self.px = self.py = self.ph = 0.0; self.held = None; self.cur = None;",
     "self.px = self.py = self.ph = 0.0; self.held = None; self.offer = None; self.cur = None;"),
    ("        took = False\n        for _ in range(12):\n            h.pos[n] = (*h.hand_xy(), h.w.room_of(h.x, h.y)); t9.z[n] = t9.hand_h(); t9._carry(n)   # held out at the baby's hand\n            yield\n            if h.held == n: took = True; self.held = None; break\n",
     "        took = False; self.offer = n                                               # (life 10 D5) held out: the one moment the baby may take from the person's hand\n"
     "        for _ in range(12):\n            h.pos[n] = (*h.hand_xy(), h.w.room_of(h.x, h.y)); t9.z[n] = t9.hand_h(); t9._carry(n)   # held out at the baby's hand\n            yield\n"
     "            if h.held == n: took = True; self.held = None; t9.change(n, 'give', 'person', to='self'); break\n"
     "        self.offer = None\n"),
])

patch('school/things9.py', [
    ("        held = getattr(self.h, 'held', None); hh = self.hand_h()\n        return {n for n in HOLD if n in self.z and n not in self.h.hidden and n != held and abs(self.z[n] - hh) < 1.0\n",
     "        held = getattr(self.h, 'held', None); hh = self.hand_h(); r9 = getattr(self.h, 'r9', None)\n"
     "        ph = r9.held if r9 is not None and r9.held is not None and r9.held != getattr(r9, 'offer', None) else None   # (life 10 D5) what the person holds is in their hand, unless held out\n"
     "        return {n for n in HOLD if n in self.z and n not in self.h.hidden and n != held and n != ph and abs(self.z[n] - hh) < 1.0\n"),
])
print('ok')
