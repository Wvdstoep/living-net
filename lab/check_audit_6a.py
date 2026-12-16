#!/usr/bin/env python3
"""checks of the audit fixes (run from living-net6 with PYTHONPATH=../living-net-eval/pylib)"""
import sys, os, json, types, copy
sys.path.insert(0, '.'); import numpy as np, torch
from livingnet.net5 import LivingNet5
from school.homelife import HomeLife
from school import homelife as HL
import school.run_life as RL

# 1. _lit_ahead: own move, light two moments later from the carrier -> 0; own move, light next moment -> 1; carried move, light later -> 1
net = LivingNet5.__new__(LivingNet5)
dark = np.zeros((4, 4), np.float32); lit = np.full((4, 4), 200, np.float32)
net.diary = {'day': [1] * 6, 'image': [dark, dark, lit, lit, dark, lit], 'selfdrive': [True, True, False, False, None, None]}
print('lit_ahead own then carried light:', net._lit_ahead(0), '(want 0.0)')
net.diary['selfdrive'] = [True, True, True, True, None, None]; print('lit_ahead own, own light:', net._lit_ahead(0), '(want 1.0)')
net.diary['selfdrive'] = [False, False, False, False, None, None]; print('lit_ahead carried, carried light:', net._lit_ahead(0), '(want 1.0)')
net.diary['selfdrive'] = [True, True, False, False, None, None]; print('lit_ahead old diary (None):', LivingNet5._lit_ahead(types.SimpleNamespace(diary={'day': [1] * 6, 'image': net.diary['image']}), 0), '(want 1.0)')

# 2. house state round trip
HL.LAYOUT.clear()
h = HomeLife(5, 'gemini', ir_width=64); h.day = 9
for _ in range(2): h.circumstances()
h.day = 10; h.circumstances(); s = json.loads(json.dumps(RL.home_state(h)))
print('state keys', sorted(s), 'day', s['day'], 'moved', s['moved_on'], 'quiet', s['quiet'])
nxt = (h.rng.random(), h.rng.integers(100))
HL.LAYOUT.clear(); g = HomeLife(77, 'gemini', ir_width=64); RL.home_restore(g, s)
print('switch same:', g.SWITCH == h.SWITCH and g.STAND == h.STAND and g.SWITCH2 == h.SWITCH2, '| phone same:', g.pos['phone'] == h.pos['phone'], '| day', g.day, '| moved', g.moved_on == h.moved_on, '| rng next same:', (g.rng.random(), g.rng.integers(100)) == nxt)

# 3. the guard: fake judge with false-press rise
from livingnet import net5 as N5
import inspect
src = inspect.getsource(N5.LivingNet5._night)
print('night has over_press:', 'over_press' in src, '| memory7_tests:', hasattr(RL, 'memory7_tests'), '| think own:', 'own_state[0] = own_vec((fwd, turn, press), False)' in inspect.getsource(RL.think_tests))
print('test cadence (day - born) left:', inspect.getsource(RL).count('(day - born) % a.test_every'), '(want 0)')
