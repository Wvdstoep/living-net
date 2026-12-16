"""caregiver.py - the caregiver app (15 Dec 2026, the user): YOU are the caregiver of a saved self in its own copy of the home.

A COPY of the newest saved self (self.pt + its diary + word bank, copied once to /app/local/runs/caregiver) lives here. The house
and the things are the same as in its life (home.json copied too). You carry it (one key = one step), put it down (then its
OWN commands drive it), press the light where you stand, speak to it with your microphone (your voice enters its ears as
sound at 0.7 m, nothing else: the same rule as its life), or say one of the home's recorded words. A day is N moments
(default 1000); the hour runs 06:00 -> 22:30 over the day. Moments you do not fill can be filled by the house (toggle
'house'): a visit to a thing with the family naming it, or an alone stretch. Every moment is recorded like a live day
(frames + the sounds) under /app/local/runs/caregiver/live/day-NNN.json; your voice of the day is kept under
/app/local/runs/caregiver/voice (private: never under viewer/, never to the box). The night is the life's own night
(net.sleep) when 'night' is on; the self and the house are saved after it. Nothing here touches the life run's files.

Commands: files in <io>/in/*.json from server.js: {cmd, ...}
  fwd back left right | carry free | light | say {word} | pause | play | endday | quit
  set {key, value}: moments (200-3000), house (bool), alone (0-300: moments of each alone stretch the house may insert),
                    family (bool: the family is home), variations (bool: broken switches / shut doors / phone moved),
                    night (bool), beside (bool: a night / a start is allowed while a life run is alive), night_steps (2-200)
Your voice: files <io>/mic/*.pcm (int16, 16 kHz, mono) from server.js.
Output (small, for the UI, in <data>): state.json, tail.json (last 8 frames), world.json, index.json (days), log.json
"""
import os, sys, io, json, time, glob, wave, base64, math, shutil, argparse, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--code', default='/app/workspace/living-net9', help='the code copy the self was made with (read only)')
ap.add_argument('--self', dest='self_', default='', help='the self.pt to copy from (default: the newest of the current lab run)')
ap.add_argument('--out', default='/app/local/runs/caregiver', help='this copy: self.pt, diary, home.json, live days, voice')
ap.add_argument('--data', default='', help='small files for the UI (default: <app>/data)')
ap.add_argument('--io', default='', help='commands and microphone files from server.js (default: <app>/io)')
ap.add_argument('--moments', type=int, default=1000); ap.add_argument('--tick', type=float, default=0.6, help='seconds per moment at least')
ap.add_argument('--night_steps', type=int, default=96); ap.add_argument('--lr', type=float, default=0.0006)
ap.add_argument('--beside', action='store_true', help='allow starting while a life run is alive (memory!)')
ap.add_argument('--idle_min', type=float, default=30, help='pause by itself after this many minutes without any input')
ap.add_argument('--fresh', action='store_true', help='copy the self again even if a copy exists here')
ap.add_argument('--night', type=int, default=1, help='1: the night trains (default), 0: off at the start (the panel can turn it on)')
ap.add_argument('--house', type=int, default=1, help='1: the house fills idle moments (default), 0: off at the start')
ap.add_argument('--autoplay', action='store_true', help='start living at once (no play press needed)')
a = ap.parse_args()

APP = os.path.dirname(os.path.abspath(__file__)); DATA = a.data or os.path.join(APP, 'data'); IO = a.io or os.path.join(APP, 'io')
IN, MIC = os.path.join(IO, 'in'), os.path.join(IO, 'mic')
for d in (DATA, IN, MIC, a.out, os.path.join(a.out, 'live'), os.path.join(a.out, 'voice')): os.makedirs(d, exist_ok=True)
sys.path.insert(0, a.code)
EV = os.path.realpath(os.path.join(APP, '..'))


def jw(p, obj):
    t = p + '.tmp'
    with open(t, 'w') as f: json.dump(obj, f, separators=(',', ':'))
    os.replace(t, p)


LOG = []
def note(s):
    LOG.append(time.strftime('%H:%M:%S ', time.gmtime()) + s); print(s, flush=True)
    del LOG[:-60]


def life_alive():
    """pids of life runs (school/run_life.py) alive now: never ours"""
    try: out = subprocess.run(['ps', '-eo', 'pid,stat,args'], capture_output=True, text=True).stdout.splitlines()
    except Exception: return []
    return [int(l.split()[0]) for l in out[1:] if 'school/run_life.py' in l and 'Z' not in l.split()[1] and not l.split(None, 2)[2].startswith(('sh ', '/bin/sh'))]


def free_mb():
    try:
        kb = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo') if ':' in l}; return kb.get('MemAvailable', 0) // 1024
    except Exception: return 0


STATE_P = os.path.join(DATA, 'state.json')
def state(st, **k):
    jw(STATE_P, {'state': st, 'at': time.strftime('%H:%M:%S UTC', time.gmtime()), 'pid': os.getpid(), 'log': LOG[-20:], **k})


state('loading')
# ------------------------------------------------------------------ which self
settings = {}
try: settings = json.load(open(os.path.join(EV, 'viewer', 'lab', 'settings.json')))
except Exception: pass
src_self = a.self_
if not src_self:
    tgt = settings.get('target')
    if tgt and os.path.exists(os.path.join(tgt, 'self.pt')): src_self = os.path.join(tgt, 'self.pt')
if not src_self or not os.path.exists(src_self): state('failed', error='no self.pt to start from'); sys.exit(1)
src_dir = os.path.dirname(os.path.abspath(src_self)); my_self = os.path.join(a.out, 'self.pt')
if a.fresh or not os.path.exists(my_self):
    note(f'copying the self from {src_dir} (self.pt, diary, word bank, house)')
    shutil.copyfile(src_self, my_self + '.part'); os.replace(my_self + '.part', my_self)
    for extra in ('wordbank.pt', 'home.json', 'log.json'):
        p = os.path.join(src_dir, extra)
        if os.path.exists(p): shutil.copyfile(p, os.path.join(a.out, extra))
    dd = os.path.join(src_dir, 'diary')
    if os.path.isdir(dd):
        if os.path.isdir(os.path.join(a.out, 'diary')): shutil.rmtree(os.path.join(a.out, 'diary'))
        shutil.copytree(dd, os.path.join(a.out, 'diary'))
    json.dump({'from': src_self, 'copied': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}, open(os.path.join(a.out, 'origin.json'), 'w'))
    for f in glob.glob(os.path.join(a.out, 'live', '*.json')): os.remove(f)
    for f in glob.glob(os.path.join(a.out, 'voice', '*.wav')): os.remove(f)
origin = json.load(open(os.path.join(a.out, 'origin.json'))) if os.path.exists(os.path.join(a.out, 'origin.json')) else {'from': src_self}

if life_alive() and not a.beside: state('refused', error='a life run is alive; start with --beside (memory) or wait'); sys.exit(2)
if free_mb() < 2500: state('refused', error=f'only {free_mb()} MB memory free'); sys.exit(2)

# ------------------------------------------------------------------ the self, the home, the talk
import torch
torch.set_num_threads(int(os.environ.get('THREADS', '1')))
from livingnet.net5 import LivingNet5
from school.run_life import life_class, world_words, listener, home_restore, home_save
from school.talk import Talk
from school.liveview import LiveView
from school import homelife as HL
from school import soundworld as sw
HL.PHOTOS = 'pano'
WORLD = 'baby9'
net = LivingNet5.load_self(my_self, steps=a.night_steps, batch=16, seed=7, lr=a.lr, V=len(world_words(WORLD, True)), mouth=2, think=True)
net.press_cost = 0.5; net.praise_on = False
wb = os.path.join(a.out, 'wordbank.pt'); net.word_bank = torch.load(wb, weights_only=False) if os.path.exists(wb) else []
age0 = net.age_days
note(f'self loaded: day {age0}, from {origin.get("from")}')
home = life_class(WORLD)(7000 + age0, 'gemini', real='train', ir_width=192, practice=0, talk=True, lessons=0, family=True)
hp = os.path.join(a.out, 'home.json')
if os.path.exists(hp):
    try: home_restore(home, json.load(open(hp))); note('the same house as in its life')
    except Exception as e: note('house not restored: ' + repr(e))
HL.LAYOUT.update(home.layout)
home.ladder_on = False; home.echo = 0; home.lenient = 0.15; home.sub_p = 0.25; home.alone_len = 0; home.alone_day = False
if hasattr(home, 'approach_pairs'): home.approach_pairs = 0
if hasattr(home, 'alone_feed'): home.alone_feed = 'before'
lis = listener('train', WORLD, True)
WORDS = sorted(w for w in world_words(WORLD, True) if w in getattr(home, 'spoken', {}))


class Recorder(LiveView):
    """the live writer of a life, pointed at this copy's own folder (never the viewer's live list)"""
    def __init__(self, out, world, net):
        from school import show_episodes as SE
        from school.world import BABY, WORLDS
        SE.WORLD = WORLDS.get(world, BABY)
        from school.homelife import ALL_WORDS; self.NAMES = ALL_WORDS
        self.SE, self.W_ = SE, SE.WORLD; self.ev = EV; self.key = 'caregiver'; self.dir = os.path.join(out, 'live'); os.makedirs(self.dir, exist_ok=True)
        self.world = SE.world(); self.gemini, self.net, self.out = True, net, out; self.W = None; self.X, self.Y = [], []
        self.frames = []; self.day = None; self.t_write = 0; self.ears = []; self.voice = []; self.t_snd = 0
        self.house, self.home = [], None; self.mind, self.thought, self.listener = [], [], None


rec = Recorder(a.out, WORLD, net); rec.listener = lis; rec.home = home
jw(os.path.join(DATA, 'world.json'), {'world': rec.world, 'self': origin.get('from'), 'age_days': age0, 'words': WORDS})


def wav_b64(w8k):
    b = io.BytesIO(); x = (np.clip(np.asarray(w8k, np.float32), -1, 1) * 32000).astype(np.int16)
    with wave.open(b, 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000); f.writeframes(x.tobytes())
    return base64.b64encode(b.getvalue()).decode()


# ------------------------------------------------------------------ your voice: the microphone into its ears
MICBUF = np.zeros(0, np.int16); MICDAY = []; NSEC = int(home.sec * sw.SR)
def mic_pull():
    global MICBUF
    for fp in sorted(glob.glob(os.path.join(MIC, '*.pcm'))):
        try: x = np.frombuffer(open(fp, 'rb').read(), dtype='<i2')
        except Exception: x = np.zeros(0, np.int16)
        try: os.remove(fp)
        except OSError: pass
        if len(x): MICBUF = np.concatenate([MICBUF, x])
    if len(MICBUF) > sw.SR * 20: MICBUF = MICBUF[-sw.SR * 20:]          # never more than 20 s behind


def mic_chunk():
    """this moment's half second of your voice, or None when you are quiet"""
    global MICBUF
    if len(MICBUF) < NSEC: return None
    x, MICBUF = MICBUF[:NSEC], MICBUF[NSEC:]
    if np.abs(x.astype(np.float32)).max() < 1500: return None           # quiet: nothing enters (speech peaks far above this)
    return x


_hear0 = home.hear
def hear_with_you(voices=(), moving=False):
    mix = _hear0(voices, moving).astype(np.float32); x = CUR.get('mic')
    if x is not None:
        xf = x.astype(np.float32); xf = xf / max(1.0, np.abs(xf).max()) * 16000
        if home.driver == 'carrier' or home.person is None: a_ = 0.0
        else: a_ = math.atan2(home.person[1] - home.y, home.person[0] - home.x) - home.h
        mix += sw.at(xf.astype(np.int16), 0.7, float(np.clip(-math.sin(a_), -1, 1))).astype(np.float32)
        try: home._house(xf)
        except Exception: pass
        if getattr(home, 'speech_now', None) is None: home.speech_now = xf.copy()
        MICDAY.append(x.copy())
    return np.clip(mix, -32768, 32767).astype(np.int16)
home.hear = hear_with_you


# ------------------------------------------------------------------ the day
T = {'moments': a.moments, 'house': bool(a.house), 'alone': 60, 'family': True, 'variations': False, 'night': bool(a.night), 'beside': bool(a.beside), 'night_steps': a.night_steps}
CUR = {'mic': None}
lp = os.path.join(DATA, 'log.json')
log = json.load(open(lp)) if os.path.exists(lp) else {'days': [], 'from': origin.get('from')}
if log.get('from') != origin.get('from'): log = {'days': [], 'from': origin.get('from')}
idx_p = os.path.join(DATA, 'index.json')


def day_start(day):
    global tk, ts, seg, pending, said_next, n, carried_since
    net.new_day(); net.mem.day = day; home.lesson_stats = {'tries': 0, 'wins': 0}; home.echo_stats = {'games': 0, 'tries': 0, 'praised': 0}
    home.ladder_stats = {}; home.family_stats = {'sentences': 0, 'subtitled': 0, 'words': 0}; home.call_stats = {'calls': 0, 'answered': 0}
    home.day += 1; home.circumstances()
    home.circ['family_here'] = bool(T['family'])
    if not T['variations']:
        home.circ['broken'] = set()
        if hasattr(home, 'shut'): home.shut = set()
    home.x, home.y, home.h = 1.2, 6.6, -math.pi / 2; home.lights = [False] * len(home.w.rooms); home.driver = 'carrier'; home.person = None
    home.events = ['today: you are the caregiver' + ('' if T['family'] else ', the family is out')]
    tk = Talk(net, home, True, lis, seed=7000 + day); tk.nap_on = True; tk.explain = True
    rec.start_day(day); rec.frames = []; MICDAY.clear()
    ts = {'said': 0, 'understood': 0, 'words': {}, 'own': {}, 'free': 0, 'carried': 0, 'presses': 0, 'bumps': 0, 'lifts': 0, 'yourMoments': 0, 'houseMoments': 0, 'youSpoke': 0, 'youSaidWords': 0, 'lightsByYou': 0}
    seg = None; pending = []; said_next = []; n = 0; carried_since = 0
    home.speak('morning', p=0.8)
    note(f'day {day} begins: {T["moments"]} moments, ' + ('the family is home' if T['family'] else 'nobody home but you'))


def house_segment():
    """one piece of the house's own day: an alone stretch, or a visit to a thing with the family naming it and a put-down"""
    rng = home.rng
    if T['alone'] > 0 and rng.random() < 0.3:
        home.events.append('house: they leave it alone for a while'); yield from home.alone(int(T['alone'])); return
    things = [t for t in home.things_now() if not home._quiet(t[0])]
    if not things: return
    t = things[int(rng.integers(len(things)))]; home.events.append(f'house: a visit to the {t[0]}')
    for mv, said, p in home.walk(t[2], t[3], stop=home.view_stop(t)): yield mv, said, p
    home.h = math.atan2(t[3] - home.y, t[2] - home.x)
    for k in range(2):
        said = []; home.speak(t[0], p=0.8 if k == 0 else 0.35)
        seen = home.sees()
        if seen and not home._quiet(seen) and rng.random() < 0.3: said.append((seen, 0))
        turn = float(rng.uniform(-15, 15)); home.step(0, turn); yield (0.0, 0.0, turn, 0.0), said, False
    home.events.append('put down'); yield from home.put_down(n=int(rng.integers(15, 31)), back=False, asked=False)


def save_all():
    net.save_self(my_self + '.part'); os.replace(my_self + '.part', my_self); home_save(home, a.out); torch.save(net.word_bank, wb)


def day_end(day, how):
    from livingnet.diskdiary import rss_mb
    rec.frames and rec.write_now('sleeping')
    if MICDAY:
        with wave.open(os.path.join(a.out, 'voice', f'day-{day:03d}.wav'), 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(sw.SR); f.writeframes(np.concatenate(MICDAY).tobytes())
    d = {'day': day, 'moments': n, 'how': how, 'talk': ts, 'toggles': dict(T), 'mem': {'day': rss_mb()[0]}, 'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}
    for nm, fn in (('needs', 'needs_stats'), ('change', 'change_stats'), ('speech', 'speech_stats'), ('wants', 'wants_stats'), ('progress9', 'progress9_stats'), ('family9', 'family9_stats')):
        try:
            if hasattr(home, fn): d[nm] = getattr(home, fn)()
        except Exception as e: d[nm] = {'error': repr(e)}
    if T['night'] and (T['beside'] or not life_alive()) and free_mb() > 2500:
        state('night', day=day, moments=n); note(f'night {day}: {net.steps} learning steps'); t0 = time.time()
        try: st = net.sleep(); d['night'] = st.get('night'); d['nightMin'] = round((time.time() - t0) / 60, 1); note(f'night done in {d["nightMin"]} min: kept {(st.get("night") or {}).get("kept")}')
        except Exception as e: d['night'] = {'error': repr(e)}; note('night failed: ' + repr(e))
    else:
        d['night'] = None; note('no night tonight' + ('' if T['night'] else ' (night off)') + ('' if T['beside'] or not life_alive() else ' (a life run is alive; allow "beside" to train anyway)'))
        net.age_days += 1
    d['mem']['night'] = rss_mb()[0]
    try: save_all(); note('the self and the house are saved')
    except Exception as e: note('save failed: ' + repr(e))
    d['mem']['save'] = rss_mb()[0]
    log['days'].append(d); jw(lp, log); rec.end_day(d)
    idx = [{'day': x['day'], 'moments': x['moments'], 'night': (x.get('night') or {}).get('kept') if isinstance(x.get('night'), dict) else None, 'said': x['talk']['said'], 'understood': x['talk']['understood'], 'youSpoke': x['talk'].get('youSpoke'), 'how': x.get('how')} for x in log['days']]
    jw(idx_p, idx)


# ------------------------------------------------------------------ the loop
for f in glob.glob(os.path.join(IN, '*.json')) + glob.glob(os.path.join(MIC, '*.pcm')): os.remove(f)
day = (log['days'][-1]['day'] + 1) if log['days'] else age0 + 1
running, paused_at = bool(a.autoplay), time.time(); last_in = time.time(); seq = 0; tail = []
tk = ts = seg = None; pending = []; said_next = []; n = 0; carried_since = 0
day_start(day)


def st_now(s='living'):
    state(s, day=day, moments=n, of=T['moments'], hour=round(home.hour, 2), driver=home.driver, running=running, toggles=T, words=WORDS, age=net.age_days, free=free_mb(),
          life=bool(life_alive()), talk={k: ts[k] for k in ('said', 'understood', 'free', 'carried', 'youSpoke', 'lightsByYou')}, mic=len(MICBUF) / sw.SR, segment=bool(seg), self_from=origin.get('from'))


st_now('paused'); note('ready: press play')
while True:
    for fp in sorted(glob.glob(os.path.join(IN, '*.json'))):
        try: c = json.load(open(fp))
        except Exception: c = {}
        try: os.remove(fp)
        except OSError: pass
        last_in = time.time(); k = c.get('cmd')
        if k in ('fwd', 'back', 'left', 'right'):
            if home.driver != 'carrier':  # you walk: pick it up first
                home.driver = 'carrier'; home.events.append('picked up (by you)')
            pending.append(k); seg = None
        elif k == 'carry':
            if home.driver == 'self': home.driver = 'carrier'; home.person = None; home.events.append('picked up (by you)'); note('you picked it up'); seg = None
        elif k == 'free':
            if home.driver == 'carrier': home.driver = 'self'; home.person = (home.x, home.y); home.events.append('put down (by you): its own commands move it'); note('you put it down'); seg = None
        elif k == 'light':
            r = home.w.room_of(home.x, home.y); home.lights[r] = not home.lights[r]; home.light_by = 'person'; ts['lightsByYou'] += 1
            home.events.append(f'you put the light {"on" if home.lights[r] else "off"}'); note(f'light {"on" if home.lights[r] else "off"} in the {home.w.ROOMS[r]}')
        elif k == 'say' and c.get('word') in WORDS: said_next.append((c['word'], 0)); ts['youSaidWords'] += 1; note(f'you said "{c["word"]}" (the home\'s recording)')
        elif k == 'play': running = True; note('play')
        elif k == 'pause': running = False; note('paused')
        elif k == 'endday': note('you end the day now'); n = T['moments']
        elif k == 'set':
            key, v = c.get('key'), c.get('value')
            if key == 'moments': T['moments'] = int(min(3000, max(200, int(v))))
            elif key == 'alone': T['alone'] = int(min(300, max(0, int(v))))
            elif key == 'night_steps': T['night_steps'] = int(min(200, max(2, int(v)))); net.steps = T['night_steps']
            elif key in ('house', 'family', 'variations', 'night', 'beside'):
                T[key] = bool(v)
                if key == 'family': home.circ['family_here'] = bool(v); home.events.append('the family is ' + ('home' if v else 'out'))
            note(f'set {key} = {T.get(key)}')
        elif k == 'quit':
            note('you end the session: the day so far is kept, the self saved'); day_end(day, 'quit'); state('ended'); sys.exit(0)
    if not running:
        st_now('paused'); time.sleep(0.3); continue
    if time.time() - last_in > a.idle_min * 60: running = False; note('paused by itself: no input for a while'); continue
    tt = time.time(); mic_pull(); CUR['mic'] = mic_chunk()
    if CUR['mic'] is not None: ts['youSpoke'] += 1
    home.hour = 6.0 + 16.5 * min(1.0, n / max(1, T['moments']))
    # whose moment is it: yours (a key, or you carry/stand), the house's (a segment), or its own (put down)
    if pending and home.driver == 'carrier':
        k = pending.pop(0); fwd, turn = {'fwd': (0.4, 0.0), 'back': (-0.3, 0.0), 'left': (0.0, -30.0), 'right': (0.0, 30.0)}[k]
        mv, _ = home.step(fwd, turn); move, said = (mv, 0.0, turn, 0.0), []; ts['yourMoments'] += 1; carried_since = n
    elif seg is not None:
        try: move, said, p = next(seg); ts['houseMoments'] += 1
        except StopIteration: seg = None; move, said = (0.0, 0.0, 0.0, 0.0), []
    elif home.driver == 'self':
        move, said, p = home._free_step(); ts['free'] += 1; ts['presses'] += int(bool(p))
    else:
        if T['house'] and n - carried_since > 8 and time.time() - last_in > 6:      # you hold it and do nothing: the house goes on
            seg = house_segment(); move, said = (0.0, 0.0, 0.0, 0.0), []
        else: move, said = (0.0, 0.0, 0.0, 0.0), []; ts['carried'] += 1
    said = list(said) + said_next; said_next = []
    m = home.moment(move, said)
    if m['check'].get('bump'): ts['bumps'] += 1
    r = tk.moment(m); n += 1; ts['said'] += r['said']
    if r['word']: ts['understood'] += 1; ts['words'][r['word']] = ts['words'].get(r['word'], 0) + 1
    if r['said'] and r.get('own'): ts['own'][r['own']] = ts['own'].get(r['own'], 0) + 1
    drv = 'self' if r['free'] else 'carried'
    rec.frame(m, r['tick'], act=r['act'], talk=r, driver=drv, L=home)
    f = dict(rec.frames[-1]); seq += 1; f['seq'] = seq; f['you'] = {'carrying': home.driver == 'carrier', 'spoke': CUR['mic'] is not None}
    if f.get('eye') is None and tail: f['eye'] = tail[-1].get('eye')
    if r['wav'] is not None: f['voice'] = wav_b64(r['wav'])
    tail.append(f); tail = tail[-8:]
    jw(os.path.join(DATA, 'tail.json'), {'seq': seq, 'frames': tail, 'driver': home.driver, 'day': day, 'n': n})
    if n % 5 == 0: st_now()
    if n >= T['moments']:
        day_end(day, 'full'); day += 1; day_start(day); tail = []
        if T['night'] is False: pass
    time.sleep(max(0.0, a.tick - (time.time() - tt)))
