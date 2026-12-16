"""Life 7B: the runs.json entries, NOT launched. 7b-cont = the preserved life 7A self continued in the corrected code; 7b = a fresh birth.
Run from living-net-eval: python3 lab/life7b_register.py"""
import os, sys, time
EV = '/app/workspace/living-net-eval'; sys.path.insert(0, EV); os.chdir(EV)
from lab import controller as c
rr = c.runs()
rr['life7b_cont'] = {'name': 'life 7B-cont: life 7A (day 52) continued in the corrected code (brightness, say weights, test isolation, real darkness)', 'out': '/app/local/runs/life7b_cont', 'box': 'diaries/life7b_cont',
                     'big': True, 'world': 'baby7', 'by': 'lab', 'started': None, 'lr': 0.0006, 'code': '/app/workspace/living-net7b', 'night_steps': 24, 'init_self': '/app/local/checks/life7a-keep/day52/self.pt'}
rr['life7b'] = {'name': 'life 7B: fresh birth with the corrected signals', 'out': '/app/local/runs/life7b', 'box': 'diaries/life7b',
                'big': True, 'world': 'baby7', 'by': 'lab', 'started': None, 'lr': 0.0006, 'code': '/app/workspace/living-net7b', 'night_steps': 24}
c.jwrite(c.RUNS, rr); print('runs.json: life7b_cont and life7b entries written (not launched)')
