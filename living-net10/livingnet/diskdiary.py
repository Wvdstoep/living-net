"""
diskdiary.py — the diary's raw senses (infrared of both eyes, sound, images) live on disk; only the last few days stay in memory.

Why (2026-12-11): the diary grew ~100 MB a day and every save copied it 2-3 times in memory (torch.save pickles non-tensors
into one in-memory buffer); at day 16 one process reached the 10 GB ceiling. Now:
  - every raw item is written once to an append-only file per stream (<self dir>/diary/<key>.bin) when the day is saved
  - memory keeps only the items of the last KEEP days; older ones are read back from disk when the night replays them
  - a save writes only the small part (weights, memory, the light diary, the index of what is on disk): no second copy
  - the .bin files are only appended to; a save that is cut off leaves extra bytes past the index the good self knows: harmless
Box-backed (2026-12-12, the user's choice): items are written per day (<self dir>/diary/<key>/dNNN.bin). The last LOCAL_DAYS days stay here;
older day files go to the Storage Box shelf (living-net/diaries/<name>/<key>/, only through box/box.sh: stored, checked by sha256, then
removed here; boxed.json lists them). Each night fetches a few random old days back into diary/_night/ (night_begin), replays them with
the local days and deletes them again (night_end). If the box cannot be reached the night uses the local days only.
A SpillList behaves like a list (append, index, len, iterate, +=), so the rest of the code does not change.
"""
import os, shutil, json, hashlib, subprocess, numpy as np, torch

HEAVY = ('ir', 'ir2', 'sound', 'image', 'memo')   # the raw senses (98% of the diary); (life 10 D1) memo: the place memory read each moment (float16, ~200 numbers)
KEEP = 3                                         # days kept in memory as well (today and the nights right after it read these most)
LOCAL_DAYS = 7                                   # day files kept in the workspace; older ones live on the box
NIGHT_MB, NIGHT_DAYS = 900, 10                  # (life 8) a wider window: 10 old days a night                    # each night fetches random old days back, up to this much
EV = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval'))   # box/box.sh runs from here


class SpillList:
    """a list whose old items are on disk. items: numpy arrays, torch tensors, or None."""
    def __init__(self, key, items=()):
        self.key, self.path = key, None
        self.idx = []            # per item: None (no item), 'ram', (offset, nbytes, dtype, shape, is_tensor) in the old one-file layout,
                                 # or (day file 'dNNN', offset, nbytes, dtype, shape, is_tensor) in the per-day layout
        self.ram = {}            # item number -> the item, for items not yet on disk or still kept
        self._fh = None; self._fhs = {}; self.folder = None; self.box = None
        for x in items: self.append(x)

    # ---- list behaviour
    def __len__(self): return len(self.idx)
    def append(self, x):
        self.idx.append(None)
        if x is not None: self.ram[len(self.idx) - 1] = x; self.idx[-1] = 'ram'
    def __iadd__(self, more):
        for x in more: self.append(x)
        return self
    def __setitem__(self, i, x):
        i = i % len(self.idx); self.idx[i] = None; self.ram.pop(i, None)
        if x is not None: self.ram[i] = x; self.idx[i] = 'ram'
    def __iter__(self):
        for i in range(len(self.idx)): yield self[i]
    def __getitem__(self, i):
        if isinstance(i, slice): return [self[j] for j in range(*i.indices(len(self.idx)))]
        if i < 0: i += len(self.idx)
        e = self.idx[i]
        if e is None: return None
        if i in self.ram: return self.ram[i]
        return self._read(e)

    # ---- disk
    def _read(self, e):
        if len(e) == 6:                                          # per-day layout: here, or fetched for tonight; else (on the box only) None
            seg, off, n, dt, shape, tens = e; fh = self._seg(seg)
            if fh is None: return None
        else:
            off, n, dt, shape, tens = e
            if self._fh is None: self._fh = open(self.path, 'rb')
            fh = self._fh
        fh.seek(off); a = np.frombuffer(fh.read(n), dtype=np.dtype(dt)).reshape(shape).copy()
        return torch.from_numpy(a) if tens else a

    def _seg(self, seg):
        if seg in self._fhs: return self._fhs[seg]
        for p in (os.path.join(self.folder, self.key, seg + '.bin'), os.path.join(self.folder, '_night', self.key, seg + '.bin')):
            if os.path.exists(p):
                if len(self._fhs) > 64: self.close()
                self._fhs[seg] = open(p, 'rb'); return self._fhs[seg]
        return None
    def has(self, i):
        """is item i readable now (in memory, here, or fetched for tonight)?"""
        e = self.idx[i]
        return e is None or e == 'ram' or len(e) == 5 or i in self.ram or self._seg(e[0]) is not None

    def flush(self, folder, days=None):
        """write every item that is only in memory: with days (the diary's day of each item) into <folder>/<key>/dNNN.bin (append only),
        without (an old self) to the end of <folder>/<key>.bin as before"""
        os.makedirs(folder, exist_ok=True); self.folder = folder
        if days is not None:
            todo = [i for i, e in enumerate(self.idx) if e == 'ram']; by = {}
            for i in todo: by.setdefault('d%03d' % int(days[i]), []).append(i)
            for seg, items in by.items():
                os.makedirs(os.path.join(folder, self.key), exist_ok=True); p = os.path.join(folder, self.key, seg + '.bin')
                fh = self._fhs.pop(seg, None)
                if fh is not None: fh.close()
                with open(p, 'ab') as f:
                    off = f.tell()
                    for i in items:
                        x = self.ram[i]; tens = torch.is_tensor(x); a = np.ascontiguousarray(x.numpy() if tens else np.asarray(x))
                        b = a.tobytes(); f.write(b); self.idx[i] = (seg, off, len(b), a.dtype.str, tuple(a.shape), tens); off += len(b)
                    f.flush(); os.fsync(f.fileno())
            self.close(); return
        path = os.path.join(folder, self.key + '.bin')
        if self.path != path and self.path is not None:          # a self saved somewhere else: its disk file goes along (a file copy, the offsets stay)
            self.close()
            if os.path.exists(self.path) and not os.path.exists(path): shutil.copyfile(self.path, path)
        todo = [i for i, e in enumerate(self.idx) if e == 'ram']
        if todo:
            with open(path, 'ab') as f:
                off = f.tell()
                for i in todo:
                    x = self.ram[i]; tens = torch.is_tensor(x); a = np.ascontiguousarray(x.numpy() if tens else np.asarray(x))
                    b = a.tobytes(); f.write(b); self.idx[i] = (off, len(b), a.dtype.str, tuple(a.shape), tens); off += len(b)
                f.flush(); os.fsync(f.fileno())
        if self.path != path: self.close()
        self.path = path

    def truncate(self, n):
        """(2026-12-12) forget every item from n on (the tests' moments, never saved)"""
        del self.idx[n:]
        for i in [i for i in self.ram if i >= n]: del self.ram[i]

    def evict(self, keep_from):
        """drop from memory the items (already on disk) before item number keep_from"""
        for i in [i for i in self.ram if i < keep_from and isinstance(self.idx[i], tuple)]: del self.ram[i]

    def close(self):
        if self._fh is not None: self._fh.close(); self._fh = None
        for f in self._fhs.values(): f.close()
        self._fhs = {}
    def per_day(self): return any(isinstance(e, tuple) and len(e) == 6 for e in self.idx)

    # ---- saving: only the index (the items are on disk)
    def __getstate__(self):
        assert all(e != 'ram' for e in self.idx), 'flush before saving'
        return {'key': self.key, 'idx': self.idx, 'file': os.path.basename(self.path) if self.path else None, 'box': self.box}
    def __setstate__(self, s):
        self.key, self.idx, self.ram, self._fh, self.path = s['key'], s['idx'], {}, None, None
        self._file = s['file']; self._fhs = {}; self.folder = None; self.box = s.get('box')
    def attach(self, folder):
        self.folder = folder
        if getattr(self, '_file', None): self.path = os.path.join(folder, self._file)


def folder_of(self_path):
    return os.path.join(os.path.dirname(os.path.abspath(self_path)), 'diary')


def to_disk(diary, self_path, keep_days=KEEP):
    """before a save: every raw item onto disk (next to the self), then keep in memory only the last keep_days days"""
    folder = folder_of(self_path); day = diary['day']; first_kept = None
    if day:
        last = day[-1]; first_kept = next((i for i, d in enumerate(day) if d > last - keep_days), len(day))
    box = os.environ.get('DIARY_BOX')                                   # (2026-12-12) a new life: box-backed per-day files from its first save
    for k in HEAVY:
        if k not in diary: continue
        if not isinstance(diary[k], SpillList): diary[k] = SpillList(k, diary[k])
        if box and diary[k].box is None and not any(isinstance(e, tuple) for e in diary[k].idx): diary[k].box = box
    for k in HEAVY:
        if k not in diary: continue
        diary[k].flush(folder, day if boxed(diary) else None)
        if first_kept is not None: diary[k].evict(first_kept)


def attach(diary, self_path):
    """after a load: the on-disk items are found next to the self"""
    folder = folder_of(self_path); box = os.environ.get('DIARY_BOX'); m = None
    for k in HEAVY:
        if isinstance(diary.get(k), SpillList):
            diary[k].attach(folder)
            if box and diary[k].box and diary[k].box != box:               # (8B step 0) a branch gets its own shelf: the days it inherited stay where they are (read only, named per day
                m = _manifest(folder) if m is None else m                  #  in boxed.json), its own new days go to DIARY_BOX
                for seg, e in m.get(k, {}).items(): e.setdefault('box', diary[k].box)
                diary[k].box = box
    if m is not None: _write_manifest(folder, m); print(f'diary: this copy stores its new days on {box}; the inherited days stay on their shelf', flush=True)


# ------------------------------------------------------------------ the box: older days live on the shelf
def boxed(diary):
    """is this diary box-backed (per-day files)? set once by lab/box_diary.py"""
    return any(isinstance(diary.get(k), SpillList) and diary[k].box for k in HEAVY)

def _box(*args, timeout=600):
    r = subprocess.run(['sh', 'box/box.sh', *args], cwd=EV, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0: raise OSError(f'box {args[0]}: {r.stderr.strip()[-200:]}')
    return r.stdout.strip()

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def _manifest(folder):
    try: return json.load(open(os.path.join(folder, 'boxed.json')))
    except (OSError, ValueError): return {}

def _write_manifest(folder, m):
    t = os.path.join(folder, 'boxed.json.tmp'); json.dump(m, open(t, 'w'), indent=0); os.replace(t, os.path.join(folder, 'boxed.json'))

def offload(diary, self_path, local_days=LOCAL_DAYS, log=print):
    """day files older than local_days go to the box: stored, checked (sha256 there = here), then removed here.
    A day file nothing points to any more (old stereo pairs that forget() let go) is only removed. Returns MB moved."""
    if not boxed(diary) or not diary['day'] or os.environ.get('DIARY_NO_OFFLOAD'): return 0     # (a trial copy never moves days to the box)
    folder = folder_of(self_path); last = int(diary['day'][-1]); m = _manifest(folder); moved = 0
    for k in HEAVY:
        L = diary.get(k)
        if not isinstance(L, SpillList) or not L.box: continue
        used = {e[0] for e in L.idx if isinstance(e, tuple) and len(e) == 6}; kd = os.path.join(folder, k)
        if not os.path.isdir(kd): continue
        for f in sorted(os.listdir(kd)):
            if not (f.startswith('d') and f.endswith('.bin')) or int(f[1:4]) > last - local_days: continue
            seg, p = f[:-4], os.path.join(kd, f); L.close()
            if seg not in used: os.remove(p); continue
            h = sha256(p); _box('put', p, f'{L.box}/{k}')
            if _box('sha', f'{L.box}/{k}/{f}') != h: raise OSError(f'box copy of {k}/{f} differs: kept here')
            m.setdefault(k, {})[seg] = {'sha': h, 'mb': round(os.path.getsize(p) / 1e6, 1)}; _write_manifest(folder, m)
            moved += os.path.getsize(p); os.remove(p)
    if moved: log(f'diary: {moved / 1e6:.0f} MB of older days stored on the box and checked')
    return moved / 1e6

def night_begin(diary, rng, self_path=None, mb=NIGHT_MB, max_days=NIGHT_DAYS, log=print):
    """before a night: fetch a few random old days from the box into diary/_night/. Returns the set of days the night can replay
    (None: everything is here, an old-style diary)."""
    if not boxed(diary) or not diary['day']: return None
    L0 = next(diary[k] for k in HEAVY if isinstance(diary.get(k), SpillList) and diary[k].box); folder = L0.folder; m = _manifest(folder)
    on_box = sorted({int(seg[1:]) for k in m for seg in m[k]} - set(_skip(folder))); here = sorted(set(int(x) for x in diary['day']) - set(on_box))
    order = on_box[:]; rng.shuffle(order); got, used = [], 0.0
    for d in order:
        if len(got) >= max_days or used >= mb: break
        seg = 'd%03d' % d; ok = True
        for k in m:
            if seg not in m[k]: continue
            dst = os.path.join(folder, '_night', k); os.makedirs(dst, exist_ok=True); p = os.path.join(dst, seg + '.bin')
            try:
                _box('get', f"{m[k][seg].get('box', diary[k].box)}/{k}/{seg}.bin", p, timeout=300)   # (8B) inherited days: their own shelf
                if sha256(p) != m[k][seg]['sha']: raise OSError('sha differs')
                used += m[k][seg]['mb']
            except Exception as ex:
                ok = False; log(f'diary: could not fetch {k}/{seg} ({ex}); this night goes on without that day')
                if os.path.exists(p): os.remove(p)
        if ok: got.append(d)
    for k in HEAVY:
        if isinstance(diary.get(k), SpillList): diary[k].close()
    skip = set(_skip(folder)); here = [d for d in here if d not in skip]
    log(f'diary: night replays the {len(here)} days here and {len(got)} old days from the box {got} ({used:.0f} MB)' + (f', never days {sorted(skip)}' if skip else ''))
    return (set(here) | set(got)) - skip

def _skip(folder):
    """days not to trust (diary/skip.json): e.g. day 41 of life 4 after the volume's write errors of 2026-12-12"""
    try: return [int(x) for x in json.load(open(os.path.join(folder, 'skip.json')))]
    except Exception: return []


def save_to_box(self_path, day, every=5, log=print):
    """every 5th day a copy of the self goes to the box (saves/<life>/self-dayNNN.pt), checked; /app/local has no backup"""
    if day % every or os.environ.get('DIARY_NO_OFFLOAD'): return
    name = os.path.basename(os.path.dirname(os.path.realpath(self_path)))
    life = {'1-life': 'life4'}.get(name, name); tmp = os.path.join(os.path.dirname(self_path), f'self-day{day:03d}.pt')
    shutil.copyfile(self_path, tmp)
    try:
        h = sha256(tmp); _box('mkdir', f'saves/{life}'); _box('put', tmp, f'saves/{life}', timeout=900)
        if _box('sha', f'saves/{life}/self-day{day:03d}.pt') != h: raise OSError('box copy differs')
        log(f'self of day {day} stored on the box (saves/{life}) and checked')
    finally: os.remove(tmp)


def night_end(diary):
    """after a night: the fetched days are removed again (they stay on the box)"""
    if not boxed(diary): return
    for k in HEAVY:
        if isinstance(diary.get(k), SpillList): diary[k].close()
    L0 = next(diary[k] for k in HEAVY if isinstance(diary.get(k), SpillList) and diary[k].box)
    shutil.rmtree(os.path.join(L0.folder, '_night'), ignore_errors=True)


def rss_mb():
    """this process's memory now (MB) and its highest so far"""
    now = 0
    try:
        for line in open('/proc/self/status'):
            if line.startswith('VmRSS:'): now = int(line.split()[1]) // 1024
            if line.startswith('VmHWM:'): peak = int(line.split()[1]) // 1024
    except OSError: peak = 0
    return now, peak
