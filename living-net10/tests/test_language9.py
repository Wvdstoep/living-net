"""(life 9 step 8) the detached next-word readout: it learns the order of words from the diary at night, its score and the four baselines
are reported, it beats the last-word table where the next word depends on the word BEFORE the last one, it goes into the self file and
comes back, and a grown vocabulary restarts it; nothing of the self's weights changes in its night."""
import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.language9 import language_night, NextWord, _samples, lang_state, lang_restore


def main():
    V = 12; net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, think=False); net.lang_on = True
    rng = np.random.default_rng(0)
    # the diary: sentences 'A x B' and 'C x D' (one word a moment, a pause of 2-4 moments between): the word after x depends on the word before x
    A, X, B, C, D = 1, 2, 3, 4, 5
    def sentence():
        return [A, X, B] if rng.random() < 0.5 else [C, X, D]
    for day in (1, 2, 3):
        net.mem.day = day; net.new_day(); hour = 9.0
        for s in range(60):
            for w in sentence(): net.tick(None, None, None, hour, voices=[voice([w], who=0)], cell=int(rng.integers(8))); hour += 0.01
            for _ in range(int(rng.integers(2, 5))): net.tick(None, None, None, hour, voices=[], cell=int(rng.integers(8))); hour += 0.01
    d = net.diary; N = len(d['day']); S = _samples(d, N); assert len(S) > 300, len(S)
    assert all(nw and all(0 <= w < V for w, _ in nw) for _, nw, _ in S)
    w0 = {k: v.clone() for k, v in net.state_dict().items()}
    st = None
    for _ in range(6): st = language_night(net, steps=60, batch=32, seed=_)
    print('night', json.dumps(st))
    assert st['n'] == len(S) and st['nHeld'] > 0 and set(st['top1']) == {'read', 'shuf', 'freq', 'last', 'scene'}
    assert all(torch.equal(w0[k], v) for k, v in net.state_dict().items() if not k.startswith('lang.')), 'the self changed in the readout night'
    assert st['top1']['read'] > st['top1']['last'] and st['lp']['read'] > st['lp']['last'], st   # the last-word table cannot tell B from D after x; the state can
    assert st['top1']['read'] > st['top1']['shuf'] and 'freq' in st['beats'] and 'last' in st['beats'], st
    # the readout in the day: a probability over the words from the live state
    p = net.lang.predict(net.h); assert p.shape == (V,) and abs(float(p.sum()) - 1.0) < 1e-4
    # the self file carries it, apart from the weights
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, 'self.pt'); net.save_self(f); s = torch.load(f, weights_only=False)
        assert not any(k.startswith('lang.') for k in s['weights']) and s['lang']['V'] == V and s['lang_on'] is True
        net2 = LivingNet5.load_self(f); assert net2.lang is not None and net2.lang_on and len(net2.lang_hist) == 6
        assert torch.allclose(net2.lang.predict(net.h), p)
        net3 = LivingNet5.load_self(f, V=V + 3); assert net3.lang.V == V + 3 and net3.lang_hist[-1].get('restart'), net3.lang_hist[-1]   # a grown vocabulary: a fresh readout
    # too few words: the night says so and nothing breaks
    net4 = LivingNet5(V, home=Home(0, 0, 4, 2), seed=2, steps=2, window=6, burn=1, batch=4, carry=True, talk=True); net4.mem.day = 1
    for _ in range(30): net4.tick(None, None, None, 9.0, voices=[], cell=0)
    assert language_night(net4).get('skipped')
    print('test_language9 ok: read', st['top1']['read'], 'last', st['top1']['last'], 'freq', st['top1']['freq'], 'scene', st['top1']['scene'], 'shuf', st['top1']['shuf'], 'beats', st['beats'])


if __name__ == '__main__': main()
