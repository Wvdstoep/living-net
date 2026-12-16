"""(7C) the person near or far, the call answered only when near, alone stretches, the situation of a decision."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from school import homelife as HL

def main():
    h = HL.HomeLife(seed=3, talk=True); h.day = 20; h.circumstances(); h.circ['broken'] = set(); h.circ['family_here'] = True; h.circ['keep_p'] = 1.0; h.circ['delay'] = (2, 2); h.circ['teach_p'] = 0.0   # (audit 13 Dec) this checks the plain answer; the 'no' with the switch in reach has its own test (test_teach8)
    h.hour = 21.0; h.lights = [False] * len(h.w.rooms); h.x, h.y, h.h = 2.0, 2.0, 0.0; r = h.w.room_of(h.x, h.y)
    # 1. near or far
    h.driver = 'carrier'; assert h.person_near()
    h.driver = 'self'; h.person = (h.x + 0.5, h.y); assert h.person_near()
    far = [i for i in range(len(h.w.rooms)) if i != r and len(h.w.path(r, i)) > 1]; assert far, 'no far room in this world'
    h.person = tuple(h.STAND[far[0]][:2]); assert not h.person_near(), 'a room two doors away must be far'
    h.person = None; assert not h.person_near()
    h.person = (h.x + 0.5, h.y); h.circ['family_here'] = False; assert not h.person_near(); h.circ['family_here'] = True
    print('near / far ok')
    # 2. a call far away is lost
    h.person = tuple(h.STAND[far[0]][:2]); h.events = []; h.called = False; assert h.dark_here()
    h.hear_robot(None, loud=True); assert not h.called and any('nobody near' in e for e in h.events) and h.lost_calls == 1, h.events
    # 3. a call near is answered: 'yes', then the light after the delay
    h.person = (h.x + 0.5, h.y); h.events = []; h.cmd = (0.0, 0.0, False); h.hear_robot(None, loud=True); assert h.called, h.events
    said = []
    for k in range(6):
        mv, s, p = h._free_step(); said.append(s)
    print('answer sequence', said)
    assert ('yes', 0) in said[0] and h.lights[r] and any(('light', 0) in s for s in said) and h.call_stats['answered'] >= 1
    # 4. an alone stretch: the person goes, it moves on its own commands, the person is back
    h.lights = [False] * len(h.w.rooms); h.alone_len = 12; h.cmd = (0.3, 10.0, False); h.events = []; outs = list(h.alone(12))
    assert len(outs) == 13 and h.alone_stats['moments'] == 12 and h.driver == 'carrier' and not h.alone_now and h.person is None
    assert h.alone_stats['moved'] >= 6, h.alone_stats
    print('alone stats', h.alone_stats)
    # 5. the situation
    s = h.situation(); assert {'dark', 'dSw', 'dead', 'near', 'free', 'alone'} <= set(s), s; print('situation', s)
    # 6. a whole day with alone stretches runs (sim world), and an alone day
    for alone_day in (False, True):
        h2 = HL.HomeLife(seed=4, talk=True); h2.alone_len = 20; h2.alone_day = alone_day; h2.cmd = (0.2, 5.0, False); n = 0; al = 0
        for m in h2.live_day():
            n += 1; al += int(m['check']['driver'] == 'self' and h2.alone_now)
        print('day', 'alone day' if alone_day else 'with a stretch', 'moments', n, 'alone moments', h2.alone_stats['moments'])
        assert h2.alone_stats['moments'] == (60 if alone_day else 20)
    print('alone7c ok')

if __name__ == '__main__': main()
