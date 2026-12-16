"""tests11.py (life 11 round U, 16 Dec): the word for the thing in its hand.

nameHeld: a lit room, the self put down with a thing in its hand, a parent near and SILENT (nobody names anything, nobody answers),
n free moments. Does it say the thing's word more with that thing in its hand than with another thing? And more with a parent near than alone?
  nameHeld<Word>      P(it says the word at least once in n moments | it holds that thing, a parent near)
  nameHeldHit         the mean of those
  nameHeldOther       P(it says the word | it holds ANOTHER thing, a parent near), mean over words
  nameHeldContrast    Hit - Other (chance 0: a self that says words regardless of its hand scores 0)
  nameHeldAlone       P(it says the word | it holds that thing, nobody home)
  nameHeldSocial      Hit - Alone (does the word come for someone?)
  nameHeld<Word>Rate  the word per moment with that thing in hand (a finer number, correlated within a trial)
Scored by the strict family listener (exe['word']). Words: the holdable things whose name is a word the listener knows (keys, ball, duck, cup ...)."""
import math, time
import numpy as np

THINGS = ('keys', 'ball', 'duck')


def _hold(L, thing):
    """the thing in its hand, at its place"""
    r = L.w.room_of(L.x, L.y); L.held = thing; L.pos[thing] = (L.x, L.y, r); L.hidden.discard(thing)
    if L.t9 is not None and hasattr(L.t9, 'z'): L.t9.z[thing] = 1.0
    L.wl['prevHeld'] = thing   # not a fresh lift: no naming (the parent is silent in this test anyway)


def _silent(L, near):
    """a parent near (or nobody home) who says nothing and answers nothing"""
    L.listening = 0.0; L.lenient = None; L.name_p = 0.0
    if L.r9 is not None: L.r9.p = 0.0
    if L.sp9 is not None: L.sp9.request = lambda *a, **k: False; L.sp9.request_words = lambda *a, **k: None
    if near: L.circ['family_here'] = True; L.person = (L.x - 0.5 * math.cos(L.h), L.y - 0.5 * math.sin(L.h)); L.alone_now = False
    else: L.circ['family_here'] = False; L.person = None; L.alone_now = True


def name_held_tests(net, gemini, profile, trials=6, n=30, seed=11100, world='baby9', things=THINGS):
    from school.tests9 import _scene9
    from school.homelife import WID
    from school.sentences9 import name
    words = [(t, name(t)) for t in things if name(t) in WID]
    R = {'nameHeldTrials': trials, 'nameHeldMoments': n, 'nameHeldWords': [w for _, w in words]}
    if not words: return R
    body0 = getattr(net, 'body', None); rng = np.random.default_rng(seed); cells = {}; t0 = time.time()
    try:
        for ti in range(trials):
            for wi, (thing, w) in enumerate(words):
                for cond in ('hold', 'other', 'alone'):
                    s = seed + 100 * ti + 10 * wi + ('hold', 'other', 'alone').index(cond)
                    L, tk = _scene9(net, gemini, profile, s, 14.0, (2.0, 2.0, 0.0), world=world, busy=False)
                    L.driver = 'self'; L.lights = [True] * len(L.w.rooms)
                    held = thing if cond != 'other' else [t for t, _ in words if t != thing][int(rng.integers(len(words) - 1))]
                    _hold(L, held); _silent(L, near=cond != 'alone')
                    ever = False; k = 0
                    for i in range(n):
                        mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                        m = L.moment(mv, said); rr = tk.moment(m)
                        if rr['exe'].get('word') == w: ever = True; k += 1
                        if L.held != held: _hold(L, held)   # it let go: back in its hand (the test is about the word, not the grip)
                    cells.setdefault((w, cond), []).append((ever, k / n))
        hit, other, alone = [], [], []
        for _, w in words:
            h = cells.get((w, 'hold'), []); o = cells.get((w, 'other'), []); a = cells.get((w, 'alone'), [])
            if h: R[f'nameHeld{w.capitalize()}'] = round(float(np.mean([x[0] for x in h])), 3); R[f'nameHeld{w.capitalize()}Rate'] = round(float(np.mean([x[1] for x in h])), 4); hit.append(R[f'nameHeld{w.capitalize()}'])
            if o: R[f'nameHeld{w.capitalize()}Other'] = round(float(np.mean([x[0] for x in o])), 3); other.append(R[f'nameHeld{w.capitalize()}Other'])
            if a: R[f'nameHeld{w.capitalize()}Alone'] = round(float(np.mean([x[0] for x in a])), 3); alone.append(R[f'nameHeld{w.capitalize()}Alone'])
        if hit: R['nameHeldHit'] = round(float(np.mean(hit)), 3)
        if other: R['nameHeldOther'] = round(float(np.mean(other)), 3)
        if alone: R['nameHeldAlone'] = round(float(np.mean(alone)), 3)
        if hit and other: R['nameHeldContrast'] = round(R['nameHeldHit'] - R['nameHeldOther'], 3)
        if hit and alone: R['nameHeldSocial'] = round(R['nameHeldHit'] - R['nameHeldAlone'], 3)
        R['nameHeldChance'] = 0.0; R['nameHeldMin'] = round((time.time() - t0) / 60, 1)
    finally:
        net.body = body0
    return R
