"""play.py - B, play mode (owner 2026-12-11): the person in the viewer IS the person in its home.

A COPY of a saved self lives in the 3D home in real time (a moment about every 0.7 s). The person (you, in the viewer)
carries it (arrow keys), puts it down (then ITS OWN commands drive it), picks it up, presses the light where you stand,
and says words to it (the home's real recordings of that word). It hears you and itself, decides, speaks with its own
mouth; you see and hear all of it. With 'follow its words' on, the person reacts to words a listener understands
('stop' -> put down, 'go' -> picked up, 'on' in the dark -> light), as in its life.
It does NOT learn here: no night, nothing is saved, the life run's files are never written (its diary is a fresh one
in memory). Ends by itself after 10 minutes without input, or after 60 minutes.
Commands: files in viewer/lab/play/in/*.json (from viewer/server.js), {cmd: fwd|back|left|right|carry|free|light|say|follow|pause|quit, word, on}
Output: viewer/data/play/tail.json (the last 8 frames, with seq) and state.json.
"""
import os, sys, io, json, time, glob, wave, base64, argparse, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5
from school.run_life import life_class, world_words, listener
from school.talk import Talk
from school.liveview import LiveView

EV = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'living-net-eval'))
IN = os.path.join(EV, 'viewer', 'lab', 'play', 'in'); OUT = os.path.join(EV, 'viewer', 'data', 'play')


def jw(p, obj):
    t = p + '.tmp'
    with open(t, 'w') as f: json.dump(obj, f, separators=(',', ':'))
    os.replace(t, p)


def wav_b64(w8k):
    b = io.BytesIO(); x = (np.clip(np.asarray(w8k, np.float32), -1, 1) * 32000).astype(np.int16)
    with wave.open(b, 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000); f.writeframes(x.tobytes())
    return base64.b64encode(b.getvalue()).decode()


class PlayView(LiveView):
    """the live writer, pointed at data/play (not on the list of live runs); only the newest frames are written"""
    def __init__(self, world, net):
        from school import show_episodes as SE
        from school.world import BABY, TODDLER
        SE.WORLD = TODDLER if world == 'toddler' else BABY
        self.SE, self.W_ = SE, SE.WORLD; self.ev = EV; self.key = 'play'; self.dir = OUT; os.makedirs(OUT, exist_ok=True)
        self.world = SE.world(); self.gemini, self.net, self.out = True, net, 'play'; self.W = None; self.X, self.Y = [], []
        self.frames = []; self.day = net.age_days; self.t_write = 0; self.seq = 0

    def write_now(self, state='living'): pass

    def push(self, f):
        self.seq += 1; f['seq'] = self.seq; self.frames.append(f); self.frames = self.frames[-8:]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--self', required=True); ap.add_argument('--world', default='baby'); ap.add_argument('--name', default='')
    ap.add_argument('--tick', type=float, default=0.7); ap.add_argument('--idle_min', type=float, default=10); ap.add_argument('--max_min', type=float, default=60); a = ap.parse_args()
    os.makedirs(IN, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(IN, '*.json')): os.remove(f)
    jw(os.path.join(OUT, 'state.json'), {'state': 'loading', 'self': a.name, 'at': time.strftime('%H:%M:%S UTC', time.gmtime())})
    net = LivingNet5.load_self(a.self, steps=2, batch=16, seed=7, mouth=2, think=True)   # (2026-12-12) the self's own word count (a family self has 97)
    net.diary = {k: [] for k in net.diary}                               # a fresh diary in memory: the life run's diary files are never touched
    age = net.age_days; torch.set_grad_enabled(False)
    home = life_class(a.world)(7000 + age, 'gemini', real='train', ir_width=192, talk=True); home.lenient = 0.15; home.listening = 1.0; home.own_will = 0.0
    tk = Talk(net, home, True, listener('train', a.world), explore=0.0, seed=7); net.new_day()
    pv = PlayView(a.world, net)
    home.hour = 10.0; home.lights = [True] * len(home.w.rooms); home.driver = 'carrier'
    follow, paused, pending, said_next = True, False, [], []
    t0 = last_in = time.time(); n = 0; log = []
    def state(s, **k): jw(os.path.join(OUT, 'state.json'), {'state': s, 'self': a.name, 'age': age, 'world': a.world, 'moments': n, 'driver': home.driver, 'follow': follow, 'paused': paused,
                                                            'words': list(world_words(a.world)), 'log': log[-12:], 'at': time.strftime('%H:%M:%S UTC', time.gmtime()), 'pid': os.getpid(), **k})
    def note(s): log.append(time.strftime('%H:%M:%S ', time.gmtime()) + s)
    note(f'play started: a copy of {a.name} (day {age}); you carry it'); state('playing', world=pv.world)
    jw(os.path.join(OUT, 'world.json'), {'world': pv.world, 'self': a.name, 'age_days': age})
    while True:
        for fp in sorted(glob.glob(os.path.join(IN, '*.json'))):            # the person's input
            try: c = json.load(open(fp))
            except Exception: c = {}
            try: os.remove(fp)
            except OSError: pass
            last_in = time.time(); k = c.get('cmd')
            if k in ('fwd', 'back', 'left', 'right'): pending.append(k)
            elif k == 'carry' and home.driver == 'self': home.driver = 'carrier'; home.events.append('picked up (by you)'); note('you picked it up')
            elif k == 'free' and home.driver == 'carrier': home.driver = 'self'; home.events.append('put down (by you): its own commands move it'); note('you put it down')
            elif k == 'light':
                r = home.w.room_of(home.x, home.y); home.lights[r] = not home.lights[r]; home.events.append(f'you put the light {"on" if home.lights[r] else "off"}'); note(f'light {"on" if home.lights[r] else "off"} in {home.w.ROOMS[r]}')
            elif k == 'say' and c.get('word') in world_words(a.world): said_next.append((c['word'], 0)); note(f'you said "{c["word"]}"')
            elif k == 'follow': follow = bool(c.get('on')); note('you follow its words' if follow else 'you ignore its words')
            elif k == 'pause': paused = bool(c.get('on')); note('paused' if paused else 'go on')
            elif k == 'quit': note('you ended the play'); state('ended'); sys.exit(0)
        if time.time() - last_in > a.idle_min * 60 or time.time() - t0 > a.max_min * 60:
            note('ended by itself (no input for a while, or the hour is up)'); state('ended'); sys.exit(0)
        if paused: state('paused'); time.sleep(0.3); continue
        tt = time.time()
        if home.driver == 'carrier':                                     # you carry it: your move this moment (one key = one step)
            k = pending.pop(0) if pending else None
            fwd, turn = {'fwd': (0.4, 0.0), 'back': (-0.3, 0.0), 'left': (0.0, -30.0), 'right': (0.0, 30.0)}.get(k, (0.0, 0.0))
            mv, _ = home.step(fwd, turn); move = (mv, 0.0, turn, 0.0)
        else:                                                            # put down: its own commands from the moment before
            pending.clear(); fwd, turn, press = home.cmd; mv, p = home.step(fwd, turn, press); move = (mv, 0.0, turn, 1.0 if press else 0.0)
            if p: home.events.append('it pressed the switch: light ' + ('on' if home.lights[home.w.room_of(home.x, home.y)] else 'off'))
        m = home.moment(move, said_next); said_next = []
        r = tk.moment(m); n += 1
        if r['said']: note('it spoke' + (f': you understood "{r["word"]}"' if r['word'] else (f' - almost "{tk.listener.guess}" ({r["close"]:.2f})' if getattr(tk.listener, 'guess', None) else ' - not a word yet')))
        if follow and home.robot_said:                                   # the person reacts to an understood word, as in its life
            w = home.robot_said
            if w == 'stop' and home.driver == 'carrier': home.driver = 'self'; home.events.append('understood stop: put down'); said_next.append(('yes', 0)); note('it said stop: you put it down')
            elif w == 'go' and home.driver == 'self': home.driver = 'carrier'; home.events.append('understood go: picked up'); said_next.append(('yes', 0)); note('it said go: you pick it up')
            elif w == 'on' and home.dark_here():
                rr = home.w.room_of(home.x, home.y); home.lights[rr] = True; home.events.append('understood on: the light goes on'); said_next.append(('yes', 0)); note('it said on in the dark: light on')
        pv.frame(m, r['tick'], act=r['act'], talk=r, driver='self' if home.driver == 'self' else 'carried', L=home)
        f = pv.frames.pop(); f['eye'] = pv.SE.png(m['colour'])
        if m.get('ir'):
            from PIL import Image
            f['ir'] = pv.SE.png(np.asarray(Image.fromarray(np.asarray(m['ir'][0])).resize((96, 72))), grey=True)
        if r['wav'] is not None: f['voice'] = wav_b64(r['wav'])
        pv.push(f); pv.X, pv.Y = [], []
        jw(os.path.join(OUT, 'tail.json'), {'seq': pv.seq, 'frames': pv.frames, 'driver': home.driver, 'paused': paused})
        if n % 5 == 0: state('playing')
        time.sleep(max(0.0, a.tick - (time.time() - tt)))
