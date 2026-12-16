"""(round S, audit 16 Dec) homelife: a scheduled nobody day has no invisible carrier (the day is lived on its own where it woke; the family is back in
the evening); a closed need records how the relief came (via: lamp / walk / carry). usage: python3 s2_home_patch.py <code dir>"""
import sys, ast
root = sys.argv[1]
p = root + '/school/homelife.py'; s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, ('NOT ONCE', s.count(old), old[:90])
    s = s.replace(old, new)

rep("""        def close(d, how):
            d['end'] = self.nm; d['how'] = how; d['age'] = d['end'] - d['start']; closed.append({k: d[k] for k in ('id', 'kind', 'how', 'calls', 'refused', 'age')}); self.events.append(f"need {d['kind']}: {how}")""",
"""        def close(d, how, via=None):
            d['end'] = self.nm; d['how'] = how; d['via'] = via; d['age'] = d['end'] - d['start']; closed.append({k: d[k] for k in ('id', 'kind', 'how', 'via', 'calls', 'refused', 'age')}); self.events.append(f"need {d['kind']}: {how}" + (f' ({via})' if via else ''))   # (S2) via: how the relief came""")
rep("""        elif dk is not None and not dark: close(dk, 'self' if ((lamp and lamp.get('by') == 'self') or (not lamp and free)) else 'helped')""",
    """        elif dk is not None and not dark: close(dk, 'self' if ((lamp and lamp.get('by') == 'self') or (not lamp and free)) else 'helped', 'lamp' if lamp else 'walk' if free else 'carry')   # (S2) via: a lamp, it walked into the light, or it was carried into one""")

# the nobody day
rep("""        alone_at = int(self.rng.integers(1, max(2, len(plan) - 1))) if self.alone_len > 0 else -1   # (7C) after which visit the person leaves it alone""",
"""        if not self.circ['family_here']:                                          # (round S, audit 16 Dec) nobody home: no invisible carrier walks it from thing to thing
            for mv, said, p in self.nobody_day(): yield self.moment(mv, said)
            return
        alone_at = int(self.rng.integers(1, max(2, len(plan) - 1))) if self.alone_len > 0 else -1   # (7C) after which visit the person leaves it alone""")
rep("""    def live_day(self):
""", """    def nobody_day(self):
        \"\"\"(round S, audit 16 Dec) the family is out all day: it is put down where it woke and nobody carries it anywhere; its own commands move it, a call
        reaches no one, the fridge feeds it only if it gets there itself. In the evening they are back and the light goes off. (Before: the day's
        walks ran with an invisible carrier, 286 carried moments on life 10's day 14, and a carry into a lit room closed a dark need as 'helped'.)\"\"\"
        n = int(self.rng.integers(620, 760)) + 6 * int(getattr(self, 'linger', 0))
        self.person = None; self.events.append('nobody home: it is on its own all day'); self.driver = 'self'; self.alone_now = True; self.answer_q = None; self.called = False
        for k in range(n):
            self.hour = min(19.0, 8.0 + k * (11.0 / n))
            yield self._free_step()
        self.alone_now = False; self.driver = 'carrier'; self.answer_q = None; self.hour = 19.5; r = self.w.room_of(self.x, self.y)
        self.events.append('the family is back in the evening')
        if self.lights[r]: self.lights[r] = False; self.light_by = 'person'; self.events.append('bedtime: the light goes off')
        yield (0.0, 0.0, 0.0, 0.0), [('yes', 0)], False

    def live_day(self):
""")
ast.parse(s); open(p, 'w').write(s); print('S2 applied to', root)
