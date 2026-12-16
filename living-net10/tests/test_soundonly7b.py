"""(2026-12-13) SOUND ONLY, strict leak check: with word_in False the core's state does not depend on the word ids, the speaker tags
or the held word id (only on the sound); with word_in True it does (control); the word targets of the night still exist; save/load keeps it."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.body_state import Body
from livingnet.ear import Ear
from school.run_life import world_words
V = len(world_words('baby7', True))

def small(**kw):
    torch.manual_seed(0); n = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True, ears=Ear(d=32), ear_dim=32, **kw); n.body = Body(); return n

def state_after(net, voices, hold, snd):
    rec = {'look': None, 'voices': voices, 'cell': -1, 'hour': 12.0, 'body': None, 'sound': snd, 'hold': hold}
    with torch.no_grad(): h, _ = net._step(torch.zeros(1, net.H), net._pack([rec]))
    return h

def main():
    rng = np.random.default_rng(3); snd = (rng.standard_normal((2, 8000)) * 3000).astype(np.int16); snd2 = (rng.standard_normal((2, 8000)) * 3000).astype(np.int16)
    for word_in in (False, True):
        net = small(word_in=word_in)
        h0 = state_after(net, [], None, snd)
        h1 = state_after(net, [voice([5], who=0, loud=1.0)], None, snd)            # a word id + speaker tag
        h2 = state_after(net, [voice([9], who=1, loud=0.3), voice([2], who=0)], (7, 0), snd)   # other ids, a held word
        h3 = state_after(net, [], None, snd2)                                     # another sound
        dw = max(float((h1 - h0).abs().max()), float((h2 - h0).abs().max())); ds = float((h3 - h0).abs().max())
        print(f'word_in={word_in}: state change from word ids / tags / hold = {dw:.2e}, from the sound = {ds:.2e}')
        if word_in: assert dw > 1e-6, 'control: with word_in True the ids must matter'
        else: assert dw == 0.0 and ds > 1e-6, 'LEAK: with word_in False the ids / tags / hold must not reach the core, only the sound'
    net = small(word_in=False); net.new_day()
    for i in range(6): net.tick(None, None, None, 12.0, voices=[voice([5], who=0)] if i % 2 == 0 else [], cell=-1, sound=snd)
    for i in range(40): net.tick(None, None, (1.0, 1.0), 12.0, body=[0.0] * 11, own=[0.0] * 5, voices=[voice([5], who=0)] if i % 4 == 0 else [], cell=-1, sound=snd); net.note(said=i % 7 == 0, feel=[0.0, 0.0, 0.0], guess=None, wclose=0.0)
    net.keep_tol = 100; st = net.sleep(); n0 = st['night']                   # a sound-only night: the word output still trains on the family's words as TARGETS
    print('sound-only night:', {k: n0.get(k) for k in ('kept', 'why', 'before', 'after')}, 'words part', (n0.get('parts') or {}).get('words'))
    assert (n0.get('parts') or {}).get('words') is not None, 'the words target part must still exist in a sound-only night'
    assert net.diary['hold'][0] is None, 'SOUND ONLY (audit 13 Dec, section 16): no word is held in mind at all; the echo targets come from the voices'
    p = os.path.join(tempfile.mkdtemp(), 'self.pt'); net.save_self(p); net2 = LivingNet5.load_self(p)
    assert net2.word_in is False, 'save/load must keep word_in False'
    print('save/load keeps word_in False; hold written to the diary:', net.diary['hold'][0])
    print('soundonly7b ok')

if __name__ == '__main__': main()
