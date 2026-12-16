"""(life 10 step A3 / H h3) the ledger's hand rows on synthetic frames: pickups by source (direct / plan / explore), verified opportunities
(hand free, a holdable thing in the cone) and the share that ends in a pickup, empty reaches, releases placed vs floor, the family's presence
per moment from the person's place; then the rows on a real 9B day.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_ledger10.py"""
import sys, os, math, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from school.ledger10 import ledger_day, ledger_life, lines, pickup_source

def main():
    world = {'rooms': [{'x': 0, 'y': 0, 'x1': 4, 'y1': 4}, {'x': 4, 'y': 0, 'x1': 8, 'y1': 4}],
             'things': [{'name': 'cup', 'x': 1.0, 'y': 1.0, 'movable': True}, {'name': 'ball', 'x': 6.0, 'y': 1.0, 'movable': True}, {'name': 'table', 'x': 2.0, 'y': 3.0, 'movable': False}]}
    fr = []
    def F(x, y, h, drv='self', held=None, reach=0.0, contact=False, change=None, dec=None, person=None, alone=False, things=None):
        f = {'x': x, 'y': y, 'h': h, 'driver': drv, 'hand': {'held': held, 'reach': reach, 'contact': contact, 'posture': 1.0}, 'events': [], 'sees': None,
             'things': things or {'cup': [1.0, 1.0, False], 'ball': [6.0, 1.0, False]}, 'alone': alone}
        if change: f['life9'] = {'change': change}
        if dec: f['dec'] = dec
        if person: f['person'] = person
        return f
    far = (3.0, 3.0, 0.0)
    # 25 moments far from everything, the person 3 m away in the same room; 5 carried
    for i in range(25): fr.append(F(*far, person=[0.5, 3.0]))
    for i in range(5): fr.append(F(*far, drv='carried'))
    # opportunity 1: the cup in the cone (0.3 m ahead), 3 moments, then a try-out lift (explore)
    for i in range(2): fr.append(F(0.7, 1.0, 0.0, person=[7.0, 1.0]))
    fr.append(F(0.7, 1.0, 0.0, person=[7.0, 1.0], dec={'handTry': True, 'plan': {'wish': [0, 0, False, 1.0, 0.0, False]}}))   # (R1) the frame that DECIDES the lift carries the try-out
    fr.append(F(0.7, 1.0, 0.0, reach=1.0, contact=True, held='cup', change=[{'thing': 'cup', 'kind': 'lift', 'by': 'self'}], dec={'handTry': False, 'plan': {'wish': [0, 0, False, 1.0, 0.0, False]}}, person=[7.0, 1.0]))
    for i in range(4): fr.append(F(0.7, 1.0, 0.0, held='cup', person=[7.0, 1.0]))
    fr.append(F(0.7, 1.0, 0.0, change=[{'thing': 'cup', 'kind': 'put', 'by': 'self'}], person=[7.0, 1.0]))        # placed onto the table
    # away for a while (the next opportunity must be a new episode)
    for i in range(25): fr.append(F(*far, person=[7.0, 1.0], alone=True))                                       # 'alone' flag, the person in the other room
    # opportunity 2: the ball in the cone, planned lift
    fr.append(F(5.6, 1.0, 0.0, alone=True, person=[5.0, 1.0]))                                                  # 'alone', the person 0.6 m away
    fr.append(F(5.6, 1.0, 0.0, alone=True, person=[5.0, 1.0], dec={'handTry': False, 'plan': {'wish': [0, 0, False, 1.0, 1.0, True]}}))   # (R1) the planner's wish decides the lift here
    fr.append(F(5.6, 1.0, 0.0, reach=1.0, contact=True, held='ball', change=[{'thing': 'ball', 'kind': 'lift', 'by': 'self'}], dec={'handTry': True}))   # this frame's own dec is the NEXT decision: it must not colour the lift
    fr.append(F(5.6, 1.0, 0.0, change=[{'thing': 'ball', 'kind': 'drop', 'by': 'self'}]))                        # to the floor
    for i in range(25): fr.append(F(*far))
    # opportunity 3: the cup in the cone, no pickup, two empty reaches
    for i in range(2): fr.append(F(0.7, 1.0, 0.0, reach=1.0, contact=False))
    for i in range(24): fr.append(F(*far))
    fr.append(F(*far, dec={'handTry': False, 'plan': {'wish': [0, 0, False, 1.0, 0.0, False]}}))                # a direct decision from far away ...
    # (R1) ... and a lift with no eligible episode (the pose before it was 2.8 m from the cup): counted apart, not an opportunity of its own
    fr.append(F(0.3, 1.0, 0.0, reach=1.0, contact=True, held='cup', change=[{'thing': 'cup', 'kind': 'lift', 'by': 'self'}]))
    L = ledger_day({'episodes': [{'frames': fr}], 'world': world}); L['day'] = 3
    print('\n'.join(lines(L)))
    assert L['pickups'] == {'direct': 1, 'raw': 0, 'retained': 0, 'plan': 1, 'explore': 1, 'unknown': 0}, L['pickups']
    assert L['things']['cup']['liftsBy'] == {'direct': 1, 'raw': 0, 'retained': 0, 'plan': 0, 'explore': 1, 'unknown': 0} and L['things']['ball']['liftsBy']['plan'] == 1
    o = L['opportunities']; assert o['episodes'] == 4 and o['withPickup'] == 3 and o['moments'] == 3 + 3 + 2 + 1 and o['share'] == 0.75, o   # (S1) judged at the instant before contact: the last lift's body had come within reach, so it is a chance (one moment) with a pickup   # (R1) judged on the pose before each action; the far lift is no episode
    assert L['liftsOutsideCone'] == 0, L['liftsOutsideCone']
    assert L['releasesBy'] == {'explore': 1, 'own': 0, 'plan': 0, 'retained': 0, 'unknown': 1} and L['releasesLanding'] == {'in': 0, 'on': 1, 'given': 0, 'floor': 1}, (L['releasesBy'], L['releasesLanding'])   # (S1) the ball's drop follows the lift frame whose next decision was a try-out; the cup's put has no deciding frame
    assert L['emptyReaches'] == 2 and L['releasesPlaced'] == 1 and L['releasesFloor'] == 1 and L['directShare'] == round(1 / 3, 3), (L['emptyReaches'], L['releasesPlaced'], L['releasesFloor'])
    q = L['presence']; assert q['personKnown'] == 25 + 5 + 3 + 1 + 4 + 1 + 25 + 2 and q['near'] == 5 + 2 and q['sameRoom'] == 25 + 5 + 2 and q['aloneWithPersonInRoom'] == 2 and q['aloneWithPersonNear'] == 2, q
    assert pickup_source({}, prev={'driver': 'self', 'exe': {'hand': [1.0, 1.0, True]}, 'act': {'reach': 0.1}, 'dec': {'plan': {'wish': [0, 0, False, 1, 0, False]}}}) == 'explore', 'older frames: a try-out by its 1.0 reach'
    assert pickup_source({'dec': {'handTry': True}}) == 'unknown' and pickup_source({}, prev={'driver': 'carried', 'dec': {'handTry': True}}) == 'unknown', 'no deciding frame: unknown'
    LL = ledger_life([L]); assert LL['hand']['week1']['direct'] == 1 and LL['hand']['week1']['share'] == 0.75 and LL['hand']['week1']['landOn'] == 1, LL['hand']
    # (S1) the new classes on life-10 style frames: the try-out, a kept intention, the net's own hand unchanged, the planner's hand
    dec_ = lambda **k: {'driver': 'self', 'exe': {'hand': [1.0, 0.9, True]}, 'dec': dict({'handTry': False, 'plan': {'wish': [0, 0, False, 1.0, 0.9, True]}}, **k)}
    assert pickup_source({}, prev=dec_(handTry=True)) == 'explore'
    assert pickup_source({}, prev=dec_(intent={'won': True}, handRaw=[0.2, 0.1, False])) == 'retained'
    assert pickup_source({}, prev=dec_(handRaw=[1.0, 0.9, True])) == 'raw'
    assert pickup_source({}, prev=dec_(handRaw=[0.2, 0.1, False])) == 'plan', pickup_source({}, prev=dec_(handRaw=[0.2, 0.1, False]))
    from school.ledger10 import release_source
    assert release_source(dec_(handTry=True)) == 'explore' and release_source(dec_(handRaw=[0.5, 0.0, False])) == 'own' and release_source(dec_(handRaw=[0.5, 0.0, True])) == 'plan' and release_source(dec_(intent={'won': True}, handRaw=[0.5, 0.0, True])) == 'retained' and release_source(None) == 'unknown'
    # (S1) the light game: 5 toggles by itself 2 moments apart, then one far later
    fl = [F(*far) for _ in range(30)]
    for j in (2, 4, 6, 8, 10, 25): fl[j]['life9'] = {'lamp': {'room': 0, 'on': bool(j % 4), 'by': 'self'}}
    Lf = ledger_day({'episodes': [{'frames': fl}], 'world': world}); assert Lf['switchRunMax'] == 5 and Lf['lightsBySelf'] == 6, (Lf['switchRunMax'], Lf['lightsBySelf'])
    # a real 9B day, if there is one on this machine
    fs = sorted(glob.glob('/app/workspace/living-net-eval/viewer/data/live/curriculum_life9b/day-03[0-9].json'))
    if fs:
        doc = json.load(open(fs[-1])); R = ledger_day(doc); R['day'] = doc.get('age_days')
        print('9B', fs[-1].split('/')[-1], 'pickups', R['pickups'], 'opportunities', R['opportunities'], 'emptyReaches', R['emptyReaches'], 'releases', R['releasesPlaced'], R['releasesFloor'], 'presence', R['presence'], 'alone', R['alone'])
    print('test_ledger10 PASS')

if __name__ == '__main__': main()
