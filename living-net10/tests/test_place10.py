"""(life 10 R2) the place memory's address is the self's own place guess. The true cell enters the diary as a teacher only (cell stays -1, the place
input off); before the net is trained or while the guess is unsure nothing is addressed (memoCell -1, no memory written); after nights in a toy
house where each cell has its own word, the guess beats chance on held moments, moments become sure, and the memory fills at the guessed cells.
Run: ulimit -v 4000000; PYTHONPATH=../living-net-eval/pylib python3 tests/test_place10.py"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, BODY, PLACE_SURE, voice

def main():
    torch.manual_seed(0); random.seed(0); r = random.Random(3)
    net = LivingNet5(8, home=Home(0, 0, 2, 1), seed=1, steps=60, window=6, burn=1, batch=8, carry=True, talk=True, think=False); net.trained = True
    C = net.home.n; assert C == 8, C
    def body(contact=0.0):
        b = [0.0] * BODY; b[11] = 1.0; b[12] = contact; b[14] = contact; return b
    def live(days):
        for day in range(days):
            for t in range(300):
                c = r.randrange(C); x, y = net.home.centre(c)
                vs = [voice([c % net.V], who=0, loud=1.0)]                                 # each cell has its own word: the place can be known from the ear
                net.tick(None, None, None, 12.0, body=body(1.0 if c == 0 else 0.0), own=[0.0] * 8, voices=vs, pos_label=(x, y)); net.note(said=False)
            net.new_day()
    live(1)
    d = net.diary
    assert all(v == -1 for v in d['cell']) and all(v is not None and v >= 0 for v in d['cellLabel']), 'the true cell is a label, never the place input'
    assert all(v == -1 for v in d['memoCell']) and int((net.memo_n > 0).sum()) == 0, 'an untrained guess addresses nothing'
    net.trained = True
    accs = []
    for night in range(4):
        st = net.sleep(); ng = st.get('night') or {}; pr = ng.get('place'); print('night', night, 'kept', ng.get('kept'), 'place', pr, 'memo', ng.get('memo'))
        assert pr and 'error' not in pr, pr
        accs.append(pr.get('acc') or 0.0); live(1)
    pr = net.place_report(net.diary['day'][-1]); print('final place report', pr)
    assert pr['acc'] > 3 * pr['chance'], ('the guess should beat chance in a house of words', pr)
    mc = [v for v in d['memoCell'][-300:]]; sure = sum(1 for v in mc if v is not None and v >= 0)
    print('addressed in the last day', sure, 'of', len(mc), 'cells with memory', int((net.memo_n > 0).sum()))
    assert sure > 0 and int((net.memo_n > 0).sum()) > 0, 'once sure, the memory is addressed and written'
    assert all((v is None or v < 0 or p >= PLACE_SURE) for v, p in zip(d['memoCell'][-300:], d['memoP'][-300:])), 'addressed only when sure'
    print('test_place10 PASS')

if __name__ == '__main__': main()
