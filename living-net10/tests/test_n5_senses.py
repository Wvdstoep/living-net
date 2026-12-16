"""
N5 senses on a small made-up home whose truth is known (python tests/test_n5_senses.py; a few minutes on a slow CPU).
Two rooms side by side (left x 0..4, right x 4..8). A child walks; it is never told where it is: it gets only what it sees
in front of it, its own steps and turns, the hour, and what it hears. In the right room a TV shows a program and talks about
it; two people sit near the TV and chat, and while the child watches TV they say 'tomorrow zoo' now and then.
What is tested: focus (it learns to listen to the TV, whose words fit what it sees), sound tells where (it expects to see
the TV program when the TV sound is ahead, not behind), its own sense of place (its state knows the room, also in the
dark, with no position given), and the 'tomorrow' case (half-heard talk does not come back by itself, but does when cued).
"""
import os, sys, math, random, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from livingnet.net5 import LivingNet5, Home, voice

V, D = 40, 384
g = torch.Generator().manual_seed(0); CENTRES = F.normalize(torch.randn(8, D, generator=g), dim=1)
WORD = lambda k: 10 + k; TOMORROW, ZOO = 36, 37; CHAT = [30, 31, 32, 33, 34, 35]
THINGS = {0: (0.4, 1.0), 1: (2.0, 3.7), 2: (0.4, 3.0), 3: (7.6, 0.6), 4: (5.0, 0.3)}    # landmarks: 0-2 left, 3-4 right
TV, COUCH = (7.6, 3.0), (6.0, 2.0)
def look_of(k, rng): return F.normalize(CENTRES[k] + 0.6 * torch.randn(D, generator=rng) / D ** 0.5, dim=0)
def room(x): return 0 if x < 4 else 1


def ears(px, py, head, sx, sy, level=1.0):
    d = math.hypot(sx - px, sy - py); ang = math.atan2(sy - py, sx - px) - head
    return level / (1 + (d / 2) ** 2), math.sin(-ang), math.cos(ang)                 # loudness falls with distance; pan; front


def walk(days, seed, net=None, dark=False, tv_bias=0.3):
    """a life in the home; yields (moment, truth) per tick and gives each moment to net.tick if a net is given"""
    r = random.Random(seed); rng = torch.Generator().manual_seed(seed); out = []
    for d in range(days):
        if net is not None: net.mem.day = d + (net.age_days if net else 0); net.new_day()
        x, y, head = r.uniform(0.5, 7.5), r.uniform(0.5, 3.5), r.uniform(-math.pi, math.pi); goal = None; prog = 5; lights = 0
        for t in range(160):
            hour = 8 + t / 16
            if t % 30 == 0: prog = 5 if prog == 6 else 6
            if goal is None or math.hypot(goal[0] - x, goal[1] - y) < 0.4:
                goal = (6.2, 2.4) if r.random() < tv_bias else (r.uniform(0.4, 7.6), r.uniform(0.4, 3.6))
            want = math.atan2(TV[1] - y, TV[0] - x) if (math.hypot(6.2 - x, 2.4 - y) < 0.5) else math.atan2(goal[1] - y, goal[0] - x)
            turn = max(-0.6, min(0.6, (want - head + math.pi) % (2 * math.pi) - math.pi)); head += turn
            step = 0.0 if math.hypot(6.2 - x, 2.4 - y) < 0.5 and r.random() < 0.8 else 0.3
            x = min(7.9, max(0.1, x + step * math.cos(head))); y = min(3.9, max(0.1, y + step * math.sin(head)))
            if dark and lights == 0 and r.random() < 0.08: lights = 12
            lights = max(0, lights - 1)
            # what it sees: the nearest thing ahead (within 3.5 m and 50 degrees), or the TV's program
            seen = None; best = 9
            for k, (sx, sy) in list(THINGS.items()) + [(prog, TV)]:
                dd = math.hypot(sx - x, sy - y); ang = abs((math.atan2(sy - y, sx - x) - head + math.pi) % (2 * math.pi) - math.pi)
                if dd < 3.5 and ang < 0.87 and dd < best: seen, best = k, dd
            look = look_of(seen, rng) if (seen is not None and lights == 0) else None
            vs = []
            lt, pt, ft = ears(x, y, head, *TV)
            if r.random() < 0.7: vs.append(voice([1, WORD(prog)], 1, lt, pt, ft))                     # the TV talks about its program
            lp, pp, fp = ears(x, y, head, *COUCH)
            near_tv = math.hypot(6.2 - x, 2.4 - y) < 0.6
            if r.random() < 0.6: vs.append(voice([TOMORROW, ZOO, 30] if (near_tv and r.random() < 0.3) else r.sample(CHAT, 3), 2 + r.randrange(2), lp, pp, fp))
            if seen in THINGS and look is not None and r.random() < 0.3: vs.append(voice([1, 2, WORD(seen)], 0, 1.0, 0.0, 1.0))   # a parent names it
            m = {'look': look, 'voices': vs, 'cell': None, 'hour': hour, 'body': (step, 0.0, turn)}
            truth = {'room': room(x), 'x': x, 'y': y, 'seen': seen, 'near_tv': near_tv, 'dark': lights > 0, 'day': d}
            if net is not None: m['tick'] = net.tick(look, None, None, hour, body=(step, 0.0, turn), voices=vs, cell=-1)
            out.append((m, truth))
        if net is not None: net.sleep()
    return out


def probe(Xtr, ytr, Xte, yte):
    """a linear read-out trained on some days' states and tested on another day's: does the state hold the room?"""
    lin = torch.nn.Linear(Xtr.shape[1], 2); opt = torch.optim.Adam(lin.parameters(), 1e-2)
    for _ in range(300): opt.zero_grad(); F.cross_entropy(lin(Xtr), ytr).backward(); opt.step()
    with torch.no_grad(): return float((lin(Xte).argmax(1) == yte).float().mean())


NET = None
def raised():
    global NET
    if NET is None:
        torch.manual_seed(1); NET = LivingNet5(V, home=Home(0, 0, 8, 4), seed=1, steps=40, window=8, burn=4, batch=32, carry=True, kinds_every=4)
        walk(10, seed=1, net=NET)
    return NET


def test_focus_learns_to_listen_to_the_tv():
    """in its own life: sitting by the TV with the TV and the room talk both on, how much did it listen to the TV, on the
    first day (weights unborn) and on the last three days?"""
    net = raised(); d = net.diary; first, last = [], []; last_day = max(d['day'])
    for day, vs in zip(d['day'], d['voices']):
        tv = [v['focus'] for v in vs if v['who'] == 1]; talk = [v for v in vs if v['who'] in (2, 3)]
        if tv and talk and talk[0]['loud'] > 0.8:                                          # the child sits by the couch, next to the talk
            (first if day == 0 else last if day >= last_day - 2 else []).append(tv[0])
    f0, f1 = sum(first) / max(1, len(first)), sum(last) / max(1, len(last))
    print(f'    by the TV with the talk louder than the TV: focus on the TV day 1 {f0:.2f} ({len(first)} ticks) -> last days {f1:.2f} ({len(last)} ticks)')
    assert f1 > 0.5 and f1 > f0

def test_sound_tells_where_to_look():
    net = raised(); prog = F.normalize(CENTRES[5] + CENTRES[6], dim=0)
    def expect(front):
        with torch.no_grad(): return float(F.cosine_similarity(net.out_look(net._ask(voices=[voice([], 1, 0.6, 0.0, front)]))[0], prog, dim=0))
    ahead, behind = expect(1.0), expect(-1.0)
    print(f'    expects the TV picture: TV sound ahead {ahead:.2f} · behind {behind:.2f}')
    assert ahead > behind


def balanced(X, y, mask=None, seed=0):
    idx = torch.arange(len(y)) if mask is None else torch.nonzero(mask).flatten()
    a, b = idx[y[idx] == 0], idx[y[idx] == 1]; n = min(len(a), len(b)); gg = torch.Generator().manual_seed(seed)
    keep = torch.cat([a[torch.randperm(len(a), generator=gg)[:n]], b[torch.randperm(len(b), generator=gg)[:n]]]); return X[keep], y[keep]


def test_own_sense_of_place_without_gps():
    """balanced rooms (chance 0.50), long dark stretches; a read-out of the room from its state vs from what it sees"""
    net = raised()
    def life(seed): return walk(4, seed=seed, dark=True, tv_bias=0.0)
    def X(lf, body=True): return net.states([dict(m, body=m['body'] if body else None) for m, _ in lf])
    tr, te = life(21), life(22); y_tr = torch.tensor([t['room'] for _, t in tr]); y_te = torch.tensor([t['room'] for _, t in te]); dk = torch.tensor([t['dark'] for _, t in te])
    L = lambda lf: torch.stack([m['look'] if m['look'] is not None else torch.zeros(D) for m, _ in lf])
    res = {}
    for name, Xtr, Xte in (('state', X(tr), X(te)), ('state, no body sense', X(tr, False), X(te, False)), ('look alone', L(tr), L(te))):
        a, b = balanced(Xtr, y_tr); c, d_ = balanced(Xte, y_te); e, f = balanced(Xte, y_te, dk)
        res[name] = (probe(a, b, c, d_), probe(a, b, e, f) if len(f) else float('nan'))
    print('    which room (chance 0.50) · all ticks / in the dark: ' + ' · '.join(f'{k} {v[0]:.2f} / {v[1]:.2f}' for k, v in res.items()) + f' · dark ticks {int(dk.sum())}')
    assert res['state'][0] > 0.75 and res['state'][1] > res['look alone'][1]


def test_half_heard_comes_back_only_when_cued():
    net = raised(); d = net.diary
    last = max(d['day']) - 2                                                               # the raised net, with the TV talking too
    zoo = [v.get('focus', 1.0) for dd, vs in zip(d['day'], d['voices']) if dd >= last and any(u['who'] == 1 for u in vs) for v in vs if ZOO in v['words']]
    focused = sum(f >= 0.5 for f in zoo) / max(1, len(zoo))
    gist = net.gist(top=8, skip=(1, 2)); cued = net.recall(TOMORROW, top=3)
    print(f"    'tomorrow zoo' said {len(zoo)} times while the TV talked (last 3 days), focused on {focused:.0%} · the day's gist {gist} · cued by 'tomorrow' -> {cued}")
    assert focused < 0.3 and ZOO not in gist and ZOO in cued


if __name__ == '__main__':
    torch.set_num_threads(int(os.environ.get('THREADS', '1')))
    only = sys.argv[1:]
    for name, f in list(globals().items()):
        if name.startswith('test_') and (not only or name in only):
            try: f(); print('ok', name, flush=True)
            except AssertionError as e: print('FAIL', name, e, flush=True)
