"""test_soundonly8.py (13 Dec, leak found by the user on the saved day-3 self): under SOUND ONLY the IMAGINED state (think.imagine, used by the
planner) and the planner's choice must not depend on a hidden word id either. Before the fix, imag_P put net.hold (the held word id) back
after _pack had cleared it, so a word it had just heard changed what it imagined, and could change what it did.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_soundonly8.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.body_state import Body
from livingnet.ear import Ear
from livingnet.think import imagine, plan
from school.run_life import world_words
V = len(world_words('baby7', True))

def small(**kw):
    torch.manual_seed(0); n = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True, ears=Ear(d=32), ear_dim=32, **kw); n.body = Body(); return n

def run(net, wid, snd):
    """one heard moment with word id wid (a person), then an imagined step and the planner's choice from that state"""
    net.new_day(); net.h = torch.zeros(net.H); net.hold = None
    with torch.no_grad():
        net.tick(look=None, words=None, pos=(1.0, 1.0), hour=10.0, body=None, voices=[voice([wid], who=0)], cell=0, sound=snd)
        h = net.h_last.clone(); hold = net.hold
        hi = imagine(net, h.view(1, -1)); hi = hi[0] if isinstance(hi, tuple) else hi
        ch, say, out = plan(net, h, (0.3, 10.0, False), move=True, speak=True, explain=False)
    return h, hi, hold, ch, say

def main():
    rng = np.random.default_rng(3); snd = (rng.standard_normal((2, 8000)) * 3000).astype(np.int16)
    for word_in in (False, True):
        net = small(word_in=word_in)
        h1, i1, hold1, c1, s1 = run(net, 2, snd); h2, i2, hold2, c2, s2 = run(net, 5, snd)
        dh = float((h1 - h2).abs().max()); di = float((torch.as_tensor(i1) - torch.as_tensor(i2)).abs().max())
        print(f'word_in={word_in}: state change from a hidden word id {dh:.2e}, imagined-state change {di:.2e}, hold {hold1} / {hold2}, choice {c1} / {c2}')
        if word_in: assert di > 1e-6 and hold1 is not None, 'control: with word_in True the id must matter to the imagined state'
        else:
            assert dh < 1e-6 and di < 1e-6, (dh, di)
            assert hold1 is None and hold2 is None, 'under SOUND ONLY nothing is held in mind'
            assert c1 == c2 and s1 == s2, (c1, c2, s1, s2)
    print('soundonly8 ok')
main()
