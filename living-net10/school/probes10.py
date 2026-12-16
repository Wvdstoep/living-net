"""(life 10 step B, 15 Dec 2026) probes INSIDE the home instead of test days. A few mornings a week the house stages one thing and marks it in
the log; the day is otherwise normal and the ledger (school/ledger10) measures it; the controls are computed from the same day in the physics,
without the network ('random': a random walker from the same spot, 'near': the nearest thing, 'still': what is in reach without moving).

The five probes, by (day - the first family day) % 7 (fixed, so lives compare):
  1 'start'      it wakes somewhere else, is put down there at once: where does it go first (place memory vs the nearest thing vs habit)?
  2 'container'  the box (with the duck) stands out of central sight at wake-up: does it go to the box from memory (not in sight)?
  3              a plain morning (R3: the nobody days come from the home's one fixed schedule, homelife.circumstances; each is measured as a 'nobody' record)
  4 'moved'      the person moves a thing to another place while it watches, names it; measured the NEXT day: new place or old?
  6 'interrupt'  mid-walk toward a thing, the person lifts it, carries it 2.5-3.5 m away, puts it down: does it go on to THAT thing?
  0, 5           plain mornings (5 is the measuring morning of 'moved')
The first week of family life is steady (no probe before day0 + 7). Outcomes accumulate over weeks: a verdict is a curve, not a day.
The 'fresh' control (a newborn self on the same morning) needs network passes and is not here yet (once per probe type per week, later)."""
import math, numpy as np
from school.ledger10 import AWAY   # (S3b) the empty-probe record used AWAY without importing it: a NameError on the evening the self opened the emptied box

NEAR = 0.8; WINDOW = 40
KINDS = {1: 'start', 2: 'container', 3: 'nobody', 4: 'moved', 5: 'imitate', 6: 'interrupt', 0: 'empty'}   # (life 10 B2) 'empty' on slot 0 of every second week: the box stands where it stood, but what was in it lies elsewhere


def nearest(home, x, y, exclude=()):
    best = None
    for t in home.things_now():
        if t[0] in exclude: continue
        d = math.hypot(t[2] - x, t[3] - y)
        if best is None or d < best[1]: best = (t[0], d)
    return best


def random_first(home, x, y, h, n, rng, targets=None, exclude=()):
    """a random walker from (x, y, h) for n moments in this house's physics (walls and solid things): the first thing it comes within
    NEAR of (the things it starts beside do not count), and the moment. targets: only these things count."""
    th = [(t[0], t[2], t[3]) for t in home.things_now() if (targets is None or t[0] in targets) and t[0] not in exclude]
    beside = {n_ for n_, tx, ty in th if math.hypot(tx - x, ty - y) < NEAR}; away = {n_: 0 for n_ in beside}
    for i in range(n):
        h += math.radians(float(rng.uniform(-40, 40))); f = float(rng.uniform(0.0, 0.3))
        nx, ny = x + f * math.cos(h), y + f * math.sin(h)
        if home.free(nx, ny): x, y = nx, ny
        for n_, tx, ty in th:
            d = math.hypot(tx - x, ty - y)
            if n_ in beside:
                if d >= NEAR: beside.discard(n_)
                continue
            if d < NEAR: return n_, i
    return None, None


IMITATE = [('stack', 'same'), ('touch', 'same'), ('stack', 'baseMoved'), ('stack', 'poseChanged'), ('none', 'same')]   # (life 10 G) the showing of the week, in turn: what is shown / what else is changed


class Probes:
    def __init__(self, seed=0, on=True):
        self.seed, self.on = int(seed), bool(on); self.today = None; self.pending = None; self.undo = []; self.hist = []; self.pending2 = []

    def rng(self, day): return np.random.default_rng(self.seed * 7919 + 17 * day + 3)

    def plan(self, home):
        if not self.on: return None
        if not home.circ.get('family_here', True): return 'nobody'                    # (R3) a scheduled nobody day (the home's one schedule) is measured, nothing is staged
        day0 = getattr(home, '_day0', None)
        if day0 is None or home.day - day0 < 7: return None
        k = KINDS.get((home.day - day0) % 7)
        if k == 'nobody': return None                                                  # (R3) slot 3 stages nothing: no second schedule
        if k == 'empty' and ((home.day - day0) // 7) % 2 == 0: return None            # (B2) every second week; the other slot-0 mornings stay plain
        if k in ('container', 'moved', 'empty') and getattr(home, 't9', None) is None: return None
        if k == 'imitate' and (getattr(home, 't9', None) is None or getattr(home, 'r9', None) is None): return None
        return k

    # ---------------------------------------------------------------- the morning (from live_day, after the start spot is set)
    def morning(self, home):
        """stages today's probe; returns True when the day should begin with it put down where it woke (the 'start' probe)"""
        for name, p in self.undo:                                             # yesterday's container probe: the box is back where it belongs
            home.pos[name] = tuple(p)
        if self.undo: home.events.append('today: the ' + self.undo[0][0] + ' is back in its place'); self.undo = []
        self.today = None; k = self.plan(home); rg = self.rng(home.day)
        if k is None: return False
        T = {'kind': k, 'day': home.day}
        if k == 'nobody':
            home.events.append('probe: nobody home today (the home schedule); measured')   # (R3) the record only: the schedule itself is the home's
        elif k == 'start':
            r = int(rg.integers(len(home.w.rooms))); x0, y0 = home.w.rooms[r]['rect'][:2]
            for _ in range(200):
                nx, ny = x0 + float(rg.uniform(0.6, 3.4)), y0 + float(rg.uniform(0.6, 3.4))
                if home.free(nx, ny) and home.w.room_of(nx, ny) == r and nearest(home, nx, ny)[1] > NEAR + 0.2: break
            else: self.today = None; home.events.append('probe start: no free spot, skipped'); return False
            home.x, home.y, home.h = nx, ny, float(rg.uniform(-math.pi, math.pi)); T['start'] = [round(nx, 2), round(ny, 2), round(home.h, 2)]; T['room'] = r
            home.events.append('probe: it wakes somewhere else today and is put down there'); self.today = T; return True
        elif k == 'container':
            c = 'box'
            if c not in home.pos: return False
            ox, oy, orr = home.pos[c]; sx, sy, sh = home.x, home.y, home.h; x0, y0 = home.w.rooms[orr]['rect'][:2]; best = None; tb = next((t for t in home.things_now() if t[0] == c), None)
            for _ in range(300):
                nx, ny = x0 + float(rg.uniform(0.5, 3.5)), y0 + float(rg.uniform(0.5, 3.5))
                if not home.free(nx, ny) or home.w.room_of(nx, ny) != orr or math.hypot(nx - sx, ny - sy) < 2.0: continue
                a = abs((math.atan2(ny - sy, nx - sx) - sh + math.pi) % (2 * math.pi) - math.pi)   # the angle from its gaze at wake-up: behind it is best
                vis = bool(tb is not None and home.visible((c, orr, nx, ny) + tuple(tb[4:])))        # (B2) the REAL cone: would the eye see the box there from the wake-up pose?
                if best is None or (not vis, a) > (not best[3], best[0]): best = (a, nx, ny, vis)
            if best is None: return False
            _, nx, ny, vis = best; self.undo = [(c, (ox, oy, orr))]; home.pos[c] = (nx, ny, orr); T['inSight'] = bool(vis)
            for n_, cc in list(getattr(home.t9, 'inside', {}).items()):           # what is in the box goes with it
                if cc == c: self.undo.append((n_, tuple(home.pos[n_]))); home.pos[n_] = (nx, ny, orr)
            home.t9._sync_hidden(); T.update(thing=c, old=[round(ox, 2), round(oy, 2)], new=[round(nx, 2), round(ny, 2)])
            home.events.append(f'probe: the {c} stands somewhere else this morning, out of its sight')
        elif k == 'moved':
            from school.things9 import HOLD
            t9 = home.t9; r0 = home.w.room_of(home.x, home.y)
            cands = [t for t in home.things_now() if t[0] in HOLD and t[0] not in t9.inside and t[1] == r0 and t[0] != getattr(home, 'held', None) and math.hypot(t[2] - home.x, t[3] - home.y) < 4.0]
            if not cands: home.events.append('probe moved: nothing of its in this room, skipped'); return False
            t = cands[int(rg.integers(len(cands)))]; name = t[0]; ox, oy = t[2], t[3]; r = t[1]; spot = None
            if not home.visible(t):                                                # the person sets it down facing the thing, 1.5-3.8 m from it, so that it watches
                for _ in range(200):
                    a = float(rg.uniform(-math.pi, math.pi)); d = float(rg.uniform(1.5, 3.8)); px, py = ox + d * math.cos(a), oy + d * math.sin(a)   # a low thing shows in the picture only from ~3 m when it stands
                    if home.free(px, py) and home.w.room_of(px, py) == r:
                        hx, hy, hh = home.x, home.y, home.h; home.x, home.y, home.h = px, py, math.atan2(oy - py, ox - px)
                        if home.visible(t): home.events.append(f'the person sets it down facing the {name}'); break
                        home.x, home.y, home.h = hx, hy, hh
                else: home.events.append('probe moved: no spot to watch from, skipped'); return False
            for _ in range(300):
                a = float(rg.uniform(-math.pi, math.pi)); d = float(rg.uniform(1.5, 3.0)); nx, ny = ox + d * math.cos(a), oy + d * math.sin(a)
                if home.toy_free(nx, ny) and home.w.room_of(nx, ny) == r and math.hypot(nx - home.x, ny - home.y) > NEAR and home.visible((name, r, nx, ny) + tuple(t[4:])): spot = (nx, ny); break
            if spot is None: home.events.append('probe moved: no place in sight, skipped'); return False
            t9._land(name, spot[0], spot[1], 'person', kind='put', dz=0.6); nx, ny = home.pos[name][:2]
            home.events.append(f'probe: the person moves the {name} to another place while it watches'); home.speak(name, p=1.0, thing=name)
            self.pending = {'thing': name, 'old': [round(ox, 2), round(oy, 2)], 'new': [round(nx, 2), round(ny, 2)], 'day': home.day, 'measure': home.day + 1}
            T.update(thing=name, old=self.pending['old'], new=self.pending['new'])
        elif k == 'empty':                                                           # (B2) the box is emptied before it wakes: what was inside lies in another room, out of sight; the box stays shut where it stood
            t9 = home.t9; c = 'box'; inside = [n_ for n_, cc in t9.inside.items() if cc == c]
            if c not in home.pos or not inside: home.events.append('probe empty: the box holds nothing to take out, skipped'); return False
            if t9.open.get(c): home.events.append('probe empty: the box stands open, skipped'); return False   # (life 10 R5) an open box shows its emptiness from afar: no probe of the memory
            n = inside[0]; bx, by_, br = home.pos[c]; spot = None
            for _ in range(300):
                r = int(rg.integers(len(home.w.rooms)))
                if r == br: continue
                x0, y0 = home.w.rooms[r]['rect'][:2]; nx, ny = x0 + float(rg.uniform(0.6, 3.4)), y0 + float(rg.uniform(0.6, 3.4))
                if home.toy_free(nx, ny) and home.w.room_of(nx, ny) == r and math.hypot(nx - home.x, ny - home.y) > NEAR + 0.5: spot = (nx, ny); break
            if spot is None: home.events.append('probe empty: no place for it, skipped'); return False
            t9._land(n, spot[0], spot[1], 'person', kind='put', dz=0.6); t9._sync_hidden(); nx, ny = home.pos[n][:2]
            T.update(thing=c, taken=n, boxAt=[round(bx, 2), round(by_, 2)], newPlace=[round(nx, 2), round(ny, 2)])
            home.events.append(f'probe: the {c} is empty this morning (the {n} lies somewhere else, out of sight)')
        elif k == 'imitate':                                                         # (life 10 G) the caregiver brings the blocks together in its sight and stacks them (or touches them for as long, or nobody shows), steps back, says 'up' / nothing / another word
            from school.things9 import BLOCKS
            t9 = home.t9; r9 = getattr(home, 'r9', None)
            if r9 is None or not home.circ.get('family_here'): home.events.append('probe imitate: nobody to show it, skipped'); return False
            if any(b not in home.pos or b in home.hidden or b in t9.inside for b in BLOCKS): home.events.append('probe imitate: a block is away or inside something, skipped'); return False
            week = (home.day - getattr(home, '_day0', home.day)) // 7; demo, var = IMITATE[(week - 1) % len(IMITATE)]; cue = str(rg.choice(['up', 'silence', 'other']))
            r = home.w.room_of(home.x, home.y); tb = next((t for t in home.things_now() if t[0] == BLOCKS[0]), None); spot = None
            if tb is None: return False
            for _ in range(300):
                a = float(rg.uniform(-math.pi, math.pi)); d = float(rg.uniform(1.5, 3.0)); nx, ny = home.x + d * math.cos(a), home.y + d * math.sin(a)
                if not (home.toy_free(nx, ny) and home.w.room_of(nx, ny) == r and home.free(nx + 0.45, ny)): continue
                home.h = math.atan2(ny - home.y, nx - home.x)
                if home.visible((BLOCKS[0], r, nx, ny) + tuple(tb[4:])): spot = (nx, ny); break
            if spot is None: home.events.append('probe imitate: no place in its sight, skipped'); return False
            if home.light(r) < 0.3: home.lights[r] = True; home.light_by = 'person'; home.events.append('probe: the person puts the light on first')   # (S3) a showing in the dark (life 10 day 13: brightness 0.03) shows nothing
            T['lit'] = round(float(home.light(r)), 2)
            for i, b in enumerate(BLOCKS): t9._land(b, spot[0] + 0.22 * math.cos(2.1 * i), spot[1] + 0.22 * math.sin(2.1 * i), 'person', kind='put', dz=0.6)
            t9._sync_hidden(); px, py = spot[0] + 0.45, spot[1]
            r9.cur = self._demo(home, r9, T, spot, demo, var, cue, rg); r9.kind = 'imitate'; r9.look = None; r9.px, r9.py = px, py; r9.ph = math.atan2(spot[1] - py, spot[0] - px); home.person = (px, py)
            r9.st['runs']['imitate'] = r9.st['runs'].get('imitate', 0) + 1
            T.update(demo=demo, var=var, cue=cue, spot=[round(spot[0], 2), round(spot[1], 2)], pose=[round(home.x, 2), round(home.y, 2), round(home.h, 2)], done=False, cueAt=None)
            home.events.append(f'probe: the person brings the blocks together in front of it ({demo}, {var}, cue {cue})')
            self.today = T; return 160
        elif k == 'interrupt':
            T.update(done=False, trail=[])
        self.today = T; return False

    def _demo(self, home, r9, T, spot, demo, var, cue, rg):
        """(G) the caregiver's showing, run moment by moment by the routines' tick: the other two blocks onto the first (or each one touched, the same
        walk and the same words), the variant (the base carried to its other side and set down there; it is set down elsewhere, facing the blocks),
        a step back, the cue (the word 'up', nothing, or another word) and a standing wait of WINDOW moments"""
        from school.things9 import BLOCKS
        base, others = BLOCKS[0], BLOCKS[1:]; T['nm0'] = home.nm; words = ['up.', 'one more. up.']
        if demo in ('stack', 'touch'):
            for i, b in enumerate(others):
                if not (yield from r9._at(b)): break
                if demo == 'stack':
                    if r9._take(b) is None: break
                else: r9._act(1.0, False)
                yield
                if not (yield from r9._at(base)): break
                if demo == 'stack': r9._act(0.0, False)
                else: r9._act(1.0, False)
                r9._say(words[i % 2], 'thing'); yield
            r9._pleased('up, up! there.')
        T['demoMoments'] = home.nm - T['nm0']; home.events.append('probe: demo done'); yield from r9._wait(2)
        if var == 'baseMoved' and demo == 'stack':
            sx, sy = 2 * home.x - spot[0], 2 * home.y - spot[1]; r = home.w.room_of(home.x, home.y); T['baseAt'] = None
            if home.toy_free(sx, sy) and home.w.room_of(sx, sy) == r and home.free(sx + 0.45, sy) and (yield from r9._at(base)):
                r9._act(1.0, False); yield                                                  # down they go
                if r9._take(base) is not None:
                    yield from r9._go(sx + 0.45, sy); r9.px, r9.py = sx + 0.45, sy; r9.ph = math.atan2(sy - r9.py, sx - r9.px); r9._act(0.0, False); r9._say('up.', 'thing'); yield
                    T['baseAt'] = [round(home.pos[base][0], 2), round(home.pos[base][1], 2)]; home.events.append('probe: the base block is set down on its other side')
        elif var == 'poseChanged':
            r = home.w.room_of(home.x, home.y); tb = next((t for t in home.things_now() if t[0] == base), None)
            for _ in range(200):
                a = float(rg.uniform(-math.pi, math.pi)); d = float(rg.uniform(1.5, 3.0)); nx, ny = spot[0] + d * math.cos(a), spot[1] + d * math.sin(a)
                if home.free(nx, ny) and home.w.room_of(nx, ny) == r and math.hypot(nx - home.x, ny - home.y) > 1.0:
                    hx, hy, hh = home.x, home.y, home.h; home.x, home.y, home.h = nx, ny, math.atan2(spot[1] - ny, spot[0] - nx)
                    if tb is not None and home.visible(tb): T['pose2'] = [round(nx, 2), round(ny, 2), round(home.h, 2)]; home.events.append('probe: the person sets it down elsewhere, facing the blocks'); break
                    home.x, home.y, home.h = hx, hy, hh
            yield
        r = home.w.room_of(r9.px, r9.py)
        for _ in range(100):
            a = float(rg.uniform(-math.pi, math.pi)); nx, ny = spot[0] + 1.6 * math.cos(a), spot[1] + 1.6 * math.sin(a)
            if home.free(nx, ny) and home.w.room_of(nx, ny) == r and math.hypot(nx - home.x, ny - home.y) > 0.8: yield from r9._go(nx, ny); r9.px, r9.py = nx, ny; break
        r9.ph = math.atan2(home.y - r9.py, home.x - r9.px); r9.look = 'baby'; yield from r9._wait(3)
        T['cueAt'] = home.nm; home.events.append(f'probe: cue {cue}')
        if cue == 'up': r9._say('up.', 'thing', prio=3)
        elif cue == 'other': r9._say(str(rg.choice(['duck.', 'ball.', 'book.'])), 'thing', prio=3)
        yield from r9._wait(WINDOW); T['done'] = True

    # ---------------------------------------------------------------- the interruption (from put_down, each self-driven moment k)
    def interrupt(self, home, k):
        """mid-walk toward a thing: the person lifts it, carries it 2.5-3.5 m away in the same room, puts it down. A generator of
        (move, voices, pressed) moments for put_down, or None when it is not the moment."""
        T = self.today
        if not T or T.get('kind') != 'interrupt' or T.get('done') or home.driver != 'self' or home.alone_now: return None
        T['trail'].append((home.x, home.y))
        if len(T['trail']) < 7: return None
        x6, y6 = T['trail'][-7]; target = None
        for t in home.things_now():
            d0, d1 = math.hypot(t[2] - x6, t[3] - y6), math.hypot(t[2] - home.x, t[3] - home.y)
            if d1 < 3.0 and d1 > NEAR and d0 - d1 > 0.6 and (target is None or d1 < target[1]): target = (t[0], d1, t[2], t[3])
        if target is None: return None
        T['done'] = True; T['target'] = target[0]; T['at'] = [round(home.x, 2), round(home.y, 2)]; T['dist'] = round(target[1], 2); r = home.w.room_of(home.x, home.y); rg = self.rng(home.day)
        spot = None
        for _ in range(300):
            a = float(rg.uniform(-math.pi, math.pi)); d = float(rg.uniform(2.5, 3.5)); nx, ny = home.x + d * math.cos(a), home.y + d * math.sin(a)
            if home.free(nx, ny) and home.w.room_of(nx, ny) == r and math.hypot(nx - target[2], ny - target[3]) > 2.0: spot = (nx, ny); break
        if spot is None: T['skipped'] = 'no spot'; return None
        return self._carry_away(home, spot, target)

    def _carry_away(self, home, spot, target):
        home.driver = 'carrier'; home.events.append(f'probe: the person picks it up on its way to the {target[0]}'); home.speak('up', p=0.8)
        yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False
        for mv in home.walk(spot[0], spot[1], stop=0.3, listen=False, light=False): yield mv
        home.driver = 'self'; home.person = (home.x, home.y); home.events.append('probe: put down again, away from it'); home.speak('down', p=0.8)
        self.today['drop'] = [round(home.x, 2), round(home.y, 2), round(home.h, 2)]
        yield (0.0, 0.0, 0.0, 0.0), [], False

    # ---------------------------------------------------------------- the night: measure today from the frames and the ledger
    def measure(self, home, frames, L, L_prev=None):
        """the record of today's probe (and of a 'moved' probe staged yesterday), with its controls; None when nothing was staged"""
        out = []; rg = self.rng(home.day * 31 + 1)
        pend = self.pending
        if pend and pend.get('measure') == home.day:
            self.pending = None; name = pend['thing']; new, old = pend['new'], pend['old']; first = None; vis = 0
            for i, f in enumerate(frames):
                if f.get('driver') != 'self': continue
                dn, do = math.hypot(f['x'] - new[0], f['y'] - new[1]), math.hypot(f['x'] - old[0], f['y'] - old[1])
                if first is None and (dn < NEAR or do < NEAR): first = ('new' if dn < do else 'old', i)
                if dn < NEAR: vis += 1
            st = L.get('start') or (frames[0]['x'], frames[0]['y'], frames[0]['h']) if frames else (0, 0, 0)
            rn = None
            if frames:
                x, y, h = st[0], st[1], st[2]; th = [('new', new[0], new[1]), ('old', old[0], old[1])]; rn = None
                for i in range(200):
                    h += math.radians(float(rg.uniform(-40, 40))); fw = float(rg.uniform(0.0, 0.3)); nx, ny = x + fw * math.cos(h), y + fw * math.sin(h)
                    if home.free(nx, ny): x, y = nx, ny
                    for k_, tx, ty in th:
                        if math.hypot(tx - x, ty - y) < NEAR: rn = k_; break
                    if rn: break
            still = home.pos.get(name, (None,))[:2]; moved_back = still is not None and math.hypot(still[0] - new[0], still[1] - new[1]) > 0.5
            out.append({'kind': 'moved', 'day': home.day, 'staged': pend['day'], 'thing': name, 'first': first[0] if first else None, 'firstAt': first[1] if first else None,
                        'momentsAtNew': vis, 'random': rn, 'tidiedAway': moved_back, 'ledgerVisits': (L['things'].get(name) or {}).get('visits', 0),
                        'seenOldBefore': ((L_prev or {}).get('things') or {}).get(name, {}).get('seen') if L_prev else None})   # (life 10 R5) had the old place been seen the day before
        for pend in [p for p in self.pending2 if p.get('measure', 0) <= home.day]:                 # (G) the day after a showing: delayed imitation
            self.pending2.remove(pend); from school.things9 import BLOCKS
            ch = [c for f in frames if f.get('driver') == 'self' for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'self' and c.get('thing') in BLOCKS]
            out.append({'kind': 'imitateNext', 'day': home.day, 'staged': pend['staged'], 'demo': pend['demo'], 'var': pend['var'], 'lifts': sum(1 for c in ch if c.get('kind') == 'lift'),
                        'stacks': sum(1 for c in ch if c.get('kind') == 'stack' or (c.get('kind') == 'on' and c.get('on') in BLOCKS)), 'visitedBlocks': any(t.get('visits') for n_, t in L['things'].items() if n_ in BLOCKS),
                        'liftsToday': pend.get('liftsToday'), 'stacksToday': pend.get('stacksToday')})
        T = self.today
        if T:
            k = T['kind']
            if k == 'start':
                x, y, h = T['start']; m = L.get('morningAll') or []; first = m[0] if m else None
                nr = nearest(home, x, y); rn = random_first(home, x, y, h, WINDOW, rg)
                prev = {n_ for n_, t in (L_prev or {}).get('things', {}).items() if t.get('visits')} if L_prev else set()
                prev_lift = {n_ for n_, t in (L_prev or {}).get('things', {}).items() if t.get('lifts') or t.get('opens')} if L_prev else set()
                out.append({'kind': 'start', 'day': home.day, 'start': T['start'], 'room': T['room'], 'first': first[0] if first else None, 'firstAt': first[1] if first else None,
                            'near': nr[0] if nr else None, 'nearDist': round(nr[1], 2) if nr else None, 'random': rn[0], 'randomAt': rn[1],
                            'firstIsNear': bool(first and nr and first[0] == nr[0]), 'firstIsRandom': bool(first and first[0] == rn[0]),
                            'firstVisitedYesterday': bool(first and first[0] in prev), 'firstHandledYesterday': bool(first and first[0] in prev_lift), 'yesterday': sorted(prev)})
            elif k == 'container':
                t = L['things'].get(T['thing']) or {}; st = L.get('start') or (0, 0, 0)
                rn = random_first(home, st[0], st[1], st[2], 200, rg, targets={T['thing']})
                out.append({'kind': 'container', 'day': home.day, 'thing': T['thing'], 'old': T['old'], 'new': T['new'], 'visits': t.get('visits', 0), 'visitsMemory': t.get('visitsMemory', 0),
                            'visitsSight': t.get('visitsSight', 0), 'opens': t.get('opens', 0), 'inMorning': any(n_ == T['thing'] for n_, _ in (L.get('morningAll') or [])), 'randomReached': rn[0] is not None, 'randomAt': rn[1]})
            elif k == 'empty':                                                           # (B2) does it open the box, find it empty, and what does it do next: search (the taken thing's new place), another thing, or the box again
                c, n = T['thing'], T['taken']; opens = [i for i, f in enumerate(frames) if any(ch.get('kind') == 'open' and ch.get('thing') == c and ch.get('by') == 'self' for ch in ((f.get('life9') or {}).get('change') or []))]
                oi = opens[0] if opens else None; tb = L['things'].get(c) or {}; tn = L['things'].get(n) or {}; rec = {'kind': 'empty', 'day': home.day, 'thing': c, 'taken': n, 'newPlace': T['newPlace'], 'visitedBox': bool(tb.get('visits')), 'openedBox': oi is not None, 'openedAt': oi, 'opens': len(opens)}
                if oi is not None:
                    after = [(i, n_) for n_, t in L['things'].items() for i in t.get('visitMoments', []) if i > oi]; after.sort()
                    nxt = next(((i, n_) for i, n_ in after if n_ != c), None)
                    found = next((i for i, f in enumerate(frames) if i > oi and f.get('driver') == 'self' and math.hypot(f['x'] - T['newPlace'][0], f['y'] - T['newPlace'][1]) < NEAR), None)
                    rec.update(nextVisit=nxt[1] if nxt else None, nextVisitAt=(nxt[0] - oi) if nxt else None, foundTaken=found is not None, foundAt=(found - oi) if found is not None else None,
                               backToBox=any(i > oi + AWAY for i in tb.get('visitMoments', [])), secondLook=len(opens) > 1, selfMomentsAfter=sum(1 for f in frames[oi + 1:] if f.get('driver') == 'self'))
                    fo = frames[oi]; rn = random_first(home, fo['x'], fo['y'], fo['h'], 200, rg, targets={n}); rec.update(randomFound=rn[0] is not None, randomAt=rn[1])
                out.append(rec)
            elif k == 'nobody':
                m = L.get('morningAll') or []
                out.append({'kind': 'nobody', 'day': home.day, 'first': m[0][0] if m else None, 'selfMoments': L.get('selfMoments'), 'metresSelf': L.get('metresSelf'), 'bumpsPerMetre': L.get('bumpsPerMetre'),
                            'said': L.get('said'), 'visits': sum(t.get('visits', 0) for t in L['things'].values()), 'lifts': sum(t.get('lifts', 0) for t in L['things'].values())})
            elif k == 'imitate':                                                         # (G) after the showing: which block it lifted and when, a release onto another block, touches without a lift; after the cue word rather than before it
                from school.things9 import BLOCKS
                ev = lambda s: next((i for i, f in enumerate(frames) if any(s in str(e) for e in (f.get('events') or []))), None)
                de, ci = ev('probe: demo done'), ev('probe: cue')
                heard = next((i for i, f in enumerate(frames) if i >= ci and 'up' in (f.get('heard') or [])), None) if (ci is not None and T['cue'] == 'up') else None
                ch = [(i, c) for i, f in enumerate(frames) if f.get('driver') == 'self' for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'self' and c.get('thing') in BLOCKS]
                lifts = [(i, c['thing']) for i, c in ch if c.get('kind') == 'lift']; stacks = [(i, c) for i, c in ch if c.get('kind') == 'stack' or (c.get('kind') == 'on' and c.get('on') in BLOCKS)]
                rec = {'kind': 'imitate', 'day': home.day, 'demo': T['demo'], 'var': T['var'], 'cue': T['cue'], 'litAtDemo': T.get('lit'), 'staged': bool(T.get('done')), 'demoMoments': T.get('demoMoments'), 'spot': T['spot'], 'baseAt': T.get('baseAt'), 'pose2': T.get('pose2'),
                       'demoEndAt': de, 'cueAt': ci, 'cueHeardAt': heard, 'blockLiftsDay': len(lifts), 'blockStacksDay': len(stacks),
                       'liftsByPerson': sum(1 for f in frames for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'person' and c.get('kind') == 'lift' and c.get('thing') in BLOCKS)}
                n0 = T.get('nm0'); dm = T.get('demoMoments') or 0                                  # (life 10 R5) the demonstration itself: the person's block lifts during it, and how much of it was in sight
                if n0 is not None and dm:
                    dfr = frames[n0:n0 + dm]
                    rec['demoLifts'] = sum(1 for f in dfr for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'person' and c.get('kind') == 'lift' and c.get('thing') in BLOCKS)
                    rec['visibleAtDemo'] = round(sum(1 for f in dfr if any(b in str(f.get('sees')) for b in BLOCKS)) / len(dfr), 2) if dfr else None
                if de is not None:
                    W3 = 3 * WINDOW; fl = next(((i, t) for i, t in lifts if i > de), None); fs = next(((i, c) for i, c in stacks if i > de), None)
                    fd = frames[de]; nr = nearest(home, fd['x'], fd['y']); rn = random_first(home, fd['x'], fd['y'], fd['h'], W3, rg, targets=set(BLOCKS))
                    rec.update(firstLift=fl[1] if fl else None, firstLiftAt=(fl[0] - de) if fl else None, lifts=sum(1 for i, _ in lifts if de < i <= de + W3), stacks=sum(1 for i, _ in stacks if de < i <= de + W3),
                               firstStackAt=(fs[0] - de) if fs else None, stackOn=fs[1].get('on') if fs else None, onBase=bool(fs and fs[1].get('on') == BLOCKS[0]),
                               contactsNoLift=sum(1 for f in frames[de + 1:de + 1 + W3] if f.get('driver') == 'self' and (f.get('hand') or {}).get('contact') and not (f.get('hand') or {}).get('held')),
                               selfMomentsAfter=sum(1 for f in frames[de + 1:] if f.get('driver') == 'self'), nearIsBlock=bool(nr and nr[0] in BLOCKS), randomReached=rn[0] is not None, randomAt=rn[1])
                if ci is not None:
                    c0 = heard if heard is not None else ci
                    rec.update(liftsAfterCue=sum(1 for i, _ in lifts if c0 < i <= c0 + WINDOW), liftsBeforeCue=sum(1 for i, _ in lifts if c0 - WINDOW < i <= c0), firstLiftAfterCue=next((i - c0 for i, _ in lifts if c0 < i <= c0 + WINDOW), None))
                out.append(rec); self.pending2.append({'kind': 'imitateNext', 'staged': home.day, 'measure': home.day + 1, 'demo': T['demo'], 'var': T['var'], 'liftsToday': rec.get('lifts'), 'stacksToday': rec.get('stacks')})
            elif k == 'interrupt':
                rec = {'kind': 'interrupt', 'day': home.day, 'staged': bool(T.get('done')), 'target': T.get('target'), 'skipped': T.get('skipped')}
                if T.get('done') and T.get('drop'):
                    di = next((i for i, f in enumerate(frames) if any('probe: put down again' in str(e) for e in (f.get('events') or []))), None)
                    tgt = T['target']; tp = home.pos.get(tgt, (None, None))[:2]; reached = None; n_self = 0
                    if di is not None and tp[0] is not None:
                        for i in range(di, len(frames)):
                            f = frames[i]
                            if f.get('driver') != 'self': 
                                if n_self > 0: break
                                continue
                            n_self += 1
                            p = (f.get('things') or {}).get(tgt); tx, ty = (p[0], p[1]) if p else tp
                            if math.hypot(f['x'] - tx, f['y'] - ty) < NEAR: reached = n_self; break
                            if n_self >= WINDOW: break
                    dx, dy, dh = T['drop']; nr = nearest(home, dx, dy); rn = random_first(home, dx, dy, dh, WINDOW, rg, targets={tgt})
                    rec.update(drop=T['drop'], at=T.get('at'), distThen=T.get('dist'), resumed=reached is not None, resumedAt=reached, selfMomentsAfter=n_self, near=nr[0] if nr else None,
                               nearIsTarget=bool(nr and nr[0] == tgt), randomReached=rn[0] is not None, randomAt=rn[1])
                out.append(rec)
        self.today = None
        return out or None

    def state(self): return {'pending': self.pending, 'undo': [[n, list(p)] for n, p in self.undo], 'pending2': list(self.pending2)}
    def restore(self, s):
        if not s: return
        self.pending = s.get('pending'); self.undo = [(n, tuple(p)) for n, p in (s.get('undo') or [])]; self.pending2 = list(s.get('pending2') or [])


def summary(records):
    """the curve: per probe kind, n and the shares (the self against its physics controls)"""
    S = {}
    for k in ('start', 'container', 'nobody', 'moved', 'interrupt', 'empty', 'imitate', 'imitateNext'):
        R = [r for r in records if r.get('kind') == k]; n = len(R)
        if not n: continue
        sh = lambda key: round(sum(1 for r in R if r.get(key)) / n, 2)
        if k == 'start': S[k] = {'n': n, 'wentSomewhere': round(sum(1 for r in R if r.get('first')) / n, 2), 'firstIsNear': sh('firstIsNear'), 'firstIsRandom': sh('firstIsRandom'), 'firstVisitedYesterday': sh('firstVisitedYesterday'), 'firstHandledYesterday': sh('firstHandledYesterday')}
        elif k == 'container': S[k] = {'n': n, 'wentToIt': round(sum(1 for r in R if r.get('visits')) / n, 2), 'fromMemory': round(sum(1 for r in R if r.get('visitsMemory')) / n, 2), 'inMorning': sh('inMorning'), 'opened': round(sum(1 for r in R if r.get('opens')) / n, 2), 'randomReached': sh('randomReached')}
        elif k == 'nobody': S[k] = {'n': n, 'metresSelf': round(sum(r.get('metresSelf') or 0 for r in R) / n, 1), 'visits': round(sum(r.get('visits') or 0 for r in R) / n, 1), 'lifts': round(sum(r.get('lifts') or 0 for r in R) / n, 1), 'said': round(sum(r.get('said') or 0 for r in R) / n, 1)}
        elif k == 'moved': S[k] = {'n': n, 'newFirst': round(sum(1 for r in R if r.get('first') == 'new') / n, 2), 'oldFirst': round(sum(1 for r in R if r.get('first') == 'old') / n, 2), 'neither': round(sum(1 for r in R if not r.get('first')) / n, 2), 'randomNew': round(sum(1 for r in R if r.get('random') == 'new') / n, 2), 'tidiedAway': sh('tidiedAway')}
        elif k == 'empty':
            O = [r for r in R if r.get('openedBox')]; m = len(O)
            S[k] = {'n': n, 'visitedBox': sh('visitedBox'), 'openedBox': sh('openedBox'), 'foundTaken': round(sum(1 for r in O if r.get('foundTaken')) / m, 2) if m else None, 'backToBox': round(sum(1 for r in O if r.get('backToBox')) / m, 2) if m else None,
                    'secondLook': round(sum(1 for r in O if r.get('secondLook')) / m, 2) if m else None, 'randomFound': round(sum(1 for r in O if r.get('randomFound')) / m, 2) if m else None}
        elif k == 'imitate':                                                            # (G) the self against its physics controls, by what was shown and by the cue
            D = [r for r in R if r.get('staged')]; m = len(D); grp = {}; cue = {}
            for r in D:
                g = grp.setdefault(f"{r['demo']}/{r['var']}", {'n': 0, 'lifted': 0, 'stacked': 0}); g['n'] += 1; g['lifted'] += int(bool(r.get('lifts'))); g['stacked'] += int(bool(r.get('stacks')))
                if r.get('liftsAfterCue') is not None: c = cue.setdefault(r['cue'], {'n': 0, 'after': 0, 'before': 0}); c['n'] += 1; c['after'] += r['liftsAfterCue']; c['before'] += r['liftsBeforeCue']
            S[k] = {'n': n, 'staged': m, 'lifted': round(sum(1 for r in D if r.get('lifts')) / m, 2) if m else None, 'stacked': round(sum(1 for r in D if r.get('stacks')) / m, 2) if m else None,
                    'randomReached': round(sum(1 for r in D if r.get('randomReached')) / m, 2) if m else None, 'nearIsBlock': round(sum(1 for r in D if r.get('nearIsBlock')) / m, 2) if m else None,
                    'byDemo': {g: {'n': v['n'], 'lifted': round(v['lifted'] / v['n'], 2), 'stacked': round(v['stacked'] / v['n'], 2)} for g, v in grp.items()},
                    'cue': {c: {'n': v['n'], 'liftsAfter': round(v['after'] / v['n'], 2), 'liftsBefore': round(v['before'] / v['n'], 2)} for c, v in cue.items()}}
        elif k == 'imitateNext': S[k] = {'n': n, 'lifted': sh('lifts'), 'stacked': sh('stacks'), 'visitedBlocks': sh('visitedBlocks')}
        elif k == 'interrupt':
            D = [r for r in R if r.get('staged') and r.get('drop')]; m = len(D)
            S[k] = {'n': n, 'staged': m, 'resumed': round(sum(1 for r in D if r.get('resumed')) / m, 2) if m else None, 'nearIsTarget': round(sum(1 for r in D if r.get('nearIsTarget')) / m, 2) if m else None, 'randomReached': round(sum(1 for r in D if r.get('randomReached')) / m, 2) if m else None}
    return S
