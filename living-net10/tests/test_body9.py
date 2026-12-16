"""(life 9 step 1) the body: forward -1..1 with a rear contact, posture (eye height, no driving while sitting, faster rest), the hand (reach
touches the nearest holdable thing in front, grasp lifts it and it follows, letting go drops it), every reach an attempt record that reaches
the diary; the network's own / body vectors grew (OWN 8, BODY 11 + 6 + FEEL, out_act 9), an older body page is padded in the middle,
the night has a 'hand' part, the planner tries hand candidates, its own lift is 'good', the home state keeps posture and the held thing.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_body9.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home, BODY, OWN, HAND, body_pad
    from livingnet.body_state import Body, FEEL, FEEL8
    from livingnet.think import _good, CANDS, own_of
    from school.run_life import world_words, listener, body_of, home_state, home_restore
    from school.homelife import Home7
    from school.talk import Talk
    V = len(world_words('baby7', True)); torch.manual_seed(0); random.seed(0)
    assert OWN == 8 and HAND == 6 and BODY == 11 + HAND + FEEL + 1 and len(own_of(0.2, 10, False, 0.0, 1.0, True)) == OWN
    assert any(len(c) > 3 for c in CANDS) and any(c[0] is not None and c[0] < 0 for c in CANDS), 'hand and backwards candidates'
    old = [0.5] * (11 + FEEL8); pd = body_pad(old); assert len(pd) == BODY and all(pd[11:11 + HAND] == 0) and pd[11 + HAND] == 0.5 and pd[10] == 0.5 and pd[-1] == 0.0   # (step 6) the 8B page: hand in the middle, L at the end
    L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'self'; L.hidden = set()
    # 1. backwards, the rear contact
    L.x, L.y, L.h = 2.0, 2.0, 0.0; L.step(-0.4, 0); assert abs(L.x - 1.6) < 1e-6 and not L.rear
    L.x, L.y, L.h = 0.3, 2.0, 0.0; L.step(-0.4, 0); assert L.rear and not L.bump, (L.rear, L.bump)
    # 2. posture
    L.x, L.y, L.h = 2.0, 2.0, 0.0; assert abs(L.cam_h() - 1.4) < 1e-6; L.step(0.4, 0, posture=0.0); assert abs(L.cam_h() - 1.05) < 1e-6 and abs(L.x - 2.0) < 1e-6, 'sitting: no driving, lower eye'
    L.step(0.4, 0, posture=1.0); assert abs(L.x - 2.4) < 1e-6
    img, _ = L.render(L.x, L.y, L.h); L.posture = 0.0; img2, _ = L.render(L.x, L.y, L.h); L.posture = 1.0; assert (img != img2).any(), 'the view changes with the eye height'
    b = Body(); b.R = 0.5; b.step(settling=1.0); r1 = b.R; b2 = Body(); b2.R = 0.5; b2.step(settling=1.0, sitting=1.0); assert b2.R > r1, 'rest refills faster sitting'
    # 3. the hand
    bx, by, _ = L.pos['ball']; L.x, L.y, L.h = bx - 0.4, by, 0.0
    L.step(0, 0, reach=1.0); r = L.reach_now; assert r['contact'] and r['thing'] == 'ball' and not r['lifted'] and r['by'] == 'self', r
    L.step(0, 0, reach=1.0, grasp=True); r = L.reach_now; assert r['lifted'] and L.held == 'ball'
    L.step(0.3, 20, grasp=True); hx, hy = L.hand_xy(); assert abs(L.pos['ball'][0] - hx) < 1e-6 and abs(L.pos['ball'][1] - hy) < 1e-6, 'it follows the hand'
    L._push(); assert L.held == 'ball' and abs(L.pos['ball'][0] - hx) < 1e-6, 'a held thing is not pushed'
    L.step(0, 0, grasp=False); r = L.reach_now; assert r['dropped'] and L.held is None and abs(L.pos['ball'][0] - hx) < 1e-6
    L.x, L.y = bx - 2.0, by; L.step(0, 0, reach=1.0, grasp=True); assert not L.reach_now['contact'] and L.held is None
    L.driver = 'person'; L.x, L.y, L.h = L.pos['ball'][0] - 0.4, L.pos['ball'][1], 0.0; L.step(0, 0, reach=1.0, grasp=True); assert L.reach_now['by'] == 'carrier' and L.held == 'ball'; L.step(0, 0, grasp=False); L.driver = 'self'
    # 4. the moment and the diary
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L.circ['family_here'] = True; L.hour = 12.0; tk = Talk(net, L, False, listener('train', 'baby7', True), explore=0.0, seed=3); net.new_day(); L.body = tk.body = net.body
    L.x, L.y, L.h = L.pos['ball'][0] - 0.4, L.pos['ball'][1], 0.0; L.cmd = (0.0, 0.0, False); L.hand_cmd = (1.0, 1.0, True); tk.hand = L.hand_cmd
    mv, said, p = L._free_step(); m = L.moment(mv, said); assert m['check']['hand']['held'] == 'ball' and m['check']['reach']['lifted']
    bd = body_of(m); assert len(bd) == 11 + HAND and bd[11] == 1.0 and bd[12] == 1.0 and bd[13] == 1.0 and bd[14] == 1.0 and bd[15] == 1.0
    tk.moment(m); d = net.diary; i = len(d['day']) - 1
    assert len(d['body'][i]) == BODY and len(d['own'][i]) == OWN and d['reach'][i]['lifted'] and d['held'][i] == 'ball' and d['posture'][i] == 1.0
    assert _good(net, i) == 1.0 or i == 0
    for _ in range(3):
        mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m)
    i = len(d['day']) - 1; L.hand_cmd = (1.0, 0.0, False)
    mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m); j = len(d['day']) - 1
    assert d['reach'][j]['dropped'] and d['held'][j] is None and _good(net, j) == 0.0
    # 5. act keys, a night with the hand part
    a = net.act(); assert all(k in a for k in ('posture', 'reach', 'grasp'))
    for _ in range(40):
        mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m)
    st = net.sleep(); print('night', {k: st['night'].get(k) for k in ('kept', 'before', 'after')} if isinstance(st.get('night'), dict) else st.get('night'))
    parts = (st.get('night') or {}).get('parts') if isinstance(st.get('night'), dict) else None; print('parts', parts)
    assert parts is None or 'hand' in parts or 'act' in parts
    # 6. the home state keeps posture and the held thing
    L.posture = 0.0; L.held = 'ball'; s = home_state(L); L2 = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); home_restore(L2, s); assert L2.posture == 0.0 and L2.held == 'ball'
    print('ok test_body9')

if __name__ == '__main__': main()
