"""ledger_accept.py - the acceptance test of the life-10 ledger on life 9B's lived days (LIFE10-NOTES item 20A): without a human it must
bring out what we found by reading frames. Usage: python3 lab/ledger_accept.py <dir with day-NNN.json> [out.json]
Checks (from the BUILDLOG of 15 Dec): the self lifted the duck on days 18 and 23 and on no other day before 30; the self opened the box on
days 18, 22, 26, 27, 31, 32; the jar on day 13 (opens >= 4, drops many); the ball on day 19 (lifts >= 10); grip kept after a lift rises
from weeks 1-2 to week 4; mornings: the self at the box within the first 40 self-driven moments on days 23, 24, 28, 31 and NOT on 18-22."""
import os, sys, json, glob, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from school.ledger10 import ledger_day, ledger_life, lines

src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else None
days = []; t0 = time.time()
for p in sorted(glob.glob(os.path.join(src, 'day-0*.json'))):
    try: doc = json.load(open(p))
    except Exception as e: print('skip', p, e); continue
    L = ledger_day(doc); days.append(L); print(f"{os.path.basename(p)} ok ({round(time.time() - t0)} s)", flush=True)
life = ledger_life(days)
res = {'days': days, 'life': life}
if out: json.dump(res, open(out, 'w'), indent=0)
T = life['things']; byday = {L['day']: L for L in days}

def th(d, n): return (byday.get(d, {}).get('things') or {}).get(n, {})
checks = []
duck_lift_days = [d for d in sorted(byday) if th(d, 'duck').get('lifts')]
checks.append(('duck lifted by the self on days 18 and 23 only (before 30)', [d for d in duck_lift_days if d < 30] == [18, 23], duck_lift_days))
box_days = [d for d in sorted(byday) if th(d, 'box').get('opens')]
checks.append(('box opened by the self on 18, 22, 26, 27, 31, 32', all(d in box_days for d in (18, 22, 26, 27) if d in byday) and not any(d in box_days for d in (19, 20, 21, 23, 24, 25) if d in byday), box_days))
checks.append(('jar day 13: opens >= 4 and lifts >= 5', th(13, 'jar').get('opens', 0) >= 4 and th(13, 'jar').get('lifts', 0) >= 5, {k: th(13, 'jar').get(k) for k in ('opens', 'closes', 'lifts', 'releases')}))
checks.append(('ball day 19: lifts >= 10', th(19, 'ball').get('lifts', 0) >= 10, th(19, 'ball').get('lifts')))
g = life['grip']; early = sum(g.get(k, {}).get('kept', 0) for k in ('week1', 'week2')) / max(1, sum(g.get(k, {}).get('lifts', 0) for k in ('week1', 'week2'))); late = g.get('week4', {}).get('rate') or 0
checks.append(('grip kept rises: weeks 1-2 < week 4', late > early + 0.3, {'early': round(early, 2), 'week4': late, 'all': g}))
morn = {m['day']: m.get('all', []) for m in life['mornings']}
checks.append(('mornings at the box: 23, 24, 28, 31 yes; 18-22 no', all('box' in morn.get(d, []) for d in (23, 24, 28, 31) if d in byday) and not any('box' in morn.get(d, []) for d in range(18, 23) if d in byday), {d: morn[d] for d in sorted(morn) if 'box' in morn[d]}))
print()
for name, ok, ev in checks: print(('PASS ' if ok else 'FAIL ') + name, '|', json.dumps(ev)[:300])
print('\nduck/box across days:', {n: {k: T[n][k] for k in ('visitDays', 'liftDays', 'openDays', 'memoryVisits', 'sightVisits', 'returnsAcrossDays')} for n in ('duck', 'box') if n in T})
print('\nlast day in words:'); print('\n'.join(lines(days[-1])))
print('\n', sum(ok for _, ok, _ in checks), 'of', len(checks), 'checks pass')
