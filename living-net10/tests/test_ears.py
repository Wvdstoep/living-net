"""the network's own ears on raw sound (living-net/livingnet/ear.py inside N5)"""
import sys, os, time, json, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.ear import Ear, cues, _wave
from livingnet.net5 import LivingNet5, voice
from school import soundworld as sw

def test_inner_ear_cues():
    x = sw.make('kettle', np.random.default_rng(0))
    lv = [float(cues(_wave(sw.at(x, d)))[0]) for d in (1, 2, 4)]
    assert all(abs((a - b) * 20 - 6) < 0.5 for a, b in zip(lv, lv[1:]))              # 6 dB quieter each time the distance doubles
    left, right = cues(_wave(sw.at(x, 1, -1))), cues(_wave(sw.at(x, 1, 1)))
    assert left[1] > 0 > right[1] and left[2] > 0 > right[2]                          # louder and earlier in the near ear

def test_ear_any_length_mono_or_two_ears():
    e = Ear(); r = np.random.default_rng(1)
    v = e([sw.make('dog', r, 0.3), sw.at(sw.make('tap', r, 1.2), 2, 0.5), sw.make('phone', r, 0.7)]); assert v.shape == (3, e.d_out)

def test_what_is_heard_does_not_change_with_distance():
    e = Ear(); x = sw.make('voice', np.random.default_rng(2))
    with torch.no_grad(): a, b = e([sw.at(x, 1)]), e([sw.at(x, 4)])
    assert torch.allclose(a[0, :e.d], b[0, :e.d], atol=1e-3) and a[0, e.d] > b[0, e.d]   # WHAT stays, HOW LOUD drops

# ---- a toy home: each thing has a look, a name and a sound; the network must learn them TOGETHER ----
THINGS = ['kettle', 'fridge', 'dog', 'tap', 'phone', 'tv']

def _home(seed=0, d=64):
    g = torch.Generator().manual_seed(seed); looks = torch.randn(len(THINGS), d, generator=g); return looks

def _live(net, looks, rng, days, ticks=30, said=0.5, sec=0.5):
    for day in range(days):
        net.new_day(); net.mem.day = day
        for t in range(ticks):
            k = int(rng.integers(len(THINGS))); look = looks[k] + 0.3 * torch.randn(looks.shape[1])
            snd = sw.at(sw.make(THINGS[k], rng, sec), rng.uniform(0.5, 3), rng.uniform(-1, 1))
            net.tick(look, voices=[voice([k], loud=1.0)] if rng.random() < said else [], hour=8 + t * 0.4, sound=snd)
        net.sleep()

def test_hears_what_it_is_and_what_it_looks_like(days=14, out=None):
    torch.manual_seed(0); rng = np.random.default_rng(0); looks = _home()
    net = LivingNet5(len(THINGS), d_eye=64, ears=Ear(), steps=20, batch=16, window=2, seed=0)
    w0 = net.ears.fb.weight.detach().clone(); t0 = time.time()
    _live(net, looks, rng, days)
    tr = np.random.default_rng(123); K = [int(tr.integers(len(THINGS))) for _ in range(120)]
    snds = [sw.at(sw.make(THINGS[k], tr, 0.5), tr.uniform(0.5, 3), tr.uniform(-1, 1)) for k in K]
    words, expect = net.from_sound(snds)
    name_acc = float((words.argmax(1) == torch.tensor(K)).float().mean())
    sim = torch.nn.functional.normalize(expect, dim=1) @ torch.nn.functional.normalize(looks, dim=1).T
    look_acc = float((sim.argmax(1) == torch.tensor(K)).float().mean())
    moved = float((net.ears.fb.weight - w0).abs().mean() / w0.abs().mean())
    res = {'days': days, 'nameFromSoundOnly': round(name_acc, 3), 'lookFromSoundOnly': round(look_acc, 3), 'chance': round(1 / len(THINGS), 3),
           'earWeightsMoved': round(moved, 3), 'nights': net.nights, 'seconds': round(time.time() - t0)}
    print(json.dumps(res), flush=True)
    if out: json.dump(res, open(out, 'w'), indent=1)
    assert name_acc > 0.6 and look_acc > 0.6 and moved > 0.01
    p = '/tmp/ln5-ears-self.pt' if os.access('/tmp', os.W_OK) else 'ln5-ears-self.pt'
    net.save_self(p); back = LivingNet5.load_self(p, steps=20, batch=16, window=2)
    assert torch.allclose(back.from_sound(snds[:5])[0], words[:5], atol=1e-4); os.remove(p)

if __name__ == '__main__':
    fast = [test_inner_ear_cues, test_ear_any_length_mono_or_two_ears, test_what_is_heard_does_not_change_with_distance]
    for f in fast: f(); print('ok', f.__name__, flush=True)
    if '--slow' in sys.argv: test_hears_what_it_is_and_what_it_looks_like(out=os.path.join(os.path.dirname(__file__), 'ears-result.json')); print('ok slow', flush=True)
