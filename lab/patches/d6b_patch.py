"""(life 10 D6b) the eye's tilt becomes part of the body sense: one more column at the end of the body vector (BODY 29 -> 30), filled from
the hand record's tilt in run_life.feed; older pages are zero-padded (body_pad already does), older selves (9B: 11 + HAND + FEEL) get a zero
column / row at the end of bemb and out_body in the migration. Tests that pin the width follow. Run once from living-net10."""
import ast

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:70], s.count(old))
        s = s.replace(old, new)
    ast.parse(s); open(path, 'w').write(s); print('patched', path, len(pairs))

patch('livingnet/net5.py', [
("BODY, G = 11 + HAND + FEEL, 8                               # body sense: move 4 (forward, sideways, turn, press) + balance 7 + hand 6 + (life 7A) felt body D,S,A,g; depth G x G",
 "TILT_I = 11 + HAND + FEEL                                                # (life 10 D6b) the eye's tilt (down > 0, radians) is felt too: the last body column\nBODY, G = 11 + HAND + FEEL + 1, 8                           # body sense: move 4 (forward, sideways, turn, press) + balance 7 + hand 6 + (life 7A) felt body D,S,A,g + (life 10 D6b) tilt; depth G x G"),
("            if k == 'bemb.weight' and w.shape[1] in (old_b, 11 + HAND + FEEL8) and c.shape[1] == BODY: sd[k] = ins_cols(w)\n            elif k == 'out_body.weight' and w.shape[0] in (old_b, 11 + HAND + FEEL8) and c.shape[0] == BODY: sd[k] = ins_rows(w)\n            elif k == 'out_body.bias' and w.shape[0] in (old_b, 11 + HAND + FEEL8) and c.shape[0] == BODY: sd[k] = ins_rows(w)",
 "            if k == 'bemb.weight' and w.shape[1] in (old_b, 11 + HAND + FEEL8, 11 + HAND + FEEL) and c.shape[1] == BODY: sd[k] = ins_cols(w)             # (life 10 D6b) a 9B self (no tilt column) gets a zero column at the end\n            elif k == 'out_body.weight' and w.shape[0] in (old_b, 11 + HAND + FEEL8, 11 + HAND + FEEL) and c.shape[0] == BODY: sd[k] = ins_rows(w)\n            elif k == 'out_body.bias' and w.shape[0] in (old_b, 11 + HAND + FEEL8, 11 + HAND + FEEL) and c.shape[0] == BODY: sd[k] = ins_rows(w)"),
])
patch('school/run_life.py', [
("    feel = list(kw.pop('feel', None) or []); bd = body_of(m) + feel                       # (life 7A) the felt body rides with the body sense",
 "    feel = list(kw.pop('feel', None) or []); bd = body_of(m) + feel                       # (life 7A) the felt body rides with the body sense\n    if len(bd) == TILT_I: bd.append(float((m['check'].get('hand') or {}).get('tilt') or 0.0))   # (life 10 D6b) the eye's tilt, felt: the last column (older callers without the felt body are zero-padded by body_pad)"),
])
# the import of TILT_I where run_life takes the other widths
s = open('school/run_life.py').read()
import re
m = re.search(r"from livingnet\.net5 import ([^\n]+)", s); assert m, 'no net5 import in run_life'
line = m.group(0)
if 'TILT_I' not in line:
    s = s.replace(line, line.rstrip() + ', TILT_I', 1); ast.parse(s); open('school/run_life.py', 'w').write(s); print('import added:', line[:80])
for path, old, new in [
    ('tests/test_body9.py', 'BODY == 11 + HAND + FEEL and', 'BODY == 11 + HAND + FEEL + 1 and'),
    ('tests/test_energy8.py', 'assert BODY == 23 + HAND and', 'assert BODY == 24 + HAND and'),
    ('tests/test_progress9.py', 'BODY == 29 and', 'BODY == 30 and'),
]:
    patch(path, [(old, new)])
print('D6b patch done')
