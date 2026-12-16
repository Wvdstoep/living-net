"""(life 10 R3, launch audit 15 Dec) one family schedule. The home's circumstances (homelife.circumstances) already fix the nobody days
(every 5th day from the 12th day of family life); the probe calendar's slot 3 set family_here False on top of it, so there were two
schedules. Now slot 3 is a plain morning, and a 'nobody' record is written on every scheduled nobody day, nothing staged.
Run once from living-net10."""
import ast

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

patch('school/probes10.py', [
("  3 'nobody'     nobody home this morning (a fixed schedule: the nobody days stop being dice)",
 "  3              a plain morning (R3: the nobody days come from the home's one fixed schedule, homelife.circumstances; each is measured as a 'nobody' record)"),
("        if not self.on: return None\n        day0 = getattr(home, '_day0', None)\n",
 "        if not self.on: return None\n        if not home.circ.get('family_here', True): return 'nobody'                    # (R3) a scheduled nobody day (the home's one schedule) is measured, nothing is staged\n        day0 = getattr(home, '_day0', None)\n"),
("        k = KINDS.get((home.day - day0) % 7)\n",
 "        k = KINDS.get((home.day - day0) % 7)\n        if k == 'nobody': return None                                                  # (R3) slot 3 stages nothing: no second schedule\n"),
("            home.circ['family_here'] = False; home.events.append('probe: nobody home this morning (the schedule)')",
 "            home.events.append('probe: nobody home today (the home schedule); measured')   # (R3) the record only: the schedule itself is the home's"),
])
print('R3 patch done')
