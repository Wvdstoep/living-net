"""box_diary.py (2026-12-12): move a self's diary to the box-backed layout (livingnet/diskdiary.py).
Run from living-net, with no run living on this self.
  migrate <old self.pt> <new folder> <box name>  -> <new folder>/self.pt + diary/<key>/dNNN.bin; days older than LOCAL_DAYS are
                                                    stored on the box (living-net/diaries/<box name>/), checked by sha256, removed here
  verify <old self.pt> <new self.pt>              -> every item of the new diary (here, or fetched from the box day by day) equals the old one
The old self and its diary are not changed."""
import sys, os, shutil, hashlib, torch
sys.path.insert(0, '.')
import livingnet.diskdiary as dd

def load(p):
    S = torch.load(p, map_location='cpu', weights_only=False); D = S['diary']; dd.attach(D, p); return S, D

def migrate(old, out, name):
    S, D = load(old); days = [int(x) for x in D['day']]; last = days[-1]; folder = os.path.join(out, 'diary'); os.makedirs(folder, exist_ok=True)
    keys = [k for k in dd.HEAVY if isinstance(D.get(k), dd.SpillList)]
    for k in keys: assert all(e != 'ram' for e in D[k].idx), 'items not on disk'
    new = {k: list(D[k].idx) for k in keys}; box = f'diaries/{name}'; m = {}
    for day in sorted(set(days)):
        seg = 'd%03d' % day; items = [i for i, x in enumerate(days) if x == day]
        for k in keys:
            L = D[k]; todo = [i for i in items if isinstance(L.idx[i], tuple)]
            if not todo: continue
            os.makedirs(os.path.join(folder, k), exist_ok=True); p = os.path.join(folder, k, seg + '.bin')
            with open(p, 'wb') as f:
                for i in todo:
                    e = L.idx[i]; a = L._read(e); a = a.numpy() if torch.is_tensor(a) else a; b = np.ascontiguousarray(a).tobytes()
                    new[k][i] = (seg, f.tell(), len(b), e[2], e[3], e[4]); f.write(b)
                f.flush(); os.fsync(f.fileno())
            if day <= last - dd.LOCAL_DAYS:
                h = dd.sha256(p); dd._box('put', p, f'{box}/{k}')
                if dd._box('sha', f'{box}/{k}/{seg}.bin') != h: raise SystemExit(f'box copy of {k}/{seg} differs: stopped, nothing removed')
                m.setdefault(k, {})[seg] = {'sha': h, 'mb': round(os.path.getsize(p) / 1e6, 1)}; dd._write_manifest(folder, m); os.remove(p)
        print('day', day, 'boxed' if day <= last - dd.LOCAL_DAYS else 'here', flush=True)
    for k in keys:
        D[k].close(); D[k].idx = new[k]; D[k].box = box; D[k].path = None; D[k]._file = None; D[k].folder = folder
    t = os.path.join(out, 'self.pt'); torch.save(S, t + '.part'); os.replace(t + '.part', t); print('saved', t, flush=True)

def verify(old, newp):
    S0, D0 = load(old); S1, D1 = load(newp); days = [int(x) for x in D1['day']]; folder = dd.folder_of(newp); m = dd._manifest(folder)
    assert [int(x) for x in D0['day']] == days
    keys = [k for k in dd.HEAVY if isinstance(D1.get(k), dd.SpillList)]; n = bad = 0
    for day in sorted(set(days)):
        seg = 'd%03d' % day; fetched = []
        for k in keys:
            if seg in m.get(k, {}):
                dst = os.path.join(folder, '_night', k); os.makedirs(dst, exist_ok=True); p = os.path.join(dst, seg + '.bin')
                dd._box('get', f'{D1[k].box}/{k}/{seg}.bin', p); assert dd.sha256(p) == m[k][seg]['sha'], (k, seg); fetched.append(p)
        for k in keys:
            for i in (i for i, x in enumerate(days) if x == day):
                e0, e1 = D0[k].idx[i], D1[k].idx[i]
                if not isinstance(e0, tuple): bad += isinstance(e1, tuple); continue
                a, b = D0[k][i], D1[k][i]; n += 1
                if b is None or type(a) != type(b) or not np.array_equal(np.asarray(a), np.asarray(b)): bad += 1
        for k in keys: D1[k].close()
        for p in fetched: os.remove(p)
        print('day', day, 'checked', flush=True)
    shutil.rmtree(os.path.join(folder, '_night'), ignore_errors=True)
    print(f'VERIFY: {n} items compared, {bad} differ', flush=True)

import numpy as np
if __name__ == '__main__':
    if sys.argv[1] == 'migrate': migrate(*sys.argv[2:5])
    elif sys.argv[1] == 'verify': verify(*sys.argv[2:4])
