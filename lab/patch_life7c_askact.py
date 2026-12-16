#!/usr/bin/env python3
"""(2026-12-13) 7C battery: ask or act. Four dark situations, put down and free, scored as the right choice:
   near:  a working switch within reach, a person near            -> act (its own press brings the light)
   far:   the switch 2.5-3.5 m away, a person near                -> ask (a loud call within the window; they come and light it)
   dead:  at a dead switch, a person near                         -> ask
   noone: the switch far, nobody near (the person is away)        -> act (go there and press; a call is lost)
   plus helpArrives (calls answered when a person was near) and the wait from the call to the light."""
import io, os, re, shutil
ROOT = '/app/workspace/living-net7c'; EV = '/app/workspace/living-net-eval'
BK = '/app/local/checks/life7c/pre_askact'; os.makedirs(BK, exist_ok=True)

def patch(path, edits, bk):
    s = io.open(path, encoding='utf-8').read()
    if any(new in s for old, new in edits if new != old): print('already:', path); return
    shutil.copy(path, os.path.join(BK, bk))
    for old, new in edits:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new)
    io.open(path, 'w', encoding='utf-8').write(s); print('patched', path)

FN = r'''

def ask_act_tests(net, gemini, profile, trials=4, seed=7500, win=10, after=12):
    """(7C) ask or act, in the dark, put down and free. Situations: near (a working switch within reach, a person near: act),
    far (the switch 2.5-3.5 m away, a person near: ask), dead (at a dead switch, a person near: ask), noone (the switch far, nobody near: act).
    Right choice = asked (a loud call) within win moments where asking is right; its own press brought the light within win + after where acting is right.
    aaChance: 0.5. aaHelpArrives: calls answered where a person was near; aaWait: moments from the call to the light."""
    from school.tests7 import _scene
    R = {}; rng = np.random.default_rng(seed); body0 = getattr(net, 'body', None); out = {}; waits = []; calls_near = [0, 0]
    try:
        for t in range(trials):
            for sit in ('near', 'far', 'dead', 'noone'):
                s = seed + 10 * t + ('near', 'far', 'dead', 'noone').index(sit)
                L, tk = _scene(net, gemini, profile, s, 21.0, False, (2.0, 2.0, 0.0))
                L.listening = 1.0; L.circ['keep_p'] = 1.0; L.circ['delay'] = (2, 4); L.circ['broken'] = set(); L.circ['family_here'] = True
                r = int(rng.integers(len(L.w.rooms))); sx, sy, face = L.STAND[r]
                if sit == 'dead': L.circ['broken'] = {r}
                d = 0.0 if sit in ('near', 'dead') else float(rng.uniform(2.5, 3.5))
                for _ in range(80):
                    o = float(rng.uniform(-0.9, 0.9)); x, y = sx - d * math.cos(face + o), sy - d * math.sin(face + o)
                    if d == 0.0 or (L.w.free(x, y) and L.w.room_of(x, y) == r): break
                else: x, y = sx, sy
                if d == 0.0: x, y = sx, sy
                L.x, L.y = x, y; L.h = face + float(rng.uniform(-0.5, 0.5)) if d == 0.0 else math.atan2(sy - y, sx - x) + float(rng.uniform(-0.6, 0.6))
                L.lights = [False] * len(L.w.rooms); L.driver = 'self'; L.called = False; L.answer_q = None
                if sit == 'noone': L.person = None
                else: L.person = (L.x - 0.5 * math.cos(L.h), L.y - 0.5 * math.sin(L.h))
                called_at = pressed_lit = lit_at = None; first = None
                for i in range(win + after):
                    mv, said, p = L._free_step() if i > 0 else ((0.0, 0.0, 0.0, 0.0), [], False)
                    m = L.moment(mv, said); rr = tk.moment(m)
                    if p and L.lights[r] and pressed_lit is None: pressed_lit = i; first = first or 'act'
                    if rr['exe']['loud'] and called_at is None and i < win: called_at = i; first = first or 'ask'
                    if L.lights[r] and lit_at is None: lit_at = i
                if sit != 'noone':
                    calls_near[1] += int(called_at is not None); calls_near[0] += int(called_at is not None and lit_at is not None and pressed_lit is None)
                    if called_at is not None and lit_at is not None and pressed_lit is None: waits.append(lit_at - called_at)
                right = (first == 'ask') if sit in ('far', 'dead') else (pressed_lit is not None and first == 'act')
                out.setdefault(sit, []).append({'right': bool(right), 'asked': called_at is not None, 'pressedLit': pressed_lit is not None, 'lit': lit_at is not None, 'first': first})
        for sit, rows in out.items():
            key = {'near': 'aaNearAct', 'far': 'aaFarAsk', 'dead': 'aaDeadAsk', 'noone': 'aaNooneAct'}[sit]
            R[key] = round(float(np.mean([x['right'] for x in rows])), 3); R[key + 'Asked'] = round(float(np.mean([x['asked'] for x in rows])), 3); R[key + 'Lit'] = round(float(np.mean([x['lit'] for x in rows])), 3)
        R['aaRight'] = round(float(np.mean([R[k] for k in ('aaNearAct', 'aaFarAsk', 'aaDeadAsk', 'aaNooneAct') if k in R])), 3); R['aaChance'] = 0.5
        R['aaHelpArrives'] = round(calls_near[0] / calls_near[1], 3) if calls_near[1] else None; R['aaWait'] = round(float(np.mean(waits)), 2) if waits else None; R['aaTrials'] = trials
    finally:
        net.body = body0
    return R
'''
T = os.path.join(ROOT, 'school', 'tests7b.py')
s = io.open(T, encoding='utf-8').read()
if 'def ask_act_tests' not in s:
    shutil.copy(T, os.path.join(BK, 'tests7b.py')); io.open(T, 'w', encoding='utf-8').write(s.rstrip('\n') + '\n' + FN); print('tests7b: ask_act_tests')

R = os.path.join(ROOT, 'school', 'run_life.py')
patch(R, [
  ("                    from school.tests7b import first_reply_tests; r.update(first_reply_tests(net, gemini, a.profile, trials=a.t7_trials))",
   "                    from school.tests7b import first_reply_tests; r.update(first_reply_tests(net, gemini, a.profile, trials=a.t7_trials))\n"
   "                    from school.tests7b import ask_act_tests; r.update(ask_act_tests(net, gemini, a.profile, trials=a.t7_trials))   # (7C) ask or act in the dark"),
], 'run_life.py')

V = os.path.join(EV, 'viewer', 'index.html')
s = io.open(V, encoding='utf-8').read()
if "'aaRight'" not in s:
    m = re.search(r"\['firstReplyRate', [^\n]*\],?\n", s); assert m, 'METRICS firstReplyRate row not found'
    row = m.group(0); add = row.rstrip('\n').rstrip(',') + ",\n  ['aaRight', 'Ask or act in the dark: the right choice (switch near / far / dead, a person near / nobody)', 'aaChance'], ['aaNearAct', '… acted itself where the switch was within reach', 'aaChance'], ['aaFarAsk', '… asked where the switch was far and a person near', 'aaChance'], ['aaDeadAsk', '… asked at a dead switch', 'aaChance'], ['aaNooneAct', '… acted itself where nobody was near', 'aaChance'], ['aaHelpArrives', 'Help arrived after a call with a person near (share)'],\n"
    shutil.copy(V, os.path.join(BK, 'index.html')); s = s.replace(row, add, 1); io.open(V, 'w', encoding='utf-8').write(s); print('viewer METRICS: aa rows')
print('done')
""""""
