"""u_cohort_patch.py (16 Dec 2026, the user): every new life is born as three seeds, lived day by day in turn by the lab controller.
Patches lab/controller.py (backup controller.py.bak-u). Run from living-net-eval: python3 lab/patches/u_cohort_patch.py"""
import ast, shutil, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'controller.py'); s = open(P).read()
if 'def cohort_tick' in s: raise SystemExit('already patched')
shutil.copy(P, P + '.bak-u')
def rep(old, new):
    global s; assert s.count(old) == 1, old[:60]; s = s.replace(old, new)

# 1. the constant
rep("NIGHT = ('night_steps', 'press_cost', 'lr')",
    "SEEDS = 3   # (16 Dec, the user) every new life is born as SEEDS seeds (K-s1..K-sn): the same code, world and settings, another --seed each, lived day by day in turn\n"
    "            # (one process at a time, the youngest seed first, so the three stay within a day of each other and every change reaches all three on the same day);\n"
    "            # runs.json 'seeds': 1 asks for a single birth. A cohort's knobs (the panel's and the night's) live in runs.json under the cohort key ('knobs').\n"
    "NIGHT = ('night_steps', 'press_cost', 'lr')")

# 2. --seed and the snapshot watcher in launch()
rep("    cmd += ['--t7_trials', str(int(r.get('t7_trials', 6)))]",
    "    cmd += ['--t7_trials', str(int(r.get('t7_trials', 6)))]\n"
    "    if r.get('seed'): cmd += ['--seed', str(int(r['seed']))]                  # (16 Dec) a cohort member's own dice, every day (run_life seeds the home with seed + age)")
rep("    if fresh:                                                               # its days as 3D episodes in the viewer, like life 4",
    "    if fresh or (r.get('cohort') and not watcher_alive(r['out'])):           # its days as 3D episodes in the viewer, like life 4 (a cohort member: the watcher is restarted when it has gone)")

# 3. the cohort functions before handle()
rep("def handle(q):",
    '''def watcher_alive(out):
    out = os.path.realpath(out)
    for line in subprocess.run(['ps', '-eo', 'stat=,args='], capture_output=True, text=True).stdout.splitlines():
        p = line.split(None, 1)
        if len(p) == 2 and 'Z' not in p[0] and 'school/snapshots.py' in p[1] and os.path.realpath(p[1].split()[2] if len(p[1].split()) > 2 else '') == out: return True
    return False


def age_of(r):
    d = jread(os.path.join(r['out'], 'log.json'), {}).get('days') or []
    return int(d[-1].get('day', 0)) if d else 0


def cohort_of(key, rr):
    """the cohort a key belongs to (the cohort record's key), or None"""
    r = rr.get(key) or {}
    return key if r.get('members') else r.get('cohort')


def make_cohort(key, rr, n, knobs):
    """(16 Dec, the user) a new life is born n times: K-s1..K-sn with the same code, world and settings and another --seed each. K itself
    becomes the cohort record (members, knobs, active). The night knobs of the cohort come from the run entry (night_steps, press_cost, lr),
    else the defaults. cohort_tick() lives their days in turn."""
    r = rr[key]; members = []
    for i in range(1, n + 1):
        mk = f'{key}-s{i}'; m = {a: b for a, b in r.items() if a not in ('pid', 'cmd', 'members', 'knobs', 'active', 'last', 'tries', 'seeds', 'waitT')}
        m.update({'name': f"{r['name']} (seed {i})", 'out': r['out'].rstrip('/') + f'-s{i}', 'seed': i, 'cohort': key, 'started': r.get('started')})
        if r.get('box'): m['box'] = r['box'].rstrip('/') + f'-s{i}'
        rr[mk] = m; members.append(mk)
    kn = labcontrol.clean(knobs or {})
    for nk in NIGHT:
        if nk in r: kn[nk] = r[nk]
    r.update({'members': members, 'seeds': n, 'knobs': kn, 'active': True, 'tries': {}})
    jwrite(RUNS, rr); note('cohort', key, 'born as', n, 'seeds:', ', '.join(members), '- their days are lived in turn, the youngest first; knobs', kn)
    return members


def cohort_tick():
    """every 5 s: an active cohort with no run living gets its next day: the youngest seed, one day per process (--until_age age+1)"""
    rr = runs()
    for key, r in list(rr.items()):
        if not r.get('members') or not r.get('active'): continue
        if procs(): return
        ok, why = can_start()
        if not ok:
            if time.time() - r.get('waitT', 0) > 600: r['waitT'] = time.time(); jwrite(RUNS, rr); note('cohort', key, 'waits:', why)
            return
        k = dict(DEFAULTS); k.update(r.get('knobs') or {}); until = int(k['until_age'])
        ms = sorted((age_of(rr[m]), i, m) for i, m in enumerate(r['members']) if m in rr)
        todo = [x for x in ms if x[0] < until]
        if not todo:
            r['active'] = False; jwrite(RUNS, rr); note('cohort', key, 'done: every seed lived to day', until, '(a higher until_age and continue for more)'); return
        age, i, m = todo[0]
        t = f'{m}@{age}'; tries = r.get('tries') or {}; tries[t] = tries.get(t, 0) + 1
        r['tries'] = {a: b for a, b in tries.items() if a.endswith(f'@{age}') or a.endswith(f'@{age - 1}')}
        if tries[t] > 2:
            r['active'] = False; jwrite(RUNS, rr); note('cohort', key, 'stopped:', m, 'did not get past day', age + 1, 'twice (its run.log says why); continue retries'); return
        r['last'] = m; jwrite(RUNS, rr)
        k['until_age'] = age + 1
        launch(m, not os.path.exists(os.path.join(rr[m]['out'], 'self.pt')), k, False)
        return


def handle(q):''')

# 4. handle(): cohort-aware actions
rep("    knobs.update({k: (cur[k] if cur.get('run') == key and k in cur else DEFAULTS[k]) for k in NIGHT})\n    if act == 'apply':\n        if key not in rr: return note('apply: no such run', key)\n",
    "    knobs.update({k: (cur[k] if cur.get('run') == key and k in cur else DEFAULTS[k]) for k in NIGHT})\n"
    "    ck = cohort_of(key, rr) if key else None                                 # (16 Dec) a cohort: apply / stop / continue act on the whole cohort\n"
    "    if ck and act == 'apply':\n"
    "        kn = dict(rr[ck].get('knobs') or {}); kn.update({a: b for a, b in labcontrol.clean(knobs).items() if a not in NIGHT}); rr[ck]['knobs'] = kn; jwrite(RUNS, rr)\n"
    "        return note('settings for cohort', ck, '(taken at each seed\\'s next day):', {a: kn[a] for a in labcontrol.KNOBS if a in kn})\n"
    "    if ck and act == 'stop':\n"
    "        rr[ck]['active'] = False; jwrite(RUNS, rr); return note('cohort', ck, 'pauses: the living seed ends its day with its self saved, no next day is started; continue resumes the turns')\n"
    "    if ck and act in ('continue', 'start'):\n"
    "        rr[ck]['active'] = True; rr[ck]['tries'] = {}; jwrite(RUNS, rr); return note('cohort', ck, 'continues: the turns resume (the youngest seed first)')\n"
    "    if act == 'apply':\n        if key not in rr: return note('apply: no such run', key)\n")
rep("        if os.path.exists(os.path.join(rr[key]['out'], 'self.pt')): return note('start: a self exists already for', key, '- use continue')\n"
    "        rr[key]['started'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()); jwrite(RUNS, rr); launch(key, True, knobs, bool(q.get('until_toddler')))",
    "        if os.path.exists(os.path.join(rr[key]['out'], 'self.pt')): return note('start: a self exists already for', key, '- use continue')\n"
    "        rr[key]['started'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()); jwrite(RUNS, rr)\n"
    "        n = int(rr[key].get('seeds', SEEDS))\n"
    "        if n > 1: return make_cohort(key, rr, n, knobs)                          # (16 Dec, the user) born as n seeds; cohort_tick starts the first day\n"
    "        launch(key, True, knobs, bool(q.get('until_toddler')))")
rep("            rr[key] = {'name': f'{key}: {name}', 'out': out, 'world': 'baby', 'by': 'lab', 'started': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}; jwrite(RUNS, rr)\n            launch(key, True, knobs, bool(q.get('until_toddler')))",
    "            rr[key] = {'name': f'{key}: {name}', 'out': out, 'world': 'baby', 'by': 'lab', 'started': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}; jwrite(RUNS, rr)\n"
    "            if SEEDS > 1: return make_cohort(key, rr, SEEDS, knobs)\n"
    "            launch(key, True, knobs, bool(q.get('until_toddler')))")

# 5. status: the cohorts
rep("    doc = {'updated': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'living': lv, 'runs': info,",
    "    cohorts = {k: {'members': [{'key': m, 'age': age_of(rr[m])} for m in r['members'] if m in rr], 'active': bool(r.get('active')), 'until': (r.get('knobs') or {}).get('until_age', DEFAULTS['until_age']), 'last': r.get('last')} for k, r in rr.items() if r.get('members')}\n"
    "    doc = {'updated': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'living': lv, 'runs': info, 'cohorts': cohorts,")

# 6. the loop
rep("        try: c1_due()\n        except Exception as e: print('c1 failed', repr(e), flush=True)\n",
    "        try: c1_due()\n        except Exception as e: print('c1 failed', repr(e), flush=True)\n"
    "        try: cohort_tick()\n        except Exception as e: print('cohort failed', repr(e), flush=True)\n")
ast.parse(s); open(P, 'w').write(s); print('controller.py patched (cohorts)')
