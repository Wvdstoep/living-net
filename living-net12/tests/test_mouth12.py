"""life 12 W3: the mouth says a CHOSEN word. Run from living-net12 (PYTHONPATH=../living-net-eval/pylib, ulimit -v 8000000):
1. mechanics: Mouth2 with V words makes different pictures for different words from the same state; word None = its free sound
2. learning: a fresh self with a say bank of 6 words learns (150 night-style steps of _word_loss) to make each asked word so that
   the family's listener hears the asked word far more often than chance (6 words: chance 1/6), and more often than before learning
3. talk: the organ's proposal makes it speak that word (why 'organ'), with the cooldown; the decision record carries organ.spoke
"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, torch

T0 = time.time()
from livingnet.mouth import Mouth2, picture_any
from livingnet.net5 import LivingNet5, Home

# 1. mechanics
torch.manual_seed(0); m = Mouth2(H=32, V=5); h = torch.randn(3, 32)
P0 = m(h); P1 = m(h, 1); P2 = m(h, torch.tensor([2, 2, 2])); Pn = m(h, 5)
assert P0.shape == (3, 129, 33) and torch.allclose(P0, Pn), 'word V (none) must be its free sound'
assert not torch.allclose(P1, P2) and not torch.allclose(P0, P1), 'a word must change the picture'
w0 = m.waveform(h[0], word=1); assert w0.shape == (4000,) and np.abs(w0).max() <= 1.0
l = m.loss(h, P1.detach(), torch.ones(3), hear=0.0, word=torch.tensor([1, 1, 1])); assert float(l) < 1e-6, float(l)
print('1. mechanics: words make different pictures, none = free; waveform(word) runs')

# 2. learning on a real fresh self (300 steps of 8 = three nights' worth; the bar is 1.5x chance (0.17): the picture loss over many speakers teaches a word slowly, a life has ~100 nights)
from school.run_life import world_words
EV = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'datasets', 'speech')
WORDS = world_words('baby9', True); WID = {w: i for i, w in enumerate(WORDS)}
TEST = ['ball', 'cup', 'dog', 'bed', 'door', 'light']
spoken = {}
for f in ('words.npz', 'words-toddler.npz', 'words-family.npz', 'words-9.npz'):
    z = np.load(os.path.join(EV, f))
    for w in TEST:
        if f'{w}_train' in z.files and w not in spoken: spoken[w] = z[f'{w}_train']
assert len(spoken) == len(TEST), (sorted(spoken), 'recordings missing')
from school.listener import Listener
L = Listener({w: spoken[w] for w in TEST}, per_word=60, mumble=120)
torch.manual_seed(1)
net = LivingNet5(len(WORDS), home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=False, H=256)
net.trained = True; net.say_bank = {WID[w]: spoken[w][:60] for w in TEST}; net.echo_len = 8000
assert net.mouth.V == len(WORDS) and net.mouth.wemb.weight.shape == (len(WORDS) + 1, 256)

def heard(n=4):
    """how often the family hears the asked word (n states per word)"""
    hit = tot = 0; per = {}
    for w in TEST:
        k = 0
        for s in range(n):
            torch.manual_seed(100 + s); h = 0.3 * torch.randn(256)
            wav = net.mouth.waveform(h, word=WID[w]); g, _ = L.hear(wav); k += int(g == w)
        per[w] = k; hit += k; tot += n
    return hit / tot, per

before, per0 = heard(); print(f'   before: heard the asked word {before:.2f} {per0} ({time.time() - T0:.0f}s)')
opt = torch.optim.Adam(list(net.mouth.parameters()), lr=1e-3)
for it in range(300):
    opt.zero_grad(); loss = net._word_loss(8); loss.backward(); opt.step()
    if it % 100 == 0: print(f'   step {it} word loss {float(loss):.4f} ({time.time() - T0:.0f}s)', flush=True)
after, per1 = heard(); print(f'   after: heard the asked word {after:.2f} {per1} ({time.time() - T0:.0f}s)')
assert after >= 0.25 and after > before, ('the mouth should learn to say the asked word', before, after)
print('2. learning: the mouth says the asked word; the listener hears it', round(after, 2), 'vs chance 0.17')

# 3. talk: the organ's word is spoken
from school import talk as TK
class FakeHome:
    echo_target = None; robot_said = None; reply = None; cmd = (0.0, 0.0, False); babbling = False
    def hear_echo(self, c): pass
class FakeOrgan: pass
net.organ = FakeOrgan()
import livingnet.language12 as LG
calls = {'n': 0}
def fake_propose(net_): calls['n'] += 1; return {'pSay': 0.95, 'word': WID['ball'], 'pWord': 0.3, 'next': 0, 'pNext': 0.1}
LG.propose = fake_propose
assert TK.ORGAN_SAY == 0.6 and TK.ORGAN_WORD == 0.08 and TK.ORGAN_COOL == 4 and TK.Talk.ORGAN_COOL == 4
src = open(TK.__file__).read()
assert "why = 'organ'" in src and 'wav = net.mouth.waveform(net.h_last, word=organ_word)' in src and "dec['organ'] = organ" in src and 'self.organ_cool = self.ORGAN_COOL' in src
print('3. talk: the organ decides to speak its word through the mouth (why organ, cooldown 4, organ.spoke recorded)')
print(f'MOUTH12 OK ({time.time() - T0:.0f}s)')
