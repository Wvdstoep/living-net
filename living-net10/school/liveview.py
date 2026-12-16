"""liveview.py - the day it REALLY lives, moment by moment, for the 3D viewer while it happens (the Lab's 'live' days).

run_life.py calls this for runs inside living-net-eval (not trials). Each moment becomes a frame in the same shape the
viewer plays (show_episodes.Recorder.frame): where it really is, what its eyes got, the words it fills in, what was said,
what it said, whether the person understood, its act output, and two things of its OWN:
  roomBelief - which room it thinks it is in: a readout fitted on YESTERDAY's states (as in the tests; the first day: none)
  place      - its own place sense (out_place, nobody tells it the rooms): the class it puts this spot in, and how sure
The viewer draws 'place' as its own map: dots where it was, coloured by how IT divides the home.
Files (viewer/data/live/<run>/): now.json (the day being lived, rewritten every 10 moments), day-NNN.json (each lived day),
index.json (the list). Pictures are kept on every 4th moment (~2.5 MB a day).
"""
import os, json, math, time, wave, numpy as np, torch, torch.nn.functional as F


def _wav(path, x, peak=None):
    """float mono at 8 kHz -> 16-bit wav (written to a .tmp first, then swapped in)"""
    x = np.asarray(x, np.float32); pk = peak or (float(np.abs(x).max()) or 1.0); y = np.clip(x / pk * 0.8 * 32767, -32768, 32767).astype('<i2')
    t = path + '.tmp'
    with wave.open(t, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(y.tobytes())
    os.replace(t, path)


def slug(out, ev):
    if os.path.realpath(out).startswith('/app/local/runs/'): return 'curriculum_' + os.path.basename(os.path.realpath(out))   # runs live on local disk (2026-12-12), the viewer keeps its key
    return os.path.relpath(os.path.realpath(out), ev).replace(os.sep, '_')


class LiveView:
    def __init__(self, out, world, gemini, net):
        from school import show_episodes as SE
        from school.world import BABY, TODDLER, WORLDS
        SE.WORLD = WORLDS.get(world, BABY)                                 # (life 7A step 5) any named world
        from school.homelife import ALL_WORDS; self.NAMES = ALL_WORDS         # (2026-12-12) every word by id (a family self has 97)
        self.SE, self.W_ = SE, SE.WORLD; self.ev = os.path.realpath(os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval'))
        self.key = slug(out, self.ev); self.dir = os.path.join(self.ev, 'viewer', 'data', 'live', self.key); os.makedirs(self.dir, exist_ok=True)
        self.world = SE.world(); self.gemini, self.net, self.out = gemini, net, out; self.W = None; self.X, self.Y = [], []
        self.frames = []; self.day = None; self.t_write = 0; self.ears = []; self.voice = []; self.t_snd = 0   # its day's sound: what its ears got, what it said
        self.house, self.home = [], None                                   # (2026-12-13) the house from outside: things + family + its own voice at one level
        self.mind, self.thought, self.listener = [], [], None             # (2026-12-13) its inner sound every moment, its thinking's inner voice; the family's listener names what the inner voice sounds like
        rp = os.path.join(self.ev, 'viewer', 'data', 'live', 'runs.json')     # the viewer's list of runs with live days (newest first)
        try: runs = json.load(open(rp))
        except Exception: runs = []
        name = {'curriculum_1-life': 'life 4', 'curriculum_life5': 'life 5'}.get(self.key, self.key.replace('curriculum_', ''))
        me = {'key': self.key, 'name': name, 'world': world}; rest = [r for r in runs if r['key'] != self.key]
        runs = rest + [me] if self.key.startswith('real') else [me] + rest; self._jw_abs(rp, runs)   # real-data probes go last: the life comes first

    def _jw_abs(self, p, obj):
        t = p + '.tmp'
        with open(t, 'w') as f: json.dump(obj, f, separators=(',', ':'))
        os.replace(t, p)

    def _jw(self, name, obj):
        p = os.path.join(self.dir, name); t = p + '.tmp'
        with open(t, 'w') as f: json.dump(obj, f, separators=(',', ':'))
        os.replace(t, p)

    def start_day(self, day):
        if self.X:                                                          # yesterday's states -> a room readout (only for showing; never trains it)
            X, Y = torch.stack(self.X), torch.tensor(self.Y); NR = len(self.W_.rooms)
            W = torch.zeros(X.shape[1], NR, requires_grad=True); opt = torch.optim.Adam([W], 0.05)
            with torch.enable_grad():
                for _ in range(150): opt.zero_grad(); F.cross_entropy(X @ W, Y).backward(); opt.step()
            self.W = W.detach()
        self.X, self.Y, self.frames, self.day = [], [], [], day; self.ears, self.voice = [], []; self.snd = None; self.mind, self.thought = [], []; self.house = []

    @torch.no_grad()
    def frame(self, m, tick, act=None, talk=None, driver='carried', L=None):
        net, SE, c = self.net, self.SE, m['check']; h = net.h_last
        self.X.append(h.clone()); self.Y.append(int(c['room']))
        lw = torch.log_softmax(tick.hear, 0); top = torch.topk(lw, 3); i = len(self.frames)
        NR = len(self.W_.rooms)
        pl = torch.softmax(net.out_place(h), 0); pk = int(pl.argmax())
        f = {'x': round(c['x'], 3), 'y': round(c['y'], 3), 'h': round(c['h'], 3), 'room': c['room'], 'lights': c['lights'], 'lit': round(c['lit'], 2), 'hour': round(m['hour'], 2),
             'sees': c['sees'], 'closed': False, 'driver': driver, 'pressed': bool(c.get('pressed', False)),
             'words': [[self.NAMES[int(j)] if int(j) < len(self.NAMES) else f'#{int(j)}', round(float(math.exp(v)), 3)] for v, j in zip(top.values.tolist(), top.indices.tolist())],
             'heard': [w for w, _ in m['words']], 'roomBelief': [round(v, 3) for v in torch.softmax(h @ self.W, 0).tolist()] if self.W is not None else [round(1 / NR, 3)] * NR,
             'surprise': round(float(tick.surprise), 3), 'loud': round(float(np.abs(np.asarray(m['ears'], np.float32)).mean()) / 3000, 3),
             'sounding': list(getattr(L, 'heard_now', []) or []), 'place': [pk, round(float(pl[pk]), 3)],
             **({'person': [round(L.person[0], 2), round(L.person[1], 2)]} if (L is not None and driver != 'carried' and getattr(L, 'person', None) is not None) else {}), **({'alone': True} if getattr(L, 'alone_now', False) else {}), **({'nap': True} if (talk and talk.get('nap')) else {}), **({'shut': c['shut']} if c.get('shut') else {}),   # (7C)
             **({'feel': talk['feel'], 'feelEv': {k: v for k, v in talk['feelEv'].items() if v}} if talk and talk.get('feel') else {}), **({'energy': talk['energy'], 'rest': talk.get('rest')} if talk and talk.get('energy') is not None else {}),   # (life 8) the stores   # (life 7A) D,S,A,g and what moved them
             **({'dec': talk['dec'], 'exe': talk['exe'], 'cons': talk.get('cons')} if talk and talk.get('dec') else {})}   # (life 7A step 2) this moment's decision and execution; cons = what came of the LAST moment
        if i % 4 == 0:
            f['eye'] = SE.png(m['colour'])
            if self.gemini and m.get('ir'):
                from PIL import Image
                f['ir'] = SE.png(np.asarray(Image.fromarray(np.asarray(m['ir'][0])).resize((96, 72))), grey=True)
        else:
            f['eye'] = self.frames[-1].get('eye') if self.frames else None
        if talk is not None:
            f['said'] = talk['said']; f['understood'] = talk['word']; f['own'] = talk.get('own'); f['why'] = talk.get('why'); f['sayP'] = talk['sayP']; f['close'] = talk['close']
            f['agency'] = round(talk['agency'], 3) if talk.get('agency') is not None else None; f['events'] = list(c.get('events', []))
        if 'things' in c: f['things'] = c['things']; f['sib'] = c.get('sib')
        if 'curtains' in c: f['curtains'] = c['curtains']; f['broken'] = c.get('broken', [])   # (6A viewer)
        if act is not None: f['act'] = {'fwd': round(float(act['move'][0]), 3), 'turn': round(float(act['move'][2]), 1), 'press': round(float(act['press']), 2)}
        if act is not None and 'posture' in act: f['act'].update({'posture': round(float(act['posture']), 3), 'reach': round(float(act['reach']), 3), 'grasp': round(float(act['grasp']), 2)})   # (life 9 viewer, 14 Dec) the hand's act output
        if c.get('hand') is not None: f['hand'] = c['hand']                 # (life 9 viewer) posture, reach, grasp, contact, held, rear: what the body did
        l9 = {k: c.get(k) for k in ('progress9', 'speech9', 'drives', 'want', 'conflict', 'change', 'family9', 'need', 'reach', 'state9', 'press', 'lamp', 'needsClosed') if c.get(k)}   # (R1) press / lamp / closed-need records: the ledger's light credit
        if l9: f['life9'] = l9                                                 # (life 9 viewer) attention and learning, who speaks, drives and wants, the things changed, the person's doing
        self.inner(f, talk)                                              # (2026-12-13) its inner sound and its thinking, on live days too
        try:                                                                # its sound of this moment (0.5 s): the home through its ears (16 -> 8 kHz, mono), its own voice
            e = np.asarray(m['ears'], np.float32); e = e.mean(0) if e.ndim == 2 else e; e = e[:len(e) // 2 * 2].reshape(-1, 2).mean(1)
            self.ears.append(np.pad(e, (0, max(0, 4000 - len(e))))[:4000])
            w = talk.get('wav') if talk is not None else None
            self.voice.append(np.pad(np.asarray(w, np.float32), (0, max(0, 4000 - len(w))))[:4000] if w is not None else np.zeros(4000, np.float32))
        except Exception: self.ears.append(np.zeros(4000, np.float32)); self.voice.append(np.zeros(4000, np.float32))
        if not hasattr(self, 'house'): self.house, self.home = [], getattr(self, 'home', None)
        try:                                                                # (2026-12-13) the house from outside: the home's flat mix + its own voice, 16 -> 8 kHz
            hx = getattr(self.home, 'house', None)
            hx = np.zeros(4000, np.float32) if hx is None else np.asarray(hx, np.float32)[:len(hx) // 2 * 2].reshape(-1, 2).mean(1)
            hx = np.pad(hx, (0, max(0, 4000 - len(hx))))[:4000] + self.voice[-1] * 12000
            self.house.append(hx)
        except Exception: self.house.append(np.zeros(4000, np.float32))
        self.frames.append(f)
        if time.time() - self.t_write > 60: self.write_now()             # at most once a minute: the workspace is a network volume (2026-12-12)

    def inner(self, f, talk):
        """(2026-12-13) its inner sound (its mouth from its state, every moment; mindLoud = real loudness x100) and its thinking: the
        plan it kept (talk['think'], with explain) read out in words by school/thoughts.py, and the inner voice it heard while it thought"""
        net = self.net
        if net.mouth is None or getattr(net.mouth, 'version', 1) != 2: return
        try:
            with torch.no_grad(): w = np.asarray(net.mouth.waveform(net.h_last), np.float32)
            self.mind.append(np.pad(w, (0, max(0, 4000 - len(w))))[:4000]); f['mindLoud'] = round(float(np.abs(w).mean()) * 100, 2)
        except Exception: self.mind.append(np.zeros(4000, np.float32))
        th = talk.get('think') if talk is not None else None; tw = None
        if th is not None:
            try:
                from school.thoughts import thought
                th = dict(th); _, tw = thought(net, th, self.W, [r['name'] for r in self.W_.rooms], self.NAMES, self.listener, wish=th.pop('_wish', None), said=talk.get('said'))
                if tw is not None: f['thoughtLoud'] = round(float(np.abs(tw).mean()) * 100, 2)
                f['think'] = {k: v for k, v in th.items() if not k.startswith('_')}
            except Exception as e: f['think'] = {'steps': th.get('steps'), 'err': repr(e)[:80]}
        self.thought.append(np.asarray(tw, np.float32)[:4000] if tw is not None else np.zeros(4000, np.float32))

    @staticmethod
    def _loud(pieces, most=20.0):
        """its inner sound is very quiet: each 0.5 s piece is made loud enough to hear (up to `most` times; the true loudness is in the frames as mindLoud)"""
        out = []
        for p in pieces:
            m = float(np.abs(p).max()); out.append(p * min(most, 0.8 / m) if m > 1e-6 else p)
        return np.concatenate(out)

    def sound(self, base):
        """write the day's sound so far: base-ears.wav and base-voice.wav (one 0.5 s piece per moment, the viewer plays piece i at moment i)"""
        out = {}
        try:
            if self.ears: _wav(os.path.join(self.dir, base + '-ears.wav'), np.concatenate(self.ears), peak=max(20000.0, float(np.abs(np.concatenate(self.ears)).max()))); out['audio'] = f'data/live/{self.key}/{base}-ears.wav'
            if self.house and any(np.abs(v).max() > 0 for v in self.house): _wav(os.path.join(self.dir, base + '-house.wav'), np.concatenate(self.house), peak=max(20000.0, float(np.abs(np.concatenate(self.house)).max()))); out['house'] = f'data/live/{self.key}/{base}-house.wav'   # (2026-12-13)
            if any(np.abs(v).max() > 0 for v in self.voice): _wav(os.path.join(self.dir, base + '-voice.wav'), np.concatenate(self.voice)); out['voice'] = f'data/live/{self.key}/{base}-voice.wav'
            if self.mind and any(np.abs(v).max() > 0 for v in self.mind): _wav(os.path.join(self.dir, base + '-mind.wav'), self._loud(self.mind), peak=1.0); out['mind'] = f'data/live/{self.key}/{base}-mind.wav'   # (2026-12-13)
            if self.thought and any(np.abs(v).max() > 0 for v in self.thought): _wav(os.path.join(self.dir, base + '-thought.wav'), self._loud(self.thought), peak=1.0); out['thought'] = f'data/live/{self.key}/{base}-thought.wav'
        except Exception: pass
        return out

    def _doc(self, title, state, extra=None):
        ep = {'kind': 'live', 'talk': True, 'title': title, 'frames': self.frames, 'state': state, **(extra or {})}
        return {'name': f'live/{self.key}/', 'age_days': self.day, 'eyeSize': getattr(self.net.eyes, 'size', 64), 'self': self.out, 'world': self.world, 'live': True, 'episodes': [ep]}

    def write_now(self, state='living'):
        self.t_write = time.time()
        if not self.frames: return
        if state != 'living' or time.time() - self.t_snd > 60 or not getattr(self, 'snd', None):   # the sound so far, about once a minute
            self.t_snd = time.time(); self.snd = {k: v + f'?n={len(self.frames)}' for k, v in self.sound('now').items()}
        self._jw('now.json', self._doc(f'Day {self.day} as it lives it now ({len(self.frames)} moments so far)', state, {'updated': time.strftime('%H:%M:%S UTC', time.gmtime()), **self.snd}))

    def sleeping(self):
        self.write_now('sleeping')

    def end_day(self, rec):
        """rec: this day's line of the run's log (night, lessons, echo, talk ...)"""
        if not self.frames: return
        d = self.day; ex = {'night': rec.get('night'), 'lessons': rec.get('lessons'), 'echo': rec.get('echo'), 'talkDay': rec.get('talk'), 'lab': rec.get('lab'), 'energyDay': rec.get('energy'), 'aloneDay': rec.get('alone'), 'helpDay': rec.get('help'), **self.sound(f'day-{d:03d}')}   # (life 8) the stores' day, alone and help stats for the new viewer
        self._jw(f'day-{d:03d}.json', self._doc(f'Day {d} as it lived it ({len(self.frames)} moments)', 'lived', ex))
        self._jw('now.json', self._doc(f'Day {d} as it lived it - now asleep / starting day {d + 1}', 'slept', ex))
        ip = os.path.join(self.dir, 'index.json')
        try: idx = json.load(open(ip))
        except Exception: idx = []
        idx = [x for x in idx if x['day'] != d] + [{'day': d, 'moments': len(self.frames), 'night': (rec.get('night') or {}).get('kept') if isinstance(rec.get('night'), dict) else None,
                                                   'said': (rec.get('talk') or {}).get('said'), 'understood': (rec.get('talk') or {}).get('understood'), 'test': False,
                                                   'energy': rec.get('energy'), 'feel': {k: v for k, v in ((rec.get('talk') or {}).get('feel') or {}).items() if k in ('minE', 'minR', 'cries', 'bumps', 'n', 'sumH', 'sumT', 'sumY')}, 'alone': {k: v for k, v in (rec.get('alone') or {}).items() if k in ('moments', 'moved', 'calls', 'lost', 'answered', 'aloneDay')}}]   # (life 8)
        self._jw('index.json', sorted(idx, key=lambda x: x['day']))

    def ledger(self, life, today, probes=None):
        """(life 10 step A) the ledger of its life so far, for the viewer's per-thing timeline: per thing the days with visits, lifts, opens, pushes, sightings;
        the mornings; the grip by week. Written once a night, small."""
        self._jw('ledger.json', {'updated': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'day': today.get('day'), 'life': life, 'probes': probes,
                                 'today': {n: {k: t[k] for k in ('seen', 'visits', 'visitsSight', 'visitsMemory', 'lifts', 'opens', 'closes', 'pushes', 'touches', 'holdMoments', 'gripKept') if k in t} for n, t in today['things'].items()}})

    def mark_test(self, day):
        ip = os.path.join(self.dir, 'index.json')
        try:
            idx = json.load(open(ip))
            for x in idx:
                if x['day'] == day: x['test'] = True
            self._jw('index.json', idx)
        except Exception: pass
