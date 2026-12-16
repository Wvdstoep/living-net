"""(life 9 step 5) the family that wants things: every routine runs to its end with records by = person (search with the wrong place
first, carry with a drop and a second try, the jar that opens after failed tries, stack and topple and up again, tidy up); give-and-take
needs the baby's hand (it takes the thing, gives it back); out of reach: what it did is counted; joint attention: the caregiver names
what the baby looks at; the person is in the picture; the day's numbers in the log shape; a routine is cut when they pick it up.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_family9.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np

class Fixed:
    """a random source that always picks the first option and the low number (for the forced branches)"""
    def random(self): return 0.0
    def choice(self, a, p=None): return a[0]
    def integers(self, lo, hi=None): return lo if hi is not None else 0
    def uniform(self, a, b): return a

def main():
    from school.homelife import Home9
    from school.routines9 import Routines9
    random.seed(0)
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 20; L.circumstances(); L.circ['family_here'] = True; L.hour = 11.0
    R = L.r9; T = L.t9; assert isinstance(R, Routines9) and L.sp9 is not None
    L.driver = 'self'; L.alone_now = False
    def run(n, hand=(1.0, 0.0, False), until=None):
        out = []
        for _ in range(n):
            L.cmd = (0.0, 0.0, False); L.hand_cmd = hand; mv, said, p = L._free_step(); L.hand_cmd = hand; m = L.moment(mv, said); out.append(m)
            if until is not None and until(): break
        return out
    def start(kind):
        R.px, R.py = L.person; R.cur = getattr(R, 'r_' + kind)(); R.kind = kind; R.st['runs'][kind] = R.st['runs'].get(kind, 0) + 1
    def kinds(ms): return [c['kind'] for m in ms for c in (m['check']['change'] or []) if c['by'] == 'person']
    # 1. search: the wrong place first, then the keys out of the jar, shown, back in, the lid shut
    L.x, L.y, L.h = 3.0, 1.0, math.pi; L.person = (2.6, 1.2); start('search'); ms = run(120, until=lambda: R.cur is None)
    k = kinds(ms); assert R.cur is None and 'open' in k and 'out' in k and 'shake' in k and 'in' in k and T.inside.get('keys') == 'jar' and not T.open['jar'] and R.st['done'].get('search') == 1, (k, T.inside.get('keys'), T.open)
    assert any(m['check']['family9']['routine'] == 'search' for m in ms) and ms[-1]['check']['family9']['held'] is None
    said = [u['text'] for u in L.sp9.q] + ([L.sp9.out[3]] if L.sp9.out else []); assert R.st['personChanges'] >= 4
    # 2. carry: the cup to the tap, filled, back on the table; forced: it drops on the way (spill), and again
    L.person = (2.6, 1.2); start('carry'); ms = run(200, until=lambda: R.cur is None); k = kinds(ms)
    assert 'fill' in k and 'put' in k and T.on.get('cup') == 'table' and R.st['done'].get('carry') == 1, (k, T.on.get('cup'))
    rng0 = R.rng; R.rng = Fixed(); L.person = (2.6, 1.2); start('carry'); ms = run(260, until=lambda: R.cur is None); k = kinds(ms); R.rng = rng0
    assert 'drop' in k and 'spill' in k and R.st['fails'] == 1 and k.count('fill') >= 1 and T.on.get('cup') == 'table', (k, R.st['fails'])
    # 3. the jar: tries that fail, then open
    L.person = (2.6, 1.2); start('jar'); ms = run(120, until=lambda: R.cur is None); k = kinds(ms)
    assert 'try' in k and 'open' in k and T.open['jar'] and R.st['tries'] >= 1 and R.st['done'].get('jar') == 1 and T.on.get('jar') == 'table', (k, T.open, T.on.get('jar'))
    # 4. stack, topple, up again (the bedroom)
    L.x, L.y, L.h = 3.0, 6.5, math.pi; L.person = (2.8, 6.2); start('stack'); ms = run(200, until=lambda: R.cur is None); k = kinds(ms)
    assert k.count('stack') >= 2 and ('topple' in k or 'fall' in k) and R.st['done'].get('stack') == 1, k
    # 5. tidy up in the evening: the duck in its box, the lid shut, the book on the sofa
    T._free('duck'); L.pos['duck'] = (2.4, 6.6, 2); T.z['duck'] = 0.0; T._sync_hidden(); T._free('book'); L.pos['book'] = (6.0, 2.0, 1); T.z['book'] = 0.0
    L.hour = 19.0; L.person = (2.8, 6.2); start('tidy'); ms = run(200, until=lambda: R.cur is None); k = kinds(ms)
    assert T.inside.get('duck') == 'box' and not T.open['box'] and T.on.get('book') == 'sofa' and R.st['done'].get('tidy') == 1 and R.tidy_done, (k, T.inside.get('duck'), T.on.get('book'))
    L.hour = 11.0
    # 6. give-and-take: the ball held out at its hand; it grasps; asked for it back, it lets go; the person takes it
    L.x, L.y, L.h = 2.0, 6.8, 0.0; L.person = (3.5, 7.0); T._free('ball'); L.pos['ball'] = (3.2, 6.4, 2); T.z['ball'] = 0.0; L.rolling.pop('ball', None)
    start('give'); g = R.st['give']; took = None
    for _ in range(120):
        hand = (1.0, 0.0, True) if L.held is not None else (1.0, 0.0, False)   # it keeps what it holds
        if g['offered'] == 1 and L.held is None and g['took'] == 0: hand = (1.0, 1.0, True)
        if g['asked'] == 1: hand = (1.0, 0.0, False)
        run(1, hand=hand)
        if g['took'] == 1 and took is None: took = L.held
        if R.cur is None: break
    assert took is not None and g['offered'] == 1 and g['took'] == 1 and g['asked'] == 1 and g['gave'] == 1 and L.held is None and R.held is None and R.st['done'].get('give') == 1, (g, took, L.held)
    # 7. out of reach: ten moments watching; it reaches (counted), then the thing is offered
    L.x, L.y, L.h = 2.0, 6.8, 0.0; L.person = (3.5, 7.0); R.st['give'] = {k: 0 for k in g}; start('far'); f = R.st['far']
    for _ in range(140):
        run(1, hand=(1.0, 1.0, False) if f['n'] == 1 and R.st['give']['offered'] == 0 else (1.0, 0.0, False))
        if R.cur is None: break
    assert f['n'] == 1 and f['reached'] == 1 and R.st['give']['offered'] == 1 and R.st['give']['refused'] == 1 and R.cur is None, (f, R.st['give'])
    # 8. joint attention: it looks at the cup for two moments; the caregiver looks and names it
    from school.sentences9 import name as sname
    cx, cy, _ = L.pos['cup']; L.x, L.y, L.h = cx + 1.4, cy, math.pi; L.person = (cx + 1.0, cy - 0.8); R.p = 0.0; R.rng = Fixed(); R.named = None; L.sp9.q.clear(); j0 = R.st['joint']
    seen = L.sees(); assert seen is not None, (L.pos['cup'], T.z.get('cup')); ms = run(3); R.rng = rng0
    assert R.st['joint'] == j0 + 1 and any(u['kind'] == 'thing' and sname(seen) in (u['text'] or '') for u in L.sp9.q + L.sp9.played[-3:]) and ms[-1]['check']['family9']['look'] == seen, (seen, R.st['joint'], L.sp9.q, L.sp9.played[-3:])   # (audit 14 Dec) queued, or already said when the queue was free
    # 9. the person is in the picture; a routine is cut when they pick it up; the day's numbers
    img, _ = L.render(L.x, L.y, 0.0); L.person = None; img0, _ = L.render(L.x, L.y, 0.0); assert (img != img0).any(); L.person = (2.2, 1.0)
    L.person = (2.6, 1.2); start('carry'); run(6); assert R.held == 'cup' or R.cur is not None; L.driver = 'carrier'; run(1); assert R.cur is None and R.held is None and R.st['cut'] == 1, (R.st['cut'], R.held)
    L.driver = 'self'; assert T.z.get('cup', 1) == 0.0 or T.on.get('cup') is not None
    assert 'lift' in R.firsts and 'person' in R.firsts['lift'] and R.firsts['lift']['person'][0] == 20
    R.p = 1.0; R.per_day = 2; R.st['runs'] = {}; L.person = (2.6, 1.2); run(300); assert sum(R.st['runs'].values()) == 2 and R.st['busy'] > 10, R.st['runs']
    st = L.family9_stats(); assert set(st) >= {'runs', 'done', 'cut', 'fails', 'give', 'far', 'joint', 'personChanges', 'firsts'} and R.st['moments'] == 0
    print('test_family9 ok:', {k: st[k] for k in ('runs', 'done', 'fails', 'cut', 'joint')}, 'give', st['give'], 'far', st['far'])

if __name__ == '__main__': main()
