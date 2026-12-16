"""do two eyes teach themselves depth (no labels)? correlation of its disparity with the true one, untrained vs learned"""
import sys, os, json, time, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.stereo import StereoDepth, learn_step
from school import stereoworld as sw

def corr(m, test):
    L, R, D = test
    with torch.no_grad(): P = m(L, R)
    p, t = P[..., 32:].flatten().numpy(), D[..., 32:].flatten().numpy()          # the left edge has no match in the right eye
    return float(np.corrcoef(p, t)[0, 1]) if p.std() > 1e-6 else 0.0, float(np.abs(p - t).mean())

if __name__ == '__main__':
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 400; torch.manual_seed(0); rng = np.random.default_rng(0)
    m = StereoDepth(); opt = torch.optim.Adam(m.parameters(), 1e-3); test = sw.batch(np.random.default_rng(99), 32)
    c, e = corr(m, test); res = {'untrainedCorr': round(c, 3), 'untrainedErrPx': round(e, 2)}; print(res, flush=True); t0 = time.time()
    for i in range(steps):
        L, R, _ = sw.batch(rng, 16); l = learn_step(m, opt, L, R)
        if (i + 1) % 100 == 0: c, e = corr(m, test); print(i + 1, 'loss', round(l, 4), 'corr', round(c, 3), 'errPx', round(e, 2), round(time.time() - t0), 's', flush=True)
    c, e = corr(m, test); res.update({'learnedCorr': round(c, 3), 'learnedErrPx': round(e, 2), 'steps': steps}); print(json.dumps(res), flush=True)
    torch.save(m.state_dict(), os.path.join(os.path.dirname(__file__), 'stereo-toy.pt'))
