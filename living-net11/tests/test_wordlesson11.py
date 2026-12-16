"""test_wordlesson11.py (life 11 round U, 16 Dec): the word lesson.
  1. its own hand lifts the keys with a parent near: the parent names them at once ('keys.' ...), kind 'thing', prio 3
  2. a sound of its own with the keys in hand: the parent answers with the name, not more often than every 6 moments
  3. it says 'keys' with the keys in hand: 'yes! keys!' in the praise tone, the moment is marked praised, the plain say-back is dropped
  4. nobody's business: carried, nobody near, the family out, an empty hand; the cap of 40 a day; a new day resets
  5. the ledger counts named / answered / praised per day and prints the row
  6. the battery part exists and returns the contrast rows on a fresh self (2 trials, 6 moments)
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_wordlesson11.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from school.homelife import Home9

def home():
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L._day0 = 0; L.alone_every = 7; return L

def setup(L, day=20):
    for d in range(day, day + 8):
        L.day = d; L.alone_day = False; L.circumstances()
        if L.circ['family_here']: break
    assert L.circ['family_here']
    L.hour = 14.0; L.driver = 'self'; L.alone_now = False; L.cmd = (0.0, 0.0, 0.0); L.lights = [True] * len(L.w.rooms); L._lights_prev = list(L.lights)
    r = L.w.room_of(L.x, L.y); L.person = tuple(L.STAND[r][:2]); L.sp9.q.clear(); L.name_p = 0.0
    if L.r9 is not None: L.r9.p = 0.0
    return r

def hold(L, thing):
    L.held = thing; L.pos[thing] = (L.x, L.y, L.w.room_of(L.x, L.y))

def quiet(L, k=1):
    for _ in range(k): L.babbling = False; L.robot_said = None; L.moment((0.0, 0.0, 0.0, 0.0))

def main():
    # 1. child-led naming
    L = home(); r = setup(L); assert L.person_near()
    hold(L, 'keys'); m = L.moment((0.0, 0.0, 0.0, 0.0))
    ev = m['check']['events']; assert any(e.startswith('word lesson: the parent names the keys') for e in ev), ev
    u = [x for x in L.sp9.q if x['kind'] == 'thing' and 'keys' in x['text']]; assert u and u[0]['prio'] == 3, [(x['kind'], x['text']) for x in L.sp9.q]
    assert L.wl['named'] == 1 and m['praised'] is False
    m = L.moment((0.0, 0.0, 0.0, 0.0)); assert not any('word lesson' in e for e in m['check']['events']), 'still in hand: no second naming'
    print('1. named at the lift, once')

    # 2. answering its voice
    L.sp9.q.clear(); quiet(L, 6); L.babbling = True; L.robot_said = None; m = L.moment((0.0, 0.0, 0.0, 0.0))
    assert any('word lesson: answers its sound with the name' in e for e in m['check']['events']), m['check']['events']
    assert any(x['kind'] == 'thing' and 'keys' in x['text'] for x in L.sp9.q); assert L.wl['answered'] == 1
    L.babbling = True; m = L.moment((0.0, 0.0, 0.0, 0.0)); assert not any('word lesson' in e for e in m['check']['events']), 'cooldown'
    quiet(L, 6); L.babbling = True; m = L.moment((0.0, 0.0, 0.0, 0.0)); assert L.wl['answered'] == 2
    print('2. its sound answered with the name, with a cooldown')

    # 3. praise
    L.sp9.q.clear(); quiet(L, 6); L.robot_said = 'keys'; L.reply = 'keys'; L.babbling = True; m = L.moment((0.0, 0.0, 0.0, 0.0))
    assert m['praised'] is True and any('yes! keys!' in e for e in m['check']['events']), (m['praised'], m['check']['events'])
    assert any(x['kind'] == 'praise' and x['text'].startswith('yes! keys') for x in L.sp9.q), [(x['kind'], x['text']) for x in L.sp9.q]
    assert L.wl['praised'] == 1; L.robot_said = None; L.babbling = False; m = L.moment((0.0, 0.0, 0.0, 0.0)); assert m['praised'] is False, 'one moment long (talk.py clears robot_said each tick)'
    L.robot_said = 'ball'; m = L.moment((0.0, 0.0, 0.0, 0.0)); assert L.wl['praised'] == 1, 'another word is not the keys'
    print('3. the word in its hand praised, one moment long')

    # 4. nobody's business
    L = home(); r = setup(L); L.driver = 'carrier'; hold(L, 'keys'); m = L.moment((0.0, 0.0, 0.0, 0.0)); assert L.wl == L._wl0() or L.wl['named'] == 0
    L.driver = 'self'; L.person = None; L.wl = L._wl0(); m = L.moment((0.0, 0.0, 0.0, 0.0)); assert L.wl['named'] == 0, 'nobody near'
    L.person = tuple(L.STAND[r][:2]); L.circ['family_here'] = False; L.wl = L._wl0(); m = L.moment((0.0, 0.0, 0.0, 0.0)); assert L.wl['named'] == 0, 'family out'
    L.circ['family_here'] = True; L.held = None; L.wl = L._wl0(); L.babbling = True; m = L.moment((0.0, 0.0, 0.0, 0.0)); assert L.wl['answered'] == 0, 'empty hand'
    hold(L, 'ball'); L.wl = L._wl0(); L.wl['named'] = 40; m = L.moment((0.0, 0.0, 0.0, 0.0)); assert L.wl['named'] == 40, 'the cap'
    L.day += 1; L.circumstances(); assert L.wl == L._wl0()
    print('4. carried, nobody near, family out, empty hand, the cap, a new day')

    # 5. the ledger
    from school.ledger10 import ledger_day, lines
    world = {'rooms': [{'x': 0, 'y': 0, 'x1': 4, 'y1': 4}], 'things': [{'name': 'cup', 'x': 1.0, 'y': 1.0, 'movable': True}]}
    def fr(ev): return {'x': 2.0, 'y': 2.0, 'h': 0.0, 'driver': 'self', 'hand': {'held': None, 'reach': 0.0, 'contact': False, 'posture': 1.0}, 'events': ev, 'sees': None, 'things': {'cup': [1.0, 1.0, False]}, 'alone': False, 'lights': [True]}
    frames = [fr([]), fr(['word lesson: the parent names the keys in its hand - "keys."']), fr(['word lesson: answers its sound with the name - "keys. the keys."']), fr(['word lesson: it said "keys" with the keys in its hand - "yes! keys!"']), fr([])]
    D = ledger_day({'episodes': [{'frames': frames, 'world': world}], 'world': world, 'age_days': 21})
    assert D['wordLesson'] == {'named': 1, 'answered': 1, 'praised': 1}, D['wordLesson']
    assert any('word lesson: named in its hand 1, answered its sound 1, praised the word 1' in s for s in lines(D)), lines(D)
    print('5. ledger: the word lesson per day')

    # 6. the battery part on a fresh self
    import torch
    from school.tests11 import name_held_tests
    from school.tests9 import _fresh
    from school.homelife import WORDS
    net = _fresh(type('N', (), {'V': len(WORDS), 'yes_word': None, 'no_word': None})(), 'baby9')
    R = name_held_tests(net, None, 'gemini', trials=1, n=4, world='baby9')
    for k in ('nameHeldHit', 'nameHeldOther', 'nameHeldAlone', 'nameHeldContrast', 'nameHeldSocial', 'nameHeldKeys', 'nameHeldKeysRate'):
        assert k in R, (k, R)
    assert R['nameHeldWords'] == ['keys', 'ball', 'duck'] and R['nameHeldChance'] == 0.0
    print('6. battery part nameHeld:', {k: R[k] for k in ('nameHeldHit', 'nameHeldOther', 'nameHeldAlone', 'nameHeldContrast')})
    print('WORDLESSON11 OK')

if __name__ == '__main__':
    main()
