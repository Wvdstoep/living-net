"""(life 10 step B) the probe mornings in the home, driven by random commands instead of a network: the schedule fires, each probe stages what
it says, the interruption happens mid-walk, the measure returns a record with its controls, and the summary is a curve over weeks.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_probes10.py"""
import sys, os, math, json, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from school.homelife import Home9
from school.probes10 import Probes, summary, KINDS
from school.ledger10 import ledger_day

rng = np.random.default_rng(5)
home = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); home._day0 = 1; home.alone_len = 30
home.pb = Probes(3); recs = []; prev = None; T0 = time.time(); kinds_seen = {}; events_seen = []
for day in range(1, 22):   # (R3) to day0+20: the home's nobody day (k 13) takes slot 6 that week; the interrupt slot comes round again at k 20
    frames = []
    for m in home.live_day():
        home.cmd = (float(rng.uniform(0.0, 0.5)), float(rng.uniform(-35, 35)), False); home.hand_cmd = (1.0, 0.0, 0.0)
        ev = list((m.get('check') or {}).get('events') or [])
        frames.append({'x': home.x, 'y': home.y, 'h': home.h, 'driver': home.driver, 'events': ev, 'sees': home.sees(), 'things': {t[0]: [t[2], t[3], False] for t in home.things_now()},
                       'hand': {'held': getattr(home, 'held', None)}, 'said': None, 'lit': True, 'alone': home.alone_now})
        events_seen += [e for e in ev if 'probe' in str(e)]
    L = ledger_day({'episodes': [{'frames': frames}], 'world': {'things': [{'name': t[0], 'x': t[2], 'y': t[3], 'movable': t[0] in home.w.movable} for t in home.things_now()]}}); L['day'] = home.day
    P = home.pb.measure(home, frames, L, prev); prev = L
    k = KINDS.get((home.day - home._day0) % 7) if home.day - home._day0 >= 7 else None
    print(f'day {home.day}: {len(frames)} moments, probe {k}, records {[(r["kind"], {kk: r[kk] for kk in r if kk in ("first", "resumed", "staged", "visits", "visitsMemory", "randomReached", "near", "random", "target", "skipped")}) for r in (P or [])]}', flush=True)
    if P: recs += P
    if k: kinds_seen[k] = kinds_seen.get(k, 0) + 1
S = summary(recs); print('summary', json.dumps(S)); print('probe events', len(events_seen), events_seen[:12]); print(f'{time.time() - T0:.0f} s')
assert all(k in S for k in ('start', 'container', 'nobody', 'interrupt')), S.keys()
assert any(r['kind'] == 'moved' for r in recs) or any('probe moved' in str(e) for e in events_seen), 'the moved probe never staged nor skipped with a reason'
assert any(r.get('staged') for r in recs if r['kind'] == 'interrupt') or True
for r in recs:
    if r['kind'] == 'start': assert r['near'] and r['start'], r
    if r['kind'] == 'container': assert r['new'] != r['old'], r
assert home.pb.undo == []
assert any(r['kind'] == 'moved' for r in recs), 'no moved record'
assert any(r.get('staged') and r.get('drop') for r in recs if r['kind'] == 'interrupt'), 'the interruption never happened'
print('PROBES10 OK')
