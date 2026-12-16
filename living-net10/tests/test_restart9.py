"""(audit repairs 14 Dec) a restart keeps what a day leaves behind: the things seen on earlier days (the cross-day returns), the pending
talk with its ids and the scheduler's dice, the caregiver's firsts. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_restart9.py"""
import sys, os, json, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    from school.homelife import Home9
    from school.run_life import home_state, home_restore
    random.seed(0)
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 7; L.circumstances(); L.circ['family_here'] = True
    L.n9.seen_days = {'cup': {3, 5}, 'ball': {6}}; L.sp9.request('thing', thing='cup', prio=2, p=1.0); L.sp9.request_words(['yes'], prio=3); L.sp9.request_far('baby')
    L.r9.firsts = {'lift': {'person': [4, 120], 'self': [6, 40]}}; q0 = [dict(u) for u in L.sp9.q]; st0 = L.sp9.rng.bit_generator.state; assert q0 and all('id' in u for u in q0)
    s = json.loads(json.dumps(home_state(L), default=lambda o: sorted(o) if isinstance(o, set) else o)); assert s['needs9'] and s['speech9'] and s['routines9']
    M = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); home_restore(M, s)
    assert M.n9.seen_days == {'cup': {3, 5}, 'ball': {6}} and M.r9.firsts['lift']['person'] == [4, 120], (M.n9.seen_days, M.r9.firsts)
    assert [u['id'] for u in M.sp9.q] == [u['id'] for u in q0] and [u['text'] for u in M.sp9.q] == [u['text'] for u in q0] and M.sp9.far_q == ['baby'] and M.sp9.uid == L.sp9.uid, (M.sp9.q, q0)
    assert M.sp9.rng.bit_generator.state == st0 and M.sp9.rng.random() == L.sp9.rng.random()
    M.day = 8; M.n9.new_day(); assert M.n9.away.get('cup') is True
    print('test_restart9 ok')

if __name__ == '__main__': main()
