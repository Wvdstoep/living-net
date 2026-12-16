"""start life 7A fresh at birth (big model, world baby7, code living-net7), AFTER life 6A has stopped at a day end and the owner has granted the exact call.
It stops nothing by itself: can_start refuses while a life is living. Steps: the run entry in runs.json, controller restart (new code), settings stop=false,
launch with 24 night steps, then the watchdog/live_logs/snapshots follow life 7A.
Run from living-net-eval: python3 lab/life7a_start.py [old_controller_pid]"""
import os, sys, json, time, subprocess, signal
EV = '/app/workspace/living-net-eval'; sys.path.insert(0, EV); os.chdir(EV)
from lab import controller as c
ok = c.can_start(); print('can_start:', ok)
if not ok[0]: sys.exit('refused: ' + str(ok))
rr = c.runs()
rr['life7a'] = {'name': 'life 7A: the thinking build (feelings, pain, toys, the family that answers but does not always help)', 'out': '/app/local/runs/life7a', 'box': 'diaries/life7a',
                'big': True, 'world': 'baby7', 'by': 'lab', 'started': time.strftime('%Y-%m-%d'), 'lr': 0.0006, 'code': '/app/workspace/living-net7', 'night_steps': 24}
c.jwrite(c.RUNS, rr); print('runs.json: life7a entry written')
old = int(sys.argv[1]) if len(sys.argv) > 1 else None
if old:
    os.kill(old, signal.SIGTERM); time.sleep(2)
    subprocess.Popen(['sh', '-c', 'nohup python3 lab/controller.py > /app/local/runs/controller.log 2>&1 &'], cwd=EV); time.sleep(3)
st = json.load(open('viewer/lab/settings.json')); st['stop'] = False; json.dump(st, open('viewer/lab/settings.json', 'w'), indent=1)
c.launch('life7a', True, {'night_steps': 24}, False)
print('launched:', json.load(open('viewer/lab/runs.json'))['life7a'].get('cmd'))
