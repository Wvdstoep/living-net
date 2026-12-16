"""(round S check) replay live frames through the S ledger: pickup classes (direct / raw / retained / plan / explore / unknown), chances judged at the
instant before contact, releases by opener and landing, the longest light game per day.
usage: python3 s_replay.py <live dir> <first day> <last day> [write]   (run from the S code dir; 'write' also stores per-day ledgers to ledger-s.json in the live dir)"""
import sys, os, json, collections
sys.path.insert(0, os.getcwd())
from school.ledger10 import ledger_day, ledger_life
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); write = len(sys.argv) > 4 and sys.argv[4] == 'write'
tot = collections.Counter(); opp = collections.Counter(); rel = collections.Counter(); land = collections.Counter(); rows = []; days = []
for day in range(a, b + 1):
    p = os.path.join(d, 'day-%03d.json' % day)
    if not os.path.exists(p): continue
    L = ledger_day(json.load(open(p))); L['day'] = day; days.append(L)
    tot.update(L['pickups']); tot['outside'] += L.get('liftsOutsideCone', 0)
    o = L['opportunities']; opp['episodes'] += o['episodes']; opp['withPickup'] += o['withPickup']; opp['moments'] += o['moments']
    rel.update(L['releasesBy']); land.update(L['releasesLanding'])
    rows.append((day, dict(L['pickups']), L.get('liftsOutsideCone', 0), o['episodes'], o['withPickup'], dict(L['releasesBy']), dict(L['releasesLanding']), L.get('switchRunMax', 0)))
for r in rows: print('day %3d pickups %s outside %d opp %d/%d releasesBy %s landing %s lightGame %d' % r)
print('TOTAL pickups', dict(tot), 'opportunities', dict(opp), 'share', round(opp['withPickup'] / opp['episodes'], 3) if opp['episodes'] else None)
print('RELEASES by', dict(rel), 'landing', dict(land))
LL = ledger_life(days); print('WEEKS', json.dumps(LL['hand']))
if write:
    out = {'days': {str(L['day']): {k: L[k] for k in ('pickups', 'opportunities', 'liftsOutsideCone', 'releasesBy', 'releasesLanding', 'switchRunMax', 'emptyReaches', 'releasesPlaced', 'releasesFloor', 'lightsBySelf', 'lightsByPerson', 'lightsByWorld')} for L in days}, 'hand': LL['hand']}
    json.dump(out, open(os.path.join(d, 'ledger-s.json'), 'w')); print('wrote', os.path.join(d, 'ledger-s.json'))
