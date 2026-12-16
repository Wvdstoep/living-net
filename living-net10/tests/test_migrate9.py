"""(audit repairs 14 Dec, item 3) a self saved with the old body (11 physical + FEEL felt, no hand, 6 action outputs, 5-wide efference
copy) loads into the life 9 net and keeps every weight: the hand's columns go in at index 11 (the felt body keeps its place), the old
action rows stay, the three hand rows are appended; vocabulary growth on top does not touch the body matrices; an old 22-value body
record is not treated as hand-capable in a mixed replay. Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_migrate9.py"""
import sys, os, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch

def main():
    from livingnet.net5 import LivingNet5, Home, BODY, HAND, FEEL, OWN, NF, body_pad
    from livingnet.body_state import FEEL8
    torch.manual_seed(0); random.seed(0); np.random.seed(0)
    V = 40; H = 64
    net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=6, burn=1, batch=4, carry=True, talk=True, mouth=2, think=True, H=H); net.trained = True
    tmp = tempfile.mkdtemp(dir='/app/local/checks/life9'); path = os.path.join(tmp, 'old.pt')
    net.save_self(path); s = torch.load(path, weights_only=False); w = dict(s['weights'])
    keep = list(range(11)) + list(range(11 + HAND, 11 + HAND + FEEL8))         # the old (8B) body: the hand's 6 fields taken out of the middle, no L at the end
    keep_nf = list(range(7)) + list(range(NF, NF + 7))                           # the old change forecast: 7 feelings at +1 and +4
    w['bemb.weight'] = w['bemb.weight'][:, keep].clone(); w['out_body.weight'] = w['out_body.weight'][keep].clone(); w['out_body.bias'] = w['out_body.bias'][keep].clone()
    w['out_act.weight'] = w['out_act.weight'][:6].clone(); w['out_act.bias'] = w['out_act.bias'][:6].clone()
    w['oemb.weight'] = w['oemb.weight'][:, :5].clone(); w['out_dfeel.0.weight'] = w['out_dfeel.0.weight'][:, :H + 5].clone()
    w['out_dfeel.2.weight'] = w['out_dfeel.2.weight'][keep_nf].clone(); w['out_dfeel.2.bias'] = w['out_dfeel.2.bias'][keep_nf].clone()
    assert w['bemb.weight'].shape == (32, 11 + FEEL8) and w['out_act.weight'].shape == (6, H) and w['out_dfeel.2.weight'].shape == (14, 64)
    s['weights'] = w; torch.save(s, path)
    old_body = np.random.rand(11 + FEEL8).astype(np.float32); own5 = np.random.rand(5).astype(np.float32)
    for grow in (0, 7):                                                      # same vocabulary, and a bigger one on top
        m = LivingNet5.load_self(path, V=V + grow)
        assert m.bemb.weight.shape == (32, BODY) and m.out_act.weight.shape == (9, H) and m.oemb.weight.shape == (32, OWN), (grow, m.bemb.weight.shape)
        with torch.no_grad():
            a = torch.as_tensor(old_body) @ w['bemb.weight'].T + w['bemb.bias']; b = m.bemb(torch.as_tensor(body_pad(old_body)))
            assert torch.allclose(a, b, atol=1e-6), 'body embedding changed'
            assert torch.allclose(m.bemb.weight[:, 11:11 + HAND], torch.zeros(32, HAND)) and float(m.bemb.weight[:, -1].abs().sum()) == 0.0, 'hand / L columns not zero'
            z = torch.randn(64); assert torch.allclose(m.out_dfeel[2](z)[keep_nf], z @ w['out_dfeel.2.weight'].T + w['out_dfeel.2.bias'], atol=1e-5) and m.out_dfeel[2].out_features == 2 * NF, 'change forecast rows changed'
            h = torch.randn(H); ob = m.out_body(h)
            assert torch.allclose(ob[keep], h @ w['out_body.weight'].T + w['out_body.bias'], atol=1e-5), 'body prediction changed'
            assert torch.allclose(ob[11:11 + HAND], torch.zeros(HAND)), 'hand prediction not zero'
            oa = m.out_act(h); assert torch.allclose(oa[:6], h @ w['out_act.weight'].T + w['out_act.bias'], atol=1e-5), 'old action rows changed'
            assert abs(float(oa[6]) - 1.0) < 1e-6 and float(oa[7]) == 0.0 and float(oa[8]) == 0.0, 'hand rows: standing, no reach, no grasp'
            assert torch.allclose(m.oemb(torch.as_tensor(np.concatenate([own5, [0, 0, 0]]).astype(np.float32))), torch.as_tensor(own5) @ w['oemb.weight'].T + w['oemb.bias'], atol=1e-6)
            if grow: assert torch.allclose(m.wemb.weight[:V], w['wemb.weight']) and m.out_words.weight.shape[0] == V + grow
    # a mixed replay: the old 22-value record is not hand-capable, the new 28-value one is
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'livingnet', 'net5.py')).read()
    assert 'len(v) >= 11 + HAND' not in src and src.count('len(v) >= BODY') >= 3, 'raw records must be tested against the full body'
    assert len(body_pad(old_body)) == BODY and len(old_body) < BODY
    import shutil; shutil.rmtree(tmp)
    print('test_migrate9 ok: old body migrated by field name, vocabulary growth left it alone')

if __name__ == '__main__': main()
