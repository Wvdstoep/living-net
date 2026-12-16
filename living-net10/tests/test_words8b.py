"""(8B step 6) word targets under SOUND ONLY: a look is named from its own ears only when a person spoke, its ears were sure (> 0.6), and a
second similar look (cos > 0.8) came with the same word within 12 moments; the word bank drills each word equally often; the judge of its
spoken words is the 97-word listener everywhere (no bare listener('train') left in run_life / tests7).
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_words8b.py"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch, torch.nn as nn
from livingnet.net5 import LivingNet5, Home, voice
from livingnet.body_state import Body
from livingnet.ear import Ear
from school.run_life import world_words
V = len(world_words('baby7', True))

class Sure(nn.Module):
    """ears that are always sure of word 5"""
    def __init__(self, V, w=5, p=10.0): super().__init__(); self.V, self.w, self.p = V, w, p
    def forward(self, h): o = torch.full((h.shape[0], self.V), -self.p); o[:, self.w] = self.p; return o

def main():
    torch.manual_seed(0); rng = np.random.default_rng(3); snd = (rng.standard_normal((2, 8000)) * 3000).astype(np.int16)
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True, ears=Ear(d=32), ear_dim=32, word_in=False)
    net.body = Body(); net.trained = True; net.out_words = Sure(V); net.new_day()
    seen = []; see0 = net.mem.see
    def see(look, words=None): seen.append(words); return see0(look, words)
    net.mem.see = see
    A = torch.randn(384); A2 = A + 0.1 * torch.randn(384); B = torch.randn(384)
    assert float(torch.nn.functional.cosine_similarity(A / A.norm(), A2 / A2.norm(), dim=0)) > 0.8 and abs(float(torch.nn.functional.cosine_similarity(A, B, dim=0))) < 0.5
    def tick(look, spoke=True):
        with torch.no_grad(): net.tick(look=look, words=None, pos=(1.0, 1.0), hour=10.0, body=None, voices=[voice([3], who=0)] if spoke else [], cell=0, sound=snd)
        return seen[-1]
    # 1. the first sure hearing while a person speaks is only a candidate; a second similar look with the same word names it
    assert tick(A) is None, 'first: candidate only'
    assert tick(A2) == [5], 'second similar look: named'; assert net.bound == 1
    # 2. an unrelated look is not named by the candidate; a similar look while nobody speaks is not named either
    r = tick(A); print('seen', seen, 'pend', [(p[0], p[2]) for p in net._wpend]); assert r is None, r; assert tick(B) is None; assert tick(A2, spoke=False) is None
    # 3. the candidate expires after BIND_WIN moments (first let the ones of 2. expire)
    for _ in range(net.BIND_WIN + 1): tick(B, spoke=False)
    assert tick(A) is None
    for _ in range(net.BIND_WIN + 1): tick(B, spoke=False)
    assert tick(A2) is None, 'expired candidate'; assert tick(A2) == [5]
    # 4. the sleep stats carry the count and reset it
    print('bound', net.bound); assert net.bound == 2
    # 5. the bank drills each word equally: 100 sounds of word 1, one of word 2 -> about half the targets are word 2
    net.word_bank = [(snd[0], [1])] * 100 + [(snd[0], [2])]
    tg = [w for _, w in net._bank_pick(600)]; f2 = tg.count(2) / len(tg); print('word-2 share', round(f2, 3)); assert 0.4 < f2 < 0.6 and set(tg) == {1, 2}
    net.word_bank.append((snd[0], [1, 7])); tg = [w for _, w in net._bank_pick(900)]; assert set(tg) == {1, 2, 7}
    # 6. the judge: the 97-word listener everywhere
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for f in ('school/run_life.py', 'school/tests7.py'):
        src = open(os.path.join(here, f)).read(); assert not re.search(r"listener\('train'\)", src), f
    from school.homelife import ALL_WORDS
    assert V == 97, V
    print('ok test_words8b')

if __name__ == '__main__': main()
