#!/usr/bin/env python3
"""hl_worker: makes the highlights (explainer cards + narration) of a day on the owner's word.

The viewer's video panel posts {run, days, force} to /api/highlights (lab password needed); viewer/server.js drops it into
viewer/lab/hl/in/. This worker (one process on the pod, started by hand) takes the requests one at a time, runs
lab/highlights.py for each day (one DeepSeek call through Featherless + piper voice, ~20 s a day), and writes a small
status file the panel polls: viewer/data/hl/status.json. Nothing runs by itself: every day made here was asked for by a
person pressing the button. Requests go to viewer/lab/hl/done/ afterwards.

  cd living-net-eval && PYTHONPATH=pylib OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1 nohup nice -n 10 python3 lab/hl_worker.py > /app/local/checks/hl_worker.log 2>&1 &
"""
import os, sys, json, time, glob, subprocess, shutil

EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(EV, 'viewer', 'lab', 'hl', 'in'); DONE = os.path.join(EV, 'viewer', 'lab', 'hl', 'done')
STATUS = os.path.join(EV, 'viewer', 'data', 'hl', 'status.json')
SOUND = os.path.join(EV, 'viewer', 'data', 'hl', 'sound.json')          # the status of a sound fetch from the box
FETCHED = os.path.join(EV, 'viewer', 'lab', 'hl', 'fetched.json')       # wav files brought from the box: path -> time; removed on release or after KEEP seconds
LIVE = os.path.join(EV, 'viewer', 'data', 'live'); STAGE = '/app/local/checks/soundfetch'
KEEP = 2 * 3600; SUFFIX = ('ears', 'house', 'voice', 'mind', 'thought')
MEM_MAX = 13.0e9                      # the pod's ceiling is 15 GB: a life is running beside us, so we wait when the pod is this full


def mem():
    try: return int(open('/sys/fs/cgroup/memory.current').read())
    except Exception: return 0


def status(**kw):
    os.makedirs(os.path.dirname(STATUS), exist_ok=True); kw['at'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    tmp = STATUS + '.tmp'; json.dump(kw, open(tmp, 'w')); os.replace(tmp, STATUS)


def sstatus(**kw):
    os.makedirs(os.path.dirname(SOUND), exist_ok=True); kw['at'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    tmp = SOUND + '.tmp'; json.dump(kw, open(tmp, 'w')); os.replace(tmp, SOUND)


def fetched_load():
    try: return json.load(open(FETCHED))
    except Exception: return {}


def fetched_save(d):
    tmp = FETCHED + '.tmp'; json.dump(d, open(tmp, 'w')); os.replace(tmp, FETCHED)


def release(paths):
    """removes wav files this worker brought from the box (never any other file)"""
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
    """brings the wav files of these days of a finished life from the box (live/<run>.tar) into viewer/data/live/<run>/"""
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


def one(run, day, force):
    cmd = [sys.executable, os.path.join(EV, 'lab', 'highlights.py'), run, str(day)] + (['--force'] if force else [])
    env = dict(os.environ, PYTHONPATH=os.path.join(EV, 'pylib'), OMP_NUM_THREADS='1', PYTHONUNBUFFERED='1')
    try:
        r = subprocess.run(cmd, cwd=EV, env=env, capture_output=True, text=True, timeout=900)
        tail = (r.stderr or r.stdout or '').strip().splitlines()[-1:] ; tail = tail[0][:160] if tail else ''
        return r.returncode == 0, tail
    except subprocess.TimeoutExpired:
        return False, 'took more than 15 minutes'


def main():
    os.makedirs(IN, exist_ok=True); os.makedirs(DONE, exist_ok=True)
    status(busy=False, pid=os.getpid(), note='waiting for a request from the video panel'); sstatus(busy=False, pid=os.getpid(), note='no sound fetch yet'); sweep()
    print('hl_worker up, pid', os.getpid(), flush=True)
    while True:
        reqs = sorted(glob.glob(os.path.join(IN, '*.json')))
        if not reqs:
            if int(time.time()) % 300 < 3: sweep()
            time.sleep(3); continue
        f = reqs[0]
        try: q = json.load(open(f))
        except Exception: q = {}
        run = str(q.get('run') or '')[:60]; days = [int(d) for d in (q.get('days') or []) if str(d).isdigit()][:400]; force = bool(q.get('force')); kind = str(q.get('kind') or 'highlights')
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
            continue
        for d in days:
            if not ok: break
            while mem() > MEM_MAX:
                status(busy=True, run=run, day=d, done=done, of=len(days), queue=len(reqs) - 1, note='the pod is full (a life is running): waiting'); time.sleep(20)
            status(busy=True, run=run, day=d, done=done, of=len(days), queue=len(reqs) - 1, note='making day %d of %s' % (d, run))
            t = time.time(); good, tail = one(run, d, force); print('%s day %d %s %.0fs %s' % (run, d, 'ok' if good else 'FAILED', time.time() - t, tail), flush=True)
            if good: done += 1
            else: ok, err = False, 'day %d: %s' % (d, tail or 'failed')
        q['result'] = {'ok': ok, 'done': done, 'error': err, 'at': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}
        try: json.dump(q, open(os.path.join(DONE, os.path.basename(f)), 'w')); os.remove(f)
        except Exception: pass
        status(busy=False, pid=os.getpid(), last={'run': run, 'days': days, 'ok': ok, 'done': done, 'error': err}, queue=len(reqs) - 1, note='done' if ok else err)


if __name__ == '__main__':
    main()
