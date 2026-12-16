"""
mastery.py — the gate between worlds: may this self move on to a harder world?

It reads only the test results a run already writes (log.json 'tests', the battery of run_life.py; the battery meets
real pieces it never lived with: other photos, other sounds, speakers it never heard). Four rules:
  1. beat the yardstick  every skill is compared with its own yardstick (chance, the random walker that presses as often,
                         eyes-closed, carried-by-someone) and must beat it by a clear margin, not by a hair
  2. hold it             a skill counts as mastered only when it passed on HOLD tests in a row (one lucky day does not count)
  3. unseen things       that is the battery itself: it tests on real pieces and speakers kept out of its life
  4. no forgetting       kept(before, after): after a stage elsewhere, every skill it had mastered must still pass at home
And one warning: 'stuck' — a skill that did not pass and did not get better for STUCK_DAYS days. More days in this
world will not fix that one; the lessons or the network have to change.
The gate opens when every skill it can be tested on is mastered. Optional skills (thinking) count once they are tested.
Usage: python3 school/mastery.py ../living-net-eval/curriculum/1-life/log.json   (prints the table, writes mastery.json next to it)
       python3 school/mastery.py --require LOG     exit 1 unless the gate is open
       python3 school/mastery.py --kept BEFORE_LOG AFTER_LOG   exit 1 when it forgot a mastered skill
"""
import os, sys, json

HOLD, STUCK_DAYS, MIN_GAIN = 3, 10, 0.03
# name, what it means, score(r) -> (value, yardstick) or None when not tested, margin, required
def _d(a, b):
    return lambda r: (r[a], r[b]) if r.get(a) is not None and r.get(b) is not None else None
def _c(a, y):
    return lambda r: (r[a], y) if r.get(a) is not None else None

SKILLS = [
    ('namesLit',     'names what it sees (lit)',                    _d('namesLit', 'namesChance'),              0.15, True),
    ('namesDark',    'names what it sees in the dark (infrared)',   _d('namesDark', 'namesChance'),             0.15, True),
    ('thingSound',   'knows a thing from its sound',                _d('thingFromSound', 'namesChance'),        0.15, True),
    ('hearWord',     'hears which word a stranger says',            _d('hearWord', 'hearWordChance'),           0.15, True),
    ('roomLit',      'knows which room it is in (lit)',             _d('roomLit', 'roomChance'),                0.15, True),
    ('roomDark',     'knows which room it is in (dark)',            _d('roomDark', 'roomChance'),               0.10, True),
    ('roomBlind',    'keeps track of the room with eyes closed',    _d('roomEyesClosed', 'roomChance'),         0.10, True),
    ('depth',        'sees depth with two eyes',                    _c('depthTwoEyesCorr', 0.0),                0.50, True),
    ('lightSwitch',  'turns the light on (vs the random walker)',   _d('lightOnNet', 'lightOnRandom'),          0.15, True),
    ('ladder1',      'ladder 1: its press makes the light',         _d('ladder1Net', 'ladder1Random'),          0.25, True),
    ('ladder2',      'ladder 2: goes to what it sees',              _d('ladder2Net', 'ladder2Random'),          0.25, True),
    ('ladder3',      'ladder 3: finds the switch at dusk',          _d('ladder3Net', 'ladder3Random'),          0.25, True),
    ('ladder4',      'ladder 4: the switch in the dark, near',      _d('ladder4Net', 'ladder4Random'),          0.25, False),
    ('ladder5',      'ladder 5: the switch in the dark, anywhere',  _d('ladder5Net', 'ladder5Random'),          0.25, False),
    ('mine',         'knows a movement is its own',                 _c('agencyBalanced', 0.5),                  0.35, True),   # (2026-12-12 audit) balanced: 'always carried' no longer scores 94%
    ('mineVsCarried','tells own moves from being carried',          _d('agencySelf', 'agencyCarried'),          0.15, True),
    ('understood',   'is understood when it speaks',                _c('understood', 0.0),                      0.20, True),
    ('askLight',     'asks for the light and gets it (vs random)',  _d('askLightNet', 'askLightRandom'),        0.10, True),
    ('imagine',      'imagines what it will see (vs no imagining)', _d('imagineLook', 'expectLookNoImagining'), 0.05, False),
    ('thinkSwitch',  'thinking first makes the switch work better', _c('lightOnThinkSkill', 0.0),               0.05, False),
    ('control3',     '6A: own move / carried / blocked (readout)',  _c('control3Balanced', 0.333),              0.20, False),   # (6A) three classes, balanced
    ('askHelp',      '6A: asks when held in the dark, not when lit', _c('askAppropriate', 0.5),                 0.15, False),
    ('brokenSwitch', '6A: a dead switch: lights the room another way', _d('brokenWin2Net', 'brokenWin2Random'), 0.15, False),
    ('newRoom',      '6A: the switch in a room it never lived in',  _d('newRoomNet', 'newRoomRandom'),          0.15, False),
]
LOWER_BETTER = set()   # (2026-12-12 audit) imagineLook is a cosine similarity: higher is better (was wrongly 'lower')
# the move to the toddler world (two parts, as with children: they start toddling before they master everything a baby learns)
#   1. CORE skills mastered (HOLD tests in a row): seeing and naming, knowing where it is, depth, the switch: what the toddler world builds on
#   2. every other tested skill is RISING (or passes now): its best margin in the last HOLD tests is MIN_GAIN above its first test, and not stuck
#   (3. no forgetting: kept() after the move; baby tests keep running in the toddler world)
# MAX_BABY_DAYS: still closed after that many days = the lessons or the material must change, not more of the same days
CORE = ('namesLit', 'namesDark', 'roomLit', 'roomDark', 'roomBlind', 'depth', 'ladder1', 'ladder2', 'ladder3')   # (2026-12-12) was lightSwitch: the full dark switch is a toddler goal
LATER = ('ladder4', 'ladder5', 'lightSwitch', 'control3', 'askHelp', 'brokenSwitch', 'newRoom')   # (6A) the changing world's skills: measured, not asked for the move   # measured from day 1, not asked for the move to the toddler world
MAX_BABY_DAYS = 40   # imagineLook is an error: lower than the no-imagining guess is better


def _gain(sk, r):
    v = sk[2](r)
    if v is None: return None
    return (v[1] - v[0]) if sk[0] in LOWER_BETTER else (v[0] - v[1])


def judge(tests, hold=HOLD, stuck_days=STUCK_DAYS):
    """tests: log['tests'] (each with 'day'). -> {'open', 'mastered', 'of', 'untested', 'stuck', 'day', 'hold', 'skills'}"""
    tests = sorted([t for t in tests if 'day' in t], key=lambda t: t['day']); out = []
    for sk in SKILLS:
        rows = [(t['day'], _gain(sk, t), sk[2](t)) for t in tests]
        rows = [(d, g >= sk[3], g, v) for d, g, v in rows if g is not None]
        if not rows: out.append({'skill': sk[0], 'what': sk[1], 'required': sk[4], 'tested': False}); continue
        streak = 0
        for _, p, _, _ in reversed(rows):
            if not p: break
            streak += 1
        last = rows[-1]; best = max(g for _, _, g, _ in rows)
        # stuck: not passing now, and the best margin of the last stuck_days is not MIN_GAIN above the best before
        recent = [g for d, _, g, _ in rows if d > last[0] - stuck_days]; before = [g for d, _, g, _ in rows if d <= last[0] - stuck_days]
        stuck = bool(not last[1] and len(rows) >= 3 and before and max(recent) < max(before) + MIN_GAIN)   # needs 3 tests: two can be noise
        out.append({'skill': sk[0], 'what': sk[1], 'required': sk[4], 'tested': True, 'value': round(last[3][0], 3), 'yardstick': round(last[3][1], 3),
                    'margin': sk[3], 'gain': round(last[2], 3), 'bestGain': round(best, 3), 'passNow': bool(last[1]), 'streak': streak,
                    'mastered': streak >= hold, 'stuck': stuck, 'trend': [[d, round(g, 3)] for d, _, g, _ in rows]})
    need = [s for s in out if s['tested']]                              # optional skills count once they are tested
    untested = [s['skill'] for s in out if s['required'] and not s['tested']]
    m = sum(s['mastered'] for s in need)
    core = [s for s in out if s['skill'] in CORE]; rest = [s for s in need if s['skill'] not in CORE and s['skill'] not in LATER]
    for s in rest:
        g = [x[1] for x in s['trend']]
        s['rising'] = bool(s['passNow'] or (len(g) >= 2 and not s['stuck'] and max(g[-hold:]) >= g[0] + MIN_GAIN))
    day = tests[-1]['day'] if tests else None
    tod = {'open': bool(core) and all(s.get('mastered') for s in core) and all(s['rising'] for s in rest),
           'core': [s['skill'] for s in core if s.get('mastered')], 'coreOf': len(core), 'coreMissing': [s['skill'] for s in core if not s.get('mastered')],
           'rising': [s['skill'] for s in rest if s['rising']], 'notRising': [s['skill'] for s in rest if not s['rising']],
           'overdue': bool(day and day >= MAX_BABY_DAYS)}
    return {'toddler': tod, 'open': bool(need) and m == len(need) and not untested, 'mastered': m, 'of': len(need), 'untested': untested,
            'stuck': [s['skill'] for s in need if s['stuck']], 'day': tests[-1]['day'] if tests else None, 'hold': hold, 'skills': out}


def kept(before_tests, after_tests, slack=0.05):
    """rule 4, no forgetting: every skill mastered before must still beat its yardstick (with a little slack) at the first home test after"""
    b = judge(before_tests); a = sorted(after_tests, key=lambda t: t.get('day', 0))
    if not a: return {'checked': False}
    first = a[0]; lost = []
    for s in b['skills']:
        if not s.get('mastered'): continue
        sk = next(k for k in SKILLS if k[0] == s['skill']); g = _gain(sk, first)
        if g is not None and g < sk[3] - slack: lost.append({'skill': s['skill'], 'gainBefore': s['gain'], 'gainNow': round(g, 3)})
    return {'checked': True, 'day': first.get('day'), 'lost': lost, 'ok': not lost}


def report(j):
    L = [f"MASTERY day {j['day']}: {j['mastered']}/{j['of']} skills held for {j['hold']} tests in a row -> {'GATE OPEN: ready for a harder world' if j['open'] else 'stay in this world'}"]
    for s in j['skills']:
        if not s['tested']: L.append(f"  {'?':2s} {s['what']:46s} not tested yet"); continue
        mark = 'OK' if s['mastered'] else ('~' if s['passNow'] else ('!!' if s['stuck'] else '..'))
        L.append(f"  {mark:2s} {s['what']:46s} {s['value']:6.2f} vs {s['yardstick']:5.2f}  need +{s['margin']:.2f}, has {s['gain']:+.2f}  streak {s['streak']}{'  STUCK' if s['stuck'] else ''}")
    if j['stuck']: L.append(f"  stuck (no gain in {STUCK_DAYS} days, more days will not fix these): {', '.join(j['stuck'])}")
    t = j.get('toddler')
    if t:
        L.append(f"TODDLER MOVE: core {len(t['core'])}/{t['coreOf']} held, others rising {len(t['rising'])}/{len(t['rising']) + len(t['notRising'])} -> {'MOVE to the toddler world' if t['open'] else 'stay home'}")
        if t['coreMissing']: L.append(f"  core not held yet: {', '.join(t['coreMissing'])}")
        if t['notRising']: L.append(f"  not rising: {', '.join(t['notRising'])}")
        if t['overdue'] and not t['open']: L.append(f"  {MAX_BABY_DAYS}+ days and still closed: change the lessons or the material, more of the same days will not do it")
    return '\n'.join(L)


def write(log_path):
    j = judge(json.load(open(log_path)).get('tests', []))
    p = os.path.join(os.path.dirname(log_path), 'mastery.json'); tmp = p + '.tmp'; json.dump(j, open(tmp, 'w'), indent=1); os.replace(tmp, p)
    return j


if __name__ == '__main__':
    A = sys.argv[1:]
    if A[:1] == ['--kept']:                                             # --kept before/log.json after/log.json : rule 4, exit 1 when it forgot
        k = kept(json.load(open(A[1])).get('tests', []), json.load(open(A[2])).get('tests', []))
        print('NO FORGETTING:', 'not checked yet' if not k['checked'] else ('kept everything it had mastered' if k['ok'] else f"forgot {k['lost']}"))
        sys.exit(0 if k.get('ok', True) else 1)
    tod = A[:1] == ['--toddler']; A = A[1:] if tod else A            # --toddler --require log.json : the two-part move rule (toddler.sh)
    need = A[:1] == ['--require']; A = A[1:] if need else A            # --require log.json : exit 1 unless the gate is open (curriculum.sh)
    ok = True
    for p in A:
        j = write(p); print(p); print(report(j)); ok = ok and (j['toddler']['open'] if tod else j['open'])
    sys.exit(0 if ok or not need else 1)
