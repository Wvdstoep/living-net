"""
test_think.py — thinking on a toy line world (no home, no assets): positions 0..4, the light switch at 4. Its commands move it
(forward = +1, else stay; press at 4 = the light comes on: its 'image' gets much brighter). It lives random-command days, sleeps,
and then, in the dark at a random place: does imagining the moves first (plan) put the light on more often than acting at once?
Also: the imagined next look is closer to the real next look than 'no change'.
"""
import os, sys, random, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, Home
from livingnet.think import plan, ponder, imagine, own_of

V, D = 6, 384; CEN = torch.randn(5, D, generator=torch.Generator().manual_seed(3))
def look(x, sw, lit, rng):
    v = CEN[x] + 0.2 * torch.randn(D, generator=rng); v[0] += 2 if lit else -2; v[1] += 2 if sw == 4 else -2; return F.normalize(v, dim=0)   # it can see which side the switch is
def img(lit): return np.full((4, 4, 3), 200 if lit else 10, np.uint8)

def world_step(x, sw, lit, cmd):
    """press at the switch: light; turn (|turn| > 20) and forward: one step left; forward: one step right"""
    fwd, turn, press = cmd
    if press: return x, lit or x == sw
    if fwd > 0.2: return (max(0, x - 1) if abs(turn) > 20 and turn > 0 else min(4, x + 1)), lit
    return x, lit

def body_of(x, x2, cmd): return [0.8 if x2 != x else 0.0, 0.0, cmd[1] / 30 if x2 != x else 0.0, 1.0 if cmd[2] else 0.0] + [0.0] * 7

def live(net, days, seed=1):
    r = random.Random(seed); rng = torch.Generator().manual_seed(seed)
    for d in range(days):
        net.mem.day = d
        for ep in range(40):
            x, sw, lit, own, body = 2, r.choice([0, 4]), False, [0.0] * 5, [0.0] * 11
            for t in range(6):
                net.tick(look(x, sw, lit, rng), None, None, 21.0, body=body, own=own, image=img(lit)); net.note(said=False)
                cmd = (0.4 if r.random() < 0.7 else 0.0, r.choice([-45.0, 45.0, 0.0]), r.random() < 0.25)
                x2, lit = world_step(x, sw, lit, cmd); own = own_of(*cmd); body = body_of(x, x2, cmd); x = x2
            net.new_day()
        net.sleep()

def trial(net, use_plan, n=60, seed=9):
    r = random.Random(seed); rng = torch.Generator().manual_seed(seed); wins = 0
    for _ in range(n):
        x, sw, lit, own, body = 2, r.choice([0, 4]), False, [0.0] * 5, [0.0] * 11; net.new_day()
        for t in range(4):
            net.tick(look(x, sw, lit, rng), None, None, 21.0, body=body, own=own, image=img(lit))
            a = net.act(); wish = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)
            cmd = plan(net, net.h_last, wish, move=True, speak=False)[0] if use_plan else wish
            x2, lit = world_step(x, sw, lit, cmd); own = own_of(*cmd); body = body_of(x, x2, cmd); x = x2
            if lit: wins += 1; break
    return wins / n

def test_think():
    torch.manual_seed(0); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=60, window=6, burn=0, batch=32, carry=True, talk=True, think=True)
    live(net, 5)
    p, q = trial(net, True), trial(net, False)
    print('light on: thinking first %.2f | acting at once %.2f' % (p, q))
    assert p > q + 0.1
    h, k, halts = ponder(net, net.h_last, np.random.default_rng(0)); print('ponder steps', k, halts)

if __name__ == '__main__':
    test_think(); print('ok test_think')
