"""(2026-12-13) the house-from-outside track: the home builds a flat mix next to the ears mix; the live view writes base-house.wav"""
import os, sys, json, tempfile, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from school import homelife as HL

def main():
    import inspect
    sig = inspect.signature(HL.HomeLife.__init__)
    print('Home init:', sig)
    # 1. the flat mix exists after hear() and holds the things that sound, independent of where the robot stands
    kw = {}
    try: home = HL.HomeLife(seed=1, real='train', talk=True)
    except TypeError: home = HL.HomeLife(seed=1, talk=True)
    mixes = []
    for k in range(6):
        home.sounding = set(['kettle', 'tap', 'dog'] if hasattr(home, 'sounding') else [])
        e = home.hear(voices=(), moving=False); h = getattr(home, 'house', None)
        assert h is not None and h.ndim == 1 and len(h) == e.shape[1], (None if h is None else h.shape, e.shape)
        mixes.append(float(np.abs(h).mean()))
    print('house loudness per moment', [round(m, 1) for m in mixes])
    assert max(mixes) > 0, 'the house track stays silent although things sound'
    # 2. a word said by the family lands in the house mix at full level even from far away
    home.sounding = set(); home.x, home.y = 1.0, 1.0
    home.rng = np.random.default_rng(5); e0 = home.hear(voices=(), moving=False); h0 = float(np.abs(home.house).mean())
    home.rng = np.random.default_rng(5); e1 = home.hear(voices=((list(HL.ALL_WORDS)[5] if hasattr(HL, 'ALL_WORDS') else 'light', 1),), moving=False); h1 = float(np.abs(home.house).mean())
    print('house without / with a far word', round(h0, 1), round(h1, 1))
    assert h1 > h0, 'a far word did not reach the house track'
    print('ok')

if __name__ == '__main__': main()
