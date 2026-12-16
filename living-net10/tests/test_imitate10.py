"""(life 10 G) the imitation probe: on slot 5 the caregiver brings the blocks together in the baby's sight, stacks them (week 1) or touches them
for as long (week 2), steps back and says the cue; the record carries the showing, the cue, the baby's block lifts and stacks after it and the
physics controls; the next day a delayed record follows; the summary groups by showing and by cue. Driven by random commands with a hand that
grasps what is near. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_imitate10.py"""
import sys, os, math, json, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from school.homelife import Home9
from school.probes10 import Probes, summary, KINDS, IMITATE
from school.ledger10 import ledger_day
from school.things9 import BLOCKS

rng = np.random.default_rng(7)
home = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); home._day0 = 1; home.alone_len = 30
home.pb = Probes(3); recs = []; prev = None; T0 = time.time(); ev_all = []
assert KINDS[5] == 'imitate' and IMITATE[0] == ('stack', 'same') and IMITATE[1] == ('touch', 'same')
for day in range(1, 22):
    frames = []
    for m in home.live_day():
        near = any(math.hypot(t[2] - home.x, t[3] - home.y) < 0.8 for t in home.things_now() if t[0] in BLOCKS)
        home.cmd = (float(rng.uniform(0.0, 0.5)), float(rng.uniform(-35, 35)), False); home.hand_cmd = (1.0, 1.0, True) if (near and home.held is None) else (1.0, 0.0, False)
        ck = m.get('check') or {}; ev = list(ck.get('events') or []); hc = ck.get('hand') or {}
        frames.append({'x': home.x, 'y': home.y, 'h': home.h, 'driver': home.driver, 'events': ev, 'sees': home.sees(), 'things': {t[0]: [t[2], t[3], False] for t in home.things_now()},
                       'hand': {'held': getattr(home, 'held', None), 'contact': bool(hc.get('contact'))}, 'heard': [w for w, _ in (m.get('words') or [])], 'life9': {'change': list(ck.get('change') or [])},
                       'said': None, 'lit': True, 'alone': home.alone_now})
        ev_all += [(day, e) for e in ev if 'probe' in str(e)]
    L = ledger_day({'episodes': [{'frames': frames}], 'world': {'things': [{'name': t[0], 'x': t[2], 'y': t[3], 'movable': t[0] in home.w.movable} for t in home.things_now()]}}); L['day'] = home.day
    P = home.pb.measure(home, frames, L, prev); prev = L
    if P: recs += P
    k = KINDS.get((home.day - home._day0) % 7) if home.day - home._day0 >= 7 else None
    print(f'day {home.day}: {len(frames)} moments, slot {k}, records {[(r["kind"], r.get("demo"), r.get("cue"), r.get("staged"), r.get("lifts"), r.get("stacks"), r.get("liftsByPerson")) for r in (P or [])]}', flush=True)
S = summary(recs); print('summary', json.dumps({k: S[k] for k in S if k.startswith('imitate')}))
print('probe events', [(d, e) for d, e in ev_all if 'imitate' in e or 'demo' in e or 'cue' in e or 'blocks' in e][:16])
print('person stats', json.dumps(home.t9.stats['by'].get('person')))
I = [r for r in recs if r['kind'] == 'imitate']; N = [r for r in recs if r['kind'] == 'imitateNext']
assert len(I) == 2 and [r['demo'] for r in I] == ['stack', 'touch'], I
assert any(r['staged'] for r in I), 'no showing ran to its end (both cut by a carry?)'
st = I[0]; assert st['liftsByPerson'] >= 2, ('the stacking caregiver lifted no two blocks', st)
assert I[1]['liftsByPerson'] == 0, ('the touching caregiver lifted a block', I[1])
for r in I:
    assert r['cue'] in ('up', 'silence', 'other') and r['spot'] and r['demoEndAt'] is not None, r
    if r['staged']: assert r['cueAt'] is not None and r['cueAt'] > r['demoEndAt'] and 'liftsAfterCue' in r and 'randomReached' in r, r
assert len(N) == 2 and [r['staged'] for r in N] == [I[0]['day'], I[1]['day']] and all(r['day'] == r['staged'] + 1 for r in N), N
assert 'imitate' in S and S['imitate']['n'] == 2 and 'byDemo' in S['imitate'] and 'imitateNext' in S, S
assert home.pb.pending2 == []
print(f'{time.time() - T0:.0f} s'); print('IMITATE10 OK')
