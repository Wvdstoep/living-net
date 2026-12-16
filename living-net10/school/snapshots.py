"""
snapshots.py — puts the growing self in the viewer after every test day, so progress can be watched while it lives.
Watches OUT/log.json; when a new test day D is written and self.pt was saved after it, copies the self and runs
show_episodes.py as '1-life-dayD'. It waits while memory is short (the life run comes first: one heavy job plus this light
export, never two exports) and stops an export that would push memory past the guard.
Usage: python3 school/snapshots.py ../living-net-eval/curriculum/1-life   (stops by itself when the run has not changed for 2 hours)
"""
import os, sys, json, time, shutil, subprocess

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'curriculum', '1-life')
PREFIX = sys.argv[2] if len(sys.argv) > 2 else '1-life'
WORLD = sys.argv[3] if len(sys.argv) > 3 else 'baby'                    # the toddler stage: its own bigger world in the viewer
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
VIEW = os.path.join(HERE, '..', 'living-net-eval', 'viewer', 'data')
START_BELOW, GUARD = 4.0e9, 9.3e9          # bytes of anon memory (the workspace limit is 10 GiB)
TMP = '/tmp/self-snapshot.pt'


def anon():
    for l in open('/sys/fs/cgroup/memory.stat'):
        if l.startswith('anon '): return int(l.split()[1])
    return 0


def done():
    try: return {x['name'] for x in json.load(open(os.path.join(VIEW, 'index.json')))}
    except Exception: return set()


last_change = time.time(); seen = None; failed = set()
while time.time() - last_change < 2 * 3600:
    time.sleep(60)
    lp, sp = os.path.join(OUT, 'log.json'), os.path.join(OUT, 'self.pt')
    if not (os.path.exists(lp) and os.path.exists(sp)): continue
    m = (os.path.getmtime(lp), os.path.getmtime(sp))
    if m != seen: seen = m; last_change = time.time()
    try: tests = json.load(open(lp)).get('tests', [])
    except Exception: continue
    if not tests: continue
    D = json.load(open(lp))['days'][-1]['day']; name = f'{PREFIX}-day{D}'   # the self.pt saved after the log's last day is that day's self
    if D % 4 or name in done() or name in failed or os.path.getmtime(sp) < os.path.getmtime(lp): continue   # a snapshot every 4 days of its life   # already shown, or the self of day D is not saved yet
    if anon() > START_BELOW: print(time.strftime('%H:%M'), 'waiting for memory', round(anon() / 1e9, 1), 'GB', flush=True); continue
    shutil.copyfile(sp, TMP); print(time.strftime('%H:%M'), 'snapshot', name, flush=True)
    env = dict(os.environ, PYTHONPATH=os.path.join(HERE, '..', 'living-net-eval', 'pylib'), OMP_NUM_THREADS='1')
    p = subprocess.Popen([sys.executable, '-u', 'school/show_episodes.py', '--self', TMP, '--name', name, '--episodes', '6', '--logs', OUT, '--world', WORLD], cwd=HERE, env=env,
                         stdout=open(os.path.join(OUT, 'snapshot.log'), 'w'), stderr=subprocess.STDOUT)
    while p.poll() is None:
        if anon() > GUARD: p.kill(); print(time.strftime('%H:%M'), 'stopped', name, ': memory', flush=True)
        time.sleep(3)
    os.remove(TMP)
    if p.returncode != 0: failed.add(name)
    print(time.strftime('%H:%M'), name, 'written' if p.returncode == 0 else f'failed ({p.returncode})', flush=True)
