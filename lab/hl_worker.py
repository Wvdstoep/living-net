#!/usr/bin/env python3
"""hl_worker: makes the highlights (explainer cards + narration) of a day on the owner's word.

The viewer's video panel posts {run, days, force} to /api/highlights (lab password needed); viewer/server.js drops it into
viewer/lab/hl/in/. This worker (one process on the pod, started by hand) takes the requests one at a time, runs
lab/highlights.py for each day (one DeepSeek call through Featherless + piper voice, ~20 s a day), and writes a small
status file the panel polls: viewer/data/hl/status.json. Nothing runs by itself: every day made here was asked for by a
person pressing the button. Requests go to viewer/lab/hl/done/ afterwards.

  cd living-net-eval && PYTHONPATH=pylib OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1 nohup nice -n 10 python3 lab/hl_worker.py > /app/local/checks/hl_worker.log 2>&1 &
"""
import os, sys, json, time, glob, subprocess

EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(EV, 'viewer', 'lab', 'hl', 'in'); DONE = os.path.join(EV, 'viewer', 'lab', 'hl', 'done')
STATUS = os.path.join(EV, 'viewer', 'data', 'hl', 'status.json')
MEM_MAX = 13.0e9                      # the pod's ceiling is 15 GB: a life is running beside us, so we wait when the pod is this full


def mem():
    try: return int(open('/sys/fs/cgroup/memory.current').read())
    except Exception: return 0


def status(**kw):
    os.makedirs(os.path.dirname(STATUS), exist_ok=True); kw['at'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    tmp = STATUS + '.tmp'; json.dump(kw, open(tmp, 'w')); os.replace(tmp, STATUS)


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
    status(busy=False, pid=os.getpid(), note='waiting for a request from the video panel')
    print('hl_worker up, pid', os.getpid(), flush=True)
    while True:
        reqs = sorted(glob.glob(os.path.join(IN, '*.json')))
        if not reqs: time.sleep(3); continue
        f = reqs[0]
        try: q = json.load(open(f))
        except Exception: q = {}
        run = str(q.get('run') or '')[:60]; days = [int(d) for d in (q.get('days') or []) if str(d).isdigit()][:400]; force = bool(q.get('force'))
        ok = True; err = ''; done = 0
        if not run or not days or '/' in run or '..' in run:
            ok, err = False, 'bad request'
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
