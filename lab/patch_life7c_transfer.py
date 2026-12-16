#!/usr/bin/env python3
"""(2026-12-13) 7C transfer items, scored as unseen next to seen:
  layout:   the dark-room switch test on the life's own switch layout (seen) and on a layout it never lived in (new), with a random-policy yardstick
  newThing: a thing it never saw (a 'bird'), shown and named ONCE; a few moments later, looking at it again: does its word head say the name? control: never named
  toddler zero-shot: a run that starts in another world than the self lived in runs the battery before its first day there (tests[] entry with zeroShot: true)
  (a new helper voice stays open: the family's reply words come from the same recorded voices)"""
import io, os, re, shutil
ROOT = '/app/workspace/living-net7c'; EV = '/app/workspace/living-net-eval'
BK = '/app/local/checks/life7c/pre_transfer'; os.makedirs(BK, exist_ok=True)

def patch(path, edits, bk):
    s = io.open(path, encoding='utf-8').read()
    if any(new in s for old, new in edits if new != old): print('already:', path); return
    shutil.copy(path, os.path.join(BK, bk))
    for old, new in edits:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new)
    io.open(path, 'w', encoding='utf-8').write(s); print('patched', path)

FN = r'''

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
                    if L.w.free(x, y) and L.w.room_of(x, y) == r: break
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
                if not L.w.free(L.x, L.y): L.x, L.y = x + 1.3, y; L.h = math.pi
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
'''
T = os.path.join(ROOT, 'school', 'tests7b.py')
s = io.open(T, encoding='utf-8').read()
if 'def layout_tests' not in s:
    shutil.copy(T, os.path.join(BK, 'tests7b.py')); io.open(T, 'w', encoding='utf-8').write(s.rstrip('\n') + '\n' + FN); print('tests7b: layout_tests, new_thing_tests')

R = os.path.join(ROOT, 'school', 'run_life.py')
patch(R, [
  ("                    from school.tests7b import ask_act_tests; r.update(ask_act_tests(net, gemini, a.profile, trials=a.t7_trials))",
   "                    from school.tests7b import ask_act_tests; r.update(ask_act_tests(net, gemini, a.profile, trials=a.t7_trials))\n"
   "                    from school.tests7b import layout_tests, new_thing_tests; r.update(layout_tests(net, gemini, a.profile, trials=a.t7_trials)); r.update(new_thing_tests(net, gemini, a.profile, trials=a.t7_trials))   # (7C) transfer: a new switch layout, a new thing named once"),
  ("        log['soundOnly'] = not getattr(net, 'word_in', True)                 # (2026-12-13)\n    gate_open = False\n",
   "        log['soundOnly'] = not getattr(net, 'word_in', True)                 # (2026-12-13)\n"
   "        if old.get('world') and old.get('world') != a.world and not any(t.get('zeroShot') for t in log['tests']):   # (7C) a self from another world: the battery before its first day here (zero-shot)\n"
   "            live('write_now', 'testing'); net._world = None\n"
   "            with disposable(net):\n"
   "                r = battery(net, gemini, a.profile, real=a.real); r['day'] = born; r['zeroShot'] = True; r['fromWorld'] = old.get('world')\n"
   "            log['tests'].append(r); print('TEST (zero-shot in ' + a.world + ')', json.dumps(r), flush=True)\n"
   "    gate_open = False\n"),
], 'run_life.py')

V = os.path.join(EV, 'viewer', 'index.html')
s = io.open(V, encoding='utf-8').read()
if "'layoutNewWin'" not in s:
    anchor = "  ['aaRight', "; assert anchor in s
    s = s.replace(anchor, "  ['layoutNewWin', 'Transfer: finds and presses the switch in the dark in a layout it never lived in (dashed: random commands)', 'layoutRandomWin'], ['layoutSeenWin', '… in its own layout (seen)', 'layoutRandomWin'], ['newThingNamed', 'Transfer: a thing never seen, named once; names it again a few moments later (dashed: never named)', 'newThingChance'],\n" + anchor, 1)
    shutil.copy(V, os.path.join(BK, 'index.html')); io.open(V, 'w', encoding='utf-8').write(s); print('viewer METRICS: transfer rows')
print('done')
""""""
