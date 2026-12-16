"""life 7A body: the rules do what the plan says (no network needed): python3 tests/test_body7.py"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.body_state import Body

b = Body()
for _ in range(20): b.step(blocked=1)
assert b.D > 0.8, b.D                                   # a want that stays blocked: need climbs and saturates
d0 = b.D; b.step(progress=1); assert b.D < d0 - 0.15      # relief takes a big step down
b = Body(); [b.step() for _ in range(100)]; assert b.S > 0.6, b.S        # alone for long: contact need climbs
s0 = b.S; b.step(contact=1); assert b.S < s0 - 0.15                     # someone speaks to it: it drops
b = Body(); b.step(surprise=1, effort=1); a0 = b.A; assert a0 > 0.15
for _ in range(6): b.step(settling=1)
assert b.A < 0.05, b.A                                                    # activation settles fast when things are quiet
b = Body(); b.step(active=1); assert b.g == 1.0
for _ in range(10): b.step(frozen=True)
assert b.g == 1.0                                                         # held / dark: the interrupted activity is kept
for _ in range(10): b.step()
assert b.g < 0.6                                                          # free and idle: it fades
b.D = 0.9; b.S = 0.8; b.A = 0.7; b.new_day(); assert b.D < 0.3 and b.A == 0.0 and b.g == 0.0
b = Body(); b.step(pain=1); assert b.P == 1.0 and b.A > 0.05 and b.D > 0.03; [b.step() for _ in range(5)]; assert b.P < 0.05   # a bump hurts, startles, frustrates, and fades
f = b.feel(); assert len(f) == 11 and all(0 <= v <= 1 for v in f)   # (life 8: was 5)
print('body ok', f)
