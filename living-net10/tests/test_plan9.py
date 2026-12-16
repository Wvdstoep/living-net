"""(audit repairs 14 Dec) one complete command through every path: each of the planner's twelve candidates forced to win, carried through
plan() as six fields and executed by the home (step_cmd), with its efference copy; a three-field wish keeps the posture it has; the sit
candidate lowers the posture, the reach candidate reaches. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_plan9.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    import livingnet.think as TH
    from livingnet.think import plan, full_cmd, CANDS
    from livingnet.net5 import LivingNet5, Home
    from school.run_life import world_words, step_cmd
    from school.homelife import Home9
    from school.talk import own_vec
    torch.manual_seed(0); random.seed(0)
    V = len(world_words('baby9', True))
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.trained = True
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'self'; L.x, L.y, L.h = 2.3, 1.85, math.pi
    assert len(CANDS) == 12 and sum(1 for c in CANDS if len(c) == 6) == 4
    assert full_cmd((0.4, 10.0, False), 0.3) == (0.4, 10.0, False, 0.3, 0.0, None) and full_cmd((0.0, 0.0, False, 1.0, 1.0, True))[5] is True
    h = net.h_last if getattr(net, 'h_last', None) is not None else torch.zeros(net.H)
    cands0, margin0 = TH.CANDS, TH.MIND_MARGIN; seen = []
    try:
        for c in cands0:
            TH.CANDS = [c]; TH.MIND_MARGIN = -1.0                                # this one candidate wins
            L.posture = 1.0; L.hand_cmd = (1.0, 0.0, False); L.held = None
            choice, say, out = plan(net, h, (0.2, 5.0, False, 0.7, 0.0, False), move=True, speak=False)
            assert len(choice) == 6 and len(out['cands']) == 1, (c, choice)
            if c[0] is None: assert choice[:4] == (0.2, 5.0, False, 0.7), choice   # the wish, with its hand
            elif len(c) == 3: assert choice[3] == 0.7 and choice[4] == 0.0 and choice[5] is None, choice   # a move keeps the posture of the wish
            else: assert choice[3:] == (float(c[3]), float(c[4]), c[5] if c[5] is None else bool(c[5])), choice
            moved, p, done = step_cmd(L, choice); seen.append(done)
            vec = own_vec(done[:3], False, hand=(done[3], done[4], bool(done[5]))); assert len(vec) == 8
    finally: TH.CANDS, TH.MIND_MARGIN = cands0, margin0
    sit = next(d for d in seen if d[3] == 0.0 and d[4] == 0.0); reach = next(d for d in seen if d[4] == 1.0 and d[5] is True)
    L.posture = 1.0; step_cmd(L, sit); assert L.posture < 1.0, L.posture
    L.posture = 1.0; L.x, L.y, L.h = 2.3, 1.85, math.pi; step_cmd(L, reach); assert L.reach_now is not None and L.reach_now.get('contact') is not None
    print('test_plan9 ok: 12 candidates executed; sit ->', round(L.posture, 2))

if __name__ == '__main__': main()
