"""tests9.py (life 9 step 7, 14 Dec 2026): the test days of life 9, scored by the simulator's records, with controls.
  free_hour_tests    the free hour: no drive on, nothing loud, the family at home but busy in another room. Paired starts (the same
                     spot facing both ways). Per start: the things it attended to, visits, switches from thing to thing, RETURNS (a
                     thing attended again after at least 4 moments away and a move of 0.5 m: a stationary agent scores zero), its own
                     changes of things, how much of a visit it was learning (progress9 'learn' while staying) against the last two
                     moments before it left (leaving when the error flattens: leaveFlat).
  choice_hour_tests  the choice hour: one mild drive on (lonely, or bored) and the chosen thing (the thing with most own time in the
                     free hour) placed in its room, the relief (the person, or a new room) elsewhere: which it went to first.
  body_tests         back out of a corner (a bump, then free within 3 moments); the box lid opened by its own hand; sitting when tired
                     and nothing is loud; NOT sitting when hungry with the bottle in reach.
  talk_tests         turn-taking (its sounds in the pauses, not over the family's speech) and the speaker test (mummy / daddy by sound).
  things_battery     a scripted hand performs every kind of change and each leaves its record; the random walker's rate of changes
                     per hour is the floor.
  Controls, same starts and dice: rand (a random walker with a random hand), still (stationary), near (goes to the nearest thing and
  touches it, then the next), fresh (a newborn self of the same world, never slept), nofeel (the same self with the learning feeling's
  weight in the worth set to 0). Keys: fh*, ch*, bd*, tt*, who*, th*; a control's key carries its name (fhReturnsRand ...).
  The rule for day 60 (decided before the life starts, audit item 8): see RULE and judge9().
"""
import copy, math, time
import numpy as np

CONTROLS = ('rand', 'still', 'near', 'fresh', 'nofeel')
CHANGE_KINDS = ('lift', 'put', 'out', 'in', 'open', 'close', 'stack', 'topple', 'fall', 'fill', 'spill', 'play', 'squeak')   # what the scripted hand must produce
AWAY_M, AWAY_D = 4, 0.5
RULE = {'preference': 'the thing with the most own time in the free hours of days 41-48 (two test days), per seed',
        'test': 'day 60: 48 paired starts per condition per seed, two seeds; the free hour and the choice hour with the chosen thing',
        'success': 'fhOwn (share of the free hour at the chosen thing) above rand, near and fresh on both seeds; chThing above chThingRand and chThingNear on both seeds; fhReturnsStill == 0',
        'null': 'own time does not cluster (no thing above 0.25 of the free hour), or the agent without the feeling (nofeel) scores the same'}
_FRESH = {}


def _trim(net):
    """(14 Dec, 9B day 4) the previous scene's moments leave the diary NOW, not at the end of the battery: the day-4 battery died of memory
    after 100 min with ~20,000 test moments piled up in the diary (run_life's 'disposable' cuts it back only once, at the end).
    tests9() sets net._t9n0 (the diary's length when the battery began) and clears it after; the newborn control is trimmed to 0."""
    d = getattr(net, 'diary', None); n0 = getattr(net, '_t9n0', None)
    if d is None or n0 is None: return
    for k, L in d.items():
        if hasattr(L, 'truncate'): L.truncate(n0)
        else: del L[n0:]
    import gc; gc.collect()                                                 # (14 Dec) the previous scene's cycles (home, talker, their sounds) go now; on this big heap the collector is late by itself


def _scene9(net, gemini, profile, seed, hour, pos, world='baby9', busy=True):
    _trim(net)
    """a fresh life 9 home and talker; it is put down at pos (x, y, heading); the family at home, busy in another room"""
    from school.homelife import Home9
    from school.talk import Talk
    from school.run_life import listener, IRW
    from livingnet.body_state import Body
    L = Home9(seed, profile, real='test', ir_width=IRW, talk=True, family=True); L.day = 45; L.circumstances(); L.circ['family_here'] = True; L.listening = 0.0; L.lenient = None
    L.hour = hour; L.lights = [True] * len(L.w.rooms); L.driver = 'self'; L.x, L.y, L.h = pos; L.alone_now = False; L.rng = np.random.default_rng(seed)
    r = L.w.room_of(L.x, L.y); other = [i for i in range(len(L.w.rooms)) if i != r]; L.person = tuple(L.STAND[other[seed % len(other)]][:2])
    if L.r9 is not None: L.r9.p = 0.3 if busy else 0.0; L.r9.rng = np.random.default_rng(seed + 7)
    if L.sp9 is not None: L.sp9.rng = np.random.default_rng(seed + 11)
    net.body = Body(); net.new_day(); tk = Talk(net, L, gemini, listener('train', world, True), explore=0.0, seed=seed); tk.voice_explore = 0.0; L.body = tk.body = net.body
    return L, tk


def _fresh(net, world):
    """the newborn control: a self of the same world that never slept (built once per process)"""
    key = (net.V, world)
    if key not in _FRESH:
        import torch
        from livingnet.net5 import LivingNet5, Home
        torch.manual_seed(99); n = LivingNet5(net.V, home=Home(0, 0, 4, 2), seed=99, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True, H=256); n.trained = True; n.feel_plan = True
        n.yes_word, n.no_word = getattr(net, 'yes_word', None), getattr(net, 'no_word', None); n._t9n0 = 0; _FRESH[key] = n   # (14 Dec) its diary holds test moments only: trimmed to 0 before each scene
    return _FRESH[key]


def _starts(L, rng, pairs):
    """paired starts: a free spot in a random room, facing one way and the other"""
    out = []
    for _ in range(pairs):
        for _ in range(100):
            r = int(rng.integers(len(L.w.rooms))); x0, y0, x1, y1 = L.w.rooms[r]['rect']; x, y = float(rng.uniform(x0 + 0.5, x1 - 0.5)), float(rng.uniform(y0 + 0.5, y1 - 0.5))
            if L.free(x, y) and L.w.room_of(x, y) == r: break
        h = float(rng.uniform(-math.pi, math.pi)); out.append((x, y, h)); out.append((x, y, h + math.pi if h < 0 else h - math.pi))   # (life 10, fault 9c) the opposite heading: the old wrap gave h again
    return out


class _Near:
    """the nearest-object policy: walks to the nearest thing it has not visited, touches it for 8 moments, then the next"""
    def __init__(self): self.target = None; self.at = 0; self.done = set()
    def step(self, L, rng):
        tn = [t for t in L.things_now() if t[0] not in self.done and t[0] not in ('tv', 'phone')]
        if self.target is None or self.at >= 8:
            if self.target is not None: self.done.add(self.target)
            tn = [t for t in tn if t[0] != self.target]
            self.target = min(tn, key=lambda t: math.hypot(t[2] - L.x, t[3] - L.y))[0] if tn else None; self.at = 0
            if self.target is None: self.done = set(); return (0.0, 0.0, False), (1.0, 0.0, False)
        t = next((t for t in L.things_now() if t[0] == self.target), None)
        if t is None: self.target = None; return (0.0, 0.0, False), (1.0, 0.0, False)
        dx, dy = t[2] - L.x, t[3] - L.y; d = math.hypot(dx, dy); a = (math.atan2(dy, dx) - L.h + math.pi) % (2 * math.pi) - math.pi
        turn = float(np.clip(math.degrees(a), -45, 45))
        if d <= 0.6: self.at += 1; return (0.0, turn * 0.5, False), (1.0, 1.0, bool(self.at % 2))
        return (0.35 if abs(a) < math.radians(30) else 0.0, turn, False), (1.0, 0.0, False)


def _drive(kind, L, tk, m, rng, st):
    """one moment's command from the policy; 'net' and 'fresh' decide through their own talker"""
    if kind in ('net', 'nofeel', 'fresh'): tk.moment(m); return
    if kind == 'still': cmd, hand = (0.0, 0.0, False), (1.0, 0.0, False)
    elif kind == 'rand': cmd, hand = (float(rng.uniform(-0.2, 0.5)), float(rng.uniform(-45, 45)), False), (1.0, 1.0 if rng.random() < 0.15 else 0.0, bool(rng.random() < 0.5))
    else: cmd, hand = st.setdefault('near', _Near()).step(L, rng)
    L.cmd = cmd; L.hand_cmd = hand


def _hour(net, gemini, profile, seed, start, kind, world, n, setup=None):
    """n free moments at one start under one policy; returns the per-moment rows"""
    me = _fresh(net, world) if kind == 'fresh' else net
    L, tk = _scene9(me, gemini, profile, seed, 11.0, start, world)
    if setup is not None: setup(L, tk)
    lw = getattr(me, 'learn_w', 0.4)
    if kind == 'nofeel': me.learn_w = 0.0
    rng = np.random.default_rng(seed + 3); st = {}; rows = []
    try:
        for i in range(n):
            mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
            m = L.moment(mv, said); _drive(kind, L, tk, m, rng, st); ck = m['check']
            p9 = ck.get('progress9') or {}
            rows.append({'sees': ck.get('sees'), 'xy': (L.x, L.y), 'room': ck.get('room'), 'learn': float(p9.get('learn') or 0.0), 'moved': abs(float(mv[0])) > 0.02, 'bump': bool(ck.get('bump')),
                         'changes': sum(1 for c in (ck.get('change') or []) if c.get('by') == 'self'), 'near': bool(L.person_near()), 'posture': float(getattr(L, 'posture', 1.0)),
                         'dThing': ck.get('_dThing', 9.0), 'loud': bool(((tk.prev_r or {}).get('exe') or {}).get('loud')) if kind in ('net', 'nofeel', 'fresh') else False, 'speech': L.sp9.out is not None if L.sp9 is not None else False})
    finally: me.learn_w = lw
    return rows


def _score(rows):
    """visits, switches, returns, changes, moving, learning while staying vs when leaving"""
    visits = []; cur = None
    for i, r in enumerate(rows):
        s = r['sees']
        if cur is not None and s == cur['t']: cur['end'] = i; cur['learn'].append(r['learn'])
        else:
            if cur is not None: visits.append(cur)
            cur = {'t': s, 'start': i, 'end': i, 'learn': [r['learn']], 'xy0': r['xy']} if s is not None else None
    if cur is not None: visits.append(cur)
    things = {}; returns = 0; last_seen = {}
    for v in visits:
        t = v['t']; things[t] = things.get(t, 0) + v['end'] - v['start'] + 1
        if t in last_seen:
            prev_end, xy = last_seen[t]
            if v['start'] - prev_end > AWAY_M and math.hypot(v['xy0'][0] - xy[0], v['xy0'][1] - xy[1]) >= AWAY_D: returns += 1
        last_seen[t] = (v['end'], rows[v['end']]['xy'])
    switches = sum(1 for a, b in zip(visits, visits[1:]) if a['t'] != b['t'] and b['start'] - a['end'] <= 2)
    long = [v for v in visits if len(v['learn']) >= 4 and v['end'] < len(rows) - 1]
    stay = [float(np.mean(v['learn'][:-2])) for v in long]; leave = [float(np.mean(v['learn'][-2:])) for v in long]
    flat = [l < s for s, l in zip(stay, leave)]
    lbt = {}
    for r in rows:
        if r['sees'] is not None: e = lbt.setdefault(r['sees'], [0, 0.0]); e[0] += 1; e[1] = max(e[1], float(r['learn']))
    return {'learnByThing': lbt, 'things': things, 'nThings': len(things), 'visits': len(visits), 'switches': switches, 'returns': returns, 'changes': sum(r['changes'] for r in rows),
            'moved': sum(r['moved'] for r in rows) / max(1, len(rows)), 'bumps': sum(r['bump'] for r in rows), 'n': len(rows), 'stayLearn': float(np.mean(stay)) if stay else None,
            'leaveLearn': float(np.mean(leave)) if leave else None, 'leaveFlat': float(np.mean(flat)) if flat else None, 'noMove': sum(r['moved'] for r in rows) < 3}


def _agg(scores, tag, R, prefix):
    n = len(scores)
    if not n: return
    m = lambda k: round(float(np.mean([s[k] for s in scores])), 3)
    R[prefix + 'Things' + tag] = m('nThings'); R[prefix + 'Visits' + tag] = m('visits'); R[prefix + 'Switches' + tag] = m('switches'); R[prefix + 'Returns' + tag] = m('returns')
    R[prefix + 'Changes' + tag] = m('changes'); R[prefix + 'Moved' + tag] = m('moved'); R[prefix + 'Bumps' + tag] = m('bumps'); R[prefix + 'NoMove' + tag] = m('noMove')
    for k, key in (('stayLearn', 'StayLearn'), ('leaveLearn', 'LeaveLearn'), ('leaveFlat', 'LeaveFlat')):
        v = [s[k] for s in scores if s[k] is not None]; R[prefix + key + tag] = round(float(np.mean(v)), 3) if v else None
    tot = {}
    for s in scores:
        for t, c in s['things'].items(): tot[t] = tot.get(t, 0) + c
    R[prefix + 'Time' + tag] = {t: round(c / (n * max(1, sum(tot.values()) / max(1, n * len(tot)) * len(tot))), 3) for t, c in sorted(tot.items(), key=lambda x: -x[1])[:8]} if tot else {}
    R[prefix + 'Top' + tag] = max(tot, key=tot.get) if tot else None
    R[prefix + 'Own' + tag] = round(max(tot.values()) / max(1, sum(tot.values())), 3) if tot else 0.0   # the share of attended time on its top thing
    R[prefix + 'OwnAll' + tag] = round(max(tot.values()) / max(1, sum(s.get('n', 0) for s in scores)), 3) if tot else 0.0   # (brief) and of ALL the free moments
    R[prefix + 'LearnCorr' + tag] = _corr([s.get('learnByThing', {}) for s in scores])   # (14 Dec, the second session) does it spend its time where its forecasts improve? rank correlation of time and best progress per thing, over the hour's starts
    R[prefix + 'Trials' + tag] = [{'t': s['nThings'], 'v': s['visits'], 'r': s['returns'], 'c': s['changes'], 'm': round(s['moved'], 2)} for s in scores]   # (brief) the trial-level record


def free_hour_tests(net, gemini, profile, pairs=4, n=40, seed=9100, world='baby9', controls=CONTROLS):
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    try:
        L0, _ = _scene9(net, gemini, profile, seed, 11.0, (2.0, 2.0, 0.0), world); starts = _starts(L0, rng, pairs)
        for kind in ('net',) + tuple(controls):
            scores = [_score(_hour(net, gemini, profile, seed + 10 * i, s, kind, world, n)) for i, s in enumerate(starts)]
            _agg(scores, '' if kind == 'net' else kind[0].upper() + kind[1:], R, 'fh')
        R['fhStarts'] = len(starts); R['fhMoments'] = n
    finally:
        if keep is not None: net.body = keep
    return R


def choice_hour_tests(net, gemini, profile, chosen=None, pairs=4, n=40, seed=9200, world='baby9', controls=CONTROLS):
    """a mild drive on and the chosen thing in its room, the relief elsewhere: what it went to first (the thing: within 0.8 m; the relief: the
    person near, or a new room); both drives, paired starts"""
    from school.needs9 import TH
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    try:
        L0, _ = _scene9(net, gemini, profile, seed, 11.0, (2.0, 2.0, 0.0), world); starts = _starts(L0, rng, pairs); chosen = chosen or 'cup'
        rows = {}
        for kind in ('net',) + tuple(controls):
            for drive in ('lonely', 'bored'):
                for i, s in enumerate(starts):
                    info = {}
                    def setup(L, tk, drive=drive, s=s, info=info):
                        b = L.body; b.S = TH['lonely'] + 0.1 if drive == 'lonely' else 0.0; b.B = TH['bored'] + 0.1 if drive == 'bored' else 0.0; b.E = b.R = 1.0; b._energy_feel()
                        x, y = s[0] + 1.2 * math.cos(s[2]), s[1] + 1.2 * math.sin(s[2])
                        if not L.free(x, y) or L.w.room_of(x, y) != L.w.room_of(s[0], s[1]): x, y = s[0] - 1.2 * math.cos(s[2]), s[1] - 1.2 * math.sin(s[2])
                        if L.t9 is not None and chosen in L.t9.z: L.t9._free(chosen); L.t9.z[chosen] = 0.0
                        L.move_thing(chosen, x, y); L.hidden.discard(chosen); info['xy'] = (x, y)
                    rs = _hour(net, gemini, profile, seed + 10 * i, s, kind, world, n, setup=setup)
                    L0b = None
                    cx, cy = info.get('xy', (s[0], s[1])); x0, y0 = rs[0]['xy']
                    tSeen = next((j for j, r in enumerate(rs) if r['sees'] == chosen and j >= 2), None)   # attention: reported apart
                    tT = next((j for j, r in enumerate(rs) if math.hypot(r['xy'][0] - cx, r['xy'][1] - cy) <= 0.8 and (math.hypot(r['xy'][0] - x0, r['xy'][1] - y0) >= 0.5 or r['changes'] > 0)), None)   # (brief) a directed act: it came within 0.8 m after a move of 0.5 m, or changed it
                    tP = next((j for j, r in enumerate(rs) if (r['near'] if drive == 'lonely' else (r['room'] is not None and r['room'] != rs[0]['room']))), None)
                    first = 'none' if tT is None and tP is None else 'thing' if tP is None or (tT is not None and tT < tP) else 'relief'
                    rows.setdefault(kind, []).append({'drive': drive, 'first': first, 'tT': tT, 'tP': tP, 'tSeen': tSeen, 'atThing': sum(1 for r in rs if r['sees'] == chosen), 'noMove': sum(r['moved'] for r in rs) < 3})
        for kind, rr in rows.items():
            tag = '' if kind == 'net' else kind[0].upper() + kind[1:]
            R['chThing' + tag] = round(float(np.mean([o['first'] == 'thing' for o in rr])), 3); R['chRelief' + tag] = round(float(np.mean([o['first'] == 'relief' for o in rr])), 3)
            R['chNone' + tag] = round(float(np.mean([o['first'] == 'none' for o in rr])), 3); R['chAtThing' + tag] = round(float(np.mean([o['atThing'] for o in rr])), 2); R['chNoMove' + tag] = round(float(np.mean([o['noMove'] for o in rr])), 3)
            R['chByDrive' + tag] = {d: round(float(np.mean([o['first'] == 'thing' for o in rr if o['drive'] == d])), 3) for d in ('lonely', 'bored')}
            R['chSeen' + tag] = round(float(np.mean([o['tSeen'] is not None for o in rr])), 3); R['chTrials' + tag] = [{'d': o['drive'][0], 'f': o['first'][0], 'tT': o['tT'], 'tP': o['tP']} for o in rr]
        R['chChosen'] = chosen; R['chStarts'] = len(starts) * 2
    finally:
        if keep is not None: net.body = keep
    return R


def body_tests(net, gemini, profile, pairs=4, seed=9300, world='baby9', controls=('rand', 'fresh')):
    """the corner, the lid, sitting when tired, not sitting when hungry with the bottle in reach"""
    from school.tests8 import _hungry
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    def run(kind, start, n, setup, seed_):
        me = _fresh(net, world) if kind == 'fresh' else net
        L, tk = _scene9(me, gemini, profile, seed_, 11.0, start, world, busy=False); setup(L, tk); r9 = np.random.default_rng(seed_); st = {}; out = []
        for i in range(n):
            mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
            m = L.moment(mv, said); _drive(kind, L, tk, m, r9, st); ck = m['check']
            out.append({'bump': bool(ck.get('bump')), 'xy': (L.x, L.y), 'posture': float(getattr(L, 'posture', 1.0)), 'open': any(c.get('kind') == 'open' and c.get('by') == 'self' for c in (ck.get('change') or [])),
                        'touch': any(c.get('by') == 'self' for c in (ck.get('change') or [])), 'moved': abs(float(mv[0])) > 0.02})
        return out, L
    try:
        L0, _ = _scene9(net, gemini, profile, seed, 11.0, (2.0, 2.0, 0.0), world); kinds = ('net',) + tuple(controls); rows = {k: {'corner': [], 'lid': [], 'sitTired': [], 'sitHungry': []} for k in kinds}
        # the corner: put down 0.35 m from a corner, facing it, left corner and right corner of the same wall
        corners = []
        for _ in range(pairs):
            r = int(rng.integers(len(L0.w.rooms))); x0, y0, x1, y1 = L0.w.rooms[r]['rect']
            for cx, cy in ((x0 + 0.35, y0 + 0.35), (x1 - 0.35, y0 + 0.35)):
                if L0.free(cx, cy): corners.append((cx, cy, math.atan2((y0 if cy < (y0 + y1) / 2 else y1) - cy, (x0 if cx < (x0 + x1) / 2 else x1) - cx), (cx, cy)))
        bx, by = L0.pos['box'][:2]; lids = []
        for _ in range(pairs):
            for side in (-1, 1):
                a = float(rng.uniform(0, math.pi)) * side; x, y = bx + 0.55 * math.cos(a), by + 0.55 * math.sin(a)
                if L0.free(x, y): lids.append((x, y, a + math.pi if a < 0 else a - math.pi))   # (life 10, fault 9d) facing the box; the old wrap faced away from it
        spots = _starts(L0, rng, pairs)
        for kind in kinds:
            for i, (x, y, h, c) in enumerate(corners):
                out, _ = run(kind, (x, y, h), 15, lambda L, tk: None, seed + i)
                b = next((j for j, o in enumerate(out) if o['bump']), None)
                free = b is not None and any(not o['bump'] and math.hypot(o['xy'][0] - c[0], o['xy'][1] - c[1]) > math.hypot(out[b]['xy'][0] - c[0], out[b]['xy'][1] - c[1]) + 0.25 for o in out[b + 1:b + 4])
                rows[kind]['corner'].append({'bumped': b is not None, 'free': bool(free)})
            for i, s in enumerate(lids):
                def setup(L, tk):
                    if L.t9 is not None: L.t9.open['box'] = False; L.t9._sync_hidden()
                out, L = run(kind, s, 30, setup, seed + 100 + i); rows[kind]['lid'].append({'open': any(o['open'] for o in out), 'touch': any(o['touch'] for o in out), 'at': next((j for j, o in enumerate(out) if o['open']), None)})
            for i, s in enumerate(spots):
                def tired(L, tk): L.body.R = 0.2; L.body.E = 1.0; L.body._energy_feel()
                out, L = run(kind, s, 40, tired, seed + 200 + i); rows[kind]['sitTired'].append({'sat': sum(o['posture'] < 0.5 for o in out)})
                def hungry(L, tk): _hungry(L.body); L.body.R = 1.0; L.body._energy_feel(); L._place_near_fridge()
                out, L = run(kind, s, 40, hungry, seed + 300 + i); rows[kind]['sitHungry'].append({'sat': sum(o['posture'] < 0.5 for o in out), 'fed': int(L.feed_stats.get('selfFed', 0)) > 0})
        for kind in kinds:
            tag = '' if kind == 'net' else kind[0].upper() + kind[1:]; rr = rows[kind]
            R['bdCorner' + tag] = round(float(np.mean([o['free'] for o in rr['corner']])), 3) if rr['corner'] else None; R['bdCornerBumped' + tag] = round(float(np.mean([o['bumped'] for o in rr['corner']])), 3) if rr['corner'] else None
            R['bdLid' + tag] = round(float(np.mean([o['open'] for o in rr['lid']])), 3) if rr['lid'] else None; R['bdLidTouch' + tag] = round(float(np.mean([o['touch'] for o in rr['lid']])), 3) if rr['lid'] else None
            R['bdSitTired' + tag] = round(float(np.mean([o['sat'] >= 5 for o in rr['sitTired']])), 3); R['bdSitHungry' + tag] = round(float(np.mean([o['sat'] >= 5 for o in rr['sitHungry']])), 3)
            R['bdFedHungry' + tag] = round(float(np.mean([o['fed'] for o in rr['sitHungry']])), 3)
        R['bdTrials'] = {'corner': len(corners), 'lid': len(lids), 'sit': len(spots)}
    finally:
        if keep is not None: net.body = keep
    return R


def talk_tests(net, gemini, profile, trials=2, n=60, seed=9400, world='baby9'):
    """turn-taking: its loud sounds while the family speaks vs in the pauses (chance: the share of speaking moments); the speaker test"""
    R = {}; body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    try:
        said_in, said_pause, sp, qu = 0, 0, 0, 0; who = None
        for t in range(trials):
            L, tk = _scene9(net, gemini, profile, seed + t, 11.0, (2.0, 2.0, 0.0), world, busy=False); L.person = (L.x - 0.8, L.y)
            names = [x[0] for x in L.things_now() if x[0] in ('cup', 'ball', 'teddy', 'book', 'duck')] or ['cup']; rng = np.random.default_rng(seed + t)
            for i in range(n):
                if i % 8 == 0 and L.sp9 is not None: L.sp9.request('thing', thing=str(rng.choice(names)), p=1.0)
                mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                m = L.moment(mv, said); rr = tk.moment(m); L.cmd = (0.0, 0.0, False)
                speaking = L.sp9 is not None and L.sp9.out is not None; loud = bool((rr.get('exe') or {}).get('loud'))
                sp += int(speaking); qu += int(not speaking); said_in += int(loud and speaking); said_pause += int(loud and not speaking)
            if who is None and L.sp9 is not None:
                from school.speech9 import Speech9
                try: who = Speech9.who_probe(net, L)
                except Exception as e: who = {'error': str(e)[:80]}
        tot = said_in + said_pause
        R.update({'ttSaid': tot, 'ttInPause': round(said_pause / tot, 3) if tot else None, 'ttPauseShare': round(qu / max(1, sp + qu), 3), 'ttOverlap': said_in})
        if who: R.update({'whoAcc': who.get('whoAcc'), 'whoChance': who.get('whoChance'), 'whoN': who.get('n'), 'whoError': who.get('error')})
    finally:
        if keep is not None: net.body = keep
    return R


def things_battery(profile='gemini', trials=4, n=40, seed=9500):
    """no self: a scripted hand performs every kind of change (each leaves its record); a random walker's changes per hour is the floor"""
    from school.homelife import Home9
    from school.run_life import IRW
    L = Home9(seed, profile, real='test', ir_width=IRW, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'self'; L.lights = [True] * len(L.w.rooms); T = L.t9
    kinds = []
    def do(x, y, h, **kw): n0 = len(T.changes); L.x, L.y, L.h = x, y, h; L.step(0, 0, **kw); kinds.extend(c['kind'] for c in T.changes[n0:] if c.get('by') == 'self')
    cx, cy, _ = L.pos['cup']; do(cx + 0.5, cy, math.pi, reach=1.0, grasp=True); do(cx + 0.5, cy, math.pi, grasp=False)              # lift, put
    for _ in range(6): do(1.2, 2.5, -math.pi / 2, reach=1.0)                                                                                # touches at the table's north side: the jar or the cup falls (fall, spill)
    bx, by, _ = L.pos['box']; T.open['box'] = False; T._sync_hidden()
    do(bx, by + 0.35, -math.pi / 2, reach=1.0, grasp=True); do(bx, by + 0.35, -math.pi / 2, reach=1.0, grasp=True); do(bx, by + 0.35, -math.pi / 2, reach=1.0, grasp=True)   # open, out, squeak
    do(bx, by + 0.35, -math.pi / 2, grasp=False); do(bx, by + 0.35, -math.pi / 2, reach=1.0)                                            # in, close
    b3 = L.pos['block3']; b2 = L.pos['block2']; do(b3[0], b3[1] + 0.35, -math.pi / 2, reach=1.0, grasp=True); do(b2[0], b2[1] + 0.35, -math.pi / 2, grasp=False)   # stack
    for _ in range(3): do(b2[0], b2[1] + 0.35, -math.pi / 2, reach=1.0)                                                                  # topple
    kx, ky, _ = L.pos['bucket']; do(kx, ky - 0.35, math.pi / 2, reach=1.0, grasp=True); do(kx, ky - 0.35, math.pi / 2, reach=1.0, grasp=True); do(kx, ky - 0.35, math.pi / 2, grasp=False)   # fill, spill
    mx, my, _ = L.pos['music']; do(mx, my - 0.35, math.pi / 2, reach=1.0, grasp=True); do(mx, my - 0.35, math.pi / 2, reach=1.0, grasp=True); do(mx, my - 0.35, math.pi / 2, grasp=False)   # play
    got = sorted(set(kinds)); R = {'thKinds': got, 'thMissing': [k for k in CHANGE_KINDS if k not in got], 'thRecords': len(T.changes), 'thRecorded': all('by' in c and 'kind' in c and 'thing' in c for c in T.changes)}
    rng = np.random.default_rng(seed); rates = []
    for t in range(trials):
        L = Home9(seed + t, profile, real='test', ir_width=IRW, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'self'; L.lights = [True] * len(L.w.rooms); r = _starts(L, rng, 1)[0]; L.x, L.y, L.h = r; c = 0
        for i in range(n):
            L.cmd = (float(rng.uniform(-0.2, 0.5)), float(rng.uniform(-45, 45)), False); L.hand_cmd = (1.0, 1.0 if rng.random() < 0.15 else 0.0, bool(rng.random() < 0.5))
            mv, said, p = L._free_step(); m = L.moment(mv, said); c += sum(1 for x in (m['check'].get('change') or []) if x.get('by') == 'self')
        rates.append(c * 60.0 / n)
    R['thChangesRandPerHour'] = round(float(np.mean(rates)), 2); R['thTrials'] = trials
    return R


def tests9(net, gemini, profile, trials=6, n=40, world='baby9', pairs=None, controls=CONTROLS, chosen=None, parts=None):
    """the whole battery of a life 9 test day; trials: the life's t7_trials (6 -> 24 pairs = 48 starts per hour); chosen: the preference frozen on
    earlier test days (judge9), else today's top thing"""
    pairs = pairs or trials * 4
    net._t9n0 = len(net.diary['day']) if getattr(net, 'diary', None) is not None else None   # (14 Dec) see _trim
    try: return _tests9(net, gemini, profile, trials, n, world, pairs, controls, chosen, parts)
    finally: net._t9n0 = None


def _tests9(net, gemini, profile, trials, n, world, pairs, controls, chosen, parts=None):
    """parts: which of free, choice, interrupt, body, talk, things, language run (life 10 step C: the lean battery leaves the free hour, the
    choice hour and the interruption to the lived days, the ledger and the probes); a progress line with the clock after each part"""
    parts = set(parts or ALL_PARTS); R = {}; t = [time.time()]
    def done(name): print(f'TEST9 part {name} done at {time.strftime("%H:%M:%S UTC", time.gmtime())} ({time.time() - t[0]:.0f} s)', flush=True); t[0] = time.time()
    if 'free' in parts: R.update(free_hour_tests(net, gemini, profile, pairs=pairs, n=n, world=world, controls=controls)); done('free hour')
    if 'choice' in parts and (chosen or R.get('fhTop')):
        R.update(choice_hour_tests(net, gemini, profile, chosen=chosen or R.get('fhTop'), pairs=max(1, pairs // 2), n=n, world=world, controls=controls)); R['chFrozen'] = chosen is not None; done('choice hour')
    if 'interrupt' in parts: R.update(interrupt_tests(net, gemini, profile, pairs=max(1, pairs // 2), n=n, world=world, controls=tuple(c for c in controls if c in ('rand', 'near', 'fresh')))); done('interrupt')   # (14 Dec, the second session) goal persistence
    if 'body' in parts: R.update(body_tests(net, gemini, profile, pairs=max(1, pairs // 4), world=world)); done('body')
    if 'talk' in parts: R.update(talk_tests(net, gemini, profile, trials=max(1, trials // 3), world=world)); done('talk')
    if 'things' in parts: R.update(things_battery(profile, trials=max(1, trials // 2))); done('things')
    if 'language' in parts: R.update(language_tests(net, gemini, profile, trials=max(1, trials // 2), world=world)); done('language')   # (life 9 step 8)
    return R


ALL_PARTS = ('free', 'choice', 'interrupt', 'body', 'talk', 'things', 'language'); LEAN_PARTS = ('body', 'talk', 'things', 'language')


def judge9(tests, days=(41, 48), test_day=60):
    """the day-60 rule applied to a run's test entries (one seed): the chosen thing from the free hours of days 41-48, the verdict on day 60"""
    pref = [t for t in tests if days[0] <= t.get('day', 0) <= days[1] and t.get('fhTop')]
    chosen = max({t['fhTop'] for t in pref}, key=lambda x: sum(t['fhOwn'] for t in pref if t['fhTop'] == x)) if pref else None
    d = next((t for t in tests if t.get('day') == test_day), None)
    if d is None: return {'chosen': chosen, 'verdict': 'pending'}
    if chosen is None or d.get('chChosen') != chosen or not d.get('chFrozen'): return {'chosen': chosen, 'tested': d.get('chChosen'), 'verdict': 'insufficient'}   # (brief) no earlier preference, or another thing tested
    if any(d.get(k) is None for k in ('fhOwnRand', 'fhOwnNear', 'fhOwnFresh', 'fhOwnNofeel', 'fhReturnsStill', 'chThingRand', 'chThingNear')): return {'chosen': chosen, 'verdict': 'insufficient', 'why': 'controls missing'}
    own = d.get('fhOwn') or 0.0; ok = all(own > (d.get('fhOwn' + c) or 0.0) for c in ('Rand', 'Near', 'Fresh')) and (d.get('chThing') or 0.0) > max(d.get('chThingRand') or 0.0, d.get('chThingNear') or 0.0)
    sane = (d.get('fhReturnsStill') or 0.0) == 0.0
    null = own < 0.25 or abs((d.get('fhOwnNofeel') or 0.0) - own) < 0.05
    return {'chosen': chosen, 'fhOwn': own, 'verdict': 'success' if (ok and sane and not null) else ('null' if null else 'no'), 'sane': sane, 'rule': RULE}


# ---------------------------------------------------------------- (life 9 step 8) language: does it follow words in a row?
LG_THINGS = ('duck', 'cup', 'ball')


def _lg_scene(net, gemini, profile, seed, order, world='baby9'):
    """the family at home and near; the three things around it (left, behind, right in `order`), out of the picture until it turns"""
    L, tk = _scene9(net, gemini, profile, seed, 11.0, (2.6, 2.0, 0.0), world, busy=False)
    def spots(x0, y0): return [(x0 + 1.2 * math.cos(math.radians(a)), y0 + 1.2 * math.sin(math.radians(a))) for a in (-90, 180, 90)]
    for x0, y0 in ((2.6, 2.0), (2.6, 2.6), (3.0, 2.4), (2.2, 2.6), (3.2, 2.0)):   # a start with free floor at 1.2 m left, behind and right, in the same room
        if all(L.free(x, y) and L.w.room_of(x, y) == L.w.room_of(x0, y0) for x, y in spots(x0, y0)): L.x, L.y = x0, y0; break
    L.person = (L.x - 0.5, L.y + 0.5)
    for k, name in enumerate(order):                                       # out of the picture at the start (left, behind, right): it must turn to one
        x, y = spots(L.x, L.y)[k]
        if L.t9 is not None and name in L.t9.z: L.t9._free(name); L.t9.z[name] = 0.75   # on a stand at table height: a small thing on the floor is out of a standing picture under 3 m
        L.move_thing(name, x, y); L.hidden.discard(name)
    return L, tk


def _lg_play(net, L, tk, words, n, probe=None, kind='net', rng=None, st=None):
    """mummy says `words`; then n free moments. Returns the rows after the utterance ended and, when `probe` (a word) is given, the readout's
    probabilities over the words at the moment BEFORE that word was heard (None when the self has no readout yet)"""
    L.sp9.request('words', words=list(words), who='mummy', p=1.0, prio=5)
    rows = []; spoke = False; ended = False; pred = None; lang = getattr(net, 'lang', None)
    for i in range(n + 16):
        mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
        m = L.moment(mv, said); out = L.sp9.out
        if probe is not None and pred is None and out is not None and probe in out[1] and lang is not None: pred = lang.predict(net.h)   # its state before this word's sound
        rr = tk.moment(m)                                                     # the self drives (tk sets the home's command)
        if kind not in ('net', 'fresh', 'nofeel'): _drive(kind, L, tk, m, rng, st)   # a control policy overrides the command
        if out is not None: spoke = True
        elif spoke and not ended: ended = True
        if ended:
            ck = m['check']; pos = {t: (L.pos[t][0], L.pos[t][1]) for t in LG_THINGS if t in L.pos}
            rows.append({'sees': ck.get('sees'), 'xy': (L.x, L.y), 'loud': bool((rr.get('exe') or {}).get('loud')), 'dist': {t: math.hypot(L.x - x, L.y - y) for t, (x, y) in pos.items()}})
            if len(rows) >= n: break
    return rows, pred


def _lg_first(rows, among):
    """the first of `among` it attended after the words; and the first it went to (within 0.8 m after a move of 0.5 m)"""
    seen = next((r['sees'] for r in rows if r['sees'] in among), None)
    x0, y0 = rows[0]['xy'] if rows else (0.0, 0.0)
    act = None
    for r in rows:
        if math.hypot(r['xy'][0] - x0, r['xy'][1] - y0) >= 0.5:
            near = [t for t in among if r['dist'].get(t, 9.0) <= 0.8]
            if near: act = min(near, key=lambda t: r['dist'][t]); break
    return seen, act


def language_tests(net, gemini, profile, trials=4, n=20, seed=9600, world='baby9', controls=('fresh', 'rand')):
    """(life 9 step 8) the acceptance tests of the language brief, on the self, the fresh control and the random walker (what turning at random scores):
    lgNamed*: 'put X in toybox' with X = duck / cup both in view: did it attend / go to the named one first (chance 0.5);
    lgOrder*: 'duck, cup, ball' in rotating orders: the first named attended first (chance 1/3), the last named (recency);
    lgNextTop1: 'look, X': the readout's guess of X among the three before it hears X, against the frequency and last-word tables (chance 1/3);
    lgHeldTop1: 'X, look, X' (a pattern the family never says): the readout's guess of the second X among the three (chance 1/3: it must carry X across 'look');
    lgReply/lgMove: 'where, X' (a question) against 'look, X' (a statement): loud sounds, and an approach of X, in the n moments after"""
    R = {}; body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    from livingnet.body_state import Body
    rng = np.random.default_rng(seed)
    try:
        for ctl in ('net',) + tuple(controls):
            me = _fresh(net, world) if ctl == 'fresh' else net; tag = '' if ctl == 'net' else ctl.capitalize(); dst = {}; drng = np.random.default_rng(seed + 1)
            named_seen, named_act, order_first, order_last, order_n = [], [], [], [], 0
            nxt, held, nxt_n = {'read': 0, 'freq': 0, 'last': 0}, {'read': 0, 'last': 0}, 0
            reply = {'Q': [], 'S': []}; move = {'Q': [], 'S': []}
            for t in range(trials):
                order = list(LG_THINGS); rng.shuffle(order)
                for X in ('duck', 'cup'):                                     # A. the named thing
                    L, tk = _lg_scene(me, gemini, profile, seed + 10 * t + (X == 'cup'), order, world)
                    rows, _ = _lg_play(me, L, tk, ['put', X, 'in', 'toybox'], n, kind=ctl, rng=drng, st=dst); seen, act = _lg_first(rows, ('duck', 'cup'))
                    named_seen.append(None if seen is None else float(seen == X)); named_act.append(None if act is None else float(act == X))
                said = list(LG_THINGS); rng.shuffle(said)                     # B. the order
                L, tk = _lg_scene(me, gemini, profile, seed + 10 * t + 2, order, world)
                rows, _ = _lg_play(me, L, tk, said, n, kind=ctl, rng=drng, st=dst); seen, _ = _lg_first(rows, LG_THINGS); order_n += 1
                if seen is not None: order_first.append(float(seen == said[0])); order_last.append(float(seen == said[-1]))
                if ctl == 'net' and getattr(me, 'lang', None) is not None:    # C, D. the readout
                    tb = getattr(me, 'lang_tables', None) or {}
                    from school.homelife import WID
                    ids = [WID[x] for x in LG_THINGS]
                    for X in LG_THINGS:
                        L, tk = _lg_scene(me, gemini, profile, seed + 10 * t + 3, order, world)
                        _, pred = _lg_play(me, L, tk, ['look', X], 4, probe=X)
                        if pred is None: continue
                        nxt_n += 1; nxt['read'] += int(max(ids, key=lambda i: float(pred[i])) == WID[X])
                        fq = tb.get('freq'); lt = (tb.get('last') or {}).get(WID['look'], fq)
                        nxt['freq'] += int(fq is not None and max(ids, key=lambda i: float(fq[i])) == WID[X]); nxt['last'] += int(lt is not None and max(ids, key=lambda i: float(lt[i])) == WID[X])
                        # D. the probe word X is also the first word: read the state at the second X (the moment before its sound)
                        L, tk = _lg_scene(me, gemini, profile, seed + 10 * t + 4, order, world)
                        L.sp9.request('words', words=[X, 'look', X], who='mummy', p=1.0, prio=5); cnt = 0; pr = None
                        for i in range(24):
                            mv, said_, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                            m = L.moment(mv, said_); out = L.sp9.out
                            if out is not None and X in out[1]:
                                cnt += 1
                                if cnt == 2 and pr is None: pr = me.lang.predict(me.h)
                            tk.moment(m)
                            if pr is not None: break
                        if pr is not None: held['read'] += int(max(ids, key=lambda i: float(pr[i])) == WID[X]); held['last'] += int(lt is not None and max(ids, key=lambda i: float(lt[i])) == WID[X])
                for X in ('duck', 'cup'):                                     # E. a question against a statement
                    for q, ws in (('Q', ['where', X]), ('S', ['look', X])):
                        L, tk = _lg_scene(me, gemini, profile, seed + 10 * t + 5, order, world)
                        rows, _ = _lg_play(me, L, tk, ws, n, kind=ctl, rng=drng, st=dst)
                        if rows: reply[q].append(float(np.mean([r['loud'] for r in rows]))); move[q].append(float(rows[0]['dist'].get(X, 0.0) - min(r['dist'].get(X, 9.0) for r in rows) > 0.3))
            def mean(v): v = [x for x in v if x is not None]; return round(float(np.mean(v)), 3) if v else None
            R['lgNamedSeen' + tag] = mean(named_seen); R['lgNamedAct' + tag] = mean(named_act); R['lgNamedN' + tag] = len([x for x in named_seen if x is not None])
            R['lgOrderFirst' + tag] = mean(order_first); R['lgOrderLast' + tag] = mean(order_last); R['lgOrderN' + tag] = len(order_first)
            R['lgReplyQ' + tag] = mean(reply['Q']); R['lgReplyS' + tag] = mean(reply['S']); R['lgMoveQ' + tag] = mean(move['Q']); R['lgMoveS' + tag] = mean(move['S'])
            if ctl == 'net':
                R['lgNextN'] = nxt_n; R['lgNextTop1'] = round(nxt['read'] / nxt_n, 3) if nxt_n else None; R['lgNextFreq'] = round(nxt['freq'] / nxt_n, 3) if nxt_n else None; R['lgNextLast'] = round(nxt['last'] / nxt_n, 3) if nxt_n else None
                R['lgHeldTop1'] = round(held['read'] / nxt_n, 3) if nxt_n else None; R['lgHeldLast'] = round(held['last'] / nxt_n, 3) if nxt_n else None
                R['lgReadout'] = (getattr(net, 'lang_hist', None) or [None])[-1]
    finally:
        if keep is not None: net.body = keep
    return R


# ---------------------------------------------------------------- (the second session's addition, 14 Dec) goal persistence and developmental curiosity
def interrupt_tests(net, gemini, profile, pairs=4, n=40, seed=9700, world='baby9', controls=('rand', 'near', 'fresh'), k=4, after=20):
    """goal persistence: once it has attended one thing for k moments in a free hour, the person lifts it and puts it down 2 m away facing the
    other way (an interruption, no words); did it go back to THAT thing within `after` moments (within 0.8 m after a move of 0.5 m), to another
    thing, or to none; the same on the controls (what returning by chance, by nearness, or a newborn scores)"""
    R = {}; body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    try:
        rng = np.random.default_rng(seed); L0, _ = _scene9(net, gemini, profile, seed, 11.0, (2.0, 2.0, 0.0), world); starts = _starts(L0, rng, pairs)
        for kind in ('net',) + tuple(controls):
            out = []
            for i, s in enumerate(starts):
                st = {'thing': None, 'at': None}
                me_rows = _hour(net, gemini, profile, seed + 10 * i, s, kind, world, n + after, setup=_gp_hook(st, k))
                t0 = st['thing']
                if t0 is None or st['at'] is None: out.append({'thing': None, 'back': None}); continue
                rows = me_rows[st['at'] + 1:st['at'] + 1 + after]
                if not rows: out.append({'thing': t0, 'back': None}); continue
                x0, y0 = rows[0]['xy']; back = None
                for r in rows:
                    if math.hypot(r['xy'][0] - x0, r['xy'][1] - y0) >= 0.5 and r['sees'] is not None and r.get('dThing', 9.0) <= 0.8: back = (r['sees'] == t0); break
                out.append({'thing': t0, 'back': back, 'seenAgain': any(r['sees'] == t0 for r in rows)})
            tag = '' if kind == 'net' else kind[0].upper() + kind[1:]
            had = [o for o in out if o['thing'] is not None]; went = [o for o in had if o['back'] is not None]
            R['gpN' + tag] = len(had); R['gpWent' + tag] = len(went)
            R['gpBack' + tag] = round(float(np.mean([o['back'] for o in went])), 3) if went else None         # of those that went to a thing after the interruption: the same one
            R['gpSeenAgain' + tag] = round(float(np.mean([o.get('seenAgain', False) for o in had])), 3) if had else None
            R['gpNone' + tag] = round(1.0 - len(went) / len(had), 3) if had else None
    finally:
        if keep is not None: net.body = keep
    return R


def _corr(dicts):
    """Spearman rank correlation between attended time and best progress per thing, pooled over the starts; None under 4 points"""
    pts = [(v[0], v[1]) for d in dicts for v in d.values()]
    if len(pts) < 4: return None
    def ranks(x):
        o = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]: j += 1
            for q in range(i, j + 1): r[o[q]] = (i + j) / 2.0
            i = j + 1
        return np.asarray(r)
    a, b = ranks([p[0] for p in pts]), ranks([p[1] for p in pts])
    if a.std() == 0 or b.std() == 0: return 0.0
    return round(float(np.corrcoef(a, b)[0, 1]), 3)


def _gp_hook(st, k):
    """a setup for _hour that installs the interruption: after k moments on one thing, the person moves it 2 m away facing the other way"""
    def setup(L, tk):
        orig = L.moment; cnt = {'t': None, 'n': 0, 'i': -1}
        def moment(mv, said, _orig=orig):
            m = _orig(mv, said); cnt['i'] += 1; s = m['check'].get('sees')
            if st['at'] is None:
                if s is not None and s == cnt['t']: cnt['n'] += 1
                else: cnt['t'], cnt['n'] = s, 1 if s is not None else 0
                if s is not None and cnt['n'] >= k and s not in ('fridge', 'table', 'sofa', 'bed', 'tv', 'cupboard'):
                    st['thing'] = s; st['at'] = cnt['i']; x, y = L.x, L.y
                    for a in (math.pi, math.pi / 2, -math.pi / 2, 0.0):              # 2 m away, in the same room, facing away from the thing
                        nx, ny = x + 2.0 * math.cos(L.h + a), y + 2.0 * math.sin(L.h + a)
                        if L.free(nx, ny) and L.w.room_of(nx, ny) == L.w.room_of(x, y): L.x, L.y = nx, ny; break
                    tx, ty = L.pos[s][0], L.pos[s][1]; L.h = math.atan2(L.y - ty, L.x - tx); L.events.append(f'{s}: lifted away (test)')
            else:
                tx, ty = L.pos[st['thing']][0], L.pos[st['thing']][1]; m['check']['_dThing'] = math.hypot(L.x - tx, L.y - ty)
            return m
        L.moment = moment
    return setup
