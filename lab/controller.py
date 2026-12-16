"""lab/controller.py - the lab desk behind the viewer's Lab tab.

The viewer (viewer/server.js) only drops requests into viewer/lab/inbox/. This controller, running in the workspace,
reads them and is the only one that starts runs or writes the settings a run reads each day (school/labcontrol.py).
Rules it keeps: one training run at a time, a memory limit on every run (ulimit -v 8000000), enough free memory and
disk before a start, stops are gentle (after the day, with the self saved). It writes viewer/lab/status.json.
Usage (from living-net-eval): nohup python3 -u lab/controller.py > lab/controller.log 2>&1 &
"""
import os, sys, json, time, glob, shlex, subprocess, shutil, re
EV = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); NET = os.path.realpath(os.path.join(EV, '..', 'living-net'))
LAB = os.path.join(EV, 'viewer', 'lab'); INBOX = os.path.join(LAB, 'inbox'); SETTINGS = os.path.join(LAB, 'settings.json'); STATUS = os.path.join(LAB, 'status.json')
RUNS = os.path.join(LAB, 'runs.json'); SEED = os.path.join(EV, 'seed')
sys.path.insert(0, NET); from school import labcontrol
sys.path.insert(0, os.path.join(EV, 'lab')); import seeds_collect; T_SEEDS = [0.0]
MEM_LIMIT_KB, NEED_FREE_MB, DISK_MAX_GB = 12000000, 6000, 27.0   # (14 Dec, life 9B) 12 GB virtual and 27 GB of the 40 GB workspace (24.2 GB used at the 9B birth, 5 GB of it old live views): life 9's day-4 battery died at the 8 GB limit (tests9 beside a 3.4 GB self); the pod has 15 GB now
BASE = ['--profile', 'gemini', '--real', '--acuity', '--steps', '12', '--window', '10', '--burn', '2', '--blind', '0.3', '--talk', '--voice2',
        '--voice_seed', os.path.join(SEED, 'voice.pt'), '--think', '--think_seed', '40', '--save_every', '1', '--family', '--ladder']   # --family: the talking family (2026-12-12)
DEFAULTS = {'until_age': 80, 'lessons': 6, 'lesson_steps': True, 'press_cost': 0.5, 'echo': 4, 'practice': 1, 'linger': 0, 'test_every': 4, 'night_steps': 12, 'lr': 2e-3}
notes = []
SEEDS = 3   # (16 Dec, the user) every new life is born as SEEDS seeds (K-s1..K-sn): the same code, world and settings, another --seed each, lived day by day in turn
            # (one process at a time, the youngest seed first, so the three stay within a day of each other and every change reaches all three on the same day);
            # runs.json 'seeds': 1 asks for a single birth. A cohort's knobs (the panel's and the night's) live in runs.json under the cohort key ('knobs').
NIGHT = ('night_steps', 'press_cost', 'lr')                                       # set by Claude (in settings.json by hand), not by the panel


def note(*a):
    s = time.strftime('%H:%M:%S', time.gmtime()) + ' ' + ' '.join(str(x) for x in a); print(s, flush=True); notes.append(s); del notes[:-30]


def jread(p, d):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d


def jwrite(p, x):
    t = p + '.tmp'
    with open(t, 'w') as f: json.dump(x, f, indent=1)
    os.replace(t, p)


def runs():
    r = jread(RUNS, None)
    if r is None:                                                           # the run overnight.sh started tonight
        r = {'life4': {'name': 'life 4: baby home, lessons in steps + echo game', 'out': os.path.join(EV, 'curriculum', '1-life'), 'world': 'baby', 'by': 'overnight.sh', 'started': '2026-12-11'}}
        jwrite(RUNS, r)
    return r


def procs():
    """training runs alive now: [{pid, out, world}]"""
    out = []
    for line in subprocess.run(['ps', '-eo', 'pid=,stat=,args='], capture_output=True, text=True).stdout.splitlines():
        p = line.split(None, 2)
        if len(p) < 3 or 'Z' in p[1] or 'school/run_life.py' not in p[2] or p[2].startswith(('sh ', '/bin/sh')): continue
        a = p[2].split(); o = a[a.index('--out') + 1] if '--out' in a else '?'
        if not o.startswith('/'): o = os.path.join(NET, o)
        out.append({'pid': int(p[0]), 'out': os.path.realpath(o), 'world': a[a.index('--world') + 1] if '--world' in a else 'baby', 'args': a})
    return out


def rss(pid):
    try:
        for line in open(f'/proc/{pid}/status'):
            if line.startswith('VmRSS'): return int(line.split()[1]) // 1024
    except OSError: pass
    return None


def stage_of(p, days, now, until):
    st = jread(os.path.join(p['out'], 'stage.json'), {})                   # run_life writes day / night / test (newer runs)
    k = {'day': 'living day', 'night': 'asleep after day', 'test': 'taking its test after day'}.get(st.get('stage'))
    if k: return f"{k} {st.get('day')}"
    return 'starting: no day finished yet' if not days else ('living day ' + str(now + 1) if now < until else 'last day done, finishing')


def progress(p):
    """how far a living run is: its day now, the day it lives until, minutes a day, time left"""
    a = p['args']; j = jread(os.path.join(p['out'], 'log.json'), {}); days = j.get('days', [])
    def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
    started = time.time() - float(subprocess.run(['ps', '-o', 'etimes=', '-p', str(p['pid'])], capture_output=True, text=True).stdout.strip() or 0)
    until = int(arg('--until_age')) if arg('--until_age') and int(arg('--until_age')) > 0 else None
    now = days[-1]['day'] if days else 0
    # days lived in THIS process: those whose 'min' is counted from this start (min grows within one process)
    run_days, prev = [], None
    for d in reversed(days):
        if prev is not None and d.get('min', 0) >= prev: break
        run_days.insert(0, d); prev = d.get('min', 0)
    start_day = (run_days[0]['day'] - 1) if run_days else now
    if until is None: until = start_day + int(arg('--days', 30))
    per = (run_days[-1]['min'] / len(run_days)) if run_days and run_days[-1].get('min') else None
    left = round(per * max(0, until - now)) if per else None
    return {'pid': p['pid'], 'out': p['out'], 'rel': os.path.relpath(p['out'], EV) if p['out'].startswith(EV) else p['out'], 'world': p['world'],
            'day': now, 'from': start_day, 'until': until, 'minPerDay': round(per, 1) if per else None, 'minLeft': left, 'runMin': round((time.time() - started) / 60),
            'memMB': rss(p['pid']), 'stage': stage_of(p, days, now, until), 'tests': len(j.get('tests', [])),
            'toddlerOpen': bool((j.get('mastery') or {}).get('toddler', {}).get('open')) if isinstance((j.get('mastery') or {}).get('toddler'), dict) else False}


def free_mb():
    for line in open('/proc/meminfo'):
        if line.startswith('MemAvailable'): return int(line.split()[1]) // 1024
    return 0


def disk_used_gb():
    t, u, f = shutil.disk_usage('/app/workspace'); return round(u / 1e9, 1)


def run_info(key, r):
    lp = os.path.join(r['out'], 'log.json'); j = jread(lp, {})
    days = j.get('days', []); last = days[-1] if days else {}
    t = (j.get('tests') or [{}])[-1]
    return {'key': key, 'name': r['name'], 'out': os.path.relpath(r['out'], EV), 'world': r.get('world', 'baby'), 'by': r.get('by', 'lab'), 'started': r.get('started'),
            'age': last.get('day', 0), 'self': os.path.exists(os.path.join(r['out'], 'self.pt')), 'knobs': j.get('lab'),
            'lastDay': {k: last.get(k) for k in ('day', 'moments', 'lessons', 'lessonStep', 'echo', 'talk', 'min')}, 'lastTest': {k: t.get(k) for k in ('day', 'namesLit', 'namesDark', 'roomLit', 'roomDark', 'lightOnNet', 'lightOnThink')},
            'mastery': j.get('mastery'), 'perDay': [day_row(x) for x in days], 'tests': [{k: x.get(k) for k in TEST_KEYS} for x in j.get('tests', [])]}


TEST_KEYS = ('day', 'namesLit', 'namesDark', 'roomLit', 'roomDark', 'roomBlind', 'roomEyesClosed', 'depth', 'lightOnNet', 'lightOnThink', 'pressRate', 'nDark')


def day_row(x):
    t, l, e, n = x.get('talk') or {}, x.get('lessons') or {}, x.get('echo') or {}, x.get('night') if isinstance(x.get('night'), dict) else {}
    return {'day': x.get('day'), 'moments': x.get('moments'), 'min': x.get('min'), 'lessons': [l.get('wins'), l.get('tries')] if l else None, 'step': x.get('lessonStep'),
            'echo': [e.get('praised'), e.get('tries'), e.get('games')] if e else None, 'best': e.get('best') if e else None, 'said': t.get('said'), 'understood': t.get('understood'),
            'words': t.get('words'), 'night': [n.get('kept'), n.get('before'), n.get('after')] if n else None, 'mem': (x.get('mem') or {}).get('peak'), 'lab': x.get('lab')}


def can_start():
    if procs(): return False, 'a run is still living (one at a time): stop it first, it ends after its day'
    f = free_mb()
    if f < NEED_FREE_MB: return False, f'only {f} MB memory free (need {NEED_FREE_MB})'
    d = disk_used_gb()
    if d > DISK_MAX_GB: return False, f'workspace uses {d} GB (keep under {DISK_MAX_GB})'
    if os.path.isdir('/app/local') and shutil.disk_usage('/app/local').free < 20e9: return False, 'local disk has less than 20 GB free'
    return True, 'ready'


def settings_for(key, knobs, stop=False):
    r = runs()[key]; s = dict(DEFAULTS); s.update(labcontrol.clean(knobs or {})); s.pop('stop', None)
    s['lr'] = r.get('lr', DEFAULTS['lr']); s['target'] = r['out']; s['run'] = key; s['stop'] = bool(stop); s['set'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
    jwrite(SETTINGS, s); return s


def launch(key, fresh, knobs, until_toddler):
    r = runs()[key]; k = dict(DEFAULTS); k.update(labcontrol.clean(knobs or {}))
    if r.get('night_steps') and fresh: k['night_steps'] = int(r['night_steps'])   # (life 8) a run's own night length (runs.json), at its birth; later nights: settings.json (Claude's)
    cmd = ['python3', '-u', 'school/run_life.py'] + BASE + ['--world', r.get('world', 'baby'), '--until_age', str(k['until_age']), '--test_every', str(k['test_every']),
           '--lessons', str(k['lessons']), '--press_cost', str(k['press_cost']), '--echo', str(k['echo']), '--practice', str(k['practice']), '--out', r['out'], '--control', SETTINGS]
    cmd[cmd.index('--steps') + 1] = str(k['night_steps'])
    cmd += ['--lr', str(r.get('lr', DEFAULTS['lr']))]                            # (2026-12-12) the night's learning rate, per run (viewer/lab/runs.json): a big self wants 6e-4
    cmd += ['--t7_trials', str(int(r.get('t7_trials', 6)))]
    if r.get('seed'): cmd += ['--seed', str(int(r['seed']))]                  # (16 Dec) a cohort member's own dice, every day (run_life seeds the home with seed + age)                     # (14 Dec, the user) the battery's size per run (runs.json): 6 = the 8B size; life 9B goes on at 3 (its day-4 battery ran for hours)
    if k['lesson_steps']: cmd.append('--lesson_steps')
    if r.get('sound_only'): cmd.append('--sound_only')
    if r.get('blind_days'): cmd += ['--blind_days', str(int(r['blind_days']))]   # (life 8) blind first days
    if r.get('photos'): cmd += ['--photos', str(r['photos'])]                          # (life 8) how real photos dress the rooms: metre / wall / pano
    if r.get('alone'): cmd += ['--alone', str(int(r['alone'])), '--alone_grow', str(int(r.get('alone_grow', 10))), '--alone_day', str(int(r.get('alone_day', 7)))]   # (7C) alone stretches                    # (2026-12-13) runs.json 'sound_only': true -> the family words as sound only
    if until_toddler: cmd.append('--until_toddler')
    grown = bool(fresh and r.get('init_self') and not os.path.exists(os.path.join(r['out'], 'self.pt')))   # (life 10 R4) a birth from a grown self (birth10.sh grown): that self, not the seeds, and no --big
    cmd += (['--init_self', r['init_self']] if grown else ['--init_eye', os.path.join(SEED, 'eye.pt'), '--init_ear', os.path.join(SEED, 'ear.pt')]) if fresh else ['--init_self', r.get('init_self') if (r.get('init_self') and not os.path.exists(os.path.join(r['out'], 'self.pt'))) else os.path.join(r['out'], 'self.pt')]   # (7B) a continuation starts from a kept self, then from its own
    os.makedirs(r['out'], exist_ok=True); settings_for(key, k)
    log = os.path.join(r['out'], 'run.log')
    sh = f'ulimit -v {MEM_LIMIT_KB}; exec ' + ' '.join(shlex.quote(c) for c in cmd) + f' >> {shlex.quote(log)} 2>&1'
    th = str(int(r.get('threads', 1)))                                     # (14 Dec, the user: use the pod's 3 cores) torch threads for the life (run_life reads THREADS)
    env = dict(os.environ, PYTHONPATH=os.path.join(EV, 'pylib'), OMP_NUM_THREADS=th, THREADS=th, PYTHONUNBUFFERED='1')
    if r.get('box'): env['DIARY_BOX'] = r['box']                           # (2026-12-12) its diary's shelf on the box (diskdiary.to_disk)
    if r.get('big') and fresh and not grown: cmd.append('--big'); sh = f'ulimit -v {MEM_LIMIT_KB}; exec ' + ' '.join(shlex.quote(c) for c in cmd) + f' >> {shlex.quote(log)} 2>&1'
    code = r.get('code', NET)                                              # (2026-12-12) a run may live on its own code copy (life 6A: living-net6)
    p = subprocess.Popen(['sh', '-c', sh], cwd=code, env=env, start_new_session=True)
    r['pid'] = p.pid; r['cmd'] = ' '.join(cmd); rr = runs(); rr[key] = r; jwrite(RUNS, rr)
    note('started', key, 'grown' if grown else 'fresh' if fresh else 'continue', 'pid', p.pid, k)
    if fresh or (r.get('cohort') and not watcher_alive(r['out'])):           # its days as 3D episodes in the viewer, like life 4 (a cohort member: the watcher is restarted when it has gone)
        sp = subprocess.Popen(['sh', '-c', f'exec python3 -u school/snapshots.py {shlex.quote(r["out"])} {key} >> {shlex.quote(os.path.join(EV, "snapshots.out"))} 2>&1'], cwd=code, env=env, start_new_session=True)
        note('snapshot watcher for', key, 'pid', sp.pid)


def watcher_alive(out):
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


def handle(q):
    act = q.get('action'); knobs = q.get('settings') or {}; rr = runs()
    knobs = {k: v for k, v in knobs.items() if k not in NIGHT}               # the night is Claude's: never taken from the panel
    cur = jread(SETTINGS, {})
    living = procs()
    key = q.get('run') or next((k for k, r in rr.items() if any(p['out'] == os.path.realpath(r['out']) for p in living)), None) or (list(rr)[-1] if rr else None)
    knobs.update({k: (cur[k] if cur.get('run') == key and k in cur else DEFAULTS[k]) for k in NIGHT})
    ck = cohort_of(key, rr) if key else None                                 # (16 Dec) a cohort: apply / stop / continue act on the whole cohort
    if ck and act == 'apply':
        kn = dict(rr[ck].get('knobs') or {}); kn.update({a: b for a, b in labcontrol.clean(knobs).items() if a not in NIGHT}); rr[ck]['knobs'] = kn; jwrite(RUNS, rr)
        return note('settings for cohort', ck, '(taken at each seed\'s next day):', {a: kn[a] for a in labcontrol.KNOBS if a in kn})
    if ck and act == 'stop':
        rr[ck]['active'] = False; jwrite(RUNS, rr); return note('cohort', ck, 'pauses: the living seed ends its day with its self saved, no next day is started; continue resumes the turns')
    if ck and act in ('continue', 'start'):
        rr[ck]['active'] = True; rr[ck]['tries'] = {}; jwrite(RUNS, rr); return note('cohort', ck, 'continues: the turns resume (the youngest seed first)')
    if act == 'apply':
        if key not in rr: return note('apply: no such run', key)
        s = settings_for(key, knobs); note('settings for', key, '(taken at its next day):', {k: s[k] for k in labcontrol.KNOBS if k in s})
    elif act == 'stop':
        if key not in rr: return note('stop: no such run', key)
        cur = jread(SETTINGS, {}); base = cur if cur.get('run') == key else {}
        settings_for(key, labcontrol.clean(base), stop=True); note('stop asked for', key, ': it ends after this day, with its self saved')
    elif act == 'start':                                                    # (life 8) a run prepared in runs.json (code, world, settings) starts fresh from day 1
        ok, why = can_start()
        if not ok: return note(act, 'refused:', why)
        if key not in rr: return note('start: no such run', key)
        if os.path.exists(os.path.join(rr[key]['out'], 'self.pt')): return note('start: a self exists already for', key, '- use continue')
        rr[key]['started'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()); jwrite(RUNS, rr)
        n = int(rr[key].get('seeds', SEEDS))
        if n > 1: return make_cohort(key, rr, n, knobs)                          # (16 Dec, the user) born as n seeds; cohort_tick starts the first day
        launch(key, True, knobs, bool(q.get('until_toddler')))
    elif act in ('new', 'continue'):
        ok, why = can_start()
        if not ok: return note(act, 'refused:', why)
        if act == 'new':
            name = re.sub(r'[^A-Za-z0-9 ,.+:-]', '', str(q.get('name') or 'lab life'))[:60] or 'lab life'
            n = 1 + max([int(m.group(1)) for k in rr for m in [re.match(r'lab(\d+)$', k)] if m] or [0]); key = f'lab{n}'
            out = os.path.join(EV, 'curriculum', key)
            if os.path.exists(out): return note('new: folder exists already', out)
            rr[key] = {'name': f'{key}: {name}', 'out': out, 'world': 'baby', 'by': 'lab', 'started': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}; jwrite(RUNS, rr)
            if SEEDS > 1: return make_cohort(key, rr, SEEDS, knobs)
            launch(key, True, knobs, bool(q.get('until_toddler')))
        else:
            if key not in rr or not os.path.exists(os.path.join(rr[key]['out'], 'self.pt')): return note('continue: no saved self for', key)
            launch(key, False, knobs, bool(q.get('until_toddler')))
    elif act == 'play':                                                     # B: you are the person, a copy of its self lives in real time (school/play.py)
        if play_pid(): return note('play: a play session is on already')
        f = free_mb()
        if f < 3000: return note(f'play refused: only {f} MB memory free')
        r = rr.get(key)
        if not r or not os.path.exists(os.path.join(r['out'], 'self.pt')): return note('play: no saved self for', key)
        env = dict(os.environ, PYTHONPATH=os.path.join(EV, 'pylib'), OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1'); name = r['name'].split(':')[0]
        cmd = ['python3', '-u', 'school/play.py', '--self', os.path.join(r['out'], 'self.pt'), '--world', r.get('world', 'baby'), '--name', name]
        p = subprocess.Popen(['sh', '-c', 'ulimit -v 4000000; exec ' + ' '.join(shlex.quote(c) for c in cmd) + ' >> ' + shlex.quote(os.path.join(EV, 'lab', 'play.log')) + ' 2>&1'], cwd=NET, env=env, start_new_session=True)
        note('play started with a copy of', name, '(pid', p.pid, ')')
    elif act == 'playstop':
        os.makedirs(os.path.join(LAB, 'play', 'in'), exist_ok=True); jwrite(os.path.join(LAB, 'play', 'in', f'{int(time.time() * 1000)}-quit.json'), {'cmd': 'quit'}); note('play: end asked')
    else:
        note('unknown request', act)


def play_pid():
    for line in subprocess.run(['ps', '-eo', 'pid=,stat=,args='], capture_output=True, text=True).stdout.splitlines():
        p = line.split(None, 2)
        if len(p) == 3 and 'Z' not in p[1] and 'school/play.py' in p[2] and not p[2].startswith(('sh ', '/bin/sh')): return int(p[0])
    return None


def status():
    rr = runs(); living = procs(); ok, why = can_start()
    lv = []
    for p in living:
        try: lv.append(progress(p))
        except Exception as e: lv.append({'pid': p['pid'], 'out': p['out'], 'rel': p['out'], 'error': repr(e)})
    info = [run_info(k, r) for k, r in rr.items()]
    for p in living:                                                        # e.g. tonight's trial: shown, not steered
        if not any(os.path.realpath(r['out']) == p['out'] for r in rr.values()):
            x = run_info('seen', {'name': 'not from the lab: ' + (os.path.relpath(p['out'], '/app/workspace')), 'out': p['out'], 'world': p['world'], 'by': 'another script'}); x['out'] = p['out']; info.append(x)
    cohorts = {k: {'members': [{'key': m, 'age': age_of(rr[m])} for m in r['members'] if m in rr], 'active': bool(r.get('active')), 'until': (r.get('knobs') or {}).get('until_age', DEFAULTS['until_age']), 'last': r.get('last')} for k, r in rr.items() if r.get('members')}
    doc = {'updated': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'living': lv, 'runs': info, 'cohorts': cohorts,
                    'settings': jread(SETTINGS, {}), 'defaults': DEFAULTS, 'knobs': {k: v[3] for k, v in labcontrol.KNOBS.items()}, 'ranges': {k: [v[1], v[2]] for k, v in labcontrol.KNOBS.items()},
                    'freeMB': free_mb(), 'diskGB': disk_used_gb(), 'play': dict(jread(os.path.join(EV, 'viewer', 'data', 'play', 'state.json'), {}), alive=bool(play_pid())), 'canStart': ok, 'why': why, 'notes': notes[-15:]}
    same = {k: v for k, v in doc.items() if k not in ('updated', 'freeMB')}; key = json.dumps(same, sort_keys=True, default=str)
    if key != LAST_STATUS[0] or time.time() - LAST_STATUS[1] > 60:   # the workspace is a network volume: write rarely (2026-12-12)
        LAST_STATUS[0], LAST_STATUS[1] = key, time.time(); jwrite(STATUS, doc)


LAST_STATUS = ['', 0.0]


C1_EVERY = 10                                                               # the user (2026-12-11): repeat C1 on life 4 every 10 days


def c1_due():
    """every 10 days of life 4: a frozen copy looks at the real recordings (school/real_probe.py); never more than one at a time"""
    r = runs().get('life5');                                                 # (2026-12-12) C1 now follows life 5
    if not r: return
    age = (jread(os.path.join(r['out'], 'log.json'), {}).get('days') or [{}])[-1].get('day', 0)
    if not age or age % C1_EVERY: return
    H = jread(os.path.join(EV, 'real', 'c1-history.json'), [])
    if any(h.get('age_days') == age for h in H): return
    if any('school/real_probe.py' in l for l in subprocess.run(['ps', '-eo', 'args='], capture_output=True, text=True).stdout.splitlines()): return
    if free_mb() < 3000: return note('C1 waits: memory')
    if os.path.getmtime(os.path.join(r['out'], 'self.pt')) < os.path.getmtime(os.path.join(r['out'], 'log.json')) - 600: return   # its self of that day is saved
    key = f'real-c1-day{age}'; env = dict(os.environ, PYTHONPATH=os.path.join(EV, 'pylib'), OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1')
    cmd = ['python3', '-u', 'school/real_probe.py', '--self', os.path.join(r['out'], 'self.pt'), '--out', os.path.join(EV, 'real', key), '--key', key, '--label', f'C1 at day {age}: real photos through a frozen copy of life 5 (no learning)']
    subprocess.Popen(['sh', '-c', 'ulimit -v 4000000; exec ' + ' '.join(shlex.quote(c) for c in cmd) + ' >> ' + shlex.quote(os.path.join(EV, 'real', 'c1-runs.log')) + ' 2>&1'], cwd=NET, env=env, start_new_session=True)
    note('C1 started for life 5 at day', age, '(frozen copy, real photos)')


LL_SOUND = '/app/workspace/living-lab/data/sound'                         # living-lab keeps raw sound pieces ONE night, then deletes them
OUR_SOUND = os.path.join(EV, 'real', 'sound')                               # our copy (not under viewer/: private, never served)
T_SOUND = [0]


def collect_sound(every=600):
    """the user (2026-12-11): keep tomorrow's living-lab sound. Every 10 min: copy new complete pieces (<id>.pcm + <id>.json,
    16 kHz 16-bit mono) from living-lab/data/sound/<date>/ to real/sound/<date>/. Only reads living-lab; never writes there."""
    if time.time() - T_SOUND[0] < every: return
    T_SOUND[0] = time.time()
    if not os.path.isdir(LL_SOUND): return
    if disk_used_gb() > 24: return note('sound collector waits: workspace over 24 GB')
    new = 0
    for d in sorted(os.listdir(LL_SOUND)):
        src = os.path.join(LL_SOUND, d)
        if not (re.match(r'^\d{4}-\d{2}-\d{2}$', d) and os.path.isdir(src)): continue
        dst = os.path.join(OUR_SOUND, d); os.makedirs(dst, exist_ok=True)
        for f in os.listdir(src):
            if not f.endswith('.json') or f.endswith('.tmp'): continue
            i = f[:-5]; pf = os.path.join(src, i + '.pcm')
            if not os.path.exists(pf): continue
            try:
                if os.path.exists(os.path.join(dst, i + '.pcm')) and os.path.getsize(os.path.join(dst, i + '.pcm')) == os.path.getsize(pf): continue
                shutil.copyfile(pf, os.path.join(dst, i + '.pcm.tmp')); os.replace(os.path.join(dst, i + '.pcm.tmp'), os.path.join(dst, i + '.pcm'))
                shutil.copyfile(os.path.join(src, f), os.path.join(dst, f)); new += 1
            except Exception: pass
    idx = {}
    for d in [x for x in sorted(os.listdir(OUR_SOUND)) if os.path.isdir(os.path.join(OUR_SOUND, x))] if os.path.isdir(OUR_SOUND) else []:
        pcs = [x for x in os.listdir(os.path.join(OUR_SOUND, d)) if x.endswith('.pcm')]
        idx[d] = {'pieces': len(pcs), 'seconds': round(sum(os.path.getsize(os.path.join(OUR_SOUND, d, x)) for x in pcs) / 32000, 1)}
    try: json.dump({'updated': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'days': idx}, open(os.path.join(OUR_SOUND, 'index.json'), 'w'))
    except Exception: pass
    if new: note('sound collector: copied', new, 'new living-lab sound pieces')


if __name__ == '__main__':
    os.makedirs(INBOX, exist_ok=True); runs(); note('lab controller up, pid', os.getpid())
    done = os.path.join(LAB, 'done'); os.makedirs(done, exist_ok=True)
    while True:
        for f in sorted(glob.glob(os.path.join(INBOX, '*.json'))):
            q = jread(f, None)
            try: os.replace(f, os.path.join(done, os.path.basename(f)))
            except OSError: pass
            if isinstance(q, dict):
                try: handle(q)
                except Exception as e: note('request failed:', repr(e))
        try: collect_sound()
        except Exception as e: print('sound collector failed', repr(e), flush=True)
        try: c1_due()
        except Exception as e: print('c1 failed', repr(e), flush=True)
        try: cohort_tick()
        except Exception as e: print('cohort failed', repr(e), flush=True)
        try:
            if time.time() - T_SEEDS[0] > 120: T_SEEDS[0] = time.time(); seeds_collect.write_if_changed()   # (16 Dec) the seeds side by side for viewer/seeds/
        except Exception as e: print('seeds collect failed', repr(e), flush=True)
        try: status()
        except Exception as e: print('status failed', repr(e), flush=True)
        time.sleep(5)
