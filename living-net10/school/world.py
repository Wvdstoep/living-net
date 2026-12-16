"""
world.py — a world for the self to live in, described once: rooms, walls and doors, the things in it, the light switches,
the words people say there. Worlds GROW: the toddler world is the baby home, unchanged, with a new wing and more things and
words, so a self that learned the baby home walks into a bigger version of the same place (and nothing it knew is moved).

  BABY     8 x 8 m: kitchen, living, bedroom, bathroom; 8 things; 31 words (exactly the home homelife.py always had)
  TODDLER  12 x 8 m: the baby home + a nursery and a playroom (doors from the living room and the bathroom); things that can
           be carried and hidden (ball, teddy, cup, book, shoes) and a toybox to hide them in; more words, appended after the
           baby's (so every word it knew keeps its number)

things: (name, room, x, y, colour, height m, width m, sound kind, when it sounds)   - as homelife.THINGS always was
"""
import math, numpy as np

RES = 0.1                                                              # 10 cm cells


def _lay(kind, i, default):
    """(6A day) the running life's switch layout if there is one (school.homelife.LAYOUT), else the world's default"""
    try:
        from school.homelife import LAYOUT
        return LAYOUT[kind].get(i, default) if LAYOUT else default
    except Exception: return default


def _moving():
    """(6A memory) the things that move house during a life (school.homelife.MOVING), for the viewer"""
    try:
        from school.homelife import MOVING; return MOVING
    except Exception: return ()


class World:
    def __init__(self, name, size, rooms, walls, doors, things, words, spoken, movable=(), container=None):
        self.name = name; self.SX, self.SY = size; self.NX, self.NY = int(round(self.SX / RES)), int(round(self.SY / RES))
        self.rooms = rooms; self.ROOMS = [r['name'] for r in rooms]
        self.ROOM_COL = {i: r['wall'] for i, r in enumerate(rooms)}; self.FLOOR_COL = {i: r['floor'] for i, r in enumerate(rooms)}
        self.SWITCH = {i: r['switch'] for i, r in enumerate(rooms)}; self.STAND = {i: r['stand'] for i, r in enumerate(rooms)}
        self.WALL = walls; self.doors = doors; self.THINGS = things; self.WORDS = list(words); self.WID = {w: i for i, w in enumerate(self.WORDS)}
        self.SPOKEN = tuple(spoken); self.movable = set(movable); self.container = container
        g = np.zeros((self.NX, self.NY), np.int64)                         # the room of every 10 cm cell (by its centre)
        cx, cy = (np.arange(self.NX) + 0.5) * RES, (np.arange(self.NY) + 0.5) * RES
        for i, r in enumerate(rooms):
            x0, y0, x1, y1 = r['rect']; g[np.ix_((cx >= x0) & (cx < x1), (cy >= y0) & (cy < y1))] = i
        self.room_grid = g
        self.DOTS = np.random.default_rng(7).random((self.NX * 4, self.NY * 4)) > 0.93   # the infrared projector's dots, fixed to the world

    def room_of(self, x, y):
        x = min(max(x, 0.0), self.SX - 1e-6); y = min(max(y, 0.0), self.SY - 1e-6)
        for i, r in enumerate(self.rooms):
            x0, y0, x1, y1 = r['rect']
            if x0 <= x < x1 and y0 <= y < y1: return i
        return 0

    def rooms_at(self, fx, fy):
        """vectorised room_of for arrays of floor points"""
        out = np.zeros(np.shape(fx), np.int64)
        fx = np.clip(fx, 0, self.SX - 1e-6); fy = np.clip(fy, 0, self.SY - 1e-6)
        for i, r in enumerate(self.rooms):
            x0, y0, x1, y1 = r['rect']; out = np.where((fx >= x0) & (fx < x1) & (fy >= y0) & (fy < y1), i, out)
        return out

    def free(self, x, y):
        return 0 <= x < self.SX and 0 <= y < self.SY and not self.WALL[int(x / RES), int(y / RES)]

    def path(self, r0, r1):
        """door points from room r0 to room r1 (the fewest doors; ties: lower room numbers first)"""
        if r0 == r1: return []
        nb = {}
        for a, b, p in self.doors: nb.setdefault(a, []).append((b, p)); nb.setdefault(b, []).append((a, p))
        prev, todo = {r0: None}, [r0]
        while todo:
            nxt = []
            for a in todo:
                for b, p in sorted(nb.get(a, [])):
                    if b not in prev: prev[b] = (a, p); nxt.append(b)
            todo = nxt
        pts, r = [], r1
        while prev.get(r) is not None: a, p = prev[r]; pts.append(p); r = a
        return pts[::-1]

    def export(self):
        """for the 3D viewer: walls as rectangles, rooms, things"""
        out, seen, W = [], np.zeros_like(self.WALL), self.WALL
        for i in range(self.NX):
            for j in range(self.NY):
                if W[i, j] and not seen[i, j]:
                    k = j
                    while k < self.NY and W[i, k] and not seen[i, k]: k += 1
                    l = i
                    while l < self.NX and all(W[l, jj] and not seen[l, jj] for jj in range(j, k)): l += 1
                    seen[i:l, j:k] = True; out.append([round(i * RES, 2), round(j * RES, 2), round(l * RES, 2), round(k * RES, 2)])
        return {'name': self.name, 'size': max(self.SX, self.SY), 'sx': self.SX, 'sy': self.SY, 'walls': out,
                'rooms': [{'name': r['name'], 'x': r['rect'][0], 'y': r['rect'][1], 'x1': r['rect'][2], 'y1': r['rect'][3], 'wall': r['wall'], 'floor': r['floor'],
                           'switch': _lay('switch', i, r['switch']), 'stand': _lay('stand', i, r['stand'])[:2], 'switch2': _lay('switch2', i, None)} for i, r in enumerate(self.rooms)],   # (6A day) the life's layout, for the viewer
                'things': [{'name': t[0], 'room': t[1], 'x': t[2], 'y': t[3], 'colour': t[4], 'h': t[5], 'w': t[6], 'sound': t[7], 'movable': t[0] in self.movable or t[0] in _moving()} for t in self.THINGS],
                'words': self.WORDS}


# ------------------------------------------------------------------ the baby home (exactly as it always was)
def _baby_walls(nx=80, ny=80):
    g = np.zeros((nx, ny), bool); g[0, :] = g[-1, :] = g[:, 0] = g[:, -1] = True
    g[39:41, :] = True; g[:80, 39:41] = True                             # inner walls at 4 m
    for a, b in ((15, 25), (55, 65)): g[39:41, a:b] = False; g[a:b, 39:41] = False   # doors 1 m wide
    return g

BABY_ROOMS = [
    {'name': 'kitchen',  'rect': (0, 0, 4, 4), 'wall': (0.85, 0.75, 0.45), 'floor': (0.55, 0.45, 0.35), 'switch': (3.9, 1.0), 'stand': (3.4, 1.0, 0.0), 'photos': 0},
    {'name': 'living',   'rect': (4, 0, 8, 4), 'wall': (0.45, 0.6, 0.85),  'floor': (0.4, 0.35, 0.3),   'switch': (4.1, 1.0), 'stand': (4.6, 1.0, math.pi), 'photos': 1},
    {'name': 'bedroom',  'rect': (0, 4, 4, 8), 'wall': (0.75, 0.5, 0.7),   'floor': (0.35, 0.3, 0.4),   'switch': (3.9, 7.0), 'stand': (3.4, 7.0, 0.0), 'photos': 2},
    {'name': 'bathroom', 'rect': (4, 4, 8, 8), 'wall': (0.5, 0.8, 0.7),    'floor': (0.75, 0.75, 0.75), 'switch': (4.1, 7.0), 'stand': (4.6, 7.0, math.pi), 'photos': 3}]
BABY_DOORS = [(0, 1, (4.0, 2.0)), (2, 3, (4.0, 6.0)), (0, 2, (2.0, 4.0)), (1, 3, (6.0, 4.0))]
BABY_THINGS = [('kettle', 0, 1.0, 0.6, (0.9, 0.1, 0.1), 0.9, 0.4, 'kettle', 'used'), ('fridge', 0, 0.5, 3.2, (0.95, 0.95, 0.95), 1.8, 0.7, 'fridge', 'always'),
               ('tv', 1, 7.6, 1.6, (0.1, 0.1, 0.1), 1.2, 1.0, 'tv', 'used'), ('sofa', 1, 5.6, 0.8, (0.2, 0.5, 0.2), 0.8, 1.6, None, None),   # (life 8) the sofa stood on the living-bathroom door; now by the north wall
               ('phone', 1, 4.6, 0.6, (0.9, 0.8, 0.1), 0.9, 0.3, 'phone', 'used'), ('bed', 2, 1.2, 7.3, (0.3, 0.3, 0.8), 0.6, 1.6, None, None),
               ('tap', 3, 7.5, 7.4, (0.7, 0.7, 0.75), 1.0, 0.4, 'tap', 'used'), ('dog', 2, 2.8, 5.0, (0.55, 0.35, 0.15), 0.5, 0.6, 'dog', 'sometimes')]
BABY_WORDS = [t[0] for t in BABY_THINGS] + ['light', 'dark', 'tea', 'sleep'] + [r['name'] for r in BABY_ROOMS] + ['tomorrow', 'school', 'dinner'] + ['on', 'off', 'go', 'stop', 'yes', 'no', 'house']
BABY_SPOKEN = ('dog', 'bed', 'on', 'off', 'go', 'stop', 'yes', 'no', 'house')
BABY = World('baby home', (8.0, 8.0), BABY_ROOMS, _baby_walls(), BABY_DOORS, BABY_THINGS, BABY_WORDS, BABY_SPOKEN)


# ------------------------------------------------------------------ the toddler world: the same home + a new wing
def _toddler_walls():
    g = np.zeros((120, 80), bool); g[:80] = _baby_walls()                 # the baby home, cell for cell
    g[79:81, :] = True; g[-1, :] = True; g[80:, 0] = g[80:, -1] = True   # its east wall stays a wall (now inner), the wing's outer walls
    g[80:, 39:41] = True                                                  # the wing: nursery (north) / playroom (south)
    g[79:81, 15:25] = False; g[79:81, 55:65] = False                     # doors: living -> nursery, bathroom -> playroom
    g[95:105, 39:41] = False                                             # nursery <-> playroom
    return g

TODDLER_ROOMS = BABY_ROOMS + [
    {'name': 'nursery',  'rect': (8, 0, 12, 4), 'wall': (0.95, 0.8, 0.6), 'floor': (0.6, 0.5, 0.45), 'switch': (8.1, 1.0), 'stand': (8.6, 1.0, math.pi), 'photos': 2},
    {'name': 'playroom', 'rect': (8, 4, 12, 8), 'wall': (0.6, 0.85, 0.5), 'floor': (0.5, 0.45, 0.6),  'switch': (8.1, 7.0), 'stand': (8.6, 7.0, math.pi), 'photos': 1}]
TODDLER_DOORS = BABY_DOORS + [(1, 4, (8.0, 2.0)), (3, 5, (8.0, 6.0)), (4, 5, (10.0, 4.0))]
TODDLER_THINGS = BABY_THINGS + [
    ('toybox', 4, 11.3, 0.6, (0.9, 0.75, 0.2), 0.6, 0.9, None, None), ('teddy', 4, 11.3, 3.2, (0.7, 0.5, 0.3), 0.5, 0.4, None, None),
    ('ball', 5, 10.0, 6.2, (0.95, 0.45, 0.1), 0.3, 0.3, None, None), ('blocks', 5, 11.2, 7.3, (0.2, 0.7, 0.3), 0.3, 0.45, None, None),
    ('book', 5, 8.7, 7.4, (0.8, 0.15, 0.5), 0.35, 0.35, None, None), ('shoes', 5, 8.7, 4.6, (0.3, 0.2, 0.12), 0.2, 0.45, None, None),
    ('cup', 0, 2.2, 0.5, (0.2, 0.6, 0.95), 0.35, 0.25, None, None)]
TODDLER_NEW_WORDS = ['toybox', 'teddy', 'ball', 'blocks', 'book', 'shoes', 'cup', 'nursery', 'playroom',
                     'where', 'gone', 'here', 'more', 'again', 'give', 'play', 'sister', 'up', 'down', 'left', 'right',
                     'cat', 'bird', 'tree', 'happy', 'wow', 'one', 'two', 'three', 'four', 'five', 'follow', 'forward']
TODDLER_SPOKEN = BABY_SPOKEN + ('up', 'down', 'left', 'right', 'cat', 'bird', 'tree', 'happy', 'wow', 'one', 'two', 'three', 'four', 'five', 'follow', 'forward')
TODDLER = World('toddler home', (12.0, 8.0), TODDLER_ROOMS, _toddler_walls(), TODDLER_DOORS, TODDLER_THINGS, BABY_WORDS + TODDLER_NEW_WORDS,
                TODDLER_SPOKEN, movable=('teddy', 'ball', 'book', 'shoes', 'cup'), container='toybox')

# ------------------------------------------------------------------ (life 7A step 5) the baby home with two toys it can push itself
BABY7_THINGS = BABY_THINGS + [('ball', 1, 6.4, 2.4, (0.95, 0.45, 0.1), 0.3, 0.3, None, None), ('teddy', 2, 2.4, 6.4, (0.7, 0.5, 0.3), 0.5, 0.4, None, None)]
BABY7 = World('baby home with toys', (8.0, 8.0), BABY_ROOMS, _baby_walls(), BABY_DOORS, BABY7_THINGS, BABY_WORDS + ['ball', 'teddy'], BABY_SPOKEN, movable=('ball', 'teddy'))
PUSH = {'ball': (0.35, 3), 'teddy': (0.15, 0)}                           # how far a push moves it, and how many moments it keeps rolling

from school.things9 import NEW_THINGS as _T9, HOLD as _H9, NEW_WORDS as _W9       # (life 9 step 2) the world of things
from school.speech9 import NEW_WORDS as _S9                                         # (life 9 step 3) the words of the talk about them
BABY9_THINGS = BABY7_THINGS + _T9
BABY9 = World('baby home with things', (8.0, 8.0), BABY_ROOMS, _baby_walls(), BABY_DOORS, BABY9_THINGS, BABY_WORDS + ['ball', 'teddy'] + [w for w in _W9 + _S9 if w not in BABY_WORDS + ['ball', 'teddy']], BABY_SPOKEN, movable=_H9)
BABY9.things9 = True; BABY9.speech9 = True

WORLDS = {'baby': BABY, 'toddler': TODDLER, 'baby7': BABY7, 'baby9': BABY9}
