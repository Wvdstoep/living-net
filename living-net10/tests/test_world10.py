"""(life 10 step D5) the world executes its decisions: the hand goes through the drills, a pushed container takes its contents along, a blocked
push moves nothing and is counted apart, one owner per thing (the person does not take what the baby holds unless it is a transfer, the baby
does not take what the person holds unless it is held out), transfers are change records.
Run: ulimit -v 8000000; PYTHONPATH=../living-net-eval/pylib python3 tests/test_world10.py"""
import sys, os, math, random, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import torch

def main():
    from school.homelife import Home9
    torch.manual_seed(0); random.seed(0)
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'self'; T = L.t9
    assert T is not None and L.r9 is not None; R = L.r9
    # 1. the drills step with the hand
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'school', 'homelife.py')).read()
    bare = [ln for ln in src.splitlines() if 'self.step(' in ln and 'self.cmd' in ln and 'hand_kw' not in ln]
    assert not bare, bare
    L.x, L.y, L.h = 1.8, 1.85, math.pi; L.hand_cmd = (1.0, 1.0, False); L.step(0, 0, **L.hand_kw())
    assert L.reach_now and L.reach_now['contact'] and L.reach_now['thing'] == 'cup', L.reach_now
    # 2. a pushed jar takes the keys inside along; a blocked push moves nothing and is counted apart
    T._free('jar'); T.z['jar'] = 0.0; L.pos['jar'] = (3.0, 1.0, L.w.room_of(3.0, 1.0)); T._put_in('keys', 'jar'); T._sync_hidden()
    assert T.inside['keys'] == 'jar' and 'jar' in T.pushable()
    L.x, L.y, L.h = 2.7, 1.0, 0.0; L.pushed = None; L.events = []; L._push()
    assert L.pushed == ('jar', 'self') and L.pos['jar'][0] > 3.0 and L.pos['keys'] == L.pos['jar'] and T.inside['keys'] == 'jar', (L.pushed, L.pos['jar'], L.pos['keys'])
    assert L.push_stats['jar'] == {'self': 1, 'carrier': 0, 'blocked': 0}, L.push_stats
    before = L.pos['jar']; L.x, L.y = before[0] - 0.3, before[1]; L.pushed = None; L.events = []
    free = L.toy_free; L.toy_free = lambda x, y: False; L._push(); L.toy_free = free
    assert L.pushed is None and L.pos['jar'] == before and L.push_stats['jar']['blocked'] == 1 and any('push blocked' in e for e in L.events), (L.pushed, L.push_stats, L.events)
    # 3. one owner: the person does not take what the baby holds
    L.x, L.y, L.h = 1.8, 1.85, math.pi; L.step(0, 0, reach=1.0, grasp=True); assert L.held == 'cup', L.reach_now
    R.px, R.py, R.ph = 1.5, 1.85, 0.0; n0 = len(T.changes)
    assert R._take('cup') is None and L.held == 'cup' and R.held is None and R.st.get('takeRefused') == 1 and len(T.changes) == n0
    # ... unless it is a transfer: the baby's hand lets go first, two records (give by self, lift by person)
    rec = R._take('cup', transfer=True)
    assert rec is not None and R.held == 'cup' and L.held is None, (rec, R.held, L.held)
    kinds = [(c['kind'], c['by'], c.get('to')) for c in T.changes[n0:]]; assert kinds[:2] == [('give', 'self', 'person'), ('lift', 'person', None)], kinds
    # 4. the baby does not take what the person holds, unless it is held out
    assert 'cup' not in T.holdable(); R.offer = 'cup'; assert 'cup' in T.holdable(); R.offer = None; assert 'cup' not in T.holdable()
    print('test_world10 PASS')

if __name__ == '__main__': main()
