"""(life 10 step D6) looking down: the eye tilts on the gaze head's command, its own hand and the floor things near the feet come into the
picture (and into 'sees') only when it looks down, carried it looks ahead, the night has a 'gaze' part that copies the tilt where the hand was
at work.
Run: ulimit -v 8000000; PYTHONPATH=../living-net-eval/pylib python3 tests/test_gaze10.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from school.homelife import Home9, TILT_DOWN
    from livingnet.net5 import LivingNet5, Home, BODY
    torch.manual_seed(0); random.seed(0)
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'self'; T = L.t9
    # 1. the hand: not in the level picture, in the picture when it looks down (skin colour at the bottom middle)
    L.x, L.y, L.h = 2.0, 2.0, 0.0; L.lights = [True] * len(L.w.rooms)
    skin = np.array([0.92, 0.72, 0.6]) * 255
    def hand_px(img): return int((np.abs(img[:, 24:40].astype(float) - skin).sum(2) < 60).sum())
    L.driver = 'carrier'; b0, _ = L.render(L.x, L.y, L.h, tilt=0.0); b1, _ = L.render(L.x, L.y, L.h, tilt=0.9); L.driver = 'self'   # without the hand (the carried body has none in the picture)
    img0, _ = L.render(L.x, L.y, L.h, tilt=0.0); img1, _ = L.render(L.x, L.y, L.h, tilt=0.9)
    d0, d1 = hand_px(img0) - hand_px(b0), hand_px(img1) - hand_px(b1); assert abs(d0) <= 2 and d1 > 8, (d0, d1, hand_px(b0), hand_px(b1))
    # 2. a floor thing 0.5 m ahead: visible and 'seen' only when tilted
    T._free('cup'); T.z['cup'] = 0.0; L.pos['cup'] = (2.5, 2.0, L.w.room_of(2.5, 2.0)); t = next(t for t in L.things_now() if t[0] == 'cup')
    L.tilt = 0.0; v0 = L.visible(t); s0 = L.sees(); L.tilt = 0.9; v1 = L.visible(t); s1 = L.sees()
    assert not v0 and v1 and s0 != 'cup' and s1 == 'cup', (v0, v1, s0, s1)
    # 3. the command: tilt_cmd is clipped and used by moment(); carried it looks ahead; the hand record carries it
    L.tilt_cmd = 2.0; m = L.moment((0.0, 0.0, 0.0, 0.0), []); assert abs(L.tilt - TILT_DOWN) < 1e-6 and m['check']['hand']['tilt'] == round(TILT_DOWN, 2), (L.tilt, m['check']['hand'])
    L.driver = 'carrier'; m = L.moment((0.0, 0.0, 0.0, 0.0), []); assert L.tilt == 0.0 and m['check']['hand']['tilt'] == 0.0; L.driver = 'self'
    # 4. the night's gaze part: where the hand worked, the tilt is copied
    net = LivingNet5(8, home=Home(0, 0, 4, 2), seed=1, steps=3, window=6, burn=1, batch=4, carry=True, talk=True, think=False); net.trained = True
    def body(contact=0.0, load=0.0):
        b = [0.0] * BODY; b[11] = 1.0; b[14] = contact; b[15] = load; return b
    r = random.Random(2)
    for day in range(2):
        for i in range(70):
            work = r.random() < 0.3
            net.tick(None, None, None, 12.0, body=body(1.0, 1.0) if work else body(), own=[0.0] * 8, cell=r.choice([0, 1]))
            net.note(said=False, selfdrive=True, tilt=0.8 if work else 0.0)
        net.new_day()
    st = net.sleep(); parts = (st.get('night') or {}).get('parts') or {}; assert 'gaze' in parts, parts
    net.tick(None, None, None, 12.0, body=body(1.0, 1.0), own=[0.0] * 8, cell=0); a = net.act(); print('gaze after a night', a['gaze'], 'parts', parts.get('gaze'))
    print('test_gaze10 PASS')

if __name__ == '__main__': main()
