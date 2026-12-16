"""depth (own two eyes / taught with one eye), the body sense (move + inner ear), actions for any body, devices"""
import sys, os, json, time, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5, voice, pool_depth
from livingnet.bodies import Wheels, Omni, Legs, Head
from livingnet.devices import LabRecorder, body_vector

LAB = os.path.join(os.path.dirname(__file__), '..', '..', 'living-lab')

def test_pool_depth():
    a = np.full((48, 60), 2.0, np.float32); a[:24] = 0; g = pool_depth(a)
    assert g.shape == (8, 8) and np.isnan(g[:4]).all() and np.allclose(g[4:], 2.0)

def test_bodies_turn_the_same_act_into_their_motors():
    act = {'move': [0.3, 0.0, 0.0], 'gaze': [0.0, 0.0]}; w = Wheels().command(act); assert abs(w['left'] - w['right']) < 1e-9 and w['left'] > 0
    w = Wheels().command({'move': [0.0, 0.0, 45.0], 'gaze': [0, 0]}); assert w['right'] > 0 > w['left']                  # turn left: right wheel forward
    assert abs(Wheels().felt(0.2, 0.2, 1.0)[0] - 0.2) < 1e-9
    o = Omni().command({'move': [0.0, 0.2, 0.0], 'gaze': [0, 0]}); assert o['fr'] > 0 > o['fl']                         # sideways
    l = Legs().command({'move': [9.0, 0.0, 999.0], 'gaze': [0, 0]})['gait']; assert l['vx'] == 0.4 and l['yaw_rate_deg'] == 60
    h = Head().command({'move': [0, 0, 0], 'gaze': [1.0, -1.0]}); assert h['pan_deg'] == 45 and h['tilt_deg'] == 30

def test_lab_recorder_moments_read_only():
    if not os.path.isdir(os.path.join(LAB, 'data', 'frames')): return
    rec = LabRecorder(LAB); day = rec.days()[-1]; ms = list(rec.moments(day, size=64))
    assert ms and all(m['eyes'][0].shape[2] == 3 for m in ms)
    n_t = sum('depth' in m['teacher'] for m in ms); n_b = sum(m['balance'] is not None for m in ms); n_c = sum('pose' in m['check'] for m in ms)
    print(f'    lab {day}: moments {len(ms)} · with taught depth {n_t} · with inner ear {n_b} · with AR pose (check only) {n_c}')
    assert body_vector(ms[0]).shape == (11,)

# ---- a toy home with one eye: each room has its own depth layout and its own habits of moving and looking ----
ROOMS = {'kitchen': (1.2, [0.0, 0.0, 30.0], [0.6, 0.2]), 'living': (4.0, [0.5, 0.0, 0.0], [0.0, 0.0]), 'bedroom': (2.5, [0.0, 0.0, -30.0], [-0.6, -0.2])}

def _layout(base, g):
    yy, xx = np.mgrid[0:48, 0:60]; xx, yy = xx / 60, yy / 48
    side = xx if g == 0 else (1 - xx) if g == 2 else 0.3 + 0 * xx                    # each room: walls on its own side
    return (base * (1 + 0.8 * side + 0.5 * yy)).astype(np.float32)

def test_one_eye_learns_depth_and_what_to_do(days=10, out=None):
    torch.manual_seed(0); rng = np.random.default_rng(0); names = list(ROOMS); looks = torch.randn(3, 64)
    net = LivingNet5(3, d_eye=64, steps=30, batch=32, window=3, seed=0); t0 = time.time()
    for day in range(days):
        net.new_day(); net.mem.day = day; r = int(rng.integers(3))
        for t in range(36):
            if rng.random() < 0.15: r = int(rng.integers(3))
            base, move, gaze = ROOMS[names[r]]
            net.tick(looks[r] + 0.3 * torch.randn(64), voices=[], hour=8 + t * 0.3, body=list(np.array(move) * [2, 2, 1 / 30]) + [0] * 7,
                     teacher=_layout(base, r) * rng.uniform(0.95, 1.05), gaze=gaze)
        net.sleep()
    lk = torch.stack([looks[r] + 0.3 * torch.randn(64) for r in range(3) for _ in range(10)]); true = np.stack([pool_depth(_layout(ROOMS[names[r]][0], r)) for r in range(3) for _ in range(10)])
    pred = net.depth_from_look(lk).numpy(); c = float(np.corrcoef(pred.flatten(), true.flatten())[0, 1]); err = float(np.abs(pred - true).mean() / true.mean())
    right = 0
    for r in range(3):
        net.new_day()
        for _ in range(3): net.tick(looks[r] + 0.3 * torch.randn(64), voices=[], hour=12, body=list(np.array(ROOMS[names[r]][1]) * [2, 2, 1 / 30]) + [0] * 7)
        a = net.act(); want = ROOMS[names[r]][1]
        right += int(np.sign(round(a['move'][2] / 10)) == np.sign(want[2]) and (a['move'][0] > 0.15) == (want[0] > 0) and np.sign(round(a['gaze'][0] * 3)) == np.sign(ROOMS[names[r]][2][0]))
    res = {'depthFromOneEyeCorr': round(c, 3), 'depthRelErr': round(err, 3), 'actRightRooms': f'{right}/3', 'nights': net.nights, 'seconds': round(time.time() - t0)}
    print('    ' + json.dumps(res), flush=True)
    if out: json.dump(res, open(out, 'w'), indent=1)
    assert c > 0.8 and right >= 2

if __name__ == '__main__':
    for f in (test_pool_depth, test_bodies_turn_the_same_act_into_their_motors, test_lab_recorder_moments_read_only): f(); print('ok', f.__name__, flush=True)
    if '--slow' in sys.argv: test_one_eye_learns_depth_and_what_to_do(out=os.path.join(os.path.dirname(__file__), 'depth-act-result.json')); print('ok slow', flush=True)
