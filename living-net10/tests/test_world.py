"""test_world.py — the worlds it lives in (school/world.py): the baby home stays exactly the old home; the toddler world is the
same home grown bigger (nursery, playroom) with things that move and hide; a self keeps its old words when it gets new ones.
Light: no saved self is loaded (a tiny new net is used for the words). Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_world.py"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, torch
from school.world import BABY, TODDLER, RES
from school import homelife as H

# 1. the baby home is the old home: walls, rooms, words, switches
assert np.array_equal(BABY.WALL, H.WALL) and BABY.WORDS == H.WORDS[:len(BABY.WORDS)]
for x in np.arange(0.05, 8, 0.37):
    for y in np.arange(0.05, 8, 0.41): assert BABY.room_of(x, y) == H.room_of(x, y) and BABY.free(x, y) == H.free(x, y)
assert [BABY.SWITCH[r] for r in range(4)] == [H.SWITCH[r] for r in range(4)]

# 2. the toddler world: the baby home inside it, unchanged where nothing was added
assert TODDLER.WALL.shape == (120, 80) and len(TODDLER.rooms) == 6
assert TODDLER.WORDS[:len(BABY.WORDS)] == BABY.WORDS                  # old words keep their ids
assert len(set(TODDLER.WORDS)) == len(TODDLER.WORDS)                  # no word twice
assert np.array_equal(TODDLER.WALL[:79, :], BABY.WALL[:79, :])          # west of the old outer wall: the same house
for r in range(4): assert TODDLER.rooms[r]['rect'] == BABY.rooms[r]['rect']

# 3. every door can be walked through, every room reaches every other, every stand is free and in its room
for a, b, (x, y) in TODDLER.doors: assert TODDLER.free(x, y), (a, b, x, y)
for r0 in range(6):
    for r1 in range(6):
        p = TODDLER.path(r0, r1); assert (len(p) == 0) == (r0 == r1)
        assert all(TODDLER.free(x, y) for x, y in p)
for r, s in TODDLER.STAND.items(): assert TODDLER.free(s[0], s[1]) and TODDLER.room_of(s[0], s[1]) == r, (r, s)
for r, (sx, sy) in TODDLER.SWITCH.items(): assert TODDLER.room_of(sx, sy) == r and math.hypot(sx - TODDLER.STAND[r][0], sy - TODDLER.STAND[r][1]) < 1.0
for r in range(6):                                                    # enough free floor in every room
    x0, y0, x1, y1 = TODDLER.rooms[r]['rect']; n = sum(TODDLER.free(x, y) for x in np.arange(x0 + 0.05, x1, RES) for y in np.arange(y0 + 0.05, y1, RES))
    assert n > 0.7 * (x1 - x0) * (y1 - y0) / RES ** 2, (r, n)

# 4. a toddler moment renders, things are where the world says, a hidden thing is not seen
from school.toddlerlife import ToddlerLife
L = ToddlerLife(3, 'gemini', talk=True); m = L.moment()
assert m['colour'].shape[0] > 0 and set(m['check']['things']) == set(TODDLER.movable) and len(m['check']['lights']) == 6
assert 'teddy' in [t[0] for t in L.things_now()]
bx, by, _ = L.pos['toybox']; L.move_thing('teddy', bx, by, hide=True)
assert 'teddy' not in [t[0] for t in L.things_now()] and L.moment()['check']['things']['teddy'][2]
L.move_thing('teddy', 9.0, 6.0); assert L.pos['teddy'][2] == 5 and not L.moment()['check']['things']['teddy'][2]

# 5. a self grows words: old words keep their weights exactly, new words start unknown (never said yet)
from livingnet.net5 import LivingNet5
torch.manual_seed(0); n = LivingNet5(len(BABY.WORDS), d_eye=64, H=32, steps=2, batch=2, talk=True, think=True); n.mem.said = torch.rand(5, len(BABY.WORDS))
p = '/tmp/test_world_self.pt'; n.save_self(p); g = LivingNet5.load_self(p, V=len(TODDLER.WORDS)); a, b = n.state_dict(), g.state_dict(); V0 = len(BABY.WORDS)
assert g.V == g.mem.V == len(TODDLER.WORDS) and torch.equal(a['wemb.weight'], b['wemb.weight'][:V0]) and torch.equal(a['out_words.weight'], b['out_words.weight'][:V0])
assert float(b['out_words.bias'][V0:].max()) <= float(a['out_words.bias'].min()) + 1e-6 and torch.equal(g.mem.said[:, :V0], n.mem.said) and float(g.mem.said[:, V0:].abs().sum()) == 0
assert all(torch.equal(a[k], b[k]) for k in a if k not in ('wemb.weight', 'out_words.weight', 'out_words.bias'))
try: LivingNet5.load_self(p, V=V0 - 1); raise SystemExit('a self must never lose words')
except AssertionError: pass
os.remove(p)
print('test_world: all ok')
