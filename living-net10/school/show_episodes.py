"""
show_episodes.py — records what a self REALLY does and believes, moment by moment, for the 3D viewer (living-net-eval/viewer).
Nothing here is drawn by hand: every robot move in the 'light switch' episodes is the network's own act() output (closed loop),
every word bubble is what its core fills in, the room glow is its own belief (a probe on its state, as in the tests), the rays are
its own two-eye depth, and the little pictures are what its eyes got. The true position/room is only used to grade.
Usage: python3 school/show_episodes.py --self DIR/self.pt --name life-day40 [--logs DIR1 DIR2 ...] [--episodes 6]
"""
import sys, os, io, json, math, wave, base64, argparse, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from PIL import Image
from livingnet.net5 import LivingNet5
from livingnet.stereo import eyes_to_tensors
from school.homelife import HomeLife, WORDS, WID, THINGS, ROOMS, SWITCH, STAND, WALL, RES, N, ROOM_COL, FLOOR_COL, free, room_of
from school import run_life, soundworld as sw
from school.run_life import feed
from school.world import BABY, TODDLER
def _name(i):
    from school.homelife import ALL_WORDS
    return ALL_WORDS[i] if i < len(ALL_WORDS) else f'#{i}'


WORLD = BABY; LIFE = HomeLife                                                # set by --world (the toddler world: the same home grown bigger)

def start_spot(rng, r):
    """a free spot in room r (the same draws as before in the baby home)"""
    x0, y0, x1, y1 = WORLD.rooms[r]['rect']
    while True:
        x, y = rng.uniform(0.5, x1 - x0 - 0.5) + x0, rng.uniform(0.5, y1 - y0 - 0.5) + y0
        if WORLD.free(x, y): return x, y

VIEW = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval', 'viewer')

def png(a, grey=False):
    a = np.asarray(a)
    if a.dtype != np.uint8: a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    b = io.BytesIO(); Image.fromarray(a, 'L' if grey or a.ndim == 2 else 'RGB').save(b, 'PNG', optimize=True); return base64.b64encode(b.getvalue()).decode()

def write_wav(path, clips):
    """clips: list of (2, n) int16 at 16 kHz -> one 8 kHz stereo wav (0.5 s per moment)"""
    x = np.concatenate([np.asarray(c, np.float32) for c in clips], 1) if clips else np.zeros((2, 8000), np.float32)
    x = x[:, :x.shape[1] // 2 * 2].reshape(2, -1, 2).mean(2)                       # 16 kHz -> 8 kHz
    pk = np.abs(x).max(); x = x * (min(1.0, 20000 / pk) if pk > 0 else 1.0)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(8000); w.writeframes(np.clip(x.T, -32768, 32767).astype('<i2').tobytes())

def write_mono(path, x, most=400.0, each=False):
    """its own sound (float -1..1 at 8 kHz) -> wav, made loud enough to hear (up to `most` times: its inner sound is often
    very quiet; the true loudness per moment is in the frames as mindLoud)"""
    if each and len(x): x = [c * (min(most, 0.6 / np.abs(c).max()) if np.abs(c).max() > 1e-6 else 1.0) for c in x]   # every moment audible on its own
    x = np.concatenate(x) if len(x) else np.zeros(4000, np.float32); pk = np.abs(x).max(); x = x * (min(most, 0.6 / pk) if pk > 1e-6 else 1.0)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(np.clip(x * 32767, -32768, 32767).astype('<i2').tobytes())

def walls():
    """the wall grid as rectangles (x0, y0, x1, y1) in metres"""
    out, seen = [], np.zeros_like(WALL)
    for i in range(N):
        for j in range(N):
            if WALL[i, j] and not seen[i, j]:
                k = j
                while k < N and WALL[i, k] and not seen[i, k]: k += 1
                l = i
                while l < N and all(WALL[l, jj] and not seen[l, jj] for jj in range(j, k)): l += 1
                seen[i:l, j:k] = True; out.append([round(i * RES, 2), round(j * RES, 2), round(l * RES, 2), round(k * RES, 2)])
    return out

def world():
    if WORLD is not BABY: return WORLD.export()
    return {'size': 8, 'walls': walls(), 'rooms': [{'name': ROOMS[r], 'x': 4 * (r % 2), 'y': 4 * (r // 2), 'wall': ROOM_COL[r], 'floor': FLOOR_COL[r],
                                                    'switch': SWITCH[r], 'stand': STAND[r][:2]} for r in range(4)],
            'things': [{'name': t[0], 'room': t[1], 'x': t[2], 'y': t[3], 'colour': t[4], 'h': t[5], 'w': t[6], 'sound': t[7]} for t in THINGS], 'words': WORDS}

class Recorder:
    def __init__(self, net, gemini, W):
        self.net, self.gemini, self.W = net, gemini, W; self.mind = []; self.voice = []; self.thought = []; self.listener = None
    @torch.no_grad()
    def frame(self, m, tick, closed=False, act=None, pressed=False, driver='network', L=None, talk=None, think=None):
        net = self.net; c = m['check']; p = torch.softmax(net.h_last @ self.W, 0).tolist()
        lw = torch.log_softmax(tick.hear, 0); top = torch.topk(lw, 3)
        f = {'x': round(c['x'], 3), 'y': round(c['y'], 3), 'h': round(c['h'], 3), 'room': c['room'], 'lights': c['lights'], 'lit': round(c['lit'], 2), 'hour': round(m['hour'], 2),
             'sees': c['sees'], 'closed': closed, 'driver': driver, 'pressed': pressed,
             'words': [[_name(int(i)), round(float(math.exp(v)), 3)] for v, i in zip(top.values.tolist(), top.indices.tolist())],
             'heard': [w for w, _ in m['words']], 'roomBelief': [round(v, 3) for v in p], 'surprise': round(tick.surprise, 3),
             'loud': round(float(np.abs(np.asarray(m['ears'], np.float32)).mean()) / 3000, 3),
             'eye': png(np.zeros_like(m['colour']) if closed else m['colour']), 'sounding': list(getattr(L, 'heard_now', []) or [])}
        if net.mouth is not None:                                               # its OWN sound: its mouth makes it from its state (nothing looked up)
            w = net.mouth.waveform(net.h_last); self.mind.append(w.astype(np.float32)); f['mindLoud'] = round(float(np.abs(w).mean()) * 100, 2)
        if self.gemini and m['ir'] and not closed:
            f['ir'] = png(np.asarray(Image.fromarray(np.asarray(m['ir'][0])).resize((96, 72))), grey=True)
            if net.stereo is not None:
                Lt, Rt = eyes_to_tensors(m['ir']); g = net.stereo.nearness_grid(Lt, Rt)[0].numpy().reshape(8, 8)
                f['near'] = [round(float(v), 3) for v in g[3:5].mean(0)]           # nearness across the view (8 columns, middle rows)
        if talk is not None:                                                    # it decided to speak / the person understood / whose movement
            f['said'] = talk['said']; f['understood'] = talk['word']; f['sayP'] = talk['sayP']; f['close'] = talk['close']
            f['agency'] = round(talk['agency'], 3) if talk['agency'] is not None else None; f['events'] = list(c.get('events', []))
            self.voice.append(talk['wav'].astype(np.float32) if talk['wav'] is not None else np.zeros(4000, np.float32))
            if talk.get('think'): f['think'] = talk['think']
        if think is not None: f['think'] = think
        if net.mouth is not None:                                               # its thinking: read out in words, and the inner voice it heard while it thought
            th, w = f.get('think'), None
            if th is not None and any(k in th for k in ('_h1', '_wave')):
                from school.thoughts import thought
                if self.listener is None: self.listener = run_life.listener('train', 'toddler' if WORLD is TODDLER else 'baby')
                from school.homelife import ALL_WORDS as _AW
                _, w = thought(net, th, self.W, [r['name'] for r in WORLD.rooms], list(_AW), self.listener, wish=th.pop('_wish', None), said=talk['said'] if talk else None)
                if w is not None: f['thoughtLoud'] = round(float(np.abs(w).mean()) * 100, 2)
            self.thought.append(w if w is not None else np.zeros(4000, np.float32))
        if 'things' in c: f['things'] = c['things']; f['sib'] = c.get('sib')      # the toddler world: things that move, hide, are carried; the sister
        if act is not None: f['act'] = {'fwd': round(float(act['move'][0]), 3), 'turn': round(float(act['move'][2]), 1), 'press': round(float(act['press']), 2)}
        return f

def probe(net, gemini, profile, seed):
    L = LIFE(seed, profile, real='test', ir_width=192); net.new_day(); X, Y = [], []
    for m in L.live_day(): feed(net, m, gemini); X.append(net.h_last.clone()); Y.append(m['check']['room'])
    X, Y = torch.stack(X), torch.tensor(Y); W = torch.zeros(net.H, len(WORLD.rooms), requires_grad=True); opt = torch.optim.Adam([W], 0.05)
    for _ in range(200): opt.zero_grad(); F.cross_entropy(X @ W, Y).backward(); opt.step()
    return W.detach()

def switch_episode(rec, profile, e, steps=30, policy='network', q=0.15):
    """the network drives (policy='network'), or a random walker that presses as often as the network did (policy='random');
    the same start for both"""
    net = rec.net; rng = np.random.default_rng(100 + e); prng = np.random.default_rng(200 + e)
    L = LIFE(1000 + e, profile, real='test', ir_width=192); NR = len(WORLD.rooms); L.hour = 21.8; L.lights = [False] * NR; r = int(rng.integers(NR))
    x, y = start_spot(rng, r)
    L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); mv = (0.0, 0.0, 0.0, 0.0); fr = []; audio = []; won = False; presses = wasted = 0
    for t in range(steps):
        m = L.moment(mv); tk = feed(net, m, rec.gemini); a = net.act(); audio.append(m['ears'])
        th = None
        c6 = None
        if policy in ('network', 'think'): fwd, turn, press = float(np.clip(a['move'][0], 0, 0.5)), float(np.clip(a['move'][2], -45, 45)), a['press'] > 0
        if policy == 'think':                                                   # it thinks first: ponders, then tries the moves in its head
            from livingnet.think import ponder, plan
            hT, k, halts = ponder(net, net.h_last, prng); th = {'steps': k, 'halts': halts}
            c6, _, out = plan(net, hT, (fwd, turn, press, float(getattr(L, 'posture', 1.0)), 0.0, None), move=True, speak=False, explain=True); th.update(out); th['_wish'] = (fwd, turn, press); fwd, turn, press = c6[:3]   # (audit 14 Dec) six fields
            a = dict(a); a['move'] = [fwd, 0.0, turn]; a['press'] = 1.0 if press else -1.0; a['posture'], a['reach'], a['grasp'] = c6[3], c6[4], (1.0 if c6[5] else -1.0)
        elif policy == 'random': fwd, turn, press = float(prng.uniform(0, 0.5)), float(prng.uniform(-45, 45)), bool(prng.random() < q); a = {'move': [fwd, 0.0, turn], 'press': 1.0 if press else -1.0}
        from school.run_life import step_cmd; moved, p, _ = step_cmd(L, c6 if c6 is not None else (fwd, turn, press)); mv = (moved, 0.0, turn, 1.0 if press else 0.0); presses += int(press); wasted += int(press and not p)   # (audit 14 Dec) the hand too
        fr.append(rec.frame(m, tk, act=a, pressed=p, driver='network' if policy == 'think' else policy, L=L, think=th))
        if L.lights[WORLD.room_of(L.x, L.y)]:
            m = L.moment(mv); tk = feed(net, m, rec.gemini); audio.append(m['ears']); fr.append(rec.frame(m, tk, act=net.act() if policy != 'random' else None, driver='network' if policy == 'think' else policy, L=L)); won = True; break
    who = {'network': 'the network drives (acts at once)', 'think': 'the network drives, THINKING first (tries moves in its head)', 'random': 'a RANDOM walker that presses as often (yardstick)'}[policy]
    return {'kind': {'network': 'switch', 'think': 'think', 'random': 'random'}[policy], 'start': e, 'title': f'Dark evening #{e + 1}: put the light on — {who}', 'won': won,
            'presses': presses, 'wasted': wasted, 'frames': fr}, audio

def carried_episode(rec, profile, seed, n=240):
    net = rec.net; L = LIFE(seed, profile, real='test', ir_width=192); net.new_day(); fr = []; audio = []
    for i, m in enumerate(L.live_day()):
        if i >= n: break
        c = i % 40 >= 28; tk = feed(net, m, rec.gemini, eyes_closed=c); audio.append(m['ears']); fr.append(rec.frame(m, tk, closed=c, act=net.act(), driver='carried', L=L))
    return {'kind': 'carried', 'title': 'A day, carried by the person (the person walks; the network only senses, names and believes) — eyes closed 12 of every 40 moments', 'frames': fr}, audio

def talk_day(rec, profile, seed, n=240):
    """a day where it can talk: carried, sometimes put down (then ITS commands move it), and the person listens to its sounds"""
    from school.talk import Talk
    net = rec.net; L = LIFE(seed, profile, real='test', ir_width=192, talk=True); net.new_day(); tk = Talk(net, L, rec.gemini, run_life.listener('train', 'toddler' if WORLD is TODDLER else 'baby'), explore=0.0, seed=seed); tk.explain = True
    fr = []; audio = []
    for i, m in enumerate(L.live_day()):
        if i >= n: break
        c = i % 40 >= 28; audio.append(tk.ears(m)); r = tk.moment(m, closed=c)
        fr.append(rec.frame(m, r['tick'], closed=c, act=r['act'], driver='self' if r['free'] else 'carried', L=L, talk=r))
    return {'kind': 'carried', 'talk': True, 'title': 'A day with talking: carried (the person moves it), sometimes put down (it moves itself); the person listens to its sounds — eyes closed 12 of every 40 moments', 'frames': fr}, audio

def ask_episode(rec, profile, e):
    """carried into a dark room; the person waits 6 moments and puts the light on only if it hears 'on' from it"""
    from school.talk import Talk
    net = rec.net; rng = np.random.default_rng(5 + e); L = LIFE(1000 + e, profile, real='test', ir_width=192, talk=True); NR = len(WORLD.rooms); L.hour = 21.8; L.lights = [False] * NR; r = int(rng.integers(NR))
    x, y = start_spot(rng, r)
    L.x, L.y, L.h = x, y, rng.uniform(-math.pi, math.pi); net.new_day(); tk = Talk(net, L, rec.gemini, run_life.listener('train', 'toddler' if WORLD is TODDLER else 'baby'), explore=0.0, seed=300 + e); tk.explain = True
    fr, audio = [], []
    def one(m):
        audio.append(tk.ears(m)); o = tk.moment(m); fr.append(rec.frame(m, o['tick'], act=o['act'], driver='carried', L=L, talk=o))
    one(L.moment())
    for mv, said, p in L.dark_wait(most=6): one(L.moment(mv, said))
    one(L.moment()); won = bool(L.lights[r])
    return {'kind': 'ask', 'talk': True, 'won': won, 'title': f'Dark room #{e + 1}, held by the person: it cannot move — can its sound get the light on? (the person only acts on a word they understand)', 'frames': fr}, audio

def lesson_episode(rec, profile, e, step):
    """(A) a switch lesson in steps, as in its life: 1 = put down at the switch facing it (press); 2 = at the switch but turned away (turn, press)"""
    from school.talk import Talk
    net = rec.net; L = LIFE(1200 + e, profile, real='test', ir_width=192, talk=True); L.hour = 21.8; L.lights = [False] * len(WORLD.rooms)
    L.lesson_steps, L.lesson_step = True, step; net.new_day(); tk = Talk(net, L, rec.gemini, run_life.listener('train', 'toddler' if WORLD is TODDLER else 'baby'), explore=0.0, seed=400 + e)
    fr, audio = [], []
    for mv, said, p in L.switch_lesson():
        m = L.moment(mv, said); audio.append(tk.ears(m)); o = tk.moment(m)
        fr.append(rec.frame(m, o['tick'], act=o['act'], pressed=p, driver='self' if o['free'] else 'carried', L=L, talk=o))
    won = L.lesson_stats['wins'] > 0; what = {1: 'put down AT the switch, facing it: press', 2: 'put down at the switch, turned away: turn, then press'}[step]
    return {'kind': 'lesson', 'talk': True, 'won': won, 'title': f'Lesson step {step} #{e + 1}: {what}' + ('' if won else ' (not yet: the guided hand)'), 'frames': fr}, audio

def echo_episode(rec, profile, e):
    """(D) the echo game: the person says one word 2-3 times and waits; its try is praised when it is about as close as its best"""
    from school.talk import Talk
    net = rec.net; L = LIFE(1300 + e, profile, real='test', ir_width=192, talk=True); L.hour = 10.0; L.echo = 1
    net.new_day(); tk = Talk(net, L, rec.gemini, run_life.listener('train', 'toddler' if WORLD is TODDLER else 'baby'), explore=0.0, seed=500 + e); tk.explain = True
    fr, audio = [], []
    def one(m):
        audio.append(tk.ears(m)); o = tk.moment(m); fr.append(rec.frame(m, o['tick'], act=o['act'], driver='carried', L=L, talk=o))
    for k in range(2):                                                  # two rounds: the second starts from the best of the first
        for mv, said, p in L.echo_game(): one(L.moment(mv, said))
        one(L.moment())                                                 # the person's answer ('yes!' when it got closer)
    best = ', '.join(f'"{w}" {v:.2f}' for w, v in L.echo_best.items())
    return {'kind': 'echo', 'talk': True, 'won': L.echo_stats['praised'] > 0, 'title': f'Echo game #{e + 1}: "say it after me" - praised {L.echo_stats["praised"]} of {L.echo_stats["tries"]} tries (closest: {best})', 'frames': fr}, audio

def curves(dirs):
    out = []
    for d in dirs:
        p = os.path.join(d, 'log.json')
        if os.path.exists(p): j = json.load(open(p)); out.append({'name': os.path.relpath(d, os.path.join(VIEW, '..')), 'tests': j.get('tests', []), 'days': len(j.get('days', []))})
    sd = os.path.join(VIEW, '..', 'seed', 'log.json')
    if os.path.exists(sd):
        j = json.load(open(sd)); out.append({'name': 'seed (own eye + ears, no labels)', 'seed': j if isinstance(j, list) else j.get('log', j)})
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--self', required=True); ap.add_argument('--name', required=True); ap.add_argument('--profile', default='gemini')
    ap.add_argument('--episodes', type=int, default=6); ap.add_argument('--logs', nargs='*', default=[]); ap.add_argument('--world', default='baby', choices=['baby', 'toddler']); a = ap.parse_args()
    if a.world == 'toddler': WORLD = TODDLER; LIFE = run_life.life_class('toddler')
    torch.set_num_threads(int(os.environ.get('THREADS', '1'))); gemini = a.profile == 'gemini'; run_life.IRW = 192
    net = LivingNet5.load_self(a.self, steps=1, batch=4); W = probe(net, gemini, a.profile, 902)   # (2026-12-12) the self's own word count
    rec = Recorder(net, gemini, W); D = os.path.join(VIEW, 'data', a.name); os.makedirs(D, exist_ok=True)
    eps, auds, minds, voices, thoughts = [], [], [], [], []
    def take(x):
        ep, au = x; eps.append(ep); auds.append(au); minds.append(rec.mind); voices.append(rec.voice); thoughts.append(rec.thought); rec.mind = []; rec.voice = []; rec.thought = []
    for e in range(a.episodes): take(switch_episode(rec, a.profile, e))
    q = sum(x['presses'] for x in eps) / max(1, sum(len(x['frames']) for x in eps))       # how often the network pressed
    for e in range(a.episodes): take(switch_episode(rec, a.profile, e, policy='random', q=max(q, 0.02)))
    if getattr(net, 'think', False):
        for e in range(a.episodes): take(switch_episode(rec, a.profile, e, policy='think'))
    if net.talk:
        take(talk_day(rec, a.profile, 903))
        for e in range(4): take(ask_episode(rec, a.profile, e))
        if net.mouth is not None:
            for e in range(3): take(echo_episode(rec, a.profile, e))
        for st in (1, 2):
            for e in range(2): take(lesson_episode(rec, a.profile, e, st))
    else: take(carried_episode(rec, a.profile, 903))
    for i, (ep, au, mi, vo, tg) in enumerate(zip(eps, auds, minds, voices, thoughts)):
        if vo: write_mono(os.path.join(D, f'ep{i}-voice.wav'), vo); ep['voice'] = f'data/{a.name}/ep{i}-voice.wav'
        write_wav(os.path.join(D, f'ep{i}.wav'), au); ep['audio'] = f'data/{a.name}/ep{i}.wav'
        if mi: write_mono(os.path.join(D, f'ep{i}-mind.wav'), mi, each=True); ep['mind'] = f'data/{a.name}/ep{i}-mind.wav'
        if tg and any(np.abs(x).max() > 0 for x in tg): write_mono(os.path.join(D, f'ep{i}-thought.wav'), tg, each=True); ep['thought'] = f'data/{a.name}/ep{i}-thought.wav'   # its thinking, out loud for us
    net_w = sum(x['won'] for x in eps if x['kind'] == 'switch'); rnd_w = sum(x['won'] for x in eps if x['kind'] == 'random')
    fair = {'net': net_w, 'random': rnd_w, 'of': a.episodes, 'pressRate': round(q, 3),
            'wastedNet': sum(x['wasted'] for x in eps if x['kind'] == 'switch'), 'wastedRandom': sum(x['wasted'] for x in eps if x['kind'] == 'random')}
    out = {'name': a.name, 'self': a.self, 'age_days': net.age_days, 'eyeSize': net.eyes.size, 'world': world(), 'episodes': eps, 'curves': curves(a.logs),
           'fair': fair, 'mouth': net.mouth is not None, 'talk': net.talk,
           'think': {'net': sum(x['won'] for x in eps if x['kind'] == 'think'), 'of': sum(x['kind'] == 'think' for x in eps)} if getattr(net, 'think', False) else None,
           'ask': {'net': sum(x['won'] for x in eps if x['kind'] == 'ask'), 'of': sum(x['kind'] == 'ask' for x in eps)} if net.talk else None}
    os.makedirs(os.path.join(VIEW, 'data'), exist_ok=True); json.dump(out, open(os.path.join(VIEW, 'data', a.name + '.json'), 'w'))
    idx = os.path.join(VIEW, 'data', 'index.json'); names = json.load(open(idx)) if os.path.exists(idx) else []
    names = [x for x in names if x['name'] != a.name] + [{'name': a.name, 'world': a.world, 'age_days': net.age_days, 'won': net_w, 'random': rnd_w, 'of': a.episodes}]
    json.dump(names, open(idx, 'w'), indent=1); print('wrote', a.name, 'age', net.age_days, 'fair', fair)
