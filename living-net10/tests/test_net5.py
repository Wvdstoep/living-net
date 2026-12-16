"""
tests for N5 (livingnet/net5.py): one core for every sense, on a small made-up life whose truth is known.
Run: python tests/test_net5.py   (PyTorch, CPU; about a minute on a slow CPU)
"""
import os, sys, random, tempfile, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from livingnet.net5 import LivingNet5, Home
from livingnet.model import Tick

V, K, D = 40, 5, 384
g = torch.Generator().manual_seed(0); CENTRES = F.normalize(torch.randn(K, D, generator=g), dim=1)
WORD = lambda k: 10 + k                                   # the word for kind k; 1, 2 are 'look', 'the'; 3..6 small talk
def look_of(k, rng): return F.normalize(CENTRES[k] + 0.6 * torch.randn(D, generator=rng) / D ** 0.5, dim=0)
# a two-room home 4 x 2 m: kinds 0, 1 live left, 2, 3 right; kind 4 is left before noon and right after
def room_of(k, hour): return 'L' if (k in (0, 1) or (k == 4 and hour < 12)) else 'R'
def room_at(x): return 'L' if x < 2 else 'R'


def live(net, days, seed=1, start=0):
    r = random.Random(seed); rng = torch.Generator().manual_seed(seed)
    for d in range(start, start + days):
        net.mem.day = d
        for _ in range(60):
            hour = r.uniform(7, 21); room = r.choice('LR'); pos = (r.uniform(0.1, 1.9) + (2 if room == 'R' else 0), r.uniform(0.1, 1.9))
            for k in range(K):
                if room_of(k, hour) != room: continue
                words = [1, 2, WORD(k)] if r.random() < 0.5 else None
                out = net.tick(look_of(k, rng), words, pos, hour)
            if r.random() < 0.3: net.hear([1, r.randint(3, 6), 2])
        net.sleep()
    return net


def fresh(seed=1): return LivingNet5(V, home=Home(0, 0, 4, 2), seed=seed, steps=60, kinds_every=5)


def test_it_lives_in_ticks():
    net = fresh(); rng = torch.Generator().manual_seed(3)
    for args in [(look_of(0, rng), None, (1, 1), 8.0), (None, [1, 2], (3, 1), 9.0), (look_of(1, rng), [1, 2, WORD(1)], None, 12.0), (None, None, None, 13.0)]:
        out = net.tick(*args)
        assert isinstance(out, Tick) and out.hear.shape == (V,) and out.see_next.shape == (D,) and isinstance(out.surprise, float)


def test_day_is_memory_weights_frozen():
    net = fresh(); rng = torch.Generator().manual_seed(4); before = {k: v.clone() for k, v in net.state_dict().items()}
    for _ in range(4): net.tick(look_of(2, rng), [1, 2, WORD(2)], (3, 1), 10.0)
    for _ in range(20): net.hear([1, 3, 2]); net.hear([4, 5])
    assert all(torch.equal(before[k], v) for k, v in net.state_dict().items()), 'the day changed a weight'
    S = net.name_scores(torch.stack([look_of(2, rng) for _ in range(10)]), 'memory')
    assert (S.argmax(1) == WORD(2)).float().mean() >= 0.8, 'named 4 times today, not known today from memory'


def test_night_moves_names_space_and_time_into_one_core():
    net = live(fresh(), 12); rng = torch.Generator().manual_seed(99)
    looks = torch.stack([look_of(k, rng) for k in range(K) for _ in range(10)]); truth = torch.tensor([WORD(k) for k in range(K) for _ in range(10)])
    names = float((net.name_scores(looks, 'weights').argmax(1) == truth).float().mean())
    where = [room_at(net.home.centre(net.where_is(WORD(k), h, 'weights'))[0]) == room_of(k, h) for k in range(K) for h in (8, 10, 14, 19)]
    # routine: standing left at 9 it expects kinds 0, 1, 4 more than 2, 3; standing right at 18 it expects 2, 3, 4 more than 0, 1
    def expects(x, h):
        p = torch.stack([net.usual_here(net.home.cell(x, y), h, 'weights') for y in (0.5, 1.5)]).mean(0); return p
    pL, pR = expects(1.0, 9), expects(3.0, 18)
    routine = min(float(pL[WORD(k)]) for k in (0, 1, 4)) > max(float(pL[WORD(k)]) for k in (2, 3)) and min(float(pR[WORD(k)]) for k in (2, 3, 4)) > max(float(pR[WORD(k)]) for k in (0, 1))
    print(f'    names from weights {names:.2f} (chance {1 / K:.2f}) · where from weights {sum(where) / len(where):.2f} (chance 0.5) · routine {routine} · nights {net.nights}')
    assert names >= 0.8, f'names from weights {names}'
    assert sum(where) / len(where) >= 0.8, f'where from weights {sum(where) / len(where)}'
    assert routine, 'routine not learned'
    # kind 4 moves at noon: from the hour alone the one core puts it left in the morning and right in the afternoon
    assert room_at(net.home.centre(net.where_is(WORD(4), 9, 'weights'))[0]) == 'L' and room_at(net.home.centre(net.where_is(WORD(4), 17, 'weights'))[0]) == 'R'


def test_surprise_is_a_thing_not_where_it_belongs():
    net = live(fresh(), 12); rng = torch.Generator().manual_seed(7)
    usual = [net.tick(look_of(0, rng), None, (1.0, 1.0), 10.0).surprise for _ in range(10)]   # kind 0 where it lives
    odd = [net.tick(look_of(0, rng), None, (3.0, 1.0), 10.0).surprise for _ in range(10)]     # kind 0 in the other room
    print(f'    surprise where it belongs {sum(usual) / 10:.3f} · where it does not {sum(odd) / 10:.3f}')
    assert sum(odd) > sum(usual)


def test_a_bad_night_is_rolled_back():
    net = live(fresh(), 3); snap = {k: v.clone() for k, v in net.state_dict().items()}
    for grp in net.opt.param_groups: grp['lr'] = 5.0                                       # a night that can only do harm
    st = net.sleep()
    assert st['night']['kept'] is False and all(torch.equal(snap[k], v) for k, v in net.state_dict().items())


def test_a_self_is_one_file():
    net = live(fresh(), 6); rng = torch.Generator().manual_seed(5); looks = torch.stack([look_of(k, rng) for k in range(K)])
    path = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(path); n2 = LivingNet5.load_self(path)
    assert n2.age_days == net.age_days == 6
    for use in ('weights', 'memory', 'both'): assert torch.equal(n2.name_scores(looks, use), net.name_scores(looks, use)), use
    assert n2.where_is(WORD(2), 10) == net.where_is(WORD(2), 10) and n2.where_is(WORD(2), 10, 'memory') == net.where_is(WORD(2), 10, 'memory')
    live(n2, 1, seed=8, start=6); assert n2.age_days == 7                                   # and it lives on from the file


def test_a_silent_sense_is_silent():
    net = live(fresh(), 2); rng = torch.Generator().manual_seed(6); looks = torch.stack([look_of(k, rng) for k in range(K)])
    a = net.name_scores(looks, 'weights')
    with torch.no_grad(): net.ear.weight.normal_(); net.ear.bias.normal_()                  # the ears' slot changes, no sound comes in
    assert torch.allclose(a, net.name_scores(looks, 'weights')), 'an empty sense changed the answer'


if __name__ == '__main__':
    torch.set_num_threads(int(os.environ.get('THREADS', '1')))
    only = sys.argv[1:]
    for name, f in list(globals().items()):
        if name.startswith('test_') and (not only or name in only): f(); print('ok', name, flush=True)
