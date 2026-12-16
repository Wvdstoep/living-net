"""(life 9, 14 Dec, the user) the light is learned from dark and bright as the self senses them; the switch's own record gives no feeling and no credit."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from livingnet.body_state import events_of

class Home: pass

def moment(lit, move=0.0):
    return {'check': {'driver': 'self', 'lit': lit}, 'move': [move, 0.0], 'ears': np.zeros(160, np.float32), 'words': []}

def main():
    h = Home(); h.cmd = (0.0, 0.0, True)
    # 1. a press that met the switch, lamp flipped, room barely changed (0.88 -> 1.0): only the small click feeling (0.3), no blocked
    h.last_press = (0, 1, True); e = events_of(moment(1.0), None, h, 0.88, 0.0, {})
    assert e['progress'] == 0.3 and e['blocked'] == 0.0, e
    # 2. the same press that switched the light OFF (1.0 -> 0.88): no feeling from the switch either
    h.last_press = (0, 1, True); e = events_of(moment(0.88), None, h, 1.0, 0.0, {})
    assert e['progress'] == 0.3 and e['blocked'] == 0.0, e
    # 3. a press the record calls failed: not felt as blocked by itself
    h.last_press = (0, 1, False); e = events_of(moment(0.1), None, h, 0.1, 0.0, {})
    assert e['blocked'] == 0.0 and e['progress'] == 0.3, e                                  # the click is felt, the dark stays
    # 3b. a press at the wall (no switch under its hand: no record): nothing felt beyond the effort
    h.last_press = None; e = events_of(moment(0.1), None, h, 0.1, 0.0, {}); assert e['progress'] == 0.0 and e['blocked'] == 0.0, e
    # 4. the light it senses coming (dark 0.1 -> bright 0.9) IS progress, whoever brought it, press record or none
    h.last_press = None; e = events_of(moment(0.9), None, h, 0.1, 0.0, {})
    assert e['progress'] == 1.0, e
    # 5. pushing forward and not moving is still blocked (the body), a call in the dark nobody answered still 0.5
    h.cmd = (0.4, 0.0, False); e = events_of(moment(0.1), None, h, 0.1, 0.0, {}); assert e['blocked'] == 1.0, e
    h.cmd = (0.0, 0.0, False); e = events_of(moment(0.1), {'said': True}, h, 0.1, 0.0, {}); assert e['blocked'] == 0.5, e
    print('light by sight: OK (the click under its hand is 0.3 whatever the lamp did; the light itself only by sight)')

if __name__ == '__main__': main()
