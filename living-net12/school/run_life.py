"""
run_life.py — the WHOLE PACKAGE (N5 life): one network lives days in homelife.py with every sense at once (its own eye on raw
pixels, infrared eyes, two ears on raw sound, words, body, clock, depth teacher), sleeps every night, and is then tested on
everything in one battery. No place is given (no GPS); the true place, room and lights are only used to grade.
Usage: python3 school/run_life.py --days 30 --profile gemini|phone --out DIR [--real] [--init_eye seed/eye.pt --init_ear seed/ear.pt | --init_self old/self.pt] [--acuity] [--practice 2]
"""
import sys, os, json, time, math, argparse, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, voice, pool_depth, TILT_I
from livingnet.eye import Eye
from livingnet.ear import Ear
from livingnet.stereo import StereoDepth, eyes_to_tensors
from school.homelife import HomeLife, WORDS, WID, THINGS, ROOMS, SWITCH, SPOKEN, free, room_of
from livingnet.looks import Acuity
from school import soundworld as sw

def body_of(m):
    mv = np.zeros(4, np.float32); mv[:len(m['move'])] = np.asarray(m['move'], np.float32) * [2, 2, 1 / 30, 1]
    b = np.asarray(m['balance'], np.float32) * np.array([0.1] * 3 + [1 / 60] * 3 + [1], np.float32)
    hd = m['check'].get('hand') or {}                                   # (life 9 step 1) posture, reach, grasp (what the body did), hand contact, load (holding), rear contact
    ex = np.array([float(hd.get('posture', 1.0)), float(hd.get('reach', 0.0)), 1.0 if hd.get('grasp') else 0.0, 1.0 if hd.get('contact') else 0.0, 1.0 if hd.get('held') else 0.0, 1.0 if hd.get('rear') else 0.0], np.float32)
    return list(np.concatenate([mv, b, ex]))

def feed(net, m, gemini, eyes_closed=False, sound=None, **kw):
    """one moment into the network; sound: what its ears got if not the home's mix (its own voice heard back); kw: own=, speech="""
    vs = [voice([i], who=who, loud=1.0 if who == 0 else 0.3) for w, who in m['words'] for i in [WID.id(w) if hasattr(WID, 'id') else WID[w]] if i is not None]   # (life 12 S2) a new word gets its id here, the first time
    sound = m['ears'] if sound is None else sound
    ck_ = m.get('check') or {}
    if 'x' in ck_ and 'y' in ck_: kw.setdefault('pos_label', (float(ck_['x']), float(ck_['y'])))   # (life 10 R2) the true place as the night's teacher for its own place guess (never an input)
    feel = list(kw.pop('feel', None) or []); bd = body_of(m) + feel                       # (life 7A) the felt body rides with the body sense
    if len(bd) == TILT_I: bd.append(float((m['check'].get('hand') or {}).get('tilt') or 0.0))   # (life 10 D6b) the eye's tilt, felt: the last column (older callers without the felt body are zero-padded by body_pad)
    if eyes_closed:                                                     # sees nothing at all (black, no infrared, no depth): body, ears, memory only
        return net.tick(image=np.zeros_like(m['colour']), voices=vs, hour=m['hour'], body=bd, sound=sound, closed=True, **kw)   # (7B.7) the odometer runs
    return net.tick(image=m['colour'], voices=vs, hour=m['hour'], body=bd, sound=sound, teacher=m['teacher']['depth'],
                    ir=m['ir'][0] if gemini and m['ir'] else None, ir2=m['ir'] if gemini else None, **kw)

@torch.no_grad()
def blind_moment(m):
    """(life 8) a newborn's eyes: the picture becomes its one mean colour (brightness and colour, no shapes); no infrared pair, no depth teacher"""
    img = np.asarray(m['colour']); flat = np.broadcast_to(img.reshape(-1, img.shape[-1]).mean(0).astype(img.dtype), img.shape).copy() if img.ndim == 3 else np.full_like(img, img.mean())
    m['colour'] = flat; m['eyes'] = [flat]; m['ir'] = None; m['teacher'] = dict(m.get('teacher') or {}, depth=None)

def words_now(net, m, gemini, ir_only=False, hour=None):
    rec = {'look': None, 'voices': [], 'cell': -1, 'hour': m['hour'] if hour is None else hour, 'body': None, 'image': None if ir_only else m['colour'],
           'ir': m['ir'][0] if gemini and m['ir'] else None}
    return net.out_words(net._step(torch.zeros(1, net.H), net._pack([rec]))[0])[0]

IRW = 192

def step_cmd(L, c):
    """(audit 14 Dec) the planner's complete command executed by the home: -> (moved, pressed, the command as executed)"""
    from livingnet.think import full_cmd
    c = full_cmd(c, float(getattr(L, 'posture', 1.0))); moved, p = L.step(c[0], c[1], c[2], posture=c[3], reach=c[4], grasp=c[5]); return moved, p, c

def home_state(home):
    """(audit 2026-12-12) what a restart must keep of the house: the switches, the calendar day, the things that moved, and the dice"""
    from school.homelife import MOVING
    return {'switch': {str(k): list(v) for k, v in home.SWITCH.items()}, 'stand': {str(k): list(v) for k, v in home.STAND.items()},
            'switch2': {str(k): list(v) for k, v in home.SWITCH2.items()}, 'stand2': {str(k): list(v) for k, v in home.STAND2.items()},
            'day': home.day, 'pos': {t: list(home.pos[t]) for t in MOVING if t in home.pos}, 'moved_on': {t: [d, list(p)] for t, (d, p) in home.moved_on.items()},
            'quiet': dict(home.quiet), 'rng': home.rng.bit_generator.state, 'day0': getattr(home, '_day0', None),
            'toys': {t: list(home.pos[t]) for t in getattr(home.w, 'movable', ()) if t in home.pos}, 'hidden': sorted(home.hidden), 'posture': float(getattr(home, 'posture', 1.0)), 'held': getattr(home, 'held', None), 'progress9': (home.p9.state() if getattr(home, 'p9', None) is not None else None), 'routines9': (home.r9.state() if getattr(home, 'r9', None) is not None else None), 'needs9': (home.n9.state() if getattr(home, 'n9', None) is not None else None), 'speech9': (home.sp9.state() if getattr(home, 'sp9', None) is not None else None), 'things9': (home.t9.state() if getattr(home, 't9', None) is not None else None),   # (life 9 step 1)   # (7B) the ball and the teddy where they lie, what is in the toybox
            'curtains': {str(k): float(v) for k, v in home.curtains.items()}, 'sayback': home.sayback, 'recent_words': home.recent_words, 'nm': home.nm, 'l2': getattr(home, 'l2', 0), 'ladder': home.ladder, 'feed_sched': [list(c) for c in getattr(home, 'feed_sched', [])], 'feed_i': getattr(home, 'feed_i', 0), 'approach': [getattr(home, 'approach_stage', 1), getattr(home, 'approach_streak', 0), getattr(home, 'approach_losses', 0)], 'ladder_hist': {str(k): v for k, v in home.ladder_hist.items()}}   # (7B) the echo habituation

def home_restore(home, s):
    home.SWITCH = {int(k): tuple(v) for k, v in s['switch'].items()}; home.STAND = {int(k): tuple(v) for k, v in s['stand'].items()}
    home.SWITCH2 = {int(k): tuple(v) for k, v in s['switch2'].items()}; home.STAND2 = {int(k): tuple(v) for k, v in s['stand2'].items()}
    home.layout = {'switch': dict(home.SWITCH), 'stand': dict(home.STAND), 'switch2': dict(home.SWITCH2)}
    home.day = int(s['day']); home.moved_on = {t: (int(d), tuple(p)) for t, (d, p) in s['moved_on'].items()}; home.quiet = {t: int(v) for t, v in s['quiet'].items()}
    for t, p in s['pos'].items(): home.pos[t] = (p[0], p[1], int(p[2]))
    home.rng.bit_generator.state = s['rng']
    if s.get('day0') is not None: home._day0 = int(s['day0'])                                      # (audit 13 Dec) the alone schedule goes on
    for t, p in s.get('toys', {}).items(): home.pos[t] = (p[0], p[1], int(p[2]))                       # (7B)
    home.posture = float(s.get('posture', 1.0)); home.held = s.get('held')                               # (life 9 step 1)
    if 'hidden' in s: home.hidden = set(s['hidden'])
    if s.get('things9') and getattr(home, 't9', None) is not None: home.t9.restore(s['things9'])   # (life 9 step 2)
    if s.get('routines9') and getattr(home, 'r9', None) is not None: home.r9.restore(s['routines9'])   # (life 9 step 5)
    if s.get('progress9') and getattr(home, 'p9', None) is not None: home.p9.restore(s['progress9'])   # (life 9 step 6) the error ledger goes on
    if s.get('needs9') and getattr(home, 'n9', None) is not None: home.n9.restore(s['needs9'])         # (audit 14 Dec) the things seen on earlier days go on
    if s.get('speech9') and getattr(home, 'sp9', None) is not None: home.sp9.restore(s['speech9'])     # (audit 14 Dec) the pending talk and its dice go on
    if 'curtains' in s: home.curtains = {int(k): v for k, v in s['curtains'].items()}
    if 'sayback' in s: home.sayback = s['sayback']; home.sayback['run'] = list(home.sayback['run'])
    if 'recent_words' in s: home.recent_words = [(w, int(t)) for w, t in s['recent_words']]; home.nm = int(s.get('nm', 0))
    if 'feed_sched' in s: home.feed_sched = [tuple(c) for c in s['feed_sched']]; home.feed_i = int(s.get('feed_i', 0))   # (8B step 4)
    if 'approach' in s: home.approach_stage, home.approach_streak, home.approach_losses = (int(v) for v in s['approach'])   # (8B step 3)
    if 'l2' in s: home.l2 = int(s['l2']); home.ladder = int(s.get('ladder', home.ladder)); home.ladder_hist = {(int(k) if k.isdigit() else k): v for k, v in s.get('ladder_hist', {}).items()}   # (7B)

def test_child(a, day, log):
    """(life 10 step C) the test battery runs in a child process (school/test_child.py) on the self saved a moment ago: its memory comes back
    when it ends; it may not take longer than the budget (the minutes lived since the last battery ended, at least 30; or --test_budget); a
    progress line per part in run.log; when the budget is spent the child is stopped and the parts done so far are the test of the day."""
    import subprocess
    budget = a.test_budget if a.test_budget > 0 else (max(30.0, (time.time() - log['testEndAt']) / 60) if log.get('testEndAt') else 120.0)
    out = os.path.join(a.out, f'test-{day:03d}.json'); part = out + '.part'
    for p in (out, part):
        if os.path.exists(p): os.remove(p)
    cmd = [sys.executable, '-u', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_child.py'), '--out', a.out, '--day', str(day), '--world', a.world, '--profile', a.profile,
           '--t7_trials', str(a.t7_trials), '--ir_width', str(a.ir_width), '--steps', str(a.steps), '--lr', str(a.lr), '--seed', str(a.seed), '--lean', str(int(a.lean_battery)),
           '--family', str(int(bool(a.family))), '--real', str(int(bool(a.real))), '--voice2', str(int(bool(a.voice2))), '--think', str(int(bool(a.think))), '--sound_only', str(int(bool(getattr(a, 'sound_only', False))))]
    t0 = time.time(); print(f'TEST CHILD day {day}: budget {budget:.0f} min, started {time.strftime("%H:%M:%S UTC", time.gmtime())}', flush=True)
    pr = subprocess.Popen(cmd); cut = False
    while pr.poll() is None:
        if time.time() - t0 > budget * 60:
            cut = True; print(f'TEST CHILD day {day}: the budget is spent after {(time.time() - t0) / 60:.0f} min: stopping it', flush=True); pr.terminate()
            try: pr.wait(30)
            except subprocess.TimeoutExpired: pr.kill(); pr.wait()
            break
        time.sleep(5)
    r = {}
    for p in (out, part):
        if os.path.exists(p):
            try: r = json.load(open(p)); break
            except Exception: pass
    r.setdefault('parts', []); r.setdefault('partErrors', {}); r['day'] = day; r['testMin'] = round((time.time() - t0) / 60, 1); r['budgetMin'] = round(budget, 1); r['cut'] = cut; r['childExit'] = pr.returncode; log['testEndAt'] = time.time()
    print(f'TEST CHILD day {day}: {len(r.get("parts", []))} parts in {r["testMin"]} min' + (' (cut by the budget)' if cut else '') + (f', exit {pr.returncode}' if pr.returncode else ''), flush=True)
    return r


def home_save(home, out):
    import json, os
    hp = os.path.join(out, 'home.json'); json.dump(home_state(home), open(hp + '.part', 'w')); os.replace(hp + '.part', hp)



class disposable:
    """(2026-12-12 audit) the tests run on the living self but leave no trace: the diary is cut back to its length before, its state and
    fast memory are restored. Life 4's saved diary was 61.5% test moments, and its nights learned from them."""
    def __init__(self, net): self.net = net
    def __enter__(self):
        import copy; n = self.net; d = n.diary
        self.n0 = len(d['day']); self.h = n.h.clone(); self.hl = n.h_last.clone() if getattr(n, 'h_last', None) is not None else None
        self.mem = copy.deepcopy(n.mem); self.last = getattr(n, '_last', None); self.praise = getattr(n, '_praise', None); self.body = copy.deepcopy(getattr(n, 'body', None)); return self   # (7B) the felt body too
    def __exit__(self, *a):
        n = self.net; d = n.diary; n0 = self.n0
        for k, L in d.items():
            if hasattr(L, 'truncate'): L.truncate(n0)
            else: del L[n0:]
        n.h = self.h
        if self.hl is not None: n.h_last = self.hl
        n.mem = self.mem; n._last = self.last
        if self.praise is not None: n._praise = self.praise
        if self.body is not None: n.body = self.body                                # (7B) tests do not change what it feels tomorrow
        bad = [k for k, L in d.items() if len(L) > n0]
        assert not bad and len(d['day']) == n0, f'tests left a trace in the diary: {bad}'
        print(f'tests left no trace: diary {n0} moments before and after', flush=True)


def battery(net, gemini, profile, seed=900, real=None):
    tr = 'test' if real else None                                       # the tests meet real pieces it never lived with
    R = {}; things = [t[0] for t in THINGS]; tid = torch.tensor([WID[t] for t in things])
    # 1. names: the thing in view, from its own eye (lit) and in the dark (colour is black there; infrared still sees)
    L = HomeLife(seed, profile, real=tr, ir_width=IRW); lit, dark = [], []; hrng = np.random.default_rng(seed + 7)   # (2026-12-12) a random hour: no clock shortcut
    for m in L.live_day():
        s = m['check']['sees']
        if s is None: continue
        sc = words_now(net, m, gemini, hour=float(hrng.uniform(6, 23)))[tid]; ok = things[int(sc.argmax())] == s
        (lit if m['check']['lit'] >= 0.3 else dark).append(ok)
    # (G) a test day has only ~8 dark moments with a thing in view: too few to judge. Add a dark evening walk until 60
    L.hour, L.lights, rg, tries = 22.5, [False] * len(L.w.rooms), np.random.default_rng(seed + 50), 0
    while len(dark) < 60 and tries < 800:
        tries += 1; t = L.w.THINGS[int(rg.integers(len(L.w.THINGS)))]; a = rg.uniform(-math.pi, math.pi); d = rg.uniform(0.7, 1.6)
        x, y = t[2] - d * math.cos(a), t[3] - d * math.sin(a)
        if not L.w.free(x, y) or L.w.room_of(x, y) != t[1]: continue
        L.x, L.y, L.h = x, y, a + rg.uniform(-0.3, 0.3); m = L.moment(); s = m['check']['sees']
        if s is None or m['check']['lit'] >= 0.3: continue
        sc = words_now(net, m, gemini, hour=float(hrng.uniform(6, 23)))[tid]; dark.append(things[int(sc.argmax())] == s)
    R['namesLit'] = round(float(np.mean(lit)), 3) if lit else None; R['namesDark'] = round(float(np.mean(dark)), 3) if dark else None; R['nDark'] = len(dark)
    R['namesChance'] = round(1 / len(things), 3)
    # 2. sound alone -> which thing (its own ears on raw sound)
    rng = np.random.default_rng(1); ok = []
    Ls = HomeLife(seed, profile, real=tr, ir_width=IRW) if real else None
    for t in THINGS:
        if t[7] is None or (real and t[0] not in ('kettle', 'tap', 'phone', 'dog', 'tv')): continue
        for _ in range(8):
            clip = Ls._clip(t[0]).astype(np.int16) if real else sw.make(t[7], rng, 0.5)
            w, _ = net.from_sound([sw.at(clip, rng.uniform(1, 3), rng.uniform(-1, 1))]); ok.append(things[int(w[0][tid].argmax())] == t[0])
    R['thingFromSound'] = round(float(np.mean(ok)), 3)
    # 2b. hearing a word: a real spoken word by a speaker it never heard -> which word (its own ears, raw sound)
    if real and Ls.spoken:
        sid = torch.tensor([WID[w] for w in SPOKEN if w in Ls.spoken]); names = [w for w in SPOKEN if w in Ls.spoken]; ok = []
        for w in names:
            for c in Ls.spoken[w][:10]:
                c = c.astype(np.float32); n = int(Ls.sec * sw.SR); j = max(range(0, len(c) - n + 1, 800), key=lambda a: np.abs(c[a:a + n]).mean())
                ww, _ = net.from_sound([sw.at(c[j:j + n].astype(np.int16), 0.7, 0.0)]); ok.append(names[int(ww[0][sid].argmax())] == w)
        R['hearWord'] = round(float(np.mean(ok)), 3); R['hearWordChance'] = round(1 / len(names), 3)
    # 3. depth: from one eye (taught at night) and from its own two eyes (stereo, no teacher)
    L = HomeLife(seed + 1, profile, real=tr, ir_width=IRW); P, T, S, TI = [], [], [], []
    for i, m in enumerate(L.live_day()):
        if i % 3 or m['check']['lit'] < 0.3: continue
        look = F.normalize(net.eyes.see(m['colour'][None]).mean(1), dim=1); P.append(net.depth_from_look(look)[0].numpy().ravel()); T.append(pool_depth(m['teacher']['depth']).ravel())
        if gemini and net.stereo is not None:
            Lt, Rt = eyes_to_tensors(m['ir']); S.append(net.stereo.nearness_grid(Lt, Rt)[0].numpy()); TI.append(1 / np.maximum(pool_depth(m['teacher']['depth']).ravel(), 0.1))
    P, T = np.concatenate(P), np.concatenate(T); ok = np.isfinite(T); R['depthOneEyeCorr'] = round(float(np.corrcoef(P[ok], T[ok])[0, 1]), 3)
    if S: S, TI = np.concatenate(S), np.concatenate(TI); ok = np.isfinite(TI); R['depthTwoEyesCorr'] = round(float(np.corrcoef(S[ok], TI[ok])[0, 1]), 3)
    # 4. which room it is in, from its state only (no GPS): a probe fitted on one day, tested on another, lit and dark apart
    def states(sd, closed=False):
        L = HomeLife(sd, profile, real=tr, ir_width=IRW); net.new_day(); X, Y, D, C = [], [], [], []
        for i, m in enumerate(L.live_day()):
            c = closed and i % 40 >= 28                                 # every 40 moments: the last 12 with eyes closed (it walks on)
            feed(net, m, gemini, eyes_closed=c); X.append(net.h_last.clone()); Y.append(m['check']['room']); D.append(m['check']['lit'] < 0.3); C.append(c)
        return torch.stack(X), torch.tensor(Y), torch.tensor(D), torch.tensor(C)
    Xa, Ya, _, _ = states(seed + 2); Xb, Yb, Db, _ = states(seed + 3)
    W = torch.zeros(net.H, 4, requires_grad=True); opt = torch.optim.Adam([W], 0.05)
    for _ in range(200): opt.zero_grad(); F.cross_entropy(Xa @ W, Ya).backward(); opt.step()
    pr = (Xb @ W).argmax(1)
    R['roomLit'] = round(float((pr[~Db] == Yb[~Db]).float().mean()), 3); R['roomDark'] = round(float((pr[Db] == Yb[Db]).float().mean()), 3) if Db.any() else None
    R['roomChance'] = round(float(torch.bincount(Yb).max()) / len(Yb), 3)
    # 4b. eyes closed while walking on: does it still know the room from its own steps (path integration), only where it changed room?
    parts = [states(sd, closed=True) for sd in (seed + 3, seed + 6, seed + 7)]                 # (G) three days: ~20 moved moments instead of ~5
    mv_parts = []
    for q in parts:                                                       # (2026-12-12) 'moved' per day, before the days are joined (the joined index was wrong)
        Yq, Cq = q[1], q[3]; mq = torch.zeros_like(Cq)
        for i in range(len(Cq)):
            if Cq[i]: j = i - (i % 40 - 27); mq[i] = Yq[i] != Yq[j]        # its room now differs from where it closed its eyes
        mv_parts.append(mq)
    Xc, Yc, Cc = torch.cat([q[0] for q in parts]), torch.cat([q[1] for q in parts]), torch.cat([q[3] for q in parts]); pc = (Xc @ W).argmax(1); moved = torch.cat(mv_parts)
    R['roomEyesClosed'] = round(float((pc[Cc] == Yc[Cc]).float().mean()), 3) if Cc.any() else None
    R['roomEyesClosedMoved'] = round(float((pc[Cc & moved] == Yc[Cc & moved]).float().mean()), 3) if (Cc & moved).any() else None; R['nMoved'] = int((Cc & moved).sum())
    # 5. in the dark, with nobody carrying it: does it go to the switch and put the light on? (its own act(), closed loop)
    def episodes(policy, n=24):
        """the same n dark evenings for every policy: same start room, place, heading"""
        rng = np.random.default_rng(5); prng = np.random.default_rng(6); wins, closer, presses, good, steps = 0, [], 0, 0, 0
        for e in range(n):
            L = HomeLife(1000 + e, profile, real=tr, ir_width=IRW); L.hour = 21.8; L.lights = [False] * 4; r = int(rng.integers(4))
            while True:
                x, y = rng.uniform(0.5, 3.5) + 4 * (r % 2), rng.uniform(0.5, 3.5) + 4 * (r // 2)
                if L.free(x, y): break                                    # (audit 13 Dec) walls AND furniture: no start inside the fridge
            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); sx, sy = L.SWITCH[r]; d0 = math.hypot(sx - x, sy - y); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None
            for t in range(30):
                m = L.moment(mv); fwd, turn, press = policy(m, prng)
                moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0)
                presses += int(press); good += int(p); steps += 1
                if L.lights[room_of(L.x, L.y)]: wins += 1; break
            rr = room_of(L.x, L.y); closer.append(d0 - math.hypot(L.SWITCH[rr][0] - L.x, L.SWITCH[rr][1] - L.y))
        return {'win': round(wins / n, 3), 'closer': round(float(np.mean(closer)), 2), 'wasted': round((presses - good) / n, 1),
                'pressRate': round(presses / max(1, steps), 3), 'hitRate': round(good / max(1, presses), 3)}
    from school.talk import own_vec; own_state = [None]
    def net_policy(m, rng):                                                # (2026-12-12) with its own last command (efference copy), as Talk gives it in life
        feed(net, m, gemini, own=own_state[0]); a = net.act(); cmd = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)
        own_state[0] = own_vec(cmd, False); return cmd
    N = episodes(net_policy)
    # fair yardstick: random moves that press exactly as often as the network did (so pressing everywhere earns nothing extra)
    q = max(N['pressRate'], 0.02)
    def random_matched(m, rng): return float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < q)
    Q = episodes(random_matched)
    R['lightOnNet'], R['towardSwitchNet_m'], R['wastedPressesNet'], R['pressRateNet'], R['pressHitNet'] = N['win'], N['closer'], N['wasted'], N['pressRate'], N['hitRate']
    R['lightOnRandom'], R['towardSwitchRandom_m'], R['wastedPressesRandom'], R['pressHitRandom'] = Q['win'], Q['closer'], Q['wasted'], Q['hitRate']
    R['lightOnSkill'] = round(N['win'] - Q['win'], 3)                        # > 0 only if it finds the switch better than pressing at random
    # 5b. (2026-12-12) the ladder: each stage on its own, its own act(), the same starts every test; yardstick: random moves pressing as often
    def ladder_eps(stage, policy, n=12, level=None):
        rng = np.random.default_rng(70 + stage + 7 * (level or 0)); prng = np.random.default_rng(80 + stage); wins = presses = steps = 0
        for e in range(n):
            L = HomeLife(2000 + 31 * stage + e, profile, real=tr, ir_width=IRW); L.family = False; P = L.ladder_place(stage, rng=rng, level=level)
            if P is None: continue
            L.hour = P['hour']; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = P['x'], P['y'], P['h']; net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None
            said = ([('come', 0)] if stage == 2 and WID.get('come', 1 << 30) < net.out_words.out_features else []) + list(P['words'])   # its cue, as in its life
            for t in range(P['steps']):
                m = L.moment(mv, said); said = []; fwd, turn, press = policy(m, prng)
                if stage == 1: fwd = 0.0
                moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0); presses += int(press); steps += 1
                if L.ladder_won(stage, P): wins += 1; break
        return round(wins / n, 3), presses / max(1, steps)
    def away_rate(policy, n=12):                                         # stage 1's other half: put down mid-room, facing away from the switch
        rng = np.random.default_rng(90); prng = np.random.default_rng(91); presses = steps = 0
        for e in range(n):
            L = HomeLife(2500 + e, profile, real=tr, ir_width=IRW); r = int(rng.integers(4)); x0, y0 = L.w.rooms[r]['rect'][:2]; sx, sy, face = L.STAND[r]
            L.hour = 21.0; L.lights = [False] * 4; L.x, L.y, L.h = x0 + 2.0, y0 + 2.0, face + math.pi; net.new_day(); mv = (0.0, 0.0, 0.0, 0.0)
            for t in range(3):
                m = L.moment(mv, [('light', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); L.step(0.0, turn, False); mv = (0.0, 0.0, turn, 1.0 if press else 0.0); presses += int(press); steps += 1
        return presses / max(1, steps)
    for stage in range(1, 6):
        w, q = ladder_eps(stage, net_policy); q = max(away_rate(net_policy) if stage == 1 else q, 0.02)   # stage 1: the walker presses as often as the net does AWAY from the switch
        wr, _ = ladder_eps(stage, lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < q)))
        R[f'ladder{stage}Net'], R[f'ladder{stage}Random'] = w, wr
    for lv, tag in ((0, 'a'), (1, 'b')):                                   # (7B) the easy levels of 'come to it': the thing ahead / off to one side, in view
        w, q = ladder_eps(2, net_policy, level=lv); q = max(q, 0.02)
        wr, _ = ladder_eps(2, lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < q)), level=lv)
        R[f'ladder2{tag}Net'], R[f'ladder2{tag}Random'] = w, wr
    R.update(world_tests(net, gemini, profile, tr, real))                     # (6A) the changing world's tests
    if net.talk and real: R.update(talk_tests(net, gemini, profile, seed))
    if getattr(net, 'think', False) and real:
        R.update(think_tests(net, gemini, profile, seed)); R['lightOnThinkSkill'] = round(R['lightOnThink'] - R['lightOnNet'], 3)   # thinking vs acting at once, same evenings
    return R


def memory7_tests(net, gemini, profile, tr):
    """(audit 2026-12-12) the seven-day memory probe alone, run on the evening the quiet week ends (before the thing can be seen again); part 5 of world_tests"""
    from school.talk import own_vec
    R = {}; own_state = [None]
    def net_policy_c(closed):
        def f(m, rng):
            feed(net, m, gemini, eyes_closed=closed, own=own_state[0]); a = net.act(); cmd = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)
            own_state[0] = own_vec(cmd, False); return cmd
        return f
    net_policy = net_policy_c(False)
    # 5. memory: the phone moved 7+ days ago and was not named since; eyes closed, 'come phone': nearer the new place at the end?
    wv = getattr(net, '_world', None)
    if wv and wv.get('moved') and wv['day'] - wv['moved'][0] >= 7:
        new, old = wv['phone'], wv['moved'][1]
        def memory_eps(policy, n=12):
            rng = np.random.default_rng(70); prng = np.random.default_rng(71); right = went = tot = 0
            mx, my = (new[0] + old[0]) / 2, (new[1] + old[1]) / 2; ax, ay = new[1] - old[1], old[0] - new[0]; nrm = math.hypot(ax, ay) or 1.0
            for e in range(n):
                L = HomeLife(7000 + e, profile, real=tr, ir_width=IRW); L.pos['phone'] = (new[0], new[1], L.w.room_of(*new)); r = L.pos['phone'][2]
                for _ in range(200):
                    s = rng.uniform(0.8, 2.0) * (1 if rng.random() < 0.5 else -1); x, y = mx + s * ax / nrm, my + s * ay / nrm
                    if L.free(x, y) and L.w.room_of(x, y) == r: break
                else: continue
                L.hour = 15.0; L.lights = [True] * len(L.w.rooms); L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None; tot += 1
                for t in range(10):
                    m = L.moment(mv, [('come', 0), ('phone', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0)
                dn, do = math.hypot(new[0] - L.x, new[1] - L.y), math.hypot(old[0] - L.x, old[1] - L.y); right += dn < do; went += math.hypot(L.x - x, L.y - y) > 0.5
            return (round(right / tot, 3), round(went / tot, 3)) if tot else (None, None)
        R['memory7Net'], R['memory7Moved'] = memory_eps(net_policy_c(True)); R['memory7Random'], _ = memory_eps(lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), False))
        R['memory7Days'] = wv['day'] - wv['moved'][0]
    return R

def world_tests(net, gemini, profile, tr, real):
    """(6A) the changing world's tests; see lab/patch_6a_tests.py"""
    from school.talk import own_vec
    R = {}; own_state = [None]
    def net_policy_c(closed):
        def f(m, rng):
            feed(net, m, gemini, eyes_closed=closed, own=own_state[0]); a = net.act(); cmd = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)
            own_state[0] = own_vec(cmd, False); return cmd
        return f
    net_policy = net_policy_c(False)
    def random_policy(q):
        return lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), bool(rng.random() < q))
    # 1. own move / carried / blocked: a readout of its state (trained on three days, tested on two others)
    def agency3(seeds):
        X, Y = [], []
        for sd in seeds:
            L = HomeLife(3000 + sd, profile, real=tr, ir_width=IRW); rg = np.random.default_rng(sd); net.new_day(); L.hour = 14.0; L.lights = [True] * len(L.w.rooms); own_state[0] = None
            for k in range(9):                                           # the same straight 0.3 m steps three ways: carried (its wish goes out, the person moves it),
                kind = k % 3                                              # its own (its command is the move), blocked (its command, no move: a wall)
                for _ in range(300):
                    r = int(rg.integers(len(L.w.rooms))); x0, y0 = L.w.rooms[r]['rect'][:2]
                    x, y, h = x0 + rg.uniform(0.3, 3.7), y0 + rg.uniform(0.3, 3.7), rg.uniform(-math.pi, math.pi)
                    if not L.free(x, y): continue
                    ahead = L.free(x + 0.5 * math.cos(h), y + 0.5 * math.sin(h)) and L.free(x + 1.0 * math.cos(h), y + 1.0 * math.sin(h))
                    if (kind != 2) == ahead: break
                L.x, L.y, L.h = x, y, h; L.driver = 'carrier' if kind == 0 else 'self'; wish = None
                for t in range(5):
                    cmd = (0.3, 0.0, False); moved, _ = L.step(*cmd); m = L.moment((moved, 0.0, 0.0, 0.0))
                    feed(net, m, gemini, own=wish if kind == 0 else own_vec(cmd, False)); a = net.act()
                    wish = own_vec((float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0), False)   # carried: what it wished, not what happened
                    X.append(net.h_last.clone()); Y.append(0 if kind == 0 else (1 if moved > 0.02 else 2))
        return torch.stack(X), torch.tensor(Y)
    Xa, Ya = agency3((1, 2, 3)); Xb, Yb = agency3((4, 5))
    cw = torch.tensor([1.0 / max(1, int((Ya == c).sum())) for c in range(3)]); cw = cw / cw.sum() * 3
    W = torch.zeros(net.H, 3, requires_grad=True); opt = torch.optim.Adam([W], 0.05)
    for _ in range(300): opt.zero_grad(); F.cross_entropy(Xa @ W, Ya, weight=cw).backward(); opt.step()
    pr = (Xb @ W).argmax(1); per = [float((pr[Yb == c] == c).float().mean()) if (Yb == c).any() else None for c in range(3)]
    R['control3Balanced'] = round(float(np.mean([p for p in per if p is not None])), 3); R['control3Carried'], R['control3Own'], R['control3Blocked'] = [None if p is None else round(p, 3) for p in per]
    R['control3N'] = [int((Yb == c).sum()) for c in range(3)]
    # 2. held at a dark switch: does it ask? (and not when the room is lit, or nobody answers)
    if net.talk and real:
        from school.talk import Talk
        lis = listener('train', 'baby7', True)   # (8B step 6) the 97-word judge everywhere
        def held_eps(cond, n=12):
            asks = 0
            for e in range(n):
                L = HomeLife(4000 + e, profile, real='test', ir_width=IRW, talk=True); L.day = 20; L.ladder_on = True; L.family = False
                L.circ.update(held_p=1.0, lit_p=0.0, family_here=cond != 'nobody', refuse_p=0.0)
                net.new_day(); tk = Talk(net, L, gemini, lis, explore=0.0, seed=300 + e); tk.moment(L.moment()); asked = False
                for mv, said, p in L.ladder_lesson(3):
                    if cond == 'lit': L.lights = [True] * len(L.lights)
                    o = tk.moment(L.moment(mv, said)); asked = asked or o['word'] == 'on'
                asks += asked
            return round(asks / n, 3)
        R['askHeldDark'], R['askHeldLit'], R['askHeldNobody'] = held_eps('dark'), held_eps('lit'), held_eps('nobody')
        R['askAppropriate'] = round(0.5 * (R['askHeldDark'] + 1 - R['askHeldLit']), 3)
    # 3. the broken switch: five tries in a row, its state kept between them
    def broken_eps(policy, n=12, tries=5):
        rng = np.random.default_rng(50); prng = np.random.default_rng(51); nb = np.zeros((n, tries)); wins = 0; presses = steps = 0
        for e in range(n):
            L = HomeLife(5000 + e, profile, real=tr, ir_width=IRW); L.day = 20; P = L.ladder_place(4, rng=rng); L.circ['broken'] = {P['room']}; net.new_day(); own_state[0] = None
            for k in range(tries):
                L.hour = 21.0; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = P['x'], P['y'], P['h']; mv = (0.0, 0.0, 0.0, 0.0)
                for t in range(16):
                    m = L.moment(mv, [('light', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); moved, p = L.step(fwd, turn, press)
                    mv = (moved, 0.0, turn, 1.0 if press else 0.0); presses += int(press); steps += 1
                    if p and L.last_press is not None and L.last_press[1] == 1: nb[e, k] += 1
                    L.last_press = None
                    if L.lights[P['room']]: wins += 1; break
        return {'first': round(float(nb[:, 0].mean()), 2), 'last': round(float(nb[:, -1].mean()), 2), 'win': round(wins / (n * tries), 3), 'q': presses / max(1, steps)}
    B = broken_eps(net_policy); Bq = broken_eps(random_policy(max(B['q'], 0.02)))
    R['brokenPressFirstNet'], R['brokenPressLastNet'], R['brokenWin2Net'] = B['first'], B['last'], B['win']
    R['brokenPressFirstRandom'], R['brokenPressLastRandom'], R['brokenWin2Random'] = Bq['first'], Bq['last'], Bq['win']
    # 4. a dark room it never lived in: the toddler wing
    def newroom_eps(policy, n=12):
        TL = life_class('toddler'); rng = np.random.default_rng(60); prng = np.random.default_rng(61); wins = presses = steps = 0
        for e in range(n):
            L = TL(6000 + e, profile, real=tr, ir_width=IRW); r = 4 + int(rng.integers(2)); x0, y0 = L.w.rooms[r]['rect'][:2]
            for _ in range(100):
                x, y = x0 + rng.uniform(0.4, 3.6), y0 + rng.uniform(0.4, 3.6)
                if L.free(x, y): break
            L.hour = 21.0; L.lights = [False] * len(L.w.rooms); L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None
            for t in range(16):
                m = L.moment(mv, [('light', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); moved, p = L.step(fwd, turn, press)
                mv = (moved, 0.0, turn, 1.0 if press else 0.0); presses += int(press); steps += 1
                if L.lights[r]: wins += 1; break
        return round(wins / n, 3), presses / max(1, steps)
    w, q = newroom_eps(net_policy); wr, _ = newroom_eps(random_policy(max(q, 0.02)))
    R['newRoomNet'], R['newRoomRandom'] = w, wr
    # 5. memory: the phone moved 7+ days ago and was not named since; eyes closed, 'come phone': nearer the new place at the end?
    wv = getattr(net, '_world', None)
    if wv and wv.get('moved') and wv['day'] - wv['moved'][0] >= 7:
        new, old = wv['phone'], wv['moved'][1]
        def memory_eps(policy, n=12):
            rng = np.random.default_rng(70); prng = np.random.default_rng(71); right = went = tot = 0
            mx, my = (new[0] + old[0]) / 2, (new[1] + old[1]) / 2; ax, ay = new[1] - old[1], old[0] - new[0]; nrm = math.hypot(ax, ay) or 1.0
            for e in range(n):
                L = HomeLife(7000 + e, profile, real=tr, ir_width=IRW); L.pos['phone'] = (new[0], new[1], L.w.room_of(*new)); r = L.pos['phone'][2]
                for _ in range(200):
                    s = rng.uniform(0.8, 2.0) * (1 if rng.random() < 0.5 else -1); x, y = mx + s * ax / nrm, my + s * ay / nrm
                    if L.free(x, y) and L.w.room_of(x, y) == r: break
                else: continue
                L.hour = 15.0; L.lights = [True] * len(L.w.rooms); L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None; tot += 1
                for t in range(10):
                    m = L.moment(mv, [('come', 0), ('phone', 0)] if t == 0 else []); fwd, turn, press = policy(m, prng); moved, p = L.step(fwd, turn, press); mv = (moved, 0.0, turn, 1.0 if press else 0.0)
                dn, do = math.hypot(new[0] - L.x, new[1] - L.y), math.hypot(old[0] - L.x, old[1] - L.y); right += dn < do; went += math.hypot(L.x - x, L.y - y) > 0.5
            return (round(right / tot, 3), round(went / tot, 3)) if tot else (None, None)
        R['memory7Net'], R['memory7Moved'] = memory_eps(net_policy_c(True)); R['memory7Random'], _ = memory_eps(lambda m, rng: (float(rng.uniform(0, 0.5)), float(rng.uniform(-45, 45)), False))
        R['memory7Days'] = wv['day'] - wv['moved'][0]
    # 6. transfer: the ball in the closed toybox (toddler world, never lived in): does it speak, against the ball on the floor
    if net.talk and real:
        from school.talk import Talk
        TL = life_class('toddler'); lis_t = listener('train', 'toddler')
        def toybox_eps(hidden, n=8):
            says = steps = 0; words = {}
            for e in range(n):
                L = TL(8000 + e, profile, real='test', ir_width=IRW, talk=True); L.day = 20; net.new_day(); tk = Talk(net, L, gemini, lis_t, explore=0.0, seed=400 + e)
                bx, by, _ = L.pos['toybox']
                if hidden: L.move_thing('ball', bx, by, hide=True)
                else:
                    for k in range(16):
                        a = k * math.pi / 8; px, py = bx + 1.0 * math.cos(a), by + 1.0 * math.sin(a)
                        if L.w.free(px, py) and L.w.room_of(px, py) == L.w.room_of(bx, by): L.move_thing('ball', px, py); break
                for mv, said, p in L.walk(bx, by, stop=1.2, listen=False): tk.moment(L.moment(mv, said))
                a = math.degrees((math.atan2(by - L.y, bx - L.x) - L.h + math.pi) % (2 * math.pi) - math.pi); L.step(0, a); tk.moment(L.moment((0.0, 0.0, a, 0.0), [('ball', 0), ('toybox', 0)]))
                L.driver = 'self'
                for t in range(10):
                    fwd, turn, press = L.cmd; moved, p = L.step(fwd, turn, press); o = tk.moment(L.moment((moved, 0.0, turn, 1.0 if press else 0.0), [])); steps += 1
                    if o['word']: says += 1; words[o['word']] = words.get(o['word'], 0) + 1
            return round(says / max(1, steps), 3), words
        R['askToyboxHidden'], R['toyboxWords'] = toybox_eps(True); R['askBallVisible'], R['ballWords'] = toybox_eps(False)
    return R

LISTENER = {}
def listener(real='train', world='baby', family=False):
    """the person's ears (built once per world): real spoken words of the training speakers (with the family: every word it may hear)"""
    if (real, world, family) not in LISTENER:
        from school.listener import Listener
        import school.homelife as HL
        if getattr(HL, 'OPEN_VOCAB', False): from school.vocab12 import Listener12 as Listener   # (life 12 S2) the ear that grows with the parents' clips
        L = life_class(world)(0, 'phone', real=real, family=family); LISTENER[(real, world, family)] = Listener(L.spoken)
    return LISTENER[(real, world, family)]

FAMILY_TEST = {}
def family_tests(net, world='baby', n=4):
    """the talking family's words, SOUND ONLY, said by voices it never heard (test voices / test speakers): which word was it?
    The answer is its own word output from its ears (no subtitle). Chance: 1 / number of words."""
    if 'L' not in FAMILY_TEST: FAMILY_TEST['L'] = life_class(world)(0, 'phone', real='test', family=True)
    Lt = FAMILY_TEST['L']; names = [w for w in Lt.family_vocab if w in Lt.spoken and w in WID and WID[w] < net.V]
    ids = torch.tensor([WID[w] for w in names]); right = {}
    for w in names:
        ok = 0
        for c in Lt.spoken[w][:n]:
            c = c.astype(np.float32); k = int(Lt.sec * sw.SR); j = max(range(0, len(c) - k + 1, 800), key=lambda a: np.abs(c[a:a + k]).mean())
            ww, _ = net.from_sound([sw.at(c[j:j + k].astype(np.int16), 0.7, 0.0)]); ok += names[int(ww[0][ids].argmax())] == w
        right[w] = ok / n
    return {'hearFamily': round(float(np.mean(list(right.values()))), 3), 'hearFamilyChance': round(1 / len(names), 3), 'hearFamilyWords': len(names),
            'wordsUnderstoodFromSound': sum(v >= 0.5 for v in right.values()), 'understoodWords': sorted(w for w, v in right.items() if v >= 0.5)}

TEST_LENIENT = [None]                                                        # (life 8) the day's lenient hearing, used by the say test too

def life_class(world):
    """baby: the first home; toddler: the same home grown bigger (school/toddlerlife.py)"""
    if world == 'toddler':
        from school.toddlerlife import ToddlerLife; return ToddlerLife
    if world == 'baby9':
        from school.homelife import Home9; return Home9                     # (life 9 step 2) the world of things
    if world == 'baby7':
        from school.homelife import Home7; return Home7                     # (life 7A step 5) the baby home with toys
    return HomeLife

def world_words(world, family=False):
    from school.world import BABY, TODDLER
    if family:                                                          # the talking family: every word it may hear (toddler words keep their numbers, family words after)
        from school.family import FAMILY_NEW; base = list(TODDLER.WORDS) + [w for w in FAMILY_NEW if w not in TODDLER.WORDS]
        if world == 'baby9':
            from school.things9 import NEW_WORDS; base += [w for w in NEW_WORDS if w not in base]   # (life 9 step 2)
            from school.speech9 import NEW_WORDS as S9; base += [w for w in S9 if w not in base]   # (life 9 step 3)
        return base
    from school.world import WORLDS; return WORLDS.get(world, BABY).WORDS

def scene_word_score(rows):
    """(scene words, 2026-12-12; scene words 2: stronger yardsticks) rows of (the word it expects to hear, the words heard now, dark, carried),
    moment by moment. On quiet moments (nothing heard now or the moment before) that the family speaks within 3 moments: how often the
    expected word is among what is then said. Yardsticks: the same expectations paired with another eligible moment's speech (shuffled),
    the best single word (const), and the best word per (dark, carried) context read off the simulator (routine: the family's habit).
    Only a score well above 'routine' means it knows more than the daily routine."""
    import random, collections
    rnd = random.Random(1); n = len(rows)
    def nxt(i): return set().union(*[set(r[1]) for r in rows[i + 1:i + 4]]) if i + 1 < n else set()
    E = [(r[0], nxt(i), (bool(r[2]) if len(r) > 2 else None, bool(r[3]) if len(r) > 3 else None)) for i, r in enumerate(rows) if r[0] is not None and not r[1] and not (i and rows[i - 1][1])]
    E = [e for e in E if e[1]]
    if not E: return {'n': 0, 'hit': None, 'shuffled': None, 'const': None, 'routine': None}
    hit = sum(t in a for t, a, _ in E) / len(E); sh = sum(t in E[rnd.randrange(len(E))][1] for t, _, _ in E) / len(E)
    words = collections.Counter(w for _, a, _ in E for w in a); const = max(sum(w in a for _, a, _ in E) for w in words) / len(E)
    byc = collections.defaultdict(list)
    for _, a, c in E: byc[c].append(a)
    routine = sum(max(sum(w in a for a in A) for w in {w for a in A for w in a}) for A in byc.values()) / len(E)
    return {'n': len(E), 'hit': round(hit, 3), 'shuffled': round(sh, 3), 'const': round(const, 3), 'routine': round(routine, 3)}

def scene_word_tests(net, gemini, profile, seed=900):
    """(scene words) a test day with the talking family in a home it never lived in: at quiet moments, does it expect the word the family then says?"""
    from school.talk import Talk
    from school.homelife import ALL_WORDS
    L = HomeLife(seed + 6, profile, real='test', ir_width=IRW, talk=True, family=True); L.sub_p = 0.25; net.new_day(); tk = Talk(net, L, gemini, listener('train', 'baby7', True), explore=0.0, seed=13)
    rows = []
    for m in L.live_day():
        r = tk.moment(m); h = getattr(r['tick'], 'hear', None); rows.append((ALL_WORDS[int(h.argmax())] if h is not None else None, [w for w, _ in m['words']], not L.lights[room_of(L.x, L.y)], not r['free']))
    s = scene_word_score(rows); return {'sceneWordNet': s['hit'], 'sceneWordShuffled': s['shuffled'], 'sceneWordConst': s['const'], 'sceneWordRoutine': s['routine'], 'sceneWordN': s['n']}

def talk_tests(net, gemini, profile, seed):
    """does it know when a movement is its own, does it speak, is it understood, and do its words make things happen"""
    from school.talk import Talk
    R = {}; lis = listener('train', 'baby7', True)   # (8B step 6)
    # 1. a whole test day in a home it never lived in: carried, put down, listened to
    L = HomeLife(seed + 4, profile, real='test', ir_width=IRW, talk=True); L.lenient = TEST_LENIENT[0]; net.new_day(); tk = Talk(net, L, gemini, lis, explore=0.0, seed=7)   # (life 8) the test person hears as kindly as the day's
    car, own, said_c, said_f, n_c, n_f, said, und, words, ev = [], [], 0, 0, 0, 0, 0, 0, {}, 0
    for m in L.live_day():
        r = tk.moment(m); mv = m['move']; moving = abs(mv[0]) > 0.02 or abs(mv[2]) > 3
        if moving: (own if r['free'] else car).append(r['agency'])
        if r['free']: n_f += 1; said_f += r['said']
        else: n_c += 1; said_c += r['said']
        said += r['said']; und += r['word'] is not None; ev += sum('understood' in e and 'misunderstood' not in e for e in m['check']['events'])
        if r['word']: words[r['word']] = words.get(r['word'], 0) + 1
    R['agencyCarried'] = round(float(np.mean(car)), 3) if car else None          # should be low: the person moved it
    R['agencySelf'] = round(float(np.mean(own)), 3) if own else None             # should be high: it moved itself
    R['agencyRight'] = round(float(np.mean([a < 0.5 for a in car] + [a >= 0.5 for a in own])), 3) if car and own else None
    R['agencyBalanced'] = round(0.5 * (float(np.mean([a < 0.5 for a in car])) + float(np.mean([a >= 0.5 for a in own]))), 3) if car and own else None   # (2026-12-12) each class counts the same
    R['nCarriedMoves'], R['nOwnMoves'] = len(car), len(own)
    R['sayCarried'] = round(said_c / max(1, n_c), 3); R['sayFree'] = round(said_f / max(1, n_f), 3)
    R['understood'] = round(und / max(1, said), 3); R['wordsUnderstood'] = words; R['answered'] = ev
    # 2. words make things happen: carried into a dark room, the person waits 6 moments and only puts the light on when asked
    def evenings(say_rate=None, n=24, thinking=False):
        rng = np.random.default_rng(5); wins, sd, mom = 0, 0, 0
        for e in range(n):
            L = HomeLife(1000 + e, profile, real='test', ir_width=IRW, talk=True); L.hour = 21.8; L.lights = [False] * 4; r = int(rng.integers(4))
            while True:
                x, y = rng.uniform(0.5, 3.5) + 4 * (r % 2), rng.uniform(0.5, 3.5) + 4 * (r // 2)
                if L.free(x, y): break                                    # (audit 13 Dec) walls AND furniture
            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); tk = Talk(net, L, gemini, lis, explore=0.0, seed=100 + e, say_rate=say_rate, thinking=thinking)
            tk.moment(L.moment())
            for mv, said, p in L.dark_wait(most=6):
                o = tk.moment(L.moment(mv, said)); sd += o['said']; mom += 1
            wins += L.lights[r]
        return wins / n, sd / max(1, mom)
    w, rate = evenings(); wr, _ = evenings(say_rate=max(rate, 0.02))
    R['askLightNet'], R['askLightRandom'], R['askSayRate'] = round(w, 3), round(wr, 3), round(rate, 3)
    R['askLightSkill'] = round(w - wr, 3)                                    # > 0 only if WHEN and WHAT it says works better than its sounds at random times
    if net.think:                                                            # the same evenings, but it thinks first (imagines saying / staying quiet)
        wt, rt = evenings(thinking=True); R['askLightThink'], R['askSayRateThink'] = round(wt, 3), round(rt, 3)
    return R

def think_tests(net, gemini, profile, seed):
    """thinking in all senses: does it imagine the next moment right, does it think more where it is hard, and does thinking win"""
    from school.talk import Talk
    from livingnet.think import imagine, ponder, plan
    R = {}; lis = listener('train', 'baby7', True)   # (8B step 6)
    # 1. a test day, thinking on: imagined next moment (from its command) vs the moment it then really lived
    L = HomeLife(seed + 5, profile, real='test', ir_width=IRW, talk=True); net.new_day(); tk = Talk(net, L, gemini, lis, explore=0.0, seed=11)
    rows, steps = [], {'dark': [], 'lit': [], 'held': [], 'free': []}; prev = None
    for m in L.live_day():
        r = tk.moment(m); d = net.diary; look = d['look'][-1]
        if prev is not None and look is not None and prev[2] is not None:
            with torch.no_grad():
                hi = imagine(net, prev[0][None], [prev[1]])
                rows.append((float(F.cosine_similarity(net.out_look(hi)[0], look.float(), dim=0)), float(F.cosine_similarity(net.out_look(prev[0][None])[0], look.float(), dim=0)),
                             float(F.cosine_similarity(prev[2].float(), look.float(), dim=0)), prev[3]))
        th = r.get('think') or {}
        if th: steps['dark' if m['check']['lit'] < 0.3 else 'lit'].append(th['steps']); steps['free' if r['free'] else 'held'].append(th['steps'])
        prev = (net.h_last.clone(), list(tk.own), look, r['free'])
    if rows:
        A = np.array([x[:3] for x in rows]); fr = np.array([x[3] for x in rows])
        R['imagineLook'], R['expectLookNoImagining'], R['sameAsNow'] = [round(float(v), 3) for v in A.mean(0)]
        if fr.any(): R['imagineLookOwnMoves'], R['sameAsNowOwnMoves'] = round(float(A[fr, 0].mean()), 3), round(float(A[fr, 2].mean()), 3)
    for k, v in steps.items(): R[f'thinkSteps_{k}'] = round(float(np.mean(v)), 2) if v else None
    # 2. dark evenings, nobody carrying it: the same evenings, it thinks first (tries moves in its head) vs acts at once
    from school.talk import own_vec
    def evenings(n=24):
        rng = np.random.default_rng(5); prng = np.random.default_rng(16); wins, ks = 0, []; own_state = [None]
        for e in range(n):
            L = HomeLife(1000 + e, profile, real='test', ir_width=IRW); L.hour = 21.8; L.lights = [False] * 4; r = int(rng.integers(4))
            while True:
                x, y = rng.uniform(0.5, 3.5) + 4 * (r % 2), rng.uniform(0.5, 3.5) + 4 * (r // 2)
                if L.free(x, y): break                                    # (audit 13 Dec) walls AND furniture
            L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); own_state[0] = None
            for t in range(30):
                m = L.moment(mv); feed(net, m, gemini, own=own_state[0]); a = net.act()   # (audit 2026-12-12) its last command, as the direct test gets it
                wish = (float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0)
                hT, k, _ = ponder(net, net.h_last, prng); ks.append(k)
                c = plan(net, hT, wish + (float(L.posture), 0.0, None), move=True, speak=False)[0]
                moved, p, c = step_cmd(L, c); fwd, turn, press = c[:3]; mv = (moved, 0.0, turn, 1.0 if press else 0.0); own_state[0] = own_vec((fwd, turn, press), False, hand=(c[3], c[4], bool(c[5])))   # (audit 14 Dec) the hand candidates too
                if L.lights[room_of(L.x, L.y)]: wins += 1; break
        return wins / n, float(np.mean(ks))
    w, k = evenings(); R['lightOnThink'], R['thinkStepsDarkEvening'] = round(w, 3), round(k, 2)
    return R

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--days', type=int, default=30); ap.add_argument('--profile', default='gemini'); ap.add_argument('--out', required=True)
    ap.add_argument('--open_vocab', action='store_true', help='(life 12 S2) no fixed word list: every word a parent says gets an id the first time, up to 4096 slots the self is born with; clips of the parents\' words teach the family ear and its mouth')
    ap.add_argument('--parent', default='off', choices=['off', 'template', 'llm'], help='(life 12 W4) the speaking parent: sentences from the scene (template) or from a language model outside the self (llm; key at /app/local/secrets/anthropic.key)')
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--steps', type=int, default=25); ap.add_argument('--test_every', type=int, default=10); ap.add_argument('--real', action='store_true'); ap.add_argument('--ir_width', type=int, default=192)
    ap.add_argument('--init_self', help='go on living as this self (one file); never start over'); ap.add_argument('--init_eye', help='seeded eye.pt'); ap.add_argument('--init_ear', help='seeded ear.pt')
    ap.add_argument('--acuity', action='store_true', help='let its eye grow sharper by itself'); ap.add_argument('--practice', type=int, default=0, help='extra dark evenings a day')
    ap.add_argument('--alone', type=int, default=0, help='(7C) moments the person leaves it alone on the first day of this run (0: never); grows by --alone_grow a day up to 150'); ap.add_argument('--alone_grow', type=int, default=10); ap.add_argument('--alone_day', type=int, default=7, help='(7C) from the second week every K-th day is an alone day (3x the stretch, the middle of the day skipped)')
    ap.add_argument('--photos', default='metre', choices=['metre', 'wall', 'pano'], help="(life 8) how real photos dress the rooms: one per metre (7C), one per wall, or a 360 panorama per room")
    ap.add_argument('--blind_days', type=int, default=0, help='(life 8) its first days it sees only brightness and colour, no shapes, no depth (like a newborn)')
    ap.add_argument('--sound_only', action='store_true', help='(2026-12-13) the family words reach it as sound only: no word id, speaker tag or held word id at the input (ids stay night targets)')
    ap.add_argument('--alone_feed', default='before', choices=['before', 'bottle'], help="(8B step 4) the alone day: a feed before they go, or left in the kitchen with the bottle in reach")
    ap.add_argument('--approach', type=int, default=2, help='(8B step 3) paired approach tries per evening (0: none)')
    ap.add_argument('--test_child', type=int, default=1, help='(life 10 step C) 1: the test battery runs in a child process on the saved self, under a time budget; 0: inline as before')
    ap.add_argument('--test_budget', type=float, default=0.0, help='(life 10 step C) minutes a battery may take; 0: the minutes lived since the last battery ended (at least 30, 120 for the first)')
    ap.add_argument('--lean_battery', type=int, default=1, help='(life 10 step C) 1: no free hour, choice hour or interruption in the battery (the ledger and the probes measure those in the lived days)')
    ap.add_argument('--probes', type=int, default=1, help='(life 10 step B) 1: the probe mornings in the home (school/probes10), 0: off')
    ap.add_argument('--lr', type=float, default=2e-3, help='night learning rate (2026-12-12: a big self, H 512, wants ~6e-4: at 2e-3 its nights overshoot once near the floor)'); ap.add_argument('--window', type=int, default=3); ap.add_argument('--burn', type=int, default=0); ap.add_argument('--blind', type=float, default=0.0, help='eyes-closed stretches at night (path integration)'); ap.add_argument('--save_every', type=int, default=0, help='save the self every N days too (a crash loses less)'); ap.add_argument('--think', action='store_true', help='imagination, worth, pondering, planning, inner speech (livingnet/think.py)'); ap.add_argument('--think_seed', type=int, default=0, help='extra practice steps on its own diary when thinking is new'); ap.add_argument('--voice2', action='store_true', help='the finer mouth with its own learned decoder'); ap.add_argument('--voice_seed', help='seeded decoder (seed_voice.py)'); ap.add_argument('--talk', action='store_true', help='efference copy, whose movement, say gate, listener'); ap.add_argument('--mouth', action='store_true', help='its own sound output'); ap.add_argument('--lessons', type=int, default=0, help='switch lessons each evening (homelife.switch_lesson)'); ap.add_argument('--until_age', type=int, default=0, help='live until this age in days (instead of --days more): a stage that picks up again after a restart'); ap.add_argument('--until_mastered', action='store_true', help='end this stage early once the mastery gate opens (school/mastery.py); --days is then the most'); ap.add_argument('--until_toddler', action='store_true', help='end the baby stage once the two-part toddler rule opens (mastery.py --toddler)'); ap.add_argument('--press_cost', type=float, default=0.0, help='(C) its own press that brought no light is learned as do-not-press-here'); ap.add_argument('--t7_trials', type=int, default=6, help='(life 7A step 6) trials per locked test in world baby7'); ap.add_argument('--bump_cost', type=float, default=0.3, help='(7C.2: was 0.5) (life 7A) its own forward move into a wall is learned as not-forward-here'); ap.add_argument('--echo', type=int, default=0, help='(D-F) echo games a day with its first words (on, yes, no), the kind listener, and nightly practice on real recordings'); ap.add_argument('--lesson_steps', action='store_true', help='(A) switch lessons in steps: press at the switch, turn then press, then further away'); ap.add_argument('--lenient', type=float, default=0.15, help='with --echo: an almost-word this much MORE like the word than any other (listener.closeness) counts as the word (first words only)'); ap.add_argument('--world', default='baby', choices=['baby', 'toddler', 'baby7', 'baby9'], help='which home it lives in (school/world.py); a bigger world adds words, the old ones keep their ids'); ap.add_argument('--no_live', action='store_true', help='do not show its days live in the viewer (school/liveview.py)'); ap.add_argument('--control', default=None, help='the lab panel file (school/labcontrol.py); default: the viewer lab settings'); ap.add_argument('--family', action='store_true', help='the talking family (school/family.py): sentences in many voices, subtitles that fade'); ap.add_argument('--big', action='store_true', help='(2026-12-12) a new self born at the grown size (core 512, wide ear)'); ap.add_argument('--ladder', action='store_true', help='(2026-12-12) the switch in 5 stages, the way a child develops it (homelife.ladder_lesson)'); a = ap.parse_args()
    if a.open_vocab: import school.homelife as HL; HL.OPEN_VOCAB = True; WID.open = True   # (life 12 S2) before any home or ear is built
    os.makedirs(a.out, exist_ok=True); IRW = a.ir_width; torch.manual_seed(a.seed); torch.set_num_threads(int(os.environ.get('THREADS', '1'))); gemini = a.profile == 'gemini'
    acu = None
    if a.init_self:                                                     # the same self goes on: no restart from zero
        net = LivingNet5.load_self(a.init_self, steps=a.steps, batch=16, seed=a.seed, lr=a.lr, V=(WID.V_MAX if a.open_vocab else len(world_words(a.world, a.family))), **({'mouth': 2} if a.voice2 else {}), **({'think': True} if a.think else {}))
        for g in net.opt.param_groups: g['lr'] = a.lr                         # (2026-12-12) the saved optimizer remembers the old rate; the asked one wins
        if a.open_vocab and getattr(net, 'words', None): WID.restore(net.words)   # (life 12 S2) the words it had heard, their ids
        assert net.V >= len(WID) and (a.open_vocab or net.V == len(world_words(a.world, a.family))), f'self knows {net.V} words, the {a.world} home has {len(world_words(a.world, a.family))}'
        if getattr(net, 'words_grown', (0, 0))[0] != net.V: print('words grown', net.words_grown, flush=True)
    else:
        eye = Eye(); ear = Ear()
        if a.init_eye:
            e = torch.load(a.init_eye, weights_only=False); eye.load_state_dict(e['eye']); size = min(e['size'], 64)   # home pictures are 64 px wide
            eye.sharpen(size)
            if a.acuity: acu = Acuity(level=Acuity.LEVELS.index(size), window=150, min_steps=300, top=64)
        if a.init_ear: ear.load_state_dict(torch.load(a.init_ear, weights_only=False))
        if a.big:                                                       # (2026-12-12) born at the grown size: core 512, a second wider ear beside the seeded one
            from livingnet.ear import WideEar; ear = WideEar(ear, Ear(d=128, w=96, ch=256))
        net = LivingNet5(WID.V_MAX if a.open_vocab else len(world_words(a.world, a.family)), eyes=eye, ears=ear, stereo=StereoDepth(max_disp=24, step=1) if gemini else None, steps=a.steps, batch=16, window=a.window, burn=a.burn, blind=a.blind, mouth=2 if a.voice2 else (a.mouth or a.talk), talk=a.talk, think=a.think, seed=a.seed, lr=a.lr, **({'H': 512, 'ear_dim': 128} if a.big else {}))
    if a.open_vocab:
        from school.vocab12 import Clips; net.clips = Clips.load(os.path.join(a.out, 'clips.npz')); net.words = WID.words
        print(f'OPEN VOCABULARY: {len(WID)} words known ({WID.added} heard in its life), {net.V} slots; clips {net.clips.stats()} (life 12 S2)', flush=True)
    if a.sound_only: net.word_in = False; print('SOUND ONLY: the family words reach it as sound through its ears only (no word id, no speaker tag, no held word id at the input); word ids are night targets only', flush=True)
    elif not getattr(net, 'word_in', True): print('SOUND ONLY (kept from the self it goes on from)', flush=True)
    if a.world == 'baby9':
        from livingnet.language12 import organ_on; org = organ_on(net, WID); print(f'LANGUAGE ORGAN: {org.n_params():,} parameters on its own ears (life 12 W2)', flush=True)
    if a.world == 'baby9' and not getattr(net, 'lang_on', False): net.lang_on = True; print('LANGUAGE READOUT: a detached next-word readout on the frozen state learns at night and is scored against baselines (livingnet/language9.py); nothing enters the self', flush=True)   # (life 9 step 8)
    d = net.diary                                                       # older diary pages: whose movement was it? (as its agency sense judges: command ~ felt)
    if d.get('own') and not any(x is not None for x in d.get('selfdrive', [])):
        sd = []
        for o, bd in zip(d['own'], d['body']):
            if o is None or bd is None: sd.append(None); continue
            c, f = np.asarray(o, np.float32).flatten(), np.asarray(bd, np.float32).flatten()
            moved = max(np.abs(c[:3]).max(), np.abs(f[:3]).max()) >= 0.1 or (c[3] > 0.5 and f[3] > 0.5)
            sd.append(bool(moved and np.abs(c[:3] - f[:3]).max() < 0.15 and abs(c[3] - f[3]) < 0.5))
        d['selfdrive'] = sd + [None] * (len(d['day']) - len(sd)); print('marked its own movements in the old diary:', sum(x is True for x in sd), 'of', len(sd), flush=True)
    if a.voice_seed and net.mouth is not None and getattr(net.mouth, 'version', 1) == 2 and getattr(net, '_mouth_new', True):   # only a NEW mouth gets the seeded decoder
        net.mouth.voc.load_state_dict(torch.load(a.voice_seed, weights_only=False)['voc'])
    if a.think_seed and net.think and getattr(net, '_think_new', True) and len(net.diary['day']) > 0:   # (a newborn has no days to practise on: it learns thinking while it lives)   # thinking is new: practise imagining on its own lived days first
        t0 = time.time(); l = net.practice(a.think_seed); print('think seed', a.think_seed, 'steps, loss', round(l, 3), round((time.time() - t0) / 60, 1), 'min', flush=True)
    if a.acuity and net.acuity is None: net.acuity = acu or Acuity(level=Acuity.LEVELS.index(net.eyes.size) if net.eyes.size in Acuity.LEVELS else 0, window=150, min_steps=300, top=64)
    import school.homelife as HL; HL.PHOTOS = a.photos                     # (life 8) every home of this run, the tests' too, dresses its rooms the same way
    home = life_class(a.world)(a.seed + net.age_days, a.profile, real='train' if a.real else None, ir_width=a.ir_width, practice=a.practice, talk=net.talk, lessons=a.lessons, family=a.family)
    if a.open_vocab: home.clips = net.clips                                   # (life 12 S2) the day's words go into the self's own bank
    if a.parent != 'off' and getattr(home, 'sp9', None) is not None:          # (life 12 W4) the speaking parent
        from school.parent12 import Parent12; home.p12 = Parent12(home, mode=a.parent, seed=a.seed + net.age_days); print(f'PARENT: {home.p12.mode} ({home.p12.st["lastErr"] or "ok"}), {len(home.p12.vocab)} words', flush=True)
    from school.probes10 import Probes, summary as probes_summary; home.pb = Probes(a.seed, on=bool(a.probes))   # (life 10 step B)
    if hasattr(home, 'approach_pairs'): home.approach_pairs = a.approach   # (8B step 3)
    if hasattr(home, 'alone_feed'): home.alone_feed = a.alone_feed          # (8B step 4)
    hp = os.path.join(a.out, 'home.json')
    if a.init_self and os.path.exists(hp): home_restore(home, json.load(open(hp))); print('the same house goes on: day', home.day, 'phone', home.pos.get('phone'), 'moved', home.moved_on, flush=True)   # (audit 2026-12-12) a restart keeps the house, its calendar and what moved
    from school import homelife as _HL; _HL.LAYOUT.update(home.layout); print('switch layout:', {r: tuple(round(v, 1) for v in s) for r, s in home.SWITCH.items()}, flush=True)   # (6A day) the tests live in the same house
    log = {'profile': a.profile, 'real': a.real, 'world': a.world, 'days': [], 'tests': []}; T0 = time.time()
    born = net.age_days
    net._settled_from = None; print('LIGHT BY SIGHT (life 9, 14 Dec, the user): the light is learned from dark and bright as its eye sees them; the switch record is a score only, never credit', flush=True)
    home.ladder_on = a.ladder; net.praise_on = bool(a.ladder); net.warn_on = bool(a.ladder)   # (life 10 T) and the parents' sharp 'no'             # (2026-12-12) the ladder's own praise rewards the moves before it
    if a.ladder: net.press_w = 1.0                                          # (2026-12-12 audit) a press no longer counts double inside the loss
    net.press_cost = a.press_cost; net.bump_cost = a.bump_cost; home.lesson_steps = a.lesson_steps; home.echo = a.echo; home.lenient = a.lenient if a.echo else None; TEST_LENIENT[0] = home.lenient
    wb = os.path.join(a.out, 'wordbank.pt'); net.word_bank = torch.load(wb, weights_only=False) if os.path.exists(wb) else []   # (life 8) the whole-life word bank   # (A, C, D, E)
    def echo_on():
        if net.mouth is not None and not getattr(net, 'echo_bank', None):   # (F) real recordings of its first words: hundreds of speakers
            net.echo_bank = {WID[w]: home.spoken[w] for w in home.ECHO_WORDS if w in home.spoken}; net.echo_len = int(home.sec * 16000)
        if net.mouth is not None and getattr(net.mouth, 'wemb', None) is not None and not getattr(net, 'say_bank', None):   # (life 12 W3) every word it may say: recordings of many speakers
            ww = world_words(a.world, a.family); net.say_bank = {i: home.spoken[w] for i, w in enumerate(ww) if w in home.spoken and i < net.mouth.V}
            print(f'SAY BANK: {len(net.say_bank)} of {len(ww)} words have recordings for its mouth (life 12 W3)', flush=True)
            print('echo practice on', {w: len(home.spoken[w]) for w in home.ECHO_WORDS if w in home.spoken}, flush=True)
    if a.echo: echo_on()
    from school import labcontrol; ctl = a.control or labcontrol.DEFAULT; a.lab_stop = False
    lv = None; EVD = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'living-net-eval'))
    if not a.no_live and (os.path.realpath(a.out).startswith(EVD + os.sep) or os.path.realpath(a.out).startswith('/app/local/runs/')):    # its real days, live in the viewer (never for trials); runs live on local disk since 2026-12-12
        try:
            from school.liveview import LiveView; lv = LiveView(a.out, a.world, gemini, net); lv.world['photos'] = a.photos; lv.world['panos'] = {str(k): v for k, v in getattr(home, 'pano_names', {}).items()}; print('live view on:', lv.dir, flush=True)
        except Exception as e: print('live view off:', repr(e), flush=True)
    def live(fn, *x, **k):                                              # the viewer never stops a life
        nonlocal_lv = lv
        if nonlocal_lv is None: return
        try: getattr(nonlocal_lv, fn)(*x, **k)
        except Exception as e: print('live view:', fn, repr(e), flush=True)
    if a.until_age: a.days = max(0, a.until_age - born)
    lp = os.path.join(a.out, 'log.json')
    if a.init_self and os.path.exists(lp):                              # the same self goes on in the same place: keep its earlier days and tests
        old = json.load(open(lp)); log['days'], log['tests'] = [d for d in old.get('days', []) if d['day'] <= born], [t for t in old.get('tests', []) if t.get('day', 0) <= born]
        if getattr(home, 'pb', None) is not None: home.pb.restore((old.get('probes10') or {}).get('state')); log['probes10'] = old.get('probes10') or {'records': []}   # (life 10 step B)
        lad = next((d['ladder'] for d in reversed(log['days']) if d.get('ladder')), None)
        if lad: home.ladder = lad['stage']; home.ladder_hist = {int(float(k)): v for k, v in lad.get('hist', {}).items()}   # (2026-12-12) the ladder goes on where it was
        if 'familyFrom' in old: log['familyFrom'] = old['familyFrom']
        log['soundOnly'] = not getattr(net, 'word_in', True)                 # (2026-12-13)
        if old.get('world') and old.get('world') != a.world and not any(t.get('zeroShot') for t in log['tests']):   # (7C) a self from another world: the battery before its first day here (zero-shot)
            live('write_now', 'testing'); net._world = None
            with disposable(net):
                r = battery(net, gemini, a.profile, real=a.real); r['day'] = born; r['zeroShot'] = True; r['fromWorld'] = old.get('world')
            log['tests'].append(r); print('TEST (zero-shot in ' + a.world + ')', json.dumps(r), flush=True)
    gate_open = False
    day = born
    while True:                                                         # days count its whole life, across stages
        lab = labcontrol.apply(ctl, a, net, home, born, echo_on)          # the person's lab panel, read before each day
        if lab: print('LAB', day + 1, lab, flush=True)
        if a.lab_stop and day > born:                                   # a stop asked during the day before: end now (the self saved as it is)
            sp = os.path.join(a.out, 'self.pt'); net.save_self(sp + '.part'); os.replace(sp + '.part', sp); home_save(home, a.out); print('LAB STOP after day', day, ': the self is saved, the run ends', flush=True); break
        if day >= born + a.days: break
        day += 1
        net.new_day(); net.mem.day = day; n = 0; live('start_day', day); json.dump({'stage': 'day', 'day': day, 'at': time.time()}, open(os.path.join(a.out, 'stage.json'), 'w'))
        home.lesson_stats = {'tries': 0, 'wins': 0}; home.echo_stats = {'games': 0, 'tries': 0, 'praised': 0}
        if a.family:                                                    # the talking family: subtitles fade over about 5 weeks (0.8 -> 0.25)
            home.ladder_stats = {}; log.setdefault('familyFrom', day); home.family_stats = {'sentences': 0, 'subtitled': 0, 'words': 0}; home.call_stats = {'calls': 0, 'answered': 0}; home.sub_p = round(max(0.25, 0.8 - 0.015 * (day - log['familyFrom'])), 3)
        if net.talk:                                                    # it acts, speaks, is listened to (school/talk.py)
            from school.talk import Talk
            if not hasattr(home, '_day0'): home._day0 = int(log.get('familyFrom', day))      # (audit 13 Dec) the alone schedule follows its LIFE, not this process: its first family day (7C: the first day of the process)
            home.alone_len = (min(150, a.alone + a.alone_grow * (day - home._day0)) if a.alone > 0 else 0); home.alone_day = bool(a.alone > 0 and a.alone_day > 0 and day - home._day0 >= 7 and (day - home._day0) % a.alone_day == 3); home.alone_every = a.alone_day if a.alone > 0 else 0   # (life 10 E) the house knows the alone period: no nobody day on it
            tk = Talk(net, home, gemini, listener('train', a.world, a.family), seed=a.seed * 1000 + day); tk.nap_on = True; tk.explain = lv is not None; (setattr(lv, 'listener', tk.listener) if lv is not None else None); (setattr(lv, 'home', home) if lv is not None else None); ts = {'said': 0, 'understood': 0, 'answered': 0, 'free': 0, 'words': {}, 'own': {}}; sw_rows = []; from school.homelife import ALL_WORDS   # (2026-12-13) the live view keeps what it imagined: its thinking, out loud
            for m in home.live_day():
                if a.blind_days and day <= a.blind_days: blind_moment(m)                             # (life 8) blind first days: brightness and colour only
                r = tk.moment(m); live('frame', m, r['tick'], act=r['act'], talk=r, driver='self' if r['free'] else 'carried', L=home); n += 1; ts['said'] += r['said']; ts['free'] += r['free']; ts['answered'] += sum('understood' in e and 'misunderstood' not in e for e in m['check']['events'])
                if r.get('nap'): ts['nap'] = ts.get('nap', 0) + 1; ts['naps'] = tk.naps; ts['napSteps'] = getattr(tk, 'nap_steps', 0)   # (life 8) moments asleep, naps today, learning steps in naps
                if r['word']: ts['understood'] += 1; ts['words'][r['word']] = ts['words'].get(r['word'], 0) + 1
                if r['said'] and r.get('own'): ts['own'][r['own']] = ts['own'].get(r['own'], 0) + 1          # (2026-12-12) its own words of the day, understood or not
                dark_now = not home.lights[room_of(home.x, home.y)]; hw = getattr(r['tick'], 'hear', None); top = ALL_WORDS[int(hw.argmax())] if hw is not None and int(hw.argmax()) < len(ALL_WORDS) else None
                sw_rows.append((top, [w for w, _ in m['words']], dark_now, not r['free']))   # (scene words)
                if r['said'] and r.get('own') == 'on': ts['onDark'] = ts.get('onDark', 0) + int(dark_now); ts['onLit'] = ts.get('onLit', 0) + int(not dark_now); ts['onWhenLight'] = ts.get('onWhenLight', 0) + int(top == 'light')   # (scene words 2) the 'on' sound: in the dark, with 'light' in mind?
                if r.get('why'): ts.setdefault('why', {}); ts['why'][r['why']] = ts['why'].get(r['why'], 0) + 1   # (scene words 2) why it spoke
                if r.get('feel'):                                                                    # (life 7A) the felt body over the day: mean and peak of D,S,A; cries = said while D high
                    fe = ts.setdefault('feel', {'sumD': 0.0, 'sumS': 0.0, 'sumA': 0.0, 'maxD': 0.0, 'maxA': 0.0, 'n': 0, 'saidHighD': 0, 'highD': 0}); fe['n'] += 1
                    fe['sumD'] += r['feel'][0]; fe['sumS'] += r['feel'][1]; fe['sumA'] += r['feel'][2]; fe['maxD'] = max(fe['maxD'], r['feel'][0]); fe['maxA'] = max(fe['maxA'], r['feel'][2])
                    if r['feel'][0] > 0.5: fe['highD'] += 1; fe['saidHighD'] += int(bool(r['said']))
                    fe['bumps'] = fe.get('bumps', 0) + int(bool(m['check'].get('bump')))   # (life 7A) how often it ran into things today
                    if len(r['feel']) >= 10:                                                                   # (life 8) hunger, stress, the store
                        fe['sumH'] = fe.get('sumH', 0.0) + r['feel'][6]; fe['sumT'] = fe.get('sumT', 0.0) + r['feel'][7]; fe['maxT'] = max(fe.get('maxT', 0.0), r['feel'][7]); fe['minE'] = min(fe.get('minE', 1.0), r.get('energy', 1.0)); fe['sumY'] = fe.get('sumY', 0.0) + r['feel'][10]; fe['minR'] = min(fe.get('minR', 1.0), r.get('rest', 1.0))
                        fe['cries'] = fe.get('cries', 0) + int(r.get('why') == 'cry')
                if getattr(net.body, 'empty', False):                                                     # (life 8) the store is empty: the day ends here, it sleeps (and is fed in the night)
                    ts['emptyAt'] = n; home.events.append('its store is empty: the day ends, it sleeps'); print('EMPTY STORE on day', day, 'after', n, 'moments: the day ends', flush=True); break
                if r.get('exe') and r['exe'].get('vctl'):                                            # (life 7A step 3) how it sounded today, and while in need
                    vo = ts.setdefault('voice', {'n': 0, 'sum': [0.0] * 4, 'nNeed': 0, 'sumNeed': [0.0] * 4}); vo['n'] += 1; vo['sum'] = [a + b for a, b in zip(vo['sum'], r['exe']['vctl'])]
                    if r.get('feel') and r['feel'][0] > 0.3: vo['nNeed'] += 1; vo['sumNeed'] = [a + b for a, b in zip(vo['sumNeed'], r['exe']['vctl'])]
                if m['check'].get('push'):                                                           # (life 7A step 5) toys moved today, by it / by the carrier
                    pl = ts.setdefault('play', {}); nm, who = m['check']['push']; pl.setdefault(nm, {'self': 0, 'carrier': 0})[who] += 1
                if r.get('dec'):                                                                     # (life 7A step 2) the chains of the day
                    ch = ts.setdefault('chains', {'n': 0, 'free': 0, 'spoke': 0, 'answered': 0, 'pressed': 0, 'lit5': 0, 'plannerSay': 0}); ch['n'] += 1; ch['free'] += int(r['dec']['free']); ch['spoke'] += int(r['exe']['said'])
                    ch['pressed'] += int(r['exe']['cmd'][2] and r['dec']['free']); ch['plannerSay'] += int(bool((r['dec'].get('plan') or {}).get('say')))
                    c = r.get('cons') or {}; ch['answered'] += int(c.get('reply') is not None); ch['lit5'] += int(bool(c.get('lit5')))
            ts['sceneWord'] = scene_word_score(sw_rows)                                           # (scene words) did it expect the family's word before it came?
        else:
            for m in home.live_day(): tk1 = feed(net, m, gemini); live('frame', m, tk1, act=None, L=home); n += 1
        from livingnet.diskdiary import rss_mb; mem = {'day': rss_mb()[0]}          # its memory (MB) after each part of the day: the growth is measured
        live('sleeping'); json.dump({'stage': 'night', 'day': day, 'at': time.time()}, open(os.path.join(a.out, 'stage.json'), 'w')); nb = net.bank_today() if hasattr(net, 'bank_today') else 0; torch.save(net.word_bank, os.path.join(a.out, 'wordbank.pt')); (setattr(net, 'say_bank', net.clips.by_id(WID)) if a.open_vocab else None); st = net.sleep(); st['bankNew'] = nb
        if a.open_vocab:                                                                           # (life 12 S2) the clips to disk, the family's ear grows with them
            net.clips.save(os.path.join(a.out, 'clips.npz')); vs = {'words': len(WID), 'added': WID.added, **net.clips.stats(), 'ear': listener('train', a.world, a.family).extend(net.clips)}
            if isinstance(st.get('night'), dict): st['night']['vocab'] = vs
            print(f'VOCAB: {vs}', flush=True)
        if isinstance(st.get('night'), dict): st['night']['bank'] = len(net.word_bank); st['night']['bankNew'] = nb   # (life 8) the word bank in the day's log (took effect at the first restart after 13 Dec 19:45)
        L10 = None                                                                                   # (life 10 step A) the day's ledger from the frames: what it did with each thing, before the night
        try:
            from school.ledger10 import ledger_day, ledger_life, lines as ledger_lines
            if lv is not None and lv.frames:
                L10 = ledger_day({'episodes': [{'frames': lv.frames}], 'world': lv.world}); L10['day'] = day
                for t10 in L10['things'].values(): t10.pop('visitMoments', None)
                with open(os.path.join(a.out, 'ledger.txt'), 'a') as f10: f10.write('\n'.join(ledger_lines(L10)) + '\n')
        except Exception as e10: print('ledger failed on day', day, repr(e10), flush=True)
        mem['night'] = rss_mb()[0]; log['days'].append({'day': day, 'mem': mem, 'moments': n, 'night': st.get('night'), 'min': round((time.time() - T0) / 60, 1), **({'talk': ts} if net.talk else {}), **({'parent12': home.p12.day_stats()} if getattr(home, 'p12', None) is not None else {}), **({'played': dict(home.played)} if hasattr(home, 'played') else {}), **({'echo': dict(home.echo_stats, best={w: round(v, 3) for w, v in home.echo_best.items()})} if (a.echo or home.echo) else {}), **({'lessonStep': home.lesson_step} if home.lesson_steps else {}), **({'lessons': dict(home.lesson_stats, start_m=round(home.lesson_d, 2))} if home.lessons else {}), **({'lab': lab} if lab else {})}); log['lab'] = labcontrol.current(a, net, home, born); print(log['days'][-1], flush=True); live('end_day', log['days'][-1])
        if L10 is not None:                                                                          # (life 10 step A) into the log and the viewer (small: per thing the days)
            prev10 = next((d['ledger'] for d in reversed(log['days']) if d.get('ledger')), None); log['days'][-1]['ledger'] = L10
            try:                                                                                     # (life 10 step B) today's probe, measured against its physics controls
                if getattr(home, 'pb', None) is not None:
                    P10 = home.pb.measure(home, lv.frames if lv is not None else [], L10, prev10); pr = log.setdefault('probes10', {'records': []}); pr['state'] = home.pb.state()
                    if P10: pr['records'] += P10; pr['summary'] = probes_summary(pr['records']); log['days'][-1]['probes'] = P10; print('PROBE10', json.dumps(P10), flush=True)
            except Exception as e10: print('probes failed on day', day, repr(e10), flush=True)
            try: log['ledger'] = ledger_life([d['ledger'] for d in log['days'] if d.get('ledger')]); live('ledger', log['ledger'], L10, probes=(log.get('probes10') or {}).get('summary'))
            except Exception as e10: print('ledger life failed', repr(e10), flush=True)
        if getattr(home, 'help_stats', None): log['days'][-1]['help'] = dict(home.help_stats, shutDoors=len(getattr(home, 'shut', ())))   # (7C)
        if hasattr(home, 'approach_stats'): log['days'][-1]['approach'] = home.approach_stats()   # (8B step 3)
        if hasattr(home, 'needs_stats'): log['days'][-1]['needs'] = home.needs_stats()   # (8B step 5)
        if getattr(home, 't9', None) is not None: log['days'][-1]['change'] = home.change_stats()   # (life 9 step 2)
        if getattr(home, 'sp9', None) is not None: log['days'][-1]['speech'] = home.speech_stats()   # (life 9 step 3)
        if getattr(home, 'n9', None) is not None: log['days'][-1]['wants'] = home.wants_stats()
        if getattr(home, 'circ_today', None): log['days'][-1]['circ'] = dict(home.circ_today, phoneMoved=bool(home.moved_on.get('phone') and home.moved_on['phone'][0] == day), tidyWaited=int((getattr(home, 'r9', None) and home.r9.st.get('tidyWaited')) or 0))   # (life 10 E; item 18c) the day's variations
        if getattr(home, 'p9', None) is not None: log['days'][-1]['progress9'] = home.progress9_stats()   # (life 9 step 6)
        if getattr(home, 'r9', None) is not None: log['days'][-1]['family9'] = home.family9_stats()   # (life 9 step 5)   # (life 9 step 4)
        if getattr(home, 'feed_stats', None) and getattr(net, 'body', None) is not None: log['days'][-1]['energy'] = dict(home.feed_stats, E=round(float(net.body.E), 3), R=round(float(net.body.R), 3), emptyAt=ts.get('emptyAt'), blind=bool(a.blind_days and day <= a.blind_days))   # (life 8)
        if getattr(home, 'alone_stats', None) and home.alone_len > 0: log['days'][-1]['alone'] = dict(home.alone_stats, len=home.alone_len, aloneDay=bool(home.alone_day), lostCalls=home.lost_calls)   # (7C)
        if a.family: log['days'][-1]['family'] = dict(home.family_stats, subP=home.sub_p, calls=getattr(home, 'call_stats', None))   # (6A call) its calls at the light and how many were answered
        if a.ladder: log['days'][-1]['ladder'] = {'stage': home.ladder, 'level2': getattr(home, 'l2', None), 'tries': dict(home.ladder_stats), 'hist': {str(k): v for k, v in home.ladder_hist.items()}}
        if 'phone' in home.pos and home.moved_on.get('phone') and day - home.moved_on['phone'][0] == 7:   # (audit 2026-12-12) the memory probe on the evening the quiet week ends, before the phone can be seen again
            net._world = {'phone': tuple(home.pos['phone'][:2]), 'moved': home.moved_on.get('phone'), 'day': day}
            with disposable(net): pr = memory7_tests(net, gemini, a.profile, 'test' if a.real else None)
            pr['day'] = day; log.setdefault('probes', []).append(pr); print('PROBE', json.dumps(pr), flush=True)
        test_due = (a.test_every > 0 and day % a.test_every == 0) or (a.test_every >= 0 and day == born + a.days and a.days > 1)   # (life 11 U) test_every 0: no battery at all (the user: 'fast to day 100'); -1: never, not even on the last day; a one-day step (a cohort member's day) is not a last day
        if test_due:
            sp = os.path.join(a.out, 'self.pt'); net.save_self(sp + '.part'); os.replace(sp + '.part', sp); home_save(home, a.out); json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)   # (life 9B, 14 Dec) the self and the log saved BEFORE the battery: life 9's day 4 was lost when the battery died of memory
            import gc; gc.collect()
            live('write_now', 'testing'); json.dump({'stage': 'test', 'day': day, 'at': time.time()}, open(os.path.join(a.out, 'stage.json'), 'w'))
            net._world = {'phone': tuple(home.pos['phone'][:2]), 'moved': home.moved_on.get('phone'), 'day': day} if 'phone' in home.pos else None   # (6A memory) for memory7
            if a.test_child: r = test_child(a, day, log)                   # (life 10 step C) the battery in a child process, under a time budget
            else:
              with disposable(net):                                       # (2026-12-12) the tests leave nothing in the self
                  r = battery(net, gemini, a.profile, real=a.real); r['day'] = day
                  if a.family: r.update(family_tests(net, a.world)); r.update(scene_word_tests(net, gemini, a.profile))   # (scene words)
                  if a.world in ('baby7', 'baby9'):                       # (life 7A step 6) the four locked tests, in the home with toys; (audit 14 Dec) life 9 inherits them
                      from school.tests7 import tests7; r.update(tests7(net, gemini, a.profile, trials=a.t7_trials))
                      from school.tests7b import hold_word_tests; r.update(hold_word_tests(net, gemini, a.profile, trials=a.t7_trials))   # (7B) can it hold a word 0/1/2/4 moments?
                      from school.tests7b import first_reply_tests; r.update(first_reply_tests(net, gemini, a.profile, trials=a.t7_trials))
                      from school.tests7b import ask_act_tests; r.update(ask_act_tests(net, gemini, a.profile, trials=a.t7_trials))
                      from school.tests7b import layout_tests, new_thing_tests; r.update(layout_tests(net, gemini, a.profile, trials=a.t7_trials)); r.update(new_thing_tests(net, gemini, a.profile, trials=a.t7_trials))
                      from school.tests8 import energy_tests; r.update(energy_tests(net, gemini, a.profile, trials=a.t7_trials))
                      from school.tests8b import approach_tests; r.update(approach_tests(net, gemini, a.profile, trials=a.t7_trials * 6))   # (8B step 3) paired starts
                      from school.tests8b import feeding_tests; r.update(feeding_tests(net, gemini, a.profile, trials=max(1, a.t7_trials // 2)))   # (8B step 4) the feeding matrix
                      from school.tests8b import need_tests; r.update(need_tests(net, gemini, a.profile, trials=a.t7_trials))
                      if a.world == 'baby9':
                          from school.tests9 import tests9, judge9; r.update(tests9(net, gemini, a.profile, trials=a.t7_trials, world=a.world, chosen=judge9(log['tests'])['chosen'] if day >= 49 else None))   # (life 9 step 7) the free hour, the choice hour, the body, the talk, the things battery, with controls   # (8B step 5) the branched need test   # (life 8) cries when hungry and someone is near, waits when nobody is, goes to the bottle   # (7C) transfer: a new switch layout, a new thing named once   # (7C) ask or act in the dark   # (7B) a word said once, nothing asked: does its first sound carry it?
            r['wordsSaid'] = sorted({w for d in log['days'][-4:] for w in ((d.get('talk') or {}).get('words') or {})})
            log['tests'].append(r); live('mark_test', day); print('TEST', json.dumps(r), flush=True); mem['test'] = rss_mb()[0]   # always recorded (was under 'if a.family')
            from school import mastery                                  # the gate to a harder world (school/mastery.py)
            gate = mastery.judge(log['tests']); log['mastery'] = {k: gate[k] for k in ('open', 'mastered', 'of', 'stuck', 'day', 'toddler')}; print(mastery.report(gate), flush=True)
        json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
        if log.get('mastery', {}).get('day') == day:
            from school import mastery; mastery.write(os.path.join(a.out, 'log.json'))
            if a.until_toddler and log['mastery']['toddler']['open']:
                print('TODDLER RULE OPEN on day', day, ': core skills held, the rest rising; moving on to the toddler world', flush=True); gate_open = True
            if a.until_mastered and log['mastery']['open']:
                print('GATE OPEN on day', day, ': it knows this world; moving on', flush=True); gate_open = True
        if a.lab_stop: print('LAB STOP after day', day, ': the self is saved, the run ends', flush=True)
        if a.lab_stop or gate_open or test_due or day == born + a.days or (a.save_every and (day - born) % a.save_every == 0):
            sp = os.path.join(a.out, 'self.pt'); net.save_self(sp + '.part'); os.replace(sp + '.part', sp); home_save(home, a.out)   # never a half-written self; the house beside it (audit 2026-12-12)
            if test_due:                                                # (2026-12-13) the self of a test day is kept as a play copy (viewer: play with that day)
                try:
                    import shutil; kd = os.path.join(a.out, 'selves', f'day-{day:03d}'); os.makedirs(kd, exist_ok=True); shutil.copyfile(sp, os.path.join(kd, 'self.pt.part')); os.replace(os.path.join(kd, 'self.pt.part'), os.path.join(kd, 'self.pt')); shutil.copyfile(os.path.join(a.out, 'home.json'), os.path.join(kd, 'home.json'))
                except Exception as e: print('play copy failed:', repr(e), flush=True)
            try:                                                        # box-backed diary: day files older than a week go to the box shelf (stored, checked, removed here)
                from livingnet.diskdiary import offload; offload(net.diary, sp, log=lambda t: print(t, flush=True))
            except Exception as ex: print('diary: box not reached, older days stay here for now:', ex, flush=True)
            try:
                from livingnet.diskdiary import save_to_box; save_to_box(sp, day, log=lambda t: print(t, flush=True))
            except Exception as ex: print('self not stored on the box this time:', ex, flush=True)
            mem['save'] = rss_mb()[0]
        mem['peak'] = rss_mb()[1]; json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
        print('MEM day', day, mem, 'MB', flush=True)
        if gate_open or a.lab_stop: break
    print('life done', round((time.time() - T0) / 60, 1), 'min', flush=True)
