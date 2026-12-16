"""(round S, audit 16 Dec) ledger10: pickup classes raw / retained beside plan / explore; releases by who opened the hand and where the thing
landed; the longest fast run of the self's lamp toggles; opportunities judged on the pose at the instant before contact (after the move,
before the hand). usage: python3 s1_ledger_patch.py <code dir>"""
import sys, ast
root = sys.argv[1]
p = root + '/school/ledger10.py'; s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, ('NOT ONCE', s.count(old), old[:90])
    s = s.replace(old, new)

# 1. pickup classes for frames that carry the try-out flag: explore, retained (an intention won), raw (the net's own hand went out unchanged), plan
rep("""    if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]): return 'plan'
    return 'direct'


def _pos_of""",
"""    if (dec.get('intent') or {}).get('won'): return 'retained'                                                 # (S1) a retained intention (D2) won the command
    raw = dec.get('handRaw')
    if raw and len(raw) >= 3 and len(hx) >= 3 and abs(float(hx[0]) - float(raw[0] or 0)) < 0.02 and abs(float(hx[1]) - float(raw[1] or 0)) < 0.02 and bool(hx[2]) == bool(raw[2]):
        return 'raw'                                                                                               # (S1) the net's own hand went out unchanged: the planner weighed it and let it be
    if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]): return 'plan'
    return 'direct'


def release_source(prev):
    \"\"\"(S1) who opened the hand that let go in a frame: read from the previous frame's decision. 'explore' (a try-out opened it), 'retained'
    (a retained intention won), 'own' (the net's own hand asked to open), else 'plan' (the planner opened it); 'unknown' without a deciding frame\"\"\"
    if prev is None or prev.get('driver') != 'self' or not prev.get('dec'): return 'unknown'
    dec = prev['dec']
    if dec.get('handTry'): return 'explore'
    if (dec.get('intent') or {}).get('won'): return 'retained'
    raw = dec.get('handRaw')
    if raw and len(raw) >= 3 and not raw[2]: return 'own'
    return 'plan'


def _pos_of""")

# 2. the day's counters
rep("""'liftsBy': {'direct': 0, 'plan': 0, 'explore': 0, 'unknown': 0}} for n in names}""",
    """'liftsBy': {'direct': 0, 'raw': 0, 'retained': 0, 'plan': 0, 'explore': 0, 'unknown': 0}} for n in names}""")
rep("""'pickups': {'direct': 0, 'plan': 0, 'explore': 0, 'unknown': 0}, 'opportunities': {'moments': 0, 'episodes': 0, 'withPickup': 0}, 'emptyReaches': 0, 'releasesPlaced': 0, 'releasesFloor': 0,""",
    """'pickups': {'direct': 0, 'raw': 0, 'retained': 0, 'plan': 0, 'explore': 0, 'unknown': 0}, 'opportunities': {'moments': 0, 'episodes': 0, 'withPickup': 0}, 'emptyReaches': 0, 'releasesPlaced': 0, 'releasesFloor': 0,
           'releasesBy': {'explore': 0, 'own': 0, 'plan': 0, 'retained': 0, 'unknown': 0}, 'releasesLanding': {'in': 0, 'on': 0, 'given': 0, 'floor': 0}, 'switchRunMax': 0,   # (S1) who opened the hand, where it landed; the longest fast run of its own lamp toggles""")
rep("""    in_opp = False; ep_pick = False
""", """    in_opp = False; ep_pick = False; lamp_run = 0; lamp_last = None
""")

# 3. opportunities judged where the hand is at the instant before contact: this frame's pose (after the move), the things where they were
rep("""                dx_, dy_ = p_[0] - prev['x'], p_[1] - prev['y']; a_ = abs((math.atan2(dy_, dx_) - prev['h'] + math.pi) % (2 * math.pi) - math.pi)""",
    """                dx_, dy_ = p_[0] - f['x'], p_[1] - f['y']; a_ = abs((math.atan2(dy_, dx_) - f['h'] + math.pi) % (2 * math.pi) - math.pi)   # (S1) the pose at the instant before contact: after this moment's move, before its hand (things9.hand judges there)""")

# 4. the longest fast run of its own lamp toggles (gaps of at most 3 moments)
rep("""            by_ = lamp.get('by') or 'world'; day['lightsBySelf' if by_ == 'self' else 'lightsByPerson' if by_ == 'person' else 'lightsByWorld'] += 1
""",
"""            by_ = lamp.get('by') or 'world'; day['lightsBySelf' if by_ == 'self' else 'lightsByPerson' if by_ == 'person' else 'lightsByWorld'] += 1
            if by_ == 'self': lamp_run = lamp_run + 1 if lamp_last is not None and i - lamp_last <= 3 else 1; lamp_last = i; day['switchRunMax'] = max(day['switchRunMax'], lamp_run)   # (S1) the light game: how long it goes on
""")

# 5. releases: who opened the hand, where the thing landed
rep("""                t['releases'] += 1; day['releasesFloor' if k in ('drop', 'fall') else 'releasesPlaced'] += 1""",
    """                t['releases'] += 1; day['releasesFloor' if k in ('drop', 'fall') else 'releasesPlaced'] += 1
                day['releasesBy'][release_source(prev)] += 1; day['releasesLanding']['floor' if k in ('drop', 'fall') else 'given' if k == 'give' else 'in' if k == 'in' else 'on'] += 1   # (S1)""")

# 6. the direct share counts the net's own hand (direct in old frames, raw in new ones)
rep("""    day['directShare'] = round(day['pickups']['direct'] / sum(day['pickups'].values()), 3) if sum(day['pickups'].values()) else None""",
    """    day['directShare'] = round((day['pickups']['direct'] + day['pickups']['raw']) / sum(day['pickups'].values()), 3) if sum(day['pickups'].values()) else None   # (S1) direct (old frames) + raw""")

# 7. the weeks
rep("""'lightsSelf': 0, 'lightsPerson': 0, 'lightsWorld': 0, 'pressesSelf': 0})   # (R1)""",
    """'lightsSelf': 0, 'lightsPerson': 0, 'lightsWorld': 0, 'pressesSelf': 0, 'raw': 0, 'retained': 0, 'relExplore': 0, 'relOwn': 0, 'relPlan': 0, 'relRetained': 0, 'landIn': 0, 'landOn': 0, 'landGiven': 0, 'switchRunMax': 0})   # (S1) raw / retained pickups, releases by opener and landing, the longest light game   # (R1)""")
rep("""        for k_ in ('direct', 'plan', 'explore', 'unknown'): hw[k_] += p.get(k_, 0)
""",
"""        for k_ in ('direct', 'raw', 'retained', 'plan', 'explore', 'unknown'): hw[k_] += p.get(k_, 0)
        rb = L.get('releasesBy') or {}; rl = L.get('releasesLanding') or {}
        hw['relExplore'] += rb.get('explore', 0); hw['relOwn'] += rb.get('own', 0); hw['relPlan'] += rb.get('plan', 0); hw['relRetained'] += rb.get('retained', 0)
        hw['landIn'] += rl.get('in', 0); hw['landOn'] += rl.get('on', 0); hw['landGiven'] += rl.get('given', 0); hw['switchRunMax'] = max(hw['switchRunMax'], L.get('switchRunMax', 0))
""")

# 8. the words
rep("""pickups direct {p.get('direct', 0)} / plan {p.get('plan', 0)} / explore {p.get('explore', 0)}; empty reaches""",
    """pickups direct {p.get('direct', 0)} / raw {p.get('raw', 0)} / retained {p.get('retained', 0)} / plan {p.get('plan', 0)} / explore {p.get('explore', 0)}; empty reaches""")
rep("""releases placed {L.get('releasesPlaced', 0)} floor {L.get('releasesFloor', 0)}")""",
    """releases placed {L.get('releasesPlaced', 0)} floor {L.get('releasesFloor', 0)}")
        rb = L.get('releasesBy') or {}; rl = L.get('releasesLanding') or {}
        if sum(rb.values()) or L.get('switchRunMax'): out.append(f"  let go: opened by a try-out {rb.get('explore', 0)}, by its own hand {rb.get('own', 0)}, by the planner {rb.get('plan', 0)}, by a kept intention {rb.get('retained', 0)}; landed in {rl.get('in', 0)}, on {rl.get('on', 0)}, given {rl.get('given', 0)}, floor {rl.get('floor', 0)}; longest run of its own lamp toggles {L.get('switchRunMax', 0)}")""")

ast.parse(s); open(p, 'w').write(s)

# the test
p = root + '/tests/test_ledger10.py'; s = open(p).read()
rep("""    assert L['pickups'] == {'direct': 1, 'plan': 1, 'explore': 1, 'unknown': 0}, L['pickups']
    assert L['things']['cup']['liftsBy'] == {'direct': 1, 'plan': 0, 'explore': 1, 'unknown': 0} and L['things']['ball']['liftsBy']['plan'] == 1
    o = L['opportunities']; assert o['episodes'] == 3 and o['withPickup'] == 2 and o['moments'] == 3 + 2 + 2 and o['share'] == 0.667, o   # (R1) judged on the pose before each action; the far lift """,
"""    assert L['pickups'] == {'direct': 1, 'raw': 0, 'retained': 0, 'plan': 1, 'explore': 1, 'unknown': 0}, L['pickups']
    assert L['things']['cup']['liftsBy'] == {'direct': 1, 'raw': 0, 'retained': 0, 'plan': 0, 'explore': 1, 'unknown': 0} and L['things']['ball']['liftsBy']['plan'] == 1
    o = L['opportunities']; assert o['episodes'] == 4 and o['withPickup'] == 3 and o['moments'] == 3 + 3 + 2 + 1 and o['share'] == 0.75, o   # (S1) judged at the instant before contact: the last lift's body had come within reach, so it is a chance (one moment) with a pickup   # (R1) judged on the pose before each action; the far lift """)
rep("""    assert L['liftsOutsideCone'] == 1, L['liftsOutsideCone']""", """    assert L['liftsOutsideCone'] == 0, L['liftsOutsideCone']
    assert L['releasesBy'] == {'explore': 1, 'own': 0, 'plan': 0, 'retained': 0, 'unknown': 1} and L['releasesLanding'] == {'in': 0, 'on': 1, 'given': 0, 'floor': 1}, (L['releasesBy'], L['releasesLanding'])   # (S1) the ball's drop follows the lift frame whose next decision was a try-out; the cup's put has no deciding frame""")
rep("""    LL = ledger_life([L]); assert LL['hand']['week1']['direct'] == 1 and LL['hand']['week1']['share'] == 0.667, LL['hand']""",
"""    LL = ledger_life([L]); assert LL['hand']['week1']['direct'] == 1 and LL['hand']['week1']['share'] == 0.75 and LL['hand']['week1']['landOn'] == 1, LL['hand']
    # (S1) the new classes on life-10 style frames: the try-out, a kept intention, the net's own hand unchanged, the planner's hand
    dec_ = lambda **k: {'driver': 'self', 'exe': {'hand': [1.0, 0.9, True]}, 'dec': dict({'handTry': False, 'plan': {'wish': [0, 0, False, 1.0, 0.9, True]}}, **k)}
    assert pickup_source({}, prev=dec_(handTry=True)) == 'explore'
    assert pickup_source({}, prev=dec_(intent={'won': True}, handRaw=[0.2, 0.1, False])) == 'retained'
    assert pickup_source({}, prev=dec_(handRaw=[1.0, 0.9, True])) == 'raw'
    assert pickup_source({}, prev=dec_(handRaw=[0.2, 0.1, False])) == 'plan', pickup_source({}, prev=dec_(handRaw=[0.2, 0.1, False]))
    from school.ledger10 import release_source
    assert release_source(dec_(handTry=True)) == 'explore' and release_source(dec_(handRaw=[0.5, 0.0, False])) == 'own' and release_source(dec_(handRaw=[0.5, 0.0, True])) == 'plan' and release_source(dec_(intent={'won': True}, handRaw=[0.5, 0.0, True])) == 'retained' and release_source(None) == 'unknown'
    # (S1) the light game: 5 toggles by itself 2 moments apart, then one far later
    fl = [F(*far) for _ in range(30)]
    for j in (2, 4, 6, 8, 10, 25): fl[j]['life9'] = {'lamp': {'room': 0, 'on': bool(j % 4), 'by': 'self'}}
    Lf = ledger_day({'episodes': [{'frames': fl}], 'world': world}); assert Lf['switchRunMax'] == 5 and Lf['lightsBySelf'] == 6, (Lf['switchRunMax'], Lf['lightsBySelf'])""")
ast.parse(s); open(p, 'w').write(s)
print('S1 applied to', root)
