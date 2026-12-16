"""watchdog.py - the hourly check (the user, 2026-12-12): is the lab controller alive, and is life 4 living?
Run from living-net-eval:  python3 lab/watchdog.py
- controller dead (gone or a zombie)  -> start it again (nohup, as always)
- no run_life living, life 4 not finished, and nobody asked it to stop -> ask the controller to continue life 4
  (a request in viewer/lab/inbox, the same way the Lab's own Continue button does it)
It never stops anything. A run someone stopped on purpose (settings 'stop' true) is left alone."""
import os, json, time, subprocess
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
log = jread(os.path.join(EV, 'curriculum', '1-life', 'log.json'), {})
age = (log.get('days') or [{}])[-1].get('day', 0); until = st.get('until_age', 80)
inbox = os.path.join(EV, 'viewer', 'lab', 'inbox'); waiting = [f for f in os.listdir(inbox) if f.endswith('.json')] if os.path.isdir(inbox) else []
if runs: say.append(f'life 4 living (pid {runs[0]}), last day done: {age}')
elif st.get('stop'): say.append(f'life 4 not living: stopped on purpose (settings stop=true), left alone; last day {age}')
elif age >= until: say.append(f'life 4 finished (day {age} of {until}), left alone')
elif waiting: say.append(f'life 4 not living; {len(waiting)} request(s) already waiting in the inbox for the controller')
else:
    req = {'action': 'continue', 'run': 'life4', 'until_toddler': True, 'by': 'claude watchdog: it had stopped by itself',
           'settings': {k: st[k] for k in ('until_age', 'lessons', 'lesson_steps', 'echo', 'practice', 'linger', 'test_every') if k in st}}
    json.dump(req, open(os.path.join(inbox, f'{int(time.time() * 1000)}-watchdog.json'), 'w'))
    say.append(f'life 4 had stopped by itself after day {age}: continue asked')
line = now + ' | ' + ' | '.join(say)
open(os.path.join(EV, 'lab', 'watchdog.log'), 'a').write(line + '\n'); print(line)
