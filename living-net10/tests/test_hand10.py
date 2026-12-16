"""(life 10 step D4) the hand's training: reach is a probability (the BCE's 0.5), its own hits, misses, lifts, holds, releases and a person's
lifts are each trained apart, the passive carried moments are masked, the night counts them.
Run: ulimit -v 4000000; PYTHONPATH=../living-net-eval/pylib python3 tests/test_hand10.py"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, BODY

def main():
    torch.manual_seed(0); random.seed(0); r = random.Random(1)
    net = LivingNet5(8, home=Home(0, 0, 4, 2), seed=1, steps=3, window=6, burn=1, batch=4, carry=True, talk=True, think=False); net.trained = True
    def body(reach=0.0, grasp=0.0, contact=0.0, load=0.0):
        b = [0.0] * BODY; b[11] = 1.0; b[12] = reach; b[13] = grasp; b[14] = contact; b[15] = load; return b
    # 1. reach is a probability of the same logit the loss sees
    for _ in range(3): net.tick(None, None, None, 12.0, body=body(), own=[0.0] * 8, cell=0); net.note(said=False)
    a = net.act(); raw = float(net.out_act(net.h_last[None])[0, 7]); assert abs(a['reach'] - 1 / (1 + np.exp(-raw))) < 1e-5 and 0 < a['reach'] < 1, (a['reach'], raw)
    # 2. a diary of hand moments by kind
    kinds = (['carried'] * 30 + ['hit'] * 10 + ['miss'] * 10 + ['imit'] * 6 + ['hold'] * 6 + ['release'] * 4 + ['drop'] * 3)
    for day in range(2):
        r.shuffle(kinds)
        for k in kinds:
            if k == 'carried': b, own, rec, held = body(0, 1, 0, 1), False, None, 'ball'
            elif k == 'hit': b, own, rec, held = body(1, 1, 1, 1), True, {'by': 'self', 'contact': True, 'lifted': True}, 'ball'
            elif k == 'miss': b, own, rec, held = body(1, 0, 0, 0), True, {'by': 'self', 'contact': False, 'lifted': False}, None
            elif k == 'imit': b, own, rec, held = body(0, 0, 1, 0), False, {'by': 'person', 'contact': True, 'lifted': True}, None
            elif k == 'hold': b, own, rec, held = body(0, 1, 0, 1), True, None, 'ball'
            elif k == 'release': b, own, rec, held = body(0, 0, 1, 0), True, {'by': 'self', 'contact': True, 'dropped': True, 'change': {'kind': 'put'}}, None
            else: b, own, rec, held = body(0, 0, 1, 0), True, {'by': 'self', 'contact': True, 'dropped': True, 'change': {'kind': 'drop'}}, None
            net.tick(None, None, None, 12.0, body=b, own=[0.0] * 8, cell=r.choice([0, 1]))
            net.note(said=False, selfdrive=own, reach=rec, held=held, kind10=k)
        net.new_day()
    st = net.sleep(); hs = (st.get('night') or {}).get('hand'); print('hand rows', hs)
    assert hs and hs['n'] > 0 and hs['hit'] > 0 and hs['miss'] > 0 and hs['imit'] > 0 and hs['hold'] > 0 and hs['release'] > 0 and hs['masked'] > 0 and hs['use'] == 0, hs
    assert hs['hit'] + hs['miss'] + hs['imit'] + hs['masked'] <= hs['n'] and hs['masked'] >= hs['imit'], 'carried moments are masked, imitation is not'
    assert hs['release'] <= hs['n'] * 4 / 69 + 2, 'accidental drops are no releases'
    print('test_hand10 PASS')

if __name__ == '__main__': main()
