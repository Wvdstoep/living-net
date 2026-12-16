"""(life 9 step 6) learning progress as a feeling. The ledger (livingnet/progress9.py): for a thing whose forecast error falls over the
recent moments of attention the progress is positive, and it goes to zero when the error flattens; noise (a high error that does not
fall) gives nothing; a mastered thing (a low error) gives nothing; its own actions weigh double. The body: the feeling L follows the
progress and goes dull without it. In the home: a self that is shown the cup and naps between (learning) sees its error for the cup fall,
feels it, and the day's numbers and the moment's check say so; the ledger survives a json roundtrip; the change forecast and the worth
carry the feeling. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_progress9.py"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.progress9 import Progress9
    from livingnet.body_state import Body, FEEL
    from livingnet.net5 import LivingNet5, Home, NF, BODY, _f4
    assert FEEL == 12 and NF == 8 and BODY == 30 and len(_f4([0.0] * 12)) == NF
    # 1. the ledger
    P = Progress9(); P.new_day(1)
    got = [P.observe('cup', e) for e in np.linspace(0.9, 0.3, 24)]                     # falling: progress once there are enough samples
    assert all(g == 0.0 for g in got[:P.min_n - 1]) and got[-1] > 0.3, got
    flat = [P.observe('cup', 0.3) for _ in range(30)]; assert flat[-1] == 0.0, flat[-6:]  # flattened: nothing
    rng = np.random.default_rng(0); noise = [P.observe('tv', 0.85 + 0.1 * rng.random()) for _ in range(40)]; assert max(noise) < 0.15, max(noise)   # noise: a high error that does not fall
    known = [P.observe('ball', 0.05 + 0.02 * rng.random()) for _ in range(30)]; assert max(known) == 0.0, max(known)   # mastered: nothing to learn
    Q = Progress9(); errs = [0.8] * 12 + [0.4] * 6 + [0.8] * 6                                                       # the fall is in its own moments: they weigh double
    a = [Q.observe('jar', e) for e in errs][-1]; R = Progress9(); b = [R.observe('jar', e, own=(12 <= i < 18)) for i, e in enumerate(errs)][-1]; assert b > a > 0, (a, b)
    st = P.day_stats(); assert 'cup' in st['learning'] and 'ball' in st['mastered'] and 'tv' not in st['learning'] and st['firsts'].get('cup') == 1, st
    P2 = Progress9(); P2.restore(json.loads(json.dumps(P.state()))); assert P2.hist == P.hist and P2.firsts == P.firsts and P2.m == P.m
    W = Progress9(); W.new_day(1); lw = [W.observe('cup', 0.3, e) for e in np.linspace(0.95, 0.4, 24)]; assert W.learn_w > 0.3 and lw[-1] == 0.0 and W.now()['learnW'] > 0.3, (W.learn_w, lw[-1])   # (brief) the words' fall is measured apart and, unvalidated, not felt
    W2 = Progress9(); mixed = [W2.observe('cup', 0.25, 0.95 if i < 12 else None) for i in range(24)]; assert max(mixed) == 0.0 and W2.learn_w == 0.0, (max(mixed), W2.learn_w)   # words in the first half only: no evidence of progress
    assert 'cup' in W.day_stats()['learningW'] and W.day_stats()['wordFeel'] is False and Progress9.WORD_FEEL is False
    # 2. the body
    b = Body(); L0 = [b.step(learn=0.6)[-1] for _ in range(12)]; L1 = [b.step()[-1] for _ in range(25)]
    assert L0[-1] > 0.5 and L1[-1] < 0.1 and L0 == sorted(L0), (L0[-1], L1[-1])
    assert len(b.feel()) == FEEL
    # 3. in the home: shown the cup, napping between, the error for the cup falls and it feels it
    from school.run_life import world_words, listener
    from school.homelife import Home9
    from school.talk import Talk
    torch.manual_seed(0); random.seed(0); np.random.seed(0)
    V = len(world_words('baby9', True))
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.hour = 11.0
    assert L.p9 is not None; L.p9.WORD_FEEL = True   # this test has no vision model (no look error): the words' progress stands in for it; in a life WORD_FEEL stays False until validated
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True; net.feel_plan = True
    tk = Talk(net, L, False, listener('train', 'baby7', True), explore=0.0, seed=3); net.new_day(); L.body = tk.body = net.body
    cx, cy, _ = L.pos['cup']; L.driver = 'self'; L.x, L.y, L.h = cx + 1.2, cy, math.pi; L.person = (cx + 1.0, cy - 1.0)
    def run(n):
        out = []
        for k in range(n):
            if k % 3 == 0: L.sp9.request('words', words=['cup'], who='mummy', p=1.0, prio=5)   # (life 9B, 14 Dec) mummy names the cup every third moment: the words' ledger needs enough heard words, the routines alone gave 4-11 in 40 moments (a flaky test)
            L.x, L.y, L.h = cx + 1.2, cy, math.pi; L.cmd = (0.0, 0.0, False); L.hand_cmd = (0.0, 0.0, False); tk.hand = (0.0, 0.0, False); mv, said, p = L._free_step(); m = L.moment(mv, said); tk.moment(m); out.append(m)   # (R5) it stays put, facing the cup, the hand at rest: the words' ledger of the CUP needs the cup in sight while mummy names it (a reaching hand moved it out of sight after ~40 moments)
        return out
    ms = run(16); key = ms[-1]['check']['progress9']['key']; assert key == 'cup', ms[-1]['check']['progress9']
    e0 = L.p9.error('cup', words=True); assert e0 is not None and e0 > 0.0
    steps = sum(net.nap_learn() for _ in range(4)); assert steps > 0, steps
    ms = run(24)
    for _ in range(14):                                                                  # (life 9B, 14 Dec; R5) until enough of mummy's words were heard WHILE it attended the cup (its attention wanders to the jar and the room): a verdict needs MIN_N samples of that key; before R5 the cup's bestW was fed by the global word feeling from other keys (the leak the audit found)
        if L.p9.day_stats()['things']['cup']['nW'] >= Progress9.MIN_N + 4: break
        steps += sum(net.nap_learn() for _ in range(2)); ms += run(24)
    e1 = L.p9.error('cup', words=True); st = L.p9.day_stats()
    assert e1 < e0, (e0, e1)
    assert st['things']['cup']['bestW'] > 0.0 and 'cup' in st['learningW'], st
    Lmax = max(float(m['check']['feel'][-1]) if m['check'].get('feel') else float(net.body.L) for m in ms); assert net.body.L > 0.0 or Lmax > 0.0, (net.body.L, Lmax)
    # 4. the change forecast carries L (16 outputs); the worth takes it
    from livingnet.think import plan
    assert net.out_dfeel[-1].out_features == 2 * NF
    tg = net._dfeel_target(len(net.diary['day']) - 6); assert tg is None or tg[0].shape == (2 * NF,), None if tg is None else tg[0].shape
    h = net.h_last if getattr(net, 'h_last', None) is not None else torch.zeros(net.H)
    choice, say, out = plan(net, h, (0.0, 0.0, False), move=True, speak=False); assert 'feelGain' in out and len(choice) == 6
    print('test_progress9 ok: cup error', round(e0, 3), '->', round(e1, 3), 'best word progress', st['things']['cup']['bestW'], 'L', round(net.body.L, 3), 'nap steps', steps)

if __name__ == '__main__': main()
