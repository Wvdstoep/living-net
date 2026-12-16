"""life 12 W5: what the language organ says (battery part 'organ', after nameHeld). Same scenes as the word-in-hand test (tests11):
a thing in its hand, the family near, 30 quiet moments; here we read the ORGAN's proposal each moment (livingnet/language12.propose),
not only what left its mouth.
  organHeld<Word>: a trial counts when the organ proposes the held thing's word at least once;  ...Other: it holds another thing
  organHeldHit / organHeldOther / organHeldContrast (= hit - other; chance 0)
  organSaidHit: it spoke on the organ's word (why 'organ') and the family heard the held thing's word, at least once a trial
  organWhereHit: the parent asks 'where is the X?' about the thing in its hand: within 8 moments the organ proposes X; organWhereOther: the
  question names another thing; organWhereContrast (chance 0)
  organRate: how often the organ wants to speak (pSay >= 0.6) over all moments; organMin: minutes
"""
import time, numpy as np
from school.tests11 import THINGS, _hold, _silent

def organ_tests(net, gemini, profile, trials=6, n=30, seed=12100, world='baby9', things=THINGS):
    from school.tests9 import _scene9
    from school.homelife import WID
    from school.sentences9 import name
    from livingnet.language12 import propose
    R = {'organTrials': trials, 'organMoments': n}
    if getattr(net, 'organ', None) is None: R['organ'] = False; return R
    words = [(t, name(t)) for t in things if name(t) in WID]; R['organWords'] = [w for _, w in words]
    body0 = getattr(net, 'body', None); rng = np.random.default_rng(seed); cells = {}; t0 = time.time(); want = 0; tot = 0
    try:
        for ti in range(trials):
            for wi, (thing, w) in enumerate(words):
                for cond in ('hold', 'other', 'whereHold', 'whereOther'):
                    s = seed + 100 * ti + 10 * wi + ('hold', 'other', 'whereHold', 'whereOther').index(cond)
                    L, tk = _scene9(net, gemini, profile, s, 14.0, (2.0, 2.0, 0.0), world=world, busy=False)
                    L.driver = 'self'; L.lights = [True] * len(L.w.rooms)
                    other = [t for t, _ in words if t != thing][int(rng.integers(len(words) - 1))]
                    held = other if cond == 'other' else thing
                    _hold(L, held); _silent(L, near=True)
                    asked = other if cond == 'whereOther' else thing
                    ever = said = 0; k = 0
                    for i in range(n):
                        if cond.startswith('where') and i == 4 and L.sp9 is not None: L.sp9.q.clear(); L.sp9.request('where', text=f'where is the {name(asked)}?', p=1.0, prio=3, who='mummy')
                        mv, sd, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                        m = L.moment(mv, sd); rr = tk.moment(m)
                        o = (rr.get('dec') or {}).get('organ') or {}; tot += 1
                        if o.get('pSay', 0.0) >= 0.6: want += 1
                        target = WID.get(name(asked) if cond.startswith('where') else name(held))
                        if cond.startswith('where'):
                            if 4 <= i < 12 and o.get('word') == WID.get(w): ever = 1   # the thing in its hand, asked for or not
                        else:
                            if o.get('word') == WID.get(w): ever = 1; k += 1
                            if o.get('spoke') and rr['exe'].get('word') == w: said = 1
                        if L.held != held: _hold(L, held)
                    cells.setdefault((w, cond), []).append((ever, k / n, said))
        hit, oth, sh, wh, wo = [], [], [], [], []
        for _, w in words:
            h = cells.get((w, 'hold'), []); o = cells.get((w, 'other'), []); a = cells.get((w, 'whereHold'), []); b = cells.get((w, 'whereOther'), [])
            if h: R[f'organHeld{w.capitalize()}'] = round(float(np.mean([x[0] for x in h])), 3); hit.append(R[f'organHeld{w.capitalize()}']); sh.append(float(np.mean([x[2] for x in h])))
            if o: R[f'organHeld{w.capitalize()}Other'] = round(float(np.mean([x[0] for x in o])), 3); oth.append(R[f'organHeld{w.capitalize()}Other'])
            if a: wh.append(float(np.mean([x[0] for x in a])))
            if b: wo.append(float(np.mean([x[0] for x in b])))
        if hit: R['organHeldHit'] = round(float(np.mean(hit)), 3); R['organSaidHit'] = round(float(np.mean(sh)), 3)
        if oth: R['organHeldOther'] = round(float(np.mean(oth)), 3)
        if hit and oth: R['organHeldContrast'] = round(R['organHeldHit'] - R['organHeldOther'], 3)
        if wh: R['organWhereHit'] = round(float(np.mean(wh)), 3)
        if wo: R['organWhereOther'] = round(float(np.mean(wo)), 3)
        if wh and wo: R['organWhereContrast'] = round(R['organWhereHit'] - R['organWhereOther'], 3)
        R['organRate'] = round(want / max(1, tot), 3); R['organChance'] = 0.0; R['organMin'] = round((time.time() - t0) / 60, 1)
    finally:
        net.body = body0
    return R
