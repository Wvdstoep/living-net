"""(round S) while the life is STOPPED: recompute the per-day ledgers of a run's log.json from its live frames with the S ledger, and the life ledger
from them, so the continued life carries the new classes from day 1. Backs the log up first (log.before-S.json beside it, never overwritten).
usage: python3 s_relabel_log.py <run dir> <live dir>   (run from the code dir whose ledger10 is the S one)"""
import sys, os, json, shutil
sys.path.insert(0, os.getcwd())
from school.ledger10 import ledger_day, ledger_life
run, live = sys.argv[1], sys.argv[2]
lp = os.path.join(run, 'log.json'); bp = os.path.join(run, 'log.before-S.json')
if not os.path.exists(bp): shutil.copyfile(lp, bp); print('backup', bp)
log = json.load(open(lp)); n = 0
for d in log['days']:
    p = os.path.join(live, 'day-%03d.json' % d['day'])
    if not d.get('ledger') or not os.path.exists(p): continue
    doc = json.load(open(p)); L = ledger_day(doc); L['day'] = d['day']
    for k in ('today',):                                                   # keep what the night added that the frames do not carry
        if k in d['ledger'] and k not in L: L[k] = d['ledger'][k]
    d['ledger'] = L; n += 1
log['ledger'] = ledger_life([d['ledger'] for d in log['days'] if d.get('ledger')])
tmp = lp + '.tmp'; json.dump(log, open(tmp, 'w'), indent=1); os.replace(tmp, lp)
print('relabelled', n, 'days; weeks:', json.dumps(log['ledger']['hand']))
