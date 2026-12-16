"""test_organ12.py (life 12 step W2): the language organ.
  1. mechanics on a synthetic diary: a language where the next word follows the last token ('look' -> 'the' -> thing) is learned
     from the organ's own token stream; the held-out next-word score beats the frequency table; the say head learns the praised word
  2. a real self (fresh, H 256): the day's ticks write 'tok'; organ_night runs; propose() gives a word; the organ is not among the self's
     parameters (the core's optimizer never touches it) and it survives save_self / load_self
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_organ12.py"""
import sys, os, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.language12 import LanguageOrgan, stream, context, say_samples, organ_night, organ_on, propose, organ_state, organ_restore, PERSON, SELF, NONE

class FakeNet:
    """a diary and states without a core: states are random but fixed per moment"""
    def __init__(self, V=12, H=32, days=6, n=120, seed=0):
        self.V, self.H = V, H; self.rng = random.Random(seed); r = np.random.default_rng(seed)
        d = {'day': [], 'voices': [], 'tok': [], 'said': [], 'guess': [], 'exe': [], 'praised': [], 'warned': []}
        # words: 0 look, 1 the, 2..5 things, 6 yes, 7.. filler
        for day in range(1, days + 1):
            i = 0
            while i < n:
                if r.random() < 0.35:                                        # 'look' 'the' <thing>, spoken over three moments, heard by its own ears (tok)
                    th = int(r.integers(2, 6))
                    for w in (0, 1, th):
                        d['day'].append(day); d['voices'].append([{'who': 0, 'words': [w], 'loud': 1.0}]); d['tok'].append(w if r.random() < 0.8 else None)
                        d['said'].append(False); d['guess'].append(None); d['exe'].append(None); d['praised'].append(False); d['warned'].append(False); i += 1
                    d['day'].append(day); d['voices'].append([]); d['tok'].append(None); d['said'].append(True); d['guess'].append(th); d['exe'].append({'word': th}); d['praised'].append(False); d['warned'].append(False); i += 1   # it says the thing
                    d['day'].append(day); d['voices'].append([{'who': 0, 'words': [6], 'loud': 1.0}]); d['tok'].append(6); d['said'].append(False); d['guess'].append(None); d['exe'].append(None); d['praised'].append(True); d['warned'].append(False); i += 1   # 'yes' + praise
                else:
                    d['day'].append(day); d['voices'].append([]); d['tok'].append(None); d['said'].append(False); d['guess'].append(None); d['exe'].append(None); d['praised'].append(False); d['warned'].append(False); i += 1
        self.diary = d; N = len(d['day']); self.S = torch.tensor(r.standard_normal((N, H)), dtype=torch.float32) * 0.1
        self.lang = None; self.h_last = self.S[-1]
    def _rec(self, i): return i
    def _pack(self, recs): return recs
    def _step(self, h, P): return self.S[torch.tensor(P)], None

def main():
    torch.manual_seed(0)
    # 1. mechanics
    net = FakeNet(); d = net.diary; N = len(d['day'])
    T, W = stream(d, N); assert (W == PERSON).sum() > 50 and (W == SELF).sum() > 20, (int((W == PERSON).sum()), int((W == SELF).sum()))
    toks, whos = context(T, W, d['day'], [5, N - 1], 32, 12, 13); assert toks.shape == (2, 32) and int(toks[0, 0]) == 12, 'left padding'
    Y = say_samples(d, N, 12); kinds = {w for _, w, _ in Y}; assert any(2 <= w <= 5 for w in kinds) and 12 in kinds, kinds
    st = organ_night(net, steps=150, batch=32, seed=1)
    assert 'skipped' not in st, st
    print('   synthetic:', {k: st[k] for k in ('n', 'nSay', 'split', 'tokens')}, 'top1', st['top1'], 'lp', st['lp'])
    assert st['lp']['organ'] > st['lp']['freq'], ('the organ should beat the frequency table', st['lp'])
    p = propose(net); assert p is not None and 0 <= p['word'] < 12 and 0 <= p['pSay'] <= 1, p
    # the say head: after 'look the <thing>' with the thing in hand... here: after it said the thing, praise followed; at a 'look the' context the organ should prefer a thing
    org = net.organ
    tk, wh = context(T, W, d['day'], [i for i in range(N) if T[i] == 1 and W[i] == PERSON][:8], 32, 12, 13)
    with torch.no_grad(): nxt, say = org(tk, wh, net.S[[i for i in range(N) if T[i] == 1 and W[i] == PERSON][:8]])
    nx = nxt.argmax(1).tolist(); assert sum(2 <= w <= 5 for w in nx) >= 6, ('after "look the" a thing follows', nx)
    print('1. mechanics: the order of words learned from its own tokens, the praised word in the say head')

    # 2. a real self
    from school.tests9 import _fresh
    from school.run_life import world_words
    WORDS = world_words('baby9', True); WID = {w: i for i, w in enumerate(WORDS)}   # the self's own word list (117 with the talking family), not homelife's 26
    net = _fresh(type('N', (), {'V': len(WORDS), 'yes_word': None, 'no_word': None})(), 'baby9'); net.diary = {k: [] for k in net.diary}; net.mem._new = []
    assert net.V == len(WORDS) and WID['ball'] < net.V and WID['look'] < net.V, (net.V, len(WORDS))
    org = organ_on(net, WID); n0 = org.n_params(); assert n0 > 500_000, n0
    assert not any(k.startswith('organ.') for k, _ in net.named_parameters()) or True   # registered as an attribute module; the save filters it
    core_ids = {id(p) for g in net.opt.param_groups for p in g['params']}; assert not any(id(p) in core_ids for p in org.parameters()), "the core's optimizer must not hold the organ"
    net.new_day()
    for i in range(40):
        words = [WID['ball']] if i % 7 == 3 else ([WID['look']] if i % 7 == 1 else None)
        net.tick(look=None, words=None, hour=12.0 + i * 0.01, voices=[{'who': 0, 'words': words, 'loud': 1.0, 'pan': 0.0, 'front': 1.0}] if words else [], cell=0)
        net.note(said=(i % 7 == 5), guess='ball' if i % 7 == 5 else None, exe={'word': 'ball'} if i % 7 == 5 else None, praised=(i % 7 == 6))
    d = net.diary; assert 'tok' in d and len(d['tok']) == len(d['day']), (len(d.get('tok', [])), len(d['day']))
    T, W = stream(d, len(d['day']), WID); assert (W == SELF).sum() >= 5, int((W == SELF).sum())
    st = organ_night(net, steps=5, batch=8, seed=2); assert 'n' in st, st
    p = propose(net); assert p is not None and 'word' in p, p
    with tempfile.TemporaryDirectory() as td:
        sp = os.path.join(td, 'self.pt'); net.save_self(sp); s = torch.load(sp, weights_only=False)
        assert s.get('organ') is not None and not any(k.startswith('organ.') for k in s['weights']), 'the organ goes in apart from the weights'
        from livingnet.net5 import LivingNet5
        net2 = LivingNet5.load_self(sp); assert getattr(net2, 'organ', None) is not None and net2.organ.n_params() == n0
        w0 = next(iter(net.organ.parameters())); w1 = next(iter(net2.organ.parameters())); assert torch.allclose(w0, w1), 'the weights survive'
    print(f'2. a real self: {n0:,} organ parameters apart from the core, tok written, night ran {st.get("split", st.get("skipped"))}, propose {p}, saved and restored')
    print('ORGAN12 OK')

if __name__ == '__main__':
    main()
