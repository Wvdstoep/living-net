"""patch_life7b_cons.py (7B, 2026-12-13): consequence records with an id, an actor and an expiry (the audit's open point).
Before: an open chain was [diary index, lit then, pressed, said, moments left] and the record got only reply/bump/praise/feel/lit, then lit5/after.
Now every decision opens chain number id (per Talk, i.e. per day) with actor ('self' when it drove, 'carrier' when held) and expires
(= index + HORIZON); the page gets {id, actor, expires} at once, the next moment adds reply/bump/praise/feel/lit, and when the chain
settles (light came, or expired) lit5, after and by: who brought the light ('self' / 'carrier' pressed, 'other' = nobody near pressed).
Idempotent; backup /app/local/checks/life7b/pre_cons/talk.py. Run: python3 lab/patch_life7b_cons.py"""
import os, shutil
NET = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_cons'; os.makedirs(BK, exist_ok=True)
p = os.path.join(NET, 'school/talk.py'); s = open(p).read()
if 'cons_id' in s: print('already patched'); raise SystemExit
shutil.copy2(p, os.path.join(BK, 'talk.py'))
edits = [
    ("        self.open = []; self.HORIZON = 20", "        self.open = []; self.HORIZON = 20; self.cons_id = 0"),
    ("        self.open.append([idx, lit_of(m), bool(cmd[2]) and free, bool(said), self.HORIZON])",
     "        self.cons_id += 1; self.open.append([idx, lit_of(m), bool(cmd[2]) and free, bool(said), self.HORIZON, self.cons_id, 'self' if free else 'carrier']); net.note(cons={'id': self.cons_id, 'actor': 'self' if free else 'carrier', 'expires': idx + self.HORIZON})   # (7B) a numbered chain with its actor and expiry"),
    ("        for ch in self.open:\n            idx, lit0, pressed, said, left = ch; came = lit > lit0 + 0.3\n"
     "            if left == self.HORIZON:                                        # the moment right after: reply, bump, praise, feel\n"
     "                last = {'reply': kind if said else None, 'bump': bool(m['check'].get('bump')), 'praise': bool(m.get('praised')), 'feel': [round(v, 2) for v in feel[:3]], 'lit': came}\n"
     "                net.note_at(idx, cons=last)\n"
     "            if came or left == 1:                                           # settled: the light came, or 5 moments passed\n"
     "                d = net.diary.get('cons', []); c = dict(d[idx]) if idx < len(d) and d[idx] else {}; c['lit5'] = bool(came); c['after'] = self.HORIZON + 1 - left; net.note_at(idx, cons=c)\n"
     "            else: ch[4] -= 1; keep.append(ch)",
     "        for ch in self.open:\n            idx, lit0, pressed, said, left, cid, actor = ch; came = lit > lit0 + 0.3\n"
     "            d = net.diary.get('cons', []); c = dict(d[idx]) if idx < len(d) and d[idx] else {'id': cid, 'actor': actor, 'expires': idx + self.HORIZON}   # (7B) the record of that decision\n"
     "            if left == self.HORIZON:                                        # the moment right after: reply, bump, praise, feel\n"
     "                c.update({'reply': kind if said else None, 'bump': bool(m['check'].get('bump')), 'praise': bool(m.get('praised')), 'feel': [round(v, 2) for v in feel[:3]], 'lit': came}); last = c\n"
     "                net.note_at(idx, cons=c)\n"
     "            if came or left == 1:                                           # settled: the light came, or the chain expired\n"
     "                c = dict(c); c['lit5'] = bool(came); c['after'] = self.HORIZON + 1 - left\n"
     "                c['by'] = (('self' if m['check'].get('driver') == 'self' else 'carrier') if m['check'].get('pressed') else 'other') if came else None   # who brought the light: a press by it / by the one carrying it; else someone elsewhere\n"
     "                net.note_at(idx, cons=c)\n"
     "            else: ch[4] -= 1; keep.append(ch)"),
]
for old, new in edits:
    assert s.count(old) == 1, (old[:80], s.count(old)); s = s.replace(old, new)
open(p, 'w').write(s); print('talk.py patched', len(edits), 'edits')
