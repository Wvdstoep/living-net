"""quick checks after patch_audit: (1) stereo sign, (2) visible/view_stop, (3) SpillList.truncate, (4) a 97-word self loads without V"""
import sys, math, numpy as np, torch
sys.path.insert(0, '.')
from school.homelife import HomeLife, FOV, CAM_H, H, W, THINGS, ALL_WORDS

L = HomeLife(5, 'baby', ir_width=192)
# (1) stereo: the left eye is at +0.025 m to the left; nearer -> larger shift. The matcher (stereo.py) finds left x at x - d in the right image, d >= 0.
best = []
for k in range(40):
    r0 = int(L.rng.integers(len(L.w.rooms))); x0, y0 = L.w.rooms[r0]['rect'][:2]; L.x, L.y, L.h = x0 + L.rng.uniform(0.4, 3.6), y0 + L.rng.uniform(0.4, 3.6), L.rng.uniform(-math.pi, math.pi)
    ox, oy = -math.sin(L.h) * 0.025, math.cos(L.h) * 0.025
    l, dl = L.render(L.x + ox, L.y + oy, L.h, ir=True, width=192); r, dr = L.render(L.x - ox, L.y - oy, L.h, ir=True, width=192)
    l, r = l.astype(np.float32), r.astype(np.float32)
    errs = []
    for d in range(-23, 24):
        if d >= 0: e = np.abs(l[:, d:] - r[:, :l.shape[1] - d]).mean()
        else: e = np.abs(l[:, :d] - r[:, -d:]).mean()
        errs.append(e)
    best.append(int(np.argmin(errs)) - 23)
best = np.array(best); print('stereo best shift: median', np.median(best), ' positive', (best > 0).sum(), ' zero', (best == 0).sum(), ' negative', (best < 0).sum(), 'of', len(best))
assert (best >= 0).sum() >= 0.9 * len(best), 'stereo still on the wrong side'

# (2) visible: stand in front of each thing at view_stop, facing it -> visible; at 0.5 m facing a 0.6 m bed -> not visible
for t in L.things_now():
    s = L.view_stop(t); a = L.rng.uniform(-math.pi, math.pi)
    L.x, L.y, L.h = t[2] - s * math.cos(a), t[3] - s * math.sin(a), a
    v = L.visible(t); same = L.w.room_of(L.x, L.y) == L.w.room_of(t[2], t[3]); L.x, L.y = t[2] - 0.4 * math.cos(a), t[3] - 0.4 * math.sin(a); v2 = L.visible(t)
    print(f'{t[0]:7s} height {t[5]:.1f} stop {s:.2f} visible@stop {v} (same room {same}) visible@0.4m {v2}')
    assert v or not same
    if t[5] < CAM_H - 0.525 * 0.4: assert not v2

# (3) truncate
from livingnet.diskdiary import SpillList
S = SpillList('image', [np.zeros(2, np.uint8) for _ in range(10)]); S.truncate(6); assert len(S) == 6 and all(i < 6 for i in S.ram), (len(S), list(S.ram))
print('truncate ok', len(S))

# (4) a 97-word self without V
from livingnet.net5 import LivingNet5
net = LivingNet5.load_self('/app/local/runs/life5-test/self.pt', steps=1, batch=2, seed=3, mouth=2, think=True)
print('loaded life5-test self: V', net.out_words.out_features, 'words', len(ALL_WORDS), ALL_WORDS[-3:])
assert net.out_words.out_features == len(ALL_WORDS)
print('ALL CHECKS OK')
