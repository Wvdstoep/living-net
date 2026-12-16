"""(8B step 2) evaluation hygiene: held segments stay out of every training start and target, the judge only looks inside them,
the word bank skips them, the fixed behaviour set is built from settled press records, the night reports it, and a nap that loses
the press is undone."""
import sys, os, math, random, copy, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home
    from livingnet.body_state import Body
    from school.run_life import world_words, listener
    from school.homelife import Home7
    from school.talk import Talk
    V = len(world_words('baby7', True)); torch.manual_seed(0); random.seed(0)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
    L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=False); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.circ['broken'] = set(); L.driver = 'self'; L.hour = 21.0
    tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); net.new_day(); net._settled_from = net.mem.day
    d = net.diary
    r = L.w.room_of(L.x, L.y); sx, sy, face = L.STAND[r]
    def rec(mv=(0.0, 0.0, 0.0, 0.0)): tk.moment(L.moment(mv, []))
    # three scripted days: it stands at the switch; every 37th moment it presses (lamp off -> on), the next moment presses again (on -> off)
    for day in range(3):
        L.x, L.y, L.h = sx, sy, face; L.lights = [False] * len(L.w.rooms); L._lights_prev = None
        for i in range(130):
            if i % 37 == 7 or i % 37 == 8: L.step(0, 0, press=True); rec((0, 0, 0, 1.0))
            else: rec((0.0, 0, 0, 0))
        net.keep_tol = 100; st = net.sleep(); net.new_day(); L.day += 1; L.circumstances(); L.circ['family_here'] = True; L.circ['broken'] = set(); L.driver = 'self'; L.hour = 21.0
    N = len(d['day']); print('moments', N, 'press records', sum(1 for x in d['press'] if x), 'own lit', int(sum(net._own_lit(i) for i in range(N))))
    assert N >= 390 and sum(net._own_lit(i) for i in range(N)) >= 9
    # 1. the holdout geometry: judge starts lie inside one held segment; a trainable start never touches a held moment, nor do its targets
    held = net._judge_starts(); assert held, 'no judge starts'
    LL = net.window + net.burn + net.AHEAD
    for s in held: assert net._held_seg(s) and net._held_seg(s + LL) and s // net.SEG == (s + LL) // net.SEG
    for s in range(N):
        touches = any(net._held_seg(j) for j in range(s, min(N, s + LL + 1)))
        assert net._trainable(s) == (not touches), s
    n_tr = sum(1 for s in range(N) if net._trainable(s)); print('judge starts', len(held), 'trainable starts', n_tr, 'of', N)
    assert 0 < len(held) < N and 0.5 * N < n_tr < N
    pick = net._train_pick(lambda: random.randrange(N)); draws = [pick() for _ in range(400)]
    assert all(s is None or net._trainable(s) for s in draws) and sum(s is not None for s in draws) > 300
    print('ok holdout geometry')
    # 2. the behaviour set: hits are its own lamp flips (settled), restraint moments come from held segments
    b = net._beh; print('beh hits', len(b['hits']), 'rest', len(b['rest']), 'upto', b['upto'])
    assert b['upto'] == N and len(b['hits']) >= 9 and b['rest']
    for i in b['hits']: assert net._own_lit(i + 1) == 1.0 and net._settled(i)
    for i in b['rest']: assert net._held_seg(i) and not net._lit_ahead(i) and d['selfdrive'][i + 1] is True and not d['press'][i + 1]
    bh = net._behave(); print('behave', bh)
    assert bh[1] == len(b['hits']) and bh[3] == len(b['rest']) and 0.0 <= bh[0] <= 1.0 and 0.0 <= bh[2] <= 1.0
    # 3. the night reported it and the held count
    nt = st['night']; print('night press', nt['press'], 'held', st.get('held'))
    assert nt['press']['beh']['nHit'] == len(b['hits']) and nt['press']['beh']['nRest'] == len(b['rest']) and st['held'] > 0
    # 4. a nap that loses the press is undone: the head says press on every hit; a sabotaged optimizer step flips it; the nap restores it
    net2 = copy.deepcopy(net); net2.mem.day = d['day'][-1]
    with torch.no_grad(): net2.out_act.bias[3] = 8.0
    before = net2._behave(); assert before[0] == 1.0, before
    step0 = net2.opt.step
    def bad_step(*a, **k):
        step0(*a, **k)
        with torch.no_grad(): net2.out_act.bias[3] = -8.0
    net2.opt.step = bad_step
    n = net2.nap_learn(steps=2); after = net2._behave(); print('nap undone', net2.nights.get('napUndone'), 'steps counted', n, 'recall', before[0], '->', after[0])
    assert n == 0 and net2.nights.get('napUndone') == 1 and after[0] == 1.0
    # and a nap that keeps the press stands
    net3 = copy.deepcopy(net); net3.mem.day = d['day'][-1]
    with torch.no_grad(): net3.out_act.bias[3] = 8.0
    n3 = net3.nap_learn(steps=2); assert n3 == 2 and not net3.nights.get('napUndone'), (n3, net3.nights)
    # 5. nap training starts stay out of held segments (today's trainable moments only)
    today = [i for i in range(N) if d['day'][i] >= net.mem.day and net._trainable(i)]; assert today and all(not net._held_seg(i) for i in today)
    # 6. the word bank holds no held moment: a day where everyone speaks at it, banked, counted
    L.circ['family_here'] = True; n0 = len(net.word_bank)
    for i in range(90):
        rec()
        if i % 5 == 0 and 'sound' in d: d['voices'][-1] = [{'who': 0, 'words': [3, 4], 'loud': 1.0}]; d['sound'][-1] = (np.random.default_rng(i).standard_normal(1600) * 800).astype(np.int16)   # a person's words with sound (a planted record)
    cands = [i for i in range(N, len(d['day'])) if i < len(d['sound']) and d['sound'][i] is not None and any(v.get('who') == 0 and v['words'] for v in d['voices'][i])]
    nb = net.bank_today(); print('banked', nb, 'candidates', len(cands), 'of them held', sum(1 for i in cands if net._held_seg(i)))
    assert cands and sum(1 for i in cands if net._held_seg(i)) > 0 and nb == len([i for i in cands if not net._held_seg(i)])
    # 7. save / load keeps the behaviour set
    pth = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(pth); n4 = LivingNet5.load_self(pth)
    assert n4._beh['hits'] == net._beh['hits'] and n4._beh['rest'] == net._beh['rest'] and n4._beh['upto'] == net._beh['upto']
    print('ok test_holdout8b')

if __name__ == '__main__': main()
