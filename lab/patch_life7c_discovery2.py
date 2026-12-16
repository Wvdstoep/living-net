# patch_life7c_discovery2.py (2026-12-13 17:00): after its first alone day (day 83: 420 moments alone, 0 own-caused changes, 88 bumps, boredom up to 0.89)
# the 7C self went still in every alone stretch (moved 25-31 of 150, day-84 battery all 0). Cause: the discovery reward only fired on a push, a new
# thing in view or a new room (never on that day), while the bump cost taught 'forward -> 0' from 88 alone bumps. Babies find moving itself
# rewarding and getting free after a bump even more so. Changes (idempotent, on the 7C code copy only; the living process needs a restart at a day end):
#  1. body_state.events_of: moving freely (it drove and really moved) counts as a small change it caused (0.3); moving again right after a bump
#     (it got itself free) counts 0.7. A moment with a bump stays 0.
#  2. net5: bump_cost 0.5 -> 0.3 (the escape reward now carries the other half of the lesson: turn away, do not freeze).
import os, shutil, sys
ROOT = '/app/workspace/living-net7c'; BK = '/app/local/checks/life7c/pre_discovery2'
os.makedirs(BK, exist_ok=True)

def patch(rel, pairs):
    p = os.path.join(ROOT, rel); s = open(p).read(); s0 = s
    if not os.path.exists(os.path.join(BK, os.path.basename(rel))): shutil.copy(p, os.path.join(BK, os.path.basename(rel)))
    for old, new in pairs:
        if new in s: continue
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    if s != s0: open(p, 'w').write(s); print('patched', rel)
    else: print('already', rel)

patch('livingnet/body_state.py', [(
"    change = 1.0 if (push and push[1] == 'self') else 0.0                                     # (7C) a change it caused and can perceive\n",
"    change = 1.0 if (push and push[1] == 'self') else 0.0                                     # (7C) a change it caused and can perceive\n"
"    if active and pain == 0.0: change = max(change, 0.3)                                      # (7C.2) it drove and really moved: a small effect of its own (moving is not boring)\n"
"    if mem is not None and mem.get('bump') and active and pain == 0.0: change = max(change, 0.7)   # (7C.2) it got itself free right after a bump: turning away worked\n"
"    if mem is not None: mem['bump'] = pain > 0.0\n")])
patch('livingnet/net5.py', [(
"        self.bump_cost = 0.5                                                 # (life 7A)",
"        self.bump_cost = 0.3                                                 # (7C.2: was 0.5; the escape reward carries the rest)  (life 7A)")])
patch('school/run_life.py', [("add_argument('--bump_cost', type=float, default=0.5, help='(life 7A)", "add_argument('--bump_cost', type=float, default=0.3, help='(7C.2: was 0.5) (life 7A)")])
