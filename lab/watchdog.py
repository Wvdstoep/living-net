"""watchdog.py - the hourly check (the user, 2026-12-12): is the lab controller alive, and is the life (now life 5) living?
Run from living-net-eval:  python3 lab/watchdog.py
- controller dead (gone or a zombie)  -> start it again (nohup, as always)
- life 4 living but the day-table updater (school/live_logs.py) gone -> start it again
- no run_life living, life 4 not finished, and nobody asked it to stop -> ask the controller to continue life 4
  (a request in viewer/lab/inbox, the same way the Lab's own Continue button does it)
It never stops anything. A run someone stopped on purpose (settings 'stop' true) is left alone."""
import os, sys, json, time, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
now = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())

def alive(pattern):
    out = subprocess.run(['ps', '-eo', 'pid=,stat=,args='], capture_output=True, text=True).stdout.splitlines()
    return [l.split()[0] for l in out if pattern in l and not l.split()[1].startswith('Z') and 'grep' not in l]

def jread(p, d):
    try: return json.load(open(p))
    except Exception: return d

say = []
ctl = alive('lab/controller.py')
if not ctl:
    subprocess.Popen(['sh', '-c', 'nohup python3 -u lab/controller.py >> lab/controller.log 2>&1 &'], cwd=EV, start_new_session=True)
    time.sleep(8); ctl = alive('lab/controller.py'); say.append(f'controller was down: started again (pid {",".join(ctl) or "?"})')
else: say.append(f'controller alive (pid {ctl[0]})')

runs = alive('school/run_life.py')
st = jread(os.path.join(EV, 'viewer', 'lab', 'settings.json'), {})
LIFE = st.get('run') or 'life8b'; R = jread(os.path.join(EV, 'viewer', 'lab', 'runs.json'), {}).get(LIFE, {}); NAME = (R.get('name') or LIFE).split(':')[0].strip() or LIFE   # (life 9 step 9) the run the panel points at (settings.json 'run'), its name from runs.json; before: 'life8b' fixed   # (2026-12-14 08:15) life 8 stopped on purpose after day 26, 8B continues from its day-20 bundle   # (2026-12-13 19:30) 7C stopped after day 96, life 8 started fresh   # (2026-12-13 13:30) 7B-cont handed over to 7C after day 72   # (2026-12-13 11:30) 7A stopped on purpose; its continuation in the 7B code   # (2026-12-12 18:45) life 7A now; its folder from the run list
log = jread(os.path.join(R.get('out', '/app/local/runs/life5'), 'log.json'), {})
age = (log.get('days') or [{}])[-1].get('day', 0); until = st.get('until_age', 80)
inbox = os.path.join(EV, 'viewer', 'lab', 'inbox'); waiting = [f for f in os.listdir(inbox) if f.endswith('.json')] if os.path.isdir(inbox) else []
if runs: say.append(f'{NAME} living (pid {runs[0]}), last day done: {age}')
elif st.get('stop'): say.append(f'{NAME} not living: stopped on purpose (settings stop=true), left alone; last day {age}')
elif age >= until: say.append(f'{NAME} finished (day {age} of {until}), left alone')
elif waiting: say.append(f'{NAME} not living; {len(waiting)} request(s) already waiting in the inbox for the controller')
else:
    req = {'action': 'continue', 'run': LIFE, 'until_toddler': True, 'by': 'claude watchdog: it had stopped by itself',
           'settings': {k: st[k] for k in ('until_age', 'lessons', 'lesson_steps', 'echo', 'practice', 'linger', 'test_every') if k in st}}
    json.dump(req, open(os.path.join(inbox, f'{int(time.time() * 1000)}-watchdog.json'), 'w'))
    say.append(f'{NAME} had stopped by itself after day {age}: continue asked')
if runs and not alive('school/live_logs.py'):                     # the day table on the Tests tab (viewer/data/live.json) needs live_logs.py
    subprocess.Popen(['sh', '-c', 'nohup python3 school/live_logs.py >> ../living-net-eval/lab/live_logs.log 2>&1 &'], cwd=R.get('code') or os.path.join(EV, '..', 'living-net8b'), start_new_session=True)   # (life 9 step 9) the run's own code copy
    say.append('day-table updater was down: started again')
try:                                                                # (2026-12-13) a play copy of each test day's self (lab/play_selves.py)
    from play_selves import main as keep_selves; kept = keep_selves()
    if kept: say.append('play copies: ' + '; '.join(kept))
except Exception as e: say.append('play_selves failed: ' + repr(e))
line = now + ' | ' + ' | '.join(say)
open(os.path.join(EV, 'lab', 'watchdog.log'), 'a').write(line + '\n'); print(line)
