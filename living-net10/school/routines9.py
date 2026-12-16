"""(life 9 step 5) the family that wants things. The caregiver pursues visible goals in front of the baby, with the same world of things
and the same hand (things9): looks for the keys (the wrong place first), carries the cup to the tap and back (sometimes drops it, says so,
does it again), fails to open the jar and tries again, stacks the blocks, topples them, laughs, builds again, tidies up in the evening.
Every routine is goal announced, attempts, failure, success and pleasure shown (voice and a look at the baby), recorded as settled change
records with by = person. Later (by day): hands a thing to the baby and waits, asks for it back; holds a thing out of reach and watches
what the baby does. Joint attention: when the baby looks at a thing for two moments, the caregiver looks at it too and names it.
The person walks the house at 0.5 m a moment (through the doors), stands at 0.35 m from a thing to use it, and is drawn as a tall column."""
import math
import numpy as np
from school.things9 import HOLD, CLOSABLE, BLOCKS, SURFACE, word_of

SPEED = 0.5                                                          # m per moment
KINDS = ('search', 'carry', 'jar', 'stack', 'give', 'far', 'tidy')
TIDY_WAIT = 60                                                           # (life 10 E) moments: the tidy routine does not undo what the baby changed this recently
PLEASED = ['there!', 'yes! there.', 'good. there it is.', 'ha! there.']

class Routines9:
    def __init__(self, home, seed=0, give_day=5, far_day=12, per_day=8, p=0.03):
        self.h = home; self.rng = np.random.default_rng(seed + 905); self.give_day, self.far_day, self.per_day, self.p = give_day, far_day, per_day, p
        self.px = self.py = self.ph = 0.0; self.held = None; self.offer = None; self.cur = None; self.kind = None; self.firsts = {}
        self.attend = (None, 0); self.named = None; self.tidy_done = False; self.look = None; self.stats0()
    def stats0(self):
        self.st = {'runs': {}, 'done': {}, 'cut': 0, 'fails': 0, 'tries': 0, 'give': {'offered': 0, 'took': 0, 'refused': 0, 'asked': 0, 'gave': 0, 'kept': 0, 'dropped': 0},
                   'far': {'n': 0, 'reached': 0, 'babbled': 0, 'approached': 0}, 'joint': 0, 'moments': 0, 'personChanges': 0, 'busy': 0}
    def new_day(self):
        if self.cur is not None: self._cut()
        self.tidy_done = False; self.named = None; self.tidy_after = 0
    def day_stats(self):
        s = dict(self.st); s['firsts'] = {k: dict(v) for k, v in self.firsts.items()}; self.stats0(); return s
    def state(self): return {'firsts': {k: dict(v) for k, v in self.firsts.items()}}
    def restore(self, s): self.firsts = {k: {b: list(v) for b, v in d.items()} for k, d in s.get('firsts', {}).items()}
    def now(self):
        """for the check of the moment: where the person is and what they do"""
        return {'x': round(self.px, 2), 'y': round(self.py, 2), 'h': round(self.ph, 2), 'routine': self.kind, 'held': self.held, 'look': self.look}

    # ------------------------------------------------------------ the person's body
    def _say(self, text, kind='thing', prio=2):
        if self.h.sp9 is not None: self.h.sp9.request(kind, text=text, prio=prio, p=1.0, to_baby=False)
    def _look_baby(self): self.ph = math.atan2(self.h.y - self.py, self.h.x - self.px); self.look = 'baby'
    def _pleased(self, text=None):
        self._look_baby(); self._say(text or str(self.rng.choice(PLEASED)), 'praise')
    def _act(self, reach, grasp):
        """the person's hand through the baby's hand code: the home's body is the person's for one call"""
        h = self.h; sv = (h.x, h.y, h.h, h.held, h.posture, h.reach_now)
        h.x, h.y, h.h, h.held, h.posture = self.px, self.py, self.ph, self.held, 1.0
        try: rec = h.t9.hand(reach, grasp, 'person')
        finally: self.held = h.held; h.x, h.y, h.h, h.held, h.posture, h.reach_now = sv
        return rec
    def _take(self, name, transfer=False):
        """a person's hand is precise: it lifts this very thing (the baby's hand takes the nearest).
        (life 10 D5) one owner per thing: what the baby holds is not taken unless this is a transfer (asked for and given); then the baby's hand lets go first"""
        h = self.h; t9 = h.t9
        if self.held is not None or name not in h.pos or name in h.hidden: return None
        if h.held == name:
            if not transfer: self.st['takeRefused'] = self.st.get('takeRefused', 0) + 1; h.events.append(f'person leaves the {word_of(name)} in the hand'); return None
            h.held = None; h.reach_now = None; t9.change(name, 'give', 'self', to='person')   # the transfer record: out of the baby's hand into the person's
        sv = (h.x, h.y, h.h, h.held, h.posture); h.x, h.y, h.h, h.held, h.posture = self.px, self.py, self.ph, None, 1.0
        try:
            hx, hy = h.hand_xy(); was_in = t9.inside.get(name); t9._free(name); h.held = name
            h.pos[name] = (hx, hy, h.w.room_of(h.x, h.y)); t9.z[name] = t9.hand_h(); h.rolling.pop(name, None); t9._carry(name)
            h.events.append(f'person lifts the {word_of(name)}'); rec = t9.change(name, 'lift', 'person')
            if was_in: t9.change(name, 'out', 'person', of=was_in)
            t9._topple_from(name, 'person'); t9._sync_hidden(); self.held = name
        finally: h.x, h.y, h.h, h.held, h.posture = sv
        return rec
    def _toggle(self, c):
        """open or close a container's lid or drawer by hand"""
        h = self.h; t9 = h.t9
        if c not in t9.open: return None
        t9.open[c] = not t9.open[c]; k = 'open' if t9.open[c] else 'close'; h.events.append(f'person {k}s the {c}')
        t9.sounds_q.append(('thud', h.pos[c][:2], 0.3)); t9._sync_hidden(); return t9.change(c, k, 'person')
    def _spot(self, name, d=0.35):
        """where to stand to have the hand at this thing: d from it, away from what it stands on, on free floor in its room"""
        h = self.h; x, y, _ = h.pos[name]; on = h.t9.on.get(name)
        if on in h.pos and math.hypot(x - h.pos[on][0], y - h.pos[on][1]) > 1e-3: a0 = math.atan2(y - h.pos[on][1], x - h.pos[on][0])
        else: a0 = math.atan2(self.py - y, self.px - x)
        for da in (0.0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8, 2.4, -2.4, math.pi):
            sx, sy = x + d * math.cos(a0 + da), y + d * math.sin(a0 + da)
            if h.w.free(sx, sy) and h.w.room_of(sx, sy) == h.w.room_of(x, y) and h.thing_at(sx, sy) in (None, 'sofa', name) and math.hypot(sx - h.x, sy - h.y) > 0.3: return sx, sy
        return None
    def _go(self, tx, ty, stop=0.0):
        """walks there through the doors, a step a moment; a held thing comes along"""
        h = self.h; w = h.w; pts = w.path(w.room_of(self.px, self.py), w.room_of(tx, ty)) + [(tx, ty)]
        for i, (wx, wy) in enumerate(pts):
            last = i == len(pts) - 1
            for _ in range(60):
                d = math.hypot(wx - self.px, wy - self.py)
                if d <= (stop if last else 0.3): break
                if d <= SPEED: nx, ny = wx, wy
                else: nx, ny = self.px + SPEED * (wx - self.px) / d, self.py + SPEED * (wy - self.py) / d
                if not w.free(nx, ny): nx, ny = wx, wy                       # a person knows the house: round the corner to the waypoint
                self.ph = math.atan2(ny - self.py, nx - self.px); self.px, self.py = nx, ny; self.look = None
                if self.held: self._act(0.0, True)
                yield
    def _at(self, name, d=0.35):
        """goes to stand at the thing, facing it; False if there is no place"""
        s = self._spot_on(name) if name in SURFACE and d != 0.35 else self._spot(name, d)
        if s is None: return False
        yield from self._go(*s); self.px, self.py = s; x, y, _ = self.h.pos[name]; self.ph = math.atan2(y - self.py, x - self.px); self.look = name
        if self.held: self._act(0.0, True)
        return True
    def _on_spot(self, s):
        """d for putting something on a surface: the hand over its top (surfaces have their own spots: _spot_on)"""
        return self.h.t9._w(s) / 2 + 0.3 if s in SURFACE else 0.35
    def _spot_on(self, s):
        """where to stand to put something on this surface: at one of its sides, the hand 0.1 m inside the edge; the nearest side first"""
        h = self.h; x, y, _ = h.pos[s]; w = h.t9._w(s); hw, hd = w / 2, min(w, 0.8) / 2
        sides = [(x + hw + 0.25, y), (x - hw - 0.25, y), (x, y + hd + 0.25), (x, y - hd - 0.25)]
        for sx, sy in sorted(sides, key=lambda q: math.hypot(q[0] - self.px, q[1] - self.py)):
            if h.w.free(sx, sy) and h.w.room_of(sx, sy) == h.w.room_of(x, y) and h.thing_at(sx, sy) in (None, 'sofa', s) and math.hypot(sx - h.x, sy - h.y) > 0.3: return sx, sy
        return None
    def _wait(self, n):
        for _ in range(n): yield

    # ------------------------------------------------------------ the routines
    def r_search(self):
        """where are the keys? the wrong place first, then the right one; the keys shown and put back"""
        h = self.h; t9 = h.t9
        if 'keys' not in h.pos: return
        c = t9.inside.get('keys'); self._say('where are the keys?', 'where'); yield
        wrong = 'cupboard' if c != 'cupboard' else 'box'
        if (yield from self._at(wrong)):
            if not t9.open[wrong]: self._toggle(wrong); yield
            yield; self._say(str(self.rng.choice(['hmm. no.', 'not there.', 'no keys. hmm.'])), 'no'); yield from self._wait(2)
            if t9.open[wrong]: self._toggle(wrong); yield
        if not (yield from self._at(c or 'keys')): return
        if c in CLOSABLE and not t9.open[c]: self._toggle(c); yield
        if self._take('keys') is None: return
        yield; self._act(1.0, True); self._pleased(str(self.rng.choice(['keys! there they are.', 'the keys! there.', 'ha! keys.']))); yield from self._wait(2)
        if c in t9.open:                                                   # back where they belong
            if (yield from self._at(c, 0.35)):
                self._act(0.0, False); yield
                if t9.open.get(c): self._toggle(c); yield
        else: self._act(0.0, False); yield
        self.st['done']['search'] = self.st['done'].get('search', 0) + 1
    def r_carry(self):
        """the cup to the tap, water, back on the table; sometimes it falls on the way: oh no, and again"""
        h = self.h; t9 = h.t9
        if 'cup' not in h.pos or 'tap' not in [t[0] for t in h.w.THINGS]: return
        if not (yield from self._at('cup')): return
        self._say(str(self.rng.choice(['the cup.', 'water. the cup.', 'cup. water?'])), 'thing')
        if self._take('cup') is None: return
        yield
        for attempt in range(2):
            if not (yield from self._at('tap', 0.6)): self._act(0.0, False); return
            if t9.fill.get('cup', 0.0) < 1.0: self._act(1.0, True)              # water in it (a full cup is not turned over at the tap)
            self._say('water.', 'thing'); yield from self._wait(2)
            spot = self._spot_on('table')
            if spot is None: self._act(0.0, False); return
            drop = attempt == 0 and self.rng.random() < 0.3
            if drop:
                for k, _ in enumerate(self._go(*spot)):
                    if k == 1: break
                self._act(0.0, False); self.st['fails'] += 1; self._say(str(self.rng.choice(['oh no!', 'oh! wet.', 'oh no, the water.'])), 'warn'); yield from self._wait(2)
                if 'cup' in h.pos and (yield from self._at('cup')): self._take('cup'); self._say('again.', 'thing'); yield
                else: return
                continue
            yield from self._go(*spot); self.px, self.py = spot; tx, ty, _ = h.pos['table']; self.ph = math.atan2(ty - self.py, tx - self.px); self._act(0.0, True)
            yield; self._act(0.0, False); self._pleased(str(self.rng.choice(['there. the cup.', 'cup on the table. there.', 'there! water.']))); yield
            self.st['done']['carry'] = self.st['done'].get('carry', 0) + 1; return
    def r_jar(self):
        """the jar: it does not open, again, again, open! (reach while holding a jar turns its lid)"""
        h = self.h; t9 = h.t9
        if 'jar' not in h.pos: return
        if not (yield from self._at('jar')): return
        if self._take('jar') is None: return
        if t9.open['jar']: self._act(1.0, True); yield                         # it was open: shut first
        self._say('open? hmm.', 'thing'); yield
        for _ in range(int(self.rng.integers(1, 3))):
            t9.change('jar', 'try', 'person'); self.st['tries'] += 1; h.events.append('person tries the jar: it does not open')
            self._say(str(self.rng.choice(['hmm. no.', 'no. hard.', 'hmm. again.'])), 'no'); yield from self._wait(3)
        self._act(1.0, True); self._pleased(str(self.rng.choice(['open! there.', 'there! open.', 'ha! open.']))); yield from self._wait(2)
        spot = self._spot_on('table')
        if spot is not None: yield from self._go(*spot); self.px, self.py = spot; tx, ty, _ = h.pos['table']; self.ph = math.atan2(ty - self.py, tx - self.px); self._act(0.0, True); yield
        self._act(0.0, False); yield; self.st['done']['jar'] = self.st['done'].get('jar', 0) + 1
    def r_stack(self):
        """three blocks up, a push, down they go, ha, and up again"""
        h = self.h; t9 = h.t9
        if any(b not in h.pos for b in BLOCKS): return
        base = next((b for b in BLOCKS if t9.z[b] == 0.0 and b not in t9.inside), None)
        if base is None: return
        for b in BLOCKS:
            if b == base or t9.on.get(b) in BLOCKS: continue
            if not (yield from self._at(b)): return
            if self._take(b) is None: return
            yield
            if not (yield from self._at(base)): self._act(0.0, False); return
            self._act(0.0, False); self._say(str(self.rng.choice(['up.', 'one more. up.', 'blocks up!'])), 'thing'); yield
        self._pleased(str(self.rng.choice(['up, up! there.', 'there! all the blocks.', 'ha! up.']))); yield from self._wait(2)
        if (yield from self._at(base)):
            self._act(1.0, False); yield; self._pleased(str(self.rng.choice(['oh! down they go.', 'ha ha. down.', 'all down!']))); yield from self._wait(2)
            top = next((b for b in BLOCKS if b != base and t9.z[b] == 0.0 and b in h.pos), None)
            if top and (yield from self._at(top)) and self._take(top) is not None:
                yield
                if (yield from self._at(base)): self._act(0.0, False); self._say('up again.', 'thing'); yield
                else: self._act(0.0, False); yield
        self.st['done']['stack'] = self.st['done'].get('stack', 0) + 1
    def r_tidy(self):
        """the evening: the duck in its box, the lid shut; the book on the sofa"""
        h = self.h; t9 = h.t9; self.tidy_done = True; self._say('tidy up.', 'thing'); yield
        recent = {x.get('thing') for x in t9.changes if x.get('by') == 'self' and h.nm - int(x.get('m', 0)) < TIDY_WAIT}   # (life 10 E; item 19.3) what the baby itself changed within the hour is left as it is
        recent |= {t9.inside.get(t) for t in list(recent) if t9.inside.get(t)} | {t for t, c in t9.inside.items() if c in recent}
        if recent & {'duck', 'box', 'book'}:
            self._say('later.', 'thing'); self.st['tidyWaited'] = self.st.get('tidyWaited', 0) + 1; self.tidy_done = False; self.tidy_after = h.nm + TIDY_WAIT; h.events.append('person: tidy waits (the baby was at it)'); yield; return
        if 'duck' in h.pos and 'box' in h.pos and t9.inside.get('duck') != 'box':
            if (yield from self._at('duck')) and self._take('duck') is not None:
                yield
                if (yield from self._at('box', 0.5)):
                    if not t9.open['box']: self._toggle('box'); yield
                    self._act(0.0, False); yield
                    if t9.open['box']: self._toggle('box')
                    self._say('duck in the box. there.', 'thing'); yield
                else: self._act(0.0, False); yield
        if 'book' in h.pos and 'sofa' in h.pos and t9.on.get('book') != 'sofa':
            if (yield from self._at('book')) and self._take('book') is not None:
                yield
                if (yield from self._at('sofa', self._on_spot('sofa'))): self._act(0.0, False); self._say('the book. there.', 'thing'); yield
                else: self._act(0.0, False); yield
        self._pleased('all done.'); self.st['done']['tidy'] = self.st['done'].get('tidy', 0) + 1
    def _front(self, d):
        h = self.h; sx, sy = h.x + d * math.cos(h.h), h.y + d * math.sin(h.h)
        return (sx, sy) if h.w.free(sx, sy) and h.w.room_of(sx, sy) == h.w.room_of(h.x, h.y) and h.thing_at(sx, sy) in (None, 'sofa') else None
    def _pick_toy(self):
        h = self.h; r = h.w.room_of(h.x, h.y)
        opts = [n for n in HOLD if n in h.pos and n not in h.hidden and n not in h.t9.inside and h.pos[n][2] == r and n != h.held and n not in ('block1', 'block2', 'block3', 'spoon', 'keys')]
        return str(self.rng.choice(opts)) if opts else None
    def r_give(self): yield from self._offer(far=False)
    def r_far(self): yield from self._offer(far=True)
    def _offer(self, far):
        """a thing held out to the baby: at its hand (give) or out of reach first (far: ten moments watching what it does)"""
        h = self.h; t9 = h.t9; n = self._pick_toy()
        if n is None: return
        if not (yield from self._at(n)) or self._take(n) is None: return
        yield
        if far:
            s = self._front(1.65)
            if s is None: self._act(0.0, False); return
            yield from self._go(*s); self.px, self.py = s; self._look_baby(); self._act(0.0, True)
            self._say(str(self.rng.choice([f'the {word_of(n)}?', f'look. the {word_of(n)}.', f'{word_of(n)}. you want it?'])), 'thing')
            st = self.st['far']; st['n'] += 1; d0 = math.hypot(h.x - self.px, h.y - self.py); reached = babbled = False
            for _ in range(10):
                yield; reached = reached or float(h.hand_cmd[1]) > 0.5; babbled = babbled or bool(getattr(h, 'babbling', False))
            st['reached'] += int(reached); st['babbled'] += int(babbled); st['approached'] += int(math.hypot(h.x - self.px, h.y - self.py) < d0 - 0.3)
            self._say('here you are.', 'thing')
        s = self._front(0.7)
        if s is None: self._act(0.0, False); return
        yield from self._go(*s); self.px, self.py = s; self._look_baby()
        g = self.st['give']; g['offered'] += 1; self._say(str(self.rng.choice([f'here. the {word_of(n)}.', f'{word_of(n)}. here.', f'here. for you.'])), 'thing')
        took = False; self.offer = n                                               # (life 10 D5) held out: the one moment the baby may take from the person's hand
        for _ in range(12):
            h.pos[n] = (*h.hand_xy(), h.w.room_of(h.x, h.y)); t9.z[n] = t9.hand_h(); t9._carry(n)   # held out at the baby's hand
            yield
            if h.held == n: took = True; self.held = None; t9.change(n, 'give', 'person', to='self'); break
        self.offer = None
        if not took:
            g['refused'] += 1; self._say(str(self.rng.choice(['no? ok.', 'not now. ok.']))); self._act(0.0, False); yield; return
        g['took'] += 1; self._pleased(str(self.rng.choice(['ta! you have it.', f'yes! the {word_of(n)}.', 'there. you have it.']))); yield from self._wait(8)
        if h.held != n: g['dropped'] += 1; self.st['done']['far' if far else 'give'] = self.st['done'].get('far' if far else 'give', 0) + 1; return
        g['asked'] += 1; self._say(str(self.rng.choice([f'give me the {word_of(n)}? ta.', f'the {word_of(n)}. for me? ta.', 'ta? give.'])), 'thing')
        for _ in range(6):
            yield
            if h.held != n: break
        if h.held != n and n in h.pos and math.hypot(h.pos[n][0] - self.px, h.pos[n][1] - self.py) < 1.2:
            self._take(n); g['gave'] += 1; self._pleased(str(self.rng.choice(['ta! thank you.', 'thank you!', 'ta. good.']))); yield; self._act(0.0, False); yield
        else: g['kept'] += 1; self._say(str(self.rng.choice(['ok. you keep it.', 'ok. yours.'])), 'thing'); yield
        self.st['done']['far' if far else 'give'] = self.st['done'].get('far' if far else 'give', 0) + 1

    # ------------------------------------------------------------ the day
    def _choose(self):
        h = self.h; n = sum(self.st['runs'].values())
        if n >= self.per_day or not (7.0 < h.hour < 21.5): return None
        if h.hour >= 18.5 and not self.tidy_done and h.nm >= getattr(self, 'tidy_after', 0) and self.rng.random() < 0.1: return 'tidy'
        if self.rng.random() >= self.p: return None
        ks, ws = ['search', 'carry', 'jar', 'stack'], [1.0, 1.0, 1.0, 1.0]
        if h.day >= self.give_day: ks.append('give'); ws.append(1.5)
        if h.day >= self.far_day: ks.append('far'); ws.append(1.0)
        ws = np.array(ws) / sum(ws); return str(self.rng.choice(ks, p=ws))
    def _cut(self):
        if self.held: self._act(0.0, False)
        self.cur = None; self.kind = None; self.st['cut'] += 1
    def _joint(self):
        """the baby looks at a thing for two moments: the caregiver looks too and names it"""
        h = self.h
        if h.person is None or math.hypot(h.person[0] - h.x, h.person[1] - h.y) > 3.5 or h.w.room_of(*h.person) != h.w.room_of(h.x, h.y): return
        seen = h.sees(); self.attend = (seen, self.attend[1] + 1) if seen is not None and seen == self.attend[0] else (seen, 1)
        if seen is None or self.attend[1] != 2 or seen == self.named or self.rng.random() > 0.35: return
        x, y, _ = h.pos[seen] if seen in h.pos else next((t[2], t[3], 0) for t in h.w.THINGS if t[0] == seen)
        self.ph = math.atan2(y - self.py, x - self.px); self.look = seen; self.named = seen; self.st['joint'] += 1
        h.events.append(f'person looks at the {word_of(seen)} too'); h.sp9.request('thing', thing=seen, prio=2, p=1.0)
    def tick(self):
        h = self.h; self.st['moments'] += 1
        if h.driver != 'self' or h.person is None or not h.circ.get('family_here'):
            if self.cur is not None: self._cut()
            self._firsts(); return
        if self.cur is None:
            self.px, self.py = h.person; self.ph = math.atan2(h.y - self.py, h.x - self.px)
            k = self._choose()
            if k is None: self._joint(); self._firsts(); return
            self.look = None; self.cur = getattr(self, 'r_' + k)(); self.kind = k; self.st['runs'][k] = self.st['runs'].get(k, 0) + 1; h.events.append(f'person: {k}')
        self.st['busy'] += 1
        try: next(self.cur)
        except StopIteration:
            if self.held: self._act(0.0, False)
            self.cur = None; self.kind = None
        h.person = (self.px, self.py); self._firsts()
    def _firsts(self):
        """the first day each kind of change was made by the person and by the baby (did its own come after it saw theirs?)"""
        h = self.h
        for rec in h.t9.now:
            by = rec.get('by'); k = rec.get('kind')
            if by == 'person': self.st['personChanges'] += 1
            if by in ('self', 'person') and k and by not in self.firsts.setdefault(k, {}): self.firsts[k][by] = [h.day, h.nm]
