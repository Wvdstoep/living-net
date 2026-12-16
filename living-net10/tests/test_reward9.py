"""(audit repairs 14 Dec, item 6) a useful effect of its own hand is rewarded once per opportunity: the first lift of the cup today
counts, the second does not; opening a jar and closing it again a few moments later is no new effect; the next day the first lift
counts again. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_reward9.py"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.think import _good, _first_today
    torch.manual_seed(0); random.seed(0)
    net = LivingNet5(30, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True, H=64); net.trained = True
    d = net.diary
    def rec(day, change=None):
        r = {'look': None, 'cell': 0, 'hour': 10.0, 'body': np.zeros(28, np.float32), 'change': change}
        d['look'].append(None); d['voices'].append([]); d['cell'].append(0); d['hour'].append(10.0); d['body'].append(r['body']); d['day'].append(day); d['label'].append(-1)
        for k in d:
            if k not in ('look', 'voices', 'cell', 'hour', 'body', 'day', 'label'): d[k].append(r.get(k))
        if 'change' not in d: d['change'] = [None] * (len(d['day']) - 1) + [change]
    for k in ('change', 'lamp', 'reach', 'need', 'needsClosed', 'said', 'fed'): d.setdefault(k, [])
    net.mem.day = 3
    seq = [(3, None), (3, [{'by': 'self', 'thing': 'cup', 'kind': 'lift'}]), (3, None), (3, [{'by': 'self', 'thing': 'cup', 'kind': 'lift'}]),
           (3, [{'by': 'self', 'thing': 'jar', 'kind': 'open'}]), (3, None), (3, [{'by': 'self', 'thing': 'jar', 'kind': 'close'}]),
           (3, [{'by': 'person', 'thing': 'ball', 'kind': 'lift'}]), (3, [{'by': 'self', 'thing': 'box', 'kind': 'open'}]),
           (4, None), (4, [{'by': 'self', 'thing': 'cup', 'kind': 'lift'}])]
    for day, ch in seq: rec(day, ch)
    got = [_good(net, i) for i in range(len(d['day']))]
    want = [0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 1.0]
    assert got == want, (got, want)
    assert _first_today(net, 1, {'thing': 'cup', 'kind': 'lift'}) and not _first_today(net, 3, {'thing': 'cup', 'kind': 'lift'})
    print('test_reward9 ok: once per opportunity, no credit for undoing, fresh the next day')

if __name__ == '__main__': main()
