"""
homelife.py — a whole-life SEED: one home where every sense arrives AT ONCE, as in a person's day (owner 2026-12-11: "create
a seed data set for everything at once like a human experience"; finding its way in the dark the human way: knowing what
light is, where the switch is, and putting it on; infrared eyes as a superpower).

From where the body stands and looks, every moment gives RAW signals, never labels:
    eye      a colour image (48 x 64) rendered from its position: walls, floor, things; dark when the room is dark
    ir       two infrared eyes 5 cm apart (as a Gemini 2): they see in the dark (their own light), grey, with a dot pattern
    ears     two ears, raw 16 kHz: the things that make sound now, quieter with distance, left/right by direction
    words    what the people say (still words, until the ears learn speech): the carrier names what it looks at,
             says 'light' when it presses the switch; another person talks elsewhere
    body     its own movement [forward m, sideways m, turn deg, press] + the inner ear (IMU)
    clock    the hour
    teacher  the true depth (as a device's depth chip would give: only a night teacher)
    check    where it really is, the room, the lights (only for the tests; never given to the network)
The body is first CARRIED by a person who lives a day: kettle in the morning, TV in the evening, and in the evening, when a
room is dark, they walk to its switch by the door and press it. Later the network drives the body itself (act()).
"""
import math, numpy as np
from school import soundworld as sw

H, W, FOV, CAM_H, CEIL = 48, 64, math.radians(70), 1.4, 2.5
RES = 0.1; N = 80                                                     # an 8 x 8 m home in 10 cm cells
ROOMS = ['kitchen', 'living', 'bedroom', 'bathroom']
ROOM_COL = {0: (0.85, 0.75, 0.45), 1: (0.45, 0.6, 0.85), 2: (0.75, 0.5, 0.7), 3: (0.5, 0.8, 0.7)}
FLOOR_COL = {0: (0.55, 0.45, 0.35), 1: (0.4, 0.35, 0.3), 2: (0.35, 0.3, 0.4), 3: (0.75, 0.75, 0.75)}
# things: name, room, x, y, colour, height m, width m, sound kind, when it sounds
THINGS = [('kettle', 0, 1.0, 0.6, (0.9, 0.1, 0.1), 0.9, 0.4, 'kettle', 'used'), ('fridge', 0, 0.5, 3.2, (0.95, 0.95, 0.95), 1.8, 0.7, 'fridge', 'always'),
          ('tv', 1, 7.6, 1.6, (0.1, 0.1, 0.1), 1.2, 1.0, 'tv', 'used'), ('sofa', 1, 5.8, 3.3, (0.2, 0.5, 0.2), 0.8, 1.6, None, None),
          ('phone', 1, 4.6, 0.6, (0.9, 0.8, 0.1), 0.9, 0.3, 'phone', 'used'), ('bed', 2, 1.2, 7.3, (0.3, 0.3, 0.8), 0.6, 1.6, None, None),
          ('tap', 3, 7.5, 7.4, (0.7, 0.7, 0.75), 1.0, 0.4, 'tap', 'used'), ('dog', 2, 2.8, 5.0, (0.55, 0.35, 0.15), 0.5, 0.6, 'dog', 'sometimes')]
# a light switch per room, on the wall by its door, and where a person stands to press it (facing it)
SWITCH = {0: (3.9, 1.0), 1: (4.1, 1.0), 2: (3.9, 7.0), 3: (4.1, 7.0)}
STAND = {0: (3.4, 1.0, 0.0), 1: (4.6, 1.0, math.pi), 2: (3.4, 7.0, 0.0), 3: (4.6, 7.0, math.pi)}
WORDS = [t[0] for t in THINGS] + ['light', 'dark', 'tea', 'sleep'] + ROOMS + ['tomorrow', 'school', 'dinner']
WID = {w: i for i, w in enumerate(WORDS)}

def room_of(x, y): return (1 if x >= 4 else 0) + (2 if y >= 4 else 0)

def _walls():
    g = np.zeros((N, N), bool); g[0, :] = g[-1, :] = g[:, 0] = g[:, -1] = True
    g[39:41, :] = True; g[:, 39:41] = True                               # inner walls at 4 m
    for a, b in ((15, 25), (55, 65)): g[39:41, a:b] = False; g[a:b, 39:41] = False   # doors 1 m wide
    return g                                                             # g[x_cell, y_cell]
WALL = _walls()
# a fixed infrared dot pattern on everything (the projector's dots, fixed to the world so both IR eyes see the same dots)
_DOTS = np.random.default_rng(7).random((N * 4, N * 4)) > 0.93

def free(x, y): return 0 <= x < 8 and 0 <= y < 8 and not WALL[int(x / RES), int(y / RES)]

class HomeLife:
    def __init__(self, seed=0, profile='gemini', sec=0.5):
        self.rng = np.random.default_rng(seed); self.profile, self.sec = profile, sec
        self.x, self.y, self.h = 1.2, 6.5, -math.pi / 2; self.lights = [False] * 4; self.hour = 7.0; self.day = 0
        self.sounding = set(); self.prev = None

    # ------------------------------------------------------------ light
    def light(self, room):
        h = self.hour; day = max(0.0, min(1.0, (h - 6) / 1.5, (19.5 - h) / 1.5))   # daylight through the windows, dusk ~18-19.5
        return min(1.0, 0.03 + 0.85 * day + (0.9 if self.lights[room] else 0.0))

    # ------------------------------------------------------------ seeing
    def render(self, x, y, h, ir=False):
        """-> image (H, W, 3) uint8 (colour) or (H, W) uint8 (infrared), and the true depth (H, W) in metres"""
        u = (np.arange(W) + 0.5) / W * 2 - 1; ang = h + np.arctan(u * math.tan(FOV / 2)); cosr = np.cos(ang - h)
        ts = np.arange(0.05, 12, 0.02)[:, None]; px, py = x + ts * np.cos(ang), y + ts * np.sin(ang)
        cx, cy = np.clip((px / RES).astype(int), 0, N - 1), np.clip((py / RES).astype(int), 0, N - 1); hit = WALL[cx, cy]
        k = hit.argmax(0); t = ts[k, 0]; z = t * cosr                          # perpendicular distance to the wall per column
        hx, hy = px[k, np.arange(W)], py[k, np.arange(W)]; bx, by = px[np.maximum(k - 2, 0), np.arange(W)], py[np.maximum(k - 2, 0), np.arange(W)]
        wroom = np.array([room_of(a, b) for a, b in zip(bx, by)]); wu = np.where(np.abs(hx - np.round(hx / RES) * RES) < 1e-9, hy, hx + hy)
        v = ((np.arange(H) + 0.5) / H * 2 - 1)[:, None] * math.tan(FOV / 2) * H / W     # row slope (down > 0)
        plane = np.where(v > 0, CAM_H / np.maximum(v, 1e-6), (CEIL - CAM_H) / np.maximum(-v, 1e-6)) / 1.0
        depth = np.minimum(np.broadcast_to(z, (H, W)), plane).copy(); is_wall = (z[None, :] <= plane)
        img = np.zeros((H, W, 3), np.float32); bright = np.zeros((H, W), np.float32)
        wc = np.array([ROOM_COL[r] for r in wroom]) * (0.75 + 0.25 * np.sin(wu * 6 * (1 + wroom)))[:, None]
        img[:] = np.where(is_wall[..., None], wc[None], 0)
        fx, fy = x + plane * np.cos(ang)[None] / np.maximum(cosr[None], 1e-3), y + plane * np.sin(ang)[None] / np.maximum(cosr[None], 1e-3)
        froom = (fx >= 4).astype(int) + 2 * (fy >= 4).astype(int)
        flc = np.array([FLOOR_COL[r] for r in range(4)])[froom] * (0.85 + 0.15 * ((np.floor(fx * 2) + np.floor(fy * 2)) % 2))[..., None]
        img = np.where(is_wall[..., None], img, np.where((v > 0)[..., None], flc, 0.3))
        rooms_px = np.where(is_wall, wroom[None, :], froom)
        # things (and the switches) as upright boards, nearest last
        items = [(t[2], t[3], t[4], (0.0, t[5]), t[6], t[1]) for t in THINGS] + [(sx, sy, (1.0, 1.0, 1.0), (1.05, 1.35), 0.15, r) for r, (sx, sy) in SWITCH.items()]
        items = sorted(items, key=lambda it: -((it[0] - x) ** 2 + (it[1] - y) ** 2))
        for ox, oy, col, ht, wd, r in items:
            dx, dy = ox - x, oy - y; a = math.atan2(dy, dx) - h; a = (a + math.pi) % (2 * math.pi) - math.pi
            zz = math.hypot(dx, dy) * math.cos(a)
            if zz < 0.2 or abs(a) > FOV / 2 + 0.3: continue
            c = (math.tan(a) / math.tan(FOV / 2) + 1) / 2 * W; half = wd / 2 / zz / math.tan(FOV / 2) * W / 2
            c0, c1 = max(0, int(c - half)), min(W, int(c + half) + 1)
            if c0 >= c1: continue
            hgt = CAM_H - v[:, 0] * zz; rows = (hgt >= ht[0]) & (hgt <= ht[1])          # ht: (from, to) metres above the floor
            cols = np.arange(c0, c1); m = rows[:, None] & (depth[:, cols] > zz)
            if not m.any(): continue
            sub = img[:, cols]; sub[m] = col; img[:, cols] = sub
            dsub = depth[:, cols]; dsub[m] = zz; depth[:, cols] = dsub; rsub = rooms_px[:, cols]; rsub[m] = r; rooms_px[:, cols] = rsub
        if ir:                                                           # its own light: falls with distance, dots on everything
            g = img.mean(2) * 0.5 + 0.5 * np.clip(1.5 / (depth ** 2 + 0.5), 0, 1)
            px_ = np.clip(((x + depth * np.cos(ang)[None] / np.maximum(cosr[None], 1e-3)) * 40).astype(int), 0, N * 4 - 1)
            py_ = np.clip(((y + depth * np.sin(ang)[None] / np.maximum(cosr[None], 1e-3)) * 40).astype(int), 0, N * 4 - 1)
            g = np.where(_DOTS[px_, py_], np.minimum(1, g + 0.35 * np.clip(2 / (depth + 0.5), 0, 1)), g)
            g = g + 0.02 * self.rng.standard_normal(g.shape)
            return (np.clip(g, 0, 1) * 255).astype(np.uint8), depth
        lit = np.vectorize(self.light)(rooms_px).astype(np.float32) if True else 1
        img = img * lit[..., None] + 0.015 * self.rng.standard_normal(img.shape)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8), depth

    # ------------------------------------------------------------ hearing
    def hear(self):
        n = int(self.sec * sw.SR); mix = np.zeros((2, n), np.float32)
        for t in THINGS:
            name, kind, when = t[0], t[7], t[8]
            if kind is None: continue
            on = when == 'always' or name in self.sounding or (when == 'sometimes' and self.rng.random() < 0.15)
            if not on: continue
            dx, dy = t[2] - self.x, t[3] - self.y; d = max(0.5, math.hypot(dx, dy)); a = math.atan2(dy, dx) - self.h
            through = 1.0 if room_of(t[2], t[3]) == room_of(self.x, self.y) else 0.3            # a wall between: muffled
            vol = (0.15 if name == 'fridge' else 1.0) * through
            mix += sw.at((sw.make(kind, self.rng, self.sec).astype(np.float32) * vol).astype(np.int16), d, float(np.clip(-math.sin(a), -1, 1))).astype(np.float32)
        mix += 30 * self.rng.standard_normal(mix.shape)
        return np.clip(mix, -32768, 32767).astype(np.int16)

    # ------------------------------------------------------------ one moment, all senses at once
    def moment(self, move=(0.0, 0.0, 0.0, 0.0), voices=()):
        img, depth = self.render(self.x, self.y, self.h)
        m = {'t': self.hour, 'eyes': [img], 'colour': img, 'ears': self.hear(), 'words': list(voices), 'hour': self.hour,
             'move': list(move), 'teacher': {'depth': depth}, 'ir': None,
             'check': {'x': self.x, 'y': self.y, 'h': self.h, 'room': room_of(self.x, self.y), 'lights': list(self.lights),
                       'lit': self.light(room_of(self.x, self.y)), 'sees': self.sees()}}
        if self.profile == 'gemini':
            ox, oy = -math.sin(self.h) * 0.025, math.cos(self.h) * 0.025
            l, _ = self.render(self.x + ox, self.y + oy, self.h, ir=True); r, _ = self.render(self.x - ox, self.y - oy, self.h, ir=True)
            m['ir'] = [l, r]
        turn = move[2]; m['balance'] = np.array([0.3 * self.rng.standard_normal(), 9.8 + 0.2 * self.rng.standard_normal(), 2 * move[0] + 0.2 * self.rng.standard_normal(),
                                                0, 0, turn + 2 * self.rng.standard_normal(), 0.3 if move[0] > 0 else 0.02], np.float32)
        return m

    def sees(self):
        """the thing most in the middle of the view (for grading names only)"""
        best, ba = None, 0.35
        for t in THINGS:
            dx, dy = t[2] - self.x, t[3] - self.y; a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)
            if a < ba and math.hypot(dx, dy) < 5 and room_of(t[2], t[3]) == room_of(self.x, self.y): best, ba = t[0], a
        return best

    # ------------------------------------------------------------ the body moves (the person, or later the network)
    def step(self, fwd, turn_deg, press=False):
        self.h = (self.h + math.radians(turn_deg) + math.pi) % (2 * math.pi) - math.pi
        moved = 0.0
        for _ in range(int(abs(fwd) / 0.05) + 1):
            s = min(0.05, abs(fwd) - moved) * (1 if fwd >= 0 else -1)
            if s == 0: break
            nx, ny = self.x + s * math.cos(self.h), self.y + s * math.sin(self.h)
            if not free(nx, ny) or not free(nx + 0.15 * math.cos(self.h), ny + 0.15 * math.sin(self.h)): break
            self.x, self.y = nx, ny; moved += abs(s)
        pressed = False
        if press:
            r = room_of(self.x, self.y); sx, sy = SWITCH[r]; dx, dy = sx - self.x, sy - self.y
            a = abs((math.atan2(dy, dx) - self.h + math.pi) % (2 * math.pi) - math.pi)
            if math.hypot(dx, dy) < 0.8 and a < math.radians(50): self.lights[r] = not self.lights[r]; pressed = True
        self.hour += 1 / 600                                                # ~6 s a step
        return moved, pressed

    # ------------------------------------------------------------ the person's way: waypoints through the doors
    def path_to(self, tx, ty):
        pts, r0, r1 = [], room_of(self.x, self.y), room_of(tx, ty)
        doors = {(0, 1): (4.0, 2.0), (1, 0): (4.0, 2.0), (2, 3): (4.0, 6.0), (3, 2): (4.0, 6.0), (0, 2): (2.0, 4.0), (2, 0): (2.0, 4.0), (1, 3): (6.0, 4.0), (3, 1): (6.0, 4.0)}
        if r0 != r1:
            if (r0, r1) in doors: pts.append(doors[(r0, r1)])
            else:
                mid = next(m for m in range(4) if (r0, m) in doors and (m, r1) in doors); pts += [doors[(r0, mid)], doors[(mid, r1)]]
        return pts + [(tx, ty)]

    def walk(self, tx, ty, face=None, say=None, stop=0.6):
        """the carrier walks there (steps of <= 0.5 m, turns <= 45 deg); yields (move, voices, pressed) per moment"""
        for wx, wy in self.path_to(tx, ty):
            last = (wx, wy) == (tx, ty)
            for _ in range(40):
                d = math.hypot(wx - self.x, wy - self.y)
                if d < (stop if last else 0.3): break
                want = math.atan2(wy - self.y, wx - self.x); a = math.degrees((want - self.h + math.pi) % (2 * math.pi) - math.pi)
                turn = max(-45, min(45, a)); fwd = min(0.5, d) if abs(a) < 50 else 0.0
                mv, _ = self.step(fwd, turn); yield (mv, 0.0, turn, 0.0), say or [], False
            if self.dark_here() and self.profile is not None: yield from self.light_on()
        if face is not None:
            a = math.degrees((face - self.h + math.pi) % (2 * math.pi) - math.pi)
            self.step(0, a); yield (0.0, 0.0, a, 0.0), say or [], False

    def dark_here(self): return self.light(room_of(self.x, self.y)) < 0.3

    def light_on(self, off=False):
        """the human way in the dark: go to the room's switch, face it, press; says 'light'"""
        r = room_of(self.x, self.y); sx, sy, face = STAND[r]
        for _ in range(30):
            d = math.hypot(sx - self.x, sy - self.y)
            if d < 0.25: break
            want = math.atan2(sy - self.y, sx - self.x); a = math.degrees((want - self.h + math.pi) % (2 * math.pi) - math.pi)
            turn = max(-45, min(45, a)); fwd = min(0.5, d) if abs(a) < 50 else 0.0; mv, _ = self.step(fwd, turn); yield (mv, 0.0, turn, 0.0), [], False
        a = math.degrees((face - self.h + math.pi) % (2 * math.pi) - math.pi); self.step(0, a); yield (0.0, 0.0, a, 0.0), [], False
        if self.lights[r] == off:
            _, p = self.step(0, 0, press=True); yield (0.0, 0.0, 0.0, 1.0), [('light', 0)], p

    # ------------------------------------------------------------ a day of the carrier's life
    PLAN = [(7.0, 'bed', 'sleep'), (7.4, 'kettle', 'tea'), (8.0, 'tap', None), (12.5, 'fridge', 'dinner'), (16.0, 'phone', None), (18.6, 'kettle', 'tea'),
            (19.3, 'tv', None), (20.5, 'sofa', None), (21.3, 'phone', 'tomorrow'), (22.4, 'bed', 'sleep')]

    def live_day(self):
        """yields moments of one day (each with its move, the words heard, and check)"""
        self.day += 1; plan = list(self.PLAN)
        if self.rng.random() < 0.3: i, j = self.rng.choice(len(plan), 2, replace=False); plan[i], plan[j] = (plan[j][0], plan[i][1], plan[i][2]), (plan[i][0], plan[j][1], plan[j][2]); plan.sort()
        self.x, self.y, self.h = 1.2, 6.6, -math.pi / 2; self.lights = [False] * 4
        for hour, thing, word in plan:
            self.hour = hour + self.rng.uniform(-0.2, 0.2); t = next(tt for tt in THINGS if tt[0] == thing)
            face = math.atan2(t[3] - self.y, t[2] - self.x)
            for mv, said, p in self.walk(t[2], t[3], stop=0.9 if thing != 'bed' else 0.7):
                yield self.moment(mv, said)
            self.h = math.atan2(t[3] - self.y, t[2] - self.x)
            if t[8] == 'used': self.sounding.add(thing)
            for k in range(4):                                          # stays a while, looks at it, names it now and then
                said = []
                if self.rng.random() < 0.5: said.append((thing, 0))
                if word and self.rng.random() < 0.3: said.append((word, 0))
                if self.rng.random() < 0.15: said.append((ROOMS[room_of(self.x, self.y)], 0))
                if self.rng.random() < 0.2: said.append((str(self.rng.choice(['tomorrow', 'school', 'dinner'])), 1))   # another person, elsewhere
                turn = float(self.rng.uniform(-15, 15)); self.step(0, turn); yield self.moment((0.0, 0.0, turn, 0.0), said)
            self.sounding.discard(thing)
        if any(self.lights):                                            # bedtime: the light off
            for mv, said, p in self.light_on(off=True): yield self.moment(mv, said)
