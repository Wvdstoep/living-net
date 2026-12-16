"""(life 9B, 14 Dec) born standing, and the learning incentive on its own gate. A fresh self's act head asks posture >= 0.5 from the first
moment (life 9 sat from birth: the fresh head had posture ~0 and the body does not drive below 0.5); learn_plan is saved, restored and used
by the planner apart from feel_plan. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_stand9.py"""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from livingnet import think
    V = 12; net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    # 1. born standing: the act head's posture from a zero state and from random states is >= 0.5
    with torch.no_grad():
        a0 = net.out_act(torch.zeros(1, net.H))[0]; assert float(a0[6]) >= 0.9, float(a0[6])
        ar = net.out_act(torch.randn(64, net.H) * 0.3); frac = float((ar[:, 6] >= 0.5).float().mean()); assert frac >= 0.95, frac
    # 2. learn_plan: saved and restored; the planner runs with learn_plan alone, with feel_plan alone, with both, with none
    net.feel_plan = False; net.learn_plan = True
    p = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(p); n2 = LivingNet5.load_self(p); assert n2.learn_plan is True and n2.feel_plan is False
    h = torch.zeros(net.H); wish = (0.3, 0.0, False, 1.0, 0.0, None)
    for fp, lp in ((False, True), (True, False), (True, True), (False, False)):
        net.feel_plan, net.learn_plan = fp, lp; ch, say, out = think.plan(net, h, wish, explain=True)
        assert len(ch) == 6 and (('feelGain' in out) == (fp or lp)), (fp, lp, out.keys())
    print('born standing + learning on its own gate: OK')

if __name__ == '__main__': main()
