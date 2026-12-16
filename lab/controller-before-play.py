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
MEM_LIMIT_KB, NEED_FREE_MB, DISK_MAX_GB = 8000000, 6000, 24.0
BASE = ['--profile', 'gemini', '--real', '--acuity', '--steps', '12', '--window', '10', '--burn', '2', '--blind', '0.3', '--talk', '--voice2',
        '--voice_seed', os.path.join(SEED, 'voice.pt'), '--think', '--think_seed', '40', '--save_every', '1']
DEFAULTS = {'until_age': 80, 'lessons': 6, 'lesson_steps': True, 'press_cost': 0.5, 'echo': 4, 'practice': 1, 'linger': 0, 'test_every': 4, 'night_steps': 12}
notes = []
NIGHT = ('night_steps', 'press_cost')                                       # set by Claude (in settings.json by hand), not by the panel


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
            'memMB': rss(p['pid']), 'stage': ('starting: no day finished yet' if not days else 'living day ' + str(now + 1) if now < until else 'last day done, finishing'), 'tests': len(j.get('tests', [])),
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
    return True, 'ready'


def settings_for(key, knobs, stop=False):
    r = runs()[key]; s = dict(DEFAULTS); s.update(labcontrol.clean(knobs or {})); s.pop('stop', None)
    s['target'] = r['out']; s['run'] = key; s['stop'] = bool(stop); s['set'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
    jwrite(SETTINGS, s); return s


def launch(key, fresh, knobs, until_toddler):
    r = runs()[key]; k = dict(DEFAULTS); k.update(labcontrol.clean(knobs or {}))
    cmd = ['python3', '-u', 'school/run_life.py'] + BASE + ['--world', r.get('world', 'baby'), '--until_age', str(k['until_age']), '--test_every', str(k['test_every']),
           '--lessons', str(k['lessons']), '--press_cost', str(k['press_cost']), '--echo', str(k['echo']), '--practice', str(k['practice']), '--out', r['out'], '--control', SETTINGS]
    cmd[cmd.index('--steps') + 1] = str(k['night_steps'])
    if k['lesson_steps']: cmd.append('--lesson_steps')
    if until_toddler: cmd.append('--until_toddler')
    cmd += ['--init_eye', os.path.join(SEED, 'eye.pt'), '--init_ear', os.path.join(SEED, 'ear.pt')] if fresh else ['--init_self', os.path.join(r['out'], 'self.pt')]
    os.makedirs(r['out'], exist_ok=True); settings_for(key, k)
    log = os.path.join(r['out'], 'run.log')
    sh = f'ulimit -v {MEM_LIMIT_KB}; exec ' + ' '.join(shlex.quote(c) for c in cmd) + f' >> {shlex.quote(log)} 2>&1'
    env = dict(os.environ, PYTHONPATH=os.path.join(EV, 'pylib'), OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1')
    p = subprocess.Popen(['sh', '-c', sh], cwd=NET, env=env, start_new_session=True)
    r['pid'] = p.pid; r['cmd'] = ' '.join(cmd); rr = runs(); rr[key] = r; jwrite(RUNS, rr)
    note('started', key, 'fresh' if fresh else 'continue', 'pid', p.pid, k)
    if fresh:                                                               # its days as 3D episodes in the viewer, like life 4
        sp = subprocess.Popen(['sh', '-c', f'exec python3 -u school/snapshots.py {shlex.quote(r["out"])} {key} >> {shlex.quote(os.path.join(EV, "snapshots.out"))} 2>&1'], cwd=NET, env=env, start_new_session=True)
        note('snapshot watcher for', key, 'pid', sp.pid)


def handle(q):
    act = q.get('action'); knobs = q.get('settings') or {}; rr = runs()
    knobs = {k: v for k, v in knobs.items() if k not in NIGHT}               # the night is Claude's: never taken from the panel
    cur = jread(SETTINGS, {})
    living = procs()
    key = q.get('run') or next((k for k, r in rr.items() if any(p['out'] == os.path.realpath(r['out']) for p in living)), None) or (list(rr)[-1] if rr else None)
    knobs.update({k: (cur[k] if cur.get('run') == key and k in cur else DEFAULTS[k]) for k in NIGHT})
    if act == 'apply':
        if key not in rr: return note('apply: no such run', key)
        s = settings_for(key, knobs); note('settings for', key, '(taken at its next day):', {k: s[k] for k in labcontrol.KNOBS if k in s})
    elif act == 'stop':
        if key not in rr: return note('stop: no such run', key)
        cur = jread(SETTINGS, {}); base = cur if cur.get('run') == key else {}
        settings_for(key, labcontrol.clean(base), stop=True); note('stop asked for', key, ': it ends after this day, with its self saved')
    elif act in ('new', 'continue'):
        ok, why = can_start()
        if not ok: return note(act, 'refused:', why)
        if act == 'new':
            name = re.sub(r'[^A-Za-z0-9 ,.+:-]', '', str(q.get('name') or 'lab life'))[:60] or 'lab life'
            n = 1 + max([int(m.group(1)) for k in rr for m in [re.match(r'lab(\d+)$', k)] if m] or [0]); key = f'lab{n}'
            out = os.path.join(EV, 'curriculum', key)
            if os.path.exists(out): return note('new: folder exists already', out)
            rr[key] = {'name': f'{key}: {name}', 'out': out, 'world': 'baby', 'by': 'lab', 'started': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}; jwrite(RUNS, rr)
            launch(key, True, knobs, bool(q.get('until_toddler')))
        else:
            if key not in rr or not os.path.exists(os.path.join(rr[key]['out'], 'self.pt')): return note('continue: no saved self for', key)
            launch(key, False, knobs, bool(q.get('until_toddler')))
    else:
        note('unknown request', act)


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
    jwrite(STATUS, {'updated': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'living': lv, 'runs': info,
                    'settings': jread(SETTINGS, {}), 'defaults': DEFAULTS, 'knobs': {k: v[3] for k, v in labcontrol.KNOBS.items()}, 'ranges': {k: [v[1], v[2]] for k, v in labcontrol.KNOBS.items()},
                    'freeMB': free_mb(), 'diskGB': disk_used_gb(), 'canStart': ok, 'why': why, 'notes': notes[-15:]})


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
        try: status()
        except Exception as e: print('status failed', repr(e), flush=True)
        time.sleep(5)
