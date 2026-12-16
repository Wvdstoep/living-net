"""The three claims of v0, on a toy life (things = vectors, words = sound units)."""
import copy, os, sys, tempfile, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet import LivingNet

torch.manual_seed(7); K = 10
THINGS = torch.nn.functional.normalize(torch.randn(K, 16), dim=-1) * 3
word = lambda i: torch.nn.functional.one_hot(torch.tensor(i), 12).float()
look = lambda i: THINGS[i] + 0.05 * torch.randn(16)
def a_day(things, reps=12):
    s = []
    for _ in range(reps):
        for i in things:
            s += [(look(i), None, None), (look(i), word(i), None), (None, None, torch.zeros(3))]   # it looks; she names it; nothing
    return s
def expects(net, i):   # shown thing i with nothing said: which sound does it expect?
    out = list(net.live([(look(i), None, None)]))[-1]; net.day.pop(); return int(out.hear.argmax()), out

def test_it_lives_in_ticks_not_turns():
    net = LivingNet(); outs = list(net.live(a_day([0, 1], reps=2)))
    assert len(outs) == 12, 'an output on EVERY tick, also when no sense delivered anything'
    assert all(o.speak is None for o in outs[:3]), 'born silent: it does not speak before it knows'

def test_day_is_memory_night_is_weights():
    net = LivingNet()
    for _ in range(6): list(net.live(a_day(range(6)))); r = net.sleep()                      # a childhood: six days and nights
    assert min(r['before'], r['after']) < 0.5, r                                             # it has learned its first six names (a night that does not improve is rolled back)
    # DAY: two new things, each named ONCE; the weights do not change, memory answers the same day
    w0 = copy.deepcopy(net.state_dict())
    list(net.live([(look(6), word(6), None), (look(7), word(7), None)]))
    assert all(torch.equal(w0[k], v) for k, v in net.state_dict().items()), 'the day changes no weight'
    for i in (6, 7):
        got, out = expects(net, i); assert got == i and out.recalled, f'named once, known the same day (thing {i} -> {got})'
    assert expects(net, 6)[1].speak == 6, 'and now it speaks by itself, on a tick where nobody spoke'
    # NIGHT: the day is replayed into the weights; afterwards the names survive WITHOUT memory
    list(net.live(a_day([6, 7] + list(range(6)), reps=6))); r = net.sleep(epochs=80); assert r['kept'], r                # the night with new names does improve, so it is kept
    net.memory.clear()
    assert [expects(net, i)[0] for i in (6, 7, 0, 3)] == [6, 7, 0, 3], 'consolidated: it knows them from its weights'

def test_a_self_is_one_file():
    net = LivingNet(); list(net.live(a_day([0, 1], reps=3))); net.sleep(epochs=5)
    list(net.live([(look(2), word(2), None)]))
    f = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(f); twin = LivingNet.load_self(f)
    assert twin.age_days == 1 and len(twin.memory) == len(net.memory) and expects(twin, 2)[0] == expects(net, 2)[0]

if __name__ == '__main__':
    for t in (test_it_lives_in_ticks_not_turns, test_day_is_memory_night_is_weights, test_a_self_is_one_file): t(); print('ok', t.__name__)
