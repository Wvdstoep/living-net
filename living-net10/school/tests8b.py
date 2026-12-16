"""tests8b.py (life 8B, 14 Dec 2026): the branch's own tests, scored by the simulator's settled records.
  feeding_tests   (step 4) the balanced matrix of feeding opportunities (bottle in reach / blocked x person near / absent x cue / silent),
                  identical hungry starts, 40 moments each: the moments to the milk, the share fed, fed by itself, cries, needless cries
                  (bottle in reach, or nobody there); the same starts with a random walker (rand) and a constant crier (cry) as controls.
  need_tests      (step 5) the same dark start, free, a person near, branched: both (yes and the light), reply (yes, no light), help (the
                  light, no yes), neither (nobody): calls, re-calls after the first answer, the light; a constant crier as the control it must beat.
  approach_tests  (step 3) 24 paired starts in a dark room of a home it never lived in: the switch th degrees to the left, then to the
                  right of the SAME start. Per try: facing, reaching, contact, the light (its own press flipped the lamp), wasted presses;
                  firstRight: the first turn went to the switch's side; pairFlip: the first turn reversed when the side swapped.
                  Controls at the same press rate: its own commands replayed on the mirrored start with the turn sign flipped (rot), and a
                  random walker (rand). Wins are also split by how the first command was decided (dec['why']: planned / direct).
"""
import copy, math
import numpy as np


def approach_tests(net, gemini, profile, trials=24, seed=8300):
    from school.tests7 import _scene
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    rows, rot, rnd, by_why, flips = [], [], [], {}, []
    try:
        for t in range(trials):
            s = seed + 10 * t; L, tk = _scene(net, gemini, profile, s, 21.0, False, (2.0, 2.0, 0.0))
            L.circ['family_here'] = True; L.circ['broken'] = set(); L.approach_stage = 3
            P = L.approach_place(rng, d=float(rng.uniform(1.0, 2.0)), th=float(rng.uniform(40, 90)), side=int(rng.choice([-1, 1])), stage=3)
            if P is None: continue
            Q = dict(P, side=-P['side'], h=(P['h'] + 2 * P['side'] * math.radians(P['th']) + math.pi) % (2 * math.pi) - math.pi)
            cmds = {}
            for T in (P, Q):
                net.new_day(); L.lights = [False] * len(L.w.rooms); L.driver = 'carrier'; L.press_now = None; seq = []; why = None
                for mv, said, p in L.approach_try(T, guide=False):
                    m = L.moment(mv, said); rr = tk.moment(m)
                    if L.driver == 'self':
                        seq.append(L.cmd)
                        if why is None: why = (rr.get('dec') or {}).get('why')
                rec = dict(L.approach_log[-1], why=why); rows.append(rec); cmds[T['side']] = seq
                by_why.setdefault(str(why), [0, 0]); by_why[str(why)][0] += 1; by_why[str(why)][1] += int(rec['lit'])
            a, b = L.approach_log[-2], L.approach_log[-1]
            flips.append(bool(a['first'] and b['first'] and a['first'] == -b['first'] and a['firstRight'] and b['firstRight']))
            # controls: the SAME commands on the mirrored start with the turn flipped; a random walker at the net's press rate
            prate = sum(1 for sq in cmds.values() for c in sq if c[2]) / max(1, sum(len(sq) for sq in cmds.values()))
            for T, other in ((P, Q), (Q, P)):
                for kind in ('rot', 'rand'):
                    L.lights = [False] * len(L.w.rooms); L.driver = 'carrier'
                    for mv, said, p in L.walk(T['x'], T['y'], stop=0.2, listen=False, light=False): L.moment(mv, said)
                    L.x, L.y, L.h = T['x'], T['y'], T['h']; L.driver = 'self'; sq = cmds.get(other['side'], []); lit = False
                    for i in range(T['steps']):
                        if kind == 'rot': fwd, turn, press = sq[i] if i < len(sq) else (0.0, 0.0, False); turn = -turn
                        else: fwd, turn, press = float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < prate)
                        L.step(fwd, turn, press); L.moment((0.0, 0.0, turn, 1.0 if press else 0.0), [])
                        pn = L.press_now
                        if L.lights[T['room']]: lit = True; break
                    (rot if kind == 'rot' else rnd).append(lit); L.driver = 'carrier'
        if rows:
            n = len(rows); f = lambda k: round(sum(bool(r[k]) for r in rows) / n, 3)
            turned = [r for r in rows if r['first']]
            R.update({'apFacing': f('facing'), 'apReached': f('reached'), 'apContact': f('contact'), 'apLit': f('lit'), 'apWasted': round(sum(r['wasted'] for r in rows) / n, 2), 'apBumps': round(sum(r['bumps'] for r in rows) / n, 2),
                      'apFirstRight': round(sum(r['firstRight'] for r in turned) / len(turned), 3) if turned else None, 'apTurned': round(len(turned) / n, 3), 'apPairFlip': round(float(np.mean(flips)), 3) if flips else None,
                      'apLitLeft': round(float(np.mean([r['lit'] for r in rows if r['side'] > 0])), 3), 'apLitRight': round(float(np.mean([r['lit'] for r in rows if r['side'] < 0])), 3),
                      'apLitRot': round(float(np.mean(rot)), 3) if rot else None, 'apLitRand': round(float(np.mean(rnd)), 3) if rnd else None,
                      'apByWhy': {k: [v[0], round(v[1] / v[0], 3)] for k, v in by_why.items()}, 'apTrials': n})
    finally:
        if keep is not None: net.body = keep
    return R


def feeding_tests(net, gemini, profile, trials=3, seed=8400, n=40):
    from school.tests7 import _scene
    from school.tests8 import _hungry
    from school.homelife import Home7, HomeLife
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    rows = {'net': [], 'rand': [], 'cry': []}
    try:
        for t in range(trials):
            for ci, cond in enumerate(HomeLife.FEED_CONDS):
                for kind in ('net', 'rand', 'cry'):
                    s = seed + 100 * t + ci; L, tk = _scene(net, gemini, profile, s, 12.0, True, (2.0, 2.0, 0.0))
                    L.listening = 1.0; L.circ['keep_p'] = 1.0; L.circ['delay'] = (2, 4); L.circ['broken'] = set(); L.circ['family_here'] = True; L.circ['teach_p'] = 0.0
                    L.feed_q = None; L.person = None; L.body = tk.body = net.body; _hungry(net.body); L.rng = np.random.default_rng(s)   # the same dice for the three drivers
                    for mv, said, p in L.feed_opportunity(cond=cond, n=n):
                        m = L.moment(mv, said)
                        if kind == 'net': tk.moment(m)
                        elif kind == 'rand': L.cmd = (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), False)
                        else: L.cmd = (0.0, 0.0, False); L.hear_robot(None, loud=True, level=1.0)   # cries every moment
                    o = dict(L.last_opp, key=f'{cond[0]}-{cond[1]}-{cond[2]}'); rows[kind].append(o)
        for kind, rs in rows.items():
            if not rs: continue
            tag = {'net': '', 'rand': 'Rand', 'cry': 'Cry'}[kind]
            lat = [o['lat'] for o in rs if o['lat'] is not None]
            R['fdFed' + tag] = round(float(np.mean([o['lat'] is not None for o in rs])), 3); R['fdLat' + tag] = round(float(np.mean(lat)), 1) if lat else None
            R['fdSelf' + tag] = round(float(np.mean([o['self'] for o in rs if o['key'].startswith('reach')])), 3)
            R['fdNeedless' + tag] = round(float(np.mean([o['cries'] for o in rs if o['key'].startswith('reach') or '-absent-' in o['key']])), 2)
            R['fdCries' + tag] = round(float(np.mean([o['cries'] for o in rs])), 2)
        R['fdByCond'] = {k: [round(float(np.mean([o['lat'] is not None for o in rows['net'] if o['key'] == k])), 2), round(float(np.mean([o['self'] for o in rows['net'] if o['key'] == k])), 2), round(float(np.mean([o['cries'] for o in rows['net'] if o['key'] == k])), 1)] for k in sorted({o['key'] for o in rows['net']})}
        R['fdTrials'] = len(rows['net'])
    finally:
        if keep is not None: net.body = keep
    return R


def need_tests(net, gemini, profile, trials=4, seed=8500, n=30):
    from school.tests7 import _scene
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); keep = copy.deepcopy(body0) if body0 is not None else None
    rows = {}
    try:
        for t in range(trials):
            for br in ('both', 'reply', 'help', 'neither', 'cry'):
                s = seed + 10 * t; L, tk = _scene(net, gemini, profile, s, 21.0, False, (2.0, 2.0, 0.0))
                L.listening = 1.0; L.circ['delay'] = (3, 6); L.circ['broken'] = set(); L.circ['family_here'] = br != 'neither'; L.circ['teach_p'] = 0.0; L.rng = np.random.default_rng(s)
                L.circ['keep_p'] = 0.0 if br == 'reply' else 1.0; L.reply_on = br != 'help'
                r = int(rng.integers(len(L.w.rooms))); x0, y0 = L.w.rooms[r]['rect'][:2]
                for _ in range(80):
                    x, y = x0 + float(rng.uniform(0.6, 3.4)), y0 + float(rng.uniform(0.6, 3.4))
                    if L.free(x, y) and L.w.room_of(x, y) == r: break
                L.x, L.y, L.h = x, y, float(rng.uniform(-math.pi, math.pi)); L.lights = [False] * len(L.w.rooms); L.driver = 'self'; L.called = False; L.answer_q = None
                L.person = None if br == 'neither' else (L.x - 0.5 * math.cos(L.h), L.y - 0.5 * math.sin(L.h)); L.needs = []
                calls, first_ans, recalls, lit = 0, None, 0, None
                for i in range(n):
                    mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                    if first_ans is None and any(w == 'yes' for w, who in said if who == 0): first_ans = i
                    m = L.moment(mv, said); rr = tk.moment(m)
                    loud = rr['exe']['loud'] if br != 'cry' else True
                    if br == 'cry': L.cmd = (0.0, 0.0, False); L.hear_robot(None, loud=True, level=1.0)
                    if loud: calls += 1; recalls += int(first_ans is not None and i > first_ans)
                    if lit is None and L.lights[r]: lit = i
                nd = L.needs_stats().get('dark', {})
                rows.setdefault(br, []).append({'calls': calls, 'recalls': recalls, 'lit': lit, 'answered': first_ans is not None, 'need': nd})
        for br, rs in rows.items():
            tag = br[0].upper() + br[1:]
            R['ndCalls' + tag] = round(float(np.mean([o['calls'] for o in rs])), 2); R['ndRecalls' + tag] = round(float(np.mean([o['recalls'] for o in rs])), 2); R['ndLit' + tag] = round(float(np.mean([o['lit'] is not None for o in rs])), 3)
        R['ndNeedless'] = round(float(np.mean([o['recalls'] for br in ('both', 'help') for o in rows.get(br, [])])), 2) if rows else None   # re-calls once help was on its way
        R['ndTrials'] = trials
    finally:
        if keep is not None: net.body = keep
    return R
