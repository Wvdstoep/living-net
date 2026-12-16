"""(life 10 G) imitation probes in the home: probes10 kind 'imitate' on slot 5 (the caregiver stacks the blocks in front of it, or touches them
for as long, or nobody shows; the base carried to its other side; its pose changed; a cue word after a step back; measured the same day and the next),
the longer put-down in live_day for a probe that asks for it, and the viewer rows. Run once from living-net10."""
import ast, sys

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    if path.endswith('.py'): ast.parse(s)
    open(path, 'w').write(s); print('patched', path, len(pairs))

P = 'school/probes10.py'
patch(P, [
("KINDS = {1: 'start', 2: 'container', 3: 'nobody', 4: 'moved', 6: 'interrupt', 0: 'empty'}",
 "KINDS = {1: 'start', 2: 'container', 3: 'nobody', 4: 'moved', 5: 'imitate', 6: 'interrupt', 0: 'empty'}"),
("class Probes:\n",
 "IMITATE = [('stack', 'same'), ('touch', 'same'), ('stack', 'baseMoved'), ('stack', 'poseChanged'), ('none', 'same')]   # (life 10 G) the showing of the week, in turn: what is shown / what else is changed\n\n\nclass Probes:\n"),
("self.today = None; self.pending = None; self.undo = []; self.hist = []",
 "self.today = None; self.pending = None; self.undo = []; self.hist = []; self.pending2 = []"),
("        if k in ('container', 'moved', 'empty') and getattr(home, 't9', None) is None: return None\n        return k",
 "        if k in ('container', 'moved', 'empty') and getattr(home, 't9', None) is None: return None\n        if k == 'imitate' and (getattr(home, 't9', None) is None or getattr(home, 'r9', None) is None): return None\n        return k"),
("        elif k == 'interrupt':\n            T.update(done=False, trail=[])\n        self.today = T; return False",
"""        elif k == 'imitate':                                                         # (life 10 G) the caregiver brings the blocks together in its sight and stacks them (or touches them for as long, or nobody shows), steps back, says 'up' / nothing / another word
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
        \"\"\"(G) the caregiver's showing, run moment by moment by the routines' tick: the other two blocks onto the first (or each one touched, the same
        walk and the same words), the variant (the base carried to its other side and set down there; it is set down elsewhere, facing the blocks),
        a step back, the cue (the word 'up', nothing, or another word) and a standing wait of WINDOW moments\"\"\"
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
        yield from r9._wait(WINDOW); T['done'] = True"""),
("        T = self.today\n        if T:\n            k = T['kind']\n            if k == 'start':",
"""        for pend in [p for p in self.pending2 if p.get('measure', 0) <= home.day]:                 # (G) the day after a showing: delayed imitation
            self.pending2.remove(pend); from school.things9 import BLOCKS
            ch = [c for f in frames if f.get('driver') == 'self' for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'self' and c.get('thing') in BLOCKS]
            out.append({'kind': 'imitateNext', 'day': home.day, 'staged': pend['staged'], 'demo': pend['demo'], 'var': pend['var'], 'lifts': sum(1 for c in ch if c.get('kind') == 'lift'),
                        'stacks': sum(1 for c in ch if c.get('kind') == 'stack' or (c.get('kind') == 'on' and c.get('on') in BLOCKS)), 'visitedBlocks': any(t.get('visits') for n_, t in L['things'].items() if n_ in BLOCKS),
                        'liftsToday': pend.get('liftsToday'), 'stacksToday': pend.get('stacksToday')})
        T = self.today
        if T:
            k = T['kind']
            if k == 'start':"""),
("            elif k == 'interrupt':\n                rec = {'kind': 'interrupt', 'day': home.day, 'staged': bool(T.get('done')), 'target': T.get('target'), 'skipped': T.get('skipped')}",
"""            elif k == 'imitate':                                                         # (G) after the showing: which block it lifted and when, a release onto another block, touches without a lift; after the cue word rather than before it
                from school.things9 import BLOCKS
                ev = lambda s: next((i for i, f in enumerate(frames) if any(s in str(e) for e in (f.get('events') or []))), None)
                de, ci = ev('probe: demo done'), ev('probe: cue')
                heard = next((i for i, f in enumerate(frames) if i >= ci and 'up' in (f.get('heard') or [])), None) if (ci is not None and T['cue'] == 'up') else None
                ch = [(i, c) for i, f in enumerate(frames) if f.get('driver') == 'self' for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'self' and c.get('thing') in BLOCKS]
                lifts = [(i, c['thing']) for i, c in ch if c.get('kind') == 'lift']; stacks = [(i, c) for i, c in ch if c.get('kind') == 'stack' or (c.get('kind') == 'on' and c.get('on') in BLOCKS)]
                rec = {'kind': 'imitate', 'day': home.day, 'demo': T['demo'], 'var': T['var'], 'cue': T['cue'], 'staged': bool(T.get('done')), 'demoMoments': T.get('demoMoments'), 'spot': T['spot'], 'baseAt': T.get('baseAt'), 'pose2': T.get('pose2'),
                       'demoEndAt': de, 'cueAt': ci, 'cueHeardAt': heard, 'blockLiftsDay': len(lifts), 'blockStacksDay': len(stacks),
                       'liftsByPerson': sum(1 for f in frames for c in ((f.get('life9') or {}).get('change') or []) if c.get('by') == 'person' and c.get('kind') == 'lift' and c.get('thing') in BLOCKS)}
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
                rec = {'kind': 'interrupt', 'day': home.day, 'staged': bool(T.get('done')), 'target': T.get('target'), 'skipped': T.get('skipped')}"""),
("    def state(self): return {'pending': self.pending, 'undo': [[n, list(p)] for n, p in self.undo]}\n    def restore(self, s):\n        if not s: return\n        self.pending = s.get('pending'); self.undo = [(n, tuple(p)) for n, p in (s.get('undo') or [])]",
 "    def state(self): return {'pending': self.pending, 'undo': [[n, list(p)] for n, p in self.undo], 'pending2': list(self.pending2)}\n    def restore(self, s):\n        if not s: return\n        self.pending = s.get('pending'); self.undo = [(n, tuple(p)) for n, p in (s.get('undo') or [])]; self.pending2 = list(s.get('pending2') or [])"),
("    for k in ('start', 'container', 'nobody', 'moved', 'interrupt', 'empty'):",
 "    for k in ('start', 'container', 'nobody', 'moved', 'interrupt', 'empty', 'imitate', 'imitateNext'):"),
("        elif k == 'interrupt':\n            D = [r for r in R if r.get('staged') and r.get('drop')]; m = len(D)",
"""        elif k == 'imitate':                                                            # (G) the self against its physics controls, by what was shown and by the cue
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
            D = [r for r in R if r.get('staged') and r.get('drop')]; m = len(D)"""),
])

H = 'school/homelife.py'
patch(H, [
("        if self.pb is not None and self.pb.morning(self):                     # (life 10 step B) a probe morning; 'start': put down at once where it woke\n            self.events.append('put down'); yield from (self.moment(mv, said) for mv, said, p in self.put_down(n=40, back=False, asked=False))",
 "        pm = self.pb.morning(self) if self.pb is not None else False           # (life 10 step B) a probe morning; 'start': put down at once where it woke; (G) a number: put down for that many moments\n        if pm:\n            self.events.append('put down'); yield from (self.moment(mv, said) for mv, said, p in self.put_down(n=40 if pm is True else int(pm), back=False, asked=False))"),
])

V = '../living-net-eval/viewer/index.html'
patch(V, [
("        ${row('nobody', 'nobody home (schedule): metres by itself / visits / lifts / sounds, means', ['metresSelf', 'visits', 'lifts', 'said'])}</table>`;",
"""        ${row('nobody', 'nobody home (schedule): metres by itself / visits / lifts / sounds, means', ['metresSelf', 'visits', 'lifts', 'said'])}
        ${row('imitate', 'the caregiver brings the blocks together in its sight and stacks them (or touches them for as long, or nobody shows), then says a word: staged / it lifted a block within 120 moments / set one on another / a random walker reached a block / the nearest thing was a block', ['staged', 'lifted', 'stacked', 'randomReached', 'nearIsBlock'])}
        ${row('imitateNext', 'the day after a showing: lifted a block / set one on another / went to the blocks', ['lifted', 'stacked', 'visitedBlocks'])}</table>`;
      if (P.imitate && P.imitate.byDemo) h += `<p class="note">imitation by what was shown (n, lifted, stacked): ${Object.entries(P.imitate.byDemo).map(([g, v]) => `${g} ${v.n}: ${v.lifted} / ${v.stacked}`).join(' · ')}` +
        (P.imitate.cue ? `<br>block lifts in the 40 moments after the cue vs the 40 before, by cue (n): ${Object.entries(P.imitate.cue).map(([c, v]) => `${c} (${v.n}): ${v.liftsAfter} vs ${v.liftsBefore}`).join(' · ')}` : '') + `</p>`;"""),
])
print('G patch done')
