"""compact_diary.py (2026-12-12): rewrite a self's diary .bin files keeping only the items its index knows
(re-lived days after restarts appended copies nobody points to). Nothing it remembers is dropped.
Usage (from living-net, no run living on this self): python3 ../living-net-eval/lab/compact_diary.py <self.pt>
Steps: new files next to the old ones -> every item checked byte for byte -> new self saved -> swap -> old files kept as *.old
(remove them only after the next day has lived on the compacted self)."""
import sys, os, hashlib, torch
sys.path.insert(0, '.')
import livingnet.diskdiary as dd
P = os.path.abspath(sys.argv[1]); folder = dd.folder_of(P)
S = torch.load(P, map_location='cpu', weights_only=False)
def find(o, depth=0):
    if isinstance(o, dict):
        if 'day' in o and any(isinstance(o.get(k), dd.SpillList) for k in dd.HEAVY): return o
        for v in o.values():
            r = find(v, depth + 1) if depth < 4 else None
            if r is not None: return r
D = find(S); dd.attach(D, P); new_idx = {}
for k in dd.HEAVY:
    L = D.get(k)
    if not isinstance(L, dd.SpillList): continue
    old = L.path; tmp = old + '.new'; idx = []; h1 = hashlib.sha1()
    with open(old, 'rb') as fi, open(tmp, 'wb') as fo:
        for e in L.idx:
            if not isinstance(e, tuple): idx.append(e); continue
            off, n, dt, shape, tens = e; fi.seek(off); b = fi.read(n); assert len(b) == n
            idx.append((fo.tell(), n, dt, shape, tens)); fo.write(b); h1.update(b)
        fo.flush(); os.fsync(fo.fileno())
    h2 = hashlib.sha1()
    with open(tmp, 'rb') as f:
        for e in idx:
            if isinstance(e, tuple): f.seek(e[0]); h2.update(f.read(e[1]))
    assert h1.hexdigest() == h2.hexdigest(), k
    new_idx[k] = idx; print(k, 'old %.2f GB -> new %.2f GB, checked' % (os.path.getsize(old) / 1e9, os.path.getsize(tmp) / 1e9), flush=True)
for k, idx in new_idx.items(): D[k].close(); D[k].idx = idx
torch.save(S, P + '.compact')
S2 = torch.load(P + '.compact', map_location='cpu', weights_only=False); D2 = find(S2)
for k in new_idx: assert D2[k].idx == new_idx[k], k
os.replace(P, P + '.old')
for k in new_idx: L = D[k]; os.replace(L.path, L.path + '.old'); os.replace(L.path + '.new', L.path)
os.replace(P + '.compact', P)
S3 = torch.load(P, map_location='cpu', weights_only=False); D3 = find(S3); dd.attach(D3, P)
for k in new_idx:                                  # read some items back through the real loader
    L = D3[k]; n = len(L.idx); [L[i] for i in range(0, n, max(1, n // 50)) if isinstance(L.idx[i], tuple)]; L.close()
print('done: compacted self in place; old files kept as *.old', flush=True)
