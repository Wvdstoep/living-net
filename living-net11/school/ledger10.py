"""ledger10.py - life 10 step A (LIFE10-NOTES item 20A): THE LIVED DAY IS THE INSTRUMENT.

From one day's frames (the viewer's day-NNN.json: episodes[0].frames + world) the ledger counts, per thing and per day, what we
found by hand in life 9B: lifts, holds, releases, grip kept after a lift, pushes, opens/closes, who did it, visits of the self
to each thing's place (self-driven, within 0.8 m, after at least 20 moments away), whether the thing was in sight during the
approach (sight) or not (memory or habit), the morning approach within the first 40 self-driven moments, returns across days,
conflicts and winners, the light ladder's rung, bumps per metre, needs the self made itself, the day's world variations, who
was home, alone moments, speech counts. ledger_life() joins the days: days between self-initiated visits per thing, visits to
the last-seen place, the grip-keeping curve, the morning-approach series. Nothing here trains or touches the self: it reads.
Acceptance (lab/ledger_accept.py): run over 9B's 32 days it must find the duck/box thread, the jar day 13, the ball day 19,
the grip curve and the mornings without a human.
"""
import json, math, re, collections

NEAR = 0.8; AWAY = 20; MORNING = 40; SIGHT_BACK = 10
CONE_D, CONE_A, PERSON_NEAR = 0.85, math.radians(40), 2.0   # (R1) the cone is the hand's true reach (things9.hand: 0.85 m, 40 deg), judged on the pose BEFORE the action   # (life 10 A3) the hand's cone (things9.hand: 0.85 m incl. the arm; a thing within 0.5 m and 40 deg is a verified opportunity); (h3) a person within 2 m is 'near'


def _room_of(world, x, y):
    for i, r in enumerate(world.get('rooms') or []):
        if r.get('x', 0) <= x < r.get('x1', 0) and r.get('y', 0) <= y < r.get('y1', 0): return i
    return None


def pickup_source(f, prev=None):
    """(life 10 A3; R1) who initiated the hand that lifted in frame f: the command was decided in the PREVIOUS frame (f's hand and change records are
    what the body did; f's dec is the next decision). From prev: 'explore' (a try-out replaced the hand), 'plan' (the planner's wish reached or
    grasped), else 'direct' (the policy's own output); 'unknown' without a previous self-driven frame (a lift at the day's first moment, after a carry)"""
    p = prev if prev is not None else f
    if prev is None or p.get('driver') != 'self' or not (p.get('dec') or p.get('exe')): return 'unknown'
    dec = p.get('dec') or {}; exe = p.get('exe') or {}; act = p.get('act') or {}
    if dec.get('handTry'): return 'explore'
    w = (dec.get('plan') or {}).get('wish'); hx = exe.get('hand') or [0, 0, False]
    if 'handTry' not in dec:                                                                                      # older frames (9B): no record of the try-out itself
        if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]) and len(hx) >= 3 and abs(float(hx[0]) - float(w[3] or 0)) < 0.02 and abs(float(hx[1]) - float(w[4] or 0)) < 0.02 and bool(hx[2]) == bool(w[5]):
            return 'plan'                                                                                         # the executed hand IS the planner's wish
        if float(hx[1]) >= 0.99 and float(act.get('reach', 1.0)) < 0.5: return 'explore'                           # the try-out set reach/grasp to 1.0 where the net said less
        if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]): return 'plan'
        return 'direct'
    if (dec.get('intent') or {}).get('won'): return 'retained'                                                 # (S1) a retained intention (D2) won the command
    raw = dec.get('handRaw')
    if raw and len(raw) >= 3 and len(hx) >= 3 and abs(float(hx[0]) - float(raw[0] or 0)) < 0.02 and abs(float(hx[1]) - float(raw[1] or 0)) < 0.02 and bool(hx[2]) == bool(raw[2]):
        return 'raw'                                                                                               # (S1) the net's own hand went out unchanged: the planner weighed it and let it be
    if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]): return 'plan'
    return 'direct'


def release_source(prev):
    """(S1) who opened the hand that let go in a frame: read from the previous frame's decision. 'explore' (a try-out opened it), 'retained'
    (a retained intention won), 'own' (the net's own hand asked to open), else 'plan' (the planner opened it); 'unknown' without a deciding frame"""
    if prev is None or prev.get('driver') != 'self' or not prev.get('dec'): return 'unknown'
    dec = prev['dec']
    if dec.get('handTry'): return 'explore'
    if (dec.get('intent') or {}).get('won'): return 'retained'
    raw = dec.get('handRaw')
    if raw and len(raw) >= 3 and not raw[2]: return 'own'
    return 'plan'


def _pos_of(frame, world_fixed, name, last):
    th = frame.get('things') or {}
    if name in th: return (th[name][0], th[name][1]), True
    if name in world_fixed: return world_fixed[name], True
    return last.get(name), False                                            # hidden (in a closed container): where it was last known


def ledger_day(doc):
    fr = doc['episodes'][0]['frames']; world = doc.get('world') or {}
    fixed = {t['name']: (t['x'], t['y']) for t in world.get('things', []) if not t.get('movable')}
    names = [t['name'] for t in world.get('things', [])] or sorted({k for f in fr for k in (f.get('things') or {})})
    T = {n: {'seen': 0, 'firstSeen': None, 'firstContact': None, 'lifts': 0, 'liftsPerson': 0, 'holdMoments': 0, 'releases': 0, 'gripKept': 0, 'pushes': 0, 'pushesPerson': 0,
             'opens': 0, 'closes': 0, 'opensPerson': 0, 'closesPerson': 0, 'touches': 0, 'carriedWith': 0, 'visits': 0, 'visitsSight': 0, 'visitsMemory': 0, 'visitMoments': [],
             'changesSelf': 0, 'changesPerson': 0, 'changesWorld': 0, 'lastSeen': None, 'lastPos': None, 'moved': 0.0, 'liftsBy': {'direct': 0, 'raw': 0, 'retained': 0, 'plan': 0, 'explore': 0, 'unknown': 0}} for n in names}
    movable = {t['name'] for t in world.get('things', []) if t.get('movable')} or set(names)
    last = {}; near_since = {n: -AWAY for n in names}; in_near = {n: False for n in names}
    if fr:                                                                       # a thing beside it when the day begins (the bed) is not a visit: it must go away and come back
        for n in names:
            p0, _ = _pos_of(fr[0], fixed, n, last)
            if p0 is not None and math.hypot(fr[0]['x'] - p0[0], fr[0]['y'] - p0[1]) < NEAR: in_near[n] = True; near_since[n] = 0
    day = {'moments': len(fr), 'today': [], 'familyHere': True, 'alone': 0, 'selfMoments': 0, 'carried': 0, 'metresSelf': 0.0, 'bumps': 0, 'said': 0, 'understood': 0, 'wordsUnderstood': collections.Counter(),
           'conflicts': collections.Counter(), 'ladderMax': 0, 'ladderTries': 0, 'needs': collections.Counter(), 'needsSelfMade': 0, 'presses': 0, 'lightsBySelf': 0, 'lightsByPerson': 0, 'lightsByWorld': 0, 'pressesSelf': 0, 'liftsOutsideCone': 0, 'morning': None, 'morningFirst': None, 'morningAll': [],
           'start': (round(fr[0]['x'], 2), round(fr[0]['y'], 2), round(fr[0]['h'], 2)) if fr else None, 'returnsToday': [], 'understoodBy': collections.Counter(),
           'lookDown': 0, 'liftsLookingDown': 0, 'pickups': {'direct': 0, 'raw': 0, 'retained': 0, 'plan': 0, 'explore': 0, 'unknown': 0}, 'opportunities': {'moments': 0, 'episodes': 0, 'withPickup': 0}, 'emptyReaches': 0, 'releasesPlaced': 0, 'releasesFloor': 0,
           'releasesBy': {'explore': 0, 'own': 0, 'plan': 0, 'retained': 0, 'unknown': 0}, 'releasesLanding': {'in': 0, 'on': 0, 'given': 0, 'floor': 0}, 'switchRunMax': 0, 'lesson': {'explained': 0, 'warned': 0, 'relit': 0}, 'wordLesson': {'named': 0, 'answered': 0, 'praised': 0},   # (T) the parents' word on the light game   # (S1) who opened the hand, where it landed; the longest fast run of its own lamp toggles   # (life 10 A3) the primary measure's parts
           'presence': {'personKnown': 0, 'near': 0, 'sameRoom': 0, 'aloneWithPersonInRoom': 0, 'aloneWithPersonNear': 0}}   # (life 10 H h3) the family's presence per moment from the person's place, not from the flag
    in_opp = False; ep_pick = False; lamp_run = 0; lamp_last = None
    self_i = 0; prev = None; held_prev = None; lift_at = {}
    for i, f in enumerate(fr):
        drv = f.get('driver'); hand = f.get('hand') or {}; held = hand.get('held'); l9 = f.get('life9') or {}
        for e in (f.get('events') or []):
            s = str(e)
            if s.startswith('today:'): day['today'].append(s[7:]); day['familyHere'] = day['familyHere'] and 'family out' not in s
            elif s.startswith('light lesson:'): day['lesson']['explained' if 'explains' in s else 'warned' if 'sharper' in s else 'relit'] += 1   # (T)
            elif s.startswith('word lesson:'): day['wordLesson']['praised' if 'yes!' in s else 'named' if 'names the' in s else 'answered'] += 1   # (life 11 U)
            elif s.startswith('conflict '): day['conflicts'][s[9:]] += 1
            elif s.startswith('ladder'):
                m = re.search(r'ladder (\d+)', s)
                if m: day['ladderMax'] = max(day['ladderMax'], int(m.group(1))); day['ladderTries'] += 1
            elif s.startswith('need: '): day['needs'][s[6:]] += 1
            elif s.startswith('understood "'): day['understood'] += 1; day['wordsUnderstood'][s.split('"')[1]] += 1
            elif 'returnsToday' in s:
                m = re.search(r'back to the (\w+)', s)
                if m: day['returnsToday'].append(m.group(1))
            elif s.startswith('self touches the '): n = s[17:].split()[0]; T.get(n, {}).__setitem__('touches', T.get(n, {}).get('touches', 0) + 1) if n in T else None
        if f.get('alone'): day['alone'] += 1
        pp = f.get('person'); pr_ = day['presence']                                     # (h3) where the person is this moment; carried = in the person's arms
        if drv != 'self': pp = (f['x'], f['y'])
        if pp is not None:
            pr_['personKnown'] += 1; dp = math.hypot(f['x'] - pp[0], f['y'] - pp[1]); same = _room_of(world, pp[0], pp[1]) == _room_of(world, f['x'], f['y']) if world.get('rooms') else None
            if dp < PERSON_NEAR: pr_['near'] += 1
            if same: pr_['sameRoom'] += 1
            if f.get('alone') and same: pr_['aloneWithPersonInRoom'] += 1
            if f.get('alone') and dp < PERSON_NEAR: pr_['aloneWithPersonNear'] += 1
        opp = False                                                                      # (A3; R1) a verified opportunity: judged on the pose BEFORE this moment's action (the previous frame), the hand free then,
        just_let_go = any(c.get('by') == 'self' and c.get('kind') in ('put', 'drop', 'in', 'stack', 'on', 'give', 'release') for c in ((prev.get('life9') or {}).get('change') or [])) if prev else False   # (R1) the moment after the hand let go is no new chance
        if prev is not None and prev.get('driver') == 'self' and drv == 'self' and not held_prev and not just_let_go:   # a holdable thing within the hand's true reach and cone; the outcome plays no part
            for n_, p_ in (prev.get('things') or {}).items():
                if n_ not in movable or (len(p_) > 2 and p_[2]): continue
                dx_, dy_ = p_[0] - f['x'], p_[1] - f['y']; a_ = abs((math.atan2(dy_, dx_) - f['h'] + math.pi) % (2 * math.pi) - math.pi)   # (S1) the pose at the instant before contact: after this moment's move, before its hand (things9.hand judges there)
                if math.hypot(dx_, dy_) <= CONE_D and a_ <= CONE_A: opp = True; break
        if opp: day['opportunities']['moments'] += 1
        if opp and not in_opp: day['opportunities']['episodes'] += 1; ep_pick = False
        if in_opp and not opp: day['opportunities']['withPickup'] += int(ep_pick)
        in_opp = opp
        if drv == 'self' and not held and float(hand.get('reach') or 0) > 0.5 and not hand.get('contact'): day['emptyReaches'] += 1
        if drv == 'self' and float(hand.get('tilt') or 0) > 0.3: day['lookDown'] += 1                                          # (life 10 D6) moments it looked down
        if f.get('said'): day['said'] += 1
        if f.get('pressed'): day['presses'] += 1
        if drv == 'self':
            day['selfMoments'] += 1; self_i += 1
            if prev is not None: day['metresSelf'] += math.hypot(f['x'] - prev['x'], f['y'] - prev['y'])
        else: day['carried'] += 1
        fe = f.get('feelEv') or {}
        if fe.get('blocked', 0) > 0.5 or any('bump' in str(e) for e in (f.get('events') or [])): day['bumps'] += 1
        lamp = l9.get('lamp'); pr_rec = l9.get('press')                                                                              # (R1) the actor of a lamp change from the record, not from the command
        if drv == 'self' and (f.get('pressed') or (pr_rec and pr_rec.get('by') == 'self')): day['pressesSelf'] += 1
        if lamp:
            by_ = lamp.get('by') or 'world'; day['lightsBySelf' if by_ == 'self' else 'lightsByPerson' if by_ == 'person' else 'lightsByWorld'] += 1
            if by_ == 'self': lamp_run = lamp_run + 1 if lamp_last is not None and i - lamp_last <= 3 else 1; lamp_last = i; day['switchRunMax'] = max(day['switchRunMax'], lamp_run)   # (S1) the light game: how long it goes on
            if by_ == 'self' and not lamp.get('on') and any(str(e).startswith('need: dark') for j in range(i, min(len(fr), i + 3)) for e in (fr[j].get('events') or [])): day['needsSelfMade'] += 1   # it put the light out itself and a dark need followed
        elif prev is not None and f.get('pressed') and drv == 'self' and f.get('lights') != prev.get('lights') and 'lamp' not in l9: day['lightsBySelf'] += 1   # older frames without lamp records: the old guess
        # the things this moment
        sees = f.get('sees')
        if sees in T: T[sees]['seen'] += 1; T[sees]['lastSeen'] = i; T[sees]['firstSeen'] = T[sees]['firstSeen'] if T[sees]['firstSeen'] is not None else i
        for c in (l9.get('change') or []):
            n, k, by = c.get('thing'), c.get('kind'), c.get('by')
            if n not in T: continue
            t = T[n]; t['changesSelf' if by == 'self' else 'changesPerson' if by == 'person' else 'changesWorld'] += 1
            if k == 'lift':
                if by == 'self':
                    t['lifts'] += 1; lift_at[n] = i; t['firstContact'] = t['firstContact'] if t['firstContact'] is not None else i
                    src = pickup_source(f, prev); t['liftsBy'][src] += 1; day['pickups'][src] += 1   # (A3; R1) who initiated the pickup: read from the frame that decided it
                    day['liftsLookingDown'] += int(float(hand.get('tilt') or 0) > 0.3)                                                  # (D6) ... and whether it looked at its hand
                    if in_opp: ep_pick = True                                                                                            # (R1) credited to the episode that was open when it was decided
                    else: day['liftsOutsideCone'] += 1                                                                                   # (R1) no eligible episode: counted apart, never an episode of its own
                else: t['liftsPerson'] += 1
            elif k in ('drop', 'put', 'fall', 'release', 'in', 'on', 'stack', 'give') and by == 'self':
                t['releases'] += 1; day['releasesFloor' if k in ('drop', 'fall') else 'releasesPlaced'] += 1
                day['releasesBy'][release_source(prev)] += 1; day['releasesLanding']['floor' if k in ('drop', 'fall') else 'given' if k == 'give' else 'in' if k == 'in' else 'on'] += 1   # (S1)   # (A3) release accuracy: onto / into something, or given, against the floor
            if by == 'self' and k in ('lift', 'open', 'close', 'touch', 'nudge') and not in_near.get(n) and drv == 'self' and i - near_since[n] >= AWAY:   # (R1) a handled thing is a visited thing (the arm reaches past NEAR)
                seen_on_way = any(fr[j].get('sees') == n for j in range(max(0, i - SIGHT_BACK), i)); t['visits'] += 1; t['visitMoments'].append(i); t['visitsSight' if seen_on_way else 'visitsMemory'] += 1
                if self_i <= MORNING: day['morningAll'].append([n, i]); day['morning'] = day['morning'] or n; day['morningFirst'] = day['morningFirst'] if day['morningFirst'] is not None else i
                in_near[n] = True; near_since[n] = i
            elif k == 'push': (t.__setitem__('pushes', t['pushes'] + 1) if by == 'self' else t.__setitem__('pushesPerson', t['pushesPerson'] + 1))
            elif k == 'open': (t.__setitem__('opens', t['opens'] + 1) if by == 'self' else t.__setitem__('opensPerson', t['opensPerson'] + 1))
            elif k == 'close': (t.__setitem__('closes', t['closes'] + 1) if by == 'self' else t.__setitem__('closesPerson', t['closesPerson'] + 1))
        if held in T:
            T[held]['holdMoments'] += 1
            if drv != 'self': T[held]['carriedWith'] += 1
            if hand.get('contact') and T[held]['firstContact'] is None: T[held]['firstContact'] = i
        if held_prev in T and held != held_prev and lift_at.get(held_prev) == i - 1:           # the lift ended at once
            pass
        if held_prev in T and lift_at.get(held_prev) == i - 1:                                  # grip kept: the first wish after the lift keeps the grasp
            w = ((f.get('dec') or {}).get('plan') or {}).get('wish')
            if w and len(w) >= 6 and w[5]: T[held_prev]['gripKept'] += 1
        for n in names:
            p, known = _pos_of(f, fixed, n, last)
            if p is None: continue
            if known and T[n]['lastPos'] is not None and (abs(p[0] - T[n]['lastPos'][0]) > 0.1 or abs(p[1] - T[n]['lastPos'][1]) > 0.1): T[n]['moved'] += math.hypot(p[0] - T[n]['lastPos'][0], p[1] - T[n]['lastPos'][1])
            if known: last[n] = p; T[n]['lastPos'] = p
            d = math.hypot(f['x'] - p[0], f['y'] - p[1])
            if d < NEAR:
                if not in_near[n] and drv == 'self' and i - near_since[n] >= AWAY:
                    seen_on_way = any(fr[j].get('sees') == n for j in range(max(0, i - SIGHT_BACK), i))
                    T[n]['visits'] += 1; T[n]['visitMoments'].append(i); T[n]['visitsSight' if seen_on_way else 'visitsMemory'] += 1
                    if self_i <= MORNING: day['morningAll'].append([n, i]); day['morning'] = day['morning'] or n; day['morningFirst'] = day['morningFirst'] if day['morningFirst'] is not None else i
                in_near[n] = True; near_since[n] = i
            else: in_near[n] = False
        prev = f; held_prev = held
    if in_opp: day['opportunities']['withPickup'] += int(ep_pick)
    o_ = day['opportunities']; o_['share'] = round(o_['withPickup'] / o_['episodes'], 3) if o_['episodes'] else None   # (A3) THE PRIMARY MEASURE: opportunities that end in a pickup
    day['directShare'] = round((day['pickups']['direct'] + day['pickups']['raw']) / sum(day['pickups'].values()), 3) if sum(day['pickups'].values()) else None   # (S1) direct (old frames) + raw
    for n in names:
        t = T[n]; t['lastPos'] = [round(v, 2) for v in t['lastPos']] if t['lastPos'] else None; t['moved'] = round(t['moved'], 2); t['visitMoments'] = t['visitMoments'][:12]
    day['metresSelf'] = round(day['metresSelf'], 1); day['bumpsPerMetre'] = round(day['bumps'] / max(0.1, day['metresSelf']), 2)
    for k in ('wordsUnderstood', 'conflicts', 'needs', 'understoodBy'): day[k] = dict(day[k])
    day.pop('understoodBy', None)
    return {'day': doc.get('age_days'), 'things': {n: t for n, t in T.items() if any(t[k] for k in ('seen', 'lifts', 'liftsPerson', 'pushes', 'pushesPerson', 'opens', 'closes', 'visits', 'touches', 'changesPerson', 'changesWorld'))}, **day}


def ledger_life(days):
    """days: the ledgers of consecutive days (ledger_day). Joins them: per thing the days with self visits / lifts / opens, the gaps between
    self-initiated visits, returns across days (a self visit on a day after the thing was last seen on an earlier day), the grip curve by week,
    the morning series."""
    per = collections.defaultdict(lambda: {'visitDays': [], 'liftDays': [], 'openDays': [], 'pushDays': [], 'seenDays': [], 'memoryDays': [], 'memoryVisits': 0, 'sightVisits': 0, 'gaps': [], 'returnsAcrossDays': 0, 'firstDay': None})
    weeks = collections.defaultdict(lambda: [0, 0]); mornings = []; hands = {}
    for L in days:
        d = L['day']
        for n, t in L['things'].items():
            p = per[n]
            if t['seen'] or t['lifts'] or t['touches'] or t['opens']: p['firstDay'] = p['firstDay'] if p['firstDay'] is not None else d
            if t['seen']: p['seenDays'].append(d)
            if t['visits']:
                if p['visitDays']: p['gaps'].append(d - p['visitDays'][-1])
                if p['seenDays'] and (not p['visitDays'] or p['visitDays'][-1] < d) and p['seenDays'][-1] < d and t['visitsMemory']: p['returnsAcrossDays'] += 1
                p['visitDays'].append(d); p['memoryVisits'] += t['visitsMemory']
                if t['visitsMemory']: p['memoryDays'].append(d)
                p['sightVisits'] += t['visitsSight']                                                              # (R1) sight visits count on every visit day
            if t['lifts']: p['liftDays'].append(d)
            if t['opens']: p['openDays'].append(d)
            if t['pushes']: p['pushDays'].append(d)
            w = (d - 1) // 7; weeks[w][0] += t['lifts']; weeks[w][1] += t['gripKept']
        mornings.append({'day': d, 'thing': L['morning'], 'at': L['morningFirst'], 'all': [a[0] for a in L.get('morningAll', [])], 'family': L['familyHere'], 'today': L['today']})
        w = (d - 1) // 7                                                     # (T) also on a day without things (the loop above left w unset)
        hw = hands.setdefault(w, {'opportunities': 0, 'withPickup': 0, 'direct': 0, 'plan': 0, 'explore': 0, 'unknown': 0, 'outside': 0, 'emptyReaches': 0, 'placed': 0, 'floor': 0, 'lightsSelf': 0, 'lightsPerson': 0, 'lightsWorld': 0, 'pressesSelf': 0, 'raw': 0, 'retained': 0, 'relExplore': 0, 'relOwn': 0, 'relPlan': 0, 'relRetained': 0, 'landIn': 0, 'landOn': 0, 'landGiven': 0, 'switchRunMax': 0, 'explained': 0, 'warned': 0, 'relit': 0})   # (S1) raw / retained pickups, releases by opener and landing, the longest light game   # (R1) + unknown source, lifts outside any episode, light credit   # (A3) the hand's curve by week
        o = L.get('opportunities') or {}; p = L.get('pickups') or {}
        hw['opportunities'] += o.get('episodes', 0); hw['withPickup'] += o.get('withPickup', 0); hw['emptyReaches'] += L.get('emptyReaches', 0); hw['placed'] += L.get('releasesPlaced', 0); hw['floor'] += L.get('releasesFloor', 0)
        for k_ in ('direct', 'raw', 'retained', 'plan', 'explore', 'unknown'): hw[k_] += p.get(k_, 0)
        rb = L.get('releasesBy') or {}; rl = L.get('releasesLanding') or {}
        hw['relExplore'] += rb.get('explore', 0); hw['relOwn'] += rb.get('own', 0); hw['relPlan'] += rb.get('plan', 0); hw['relRetained'] += rb.get('retained', 0)
        hw['landIn'] += rl.get('in', 0); hw['landOn'] += rl.get('on', 0); hw['landGiven'] += rl.get('given', 0); hw['switchRunMax'] = max(hw['switchRunMax'], L.get('switchRunMax', 0)); ls = L.get('lesson') or {}; hw['explained'] += ls.get('explained', 0); hw['warned'] += ls.get('warned', 0); hw['relit'] += ls.get('relit', 0)
        hw['outside'] += L.get('liftsOutsideCone', 0); hw['lightsSelf'] += L.get('lightsBySelf', 0); hw['lightsPerson'] += L.get('lightsByPerson', 0); hw['lightsWorld'] += L.get('lightsByWorld', 0); hw['pressesSelf'] += L.get('pressesSelf', 0)
    grip = {f'week{w + 1}': {'lifts': a, 'kept': b, 'rate': round(b / a, 2) if a else None} for w, (a, b) in sorted(weeks.items())}
    for hw in hands.values(): hw['share'] = round(hw['withPickup'] / hw['opportunities'], 3) if hw['opportunities'] else None
    return {'things': dict(per), 'grip': grip, 'mornings': mornings, 'hand': {f'week{w + 1}': hw for w, hw in sorted(hands.items())}}


def lines(L):
    """the day's ledger in plain words (for the BUILDLOG / the viewer)"""
    out = [f"day {L['day']}: {L['moments']} moments, self-driven {L['selfMoments']}, {L['metresSelf']} m by itself, bumps {L['bumps']} ({L['bumpsPerMetre']}/m), " + ('family home' if L['familyHere'] else 'nobody home') + (f", alone {L['alone']}" if L['alone'] else '') + (', ' + '; '.join(L['today']) if L['today'] else '')]
    if L.get('morningAll'): out.append('  morning (first 40 self-driven moments): ' + ', '.join(f'{n} at {i}' for n, i in L['morningAll']))
    for n, t in sorted(L['things'].items(), key=lambda kv: -(kv[1]['lifts'] * 5 + kv[1]['opens'] * 5 + kv[1]['visits'] + kv[1]['pushes'])):
        bits = []
        if t['visits']: bits.append(f"visits {t['visits']} (sight {t['visitsSight']}, memory {t['visitsMemory']})")
        if t['lifts']: bits.append(f"lifts {t['lifts']}, held {t['holdMoments']} moments, grip kept {t['gripKept']}")
        if t['opens'] or t['closes']: bits.append(f"opens {t['opens']} closes {t['closes']}")
        if t['pushes']: bits.append(f"pushes {t['pushes']}")
        if t['liftsPerson'] or t['opensPerson'] or t['pushesPerson']: bits.append(f"person: lifts {t['liftsPerson']} opens {t['opensPerson']} pushes {t['pushesPerson']}")
        if bits: out.append(f"  {n}: " + ', '.join(bits))
    if L.get('opportunities'):
        o = L['opportunities']; p = L.get('pickups') or {}
        out.append(f"  hand: opportunities {o['episodes']} ({o['moments']} moments), with a pickup {o['withPickup']} (share {o.get('share')}); pickups direct {p.get('direct', 0)} / raw {p.get('raw', 0)} / retained {p.get('retained', 0)} / plan {p.get('plan', 0)} / explore {p.get('explore', 0)}; empty reaches {L.get('emptyReaches', 0)}; looked down {L.get('lookDown', 0)} moments, lifts looking down {L.get('liftsLookingDown', 0)}; releases placed {L.get('releasesPlaced', 0)} floor {L.get('releasesFloor', 0)}")
        rb = L.get('releasesBy') or {}; rl = L.get('releasesLanding') or {}
        if sum(rb.values()) or L.get('switchRunMax'): out.append(f"  let go: opened by a try-out {rb.get('explore', 0)}, by its own hand {rb.get('own', 0)}, by the planner {rb.get('plan', 0)}, by a kept intention {rb.get('retained', 0)}; landed in {rl.get('in', 0)}, on {rl.get('on', 0)}, given {rl.get('given', 0)}, floor {rl.get('floor', 0)}; longest run of its own lamp toggles {L.get('switchRunMax', 0)}")
        ls = L.get('lesson') or {}
        if sum(ls.values()): out.append(f"  light lesson: explained {ls.get('explained', 0)}, sharp no {ls.get('warned', 0)}, relit by the parent {ls.get('relit', 0)}")
    wl = L.get('wordLesson') or {}
    if sum(wl.values()): out.append(f"  word lesson: named in its hand {wl.get('named', 0)}, answered its sound {wl.get('answered', 0)}, praised the word {wl.get('praised', 0)}")
    if L.get('presence'):
        q = L['presence']; out.append(f"  family: person known {q['personKnown']} moments, within 2 m {q['near']}, same room {q['sameRoom']}" + (f"; of the {L['alone']} 'alone' moments the person was in the room for {q['aloneWithPersonInRoom']}, within 2 m for {q['aloneWithPersonNear']}" if L.get('alone') else ''))
    if L['conflicts']: out.append('  conflicts: ' + ', '.join(f'{k} x{v}' for k, v in L['conflicts'].items()))
    if L['ladderMax']: out.append(f"  ladder rung {L['ladderMax']} ({L['ladderTries']} tries)")
    if L['needs']: out.append('  needs: ' + ', '.join(f'{k} {v}' for k, v in L['needs'].items()) + (f"; self-made dark needs {L['needsSelfMade']}" if L['needsSelfMade'] else ''))
    out.append(f"  said {L['said']}, understood {L['understood']}" + (': ' + ', '.join(f'{k} x{v}' for k, v in L['wordsUnderstood'].items()) if L['wordsUnderstood'] else ''))
    return out


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        L = ledger_day(json.load(open(p))); print('\n'.join(lines(L)))
