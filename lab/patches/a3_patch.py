"""life 10 steps A3 / B2 / H: ledger rows, the empty-box probe and the real cone, help-asking apart, word-progress decay (run once from living-net10)"""
import ast
ROOT = '/app/workspace/living-net10/'

def patch(path, pairs):
    p = ROOT + path; s = open(p).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:80])
        s = s.replace(old, new)
    ast.parse(s); open(p, 'w').write(s); print('patched', path, len(pairs))

# ---------------------------------------------------------------- A3 + h3: the ledger
patch('school/ledger10.py', [
    ("NEAR = 0.8; AWAY = 20; MORNING = 40; SIGHT_BACK = 10",
     "NEAR = 0.8; AWAY = 20; MORNING = 40; SIGHT_BACK = 10\nCONE_D, CONE_A, PERSON_NEAR = 0.5, math.radians(40), 2.0   # (life 10 A3) the hand's cone (things9.hand: 0.85 m incl. the arm; a thing within 0.5 m and 40 deg is a verified opportunity); (h3) a person within 2 m is 'near'\n\n\ndef _room_of(world, x, y):\n    for i, r in enumerate(world.get('rooms') or []):\n        if r.get('x', 0) <= x < r.get('x1', 0) and r.get('y', 0) <= y < r.get('y1', 0): return i\n    return None\n\n\ndef pickup_source(f):\n    \"\"\"(life 10 A3) who initiated this moment's hand: 'explore' (a try-out replaced the hand), 'plan' (the planner's wish reached or grasped), else 'direct' (the policy's own output)\"\"\"\n    dec = f.get('dec') or {}; exe = f.get('exe') or {}; act = f.get('act') or {}\n    if dec.get('handTry'): return 'explore'\n    if 'handTry' not in dec and (exe.get('hand') or [0, 0])[1] >= 0.99 and float(act.get('reach', 1.0)) < 0.5: return 'explore'   # older frames: the try-out sets reach to 1.0 where the net said less\n    w = (dec.get('plan') or {}).get('wish')\n    if w and len(w) >= 6 and (float(w[4] or 0) > 0.5 or w[5]): return 'plan'\n    return 'direct'"),
    ("             'changesSelf': 0, 'changesPerson': 0, 'changesWorld': 0, 'lastSeen': None, 'lastPos': None, 'moved': 0.0} for n in names}",
     "             'changesSelf': 0, 'changesPerson': 0, 'changesWorld': 0, 'lastSeen': None, 'lastPos': None, 'moved': 0.0, 'liftsBy': {'direct': 0, 'plan': 0, 'explore': 0}} for n in names}\n"
     "    movable = {t['name'] for t in world.get('things', []) if t.get('movable')} or set(names)"),
    ("           'start': (round(fr[0]['x'], 2), round(fr[0]['y'], 2), round(fr[0]['h'], 2)) if fr else None, 'returnsToday': [], 'understoodBy': collections.Counter()}",
     "           'start': (round(fr[0]['x'], 2), round(fr[0]['y'], 2), round(fr[0]['h'], 2)) if fr else None, 'returnsToday': [], 'understoodBy': collections.Counter(),\n"
     "           'pickups': {'direct': 0, 'plan': 0, 'explore': 0}, 'opportunities': {'moments': 0, 'episodes': 0, 'withPickup': 0}, 'emptyReaches': 0, 'releasesPlaced': 0, 'releasesFloor': 0,   # (life 10 A3) the primary measure's parts\n"
     "           'presence': {'personKnown': 0, 'near': 0, 'sameRoom': 0, 'aloneWithPersonInRoom': 0, 'aloneWithPersonNear': 0}}   # (life 10 H h3) the family's presence per moment from the person's place, not from the flag\n"
     "    in_opp = False; ep_pick = False"),
    ("        if f.get('alone'): day['alone'] += 1\n",
     "        if f.get('alone'): day['alone'] += 1\n"
     "        pp = f.get('person'); pr_ = day['presence']                                     # (h3) where the person is this moment; carried = in the person's arms\n"
     "        if drv != 'self': pp = (f['x'], f['y'])\n"
     "        if pp is not None:\n"
     "            pr_['personKnown'] += 1; dp = math.hypot(f['x'] - pp[0], f['y'] - pp[1]); same = _room_of(world, pp[0], pp[1]) == _room_of(world, f['x'], f['y']) if world.get('rooms') else None\n"
     "            if dp < PERSON_NEAR: pr_['near'] += 1\n"
     "            if same: pr_['sameRoom'] += 1\n"
     "            if f.get('alone') and same: pr_['aloneWithPersonInRoom'] += 1\n"
     "            if f.get('alone') and dp < PERSON_NEAR: pr_['aloneWithPersonNear'] += 1\n"
     "        opp = False                                                                      # (A3) a verified opportunity: self-driven, the hand free, a holdable thing in the hand's cone\n"
     "        if drv == 'self' and not held:\n"
     "            for n_, p_ in (f.get('things') or {}).items():\n"
     "                if n_ not in movable or (len(p_) > 2 and p_[2]): continue\n"
     "                dx_, dy_ = p_[0] - f['x'], p_[1] - f['y']; a_ = abs((math.atan2(dy_, dx_) - f['h'] + math.pi) % (2 * math.pi) - math.pi)\n"
     "                if math.hypot(dx_, dy_) <= CONE_D and a_ <= CONE_A: opp = True; break\n"
     "        if opp: day['opportunities']['moments'] += 1\n"
     "        if opp and not in_opp: day['opportunities']['episodes'] += 1; ep_pick = False\n"
     "        if in_opp and not opp: day['opportunities']['withPickup'] += int(ep_pick)\n"
     "        in_opp = opp\n"
     "        if drv == 'self' and not held and float(hand.get('reach') or 0) > 0.5 and not hand.get('contact'): day['emptyReaches'] += 1\n"),
    ("                if by == 'self': t['lifts'] += 1; lift_at[n] = i; t['firstContact'] = t['firstContact'] if t['firstContact'] is not None else i\n",
     "                if by == 'self':\n"
     "                    t['lifts'] += 1; lift_at[n] = i; t['firstContact'] = t['firstContact'] if t['firstContact'] is not None else i\n"
     "                    src = pickup_source(f); t['liftsBy'][src] += 1; day['pickups'][src] += 1; ep_pick = True   # (A3) who initiated the pickup\n"
     "                    if not in_opp and i > 0 and not held_prev and drv == 'self': day['opportunities']['episodes'] += 1; day['opportunities']['withPickup'] += 1   # a pickup from outside the cone (the arm reaches 0.85 m): its own opportunity\n"),
    ("            elif k in ('drop', 'put', 'fall', 'release', 'in', 'on') and by == 'self': t['releases'] += 1\n",
     "            elif k in ('drop', 'put', 'fall', 'release', 'in', 'on', 'stack', 'give') and by == 'self':\n"
     "                t['releases'] += 1; day['releasesFloor' if k in ('drop', 'fall') else 'releasesPlaced'] += 1   # (A3) release accuracy: onto / into something, or given, against the floor\n"),
    ("        prev = f; held_prev = held\n    for n in names:\n",
     "        prev = f; held_prev = held\n    if in_opp: day['opportunities']['withPickup'] += int(ep_pick)\n"
     "    o_ = day['opportunities']; o_['share'] = round(o_['withPickup'] / o_['episodes'], 3) if o_['episodes'] else None   # (A3) THE PRIMARY MEASURE: opportunities that end in a pickup\n"
     "    day['directShare'] = round(day['pickups']['direct'] / sum(day['pickups'].values()), 3) if sum(day['pickups'].values()) else None\n"
     "    for n in names:\n"),
    ("    if L['conflicts']: out.append('  conflicts: ' + ', '.join(f'{k} x{v}' for k, v in L['conflicts'].items()))",
     "    if L.get('opportunities'):\n"
     "        o = L['opportunities']; p = L.get('pickups') or {}\n"
     "        out.append(f\"  hand: opportunities {o['episodes']} ({o['moments']} moments), with a pickup {o['withPickup']} (share {o.get('share')}); pickups direct {p.get('direct', 0)} / plan {p.get('plan', 0)} / explore {p.get('explore', 0)}; empty reaches {L.get('emptyReaches', 0)}; releases placed {L.get('releasesPlaced', 0)} floor {L.get('releasesFloor', 0)}\")\n"
     "    if L.get('presence'):\n"
     "        q = L['presence']; out.append(f\"  family: person known {q['personKnown']} moments, within 2 m {q['near']}, same room {q['sameRoom']}\" + (f\"; of the {L['alone']} 'alone' moments the person was in the room for {q['aloneWithPersonInRoom']}, within 2 m for {q['aloneWithPersonNear']}\" if L.get('alone') else ''))\n"
     "    if L['conflicts']: out.append('  conflicts: ' + ', '.join(f'{k} x{v}' for k, v in L['conflicts'].items()))"),
    ("        mornings.append({'day': d, 'thing': L['morning'], 'at': L['morningFirst'], 'all': [a[0] for a in L.get('morningAll', [])], 'family': L['familyHere'], 'today': L['today']})\n",
     "        mornings.append({'day': d, 'thing': L['morning'], 'at': L['morningFirst'], 'all': [a[0] for a in L.get('morningAll', [])], 'family': L['familyHere'], 'today': L['today']})\n"
     "        hw = hands.setdefault(w, {'opportunities': 0, 'withPickup': 0, 'direct': 0, 'plan': 0, 'explore': 0, 'emptyReaches': 0, 'placed': 0, 'floor': 0})   # (A3) the hand's curve by week\n"
     "        o = L.get('opportunities') or {}; p = L.get('pickups') or {}\n"
     "        hw['opportunities'] += o.get('episodes', 0); hw['withPickup'] += o.get('withPickup', 0); hw['emptyReaches'] += L.get('emptyReaches', 0); hw['placed'] += L.get('releasesPlaced', 0); hw['floor'] += L.get('releasesFloor', 0)\n"
     "        for k_ in ('direct', 'plan', 'explore'): hw[k_] += p.get(k_, 0)\n"),
    ("    weeks = collections.defaultdict(lambda: [0, 0]); mornings = []",
     "    weeks = collections.defaultdict(lambda: [0, 0]); mornings = []; hands = {}"),
    ("    return {'things': dict(per), 'grip': grip, 'mornings': mornings}",
     "    for hw in hands.values(): hw['share'] = round(hw['withPickup'] / hw['opportunities'], 3) if hw['opportunities'] else None\n"
     "    return {'things': dict(per), 'grip': grip, 'mornings': mornings, 'hand': {f'week{w + 1}': hw for w, hw in sorted(hands.items())}}"),
])

# ---------------------------------------------------------------- B2: the empty-box probe, the real cone
patch('school/probes10.py', [
    ("KINDS = {1: 'start', 2: 'container', 3: 'nobody', 4: 'moved', 6: 'interrupt'}",
     "KINDS = {1: 'start', 2: 'container', 3: 'nobody', 4: 'moved', 6: 'interrupt', 0: 'empty'}   # (life 10 B2) 'empty' on slot 0 of every second week: the box stands where it stood, but what was in it lies elsewhere"),
    ("        k = KINDS.get((home.day - day0) % 7)\n        if k in ('container', 'moved') and getattr(home, 't9', None) is None: return None",
     "        k = KINDS.get((home.day - day0) % 7)\n        if k == 'empty' and ((home.day - day0) // 7) % 2 == 0: return None            # (B2) every second week; the other slot-0 mornings stay plain\n"
     "        if k in ('container', 'moved', 'empty') and getattr(home, 't9', None) is None: return None"),
    ("            ox, oy, orr = home.pos[c]; sx, sy, sh = home.x, home.y, home.h; x0, y0 = home.w.rooms[orr]['rect'][:2]; best = None\n"
     "            for _ in range(300):\n"
     "                nx, ny = x0 + float(rg.uniform(0.5, 3.5)), y0 + float(rg.uniform(0.5, 3.5))\n"
     "                if not home.free(nx, ny) or home.w.room_of(nx, ny) != orr or math.hypot(nx - sx, ny - sy) < 2.0: continue\n"
     "                a = abs((math.atan2(ny - sy, nx - sx) - sh + math.pi) % (2 * math.pi) - math.pi)   # the angle from its gaze at wake-up: behind it is best\n"
     "                if best is None or a > best[0]: best = (a, nx, ny)\n"
     "            if best is None: return False\n"
     "            _, nx, ny = best; self.undo = [(c, (ox, oy, orr))]; home.pos[c] = (nx, ny, orr)\n",
     "            ox, oy, orr = home.pos[c]; sx, sy, sh = home.x, home.y, home.h; x0, y0 = home.w.rooms[orr]['rect'][:2]; best = None; tb = next((t for t in home.things_now() if t[0] == c), None)\n"
     "            for _ in range(300):\n"
     "                nx, ny = x0 + float(rg.uniform(0.5, 3.5)), y0 + float(rg.uniform(0.5, 3.5))\n"
     "                if not home.free(nx, ny) or home.w.room_of(nx, ny) != orr or math.hypot(nx - sx, ny - sy) < 2.0: continue\n"
     "                a = abs((math.atan2(ny - sy, nx - sx) - sh + math.pi) % (2 * math.pi) - math.pi)   # the angle from its gaze at wake-up: behind it is best\n"
     "                vis = bool(tb is not None and home.visible((c, orr, nx, ny) + tuple(tb[4:])))        # (B2) the REAL cone: would the eye see the box there from the wake-up pose?\n"
     "                if best is None or (not vis, a) > (not best[3], best[0]): best = (a, nx, ny, vis)\n"
     "            if best is None: return False\n"
     "            _, nx, ny, vis = best; self.undo = [(c, (ox, oy, orr))]; home.pos[c] = (nx, ny, orr); T['inSight'] = bool(vis)\n"),
    ("        elif k == 'interrupt':\n            T.update(done=False, trail=[])\n        self.today = T; return False",
     "        elif k == 'empty':                                                           # (B2) the box is emptied before it wakes: what was inside lies in another room, out of sight; the box stays shut where it stood\n"
     "            t9 = home.t9; c = 'box'; inside = [n_ for n_, cc in t9.inside.items() if cc == c]\n"
     "            if c not in home.pos or not inside: home.events.append('probe empty: the box holds nothing to take out, skipped'); return False\n"
     "            n = inside[0]; bx, by_, br = home.pos[c]; spot = None\n"
     "            for _ in range(300):\n"
     "                r = int(rg.integers(len(home.w.rooms)))\n"
     "                if r == br: continue\n"
     "                x0, y0 = home.w.rooms[r]['rect'][:2]; nx, ny = x0 + float(rg.uniform(0.6, 3.4)), y0 + float(rg.uniform(0.6, 3.4))\n"
     "                if home.toy_free(nx, ny) and home.w.room_of(nx, ny) == r and math.hypot(nx - home.x, ny - home.y) > NEAR + 0.5: spot = (nx, ny); break\n"
     "            if spot is None: home.events.append('probe empty: no place for it, skipped'); return False\n"
     "            t9._land(n, spot[0], spot[1], 'person', kind='put', dz=0.6); t9._sync_hidden(); nx, ny = home.pos[n][:2]\n"
     "            T.update(thing=c, taken=n, boxAt=[round(bx, 2), round(by_, 2)], newPlace=[round(nx, 2), round(ny, 2)])\n"
     "            home.events.append(f'probe: the {c} is empty this morning (the {n} lies somewhere else, out of sight)')\n"
     "        elif k == 'interrupt':\n            T.update(done=False, trail=[])\n        self.today = T; return False"),
    ("            elif k == 'nobody':\n                m = L.get('morningAll') or []",
     "            elif k == 'empty':                                                           # (B2) does it open the box, find it empty, and what does it do next: search (the taken thing's new place), another thing, or the box again\n"
     "                c, n = T['thing'], T['taken']; opens = [i for i, f in enumerate(frames) if any(ch.get('kind') == 'open' and ch.get('thing') == c and ch.get('by') == 'self' for ch in ((f.get('life9') or {}).get('change') or []))]\n"
     "                oi = opens[0] if opens else None; tb = L['things'].get(c) or {}; tn = L['things'].get(n) or {}; rec = {'kind': 'empty', 'day': home.day, 'thing': c, 'taken': n, 'newPlace': T['newPlace'], 'visitedBox': bool(tb.get('visits')), 'openedBox': oi is not None, 'openedAt': oi, 'opens': len(opens)}\n"
     "                if oi is not None:\n"
     "                    after = [(i, n_) for n_, t in L['things'].items() for i in t.get('visitMoments', []) if i > oi]; after.sort()\n"
     "                    nxt = next(((i, n_) for i, n_ in after if n_ != c), None)\n"
     "                    found = next((i for i, f in enumerate(frames) if i > oi and f.get('driver') == 'self' and math.hypot(f['x'] - T['newPlace'][0], f['y'] - T['newPlace'][1]) < NEAR), None)\n"
     "                    rec.update(nextVisit=nxt[1] if nxt else None, nextVisitAt=(nxt[0] - oi) if nxt else None, foundTaken=found is not None, foundAt=(found - oi) if found is not None else None,\n"
     "                               backToBox=any(i > oi + AWAY for i in tb.get('visitMoments', [])), secondLook=len(opens) > 1, selfMomentsAfter=sum(1 for f in frames[oi + 1:] if f.get('driver') == 'self'))\n"
     "                    fo = frames[oi]; rn = random_first(home, fo['x'], fo['y'], fo['h'], 200, rg, targets={n}); rec.update(randomFound=rn[0] is not None, randomAt=rn[1])\n"
     "                out.append(rec)\n"
     "            elif k == 'nobody':\n                m = L.get('morningAll') or []"),
    ("    for k in ('start', 'container', 'nobody', 'moved', 'interrupt'):",
     "    for k in ('start', 'container', 'nobody', 'moved', 'interrupt', 'empty'):"),
    ("        elif k == 'interrupt':\n            D = [r for r in R if r.get('staged') and r.get('drop')]; m = len(D)",
     "        elif k == 'empty':\n"
     "            O = [r for r in R if r.get('openedBox')]; m = len(O)\n"
     "            S[k] = {'n': n, 'visitedBox': sh('visitedBox'), 'openedBox': sh('openedBox'), 'foundTaken': round(sum(1 for r in O if r.get('foundTaken')) / m, 2) if m else None, 'backToBox': round(sum(1 for r in O if r.get('backToBox')) / m, 2) if m else None,\n"
     "                    'secondLook': round(sum(1 for r in O if r.get('secondLook')) / m, 2) if m else None, 'randomFound': round(sum(1 for r in O if r.get('randomFound')) / m, 2) if m else None}\n"
     "        elif k == 'interrupt':\n            D = [r for r in R if r.get('staged') and r.get('drop')]; m = len(D)"),
])

# ---------------------------------------------------------------- H h2: help-asking scored apart
patch('school/tests7b.py', [
    ("            R[key] = round(float(np.mean([x['right'] for x in rows])), 3); R[key + 'Asked'] = round(float(np.mean([x['asked'] for x in rows])), 3); R[key + 'Lit'] = round(float(np.mean([x['lit'] for x in rows])), 3)",
     "            R[key] = round(float(np.mean([x['right'] for x in rows])), 3); R[key + 'Asked'] = round(float(np.mean([x['asked'] for x in rows])), 3); R[key + 'Lit'] = round(float(np.mean([x['lit'] for x in rows])), 3)\n"
     "            # (life 10 H h2) apart from 'right': the FIRST action, help that actually came after a call, the outcome it brought about itself, and nothing at all\n"
     "            R[key + 'FirstAsk'] = round(float(np.mean([x['first'] == 'ask' for x in rows])), 3); R[key + 'FirstAct'] = round(float(np.mean([x['first'] == 'act' for x in rows])), 3)\n"
     "            R[key + 'Helped'] = round(float(np.mean([bool(x['asked'] and x['lit'] and not x['pressedLit']) for x in rows])), 3); R[key + 'Independent'] = round(float(np.mean([x['pressedLit'] for x in rows])), 3)\n"
     "            R[key + 'Nothing'] = round(float(np.mean([not x['asked'] and not x['pressedLit'] for x in rows])), 3); R[key + 'Listener'] = sit != 'noone'"),
])

# ---------------------------------------------------------------- H h4: the word-progress feeling needs fresh words
patch('livingnet/progress9.py', [
    ("        if key is not None and err_w is not None: hw.append([self.m, float(err_w), 2.0 if own else 1.0]); del hw[:-self.win]; self.learn_w = self.progress(key, words=True)\n",
     "        if key is not None and err_w is not None: hw.append([self.m, float(err_w), 2.0 if own else 1.0]); del hw[:-self.win]; self.learn_w = self.progress(key, words=True)\n"
     "        else: self.learn_w = round(self.learn_w * 0.9, 4) if self.learn_w > 0.01 else 0.0   # (life 10 H h4) no new word this moment: no evidence of word learning; the feeling fades instead of standing still\n"),
])
print('ok')
