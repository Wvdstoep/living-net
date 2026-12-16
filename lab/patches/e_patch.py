import ast
root = '/app/workspace/living-net10/'
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, s.count(old), old[:90]); s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s)

# ---------------- homelife: the schedules and the help that comes later and not always
patch(root + 'school/homelife.py', [
("""        c['family_here'] = not (d >= 12 and rg.random() < 0.2); c['refuse_p'] = 0.15 if d >= 12 else 0.0
        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1
        c['keep_p'], c['guess_p'], c['delay'] = 0.8, 0.5, (2, 6)                 # (life 7A step 4) a promise is mostly kept, after a while; a call alone is a guess""",
 """        k0 = d - getattr(self, '_day0', d); ae = int(getattr(self, 'alone_every', 0) or 0)   # (life 10 E) FIXED schedules, so lives are comparable: a nobody day every 5th day from the 12th day of its family life,
        nb = lambda k: k >= 12 and (k + int(getattr(self, 'nobody_shift', 2))) % 5 == 0   #  never on the alone day (then the day after); 9B drew 20% a day and got 7 of 21
        c['family_here'] = not (nb(k0) and not self.alone_day or (ae > 0 and nb(k0 - 1) and (k0 - 1) % ae == 3))
        c['refuse_p'] = 0.25 if d >= 25 else 0.15 if d >= 12 else 0.0           # (life 10 E) the family leaves room as it grows: 'no' more often ...
        c['held_p'] = 0.15 if d >= 8 else 0.0; c['lit_p'] = 0.1
        c['keep_p'], c['guess_p'], c['delay'] = (0.7 if d >= 20 else 0.8), 0.5, ((3, 9) if d >= 20 else (2, 6))   # (life 7A step 4; life 10 E) ... a promise kept less surely and later from day 20
        c['decline_p'] = 0.3 if d >= 12 else 0.0                                # (life 10 E) a parent that declines a conflict won by coming to them: 'not now', no pick-up
        self.circ_today = {'day': d, 'k': k0, 'familyHere': bool(c['family_here']), 'nobodyScheduled': bool(nb(k0)), 'aloneDay': bool(self.alone_day), 'refuseP': c['refuse_p'], 'keepP': c['keep_p'], 'delay': list(c['delay']), 'declineP': c['decline_p']}   # (life 10 E; item 18c) the day's variations for the day log"""),
("""        d0 = getattr(self, '_day0', d); self.shut = {int(rg.integers(len(self.w.doors)))} if (self.w.doors and d - d0 >= 3 and rg.random() < 0.3) else set()   # (7C) a door shut for the day
        if self.shut: self.events.append('today: the door to the ' + self.w.ROOMS[self.w.doors[next(iter(self.shut))][1]] + ' is shut')""",
 """        d0 = getattr(self, '_day0', d); self.shut = {int(rg.integers(len(self.w.doors)))} if (self.w.doors and d - d0 >= 3 and rg.random() < 0.3) else set()   # (7C) a door shut for the day
        if self.shut: self.events.append('today: the door to the ' + self.w.ROOMS[self.w.doors[next(iter(self.shut))][1]] + ' is shut')
        self.circ_today.update(broken=[self.w.ROOMS[i] for i in sorted(c['broken'])], shutDoor=[self.w.ROOMS[self.w.doors[i][1]] for i in sorted(self.shut)] if self.w.doors else [])   # (life 10 E)"""),
("""        for k_ in range(n):
            if self.robot_said == 'go': break
            if self.pb is not None:                                                # (life 10 step B) the interruption probe: lifted mid-walk, put down elsewhere
                g = self.pb.interrupt(self, k_)
                if g is not None: yield from g
            yield self._free_step()                                            # (7C) with the call-and-answer
        self.driver = 'carrier'
        if self.robot_said == 'go': self.events.append('understood go: picked up'); self.speak('up', p=0.6); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False""",
 """        k_ = 0; self.decline_hold = 0
        while k_ < n:
            if self.robot_said == 'go': break
            if self.pb is not None:                                                # (life 10 step B) the interruption probe: lifted mid-walk, put down elsewhere
                g = self.pb.interrupt(self, k_)
                if g is not None: yield from g
            yield self._free_step()                                            # (7C) with the call-and-answer
            k_ += 1
            if getattr(self, 'decline_hold', 0) > 0: n += self.decline_hold; self.decline_hold = 0   # (life 10 E) the parent declined: they stay put a while longer, it is not picked up
        self.driver = 'carrier'
        if getattr(self, 'sp9', None) is not None and self.circ.get('family_here'): self.sp9.request('pickup', text=str(self.rng.choice(['up, baby.', 'baby. up we go.', 'come, baby.'])), to_baby=False, p=0.5, prio=2)   # (life 10 E; item 1) the name as parents use it: at the pick-up
        if self.robot_said == 'go': self.events.append('understood go: picked up'); self.speak('up', p=0.6); yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False"""),
("""            if self.feed_q <= 0: self.feed_q = None; self.fed_now = True; self.feed_stats['fed'] += 1; self.events.append('the person feeds it'); voices = list(voices) + [('dinner', 0), ('yes', 0)]""",
 """            if self.feed_q <= 0:
                self.feed_q = None; self.fed_now = True; self.feed_stats['fed'] += 1; self.events.append('the person feeds it'); voices = list(voices) + [('dinner', 0), ('yes', 0)]
                if getattr(self, 'sp9', None) is not None: self.sp9.request('feed', text=str(self.rng.choice(['here, baby. milk.', 'baby. dinner.', 'here you are, baby.'])), to_baby=False, p=0.6, prio=2)   # (life 10 E; item 1) the name at the feed"""),
])

# ---------------- needs9: the conflict scored only on its own moments; a parent that declines; the outcomes by kind
patch(root + 'school/needs9.py', [
("""        moved = self.prev_xy is not None and math.hypot(h.x - self.prev_xy[0], h.y - self.prev_xy[1]) > 0.05; self.prev_xy = (h.x, h.y)""",
 """        moved = self.prev_xy is not None and math.hypot(h.x - self.prev_xy[0], h.y - self.prev_xy[1]) > 0.05; self.prev_xy0 = self.prev_xy; self.prev_xy = (h.x, h.y)   # (life 10 E / audit day 36) prev_xy0: where it was a moment ago, for the conflict's walk"""),
("""        if self.prev_xy is not None and dt is not None and toy in h.pos:         # its own step toward the toy (a rolling ball changes the distance by itself)
            tx, ty = h.pos[toy][:2]; dx, dy = tx - h.x, ty - h.y; n = math.hypot(dx, dy); px, py = self.prev_xy
            if n > 1e-6: a['walk'] += max(0.0, ((h.x - px) * dx + (h.y - py) * dy) / n)
        if k == 'toy-vs-parent':""",
 """        if h.driver != 'self':                                                   # (life 10 E / audit day 36) carried: the trial is CUT, not won by the parent (9B: 26 of 32 'parent' wins had the carrier in control)
            a['won'] = 'cut'; a['age'] = h.nm - a['m']; a['walk'] = round(a['walk'], 2); a['exposure'] = a['attend'].get(toy, 0)
            self.conflicts.append({kk: a[kk] for kk in ('kind', 'm', 'on', 'won', 'age', 'd0', 'dToy0', 'walk', 'exposure', 'driver', 'things', 'seen0', 'attend', 'acts', 'xy0')}); self.active = None
            h.events.append(f'conflict {k}: cut (picked up)'); return
        p0 = getattr(self, 'prev_xy0', None)
        if p0 is not None and dt is not None and toy in h.pos:                   # its own step toward the toy (a rolling ball changes the distance by itself); (life 10 E) from where it WAS, not where it is
            tx, ty = h.pos[toy][:2]; dx, dy = tx - h.x, ty - h.y; n = math.hypot(dx, dy); px, py = p0
            if n > 1e-6: a['walk'] += max(0.0, ((h.x - px) * dx + (h.y - py) * dy) / n)
        if k == 'toy-vs-parent':"""),
("""        if won is not None or h.nm - a['m'] >= WATCH or h.driver != 'self':
            a['won'] = won; a['age'] = h.nm - a['m']; a['walk'] = round(a['walk'], 2); a['exposure'] = a['attend'].get(toy, 0)""",
 """        if won == 'parent' and h.rng.random() < h.circ.get('decline_p', 0.0):    # (life 10 E) a parent that declines: 'not now', no pick-up for a while; the toy stays on offer
            won = 'parent-declined'; h.decline_hold = max(getattr(h, 'decline_hold', 0), 12)
            if getattr(h, 'sp9', None) is not None: h.sp9.request('decline', text=str(h.rng.choice(['not now, baby.', 'later, baby.', 'wait. not now.'])), to_baby=False, p=1.0, prio=2)
            h.events.append('conflict: the parent declines (not now)')
        if won is not None or h.nm - a['m'] >= WATCH:
            a['won'] = won; a['age'] = h.nm - a['m']; a['walk'] = round(a['walk'], 2); a['exposure'] = a['attend'].get(toy, 0)"""),
("""                'conflicts': list(self.conflicts), 'drivesOn': self.on()}""",
 """                'conflicts': list(self.conflicts), 'drivesOn': self.on(), 'conflictsByKind': self.by_kind()}
    def by_kind(self):
        \"\"\"(life 10 E; item 18e) the day's conflict outcomes per kind: n and who won (toy / parent / parent-declined / bottle / call / new / sit / cut / nothing)\"\"\"
        out = {}
        for c in self.conflicts:
            o = out.setdefault(c['kind'], {'n': 0, 'won': {}}); o['n'] += 1; w = c.get('won') or 'nothing'; o['won'][w] = o['won'].get(w, 0) + 1
        return out"""),
])

# ---------------- routines9: tidying waits for the self's work
patch(root + 'school/routines9.py', [
("""        h = self.h; t9 = h.t9; self.tidy_done = True; self._say('tidy up.', 'thing'); yield
        if 'duck' in h.pos and 'box' in h.pos and t9.inside.get('duck') != 'box':""",
 """        h = self.h; t9 = h.t9; self.tidy_done = True; self._say('tidy up.', 'thing'); yield
        recent = {x.get('thing') for x in t9.changes if x.get('by') == 'self' and h.nm - int(x.get('m', 0)) < TIDY_WAIT}   # (life 10 E; item 19.3) what the baby itself changed within the hour is left as it is
        recent |= {t9.inside.get(t) for t in list(recent) if t9.inside.get(t)} | {t for t, c in t9.inside.items() if c in recent}
        if recent & {'duck', 'box', 'book'}:
            self._say('later.', 'thing'); self.st['tidyWaited'] = self.st.get('tidyWaited', 0) + 1; self.tidy_done = False; self.tidy_after = h.nm + TIDY_WAIT; h.events.append('person: tidy waits (the baby was at it)'); yield; return
        if 'duck' in h.pos and 'box' in h.pos and t9.inside.get('duck') != 'box':"""),
("""        if h.hour >= 18.5 and not self.tidy_done and self.rng.random() < 0.1: return 'tidy'""",
 """        if h.hour >= 18.5 and not self.tidy_done and h.nm >= getattr(self, 'tidy_after', 0) and self.rng.random() < 0.1: return 'tidy'"""),
("""KINDS = ('search', 'carry', 'jar', 'stack', 'give', 'far', 'tidy')""",
 """KINDS = ('search', 'carry', 'jar', 'stack', 'give', 'far', 'tidy')
TIDY_WAIT = 60                                                           # (life 10 E) moments: the tidy routine does not undo what the baby changed this recently"""),
("""        self.tidy_done = False; self.named = None""", """        self.tidy_done = False; self.named = None; self.tidy_after = 0"""),
])

# ---------------- speech9: the name before praise too
patch(root + 'school/speech9.py', [
("""        if text is not None and to_baby and not answer and kind not in ('praise',) and self.rng.random() < 0.3 and nwords(text) < max_words(self.h.day): text = 'baby, ' + text""",
 """        if text is not None and to_baby and not answer and kind not in ('praise',) and self.rng.random() < 0.3 and nwords(text) < max_words(self.h.day): text = 'baby, ' + text
        elif text is not None and to_baby and kind in PRAISE and self.rng.random() < 0.4 and 'baby' not in text: text = text.rstrip('!.') + ', baby!'   # (life 10 E; item 1) the name with the praise, as parents say it"""),
])

# ---------------- run_life: the day's variations into the log; the alone period known to the house
patch(root + 'school/run_life.py', [
("""            home.alone_len = (min(150, a.alone + a.alone_grow * (day - home._day0)) if a.alone > 0 else 0); home.alone_day = bool(a.alone > 0 and a.alone_day > 0 and day - home._day0 >= 7 and (day - home._day0) % a.alone_day == 3)""",
 """            home.alone_len = (min(150, a.alone + a.alone_grow * (day - home._day0)) if a.alone > 0 else 0); home.alone_day = bool(a.alone > 0 and a.alone_day > 0 and day - home._day0 >= 7 and (day - home._day0) % a.alone_day == 3); home.alone_every = a.alone_day if a.alone > 0 else 0   # (life 10 E) the house knows the alone period: no nobody day on it"""),
("""        if getattr(home, 'n9', None) is not None: log['days'][-1]['wants'] = home.wants_stats()""",
 """        if getattr(home, 'n9', None) is not None: log['days'][-1]['wants'] = home.wants_stats()
        if getattr(home, 'circ_today', None): log['days'][-1]['circ'] = dict(home.circ_today, phoneMoved=bool(home.moved_on.get('phone') and home.moved_on['phone'][0] == day), tidyWaited=int((getattr(home, 'r9', None) and home.r9.st.get('tidyWaited')) or 0))   # (life 10 E; item 18c) the day's variations"""),
])
print('E patched')
