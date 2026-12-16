# hl_worker: 'sound' and 'release' requests (the owner, 16 Dec: a day whose wav files live only on the box is fetched
# from there for the video and removed again afterwards, so the sound stays on the box, not on the server).
p = '/app/workspace/living-net-eval/lab/hl_worker.py'; s = open(p).read()
def rep(old, new):
    global s; assert s.count(old) == 1, old[:80]; s = s.replace(old, new)

rep("""STATUS = os.path.join(EV, 'viewer', 'data', 'hl', 'status.json')""",
"""STATUS = os.path.join(EV, 'viewer', 'data', 'hl', 'status.json')
SOUND = os.path.join(EV, 'viewer', 'data', 'hl', 'sound.json')          # the status of a sound fetch from the box
FETCHED = os.path.join(EV, 'viewer', 'lab', 'hl', 'fetched.json')       # wav files brought from the box: path -> time; removed on release or after KEEP seconds
LIVE = os.path.join(EV, 'viewer', 'data', 'live'); STAGE = '/app/local/checks/soundfetch'
KEEP = 2 * 3600; SUFFIX = ('ears', 'house', 'voice', 'mind', 'thought')""")

rep("""def one(run, day, force):""",
"""def sstatus(**kw):
    os.makedirs(os.path.dirname(SOUND), exist_ok=True); kw['at'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    tmp = SOUND + '.tmp'; json.dump(kw, open(tmp, 'w')); os.replace(tmp, SOUND)


def fetched_load():
    try: return json.load(open(FETCHED))
    except Exception: return {}


def fetched_save(d):
    tmp = FETCHED + '.tmp'; json.dump(d, open(tmp, 'w')); os.replace(tmp, FETCHED)


def release(paths):
    \"\"\"removes wav files this worker brought from the box (never any other file)\"\"\"
    d = fetched_load(); gone = []
    for p in paths:
        if p in d:
            try: os.remove(p)
            except FileNotFoundError: pass
            except Exception as e: print('release', p, e, flush=True); continue
            del d[p]; gone.append(p)
    fetched_save(d); return gone


def sweep():
    d = fetched_load(); old = [p for p, t in d.items() if time.time() - t > KEEP]
    if old: g = release(old); print('swept %d fetched wav(s) older than %d h' % (len(g), KEEP // 3600), flush=True)


def sound(run, days):
    \"\"\"brings the wav files of these days of a finished life from the box (live/<run>.tar) into viewer/data/live/<run>/\"\"\"
    want = [(d, sfx) for d in days for sfx in SUFFIX if not os.path.exists(os.path.join(LIVE, run, 'day-%03d-%s.wav' % (d, sfx)))]
    if not want: return True, 'already here', []
    stage = os.path.join(STAGE, run); os.makedirs(stage, exist_ok=True)
    for f in glob.glob(os.path.join(stage, '*')): os.remove(f)
    pats = sorted({'./day-%03d-*.wav' % d for d, _ in want})
    sstatus(busy=True, run=run, days=days, note='fetching the sound of %s (day%s %s) from the box' % (run, 's' if len(days) > 1 else '', ', '.join(map(str, days))))
    try:
        r = subprocess.run(['sh', 'box/box.sh', 'fetch', 'live/' + run, stage] + pats, cwd=EV, capture_output=True, text=True, timeout=1800)
    except subprocess.TimeoutExpired:
        return False, 'the box took more than 30 minutes', []
    got = sorted(glob.glob(os.path.join(stage, 'day-*.wav')))
    if r.returncode != 0 and not got:
        tail = (r.stderr or r.stdout or '').strip().splitlines()[-1:]; return False, 'nothing on the box for these days: ' + (tail[0][:120] if tail else 'tar failed'), []
    d = fetched_load(); moved = []; os.makedirs(os.path.join(LIVE, run), exist_ok=True)
    for f in got:
        dst = os.path.join(LIVE, run, os.path.basename(f))
        if os.path.exists(dst): os.remove(f); continue
        shutil.move(f, dst); d[dst] = time.time(); moved.append(dst)          # /app/local -> /app/workspace: another device
    fetched_save(d)
    left = [(dd, sfx) for dd, sfx in want if not os.path.exists(os.path.join(LIVE, run, 'day-%03d-%s.wav' % (dd, sfx)))]
    return (not left), ('' if not left else 'not on the box: ' + ', '.join('day %d %s' % x for x in left[:6])), moved


def one(run, day, force):""")

rep("""        run = str(q.get('run') or '')[:60]; days = [int(d) for d in (q.get('days') or []) if str(d).isdigit()][:400]; force = bool(q.get('force'))
        ok = True; err = ''; done = 0
        if not run or not days or '/' in run or '..' in run:
            ok, err = False, 'bad request'""",
"""        run = str(q.get('run') or '')[:60]; days = [int(d) for d in (q.get('days') or []) if str(d).isdigit()][:400]; force = bool(q.get('force')); kind = str(q.get('kind') or 'highlights')
        ok = True; err = ''; done = 0
        if not run or not days or '/' in run or '..' in run:
            ok, err = False, 'bad request'
        if ok and kind in ('sound', 'release'):                     # (16 Dec) the sound of a finished life, from the box and back off the server
            t = time.time()
            if kind == 'sound': ok, err, moved = sound(run, days); print('sound %s days %s %s %.0fs %d file(s) %s' % (run, days, 'ok' if ok else 'FAILED', time.time() - t, len(moved), err), flush=True)
            else: moved = release([os.path.join(LIVE, run, 'day-%03d-%s.wav' % (d, sfx)) for d in days for sfx in SUFFIX]); print('release %s days %s: %d file(s) removed' % (run, days, len(moved)), flush=True)
            q['result'] = {'ok': ok, 'files': len(moved), 'error': err, 'at': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}
            try: json.dump(q, open(os.path.join(DONE, os.path.basename(f)), 'w')); os.remove(f)
            except Exception: pass
            sstatus(busy=False, pid=os.getpid(), last={'kind': kind, 'run': run, 'days': days, 'ok': ok, 'files': len(moved), 'error': err}, note='done' if ok else err)
            continue""")

rep("""        reqs = sorted(glob.glob(os.path.join(IN, '*.json')))
        if not reqs: time.sleep(3); continue""",
"""        reqs = sorted(glob.glob(os.path.join(IN, '*.json')))
        if not reqs:
            if int(time.time()) % 300 < 3: sweep()
            time.sleep(3); continue""")

rep("""    status(busy=False, pid=os.getpid(), note='waiting for a request from the video panel')""",
"""    status(busy=False, pid=os.getpid(), note='waiting for a request from the video panel'); sstatus(busy=False, pid=os.getpid(), note='no sound fetch yet'); sweep()""")

open(p, 'w').write(s); print('worker patched')
