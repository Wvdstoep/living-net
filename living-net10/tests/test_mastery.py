"""test_mastery.py — the gate to a harder world (school/mastery.py) on made-up test days: no network needed."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from school import mastery as M

GOOD = dict(namesLit=.6, namesDark=.6, namesChance=.12, thingFromSound=.4, hearWord=.4, hearWordChance=.11, roomLit=.7, roomDark=.6, roomEyesClosed=.6,
            roomChance=.35, depthTwoEyesCorr=.7, lightOnNet=.6, lightOnRandom=.17, agencyRight=.95, agencySelf=.6, agencyCarried=.1, understood=.4,
            askLightNet=.3, askLightRandom=.0)

def day(d, **kv):
    r = dict(GOOD); r.update(kv); r['day'] = d; return r

# 1. good on 3 tests in a row -> open; on 2 -> not yet (hold it)
assert M.judge([day(4), day(8), day(12)])['open']
assert not M.judge([day(8), day(12)])['open']
# 2. one lucky day does not count: a dip resets the streak
j = M.judge([day(4), day(8), day(12, lightOnNet=.2), day(16)])
assert not j['open'] and next(s for s in j['skills'] if s['skill'] == 'lightSwitch')['streak'] == 1
# 3. a hair above the yardstick is not enough (margin)
assert not M.judge([day(d, roomDark=.4) for d in (4, 8, 12)])['open']
# 4. flat at chance for more than 10 days -> stuck; with only 2 tests -> not called stuck yet
flat = [day(d, hearWord=.12) for d in (4, 8, 12, 16, 20)]
assert 'hearWord' in M.judge(flat)['stuck']
assert M.judge(flat[:2])['stuck'] == []
# ... but a skill still climbing is not stuck
climb = [day(d, hearWord=.11 + .02 * i) for i, d in enumerate((4, 8, 12, 16, 20))]
assert 'hearWord' not in M.judge(climb)['stuck']
# 5. a required skill never tested keeps the gate shut
r = day(4); del r['understood']
assert not M.judge([dict(r, day=d) for d in (4, 8, 12)])['open']
# 6. optional thinking skills count only once they are tested
assert M.judge([day(d, lightOnThinkSkill=.2) for d in (4, 8, 12)])['open']
assert not M.judge([day(d, lightOnThinkSkill=0.0) for d in (4, 8, 12)])['open']
# 7. no forgetting: after time away, a mastered skill fallen back to chance is caught
home = [day(d) for d in (4, 8, 12)]
assert M.kept(home, [day(30)])['ok']
k = M.kept(home, [day(30, roomLit=.36)])
assert not k['ok'] and k['lost'][0]['skill'] == 'roomLit'
print('test_mastery ok:', M.report(M.judge([day(4), day(8), day(12)])).splitlines()[0])

# 8. the toddler move (two parts): core held + the rest rising opens it even when talking is not mastered yet
T = [day(4, understood=.05, askLightNet=.02), day(8, understood=.12, askLightNet=.05), day(12, understood=.15, askLightNet=.06)]
j = M.judge(T); assert not j['open'] and j['toddler']['open'], j['toddler']
# a core skill not held -> stay; a skill flat at zero -> stay (not rising); a core streak of 2 -> stay
assert not M.judge([day(4), day(8), day(12, roomDark=.4)])['toddler']['open']
assert not M.judge([day(d, understood=0.0) for d in (4, 8, 12)])['toddler']['open']
assert not M.judge([day(8), day(12)])['toddler']['open']
assert 'MOVE to the toddler world' in M.report(j)
print('test_mastery toddler rule ok')
