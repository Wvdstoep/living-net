"""(life 9 step 2) the world of things: the baby9 home has 24 things and 117 words with step 3 (the 13 new thing words after the family's, same ids in
WID and world_words); things stand on surfaces at a height and are drawn there; a touch nudges, three nudges push the jar off the
table and it falls with a thud (the keys inside come along); the box opens, the duck inside appears, is lifted, squeaks, goes back in,
the box closes and hides it; blocks stack on blocks and a nudged stack topples; the bucket fills at the tap and spills when dropped;
the music box plays for a while; the carrier's push topples a stack too; every change is a record in the moment's check, the diary
('change') and the day log (change_stats), and its own effect is 'good' for the planner; the home state carries the things over a restart.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_things9.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from livingnet.think import _good
    from school.run_life import world_words, listener, home_state, home_restore, life_class
    from school.homelife import Home9, WID
    from school.things9 import NEW_THINGS, HOLD, NEW_WORDS, MUSIC_MOMENTS
    from school.talk import Talk
    torch.manual_seed(0); random.seed(0)
    ww = world_words('baby9', True); V = len(ww); assert V == 117 and len(world_words('baby7', True)) == 97, V   # (step 3) 110 + the talk's 7 new words
    assert all(WID[w] == i for i, w in enumerate(ww)), 'the same ids in WID and world_words'
    assert life_class('baby9') is Home9
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'self'; T = L.t9
    assert T is not None and len(L.w.THINGS) == 24 and set(HOLD) <= set(L.pos) and len(L.w.movable) == 13
    # 1. where things start: on surfaces at a height, inside containers (hidden when the container is opaque and shut)
    assert abs(T.z['cup'] - 0.75) < 1e-6 and T.on['cup'] == 'table' and abs(T.z['music'] - 0.9) < 1e-6 and T.on['block2'] == 'block1' and abs(T.z['block2'] - 0.12) < 1e-6
    assert T.inside['keys'] == 'jar' and 'keys' not in L.hidden and T.inside['duck'] == 'box' and 'duck' in L.hidden and 'spoon' in L.hidden
    tn = {t[0]: t for t in L.things_now()}; assert 'duck' not in tn and len(tn['cup']) == 10 and abs(tn['cup'][9] - 0.75) < 1e-6
    img, _ = L.render(1.8, 1.85, math.pi); L.x, L.y, L.h = 1.8, 1.85, math.pi; img0 = img.copy()
    # 2. the hand lifts the cup from the table, puts it back on the table
    L.step(0, 0, reach=1.0, grasp=True); r = L.reach_now; assert r['lifted'] and L.held == 'cup' and r['change']['kind'] == 'lift' and 'cup' not in T.on, r
    L.step(0, 0, grasp=False); r = L.reach_now; assert r['dropped'] and L.held is None and T.on.get('cup') == 'table' and r['change']['kind'] == 'put', (r, T.on)
    # 3. touches push the jar off the north side of the table: it falls, thud and change record; the keys inside came along
    L.x, L.y, L.h = 1.2, 2.5, -math.pi / 2; fell = None
    for k in range(6):
        L.step(0, 0, reach=1.0); r = L.reach_now; assert r['contact'] and r['thing'] in ('jar', 'cup'), (k, r)
        if r.get('change') and r['change']['kind'] == 'fall': fell = r['change']['thing']; break
    assert fell in ('jar', 'cup') and T.z[fell] == 0.0 and fell not in T.on and L.pos[fell][1] < 1.75 and T.changes[-1]['kind'] in ('fall', 'spill'), (fell, T.changes[-3:], L.pos[fell])
    assert L.pos['keys'] == L.pos['jar'] and T.inside['keys'] == 'jar', 'the keys stay in the jar wherever it goes'
    assert any(k == 'thud' for k, _, _ in T.sounds_q); mix = np.zeros((2, int(0.5 * 16000)), np.float32); T.sounds(mix); assert np.abs(mix).max() > 1000 and not T.sounds_q
    # 4. the box: open, the duck appears, lift it (out), squeak, back in, close: hidden again
    L.x, L.y, L.h = 1.0, 5.75, -math.pi / 2
    L.step(0, 0, reach=1.0, grasp=True); assert T.open['box'] and 'duck' not in L.hidden and L.held is None and T.changes[-1]['kind'] == 'open'
    L.step(0, 0, reach=1.0, grasp=True); assert L.held == 'duck' and any(c['kind'] == 'out' and c['thing'] == 'duck' for c in T.changes[-3:])
    L.step(0, 0, reach=1.0, grasp=True); assert T.changes[-1]['kind'] == 'squeak' and any(k == 'squeak' for k, _, _ in T.sounds_q); T.sounds_q = []
    L.step(0, 0, grasp=False); assert L.held is None and T.inside.get('duck') == 'box' and T.changes[-1]['kind'] == 'in'
    L.step(0, 0, reach=1.0); assert not T.open['box'] and 'duck' in L.hidden and T.changes[-1]['kind'] == 'close', (T.open, T.changes[-1])   # a touch at the open box (or the duck in it) shuts the lid
    # 5. blocks: block3 stacked on block2 (on block1); a nudge at the bottom topples the stack
    L.x, L.y, L.h = 2.1, 6.4, -math.pi / 2; L.step(0, 0, reach=1.0, grasp=True); assert L.held == 'block3'
    L.x, L.y, L.h = 1.8, 6.05, -math.pi / 2; L.step(0, 0, grasp=False); assert T.on.get('block3') == 'block2' and abs(T.z['block3'] - 0.24) < 1e-6 and T.changes[-1]['kind'] == 'stack', (T.on, T.changes[-1])
    for k in range(3):                                                        # touches at the stack: the top block comes down, then the rest
        L.step(0, 0, reach=1.0); r = L.reach_now; assert r['thing'] in ('block1', 'block2', 'block3'), r
        if 'block2' not in T.on and 'block3' not in T.on: break
    assert 'block2' not in T.on and 'block3' not in T.on and T.z['block2'] == 0.0 and T.z['block3'] == 0.0 and sum(c['kind'] in ('topple', 'fall') and c['thing'] in ('block2', 'block3') for c in T.changes) >= 2 and any(k in ('clatter', 'thud') for k, _, _ in T.sounds_q), T.changes[-6:]
    T.sounds_q = []
    # 6. water: the bucket fills at the tap, spills when dropped
    L.x, L.y, L.h = 6.9, 6.9, math.pi / 2; L.step(0, 0, reach=1.0, grasp=True); assert L.held == 'bucket'
    L.step(0, 0, reach=1.0, grasp=True); assert T.fill['bucket'] == 1.0 and T.changes[-1]['kind'] == 'fill' and any(k == 'splash' for k, _, _ in T.sounds_q); T.sounds_q = []
    tn = {t[0]: t for t in L.things_now()}; assert tn['bucket'][4][2] > 0.8, 'full: the colour shows water'
    L.step(0, 0, grasp=False); assert T.fill['bucket'] == 0.0 and any(c['kind'] == 'spill' for c in T.changes[-2:]) and T.z['bucket'] == 0.0
    # 7. the music box: lifted from the cupboard, used: it plays for a while
    L.x, L.y, L.h = 7.3, 2.7, math.pi / 2; L.step(0, 0, reach=1.0, grasp=True); assert L.held == 'music', (L.held, L.reach_now)
    L.step(0, 0, reach=1.0, grasp=True); assert T.playing == MUSIC_MOMENTS and T.changes[-1]['kind'] == 'play'
    T.flush(); assert T.playing == MUSIC_MOMENTS - 1 and any(k == 'music' for k, _, _ in T.sounds_q); mix = np.zeros((2, 8000), np.float32); T.sounds(mix); assert np.abs(mix).max() > 500
    L.step(0, 0, grasp=False)
    # 8. the carrier's walk pushes a block on the floor; a block with another on it takes the stack down
    T2 = Home9(4, 'gemini', real='train', ir_width=64, talk=True, family=True); T2.day = 5; T2.circumstances(); T2.driver = 'person'
    T2.x, T2.y, T2.h = 1.8, 6.0, -math.pi / 2; T2.step(0.3, 0); assert T2.pushed and T2.pushed[0] == 'block1' and 'block2' not in T2.t9.on and T2.t9.changes[-1]['by'] == 'carrier', (T2.pushed, T2.t9.changes)
    # 9. the moment's check, the diary, the planner's good, the day log
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L.circ['family_here'] = True; L.hour = 12.0; tk = Talk(net, L, False, listener('train', 'baby9', True), explore=0.0, seed=3); net.new_day(); L.body = tk.body = net.body
    bx, by, _ = L.pos['ball']; L.x, L.y, L.h = bx - 0.4, by, 0.0; L.cmd = (0.0, 0.0, False); L.hand_cmd = (1.0, 1.0, True); tk.hand = L.hand_cmd
    mv, said, p = L._free_step(); m = L.moment(mv, said); ch = m['check']['change']
    assert isinstance(ch, list) and any(c['kind'] == 'lift' and c['thing'] == 'ball' and c['by'] == 'self' for c in ch) and m['check']['state9']['open']['box'] is False, ch
    tk.moment(m); d = net.diary; i = len(d['day']) - 1; assert d['change'][i] and _good(net, i) == 1.0 or i == 0
    L.hand_cmd = (1.0, 0.0, False); mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m); j = len(d['day']) - 1
    assert d['change'][j] and d['change'][j][0]['kind'] == 'drop' and _good(net, j) == 0.0, d['change'][j]
    for _ in range(6):
        mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m)
    cs = L.change_stats(); assert cs['total'] >= 2 and cs['self'] >= 2 and 'lift' in cs['by']['self'] and cs['moments'] >= 8 and 'state' in cs, cs
    assert L.change_stats()['total'] == 0, 'the day log empties the count'
    # 10. the home state carries the things over a restart
    s = home_state(L); L3 = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); home_restore(L3, s)
    assert L3.t9.open == T.open and L3.t9.inside == T.inside and L3.t9.on == T.on and all(abs(L3.t9.z[k] - T.z[k]) < 1e-6 for k in T.z) and ('duck' in L3.hidden) == ('duck' in L.hidden)
    assert all(abs(L3.pos[n][0] - L.pos[n][0]) < 1e-6 for n in HOLD)
    print('test_things9 ok: changes', len(T.changes), 'kinds', sorted({c['kind'] for c in T.changes}))

if __name__ == '__main__': main()
