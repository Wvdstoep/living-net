"""test_intent10.py (life 10 step D2): the wish before a carry survives it.
  1. free moments with a wish that goes somewhere, then a lift: the intention is kept (its command, the imagined state); a lift after standing still keeps none
  2. put down: plan() tries the kept wish as one more candidate (13), flagged, with the bonus INTENT_W; the bonus fades by INTENT_DECAY a free moment
  3. after INTENT_LEN free moments the intention is gone and plan() is back to 12 candidates; a new lift replaces it with the newest wish
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_intent10.py"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch
import livingnet.think as TH
from livingnet.think import plan, intent_note, INTENT_W, INTENT_DECAY, INTENT_LEN, CANDS
from livingnet.net5 import LivingNet5, Home
from school.run_life import world_words

def main():
    torch.manual_seed(0); random.seed(0)
    net = LivingNet5(len(world_words('baby9', True)), home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.trained = True
    h = torch.zeros(net.H)
    def moment(free, wish=(0.4, 10.0, False, 1.0, 0.0, False)):
        net.tick(None, None, (1.0, 1.0), 12.0, body=[0.0] * 11, own=[0.0] * 8); net.note(said=False)   # one lived moment in the diary
        choice, _, out = plan(net, h, wish, move=free, speak=False)
        intent_note(net, free, choice if free else None, out.get('_hc')); return choice, out
    # 1. a lift after standing still: no intention
    for _ in range(4): moment(True, (0.0, 0.0, False, 1.0, 0.0, False))
    net.last_free = None; moment(False); assert getattr(net, 'intent', None) is None, net.intent
    for _ in range(3): moment(True); moment(True, (0.0, 0.0, False, 1.0, 0.0, False))
    # a lift right after a wish that went somewhere: kept
    for _ in range(5): _, out = moment(True); assert 'intent' not in out and len(out['cands']) == len(CANDS)
    for _ in range(5): moment(False)
    it = net.intent; assert it is not None and it['carried'] and it['h1'] is not None and abs(it['cmd'][0]) > 0.1, it
    # 2. put down: the kept wish is tried, flagged, with the full bonus; then the bonus fades
    _, out = moment(True); i0 = out['intent']; assert len(out['cands']) == len(CANDS) + 1 and out['cands'][-1].get('intent') is True and abs(i0['w'] - INTENT_W) < 1e-6 and i0['age'] == 0, (i0, out['cands'][-1])
    assert abs(out['cands'][-1]['v'] - (i0['v'] + i0['w'])) < 2e-3, (out['cands'][-1], i0)
    _, out = moment(True); i1 = out['intent']; assert i1['age'] == 1 and abs(i1['w'] - INTENT_W * INTENT_DECAY) < 1e-6 and i1['sim'] is not None, i1
    # 3. it fades out; a new lift replaces it with the newest wish
    for _ in range(INTENT_LEN): moment(True, (0.3, -20.0, False, 1.0, 0.0, False))
    _, out = moment(True, (0.3, -20.0, False, 1.0, 0.0, False)); assert net.intent is None and 'intent' not in out and len(out['cands']) == len(CANDS), (net.intent, len(out['cands']))
    moment(False); it2 = net.intent; assert it2 is not None and it2['cmd'][1] == -20.0, it2
    moment(True); _, out = moment(True); assert out['intent']['age'] == 1 and out['cands'][-1]['turn'] == -20.0, out['intent']
    print('test_intent10 ok: kept wish tried as candidate 13 with bonus', INTENT_W, 'fading', INTENT_DECAY, 'gone after', INTENT_LEN)

if __name__ == '__main__': main()
