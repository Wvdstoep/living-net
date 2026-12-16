"""test_hear7b.py (7B): the nightly word-recognition replay. Two made-up 'words' (a 300 Hz hum, a 2 kHz whistle) from 'many speakers'
(random phase, loudness, noise); after 60 steps on _hear_loss alone the word head names fresh clips right from the sound alone.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_hear7b.py"""
import sys, os, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from livingnet.net5 import LivingNet5, Home
from livingnet.ear import Ear

rng = np.random.default_rng(0); SR = 16000; L = 8000
def clip(freq):
    t = np.arange(L) / SR; a = rng.uniform(3000, 9000); ph = rng.uniform(0, 6.28)
    return (a * np.sin(2 * np.pi * freq * t + ph) * (1 + 0.3 * np.sin(2 * np.pi * rng.uniform(2, 6) * t)) + rng.normal(0, 300, L)).astype(np.float32)
bank = {2: [clip(300) for _ in range(40)], 5: [clip(2000) for _ in range(40)]}
torch.manual_seed(0); net = LivingNet5(8, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, ears=Ear(d=32), ear_dim=32, lr=3e-3)
net.echo_bank = bank; net.echo_len = L
l0 = float(net._hear_loss(16))
for _ in range(60): net.opt.zero_grad(); l = net._hear_loss(16); l.backward(); net.opt.step()
l1 = float(net._hear_loss(16)); print('hear loss %.3f -> %.3f' % (l0, l1))
assert l1 < l0 * 0.5, (l0, l1)
net.echo_bank = {2: [clip(300) for _ in range(10)], 5: [clip(2000) for _ in range(10)]}      # fresh speakers
with torch.no_grad():
    ok = 0
    for wid in (2, 5):
        for c in net.echo_bank[wid]:
            st = np.stack([c, c]).astype(np.int16); h = net._step(torch.zeros(1, net.H), net._pack([{'look': None, 'voices': [], 'cell': -1, 'hour': 12.0, 'body': None, 'sound': st}]))[0]
            ok += int(net.out_words(h)[0].argmax()) == wid
print('fresh clips named', ok, '/ 20'); assert ok >= 18, ok
print('hear7b ok')
