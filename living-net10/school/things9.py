"""(life 9 step 2) the world of things: fourteen new things in the baby home, each with a state that a hand (its own or the carrier's)
can change in ways nobody scripted. Surfaces (the table, the cupboard top, the sofa, the box lid) carry things; a thing nudged off
its surface falls with a thud; containers (the box with a lid, the cupboard drawer, the jar, the bucket, the cup) hold things, and a
closed one hides what is inside; blocks stack and a stack nudged topples with a clatter; the cup and the bucket fill at the tap and
spill when they fall; the music box plays when used; the duck squeaks; the keys jingle. Every change is a record (thing, kind, by,
height) for the moment's check, the diary and the day log: the raw material of the wants ledger (step 4).
The hand: reach touches (a touch nudges the thing 0.2 m along the heading); reach + grasp lifts a holdable thing, or opens / closes a
container (a touch at an open one, or at what is inside it, shuts it), or starts the music box; letting go puts the thing into an open container under the hand, onto a surface or a block there,
or drops it on the floor; reach while holding uses the held thing (fills it at the tap, plays it, squeaks it, shakes it)."""
import math
import numpy as np
import school.soundworld as sw

# the new things of the baby9 home: name, room, x, y, colour, height m, width m, sound kind, when (same tuple as world.THINGS)
NEW_THINGS = [('table', 0, 1.2, 2.0, (0.62, 0.45, 0.28), 0.75, 0.6, None, None),
              ('cup', 0, 1.45, 1.85, (0.95, 0.95, 0.95), 0.1, 0.1, None, None),             # on the table
              ('jar', 0, 0.95, 2.15, (0.85, 0.9, 0.7), 0.15, 0.12, None, None),              # on the table, lid closed, the keys inside (glass: seen)
              ('keys', 0, 0.95, 2.15, (0.8, 0.8, 0.3), 0.04, 0.08, None, None),
              ('cupboard', 1, 7.3, 3.4, (0.5, 0.35, 0.2), 0.9, 0.8, None, None),            # a drawer, the spoon inside
              ('spoon', 1, 7.3, 3.4, (0.75, 0.75, 0.8), 0.02, 0.15, None, None),
              ('music', 1, 7.1, 3.3, (0.8, 0.2, 0.6), 0.12, 0.15, None, None),               # the music box on the cupboard
              ('book', 1, 5.4, 0.8, (0.2, 0.3, 0.7), 0.03, 0.2, None, None),                 # on the sofa
              ('box', 2, 1.0, 5.2, (0.9, 0.7, 0.2), 0.3, 0.4, None, None),                   # a lid, the duck inside
              ('duck', 2, 1.0, 5.2, (0.95, 0.9, 0.1), 0.1, 0.12, None, None),
              ('block1', 2, 1.8, 5.6, (0.9, 0.2, 0.2), 0.12, 0.12, None, None),
              ('block2', 2, 1.8, 5.6, (0.2, 0.3, 0.9), 0.12, 0.12, None, None),             # on block1
              ('block3', 2, 2.1, 5.9, (0.2, 0.8, 0.3), 0.12, 0.12, None, None),
              ('bucket', 3, 6.8, 7.2, (0.3, 0.6, 0.8), 0.25, 0.25, None, None)]
HOLD = ('ball', 'teddy', 'cup', 'jar', 'keys', 'spoon', 'music', 'book', 'duck', 'block1', 'block2', 'block3', 'bucket')   # what a hand can lift
SURFACE = {'table': 0.75, 'cupboard': 0.9, 'sofa': 0.45, 'box': 0.3, 'bed': 0.6}            # things with a top something can stand on
CLOSABLE = {'box': 'lid', 'cupboard': 'drawer', 'jar': 'lid'}                              # containers that open and close
OPENC = ('bucket', 'cup')                                                                  # containers always open
OPAQUE = ('box', 'cupboard')                                                               # closed: what is inside is not seen
FITS = {'jar': ('keys', 'spoon'), 'cup': ('keys', 'spoon'), 'bucket': ('keys', 'spoon', 'duck', 'cup', 'block1', 'block2', 'block3', 'ball'),
        'box': ('keys', 'spoon', 'duck', 'cup', 'book', 'music', 'block1', 'block2', 'block3', 'ball', 'teddy', 'jar'),
        'cupboard': ('keys', 'spoon', 'duck', 'cup', 'book', 'music', 'block1', 'block2', 'block3', 'jar')}
HARD = {'cup': 1.0, 'jar': 1.0, 'keys': 0.5, 'spoon': 0.7, 'music': 0.9, 'book': 0.5, 'duck': 0.2, 'block1': 0.8, 'block2': 0.8, 'block3': 0.8,
        'bucket': 0.9, 'ball': 0.3, 'teddy': 0.0}                                          # how loud it lands
FILLS = ('cup', 'bucket')
BLOCKS = ('block1', 'block2', 'block3')
WORD = {'block1': 'blocks', 'block2': 'blocks', 'block3': 'blocks'}                       # what a thing is called (the three blocks share a word)
NEW_WORDS = ['table', 'cup', 'jar', 'keys', 'spoon', 'cupboard', 'music', 'book', 'box', 'duck', 'blocks', 'bucket',
             'open', 'close', 'fall', 'full', 'empty', 'in', 'out', 'more', 'up', 'down', 'give']   # appended after the family's words where not known yet
GOOD = ('lift', 'in', 'put', 'stack', 'open', 'close', 'fill', 'play', 'fall', 'topple', 'out')   # changes its own hand made that count as an effect
MUSIC_MOMENTS = 24                                                                        # the music box plays 12 s
NOTES = [392, 440, 494, 587, 659, 587, 494, 440, 392, 330, 392, 494, 587, 659, 784, 659]  # its tune, one note per quarter moment

def word_of(name): return WORD.get(name, name)

class Things9:
    def __init__(self, home):
        self.h = home; names = [t[0] for t in home.w.THINGS]
        self.z = {n: 0.0 for n in names}; self.on = {}; self.inside = {}; self.stack = {}         # on: thing -> surface / block below; inside: thing -> container
        self.open = {c: False for c in CLOSABLE}; self.fill = {n: 0.0 for n in FILLS}; self.playing = 0; self.tune = 0
        self.changes = []; self.now = []; self.sounds_q = []; self.touched = {}; self.stats0()
        for n, s in (('cup', 'table'), ('jar', 'table'), ('music', 'cupboard'), ('book', 'sofa'), ('block2', 'block1')):
            if n in self.z and s in self.z: self._put_on(n, s)
        for n, c in (('keys', 'jar'), ('spoon', 'cupboard'), ('duck', 'box')):
            if n in self.z and c in self.z: self._put_in(n, c)
        self._sync_hidden()

    def stats0(self): self.stats = {'by': {'self': {}, 'carrier': {}, 'world': {}}, 'things': {}, 'moments': 0}

    # ------------------------------------------------------------ geometry
    def top(self, name): return self.z[name] + next(t[5] for t in self.h.w.THINGS if t[0] == name)
    def hand_h(self): return 0.35 + 0.55 * float(getattr(self.h, 'posture', 1.0))              # the hand: 0.9 m standing, 0.35 m sitting
    def _w(self, name): return next(t[6] for t in self.h.w.THINGS if t[0] == name)
    def _over(self, x, y, name, slack=0.08):
        """does (x, y) lie over the top of this thing"""
        tx, ty, _ = self.h.pos[name]; hw = self._w(name) / 2 + slack; hd = min(self._w(name), 0.8) / 2 + slack
        return abs(x - tx) < hw and abs(y - ty) < hd
    def _d(self, name):
        x, y, _ = self.h.pos[name]; dx, dy = x - self.h.x, y - self.h.y
        return math.hypot(dx, dy), abs((math.atan2(dy, dx) - self.h.h + math.pi) % (2 * math.pi) - math.pi)

    def _put_on(self, name, s):
        self._free(name); self.on[name] = s; self.z[name] = self.top(s); self.stack[s] = name if s in BLOCKS else self.stack.get(s)
    def _put_in(self, name, c):
        self._free(name); self.inside[name] = c; self.z[name] = self.z[c] + 0.02; self.h.pos[name] = self.h.pos[c]
    def _carry(self, c):
        """what is inside a container goes where it goes"""
        for n, cc in list(self.inside.items()):
            if cc == c: self.h.pos[n] = self.h.pos[c]; self.z[n] = self.z[c] + 0.02; self._carry(n)
    def _free(self, name):
        s = self.on.pop(name, None); self.inside.pop(name, None)
        if s in self.stack and self.stack[s] == name: self.stack[s] = None
    def _sync_hidden(self):
        for n, c in list(self.inside.items()):
            (self.h.hidden.add if c in OPAQUE and not self.open.get(c, True) else self.h.hidden.discard)(n)
        for n in list(self.h.hidden):                                            # (life 9 step 5) out of every container: seen again
            if n in self.z and n not in self.inside: self.h.hidden.discard(n)

    # ------------------------------------------------------------ what the world shows
    def things_now(self):
        """(name, room, x, y, colour by state, h, w, sound kind, when, z) for everything that can be seen now"""
        out = []
        for t in self.h.w.THINGS:
            n = t[0]
            if n in self.h.hidden: continue
            x, y, r = self.h.pos[n]; col = t[4]
            if n in CLOSABLE and self.open[n]: col = tuple(min(1.0, c + 0.2) for c in col)             # open: the lid up, lighter
            if n in FILLS and self.fill[n] > 0.5: col = (col[0] * 0.6, col[1] * 0.8, min(1.0, col[2] + 0.3))   # full: the water shows
            out.append((n, r, x, y, col) + tuple(t[5:]) + (self.z[n],))
        return out
    def holdable(self):
        held = getattr(self.h, 'held', None); hh = self.hand_h(); r9 = getattr(self.h, 'r9', None)
        ph = r9.held if r9 is not None and r9.held is not None and r9.held != getattr(r9, 'offer', None) else None   # (life 10 D5) what the person holds is in their hand, unless held out
        return {n for n in HOLD if n in self.z and n not in self.h.hidden and n != held and n != ph and abs(self.z[n] - hh) < 1.0
                and not (n in self.inside and self.inside[n] in CLOSABLE and not self.open[self.inside[n]])}
    def pushable(self): return {n for n in HOLD if n in self.z and self.z[n] == 0.0 and n not in self.h.hidden and n not in self.inside and n != getattr(self.h, 'held', None)}
    def summary(self): return {'open': {c: self.open[c] for c in CLOSABLE if c in self.z}, 'fill': {n: round(self.fill[n], 2) for n in FILLS if n in self.z}, 'playing': self.playing,
                               'on': dict(self.on), 'in': dict(self.inside)}

    # ------------------------------------------------------------ changes
    def change(self, thing, kind, by, **kv):
        rec = {'thing': thing, 'kind': kind, 'by': by, 'z': round(float(self.z.get(thing, 0.0)), 2), 'm': getattr(self.h, 'nm', 0), **kv}
        self.now.append(rec); self.changes.append(rec)
        b = self.stats['by'].setdefault(by, {}); b[kind] = b.get(kind, 0) + 1
        th = self.stats['things'].setdefault(thing, {}); th[kind] = th.get(kind, 0) + 1
        return rec
    def flush(self):
        """the changes of this moment (called once per moment by the home)"""
        out, self.now = self.now, []; self.stats['moments'] += 1
        if self.playing: self.playing -= 1; self.sounds_q.append(('music', self.h.pos['music'][:2], 1.0))
        return out
    def day_stats(self):
        s = {'moments': self.stats['moments'], 'by': {k: dict(v) for k, v in self.stats['by'].items() if v}, 'things': {k: dict(v) for k, v in self.stats['things'].items()},
             'total': sum(sum(v.values()) for v in self.stats['by'].values()), 'self': sum(self.stats['by'].get('self', {}).values()), 'state': self.summary()}
        self.stats0(); return s

    # ------------------------------------------------------------ physics
    def _land(self, name, x, y, who, kind='fall', dz=None):
        """a thing comes down to the floor at (x, y) (or the nearest free spot): a thud by its hardness and height, a spill if it was full"""
        h0 = self.z[name] if dz is None else dz; self._free(name)
        x0, y0 = self.h.pos[name][:2]; dx, dy = x - x0, y - y0; d = max(1e-6, math.hypot(dx, dy))
        for cx, cy in ((x, y), (x + 0.3 * dx / d, y + 0.3 * dy / d), (x + 0.6 * dx / d, y + 0.6 * dy / d), (x0, y0), (self.h.x, self.h.y)):   # the first free spot along the way down
            if self.h.toy_free(cx, cy): x, y = cx, cy; break
        self.h.pos[name] = (x, y, self.h.w.room_of(x, y)); self.z[name] = 0.0; self._carry(name)
        loud = HARD.get(name, 0.5) * min(1.0, 0.3 + h0)
        if loud > 0.05: self.sounds_q.append(('jingle' if name == 'keys' else 'squeak' if name == 'duck' else 'thud', (x, y), loud))
        self.h.events.append(f'the {word_of(name)} falls' if kind == 'fall' else f'{who} drops the {word_of(name)}')
        self.change(name, kind, who, h=round(h0, 2))
        if name in FILLS and self.fill[name] > 0.3: self.fill[name] = 0.0; self.sounds_q.append(('splash', (x, y), 0.8)); self.h.events.append('the water spills'); self.change(name, 'spill', who)
        self._topple_from(name, who)
        if name in OPENC:                                                    # an open container that falls empties out
            for n in [n for n, c in self.inside.items() if c == name]:
                a = self.h.rng.uniform(-math.pi, math.pi); self._land(n, x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), who, kind='out', dz=h0)
        self._sync_hidden()
    def _topple_from(self, name, who):
        """whatever stood on this thing comes down too"""
        above = [n for n, s in self.on.items() if s == name]
        for n in above:
            x, y, _ = self.h.pos[n]; a = self.h.rng.uniform(-math.pi, math.pi); r = self.h.rng.uniform(0.15, 0.35)
            self._land(n, x + r * math.cos(a), y + r * math.sin(a), who, kind='topple')
        if above and name in BLOCKS: self.sounds_q.append(('clatter', self.h.pos[name][:2], 0.8)); self.h.events.append('the blocks topple')
    def settle(self, name, who):
        """after a thing moved: off its surface it falls; a nudged stack topples"""
        s = self.on.get(name)
        if s is None: return
        x, y, _ = self.h.pos[name]
        if not self._over(x, y, s, slack=-0.02):
            sx, sy, _ = self.h.pos[s]; dx, dy = x - sx, y - sy; d = max(0.05, math.hypot(dx, dy)); out = self._w(s) / 2 + 0.35
            self._land(name, sx + dx / d * out, sy + dy / d * out, who)
        elif s in BLOCKS: self._topple_from(s, who); self._land(name, x + 0.2, y, who, kind='topple')   # a nudged block in a stack: the stack comes down
    def nudge(self, name, who, far=0.2):
        """a touch moves the thing a little along the heading (over its surface, or on the floor where free)"""
        x, y, r = self.h.pos[name]; nx, ny = x + far * math.cos(self.h.h), y + far * math.sin(self.h.h)
        if self.on.get(name) is None and not self.h.toy_free(nx, ny): return False
        if not self.h.w.free(nx, ny): return False
        self.h.pos[name] = (nx, ny, self.h.w.room_of(nx, ny)); self._carry(name); self.change(name, 'nudge', who); self._topple_from(name, who)
        self.settle(name, who); return True
    def after_push(self, name, who):
        """(the home's _push moved a floor thing) a block pushed takes its stack down"""
        if name in BLOCKS and any(s == name for s in self.on.values()): self._topple_from(name, who)
        if name in FILLS and self.fill[name] > 0.3 and self.h.rng.random() < 0.5: self.fill[name] = 0.0; self.sounds_q.append(('splash', self.h.pos[name][:2], 0.8)); self.h.events.append('the water spills'); self.change(name, 'spill', who)

    # ------------------------------------------------------------ the hand
    def hand(self, reach, grasp, who):
        h = self.h; hx, hy = h.hand_xy(); rec = None; reach = float(reach or 0.0)
        if h.held is not None:
            if grasp is False: rec = self.release(who)
            else:
                h.pos[h.held] = (hx, hy, h.w.room_of(h.x, h.y)); self.z[h.held] = self.hand_h(); self._carry(h.held)
                if reach > 0.5: rec = self.use(who)
        elif reach > 0.5:
            best = None
            for n in self.holdable():
                d, a = self._d(n)
                if d <= 0.85 and a <= math.radians(40) and (best is None or d < best[0]): best = (d, n)
            if best is None:                                                 # nothing to lift: a container or the music box within arm's reach
                for n in list(CLOSABLE) + ['music']:
                    if n not in self.z or n in h.hidden: continue
                    d, a = self._d(n)
                    if d <= 0.9 and a <= math.radians(45) and (best is None or d < best[0]): best = (d, n, 'fixed')
            h.reach_n += 1; rec = {'id': h.reach_n, 'contact': best is not None, 'thing': best[1] if best else None, 'lifted': False, 'dropped': False, 'by': who}
            if best is None: pass
            elif len(best) == 3 and grasp:                                   # open / close, or wind the music box
                n = best[1]
                if n == 'music': self.playing = MUSIC_MOMENTS; h.events.append(f'{who} starts the music box'); rec['change'] = self.change(n, 'play', who)
                else:
                    self.open[n] = not self.open[n]; k = 'open' if self.open[n] else 'close'; h.events.append(f'{who} {k}s the {n}'); rec['change'] = self.change(n, k, who)
                    self.sounds_q.append(('thud', h.pos[n][:2], 0.3)); self._sync_hidden()
            elif len(best) == 3: rec['change'] = self._shut_or_touch(best[1], who)
            elif grasp:
                n = best[1]; was_in = self.inside.get(n); self._free(n); h.held = n; rec['lifted'] = True
                h.pos[n] = (hx, hy, h.w.room_of(h.x, h.y)); self.z[n] = self.hand_h(); h.rolling.pop(n, None); self._carry(n)
                h.events.append(f'{who} lifts the {word_of(n)}'); rec['change'] = self.change(n, 'lift', who)
                if was_in: self.change(n, 'out', who, of=was_in)
                self._topple_from(n, who); self._sync_hidden()
            else:
                n = best[1]; c = self.inside.get(n); h.events.append(f'{who} touches the {word_of(n)}'); self.touched[n] = self.touched.get(n, 0) + 1
                if c is not None: rec['change'] = self._shut_or_touch(c, who)   # a touch at something inside a container is a touch at the container: an open lid shuts
                elif self.nudge(n, who): rec['change'] = self.changes[-1]
                else: rec['change'] = self.change(n, 'touch', who)
        h.reach_now = rec if rec is not None else h.reach_now
        return rec
    def _shut_or_touch(self, c, who):
        """a touch at a container: an open lid or drawer shuts; a holdable container is nudged; else it is only touched"""
        h = self.h
        if c in CLOSABLE and self.open[c]:
            self.open[c] = False; h.events.append(f'{who} closes the {c}'); self.sounds_q.append(('thud', h.pos[c][:2], 0.3)); self._sync_hidden(); return self.change(c, 'close', who)
        if c in HOLD and self.nudge(c, who): return self.changes[-1]
        h.events.append(f'{who} touches the {c}'); return self.change(c, 'touch', who)
    def release(self, who):
        """letting go: into an open container under the hand, onto a surface or a block there, else to the floor"""
        h = self.h; n = h.held; hx, hy = h.hand_xy(); h.reach_n += 1; hh = self.hand_h()
        rec = {'id': h.reach_n, 'contact': True, 'thing': n, 'lifted': False, 'dropped': True, 'by': who}
        h.held = None; target = None
        for c in list(CLOSABLE) + list(OPENC):                               # a container with room for it, open, under the hand
            if c not in self.z or c == n or c in h.hidden or n not in FITS.get(c, ()): continue
            if c in self.inside or (c in CLOSABLE and not self.open[c]): continue
            cx, cy, _ = h.pos[c]
            if math.hypot(hx - cx, hy - cy) < self._w(c) / 2 + 0.15 and abs(self.top(c) - hh) < 0.8: target = ('in', c); break
        if target is None:
            for s in list(BLOCKS) + list(SURFACE):
                if s not in self.z or s == n or s in h.hidden or s in self.inside: continue
                if s in BLOCKS and (n not in BLOCKS or self.stack.get(s) or self.z[s] > 0.5): continue
                if self._over(hx, hy, s, slack=0.12 if s in BLOCKS else 0.05) and self.top(s) <= hh + 0.3: target = ('on', s); break
        if target is None: self._land(n, hx, hy, who, kind='drop', dz=hh)
        elif target[0] == 'in':
            self._put_in(n, target[1]); self._carry(n); h.events.append(f'{who} puts the {word_of(n)} in the {target[1]}'); rec['change'] = self.change(n, 'in', who, into=target[1])
            if n in FILLS and self.fill[n] > 0.3: self.fill[n] = 0.0
            self.sounds_q.append(('jingle' if n == 'keys' else 'thud', h.pos[n][:2], 0.3 * HARD.get(n, 0.5)))
        else:
            s = target[1]; h.pos[n] = (hx, hy, h.w.room_of(h.x, h.y)); self._put_on(n, s); self._carry(n); k = 'stack' if s in BLOCKS else 'put'
            h.events.append(f'{who} puts the {word_of(n)} on the {word_of(s)}'); rec['change'] = self.change(n, k, who, on=s)
            self.sounds_q.append(('thud', (hx, hy), 0.25 * HARD.get(n, 0.5)))
        self._sync_hidden(); return rec
    def use(self, who):
        """reach while holding: what the held thing does"""
        h = self.h; n = h.held; h.reach_n += 1; rec = {'id': h.reach_n, 'contact': True, 'thing': n, 'lifted': False, 'dropped': False, 'by': who, 'used': True}
        tap = next((t for t in h.w.THINGS if t[0] == 'tap'), None)
        if n in FILLS and tap is not None and math.hypot(tap[2] - h.x, tap[3] - h.y) < 0.9 and self.fill[n] < 1.0:
            self.fill[n] = 1.0; h.events.append(f'{who} fills the {n}'); rec['change'] = self.change(n, 'fill', who); self.sounds_q.append(('splash', (h.x, h.y), 1.0)); h.sounding.add('tap')
        elif n == 'music': self.playing = MUSIC_MOMENTS; h.events.append(f'{who} plays the music box'); rec['change'] = self.change(n, 'play', who)
        elif n == 'duck': self.sounds_q.append(('squeak', h.hand_xy(), 1.0)); rec['change'] = self.change(n, 'squeak', who)
        elif n == 'keys': self.sounds_q.append(('jingle', h.hand_xy(), 1.0)); rec['change'] = self.change(n, 'shake', who)
        elif n in CLOSABLE:                                                  # (life 9 step 5) reach while holding a jar: its lid turns open, or shut
            self.open[n] = not self.open[n]; k = 'open' if self.open[n] else 'close'; h.events.append(f'{who} {k}s the {n}'); rec['change'] = self.change(n, k, who); self._sync_hidden()
        elif n in FILLS and self.fill[n] > 0.3: self.fill[n] = 0.0; h.events.append('the water pours out'); rec['change'] = self.change(n, 'spill', who); self.sounds_q.append(('splash', h.hand_xy(), 0.7))
        else: self.change(n, 'shake', who)
        return rec

    # ------------------------------------------------------------ sounds
    def wave(self, kind, n):
        rng = self.h.rng; t = np.arange(n, dtype=np.float32) / sw.SR
        if kind == 'thud':
            x = rng.standard_normal(n).astype(np.float32)
            for _ in range(3): x = np.convolve(x, np.ones(8, np.float32) / 8, mode='same')
            return x * np.exp(-t / 0.02)
        if kind == 'clatter':
            x = np.zeros(n, np.float32)
            for k in range(4):
                j = int(rng.uniform(0, 0.3) * sw.SR); y = self.wave('thud', n - j); x[j:] += y * rng.uniform(0.5, 1.0)
            return x
        if kind == 'jingle':
            x = np.zeros(n, np.float32)
            for k in range(5):
                j = int(rng.uniform(0, 0.25) * sw.SR); f = rng.uniform(2500, 5000); tt = t[: n - j]; x[j:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.08)
            return x
        if kind == 'squeak':
            f = 1200 + 600 * np.clip(t / 0.25, 0, 1); ph = 2 * np.pi * np.cumsum(f) / sw.SR; env = np.sin(np.pi * np.clip(t / 0.3, 0, 1)) ** 2
            return (np.sin(ph) + 0.4 * np.sin(2 * ph)) * env
        if kind == 'splash':
            x = rng.standard_normal(n).astype(np.float32); x = x - np.convolve(x, np.ones(6, np.float32) / 6, mode='same')
            return x * np.sin(np.pi * np.clip(t / 0.35, 0, 1))
        if kind == 'music':
            x = np.zeros(n, np.float32); q = n // 4
            for k in range(4):
                f = NOTES[self.tune % len(NOTES)]; self.tune += 1; tt = t[:q]; x[k * q:(k + 1) * q] = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt / 0.12)
            return x
        return np.zeros(n, np.float32)
    def sounds(self, mix):
        """this moment's thing sounds, placed where they happened (both ears, the house's echo)"""
        h = self.h; n = mix.shape[1]
        for kind, (x, y), loud in self.sounds_q:
            w = self.wave(kind, n); w = w / (np.abs(w).max() + 1e-6) * 12000 * float(loud) * (1.0 if kind != 'music' else 0.5)
            dx, dy = x - h.x, y - h.y; d = max(0.4, math.hypot(dx, dy)); a = math.atan2(dy, dx) - h.h
            if h.w.room_of(x, y) != h.w.room_of(h.x, h.y): w = w * 0.3
            h._house(w); mix += sw.at(w.astype(np.int16), d, float(np.clip(-math.sin(a), -1, 1))).astype(np.float32)
        self.sounds_q = []

    # ------------------------------------------------------------ keeping it over a restart
    def state(self): return {'z': dict(self.z), 'on': dict(self.on), 'inside': dict(self.inside), 'stack': dict(self.stack), 'open': dict(self.open), 'fill': dict(self.fill), 'playing': self.playing, 'tune': self.tune}
    def restore(self, s):
        self.z.update(s.get('z', {})); self.on = dict(s.get('on', {})); self.inside = dict(s.get('inside', {})); self.stack = dict(s.get('stack', {}))
        self.open.update(s.get('open', {})); self.fill.update(s.get('fill', {})); self.playing = int(s.get('playing', 0)); self.tune = int(s.get('tune', 0)); self._sync_hidden()
