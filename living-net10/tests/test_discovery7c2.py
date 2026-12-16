"""(7C.2) discovery mode, second round: moving freely is a small change of its own (0.3), getting free right after a bump is a bigger one (0.7),
a bump moment itself is 0; boredom does not rise while it moves; bump_cost default 0.3."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from livingnet.body_state import Body, events_of

def main():
    mk = lambda mv=0.3, **c: {'check': {'driver': 'self', 'lit': 1.0, 'sees': None, 'room': 0, 'bump': False, 'push': None, **c}, 'move': [mv, 0, 0, 0], 'ears': np.zeros((2, 100), np.int16), 'words': []}
    class H: cmd = (0.3, 0.0, False); last_press = None
    mem = {}
    e_move = events_of(mk(), None, H, 1.0, 0.0, mem)                       # drives and moves
    e_bump = events_of(mk(mv=0.0, bump=True), None, H, 1.0, 0.0, mem)      # runs into the wall
    e_free = events_of(mk(), None, H, 1.0, 0.0, mem)                       # moves again right after the bump
    e_move2 = events_of(mk(), None, H, 1.0, 0.0, mem)                      # just moving again
    class H0: cmd = (0.0, 0.0, False); last_press = None
    e_still = events_of(mk(mv=0.0), None, H0, 1.0, 0.0, mem)              # does nothing
    print('change: move', e_move['change'], 'bump', e_bump['change'], 'free after bump', e_free['change'], 'move again', e_move2['change'], 'still', e_still['change'])
    assert e_move['change'] == 0.3 and e_bump['change'] == 0.0 and e_free['change'] == 0.7 and e_move2['change'] == 0.3 and e_still['change'] == 0.0
    assert e_bump['pain'] == 1.0 and e_bump['blocked'] == 1.0
    b = Body()
    for _ in range(40): b.step(**e_still)
    bored = b.B; assert bored > 0.5, bored
    for _ in range(40): b.step(**e_move)
    print('boredom after 40 still moments', round(bored, 3), '-> after 40 moving moments', round(b.B, 3)); assert b.B < 0.05
    from livingnet.net5 import LivingNet5, Home
    from school.run_life import world_words
    n = LivingNet5(len(world_words('baby7', True)), home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=2, carry=True, talk=True, mouth=2, think=True)
    assert abs(n.bump_cost - 0.3) < 1e-9, n.bump_cost
    print('ok test_discovery7c2')

if __name__ == '__main__': main()
