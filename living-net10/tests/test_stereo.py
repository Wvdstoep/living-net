"""two eyes: the born comparison already sees depth; learning cleans it; any device's two images become the depth sense"""
import sys, os, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.stereo import StereoDepth, depth_sense, learn_step
from school import stereoworld as sw

def _corr(m, L, R, D):
    with torch.no_grad(): P = m(L, R)
    return float(np.corrcoef(P[..., 32:].flatten(), D[..., 32:].flatten())[0, 1])

def test_born_comparison_sees_depth_and_learning_improves_it():
    torch.manual_seed(0); m = StereoDepth(); opt = torch.optim.Adam(m.parameters(), 1e-3)
    test = sw.batch(np.random.default_rng(99), 16); c0 = _corr(m, *test); rng = np.random.default_rng(0)
    for _ in range(40): L, R, _ = sw.batch(rng, 16); learn_step(m, opt, L, R)
    c1 = _corr(m, *test); print(f'    nearness vs true depth on unseen scenes: born {c0:.2f} -> after 40 steps {c1:.2f}')
    assert c0 > 0.6 and c1 > c0

def test_a_device_moment_with_two_eyes_gives_the_depth_sense():
    L, R, D = sw.scene(np.random.default_rng(3)); m = StereoDepth()
    g = depth_sense(m, {'eyes': [(L * 255).astype(np.uint8), (R * 255).astype(np.uint8)]}); assert g.shape == (64,) and np.isfinite(g).all()
    assert depth_sense(m, {'eyes': [(L * 255).astype(np.uint8)]}) is None                 # one eye: no stereo depth

if __name__ == '__main__':
    for f in (test_born_comparison_sees_depth_and_learning_improves_it, test_a_device_moment_with_two_eyes_gives_the_depth_sense): f(); print('ok', f.__name__, flush=True)
