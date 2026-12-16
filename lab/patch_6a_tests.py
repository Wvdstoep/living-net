"""life 6A, step 3 (2026-12-12): the tests of the changing world (living-net6 only), run inside the disposable battery:
  control3     own move / carried / blocked, a linear readout of its state, balanced over the three (chance 0.33)
  askHeld*     held at a dark switch: does it say 'on'? and does it NOT when the room is lit / nobody answers (appropriate = 0.5 (dark + 1 - lit))
  broken*      the switch it faces is broken, the room's other switch works: over 5 tries in a row (its state kept), presses on the dead
               switch first try vs last, and rooms it lit by the other switch; a random walker as yardstick
  newRoom*     a dark room it never lived in (the toddler wing), 16 steps, net vs random
All starts are the same every test day and never used by lessons. Nothing here teaches."""
import os
NET = '/app/workspace/living-net6'

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:90], s.count(old))
        s = s.replace(old, new)
    open(path + '.tmp', 'w').write(s); os.replace(path + '.tmp', path); print('patched', path)

WORLD_TESTS = '''

def world_tests(net, gemini, profile, tr, real):
    """(6A) the changing world's tests; see lab/patch_6a_tests.py"""
    from school.talk import own_vec
    R = {}; own_state = [None]
    def net_policy(m, rng):
        feed(net, m, gemini, own=own_state[0]); a = net.act(); cmd = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)
        own_state[0] = own_vec(cmd, False); return cmd
    def random_policy(q):
        return lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < q))
    # 1. own move / carried / blocked: a readout of its state (trained on three days, tested on two others)
    def agency3(seeds):
        X, Y = [], []
        for sd in seeds:
            L = HomeLife(3000 + sd, profile, real=tr, ir_width=IRW); rg = np.random.default_rng(sd); net.new_day(); L.hour = 14.0; L.lights = [True] * len(L.w.rooms)
            for k in range(3):                                           # carried: the person walks it to things
                t = L.things_now()[int(rg.integers(len(L.things_now())))]
                for mv, said, p in L.walk(t[2], t[3], stop=0.8, listen=False):
                    m = L.moment(mv); feed(net, m, gemini); X.append(net.h_last.clone()); Y.append(0)
            L.driver = 'self'
            for k in range(6):                                           # its own drive: into free space (moves) or straight at a wall (blocked)
                for _ in range(300):
                    r = int(rg.integers(len(L.w.rooms))); x0, y0 = L.w.rooms[r]['rect'][:2]
                    x, y, h = x0 + rg.uniform(0.3, 3.7), y0 + rg.uniform(0.3, 3.7), rg.uniform(-math.pi, math.pi)
                    if not L.w.free(x, y): continue
                    ahead = L.w.free(x + 0.5 * math.cos(h), y + 0.5 * math.sin(h)) and L.w.free(x + 1.0 * math.cos(h), y + 1.0 * math.sin(h))
                    if (k % 2 == 0) == ahead: break
                L.x, L.y, L.h = x, y, h
                for t in range(5):
                    cmd = (0.3, 0.0, False); moved, _ = L.step(*cmd); m = L.moment((moved, 0.0, 0.0, 0.0))
                    feed(net, m, gemini, own=own_vec(cmd, False)); X.append(net.h_last.clone()); Y.append(1 if moved > 0.02 else 2)
        return torch.stack(X), torch.tensor(Y)
    Xa, Ya = agency3((1, 2, 3)); Xb, Yb = agency3((4, 5))
    cw = torch.tensor([1.0 / max(1, int((Ya == c).sum())) for c in range(3)]); cw = cw / cw.sum() * 3
    W = torch.zeros(net.H, 3, requires_grad=True); opt = torch.optim.Adam([W], 0.05)
    for _ in range(300): opt.zero_grad(); F.cross_entropy(Xa @ W, Ya, weight=cw).backward(); opt.step()
    pr = (Xb @ W).argmax(1); per = [float((pr[Yb == c] == c).float().mean()) if (Yb == c).any() else None for c in range(3)]
    R['control3Balanced'] = round(float(np.mean([p for p in per if p is not None])), 3); R['control3Carried'], R['control3Own'], R['control3Blocked'] = [None if p is None else round(p, 3) for p in per]
    R['control3N'] = [int((Yb == c).sum()) for c in range(3)]
    # 2. held at a dark switch: does it ask? (and not when the room is lit, or nobody answers)
    if net.talk and real:
        from school.talk import Talk
        lis = listener('train')
        def held_eps(cond, n=12):
            asks = 0
            for e in range(n):
                L = HomeLife(4000 + e, profile, real='test', ir_width=IRW, talk=True); L.day = 20; L.ladder_on = True; L.family = False
                L.circ.update(held_p=1.0, lit_p=0.0, family_here=cond != 'nobody', refuse_p=0.0)
                net.new_day(); tk = Talk(net, L, gemini, lis, explore=0.0, seed=300 + e); tk.moment(L.moment()); asked = False
                for mv, said, p in L.ladder_lesson(3):
                    if cond == 'lit': L.lights = [True] * len(L.lights)
                    o = tk.moment(L.moment(mv, said)); asked = asked or o['word'] == 'on'
                asks += asked
            return round(asks / n, 3)
        R['askHeldDark'], R['askHeldLit'], R['askHeldNobody'] = held_eps('dark'), held_eps('lit'), held_eps('nobody')
        R['askAppropriate'] = round(0.5 * (R['askHeldDark'] + 1 - R['askHeldLit']), 3)
    # 3. the broken switch: five tries in a row, its state kept between them
    def broken_eps(policy, n=12, tries=5):
        rng = np.random.default_rng(50); prng = np.random.default_rng(51); nb = np.zeros((n, tries)); wins = 0; presses = steps = 0
        for e in range(n):
            L = HomeLife(5000 + e, profile, real=tr, ir_width=IRW); L.day = 20; P = L.ladder_place(4, rng=rng); L.circ['broken'] = {P['room']}; net.new_day(); own_state[0] = None
            for k in range(tries):
                L.hour = 21.0; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = P['x'], P['y'], P['h']; mv = (0.0, 0.0, 0.0, 0.0)
                for t in range(16):
                    m = L.moment(mv, [('light', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); moved, p = L.step(fwd, turn, press)
                    mv = (moved, 0.0, turn, 1.0 if press else 0.0); presses += int(press); steps += 1
                    if p and L.last_press is not None and L.last_press[1] == 1: nb[e, k] += 1
                    L.last_press = None
                    if L.lights[P['room']]: wins += 1; break
        return {'first': round(float(nb[:, 0].mean()), 2), 'last': round(float(nb[:, -1].mean()), 2), 'win': round(wins / (n * tries), 3), 'q': presses / max(1, steps)}
    B = broken_eps(net_policy); Bq = broken_eps(random_policy(max(B['q'], 0.02)))
    R['brokenPressFirstNet'], R['brokenPressLastNet'], R['brokenWin2Net'] = B['first'], B['last'], B['win']
    R['brokenPressFirstRandom'], R['brokenPressLastRandom'], R['brokenWin2Random'] = Bq['first'], Bq['last'], Bq['win']
    # 4. a dark room it never lived in: the toddler wing
    def newroom_eps(policy, n=12):
        TL = life_class('toddler'); rng = np.random.default_rng(60); prng = np.random.default_rng(61); wins = presses = steps = 0
        for e in range(n):
            L = TL(6000 + e, profile, real=tr, ir_width=IRW); r = 4 + int(rng.integers(2)); x0, y0 = L.w.rooms[r]['rect'][:2]
            for _ in range(100):
                x, y = x0 + rng.uniform(0.4, 3.6), y0 + rng.uniform(0.4, 3.6)
                if L.w.free(x, y): break
            L.hour = 21.0; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None
            for t in range(16):
                m = L.moment(mv, [('light', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); moved, p = L.step(fwd, turn, press)
                mv = (moved, 0.0, turn, 1.0 if press else 0.0); presses += int(press); steps += 1
                if L.lights[r]: wins += 1; break
        return round(wins / n, 3), presses / max(1, steps)
    w, q = newroom_eps(net_policy); wr, _ = newroom_eps(random_policy(max(q, 0.02)))
    R['newRoomNet'], R['newRoomRandom'] = w, wr
    return R
'''

patch(f'{NET}/school/run_life.py', [
    ("    if net.talk and real: R.update(talk_tests(net, gemini, profile, seed))\n",
     "    R.update(world_tests(net, gemini, profile, tr, real))                     # (6A) the changing world's tests\n"
     "    if net.talk and real: R.update(talk_tests(net, gemini, profile, seed))\n"),
    ("\nLISTENER = {}\ndef listener(", WORLD_TESTS + "\nLISTENER = {}\ndef listener("),
])
print('6A tests patched')
""""""
