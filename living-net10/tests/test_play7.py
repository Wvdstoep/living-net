"""life 7A step 5: the ball it can push (no network): python3 tests/test_play7.py"""
import os, sys, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); os.chdir(os.path.join(os.path.dirname(__file__), '..'))
from school.homelife import Home7, HomeLife
from school.world import BABY7
L = Home7(3, 'gemini', real='train', ir_width=192, talk=True); assert L.w is BABY7 and 'ball' in L.w.movable and L.pos['ball'][2] == 1
bx, by, _ = L.pos['ball']; L.driver = 'self'; L.x, L.y, L.h = bx - 0.5, by, 0.0         # half a metre west of the ball, facing it
mv, _ = L.step(0.3, 0.0); m = L.moment(move=(mv, 0.0, 0.0, 0.0))
assert m['check']['push'] == ('ball', 'self'), m['check']['push']
x1 = L.pos['ball'][0]; assert x1 > bx + 0.3, (bx, x1)                                   # pushed east
ears = np.abs(np.asarray(m['ears'], np.float32)); assert ears[:, :2400].mean() > 3 * ears[:, 4000:].mean() + 20   # the rumble at the start
xs = [x1]
for _ in range(4): m = L.moment(); xs.append(L.pos['ball'][0])
print('ball x after push and rolls', [round(v, 2) for v in [bx] + xs], 'rolling now', m['check']['rolling'])
assert xs[1] > xs[0] and xs[2] > xs[1] and xs[3] == xs[2] and xs[4] == xs[3]           # the push moment rolls once already, then two more, then it rests
assert m['check']['push'] is None and 'toys' in m['check'] and 'teddy' in m['check']['toys']
L.driver = 'carrier'; tx, ty, _ = L.pos['teddy']; L.x, L.y, L.h = tx - 0.4, ty, 0.0; L.step(0.3, 0.0); m = L.moment(move=(0.3, 0, 0, 0))
assert m['check']['push'] == ('teddy', 'carrier') and abs(L.pos['teddy'][0] - tx - 0.15) < 1e-6 and not L.rolling   # the teddy slides a little, does not roll
print('push stats', L.push_stats, 'events ok'); assert L.push_stats == {'ball': {'self': 1, 'carrier': 0}, 'teddy': {'self': 0, 'carrier': 1}}
B = HomeLife(3, 'gemini', real='train', ir_width=192, talk=True); assert not B.w.movable and 'push' in B.moment()['check']   # the plain baby home: no toys, same moment keys
print('play ok')
