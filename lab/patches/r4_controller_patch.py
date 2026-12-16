"""(life 10 R4, launch audit 15 Dec) the controller's 'start' launches fresh (seed eye and ears, --big). A birth from a grown self
(birth10.sh grown writes init_self into runs.json) was silently ignored. Now: a fresh start whose entry names init_self, with no self.pt
yet, loads that self and gets no --big. Run once from living-net10. NOTE: the running controller (pid 753467) keeps its old code until it
is restarted; this file is read at its next start."""
import ast
p = '../living-net-eval/lab/controller.py'; s = open(p).read()
old = "    cmd += ['--init_eye', os.path.join(SEED, 'eye.pt'), '--init_ear', os.path.join(SEED, 'ear.pt')] if fresh else ["
new = "    grown = bool(fresh and r.get('init_self') and not os.path.exists(os.path.join(r['out'], 'self.pt')))   # (life 10 R4) a birth from a grown self (birth10.sh grown): that self, not the seeds, and no --big\n    cmd += (['--init_self', r['init_self']] if grown else ['--init_eye', os.path.join(SEED, 'eye.pt'), '--init_ear', os.path.join(SEED, 'ear.pt')]) if fresh else ["
assert s.count(old) == 1; s = s.replace(old, new)
old = "    if r.get('big') and fresh: cmd.append('--big')"
new = "    if r.get('big') and fresh and not grown: cmd.append('--big')"
assert s.count(old) == 1; s = s.replace(old, new)
old = "    note('started', key, 'fresh' if fresh else 'continue', 'pid', p.pid, k)"
new = "    note('started', key, 'grown' if grown else 'fresh' if fresh else 'continue', 'pid', p.pid, k)"
assert s.count(old) == 1; s = s.replace(old, new)
ast.parse(s); open(p, 'w').write(s); print('R4 controller patched')
