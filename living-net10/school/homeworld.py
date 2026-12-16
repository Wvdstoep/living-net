"""
homeworld.py — the twin's home: space and time with a known truth (the first part of N5).
Rooms are boxes in metres. Each thing (one per kind, a real COCO kind) has a routine: which room it is in at which hour.
A day: the child wakes at 7 and goes from room to room until 21; every tick it stands somewhere in a room and looks at the
things that are there (real photos of that kind, chosen by the runner) and sometimes hears one named. Some days a thing is
moved for a few hours (it is somewhere else than usual): the test of surprise. Nothing here is shown to the network but
what a child would get: a look, the words, where it stands, the hour.
"""
import random, collections

ROOMS = {'kitchen': (0, 0, 4, 4), 'living': (4, 0, 10, 4), 'bedroom': (0, 4, 5, 8), 'bathroom': (5, 4, 7, 8), 'hall': (7, 4, 12, 8)}
# kinds a home has, and where each usually is: [(from hour, to hour, room)] — the rest of the day in its home room
PREFER = [
    ('refrigerator', 'kitchen', []), ('oven', 'kitchen', []), ('sink', 'kitchen', []), ('bed', 'bedroom', []), ('toilet', 'bathroom', []),
    ('couch', 'living', []), ('tv', 'living', []), ('clock', 'hall', []),
    ('cup', 'kitchen', [(9, 13, 'living'), (19, 22, 'living')]), ('book', 'bedroom', [(10, 16, 'living')]),
    ('laptop', 'hall', [(9, 17, 'living')]), ('umbrella', 'hall', []), ('bottle', 'kitchen', [(12, 15, 'living')]),
    ('bowl', 'kitchen', []), ('cat', 'living', [(7, 9, 'kitchen'), (20, 24, 'bedroom')]), ('dog', 'hall', [(7, 9, 'kitchen'), (12, 18, 'living')]),
    ('backpack', 'hall', [(8, 15, 'bedroom')]), ('chair', 'kitchen', []), ('vase', 'living', []), ('toothbrush', 'bathroom', []),
]
# where the child usually is at each hour (with some wandering)
DAY = {7: 'bedroom', 8: 'kitchen', 9: 'bathroom', 10: 'living', 11: 'living', 12: 'kitchen', 13: 'living', 14: 'bedroom', 15: 'hall',
       16: 'living', 17: 'living', 18: 'kitchen', 19: 'living', 20: 'bathroom', 21: 'bedroom'}


class HomeWorld:
    def __init__(self, seed=1, kinds=None, max_things=14, wander=0.3, name_p=0.35, move_p=0.4, ambient_p=0.3):
        self.rng = random.Random(seed); self.seed = seed; self.rooms = list(ROOMS); self.wander, self.name_p, self.move_p, self.ambient_p = wander, name_p, move_p, ambient_p
        have = set(kinds) if kinds is not None else None
        self.things = [{'name': k, 'kind': k, 'home': r, 'sched': s} for k, r, s in PREFER if have is None or k in have][:max_things]

    # ---------- the truth ----------
    def usual_room(self, t, hour):
        for a, b, r in t['sched']:
            if a <= hour < b: return r
        return t['home']
    def room_of(self, t, hour, day=None, moves=()):
        for m in moves:
            if m['thing'] == t['name'] and m['from'] <= hour < m['to']: return m['room']
        return self.usual_room(t, hour)
    def room_at(self, x, y):
        for r, (x0, y0, x1, y1) in ROOMS.items():
            if x0 <= x < x1 and y0 <= y < y1: return r
        return None
    def centre(self, room):
        x0, y0, x1, y1 = ROOMS[room]; return ((x0 + x1) / 2, (y0 + y1) / 2)
    def most_room(self):
        return collections.Counter(DAY.values()).most_common(1)[0][0]

    # ---------- a day ----------
    def day(self, d, force_move=False):
        rng = random.Random(self.seed * 100003 + d); moves = []
        movable = [t for t in self.things if t['sched'] or t['kind'] in ('umbrella', 'bowl', 'chair', 'book', 'cup', 'backpack')]
        if movable and (force_move or rng.random() < self.move_p):
            t = rng.choice(movable); a = rng.randint(8, 17); h = a + rng.randint(2, 4)
            usual = {self.usual_room(t, x) for x in range(a, h)}; to = rng.choice([r for r in self.rooms if r not in usual])
            moves.append({'thing': t['name'], 'room': to, 'from': a, 'to': h})
        ticks = []
        for hour in range(7, 22):
            room = DAY[hour] if rng.random() > self.wander else rng.choice(self.rooms)
            for k in range(4):                                             # four moments in each hour
                h = hour + k / 4; x0, y0, x1, y1 = ROOMS[room]; pos = (rng.uniform(x0 + 0.2, x1 - 0.2), rng.uniform(y0 + 0.2, y1 - 0.2))
                here = [t for t in self.things if self.room_of(t, h, d, moves) == room]
                sees = [{'kind': t['kind'], 'name': t['name'], 'named': rng.random() < self.name_p} for t in here]
                ticks.append({'hour': h, 'room': room, 'pos': pos, 'sees': sees, 'ambient': rng.random() < self.ambient_p})
        return {'ticks': ticks, 'moves': moves}

    def describe(self):
        return {'rooms': ROOMS, 'things': [{'kind': t['kind'], 'home': t['home'], 'sched': t['sched']} for t in self.things], 'childDay': DAY}
