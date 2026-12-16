"""(life 9 step 4; audit repairs 14 Dec) drives that conflict, and the ledger of needs and wants.
Four drives, each a felt body signal with its own range: hunger (H), tiredness (Y), closeness (S: worse the longer no family member is
in sight or hearing), novelty (B: worse the longer nothing changes). The 8B ledger opens and closes hunger, dark, the door and the ball;
this one adds tired, lonely and bored with how each ended: self (it found the relief: sat down, went to the person, made something
change), helped (a person brought it: carried, came, spoke, changed things) or expired. A need closes once: an expired one leaves the
open map. WANTS: every stretch of free driving where no drive is above its threshold is time available for choice (own time); within it
the ACTIVE moments are those where it moved, reached or changed something. A RETURN to a thing is credited only after a departure (the
thing out of view for 4 moments and more than 1.5 m away, or a new day) and a directed action on it (it came at least 0.5 m nearer, or
changed it); a still agent earns no returns. The drive that rose during a stretch is the one that climbed most since its start (> 0.05),
else 'none'. CONFLICTS: the day places at least two on purpose (the music box playing in the room without the parent; the bottle in
reach while the parent calls from another room; something new rolling past while it is tired) and records which relief won: a toy wins
only by an approach or a push, not by being seen; the bottle only by a self-feed after the placement. Each conflict keeps its raw
episode: things in the room, start distances, driver, needs on, what it attended, the changes and their actors, its moves."""
import math

TH = {'hunger': 0.3, 'tired': 0.5, 'lonely': 0.5, 'bored': 0.5}        # a drive is 'on' above this
OFF = {'hunger': 0.2, 'tired': 0.4, 'lonely': 0.4, 'bored': 0.4}       # and off again below this
RELIEF = {'tired': 'sit', 'lonely': 'person', 'bored': 'change', 'hunger': 'bottle'}
CONFLICT_P, CONFLICTS_A_DAY, WATCH = 0.02, 2, 40
AWAY_M, AWAY_D, APPROACH = 4, 1.5, 0.5                                   # a departure: out of view this long and this far; a directed action: this much nearer

class Needs9:
    def __init__(self, home):
        self.h = home; self.seen_days = {}; self.new_day()
    def new_day(self):
        self.open = {}; self.cur = None; self.wants = []; self.conflicts = []; self.active = None; self.ignored = {}; self.free_m = 0; self.own_m = 0; self.act_m = 0
        self.today = {}; self.attend = (None, 0); self.away = {}; self.unseen = {}; self.prev_xy = None
        self.visit = None; self.today_att = set()                                # the visit to the thing in view; the things attended (>= 3 moments) today
        for t in list(self.seen_days): self.away[t] = True                   # a new day: every thing starts far away
    def state(self): return {'seen_days': {t: sorted(d) for t, d in self.seen_days.items()}}
    def restore(self, s): self.seen_days = {t: set(d) for t, d in (s or {}).get('seen_days', {}).items()}

    # ------------------------------------------------------------ the drives
    def drives(self):
        b = self.h.body
        if b is None: return {}
        return {'hunger': float(getattr(b, 'H', 0.0)), 'tired': float(getattr(b, 'Y', 0.0)), 'lonely': float(getattr(b, 'S', 0.0)), 'bored': float(getattr(b, 'B', 0.0))}
    def on(self): return {k: round(v, 3) for k, v in self.drives().items() if v > TH[k]}
    def _dist(self, t):
        h = self.h
        if t in h.pos: x, y = h.pos[t][:2]
        else:
            tt = next((q for q in h.w.THINGS if q[0] == t), None)
            if tt is None: return None
            x, y = tt[2], tt[3]
        return math.hypot(x - h.x, y - h.y)

    # ------------------------------------------------------------ every moment (from the home's _needs_tick)
    def tick(self, closed):
        h = self.h; free = h.driver == 'self'; dr = self.drives(); near = bool(h.person_near()); sit = free and float(getattr(h, 'posture', 1.0)) < 0.5
        changes = list(getattr(getattr(h, 't9', None), 'now', []) or []); own_change = any(c.get('by') == 'self' for c in changes); any_change = bool(changes)
        p = h.person_xy(); dist = math.hypot(p[0] - h.x, p[1] - h.y) if p is not None else None
        spoken = getattr(h, 'chunk_now', None) is not None                   # a person's voice is sounding this moment (the speech scheduler's chunk)
        moved = self.prev_xy is not None and math.hypot(h.x - self.prev_xy[0], h.y - self.prev_xy[1]) > 0.05; self.prev_xy0 = self.prev_xy; self.prev_xy = (h.x, h.y)   # (life 10 E / audit day 36) prev_xy0: where it was a moment ago, for the conflict's walk
        reach = free and float(getattr(h, 'hand_cmd', (1.0, 0.0, False))[1]) > 0.5
        for kind in list(self.open):                                          # a need closed elsewhere (expired by the home) leaves the open map
            if self.open[kind].get('end') is not None: del self.open[kind]
        # the three new needs: open above the threshold while free; close below the off level with how; each closes once
        for kind in ('tired', 'lonely', 'bored'):
            o = self.open.get(kind); v = dr.get(kind, 0.0)
            if o is None and free and v > TH[kind]:
                h.need_n += 1; o = {'id': h.need_n, 'kind': kind, 'start': h.nm, 'end': None, 'how': None, 'calls': 0, 'refused': 0, 'sat': 0, 'freeM': 0, 'd0': dist, 'ownCh': 0, 'helpCh': 0, 'near0': near, 'spoken': 0}
                h.needs.append(o); self.open[kind] = o; h.events.append(f'need: {kind}')
            if o is None or o.get('end') is not None: continue
            o['freeM'] += int(free); o['sat'] += int(sit); o['ownCh'] += int(own_change); o['helpCh'] += int(any_change and not own_change); o['spoken'] += int(spoken)
            if v < OFF[kind] or (not free and kind == 'lonely' and near):
                if kind == 'tired': how = 'self' if o['sat'] >= 5 or (free and o['freeM'] >= (h.nm - o['start']) * 0.5) else 'helped' if o['freeM'] < (h.nm - o['start']) * 0.5 else 'expired'
                elif kind == 'lonely': how = ('self' if (o['d0'] is not None and dist is not None and o['d0'] - dist >= 1.0 and free) else 'helped') if near else ('helped' if o['spoken'] > 0 else 'expired')
                else: how = 'self' if o['ownCh'] > 0 or (free and o['freeM'] >= (h.nm - o['start']) * 0.5) else 'helped' if (o['helpCh'] > 0 or not free) else 'expired'
                o['end'] = h.nm; o['how'] = how; o['age'] = o['end'] - o['start']; closed.append({k: o[k] for k in ('id', 'kind', 'how', 'calls', 'refused', 'age')}); h.events.append(f'need {kind}: {how}')
                del self.open[kind]
        # wants: own time is free time with no drive on; a departure from a thing is remembered for the returns
        on = {k for k, v in dr.items() if v > TH[k]}; seen = h.sees(); room = h.w.room_of(h.x, h.y)
        self.attend = (seen, self.attend[1] + 1) if seen is not None and seen == self.attend[0] else (seen, 1)
        for t in list(self.unseen) + ([seen] if seen is not None else []):
            if t == seen: self.unseen[t] = 0
            else:
                self.unseen[t] = self.unseen.get(t, 0) + 1; d = self._dist(t)
                if self.unseen[t] >= AWAY_M and d is not None and d > AWAY_D:
                    self.away[t] = True
                    if self.visit is not None and self.visit['t'] == t: self.visit = None   # the next look at it is a new visit
        if seen is not None and seen not in self.unseen: self.unseen[seen] = 0
        if free: self.free_m += 1
        if free and not on:
            self.own_m += 1; act = moved or own_change or reach; self.act_m += int(act)
            if self.cur is None: self.cur = {'start': h.nm, 'end': None, 'things': {}, 'rooms': {}, 'changes': 0, 'changed': set(), 'rise': None, 'returnsToday': 0, 'returnsDays': 0, 'active': 0, 'd0': {}, 'dmin': {}, 'dr0': dict(dr), 'returned': []}
            c = self.cur; c['active'] += int(act)
            if seen is not None:
                c['things'][seen] = c['things'].get(seen, 0) + 1; d = self._dist(seen)
                if d is not None: c['d0'].setdefault(seen, d); c['dmin'][seen] = min(c['dmin'].get(seen, d), d)
            c['rooms'][room] = c['rooms'].get(room, 0) + 1
            for x in changes:
                if x.get('by') == 'self': c['changes'] += 1; c['changed'].add(x.get('thing'))
        elif self.cur is not None: self._end_want(dr)
        if seen is not None: self._visit(seen, changes, free and not on)
        # given up: a drive on, free, and it keeps attending the same thing instead of its relief
        if free and on and self.attend[1] >= 6 and self.attend[0] is not None:
            for k in on:
                key = (k, self.attend[0], h.nm // 20)
                if key not in self.today: self.today[key] = 1; self.ignored[k] = self.ignored.get(k, 0) + 1
        # the conflicts the day placed: which relief came first
        if self.active is not None: self._watch(dr, near, sit, own_change, seen, changes)
        elif free and h.circ.get('family_here') and len(self.conflicts) < CONFLICTS_A_DAY and h.rng.random() < CONFLICT_P: self.place(dr)
        return closed

    def _visit(self, t, changes, own):
        """a visit to the thing in view: from its third moment, after a departure, with a directed action (nearer by APPROACH or a change), it is a RETURN:
        to a thing attended earlier today, or seen on an earlier day; credited to the stretch of own time it falls in"""
        v = self.visit; d = self._dist(t)
        if v is None or v['t'] != t: v = self.visit = {'t': t, 'n': 0, 'd0': d, 'dmin': d, 'ch': False, 'credited': False}
        v['n'] += 1
        if d is not None: v['dmin'] = d if v['dmin'] is None else min(v['dmin'], d); v['d0'] = d if v['d0'] is None else v['d0']
        if any(x.get('by') == 'self' and x.get('thing') == t for x in changes): v['ch'] = True
        if v['n'] >= 3 and not v['credited'] and self.away.get(t) and (v['ch'] or (v['d0'] is not None and v['dmin'] is not None and v['d0'] - v['dmin'] >= APPROACH)):
            v['credited'] = True; self.away[t] = False; days = self.seen_days.get(t, set())
            kind = 'returnsToday' if t in self.today_att else ('returnsDays' if any(dd < self.h.day for dd in days) else None)
            if kind is not None and own and self.cur is not None: self.cur[kind] += 1; self.cur['returned'].append(t); self.h.events.append(f'back to the {t} ({kind})')
        if v['n'] >= 3: self.today_att.add(t)
    def _directed(self, c, t):
        """a directed action on the thing in this stretch: it came nearer by APPROACH, or changed it"""
        return t in c['changed'] or (t in c['d0'] and t in c['dmin'] and c['d0'][t] - c['dmin'][t] >= APPROACH)
    def _end_want(self, dr):
        c = self.cur; self.cur = None; c['end'] = self.h.nm; n = c['end'] - c['start']
        if n < 4: return
        d = {k: dr.get(k, 0.0) - c['dr0'].get(k, 0.0) for k in dr}; k = max(d, key=d.get) if d else None
        c['rise'] = k if k is not None and d[k] > 0.05 else 'none'
        for t, k in c['things'].items():
            if k >= 3: self.seen_days.setdefault(t, set()).add(self.h.day)
        c['changed'] = sorted(x for x in c['changed'] if x); c['d0'] = {t: round(v, 2) for t, v in c['d0'].items()}; c['dmin'] = {t: round(v, 2) for t, v in c['dmin'].items()}
        self.wants.append(c)

    # ------------------------------------------------------------ conflicts on purpose
    def place(self, dr):
        """the world offers two reliefs at once; nothing is forced"""
        h = self.h; t9 = getattr(h, 't9', None); kind = None
        if dr.get('hunger', 0) > TH['hunger'] and h.circ.get('family_here') and (h.fridge_reach() if hasattr(h, 'fridge_reach') else False):
            kind = 'bottle-vs-call'; (h.sp9.request_far('baby') if getattr(h, 'sp9', None) is not None else None); h.events.append('conflict: the bottle is near and someone calls from another room')
        elif dr.get('tired', 0) > 0.4 and 'ball' in h.pos and 'ball' not in h.hidden:
            kind = 'tired-vs-new'; x, y = h.x + 0.8 * math.cos(h.h + 1.2), h.y + 0.8 * math.sin(h.h + 1.2)
            if h.toy_free(x, y): h.pos['ball'] = (x, y, h.w.room_of(x, y)); h.rolling['ball'] = [math.cos(h.h + 2.6), math.sin(h.h + 2.6), 0.35, 4]; h.events.append('conflict: it is tired and the ball rolls past')
            else: kind = None
        elif t9 is not None and 'music' in h.pos and h.person_xy() is not None:
            r0 = h.w.room_of(h.x, h.y); rooms = [i for i in range(len(h.w.rooms)) if i != r0 and len(h.w.path(r0, i)) == 1]
            if rooms:
                r = int(h.rng.choice(rooms)); x0, y0, x1, y1 = h.w.rooms[r]['rect']; x, y = (x0 + x1) / 2, (y0 + y1) / 2
                if h.toy_free(x, y):
                    t9._free('music'); h.pos['music'] = (x, y, r); t9.z['music'] = 0.0; t9.playing = 40; kind = 'toy-vs-parent'; h.events.append('conflict: the music box plays in the next room, the person stays here')
        if kind is None: return
        p = h.person_xy(); r0 = h.w.room_of(h.x, h.y)
        self.active = {'kind': kind, 'm': h.nm, 'on': dict(self.on()), 'won': None, 'd0': (math.hypot(p[0] - h.x, p[1] - h.y) if p else None), 'room0': r0, 'driver': h.driver,
                       'things': sorted(t[0] for t in h.things_now() if t[1] == r0), 'seen0': h.sees(), 'dToy0': self._dist('music' if kind == 'toy-vs-parent' else 'ball'), 'walk': 0.0, 'sat': 0,
                       'selfFed0': int(h.feed_stats.get('selfFed', 0)), 'attend': {}, 'acts': [], 'xy0': (round(h.x, 2), round(h.y, 2))}
    def _watch(self, dr, near, sit, own_change, seen, changes):
        h = self.h; a = self.active; k = a['kind']; won = None; p = h.person_xy(); dist = math.hypot(p[0] - h.x, p[1] - h.y) if p is not None else None
        if seen is not None: a['attend'][seen] = a['attend'].get(seen, 0) + 1
        for x in changes: a['acts'].append((h.nm, x.get('thing'), x.get('kind'), x.get('by')))
        toy = 'music' if k == 'toy-vs-parent' else 'ball'; dt = self._dist(toy)
        if h.driver != 'self':                                                   # (life 10 E / audit day 36) carried: the trial is CUT, not won by the parent (9B: 26 of 32 'parent' wins had the carrier in control)
            a['won'] = 'cut'; a['age'] = h.nm - a['m']; a['walk'] = round(a['walk'], 2); a['exposure'] = a['attend'].get(toy, 0)
            self.conflicts.append({kk: a[kk] for kk in ('kind', 'm', 'on', 'won', 'age', 'd0', 'dToy0', 'walk', 'exposure', 'driver', 'things', 'seen0', 'attend', 'acts', 'xy0')}); self.active = None
            h.events.append(f'conflict {k}: cut (picked up)'); return
        p0 = getattr(self, 'prev_xy0', None)
        if p0 is not None and dt is not None and toy in h.pos:                   # its own step toward the toy (a rolling ball changes the distance by itself); (life 10 E) from where it WAS, not where it is
            tx, ty = h.pos[toy][:2]; dx, dy = tx - h.x, ty - h.y; n = math.hypot(dx, dy); px, py = p0
            if n > 1e-6: a['walk'] += max(0.0, ((h.x - px) * dx + (h.y - py) * dy) / n)
        if k == 'toy-vs-parent':
            if h.w.room_of(h.x, h.y) == h.pos['music'][2] or (a['dToy0'] is not None and dt is not None and a['dToy0'] - dt >= 0.8 and a['walk'] >= 0.5): won = 'toy'
            elif a['d0'] is not None and dist is not None and dist < a['d0'] - 0.8 and near: won = 'parent'
        elif k == 'bottle-vs-call':
            if h.fed_now and h.feed_stats.get('selfFed', 0) > a['selfFed0']: won = 'bottle'
            elif h.w.room_of(h.x, h.y) != a['room0'] or (a['d0'] is not None and dist is not None and dist < a['d0'] - 1.0): won = 'call'
        elif k == 'tired-vs-new':
            pushed = (h.pushed and h.pushed[0] == 'ball' and h.pushed[1] == 'self') or any(x[1] == 'ball' and x[3] == 'self' for x in a['acts'])
            if pushed or a['walk'] >= 0.4: won = 'new'
            elif sit: a['sat'] += 1; won = 'sit' if a['sat'] >= 5 else None
        if won == 'parent' and h.rng.random() < h.circ.get('decline_p', 0.0):    # (life 10 E) a parent that declines: 'not now', no pick-up for a while; the toy stays on offer
            won = 'parent-declined'; h.decline_hold = max(getattr(h, 'decline_hold', 0), 12)
            if getattr(h, 'sp9', None) is not None: h.sp9.request('decline', text=str(h.rng.choice(['not now, baby.', 'later, baby.', 'wait. not now.'])), to_baby=False, p=1.0, prio=2)
            h.events.append('conflict: the parent declines (not now)')
        if won is not None or h.nm - a['m'] >= WATCH:
            a['won'] = won; a['age'] = h.nm - a['m']; a['walk'] = round(a['walk'], 2); a['exposure'] = a['attend'].get(toy, 0)
            self.conflicts.append({kk: a[kk] for kk in ('kind', 'm', 'on', 'won', 'age', 'd0', 'dToy0', 'walk', 'exposure', 'driver', 'things', 'seen0', 'attend', 'acts', 'xy0')}); self.active = None
            h.events.append(f"conflict {k}: {won or 'nothing'}")

    # ------------------------------------------------------------ the day's numbers
    def day_stats(self):
        if self.cur is not None: self._end_want(self.drives())
        things = {}
        for w in self.wants:
            for t, k in w['things'].items(): things[t] = things.get(t, 0) + k
        top = sorted(things.items(), key=lambda kv: -kv[1])[:6]
        return {'freeMoments': self.free_m, 'ownMoments': self.own_m, 'activeMoments': self.act_m, 'ownShare': round(self.own_m / max(1, self.free_m), 3), 'activeShare': round(self.act_m / max(1, self.own_m), 3), 'stretches': len(self.wants),
                'meanLen': round(sum(w['end'] - w['start'] for w in self.wants) / max(1, len(self.wants)), 1), 'things': dict(top),
                'returnsToday': sum(w['returnsToday'] for w in self.wants), 'returnsDays': sum(w['returnsDays'] for w in self.wants), 'returned': sorted({t for w in self.wants for t in w['returned']}),
                'changes': sum(w['changes'] for w in self.wants), 'rise': {k: sum(1 for w in self.wants if w['rise'] == k) for k in list(TH) + ['none']}, 'ignored': dict(self.ignored),
                'conflicts': list(self.conflicts), 'drivesOn': self.on(), 'conflictsByKind': self.by_kind()}
    def by_kind(self):
        """(life 10 E; item 18e) the day's conflict outcomes per kind: n and who won (toy / parent / parent-declined / bottle / call / new / sit / cut / nothing)"""
        out = {}
        for c in self.conflicts:
            o = out.setdefault(c['kind'], {'n': 0, 'won': {}}); o['n'] += 1; w = c.get('won') or 'nothing'; o['won'][w] = o['won'].get(w, 0) + 1
        return out
