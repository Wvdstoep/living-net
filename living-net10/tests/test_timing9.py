"""(audit repairs 14 Dec) speech timing: a queued reply is dropped when the family has left before it plays (cancelled 'gone'); stale talk is
dropped ('stale'); the echo game with a busy speaker opens its tries only after the prompt has sounded to its end; a late 'yes' (a few
moments after its sound) still reaches the night's credit (_reply_ahead), but not past its own next utterance.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_timing9.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from school.homelife import Home9
    from livingnet.net5 import LivingNet5, Home
    random.seed(0); torch.manual_seed(0)
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.hour = 11.0
    L.driver = 'self'; L.alone_now = False; L.person = (2.6, 1.2); L.x, L.y, L.h = 3.0, 1.0, math.pi; S = L.sp9; L.r9.p = 0.0; L.name_p = 0.0
    def run(n):
        out = []
        for _ in range(n):
            L.cmd = (0.0, 0.0, False); L.hand_cmd = (1.0, 0.0, False); mv, said, p = L._free_step(); out.append(L.moment(mv, said))
        return out
    # 1. a reply queued while they are here; they leave before it plays: it is never heard
    S.q.clear(); S.stream = []; S.speaking = None; S.pause = 0; L.babbling = True; uid = S.request_words(['yes']); assert uid and S.done(uid) == 'queued'
    L.circ['family_here'] = False; L.person = None; L.babbling = False; ms = run(6)
    assert S.done(uid) == 'dropped' and S.st['cancelled'].get('gone', 0) >= 1 and all(m['check']['speech9']['who'] == 3 for m in ms), (S.done(uid), S.st['cancelled'])
    # 2. stale small talk is not said late
    L.circ['family_here'] = True; L.person = (2.6, 1.2); S.pause = 0; uid2 = S.request('thing', thing='cup', prio=1, p=1.0); u = next(x for x in S.q if x['id'] == uid2); u['m'] -= 20; run(2)
    assert S.done(uid2) == 'dropped' and S.st['cancelled'].get('stale', 0) >= 1, S.st['cancelled']
    # 3. the echo game with a busy speaker: the tries open only after the prompt has played to its end
    S.q.clear(); S.stream = [(np.zeros(int(L.sec * 16000), np.float32), [], 'mummy', 'thing')] * 6; S.speaking = 'mummy'; S.pause = 0; L.echo = 1
    g = L.echo_game(); opened = []; k = 0
    for mv, said, p in g:
        m = L.moment(mv, said); k += 1
        opened.append((L.echo_target is not None, S.done(L._echo_uid) if hasattr(L, '_echo_uid') else None, bool(S.stream)))
        if k > 60: break
    before = [o for o in opened if o[0]]; assert before, 'the tries never opened'
    first = opened.index(before[0]); assert first >= 7 and all(not o[0] for o in opened[:first]) and not opened[first][2], (first, opened[:first + 2])
    assert L.echo_stats.get('noPrompt', 0) == 0, L.echo_stats
    # 4. a late 'yes' reaches the credit, not past its own next utterance
    net = LivingNet5(10, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=False); net.yes_word, net.no_word = 'yes', 'no'
    d = net.diary
    for k in ('day', 'voices', 'said', 'body', 'hour', 'look', 'cell', 'speech', 'ans9'): d.setdefault(k, [])
    keys = [k for k in d if isinstance(d[k], list)]; assert 'said' in keys and 'voices' in keys, keys
    def add(day, said=False, yes=False, lag=None):
        for k in keys:
            if k == 'day': d[k].append(day)
            elif k == 'ans9': d[k].append(lag)
            elif k == 'voices': d[k].append([{'who': 0, 'words': ['yes']}] if yes else [])
            elif k == 'said': d[k].append(bool(said))
            elif k == 'body': d[k].append([0.0] * 4)
            elif k == 'hour': d[k].append(10.0)
            else: d[k].append(None)
    for day, said, yes in [(1, True, False), (1, False, False), (1, False, False), (1, False, True), (1, True, False), (1, False, False), (1, True, False), (1, False, False), (1, False, True), (2, False, True)]: add(day, said, yes)
    assert net._reply_ahead(0)[0] == 'yes' and net._reply_ahead(4)[0] is None and net._reply_ahead(6)[0] == 'yes' and net._reply_ahead(8)[0] is None, [net._reply_ahead(i) for i in range(10)]   # late yes; not past its own next sound; not past the day
    # 5. (language brief) an answer says how many moments ago the utterance it answers was: a 'yes' that answers an OLDER utterance is not credited to this one
    for k in keys: del d[k][:]
    for day, said, yes, lag in [(3, True, False, None), (3, False, False, None), (3, False, True, 2), (3, True, False, None), (3, False, True, 4), (3, True, False, None), (3, False, True, 1)]: add(day, said, yes, lag)
    assert net._reply_ahead(0)[0] == 'yes' and net._reply_ahead(3)[0] is None and net._reply_ahead(5)[0] == 'yes', [net._reply_ahead(i) for i in range(7)]   # lag 2 from moment 2 -> moment 0: yes; lag 4 from moment 4 -> moment 0, not 3: no; lag 1 from 6 -> 5: yes
    print('test_timing9 ok: cancelled', S.st['cancelled'], 'echo tries opened at moment', first)

if __name__ == '__main__': main()
