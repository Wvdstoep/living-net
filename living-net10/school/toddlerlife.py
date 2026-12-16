"""
toddlerlife.py — the toddler stage: the same home grown bigger (school/world.py TODDLER: + nursery, playroom), and a life
with much more to hear, see and do. Everything the baby home had stays (the routine, the dark, the switch lessons, talking);
new is what a toddler's days are full of:

  joint attention   the person turns it to look at what they talk about, and names it (far more words a day than the baby)
  things move       ball, teddy, cup, book, shoes are carried and put elsewhere; a thing in a hand or in the toybox is not seen
  hide and find     'teddy' -> into the toybox: 'teddy gone' -> 'where teddy?' -> out again: 'teddy here!' 'wow'
                    (a thing still exists when it is not seen: object permanence)
  ball play         the ball rolls; 'ball', 'more', 'again', 'wow'
  a sister          an older sibling with her own voice and her own will: counts blocks 'one two three...', takes the
                    ball to another room when nobody looks (later: 'where ball?' and the person searches with it)
  the book          'book' and its pictures' words: 'cat', 'bird', 'tree', 'happy' (the pictures themselves come later)
  up / down         said when it is picked up / put down; it can say them too ('up' = pick me up, 'down' = put me down)
  left / right      said now and then when the person turns with it
Words are real recordings of people where we have them (words.npz + words-toddler.npz, fetch_words.py), else a voice.
Usage: as HomeLife: ToddlerLife(seed, 'gemini', real='train', talk=True, lessons=2, practice=1).live_day()
"""
import math, numpy as np
from school.homelife import HomeLife
from school.world import TODDLER


class ToddlerLife(HomeLife):
    def __init__(self, *a, **kw):
        kw.setdefault('world', TODDLER); super().__init__(*a, **kw)
        self.carrying = None; self.sib = (10.5, 5.5)                     # the sister: where she is (for the viewer; she is not drawn into its eyes yet)
        self.played = {'hide': 0, 'ball': 0, 'blocks': 0, 'book': 0, 'cup': 0, 'shoes': 0, 'search': 0}

    # ------------------------------------------------------------ what it can ask now
    def hear_robot(self, word, guess=None, close=0.0, loud=False, level=1.0):
        super().hear_robot(word, guess, close, loud=loud, level=level)       # (life 7A step 3) the voice level goes along too                    # (6A call) the loudness goes along
        if self.robot_said == 'up': self.robot_said = 'go'                 # 'up': pick me up (as 'go')
        elif self.robot_said == 'down': self.robot_said = 'stop'           # 'down': put me down (as 'stop')

    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):
        m = super().moment(move, voices)
        m['check']['things'] = {n: [round(p[0], 2), round(p[1], 2), n in self.hidden] for n, p in self.pos.items() if n in self.w.movable}
        m['check']['sib'] = [round(self.sib[0], 2), round(self.sib[1], 2)]
        return m

    def walk(self, tx, ty, face=None, say=None, stop=0.6, listen=True, light=True):
        for t in super().walk(tx, ty, face=face, say=say, stop=stop, listen=listen, light=light):
            if self.carrying: self.pos[self.carrying] = (self.x, self.y, self.w.room_of(self.x, self.y))   # in the hand: goes along, unseen
            if t[0][2] and abs(t[0][2]) >= 30 and self.rng.random() < 0.15: t = (t[0], list(t[1]) + [('left' if t[0][2] < 0 else 'right', 0)], t[2])
            yield t

    # ------------------------------------------------------------ small pieces of a toddler's day
    def _look(self, x, y):
        """the person turns it to look at a place (joint attention)"""
        a = math.degrees((math.atan2(y - self.y, x - self.x) - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); return a

    def _at(self, name, stop=0.9):
        x, y, _ = self.pos[name]
        for t in self.walk(x, y, stop=stop): yield t

    def _say(self, words, name=None, who=0):
        """one moment: it looks at the thing (if any) while the words are said"""
        a = self._look(*self.pos[name][:2]) if name else float(self.rng.uniform(-10, 10))
        if not name: self.step(0, a)
        return (0.0, 0.0, a, 0.0), [(w, who) for w in words], False

    def _hold(self, name):
        self.carrying = name; self.hidden.add(name)

    def _put_thing(self, name, x, y, hide=False):
        self.carrying = None; self.move_thing(name, x, y, hide=hide)

    def _near(self, x, y, d=0.6):
        """a free spot about d metres in front of it, toward (x, y)"""
        for k in range(12):
            a = self.h + self.rng.uniform(-0.6, 0.6); px, py = self.x + d * math.cos(a), self.y + d * math.sin(a)
            if self.w.free(px, py) and self.w.free(px + 0.2, py) and self.w.free(px - 0.2, py): return px, py
        return self.x, self.y

    def hide_and_find(self):
        """teddy goes into the toybox, is gone, is found again"""
        self.played['hide'] += 1
        yield from self._at('teddy'); yield self._say(['teddy'], 'teddy'); yield self._say(['teddy', 'here'], 'teddy')
        self._hold('teddy'); yield from self._at('toybox', stop=1.0); yield self._say(['toybox'], 'toybox')
        bx, by, _ = self.pos['toybox']; self._put_thing('teddy', bx, by, hide=True)
        yield self._say(['teddy', 'gone'], 'toybox')
        for _ in range(int(self.rng.integers(1, 4))): yield self._say(['where', 'teddy'] if self.rng.random() < 0.6 else [], 'toybox')
        px, py = self._near(bx, by); self._put_thing('teddy', px, py)
        yield self._say(['teddy', 'here'], 'teddy'); yield self._say(['wow'] + (['happy'] if self.rng.random() < 0.4 else []), 'teddy')

    def ball_play(self):
        """the ball rolls away and comes back: 'ball', 'more', 'again', 'wow'"""
        self.played['ball'] += 1
        if self.w.room_of(*self.pos['ball'][:2]) != self.w.room_of(self.x, self.y) and self.rng.random() < 0.5 and self.played['ball'] > 1:
            self.played['search'] += 1                                    # the sister took it somewhere: they look for it together
            yield self._say(['where', 'ball'])
        yield from self._at('ball', stop=1.2); yield self._say(['ball'], 'ball')
        for _ in range(int(self.rng.integers(2, 5))):
            x, y, _ = self.pos['ball']
            for k in range(10):
                nx, ny = x + self.rng.uniform(-1.5, 1.5), y + self.rng.uniform(-1.5, 1.5)
                if self.w.free(nx, ny) and self.w.room_of(nx, ny) == self.w.room_of(x, y) and math.hypot(nx - self.x, ny - self.y) > 0.6: break
            else: nx, ny = x, y
            self.move_thing('ball', (x + nx) / 2, (y + ny) / 2); yield self._say([], 'ball')          # it rolls (half way)
            self.move_thing('ball', nx, ny); yield self._say(['wow'] if self.rng.random() < 0.4 else ['ball'], 'ball')
            if self.rng.random() < 0.6: yield self._say(['more'] if self.rng.random() < 0.5 else ['again'], 'ball')

    def blocks(self):
        """the sister counts the blocks (her own voice and will: she stops when she likes)"""
        self.played['blocks'] += 1; bx, by, _ = self.pos['blocks']; self.sib = (bx - 0.6, by - 0.2)
        yield from self._at('blocks', stop=1.0); yield self._say(['blocks'], 'blocks'); yield self._say(['sister'], 'blocks')
        for w in ('one', 'two', 'three', 'four', 'five')[:int(self.rng.integers(2, 6))]: yield self._say([w], 'blocks', who=0)
        yield self._say(['wow'] if self.rng.random() < 0.5 else ['again'], 'blocks')

    def book(self):
        """reading together: the book and its pictures' words"""
        self.played['book'] += 1
        yield from self._at('book', stop=0.8); yield self._say(['book'], 'book')
        for w in self.rng.permutation(['cat', 'bird', 'tree'])[:int(self.rng.integers(2, 4))]:
            yield self._say([str(w)], 'book')
            if self.rng.random() < 0.3: yield self._say(['happy' if self.rng.random() < 0.5 else 'wow'], 'book')

    def cup_trip(self):
        """the cup is carried from where it is to another room (it goes along unseen) and put down: 'cup here'"""
        self.played['cup'] += 1
        yield from self._at('cup', stop=0.8); yield self._say(['cup'], 'cup'); self._hold('cup')
        tgt = [('sofa', 5.0, 3.0), ('kettle', 1.6, 1.2), ('blocks', 10.5, 6.8)][int(self.rng.integers(3))]
        for t in self.walk(tgt[1], tgt[2], stop=0.5): yield t
        px, py = self._near(tgt[1], tgt[2]); self._put_thing('cup', px, py); yield self._say(['cup', 'here'], 'cup')
        if self.rng.random() < 0.5: yield self._say(['more'], 'cup')

    def shoes(self):
        """shoes on before going out: 'shoes', 'on', 'go'"""
        self.played['shoes'] += 1
        yield from self._at('shoes', stop=0.8); yield self._say(['shoes'], 'shoes'); yield self._say(['shoes', 'on'], 'shoes'); yield self._say(['go'])

    def sister_moves_something(self):
        """when nobody looks, the sister takes the ball or the book to another room (found later)"""
        name = 'ball' if self.rng.random() < 0.7 else 'book'
        for _ in range(20):
            r = int(self.rng.choice([1, 3, 4, 5])); x0, y0, x1, y1 = self.w.rooms[r]['rect']
            x, y = self.rng.uniform(x0 + 0.8, x1 - 0.8), self.rng.uniform(y0 + 0.8, y1 - 0.8)
            if self.w.free(x, y) and self.w.room_of(x, y) != self.w.room_of(self.x, self.y): self.move_thing(name, x, y); self.sib = (x + 0.5, y); return

    def up_down(self):
        """put down and picked up again, with the words"""
        yield (0.0, 0.0, 0.0, 0.0), [('down', 0)], False
        for t in self.put_down(n=int(self.rng.integers(2, 4)), back=False, asked=False): yield t
        yield (0.0, 0.0, 0.0, 0.0), [('up', 0)], False

    # ------------------------------------------------------------ a toddler's day
    def between(self):
        """after a visit of the day, now and then: play (and the sister may have moved something meanwhile)"""
        yield from super().between()                                          # the echo game (if on)
        if not (8.5 < self.hour < 19.0) or self.rng.random() > 0.45 or self.carrying: return
        if self.rng.random() < 0.25: self.sister_moves_something()
        acts = [self.hide_and_find, self.ball_play, self.blocks, self.book, self.cup_trip, self.shoes]
        yield from acts[int(self.rng.integers(len(acts)))]()
        if self.talk and self.rng.random() < 0.3: yield from self.up_down()
