"""(life 9 step 7) the test days of life 9: every key present with the smallest sizes; the controls run on the same starts; a stationary
agent scores no returns; ties and no movement are reported as such; the scripted hand produces every kind of change; the day-60 rule
gives a verdict. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_tests9.py"""
import sys, os, random, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from school.run_life import world_words
    from school import tests9 as T9
    torch.manual_seed(0); random.seed(0); np.random.seed(0)
    V = len(world_words('baby9', True))
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True; net.feel_plan = True
    world = 'baby7'                                                        # the cached listener of the other tests (the words it judges are the same training speakers)
    th = T9.things_battery('gemini', trials=2, n=10); print('things', th)   # two homes: the scripted topple is seed-sensitive (noted in LIFE9-BUILD step 8)
    assert not th['thMissing'] and th['thRecorded'] and th['thChangesRandPerHour'] >= 0.0, th
    fh = T9.free_hour_tests(net, 'gemini', 'gemini', pairs=1, n=10, world=world); print('free hour', {k: v for k, v in fh.items() if not isinstance(v, dict)})
    for k in ('fhThings', 'fhVisits', 'fhSwitches', 'fhReturns', 'fhChanges', 'fhMoved', 'fhOwn', 'fhNoMove'): assert k in fh and k + 'Rand' in fh and k + 'Still' in fh and k + 'Near' in fh and k + 'Fresh' in fh and k + 'Nofeel' in fh, k
    assert fh['fhReturnsStill'] == 0.0 and fh['fhMovedStill'] == 0.0 and fh['fhNoMoveStill'] == 1.0 and fh['fhStarts'] == 2
    ch = T9.choice_hour_tests(net, 'gemini', 'gemini', chosen=fh.get('fhTop'), pairs=1, n=10, world=world, controls=('rand', 'still')); print('choice hour', ch)
    for k in ('chThing', 'chRelief', 'chNone', 'chAtThing', 'chNoMove'): assert k in ch and k + 'Rand' in ch and k + 'Still' in ch, k
    assert abs(ch['chThing'] + ch['chRelief'] + ch['chNone'] - 1.0) < 1e-6 and ch['chStarts'] == 4 and ch['chChosen']
    bd = T9.body_tests(net, 'gemini', 'gemini', pairs=1, world=world, controls=('rand',)); print('body', bd)
    for k in ('bdCorner', 'bdCornerBumped', 'bdLid', 'bdLidTouch', 'bdSitTired', 'bdSitHungry', 'bdFedHungry'): assert k in bd and k + 'Rand' in bd, k
    tt = T9.talk_tests(net, 'gemini', 'gemini', trials=1, n=16, world=world); print('talk', tt)
    assert 'ttSaid' in tt and 'ttPauseShare' in tt and ('whoAcc' in tt or 'whoError' in tt), tt
    # the rule
    mk = lambda day, own, top, **kw: {**dict(day=day, fhOwn=own, fhTop=top, fhOwnRand=0.2, fhOwnNear=0.3, fhOwnFresh=0.2, fhOwnNofeel=0.2, fhReturnsStill=0.0, chThing=0.6, chThingRand=0.3, chThingNear=0.4, chChosen=top, chFrozen=True), **kw}
    j = T9.judge9([mk(44, 0.5, 'cup'), mk(48, 0.6, 'cup'), mk(60, 0.5, 'cup')]); assert j['chosen'] == 'cup' and j['verdict'] == 'success', j
    j = T9.judge9([mk(44, 0.5, 'cup'), mk(60, 0.5, 'cup', fhOwnNofeel=0.5)]); assert j['verdict'] == 'null', j
    j = T9.judge9([mk(44, 0.5, 'cup')]); assert j['verdict'] == 'pending'
    j = T9.judge9([mk(44, 0.5, 'duck'), mk(48, 0.6, 'duck'), mk(60, 0.5, 'cup')]); assert j['verdict'] == 'insufficient', j   # (brief) another thing tested than the one preferred
    j = T9.judge9([mk(60, 0.5, 'cup')]); assert j['verdict'] == 'insufficient', j                                          # no earlier preference
    j = T9.judge9([mk(44, 0.5, 'cup'), mk(60, 0.5, 'cup', fhOwnFresh=None)]); assert j['verdict'] == 'insufficient', j     # a control missing
    assert 'fhOwnAll' in fh and 'fhTrials' in fh and 'chSeen' in ch and 'chTrialsRand' in ch and ch['chThingStill'] == 0.0, (ch['chThingStill'], ch.get('chSeenStill'))   # (brief) a stationary agent cannot reach the thing first, however visible
    json.dumps({**fh, **ch, **bd, **tt, **th})                              # the log takes it
    gp = T9.interrupt_tests(net, 'gemini', 'gemini', pairs=1, n=10, world='baby9', controls=('rand',), k=2, after=10); print('interrupt', gp)   # (14 Dec, the second session) goal persistence
    for k in ('gpN', 'gpWent', 'gpBack', 'gpSeenAgain', 'gpNone', 'gpNRand', 'gpBackRand'): assert k in gp, k
    assert gp['gpNRand'] >= 1, gp   # the random walker meets a thing for two moments in ten
    assert 'fhLearnCorr' in fh and 'fhLearnCorrRand' in fh
    lg = T9.language_tests(net, 'gemini', 'gemini', trials=1, n=20, world='baby9', controls=('fresh', 'rand'))   # (life 9 step 8) the language acceptance tests, smallest size
    print('language', lg)
    for k in ('lgNamedSeen', 'lgNamedAct', 'lgOrderFirst', 'lgOrderLast', 'lgReplyQ', 'lgReplyS', 'lgMoveQ', 'lgMoveS', 'lgNextTop1', 'lgHeldTop1', 'lgReadout', 'lgNamedSeenFresh', 'lgOrderFirstFresh'): assert k in lg, k
    assert lg['lgNextN'] == (3 if getattr(net, 'lang', None) is not None else 0) and isinstance(lg['lgNamedN'], int) and isinstance(lg['lgOrderN'], int), (lg['lgNamedN'], lg['lgOrderN'], lg['lgNextN'])
    assert all(isinstance(lg[k], int) for k in ('lgNamedNRand', 'lgOrderNRand', 'lgNamedNFresh')), lg   # three small things in a room: a random walker may meet none in 20 moments; the counts say so
    # the scoring itself, on made-up rows: attended first, and gone to first (within 0.8 m after a move of 0.5 m)
    mkrow = lambda sees, x, y, dd: {'sees': sees, 'xy': (x, y), 'loud': False, 'dist': dd}
    rows = [mkrow(None, 0.0, 0.0, {'duck': 1.2, 'cup': 1.2}), mkrow('cup', 0.1, 0.0, {'duck': 1.3, 'cup': 1.1}), mkrow('cup', 0.6, 0.0, {'duck': 1.8, 'cup': 0.6}), mkrow('duck', 0.7, 0.0, {'duck': 0.5, 'cup': 1.9})]
    assert T9._lg_first(rows, ('duck', 'cup')) == ('cup', 'cup'), T9._lg_first(rows, ('duck', 'cup'))
    rows = [mkrow('duck', 0.0, 0.0, {'duck': 0.7, 'cup': 1.2}), mkrow('duck', 0.2, 0.0, {'duck': 0.5, 'cup': 1.2})]
    assert T9._lg_first(rows, ('duck', 'cup')) == ('duck', None)   # seen, but no move of 0.5 m: not gone to
    json.dumps(lg)
    print('test_tests9 ok')

if __name__ == '__main__': main()
