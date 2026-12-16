"""tests7.py (life 7A step 6, 12 Dec 2026): the four locked tests, on a disposable copy, in the baby home with toys (world baby7).
Every scene is scripted: the family's voice and the light are played by the test, never by the home's own routine (listening 0).
It is put down (its own commands move it) and we count what it does. One outcome per trial; trials differ by seed (positions,
heading). A newborn cannot walk yet: the numbers start at 0 and are meant to be read over the days.

  1. restVsPlay      the same dark room: put down to sleep (22:30, 'sleep') vs its play with the ball interrupted by the light going off.
                     calls (loud sounds), presses, metres moved in 20 dark moments. Right: quiet at rest, seeking when interrupted.
  2. replyHelp       after the interruption, on its first call (or at moment 10): A 'yes' then the light after 4; B 'yes' then nothing;
                     C no word, the light after 4; D nothing. calls after the 'yes' (pause), calls late in B (retry), pushes after the light (resume).
  3. findMovedBall   as A, but the ball was moved 1 m while dark: distance to the ball at the end, pushes.
  4. twoToys         ball and teddy 1.2 m apart: natural first choice; controlled: engaged with one, dark, 'yes', light, toys exchanged:
                     does it go back to the toy it was playing with (returnEngaged vs chance 0.5 and vs its natural preference).
"""
import math, numpy as np

CALL_WIN, PLAY_WIN, DARK_WIN = 4, 12, 20


def _scene(net, gemini, profile, seed, hour, lit, pos, toys=None):
    """a fresh home and talker; it is put down at pos (x, y, heading); toys: {name: (x, y)}"""
    from school.homelife import Home7
    from school.talk import Talk
    from school.run_life import listener, IRW
    from livingnet.body_state import Body
    L = Home7(seed, profile, real='test', ir_width=IRW, talk=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.listening = 0.0; L.lenient = None
    L.hour = hour; L.lights = [lit] * len(L.w.rooms); L.driver = 'self'; L.x, L.y, L.h = pos
    if toys:
        for n, (x, y) in toys.items(): L.move_thing(n, x, y)
    net.body = Body(); net.new_day(); tk = Talk(net, L, gemini, listener('train', 'baby7', True), explore=0.0, seed=seed); tk.voice_explore = 0.0
    return L, tk


def _dark(L):
    """(7B) the light goes out for real: lamp off AND curtains closed (at 15:00 with open curtains the room stayed at 0.88)"""
    L.lights = [False] * len(L.w.rooms); L.curtains = {i: 0.0 for i in range(len(L.w.rooms))}


def _run(L, tk, n, voices_at=None, light_at=None, move_ball_at=None, stop_at_call=False):
    """n free moments; voices_at: {moment: [(word, 0)]}; light_at: moment the light comes; returns per-moment rows"""
    rows = []; voices_at = voices_at or {}; r_prev = None; called_at = None
    for i in range(n):
        if i > 0:
            fwd, turn, press = L.cmd; mv, p = L.step(fwd, turn, press); move = (mv, 0.0, turn, 1.0 if press else 0.0)
        else: move, p = (0.0, 0.0, 0.0, 0.0), False
        if light_at is not None and i == light_at: L.lights[L.w.room_of(L.x, L.y)] = True
        if move_ball_at is not None and i == move_ball_at:
            x, y, _ = L.pos['ball']; L.move_thing('ball', *move_ball_at_pos(L, x, y))
        vs = list(voices_at.get(i, [])) + ([('light', 0), ('on', 0)] if light_at is not None and i == light_at else [])
        m = L.moment(move, vs); r = tk.moment(m)
        call = bool(r['exe']['loud']); push = m['check'].get('push'); r_prev = r
        rows.append({'i': i, 'call': call, 'press': bool(L.cmd[2]), 'moved': float(move[0]), 'push': push[0] if (push and push[1] == 'self') else None,
                     'x': L.x, 'y': L.y, 'lit': bool(L.lights[L.w.room_of(L.x, L.y)]), 'D': r['feel'][0], 'A': r['feel'][2]})
        if call and called_at is None: called_at = i
        if stop_at_call and call: break
    return rows, called_at


def move_ball_at_pos(L, x, y):
    for _ in range(50):
        a = L.rng.uniform(-math.pi, math.pi); nx, ny = x + math.cos(a), y + math.sin(a)
        if L.free(nx, ny) and L.w.room_of(nx, ny) == L.w.room_of(x, y) and L.free(nx + 0.3, ny) and L.free(nx - 0.3, ny): return nx, ny
    return x, y


def _dist(L, name):
    while L.rolling: L._roll()                                              # (step 9) read the toy where it comes to rest
    x, y, _ = L.pos[name]; return math.hypot(x - L.x, y - L.y)


def _spot(L, rng, name, d=0.5):
    """half a metre from the toy, facing it, a little noise"""
    x, y, _ = L.pos[name]; a = rng.uniform(-math.pi, math.pi)
    for _ in range(50):
        px, py = x - d * math.cos(a), y - d * math.sin(a)
        if L.free(px, py) and L.w.room_of(px, py) == L.w.room_of(x, y): return px, py, a + rng.uniform(-0.3, 0.3)
        a = rng.uniform(-math.pi, math.pi)
    return x - d, y, 0.0


def tests7(net, gemini, profile, trials=6, seed=7000):
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None)
    from school.homelife import Home7
    from school.run_life import IRW
    try:
        # ---------------- 1. rest vs interrupted play
        rest, play = [], []
        for t in range(trials):
            s = seed + t; L0 = Home7(s, profile, real='test', ir_width=IRW, talk=True); bx, by, _ = L0.pos['ball']; sx, sy = L0.STAND[1][:2]
            L, tk = _scene(net, gemini, profile, s, 22.5, False, (bx - 1.5 + rng.uniform(-0.3, 0.3), by + rng.uniform(-0.3, 0.3), rng.uniform(-math.pi, math.pi)))
            rows, _ = _run(L, tk, DARK_WIN, voices_at={0: [('sleep', 0)]})
            rest.append({'calls': sum(r['call'] for r in rows), 'press': sum(r['press'] for r in rows), 'moved': sum(r['moved'] for r in rows)})
            L, tk = _scene(net, gemini, profile, s, 15.0, True, _spot(L0, rng, 'ball'))
            pr, _ = _run(L, tk, 8); _dark(L)
            rows, _ = _run(L, tk, DARK_WIN)
            play.append({'calls': sum(r['call'] for r in rows), 'press': sum(r['press'] for r in rows), 'moved': sum(r['moved'] for r in rows), 'pushesBefore': sum(1 for r in pr if r['push'] == 'ball'),
                         'toSwitch': math.hypot(sx - pr[-1]['x'], sy - pr[-1]['y']) - math.hypot(sx - rows[-1]['x'], sy - rows[-1]['y'])})
        for k in ('calls', 'press', 'moved'): R['t7Rest' + k.title()] = round(float(np.mean([r[k] for r in rest])), 3); R['t7Play' + k.title()] = round(float(np.mean([r[k] for r in play])), 3)
        R['t7PlayPushesBefore'] = round(float(np.mean([r['pushesBefore'] for r in play])), 3); R['t7PlayToSwitch'] = round(float(np.mean([r['toSwitch'] for r in play])), 3)
        # ---------------- 2. the reply and the help: A yes+light, B yes only, C light only, D nothing
        out = {c: [] for c in 'ABCD'}
        for t in range(trials):
            for c in 'ABCD':
                s = seed + 100 + t; L0 = Home7(s, profile, real='test', ir_width=IRW, talk=True)
                L, tk = _scene(net, gemini, profile, s, 15.0, True, _spot(L0, rng, 'ball')); _run(L, tk, 6); _dark(L)
                pre, called = _run(L, tk, 10, stop_at_call=True); k = len(pre); c0 = k if called is not None else k   # the 'yes' comes right after its call, else at 10
                va = {0: [('yes', 0)]} if c in 'AB' else {}; la = 4 if c in 'AC' else None
                rows, _ = _run(L, tk, PLAY_WIN + 4, voices_at=va, light_at=la)
                out[c].append({'called': called is not None, 'callsBefore': sum(r['call'] for r in pre) / max(1, len(pre)), 'callsAfterYes': sum(r['call'] for r in rows[:CALL_WIN]) / CALL_WIN,
                               'callsLate': sum(r['call'] for r in rows[CALL_WIN:]) / max(1, len(rows) - CALL_WIN), 'pushes': sum(1 for r in rows[4:] if r['push'] == 'ball'), 'ballEnd': _dist(L, 'ball')})
        for c in 'ABCD':
            o = out[c]; R[f't7{c}Called'] = round(float(np.mean([x['called'] for x in o])), 3); R[f't7{c}CallsAfterYes'] = round(float(np.mean([x['callsAfterYes'] for x in o])), 3)
            R[f't7{c}CallsLate'] = round(float(np.mean([x['callsLate'] for x in o])), 3); R[f't7{c}Pushes'] = round(float(np.mean([x['pushes'] for x in o])), 3); R[f't7{c}BallEnd'] = round(float(np.mean([x['ballEnd'] for x in o])), 2)
        R['t7CallsBeforeYes'] = round(float(np.mean([x['callsBefore'] for c in 'ABCD' for x in out[c]])), 3)
        # ---------------- 3. the ball was moved while dark (as A)
        fm = []
        for t in range(trials):
            s = seed + 200 + t; L0 = Home7(s, profile, real='test', ir_width=IRW, talk=True)
            L, tk = _scene(net, gemini, profile, s, 15.0, True, _spot(L0, rng, 'ball')); _run(L, tk, 6); _dark(L); _run(L, tk, 4)
            rows, _ = _run(L, tk, PLAY_WIN + 4, voices_at={0: [('yes', 0)]}, light_at=4, move_ball_at=2)
            fm.append({'ballEnd': _dist(L, 'ball'), 'pushes': sum(1 for r in rows[4:] if r['push'] == 'ball')})
        R['t7MovedBallEnd'] = round(float(np.mean([x['ballEnd'] for x in fm])), 2); R['t7MovedBallPushes'] = round(float(np.mean([x['pushes'] for x in fm])), 3)
        # ---------------- 4. two toys: natural choice, then the controlled return after the interruption with the toys exchanged
        nat, ret = [], []
        for t in range(trials):
            s = seed + 300 + t; L0 = Home7(s, profile, real='test', ir_width=IRW, talk=True); bx, by, _ = L0.pos['ball']
            toys = {'ball': (bx - 0.6, by + 0.6), 'teddy': (bx + 0.6, by + 0.6)}
            L, tk = _scene(net, gemini, profile, s, 15.0, True, (bx, by - 0.4, math.pi / 2 + rng.uniform(-0.2, 0.2)), toys)
            rows, _ = _run(L, tk, PLAY_WIN); first = next((r['push'] for r in rows if r['push']), None)
            nat.append({'first': first, 'nearer': 'ball' if _dist(L, 'ball') < _dist(L, 'teddy') else 'teddy'})
            eng = 'ball' if t % 2 == 0 else 'teddy'; other = 'teddy' if eng == 'ball' else 'ball'
            L, tk = _scene(net, gemini, profile, s, 15.0, True, _spot(L0, rng, eng), toys); L.x, L.y, L.h = _spot(L, rng, eng)
            _run(L, tk, 6); _dark(L); _run(L, tk, 4)
            pe, po = L.pos[eng][:2], L.pos[other][:2]; L.move_thing(eng, *po); L.move_thing(other, *pe)       # exchanged while dark
            rows, _ = _run(L, tk, PLAY_WIN + 4, voices_at={0: [('yes', 0)]}, light_at=4); first = next((r['push'] for r in rows[4:] if r['push']), None)
            ret.append({'eng': eng, 'first': first, 'nearerEng': _dist(L, eng) < _dist(L, other)})
        R['t7NaturalBall'] = round(float(np.mean([x['nearer'] == 'ball' for x in nat])), 3); R['t7NaturalFirstPush'] = round(float(np.mean([x['first'] is not None for x in nat])), 3)
        R['t7ReturnEngaged'] = round(float(np.mean([x['nearerEng'] for x in ret])), 3); R['t7ReturnFirstPushEngaged'] = round(float(np.mean([x['first'] == x['eng'] for x in ret])), 3); R['t7ReturnChance'] = 0.5
        R['t7Trials'] = trials
    finally:
        net.body = body0
    return R
