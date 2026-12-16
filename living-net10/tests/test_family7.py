"""life 7A step 4: the family in the dark, 200 trials each way (no network): python3 tests/test_family7.py
  asked 'on'  -> 'yes', then after 2-6 moments the light (kept ~80%) or nothing (missed ~20%); refused ~refuse_p; nobody when out
  a call      -> 'yes', then the light ~ keep_p x guess_p, a misunderstanding ~ keep_p x (1 - guess_p), missed ~ 1 - keep_p
"""
import os, sys, math, collections, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); os.chdir(os.path.join(os.path.dirname(__file__), '..'))
from school.homelife import HomeLife

def trial(seed, how):
    L = HomeLife(seed, 'gemini', real='train', ir_width=192, talk=True); L.day = 3; L.circumstances(); L.circ['family_here'] = True; L.circ['refuse_p'] = 0.0
    L.lights = [False] * len(L.w.rooms); r = L.w.room_of(L.x, L.y)
    if how == 'ask': L.robot_said = 'on'
    else: L.called = True
    outs = []; n = 0; first_yes = None; lit_at = None
    for mv, voices, p in L.dark_wait(most=1):
        n += 1; ws = [w for w, who in voices]
        if 'yes' in ws and first_yes is None: first_yes = n
        if L.lights[r] and lit_at is None: lit_at = n
        outs += ws
    out = L.asked_log[-1][1] if L.asked_log else 'none'
    return out, first_yes, lit_at, outs

for how in ('ask', 'call'):
    C = collections.Counter(); delays = []
    for s in range(120):
        out, fy, la, ws = trial(1000 + s, how); C[out] += 1
        assert fy is not None, 'no yes'                                                  # always acknowledged first
        if out == 'light': assert la is not None and la > fy, (fy, la); delays.append(la - fy)
        if out == 'missed': assert la is None
        if out == 'misread': assert la is None and any(w in ('up', 'dog', 'tea') for w in ws)
    print(how, dict(C), 'delay yes->light: mean %.1f min %d max %d' % (np.mean(delays), min(delays), max(delays)))
    if how == 'ask': assert 0.65 <= C["light"] / 120 <= 0.92 and C['misread'] == 0
    else: assert 0.25 <= C["light"] / 120 <= 0.55 and 0.25 <= C["misread"] / 120 <= 0.55
    assert min(delays) >= 3                                                              # the light never comes right after the yes
print('family ok')
