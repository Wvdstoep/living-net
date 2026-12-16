"""(R1 check) replay live frames through the corrected ledger: lift sources, opportunities and light credit per day.
usage: python3 r1_replay.py <live dir> <first day> <last day>   (run from living-net10)"""
import sys, os, json, collections
sys.path.insert(0, os.getcwd())
from school.ledger10 import ledger_day
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
tot = collections.Counter(); opp = collections.Counter(); light = collections.Counter(); rows = []
for day in range(a, b + 1):
    p = os.path.join(d, 'day-%03d.json' % day)
    if not os.path.exists(p): continue
    L = ledger_day(json.load(open(p)))
    tot.update(L['pickups']); tot['outside'] += L.get('liftsOutsideCone', 0)
    o = L['opportunities']; opp['episodes'] += o['episodes']; opp['withPickup'] += o['withPickup']; opp['moments'] += o['moments']
    for k in ('presses', 'pressesSelf', 'lightsBySelf', 'lightsByPerson', 'lightsByWorld', 'needsSelfMade'): light[k] += L.get(k, 0)
    rows.append((day, dict(L['pickups']), L.get('liftsOutsideCone', 0), o['episodes'], o['withPickup'], L.get('lightsBySelf', 0), L.get('lightsByPerson', 0)))
for r in rows: print('day %3d pickups %s outside %d opp %d/%d lightsSelf %d lightsPerson %d' % r)
print('TOTAL pickups', dict(tot), 'opportunities', dict(opp), 'share', round(opp['withPickup'] / opp['episodes'], 3) if opp['episodes'] else None)
print('LIGHT', dict(light))
