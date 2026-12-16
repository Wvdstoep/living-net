"""own eye: acuity grows by itself; looks are taken the way a person looks, not 30 frames a second"""
import sys, os, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.eye import Eye, learn_step
from livingnet.looks import Acuity, LookSampler

def test_eye_any_size_same_grid():
    e = Eye(); img = (np.random.rand(2, 200, 160, 3) * 255).astype(np.uint8)
    for s in (32, 48, 64, 96, 128):
        e.sharpen(s); assert e.see(img).shape == (2, 64, 256)

def test_acuity_grows_on_plateau_only():
    a = Acuity(window=50, min_steps=100)
    for i in range(400): a.step(10 + 100 * np.exp(-i / 30))              # still improving fast at first ...
    assert a.level >= 1                                                 # ... then flat: sharper
    b = Acuity(window=50, min_steps=100)
    for i in range(400): b.step(100 - 0.2 * i)                          # steadily improving: stays
    assert b.level == 0

def test_learning_survives_sharpening():
    torch.manual_seed(0); e = Eye(); opt = torch.optim.AdamW(e.parameters(), 1e-3); g = torch.Generator().manual_seed(0)
    img = (np.random.rand(16, 96, 96, 3) * 255).astype(np.uint8)
    e.sharpen(32); l1 = learn_step(e, opt, img, g)[0]; e.sharpen(64); l2 = learn_step(e, opt, img, g)[0]
    assert np.isfinite(l1) and np.isfinite(l2)

def _frame(t, mover):
    img = np.full((120, 160, 3), 90, np.uint8); img[20:50, 20:60] = (200, 40, 40)          # a still red thing
    if mover: x = int(10 + 40 * t) % 140; img[80:100, x:x + 20] = 255                          # something moving
    return img

def test_looks_like_a_person():
    s = LookSampler(); looks = [l for i in range(300) if (l := s.offer(i / 30, _frame(i / 30, mover=True)))]
    assert 20 <= len(looks) <= 31                                       # 10 s of 30 fps: about 3 looks a second, not 300
    assert looks[0]['fovea'].shape == (128, 128, 3) and looks[0]['periphery'].shape == (64, 64, 3)
    q = LookSampler(); still = [l for i in range(300) if (l := q.offer(i / 30, _frame(0, mover=False)))]
    assert len(still) <= 11                                             # nothing changes: about one look a second
    fx = [l['fix'] for l in still[1:]]; assert all(a != b for a, b in zip(fx, fx[1:]))   # never twice the same spot in a row
    moving = [l for l in looks if l['why'] == 'change']; assert moving and np.mean([l['fix'][1] for l in moving]) > 0.6   # eyes go to what moves

if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok', k)
