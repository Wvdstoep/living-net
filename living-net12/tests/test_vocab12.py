"""life 12 S2: the open vocabulary. Run from living-net12 (PYTHONPATH=../living-net-eval/pylib, ulimit -v 8000000).
1. the growing word table: base ids kept, new words get the next id only while open, bounded by V_MAX, restored from a saved list
2. the clip bank: per-word cap, total cap, by_id for the mouth, save and load
3. a real home with the speaking parent and the open vocabulary: in 300 moments words outside the base (the, is, that, ...) are labelled
   in the moments they are said, get ids >= the base, and their clips are banked; the family's ear extended with the clips hears a
   held-out clip of a new word as that word more often than chance
4. a self born with V_MAX slots takes a moment with a new id and runs the mouth's word lesson from the clips
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
T0 = time.time()
import school.homelife as HL
from school.homelife import WID, Home9
from school.vocab12 import GrowingWID, Clips, Listener12, cut_word, V_MAX

# 1. the table
assert isinstance(WID, GrowingWID) and not WID.open and len(WID) == 117, (type(WID), len(WID))
assert WID['ball'] < 117 and WID.id('zebra') is None
try: WID['zebra']; assert False, 'closed: no new word'
except KeyError: pass
G = GrowingWID({'a': 0, 'b': 1}); G.open = True; assert G['c'] == 2 and G['c'] == 2 and G.id('d') == 3 and G.words == ['a', 'b', 'c', 'd'] and G.added == 2
G.V_MAX = 4; assert G.id('e') is None and len(G) == 4
G2 = GrowingWID({'a': 0, 'b': 1}); n = G2.restore(G.words); assert n == 4 and G2['d'] == 3 and not G2.open
print('1. the word table: base ids kept, grows only while open, bounded, restored')

# 2. the clips
C = Clips(per_word=3, cap=5); x = np.zeros(16000, np.int16)
for i in range(5): assert C.add('the', x + i)
assert len(C.c['the']) == 3 and C.n == 3 and C.seen['the'] == 5
assert C.add('is', x) and C.add('cat', x) and not C.add('dog', x), C.stats()   # the total cap: no new word
assert C.add('is', x)   # a known word still turns over
b = C.by_id({'the': 7, 'is': 8, 'cat': 9}); assert set(b) == {7, 8} and len(b[7]) == 3, b.keys()
p = '/app/local/checks/life12/clips_test.npz'; C.save(p); C2 = Clips.load(p); assert set(C2.c) == {'the', 'is', 'cat'} and C2.n == C.n; os.remove(p)
w = np.random.default_rng(0).standard_normal(32000).astype(np.float32) * 0.3; c = cut_word(w, 0.5, 0.9); assert c.dtype == np.int16 and c.shape == (16000,)
print('2. the clip bank: caps, by_id, save and load, cut_word')

# 3. a real home
HL.OPEN_VOCAB = True; WID.open = True
L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L._day0 = 0; L.alone_every = 7
assert L.open_vocab and L.sp9 is not None and L.sp9.vocab is None, (L.open_vocab, L.sp9.vocab)
for d in range(20, 28):
    L.day = d; L.alone_day = False; L.circumstances()
    if L.circ['family_here']: break
L.hour = 14.0; L.driver = 'self'; L.alone_now = False; L.cmd = (0.0, 0.0, 0.0); L.lights = [True] * len(L.w.rooms); L._lights_prev = list(L.lights)
r = L.w.room_of(L.x, L.y); L.person = tuple(L.STAND[r][:2]); L.sp9.q.clear(); L.name_p = 0.0
if L.r9 is not None: L.r9.p = 0.0
from school.parent12 import Parent12
clips = Clips(); L.clips = clips; L.p12 = Parent12(L, mode='template', seed=3, every=(3, 6))
labels = []; ids = set()
for i in range(300):
    L.babbling = False; L.robot_said = None; L.last_guess = None; m = L.moment((0.0, 0.0, 0.0, 0.0))
    for w, who in m['words']:
        if who == 0: labels.append(w); j = WID.id(w); ids.add(j)
newl = [w for w in set(labels) if WID[w] >= 117]
print(f'   {len(labels)} labels, {len(set(labels))} distinct, {len(newl)} outside the base (e.g. {sorted(newl)[:8]}); table {len(WID)}; clips {clips.stats()} ({time.time() - T0:.0f}s)')
assert len(newl) >= 10 and max(ids) >= 117 and len(WID) == 117 + WID.added, (len(newl), max(ids), len(WID))
assert clips.stats()['words'] >= 20 and all(len(l) >= 1 for l in clips.c.values())
from school.run_life import listener
lis = listener('train', 'baby9', True); assert isinstance(lis, Listener12), type(lis)
words3 = [w for w in clips.words(4) if w not in lis.words0]; assert len(words3) >= 3, words3
hold = {w: clips.c[w].pop() for w in words3}; clips.n -= len(hold)                     # held-out: one saying of each, not in the ear
n = lis.extend(clips, at_least=3); assert n >= 3 and all(w in lis.words for w in words3), (n, lis.words[-5:])
from livingnet.mouth import to8k
hit = 0
for w, c in hold.items():
    g, cl = lis.hear(to8k(np.stack([c, c]).astype(np.int16))); hit += int(g == w or lis.guess == w)
print(f'   ear: {len(lis.words)} words ({n} from clips); held-out clips heard as their word or closest: {hit}/{len(hold)} ({time.time() - T0:.0f}s)')
assert hit >= max(1, len(hold) // 3), (hit, len(hold))
print('3. a real home: new words labelled with new ids, clips banked, the family ear grows and hears them')

# 4. a self with V_MAX slots
from livingnet.net5 import LivingNet5, Home, voice
torch.manual_seed(1)
net = LivingNet5(V_MAX, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=False, H=256); net.trained = True; net.word_in = False
assert net.V == V_MAX and net.mouth.wemb.weight.shape[0] == V_MAX + 1
net.new_day(); j = max(ids)
net.tick(look=None, words=None, hour=12.0, voices=[voice([j], who=0)], cell=0); net.note(said=False)
net.say_bank = clips.by_id(WID); assert len(net.say_bank) >= 10 and max(net.say_bank) >= 117; net.echo_len = 8000
l = net._word_loss(4); assert torch.isfinite(l), l
print('4. a self born with', V_MAX, 'word slots: a new id as input, the mouth lesson from', len(net.say_bank), 'clip words')
print(f'VOCAB12 OK ({time.time() - T0:.0f}s)')
