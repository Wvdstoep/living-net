"""(life 10 step F2) the next-word readout held out by WHOLE DAYS: with ten days in the diary the held slice is days 5 and 10 (no held target is a
training occurrence), the night reports the split, the frozen-earlier last-word baseline, the start / inside scores, and the new day's score
before training; with three days it falls back to the moment blocks.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_language10.py"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.language9 import language_night, _samples

def diary(net, days, rng):
    A, X, B, C, D = 1, 2, 3, 4, 5
    for day in days:
        net.mem.day = day; net.new_day(); hour = 9.0
        for s in range(40):
            for w in ([A, X, B] if rng.random() < 0.5 else [C, X, D]): net.tick(None, None, None, hour, voices=[voice([w], who=0)], cell=int(rng.integers(8))); hour += 0.01
            for _ in range(int(rng.integers(2, 5))): net.tick(None, None, None, hour, voices=[], cell=int(rng.integers(8))); hour += 0.01

def main():
    V = 12; rng = np.random.default_rng(0)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, think=False); net.lang_on = True
    diary(net, range(1, 11), rng); d = net.diary; N = len(d['day'])
    st = language_night(net, steps=40, batch=32, seed=0); print('night 1', json.dumps({k: st[k] for k in ('n', 'nHeld', 'nTrain', 'split', 'heldDays', 'top1', 'beats')}))
    assert st['split'] == 'days' and st['heldDays'] == [5, 10], st
    held_days = {d['day'][s[0]] for s in _samples(d, N) if d['day'][s[0]] % 5 == 0}; assert held_days == {5, 10}
    assert 'lastPrev' in st['top1'] and 'heldStart' in st and 'heldInside' in st and st['heldInside']['n'] > st['heldStart']['n'] > 0, st
    assert 'newDay' not in st, 'no readout before the first night'
    for k in range(1, 5): st = language_night(net, steps=40, batch=32, seed=k)
    assert st.get('newDay') and st['newDay']['day'] == 10 and set(st['newDay']['top1']) == {'read', 'freq', 'last'}, st.get('newDay')
    assert st['top1']['read'] > st['top1']['last'] and st['lp']['read'] > st['lp']['lastPrev'], st['top1']   # the state tells B from D after x; no table can
    print('night 5', json.dumps({k: st[k] for k in ('top1', 'lp', 'beats', 'heldStart', 'heldInside', 'newDay')}))
    # the first days: too few days for a held day -> the moment blocks
    net2 = LivingNet5(V, home=Home(0, 0, 4, 2), seed=2, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, think=False); net2.lang_on = True
    diary(net2, (1, 2, 3), np.random.default_rng(1)); s2 = language_night(net2, steps=20, batch=16, seed=0)
    assert s2['split'] == 'blocks' and s2['heldDays'] == [] and 'lastPrev' not in s2['top1'], s2
    print('test_language10 PASS')

if __name__ == '__main__': main()
