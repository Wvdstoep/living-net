"""(life 10 step A) the ledger over life 8B's recorded days: a second acceptance set, on frames without a hand or life-9 fields.
Checks: every day file parses through ledger_day; self-driven moments on most days; visits on most days; a morning thing on most days;
the ball (under the sofa in 8B) visited on some days; a day's ledger stays small. Writes a JSON next to the log."""
import sys, os, glob, json, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from school.ledger10 import ledger_day, ledger_life, lines
d = sys.argv[1]; out = sys.argv[2]
fs = sorted(glob.glob(os.path.join(d, 'day-*.json'))); Ls = []; t0 = time.time(); fails = []
for fp in fs:
    day = int(os.path.basename(fp)[4:7])
    try: L = ledger_day(json.load(open(fp))); L['day'] = day; Ls.append(L)
    except Exception as e: fails.append((day, repr(e)))
LL = ledger_life(Ls); n = len(Ls)
C = {}
C['all days parse'] = (not fails, f'{n} days, failed {fails[:3]}')
C['self-driven moments on >= 90% of days'] = (sum(L['selfMoments'] > 0 for L in Ls) >= 0.9 * n, f"{sum(L['selfMoments'] > 0 for L in Ls)}/{n}")
C['visits on >= 80% of days'] = (sum(any(t['visits'] for t in L['things'].values()) for L in Ls) >= 0.8 * n, f"{sum(any(t['visits'] for t in L['things'].values()) for L in Ls)}/{n}")
C['a morning thing on >= 70% of days'] = (sum(bool(L.get('morningAll')) for L in Ls) >= 0.7 * n, f"{sum(bool(L.get('morningAll')) for L in Ls)}/{n}")
C['the ball visited on some days'] = (len(LL['things'].get('ball', {}).get('visitDays', [])) >= 3, f"ball visit days {LL['things'].get('ball', {}).get('visitDays', [])[:12]}")
C['a day ledger < 20 KB'] = (max(len(json.dumps(L)) for L in Ls) < 20000, f"max {max(len(json.dumps(L)) for L in Ls)} bytes; life {len(json.dumps(LL))} bytes")
ok = sum(v[0] for v in C.values())
for k, (p, w) in C.items(): print(('PASS ' if p else 'FAIL ') + k + ': ' + w)
print(f'{ok} of {len(C)} checks pass; {n} days in {time.time() - t0:.0f} s')
json.dump({'checks': {k: {'pass': v[0], 'what': v[1]} for k, v in C.items()}, 'life': LL, 'days': Ls}, open(out, 'w'))
