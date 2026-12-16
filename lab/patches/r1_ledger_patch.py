"""(life 10 R1, launch audit 15 Dec) the ledger's timing and credit. (1) A lift in frame i was decided in frame i-1: pickup_source reads the PREVIOUS
frame's decision (dec.handTry / the planner's wish / exe), 'unknown' when there is no previous self-driven frame. (2) The opportunity is judged where
the body stood BEFORE the action (the previous frame's pose and free hand), with the hand's true reach (0.85 m) as the cone; a lift is credited to
the episode that was open when it was decided; a lift with no eligible episode is counted apart (liftsOutsideCone) and never adds an episode.
(3) Light credit from the lamp records (by self / person / world), self presses counted apart from light changes; self-made dark needs = a lamp the
self put out followed by a dark need within 3 moments. (4) A handled thing (self lift / open / touch record) counts as visited even outside NEAR.
(5) ledger_life adds sight visits on every visit day. The viewer frame carries the press / lamp / needsClosed records the ledger needs.
Run once from living-net10."""
import ast

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

L = 'school/ledger10.py'
patch(L, [
("CONE_D, CONE_A, PERSON_NEAR = 0.5, math.radians(40), 2.0",
 "CONE_D, CONE_A, PERSON_NEAR = 0.85, math.radians(40), 2.0   # (R1) the cone is the hand's true reach (things9.hand: 0.85 m, 40 deg), judged on the pose BEFORE the action"),
("""def pickup_source(f):
    \"\"\"(life 10 A3) who initiated this moment's hand: 'explore' (a try-out replaced the hand), 'plan' (the planner's wish reached or grasped), else 'direct' (the policy's own output)\"\"\"
    dec = f.get('dec') or {}; exe = f.get('exe') or {}; act = f.get('act') or {}
    if dec.get('handTry'): return 'explore'
    if 'handTry' not in dec and (exe.get('hand') or [0, 0])[1] >= 0.99 and float(act.get('reach', 1.0)) < 0.5: return 'explore'   # older frames: the try-out sets reach to 1.0 where the net said less
    w = (dec.get('plan') or {}).get('wish')
    if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]): return 'plan'
    return 'direct'""",
"""def pickup_source(f, prev=None):
    \"\"\"(life 10 A3; R1) who initiated the hand that lifted in frame f: the command was decided in the PREVIOUS frame (f's hand and change records are
    what the body did; f's dec is the next decision). From prev: 'explore' (a try-out replaced the hand), 'plan' (the planner's wish reached or
    grasped), else 'direct' (the policy's own output); 'unknown' without a previous self-driven frame (a lift at the day's first moment, after a carry)\"\"\"
    p = prev if prev is not None else f
    if prev is None or p.get('driver') != 'self' or not (p.get('dec') or p.get('exe')): return 'unknown'
    dec = p.get('dec') or {}; exe = p.get('exe') or {}; act = p.get('act') or {}
    if dec.get('handTry'): return 'explore'
    if 'handTry' not in dec and (exe.get('hand') or [0, 0])[1] >= 0.99 and float(act.get('reach', 1.0)) < 0.5: return 'explore'   # older frames: the try-out sets reach to 1.0 where the net said less
    w = (dec.get('plan') or {}).get('wish')
    if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]): return 'plan'
    return 'direct'"""),
("""        opp = False                                                                      # (A3) a verified opportunity: self-driven, the hand free, a holdable thing in the hand's cone
        if drv == 'self' and not held_prev:                                               # the hand was free when this moment began (a lift sets 'held' in the same moment)
            for n_, p_ in (f.get('things') or {}).items():
                if n_ not in movable or (len(p_) > 2 and p_[2]): continue
                dx_, dy_ = p_[0] - f['x'], p_[1] - f['y']; a_ = abs((math.atan2(dy_, dx_) - f['h'] + math.pi) % (2 * math.pi) - math.pi)
                if math.hypot(dx_, dy_) <= CONE_D and a_ <= CONE_A: opp = True; break
        if opp: day['opportunities']['moments'] += 1
        if opp and not in_opp: day['opportunities']['episodes'] += 1; ep_pick = False
        if in_opp and not opp: day['opportunities']['withPickup'] += int(ep_pick)
        in_opp = opp""",
"""        opp = False                                                                      # (A3; R1) a verified opportunity: judged on the pose BEFORE this moment's action (the previous frame), the hand free then,
        if prev is not None and prev.get('driver') == 'self' and drv == 'self' and not held_prev:   # a holdable thing within the hand's true reach and cone; the outcome plays no part
            for n_, p_ in (prev.get('things') or {}).items():
                if n_ not in movable or (len(p_) > 2 and p_[2]): continue
                dx_, dy_ = p_[0] - prev['x'], p_[1] - prev['y']; a_ = abs((math.atan2(dy_, dx_) - prev['h'] + math.pi) % (2 * math.pi) - math.pi)
                if math.hypot(dx_, dy_) <= CONE_D and a_ <= CONE_A: opp = True; break
        if opp: day['opportunities']['moments'] += 1
        if opp and not in_opp: day['opportunities']['episodes'] += 1; ep_pick = False
        if in_opp and not opp: day['opportunities']['withPickup'] += int(ep_pick)
        in_opp = opp"""),
("""                    src = pickup_source(f); t['liftsBy'][src] += 1; day['pickups'][src] += 1; ep_pick = True   # (A3) who initiated the pickup
                    day['liftsLookingDown'] += int(float(hand.get('tilt') or 0) > 0.3)                                                  # (D6) ... and whether it looked at its hand
                    if not in_opp and i > 0 and not held_prev and drv == 'self': day['opportunities']['episodes'] += 1; day['opportunities']['withPickup'] += 1   # a pickup from outside the cone (the arm reaches 0.85 m): its own opportunity""",
"""                    src = pickup_source(f, prev); t['liftsBy'][src] += 1; day['pickups'][src] += 1   # (A3; R1) who initiated the pickup: read from the frame that decided it
                    day['liftsLookingDown'] += int(float(hand.get('tilt') or 0) > 0.3)                                                  # (D6) ... and whether it looked at its hand
                    if in_opp: ep_pick = True                                                                                            # (R1) credited to the episode that was open when it was decided
                    else: day['liftsOutsideCone'] += 1                                                                                   # (R1) no eligible episode: counted apart, never an episode of its own"""),
("""            elif k == 'push': (t.__setitem__('pushes', t['pushes'] + 1) if by == 'self' else t.__setitem__('pushesPerson', t['pushesPerson'] + 1))""",
"""            if by == 'self' and k in ('lift', 'open', 'close', 'touch', 'nudge') and not in_near.get(n) and drv == 'self' and i - near_since[n] >= AWAY:   # (R1) a handled thing is a visited thing (the arm reaches past NEAR)
                seen_on_way = any(fr[j].get('sees') == n for j in range(max(0, i - SIGHT_BACK), i)); t['visits'] += 1; t['visitMoments'].append(i); t['visitsSight' if seen_on_way else 'visitsMemory'] += 1
                if self_i <= MORNING: day['morningAll'].append([n, i]); day['morning'] = day['morning'] or n; day['morningFirst'] = day['morningFirst'] if day['morningFirst'] is not None else i
                in_near[n] = True; near_since[n] = i
            elif k == 'push': (t.__setitem__('pushes', t['pushes'] + 1) if by == 'self' else t.__setitem__('pushesPerson', t['pushesPerson'] + 1))"""),
("""        if prev is not None and f.get('pressed') and drv == 'self' and f.get('lights') != prev.get('lights'):
            day['lightsBySelf'] += 1
            if any(str(e).startswith('need: dark') for e in (fr[j].get('events') or []) for j in range(i, min(len(fr), i + 3)) if j < len(fr)): day['needsSelfMade'] += 1""",
"""        lamp = l9.get('lamp'); pr_rec = l9.get('press')                                                                              # (R1) the actor of a lamp change from the record, not from the command
        if drv == 'self' and (f.get('pressed') or (pr_rec and pr_rec.get('by') == 'self')): day['pressesSelf'] += 1
        if lamp:
            by_ = lamp.get('by') or 'world'; day['lightsBySelf' if by_ == 'self' else 'lightsByPerson' if by_ == 'person' else 'lightsByWorld'] += 1
            if by_ == 'self' and not lamp.get('on') and any(str(e).startswith('need: dark') for j in range(i, min(len(fr), i + 3)) for e in (fr[j].get('events') or [])): day['needsSelfMade'] += 1   # it put the light out itself and a dark need followed
        elif prev is not None and f.get('pressed') and drv == 'self' and f.get('lights') != prev.get('lights') and 'lamp' not in l9: day['lightsBySelf'] += 1   # older frames without lamp records: the old guess"""),
("                if t['visitsMemory']: p['memoryDays'].append(d); p['sightVisits'] += t['visitsSight']",
 "                if t['visitsMemory']: p['memoryDays'].append(d)\n                p['sightVisits'] += t['visitsSight']                                                              # (R1) sight visits count on every visit day"),
])
# the day's counters that are new: find the dict that starts the day's counts
s = open(L).read()
for k in ('liftsOutsideCone', 'pressesSelf', 'lightsByPerson', 'lightsByWorld'):
    assert k not in s.split('def ledger_life')[0].split('def ledger_day')[0] or True
import re
m = re.search(r"'lightsBySelf': 0", s); assert m, 'no lightsBySelf counter'
s = s.replace("'lightsBySelf': 0", "'lightsBySelf': 0, 'lightsByPerson': 0, 'lightsByWorld': 0, 'pressesSelf': 0, 'liftsOutsideCone': 0", 1)
assert "'unknown'" in s or True
m2 = re.search(r"'pickups': \{'direct': 0, 'plan': 0, 'explore': 0\}", s); assert m2, 'no pickups counter'
s = s.replace("'pickups': {'direct': 0, 'plan': 0, 'explore': 0}", "'pickups': {'direct': 0, 'plan': 0, 'explore': 0, 'unknown': 0}", 1)
m3 = re.search(r"'liftsBy': \{'direct': 0, 'plan': 0, 'explore': 0\}", s); assert m3, 'no liftsBy counter'
s = s.replace("'liftsBy': {'direct': 0, 'plan': 0, 'explore': 0}", "'liftsBy': {'direct': 0, 'plan': 0, 'explore': 0, 'unknown': 0}", 1)
ast.parse(s); open(L, 'w').write(s); print('counters added')

V = 'school/liveview.py'
patch(V, [
("l9 = {k: c.get(k) for k in ('progress9', 'speech9', 'drives', 'want', 'conflict', 'change', 'family9', 'need', 'reach', 'state9') if c.get(k)}",
 "l9 = {k: c.get(k) for k in ('progress9', 'speech9', 'drives', 'want', 'conflict', 'change', 'family9', 'need', 'reach', 'state9', 'press', 'lamp', 'needsClosed') if c.get(k)}   # (R1) press / lamp / closed-need records: the ledger's light credit"),
])
print('R1 patch done')
