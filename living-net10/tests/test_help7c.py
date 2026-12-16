"""(7C) help places: a shut door blocks its own driving and opens on a call with a person near; the ball rolls under the sofa and a call
at the sofa brings it back; the carrier fetches it too; the situation names them."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from school import homelife as HL

def main():
    h = HL.HomeLife(seed=5, talk=True, world=HL.BABY7_WORLD); h.day = 20; h.circumstances(); h.circ['family_here'] = True; h.circ['keep_p'] = 1.0; h.circ['delay'] = (2, 2); h.listening = 1.0
    h.hour = 12.0; h.lights = [True] * len(h.w.rooms); h.driver = 'self'
    # 1. a shut door blocks it
    i = 0; a, b, (px, py) = h.w.doors[i]; h.shut = {i}
    ra = h.w.rooms[a]['rect']; h.x, h.y = px - 1.0 * (1 if abs(px - (ra[0] + ra[2]) / 2) > 1 else 0) - (0 if abs(px - (ra[0] + ra[2]) / 2) > 1 else 0), py
    h.x, h.y = px, py; h.h = 0.0                                               # at the door point
    # push through in the direction of room b
    cb = ((h.w.rooms[b]['rect'][0] + h.w.rooms[b]['rect'][2]) / 2, (h.w.rooms[b]['rect'][1] + h.w.rooms[b]['rect'][3]) / 2)
    h.x, h.y = px - 0.4 * math.copysign(1, cb[0] - px) if abs(cb[0] - px) > abs(cb[1] - py) else px, py - 0.4 * math.copysign(1, cb[1] - py) if abs(cb[1] - py) >= abs(cb[0] - px) else py
    h.h = math.atan2(py - h.y, px - h.x); x0, y0 = h.x, h.y
    mv, _ = h.step(0.5, 0.0); assert mv < 0.3, ('it passed the shut door', mv)
    h.shut = set(); h.x, h.y = x0, y0; mv2, _ = h.step(0.5, 0.0); assert mv2 > mv, 'the open door must let it pass'
    print('shut door blocks: moved', round(mv, 2), 'open:', round(mv2, 2))
    # 2. a call at the shut door with a person near: 'yes', then the door opens
    h.shut = {i}; h.x, h.y = x0, y0; h.person = (x0 - 0.3, y0); h.called_for = None; h.answer_q = None; h.events = []; h.cmd = (0.0, 0.0, False)
    h.hear_robot(None, loud=True); assert h.called_for == 'door', h.events
    said = [h._free_step()[1] for _ in range(5)]; print('door answer', said)
    assert not h.shut and any(('door', 0) in s for s in said) and h.help_stats['doorOpened'] == 1
    # 3. the ball rolls under the sofa; a call at the sofa brings it back
    sf = next(t for t in h.things_now() if t[0] == 'sofa'); h.move_thing('ball', sf[2] - 1.0, sf[3]); h.x, h.y = sf[2] - 1.5, sf[3]; h.h = 0.0
    for _ in range(6):
        h.step(0.3, 0.0); h._roll()
        if h.stuck == 'ball': break
    assert h.stuck == 'ball' and 'ball' in h.hidden, (h.stuck, h.pos['ball'])
    h.x, h.y = sf[2] - 1.0, sf[3]; h.person = (h.x - 0.3, h.y); h.events = []; h.hear_robot(None, loud=True); assert h.called_for == 'ball', h.events
    said = [h._free_step()[1] for _ in range(5)]; print('ball answer', said)
    assert h.stuck is None and 'ball' not in h.hidden and any(('ball', 0) in s for s in said)
    # 4. far away nobody hears; the carrier fetches it later
    h.move_thing('ball', sf[2], sf[3], hide=True); h.stuck = 'ball'; h.person = None; h.events = []; h.hear_robot(None, loud=True); assert h.called_for is None and h.stuck == 'ball'
    assert h.fetch_ball('carrier') and h.stuck is None
    s = h.situation(); assert 'door' in s and 'stuck' in s; print('situation', s)
    # 5. a whole day in baby7 with a shut door runs
    h2 = HL.HomeLife(seed=6, talk=True, world=HL.BABY7_WORLD); h2._day0 = 0; h2.day = 10; h2.cmd = (0.2, 5.0, False); n = 0
    h2.circumstances(); h2.shut = {1}
    for m in h2.live_day(): n += 1
    print('day moments', n, 'help', h2.help_stats)
    print('help7c ok')

if __name__ == '__main__': main()
