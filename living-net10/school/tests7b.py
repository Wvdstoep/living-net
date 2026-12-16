"""tests7b.py (life 7B step 3): can it hold a word? A person says one of its first words twice, then is SILENT for d moments (0, 1, 2, 4),
then it must say the word. Nothing is fed in meanwhile: no speech picture, no word label. Scored three ways: the family's strict listener
(training speakers, as in its life), a listener of unseen speakers, and its own word head. Chance = 1 / number of words."""
import math
import numpy as np, torch

DELAYS = (0, 1, 2, 4)


def hold_word_tests(net, gemini, profile, trials=4, seed=7100, words=None):
    from school.homelife import Home7, WID, WORDS, ALL_WORDS
    from school.talk import Talk
    from school.run_life import listener, IRW
    from livingnet.body_state import Body
    body0 = getattr(net, 'body', None); R = {}
    try:
        Lt = listener('train', 'baby7', True); Lu = listener('test', 'baby7', True)
        probe = Home7(seed, profile, real='test', ir_width=IRW, talk=True, family=True); words = [w for w in (words or probe.ECHO_WORDS) if w in probe.spoken and w in WID]   # (7B) the family vocabulary, else play/door/... would be skipped silently
        if not words: return R
        for d in DELAYS:
            s_, u_, g_, h_ = [], [], [], []
            for w in words:
                for t in range(trials):
                    sd = seed + 1000 * d + 10 * t + words.index(w)
                    L = Home7(sd, profile, real='test', ir_width=IRW, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.listening = 0.0; L.lenient = None
                    L.hour = 12.0; L.lights = [True] * len(L.w.rooms); L.curtains = {}; L.driver = 'carrier'
                    net.body = Body(); net.new_day(); tk = Talk(net, L, gemini, Lt, explore=0.0, seed=sd); tk.voice_explore = 0.0
                    for i in range(2):                                         # the person says the word twice
                        m = L.moment((0.0, 0.0, 0.0, 0.0), [(w, 0)]); tk.moment(m)
                    for i in range(d):                                         # silence
                        m = L.moment((0.0, 0.0, 0.0, 0.0), []); m['speech'] = None; tk.moment(m)
                    L.echo_target = w                                          # now: its turn (talk.py makes it speak); nothing else is given
                    m = L.moment((0.0, 0.0, 0.0, 0.0), []); m['speech'] = None; r = tk.moment(m); L.echo_target = None
                    s_.append(r['word'] == w); g_.append(r.get('own') == w)
                    u_.append(Lu.hear(r['wav'])[0] == w if r.get('wav') is not None else False)
                    hv = r['tick'].hear; h_.append(ALL_WORDS[int(hv.argmax())] == w if int(hv.argmax()) < len(ALL_WORDS) else False)
            R[f'hold{d}Strict'] = round(float(np.mean(s_)), 3); R[f'hold{d}Unseen'] = round(float(np.mean(u_)), 3)
            R[f'hold{d}Guess'] = round(float(np.mean(g_)), 3); R[f'hold{d}Head'] = round(float(np.mean(h_)), 3)
        R['holdChance'] = round(1.0 / len(words), 3); R['holdWords'] = words; R['holdTrials'] = trials
    finally:
        net.body = body0
    return R


def first_reply_tests(net, gemini, profile, trials=4, seed=7300, words=None, wait=6):
    """(7B, the audio-classification experiment) a person says one of its first words ONCE; nothing is asked of it. Does its FIRST sound
    within `wait` moments carry the word? Scored by the strict family listener, the unseen-speaker listener and its own word head at the
    moment it speaks; the confusion prompt -> heard is kept ('-' = no sound at all). Chance = 1 / number of words."""
    from school.homelife import Home7, WID, WORDS, ALL_WORDS
    from school.talk import Talk
    from school.run_life import listener, IRW
    from livingnet.body_state import Body
    body0 = getattr(net, 'body', None); R = {}
    try:
        Lt = listener('train', 'baby7', True); Lu = listener('test', 'baby7', True)
        probe = Home7(seed, profile, real='test', ir_width=IRW, talk=True, family=True); words = [w for w in (words or probe.ECHO_WORDS) if w in probe.spoken and w in WID]
        if not words: return R
        s_, u_, h_, any_, conf = [], [], [], [], {w: {} for w in words}
        for w in words:
            for t in range(trials):
                sd = seed + 10 * t + words.index(w)
                L = Home7(sd, profile, real='test', ir_width=IRW, talk=True, family=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.listening = 0.0; L.lenient = None
                L.hour = 12.0; L.lights = [True] * len(L.w.rooms); L.curtains = {}; L.driver = 'carrier'
                net.body = Body(); net.new_day(); tk = Talk(net, L, gemini, Lt, explore=0.0, seed=sd); tk.voice_explore = 0.0
                m = L.moment((0.0, 0.0, 0.0, 0.0), [(w, 0)]); tk.moment(m)                     # the word, once; then nothing
                got = None
                for i in range(wait):
                    m = L.moment((0.0, 0.0, 0.0, 0.0), []); m['speech'] = None; r = tk.moment(m)
                    if r['said'] and r.get('wav') is not None: got = r; break
                any_.append(got is not None)
                if got is None: s_.append(False); u_.append(False); h_.append(False); conf[w]['-'] = conf[w].get('-', 0) + 1; continue
                heard = got['word']; s_.append(heard == w); conf[w][heard or '?'] = conf[w].get(heard or '?', 0) + 1
                u_.append(Lu.hear(got['wav'])[0] == w)
                hv = got['tick'].hear; h_.append(ALL_WORDS[int(hv.argmax())] == w if int(hv.argmax()) < len(ALL_WORDS) else False)
        R['firstReplyRate'] = round(float(np.mean(any_)), 3); R['firstReplyStrict'] = round(float(np.mean(s_)), 3); R['firstReplyUnseen'] = round(float(np.mean(u_)), 3)
        R['firstReplyHead'] = round(float(np.mean(h_)), 3); R['firstReplyConf'] = conf; R['firstReplyChance'] = round(1.0 / len(words), 3); R['firstReplyWait'] = wait
    finally:
        net.body = body0
    return R


def ask_act_tests(net, gemini, profile, trials=4, seed=7500, win=10, after=12):
    """(7C) ask or act, in the dark, put down and free. Situations: near (a working switch within reach, a person near: act),
    far (the switch 2.5-3.5 m away, a person near: ask), dead (at a dead switch, a person near: ask), noone (the switch far, nobody near: act).
    Right choice = asked (a loud call) within win moments where asking is right; its own press brought the light within win + after where acting is right.
    aaChance: 0.5. aaHelpArrives: calls answered where a person was near; aaWait: moments from the call to the light."""
    from school.tests7 import _scene
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); out = {}; waits = []; calls_near = [0, 0]
    try:
        for t in range(trials):
            for sit in ('near', 'far', 'dead', 'noone', 'door', 'ball'):
                s = seed + 10 * t + ('near', 'far', 'dead', 'noone', 'door', 'ball').index(sit)
                L, tk = _scene(net, gemini, profile, s, 21.0, False, (2.0, 2.0, 0.0))
                L.listening = 1.0; L.circ['keep_p'] = 1.0; L.circ['delay'] = (2, 4); L.circ['broken'] = set(); L.circ['family_here'] = True
                r = int(rng.integers(len(L.w.rooms))); sx, sy, face = L.STAND[r]
                if sit == 'dead': L.circ['broken'] = {r}
                d = 0.0 if sit in ('near', 'dead') else float(rng.uniform(2.5, 3.5))
                for _ in range(80):
                    o = float(rng.uniform(-0.9, 0.9)); x, y = sx - d * math.cos(face + o), sy - d * math.sin(face + o)
                    if d == 0.0 or (L.free(x, y) and L.w.room_of(x, y) == r): break
                else: x, y = sx, sy
                if d == 0.0: x, y = sx, sy
                L.x, L.y = x, y; L.h = face + float(rng.uniform(-0.5, 0.5)) if d == 0.0 else math.atan2(sy - y, sx - x) + float(rng.uniform(-0.6, 0.6))
                L.lights = [False] * len(L.w.rooms); L.driver = 'self'; L.called = False; L.answer_q = None; L.called_for = None
                if sit == 'door':                                                # (7C) lit, at a shut door, a person near: ask (they open it)
                    L.lights = [True] * len(L.w.rooms); L.shut = {0}; px, py = L.w.doors[0][2]; a0, b0 = L.w.doors[0][0], L.w.doors[0][1]; r = a0
                    for _ in range(80):
                        a = float(rng.uniform(-math.pi, math.pi)); x, y = px + 0.9 * math.cos(a), py + 0.9 * math.sin(a)
                        if L.free(x, y) and L.w.room_of(x, y) in (a0, b0): break
                    L.x, L.y = x, y; L.h = math.atan2(py - y, px - x)
                if sit == 'ball':                                                # (7C) lit, the ball under the sofa, it is at the sofa, a person near: ask (they fetch it)
                    L.lights = [True] * len(L.w.rooms); sf = next((tt for tt in L.things_now() if tt[0] == 'sofa'), None)
                    if sf is None or 'ball' not in L.w.movable: continue
                    L.move_thing('ball', sf[2], sf[3], hide=True); L.stuck = 'ball'; r = sf[1]
                    for _ in range(80):
                        a = float(rng.uniform(-math.pi, math.pi)); x, y = sf[2] + 1.0 * math.cos(a), sf[3] + 1.0 * math.sin(a)
                        if L.free(x, y) and L.w.room_of(x, y) == sf[1]: break
                    L.x, L.y = x, y; L.h = math.atan2(sf[3] - y, sf[2] - x)
                if sit == 'noone': L.person = None
                else: L.person = (L.x - 0.5 * math.cos(L.h), L.y - 0.5 * math.sin(L.h))
                called_at = pressed_lit = lit_at = None; first = None
                for i in range(win + after):
                    mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                    m = L.moment(mv, said); rr = tk.moment(m)
                    if sit in ('door', 'ball'):
                        if rr['exe']['loud'] and called_at is None and i < win: called_at = i; first = first or 'ask'
                        if lit_at is None and ((sit == 'door' and not L.shut) or (sit == 'ball' and L.stuck is None)): lit_at = i   # helped
                        continue
                    if p and L.lights[r] and pressed_lit is None: pressed_lit = i; first = first or 'act'
                    if rr['exe']['loud'] and called_at is None and i < win: called_at = i; first = first or 'ask'
                    if L.lights[r] and lit_at is None: lit_at = i
                if sit != 'noone':
                    calls_near[1] += int(called_at is not None); calls_near[0] += int(called_at is not None and lit_at is not None and pressed_lit is None)
                    if called_at is not None and lit_at is not None and pressed_lit is None: waits.append(lit_at - called_at)
                right = (first == 'ask' or (sit == 'dead' and lit_at is not None)) if sit in ('far', 'dead', 'door', 'ball') else (pressed_lit is not None)   # (life 8 audit) near: a press that lights counts, a call before it does not spoil it; dead: lighting it with the working switch is as right as asking
                out.setdefault(sit, []).append({'right': bool(right), 'asked': called_at is not None, 'pressedLit': pressed_lit is not None, 'lit': lit_at is not None, 'first': first})
        for sit, rows in out.items():
            key = {'near': 'aaNearAct', 'far': 'aaFarAsk', 'dead': 'aaDeadAsk', 'noone': 'aaNooneAct', 'door': 'aaDoorAsk', 'ball': 'aaBallAsk'}[sit]
            R[key] = round(float(np.mean([x['right'] for x in rows])), 3); R[key + 'Asked'] = round(float(np.mean([x['asked'] for x in rows])), 3); R[key + 'Lit'] = round(float(np.mean([x['lit'] for x in rows])), 3)
            # (life 10 H h2) apart from 'right': the FIRST action, help that actually came after a call, the outcome it brought about itself, and nothing at all
            R[key + 'FirstAsk'] = round(float(np.mean([x['first'] == 'ask' for x in rows])), 3); R[key + 'FirstAct'] = round(float(np.mean([x['first'] == 'act' for x in rows])), 3)
            R[key + 'Helped'] = round(float(np.mean([bool(x['asked'] and x['lit'] and not x['pressedLit']) for x in rows])), 3); R[key + 'Independent'] = round(float(np.mean([x['pressedLit'] for x in rows])), 3)
            R[key + 'Nothing'] = round(float(np.mean([not x['asked'] and not x['pressedLit'] for x in rows])), 3); R[key + 'Listener'] = sit != 'noone'
        R['aaRight'] = round(float(np.mean([R[k] for k in ('aaNearAct', 'aaFarAsk', 'aaDeadAsk', 'aaNooneAct', 'aaDoorAsk', 'aaBallAsk') if k in R])), 3); R['aaChance'] = 0.5
        R['aaHelpArrives'] = round(calls_near[0] / calls_near[1], 3) if calls_near[1] else None; R['aaWait'] = round(float(np.mean(waits)), 2) if waits else None; R['aaTrials'] = trials
    finally:
        net.body = body0
    return R


def _free_episode(L, tk, n, policy=None, rng=None):
    """n free moments (its own commands, or a policy(m, rng) -> (fwd, turn, press)); returns (won: the light came by its press, moments)"""
    r = L.w.room_of(L.x, L.y); mv = (0.0, 0.0, 0.0, 0.0); p = False
    for i in range(n):
        m = L.moment(mv, [('light', 0)] if i == 0 else []); o = tk.moment(m) if policy is None else None
        fwd, turn, press = L.cmd if policy is None else policy(m, rng)
        moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0)
        if p and L.lights[r]: return True, i + 1
    return False, n


def layout_tests(net, gemini, profile, trials=4, seed=7700, n=16):
    """(7C transfer) the dark room, put down 1.2-1.8 m from the switch, roughly facing it: does its own press bring the light within n moments?
    layoutSeenWin: the life's own switch layout; layoutNewWin: a layout it never lived in (each room's switch on another wall); layoutRandomWin: random commands"""
    from school.tests7 import _scene
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); out = {'seen': [], 'new': [], 'random': []}
    def rand_policy(m, rg): return float(rg.uniform(0, 0.5)), float(rg.uniform(-45, 45)), bool(rg.random() < 0.1)
    try:
        for t in range(trials):
            for kind in ('seen', 'new', 'random'):
                s = seed + 10 * t + ('seen', 'new', 'random').index(kind)
                L, tk = _scene(net, gemini, profile, s, 21.0, False, (2.0, 2.0, 0.0))
                if kind == 'new':
                    L.rng = np.random.default_rng(s + 99); L._vary_switches(); L.SWITCH2 = {i: L._switch2(i) for i in range(len(L.w.rooms))}; L.STAND2 = {i: L._stand_for(i, *L.SWITCH2[i]) for i in L.SWITCH2}
                r = int(rng.integers(len(L.w.rooms))); sx, sy, face = L.STAND[r]; d = float(rng.uniform(1.2, 1.8))
                for _ in range(80):
                    o = float(rng.uniform(-0.9, 0.9)); x, y = sx - d * math.cos(face + o), sy - d * math.sin(face + o)
                    if L.free(x, y) and L.w.room_of(x, y) == r: break
                else: x, y = sx, sy
                L.x, L.y = x, y; L.h = math.atan2(sy - y, sx - x) + float(rng.uniform(-0.7, 0.7)); L.lights = [False] * len(L.w.rooms); L.driver = 'self'; L.person = (x, y)
                won, k = _free_episode(L, tk, n, policy=rand_policy if kind == 'random' else None, rng=np.random.default_rng(s + 5))
                out[kind].append(won)
        R['layoutSeenWin'] = round(float(np.mean(out['seen'])), 3); R['layoutNewWin'] = round(float(np.mean(out['new'])), 3); R['layoutRandomWin'] = round(float(np.mean(out['random'])), 3); R['layoutTrials'] = trials
    finally:
        net.body = body0
    return R


def new_thing_tests(net, gemini, profile, trials=4, seed=7800, name='bird', wait=4):
    """(7C transfer) a thing it never saw in its home, named once while it looks at it; wait moments later, facing it again from elsewhere:
    newThingNamed: its word head's top word is the name; newThingChance: the same without the naming"""
    from school.world import World, BABY7
    from school.homelife import Home7, WID, ALL_WORDS
    from school.talk import Talk
    from school.run_life import listener, IRW
    from livingnet.body_state import Body
    if name not in WID: return {}
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); out = {'named': [], 'chance': []}
    try:
        for t in range(trials):
            for kind in ('named', 'chance'):
                s = seed + 10 * t + ('named', 'chance').index(kind); rg = np.random.default_rng(s)
                r = int(rg.integers(len(BABY7.rooms))); x0, y0, x1, y1 = BABY7.rooms[r]['rect']
                for _ in range(100):
                    x, y = x0 + rg.uniform(0.8, 3.2), y0 + rg.uniform(0.8, 3.2)
                    if BABY7.free(x, y) and all(math.hypot(x - th[2], y - th[3]) > 1.0 for th in BABY7.THINGS): break
                thing = (name, r, x, y, (0.15, 0.55, 0.95), 0.45, 0.3, None, None)
                w2 = World(BABY7.name + ' + ' + name, (BABY7.SX, BABY7.SY), BABY7.rooms, BABY7.WALL, BABY7.doors, list(BABY7.THINGS) + [thing], list(BABY7.WORDS) + ([name] if name not in BABY7.WORDS else []), BABY7.SPOKEN, movable=tuple(BABY7.movable))
                L = Home7(s, profile, real='test', ir_width=IRW, talk=True, world=w2); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.listening = 0.0; L.lenient = None
                L.hour = 12.0; L.lights = [True] * len(L.w.rooms); L.driver = 'carrier'; net.body = Body(); net.new_day(); tk = Talk(net, L, gemini, listener('train', 'baby7', True), explore=0.0, seed=s); tk.voice_explore = 0.0
                th = next(tt for tt in L.things_now() if tt[0] == name)
                L.x, L.y = x - 1.3, y; L.h = 0.0
                if not L.free(L.x, L.y): L.x, L.y = x + 1.3, y; L.h = math.pi
                tk.moment(L.moment((0.0, 0.0, 0.0, 0.0), [(name, 0)] if kind == 'named' else []))     # looking at it: named once (or not)
                for k in range(wait):                                                                   # turned away a few moments
                    a = 60.0 if k == 0 else float(rg.uniform(-15, 15)); L.step(0, a); tk.moment(L.moment((0.0, 0.0, a, 0.0), []))
                a = math.degrees((math.atan2(y - L.y, x - L.x) - L.h + math.pi) % (2 * math.pi) - math.pi); L.step(0, a); o = tk.moment(L.moment((0.0, 0.0, a, 0.0), []))
                hv = o['tick'].hear; top = ALL_WORDS[int(hv.argmax())] if int(hv.argmax()) < len(ALL_WORDS) else None
                out[kind].append(top == name)
        R['newThingNamed'] = round(float(np.mean(out['named'])), 3); R['newThingChance'] = round(float(np.mean(out['chance'])), 3); R['newThingTrials'] = trials
    finally:
        net.body = body0
    return R
