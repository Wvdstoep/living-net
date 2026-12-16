"""test_regime8.py (life 8): the learning regime.
  1. word bank: moments where a person spoke with sound go into net.word_bank (bank_today), and _bank_loss learns to name a word
     from the sound alone (two made-up 'words', many speakers): after 60 steps the loss halves and fresh clips are named.
  2. family naming: in the family home with family_here, the family names the thing in its view (family_stats['named'] > 0,
     sentences come without an event) and the words of the sentence reach the self as voices.
  3. bump reflex: three bumps in ten moments make Talk take the body for four moments (exe['reflex'] == 'bump', a turn then a step).
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_regime8.py"""
import sys, os, math, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.ear import Ear
from livingnet.body_state import Body

# ---- 1. the word bank -------------------------------------------------------------------------------------------------------
rng = np.random.default_rng(0); SR = 16000; L = 8000
def clip(freq):
    t = np.arange(L) / SR; a = rng.uniform(3000, 9000); ph = rng.uniform(0, 6.28)
    return (a * np.sin(2 * np.pi * freq * t + ph) * (1 + 0.3 * np.sin(2 * np.pi * rng.uniform(2, 6) * t)) + rng.normal(0, 300, L)).astype(np.float32)
torch.manual_seed(0); net = LivingNet5(8, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, ears=Ear(d=32), ear_dim=32, lr=3e-3)
net.new_day()
for i in range(40):
    wid = 2 if i % 2 == 0 else 5; c = clip(300 if wid == 2 else 2000); st = np.stack([c, c]).astype(np.int16)
    voices = [voice([wid], who=0)] if i % 4 != 3 else []            # every fourth moment: sound, nobody spoke
    net.tick(look=None, words=None, pos=(1.0, 1.0), hour=10.0, body=None, voices=voices, cell=0, sound=st)
n = net.bank_today(); print('bank today', n, 'of 40 moments'); assert n == 30, n
assert all(isinstance(s, np.ndarray) and s.dtype == np.int16 and ws in ([2], [5]) for s, ws in net.word_bank), net.word_bank[0][1]
assert net.bank_today() == 30 and len(net.word_bank) == 60                                # a second pass adds today again (run_life calls it once a day)
net.word_bank = net.word_bank[:30]
l0 = float(net._bank_loss(16))
for _ in range(60): net.opt.zero_grad(); l = net._bank_loss(16); l.backward(); net.opt.step()
l1 = float(net._bank_loss(16)); print('bank loss %.3f -> %.3f' % (l0, l1)); assert l1 < l0 * 0.5, (l0, l1)
with torch.no_grad():
    ok = 0
    for wid in (2, 5):
        for _ in range(10):
            c = clip(300 if wid == 2 else 2000); st = np.stack([c, c]).astype(np.int16)
            h = net._step(torch.zeros(1, net.H), net._pack([{'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st}]))[0]
            ok += int(net.out_words(h)[0].argmax()) == wid
print('fresh clips named', ok, '/ 20'); assert ok >= 17, ok
st = net.sleep(); assert st.get('bank') == 30, st
print('word bank ok')

# ---- 2. the family names what it looks at ------------------------------------------------------------------------------------
from school.run_life import world_words, listener
from school.homelife import Home7
from school.talk import Talk
V = len(world_words('baby7', True)); torch.manual_seed(0)
net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
L7 = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L7.day = 5; L7.circumstances(); L7.circ['broken'] = set(); L7.circ['family_here'] = True; L7.driver = 'self'; L7.hour = 10.0
L7.h = math.atan2(5.0 - L7.y, 2.8 - L7.x)                                     # facing the dog in the bedroom (the teddy is too low to be in the picture from here)
assert L7.name_p > 0, L7.name_p
named_words = 0; seen = set()
for i in range(150):
    th = L7.sees()
    m = L7.moment((0.0, 0.0, 0.0, 0.0) if i % 25 else (0.0, 15.0, 0.0, 0.0), [])
    if th is not None: seen.add(th)
    named_words += len([w for w, who in m.get('words', []) if who == 0 and w is not None])
fs = L7.family_stats; print('family stats', fs, 'things seen', sorted(seen))
assert fs.get('named', 0) > 0, fs; assert fs['sentences'] >= fs['named'], fs
assert named_words > 0, named_words
print('family naming ok')

# ---- 3. the bump reflex ------------------------------------------------------------------------------------------------------
L7.driver = 'self'; L7.circ['family_here'] = False
tk = Talk(net, L7, False, listener('train', 'baby7', True), seed=3); net.new_day()
assert tk.reflex == [] and tk.bumps == []
reflexed = []
for i in range(14):
    m = L7.moment((0.0, 0.0, 0.0, 0.0), [])
    m['check']['bump'] = i < 3                                                   # three bumps in the first three moments
    m['move'] = [0.0, 0.0, 0.0, 0.0]
    tk.moment(m)
    exe = net.diary['exe'][-1]; reflexed.append(exe.get('reflex'))
print('reflex per moment', reflexed)
free = [d['free'] for d in net.diary['dec'][-14:]]; print('free per moment', free)
if all(free[:8]):
    assert reflexed[2] == 'bump' or reflexed[3] == 'bump', reflexed                  # it fires as soon as the third bump is in
    k = reflexed.index('bump'); assert reflexed[k:k + 4] == ['bump'] * 4, reflexed    # and holds the body for four moments
    cmds = [d['cmd'] for d in net.diary['exe'][-14:]][k:k + 4]; print('reflex commands', cmds)
    assert all(abs(c[1]) == 45.0 and c[0] == 0.0 for c in cmds[:3]) and cmds[3][0] == 0.4 and cmds[3][1] == 0.0, cmds
    assert reflexed[k + 4] is None and tk.reflex == [], (reflexed, tk.reflex)
    print('bump reflex ok')
else:
    print('bump reflex: the self was not free this day (carried), reflex skipped as designed; reflexed =', reflexed)
    assert not any(reflexed), reflexed
print('regime8 ok')
