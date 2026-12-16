"""Read-only check of one day's diary files against the index in a saved self.
Usage: python3 check_day_file.py <self.pt> <day>
For every item the save points to in that day's file: inside the file, not all zero, finite numbers.
Also: zero-filled 4 KB blocks in the file, and bytes past what the index knows."""
import sys, os, numpy as np, torch
sys.path.insert(0, '/app/workspace/living-net')
from livingnet.diskdiary import SpillList

p, day = sys.argv[1], int(sys.argv[2])
seg = 'd%03d' % day
s = torch.load(p, map_location='cpu', weights_only=False)
found = {}
def walk(o, depth=0):
    if isinstance(o, SpillList): found[o.key] = o; return
    if depth > 4: return
    if isinstance(o, dict): [walk(v, depth + 1) for v in o.values()]
    elif isinstance(o, (list, tuple)) and len(o) < 50: [walk(v, depth + 1) for v in o]
walk(s)
folder = os.path.join(os.path.dirname(p), 'diary')
print('diary keys in save:', sorted(found))
bad_total = 0
for key, sl in sorted(found.items()):
    f = os.path.join(folder, key, seg + '.bin')
    ents = [(i, e) for i, e in enumerate(sl.idx) if isinstance(e, tuple) and len(e) == 6 and e[0] == seg]
    if not ents:
        print(key, seg, 'no items point here', '(file exists)' if os.path.exists(f) else ''); continue
    size = os.path.getsize(f) if os.path.exists(f) else -1
    known = max(e[1] + e[2] for _, e in ents)
    bad = []; zero_items = 0; nonfinite = 0
    with open(f, 'rb') as fh:
        for i, (seg_, off, n, dt, shape, tens) in ents:
            if off + n > size: bad.append((i, 'past end')); continue
            fh.seek(off); b = fh.read(n)
            a = np.frombuffer(b, dtype=np.dtype(dt))
            if n >= 64 and not a.any(): zero_items += 1; bad.append((i, 'all zero'))
            if a.dtype.kind == 'f' and not np.isfinite(a).all(): nonfinite += 1; bad.append((i, 'not finite'))
        # zero 4 KB blocks inside the known part
        fh.seek(0); zb = 0; blocks = 0
        while fh.tell() < known:
            b = fh.read(min(4096, known - fh.tell())); blocks += 1
            if len(b) == 4096 and not any(b): zb += 1
    bad_total += len(bad)
    print(key, seg, 'items', len(ents), 'file MB %.1f' % (size / 1e6), 'index knows MB %.1f' % (known / 1e6),
          'bad', len(bad), 'all-zero items', zero_items, 'non-finite', nonfinite, 'zero 4K blocks', zb, 'of', blocks)
    if bad: print('  first bad:', bad[:5])
print('RESULT', 'OK' if bad_total == 0 else 'DAMAGED (%d items)' % bad_total)
