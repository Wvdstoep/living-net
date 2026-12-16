"""test_memo10.py (life 10 step D1): the memory per place of what the hand and the ears met.
  1. living: a cell where the hand touches (contact, load) and a cell with a sound fill their rows; a cell only walked through stays empty; the read
     at arrival is in the diary ('memo') and None where nothing is known yet; the recency column grows with the days
  2. the core takes it: _pack/_step run with and without it; a night runs (the memo hidden like a sense) and memo_report gives numbers
  3. save/load keeps the table; a self saved BEFORE the memory (no 'memo', a narrower core input) loads: the memb input starts from zero
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_memo10.py"""
import sys, os, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, MEMO_RAW, BODY
from livingnet.ear import Ear

def main():
    torch.manual_seed(0); random.seed(0); r = random.Random(1)
    net = LivingNet5(8, home=Home(0, 0, 4, 2), seed=1, steps=3, window=6, burn=1, batch=4, carry=True, talk=True, think=False, ears=Ear(d=13, w=16, ch=16)); net.trained = True   # small ears: the sound reaches the core as the ear's vector (d_out 16)
    def body(reach=0.0, contact=0.0, load=0.0, grasp=0.0):
        b = [0.0] * BODY; b[11] = 1.0; b[12] = reach; b[13] = grasp; b[14] = contact; b[15] = load; return b
    C = net.home.n; touch_cell, sound_cell, walk_cell = 0, 1, 2
    reads = []
    for day in range(3):
        net.mem.day = day
        for t in range(60):
            c = r.choice([touch_cell, sound_cell, walk_cell])
            if c == touch_cell: b, snd = body(1.0, 1.0, 0.6, 1.0), None
            elif c == sound_cell: b, snd = body(), (torch.randn(1600) * 0.5)   # a raw clip for the ears
            else: b, snd = body(), None
            net.tick(None, None, None, 12.0, body=b, own=[0.0] * 8, cell=c, sound=snd); net.note(said=False)
            reads.append((day, c, net.diary['memo'][-1]))
        net.new_day()
    m = net.memo
    assert float(m[touch_cell, 0]) > 0.7 and float(m[touch_cell, 1]) > 0.4 and float(m[touch_cell, 2]) > 0.7, m[touch_cell, :6]
    assert float(m[sound_cell, 3]) > 0.7 and float(m[sound_cell, MEMO_RAW:].abs().sum()) > 0 and float(m[touch_cell, 3]) < 0.1, (m[sound_cell, :8], m[touch_cell, 3])
    assert float(net.memo_n[walk_cell]) == 0 and all(x is None for d, c, x in reads if c == walk_cell), 'a cell only walked through stays empty'
    first = [x for d, c, x in reads if c == touch_cell]; assert first[0] is None and first[-1] is not None and len(first[-1]) == net.d_memo, (first[0], first[-1] and len(first[-1]))
    assert any(x is not None and x[5] > 0.3 for d, c, x in reads if c == touch_cell and d == 2), 'how often grows'
    # 2. the night and the report
    st = net.sleep(); rep = st['night'].get('memo'); assert rep and 'n' in rep and rep.get('cells') == 2, rep
    if 'handErr' in rep: assert all(np.isfinite(v) for v in rep['handErr']) and 'gainHand' in rep, rep
    print('memo report', rep)
    # 3. save / load, and an older self without the memory
    d = tempfile.mkdtemp(); p = os.path.join(d, 'self.pt'); net.save_self(p) if hasattr(net, 'save_self') else net.save(p)
    net2 = LivingNet5.load_self(p, talk=True); assert torch.allclose(net2.memo, net.memo) and float(net2.memo_n[touch_cell]) == float(net.memo_n[touch_cell])
    s = torch.load(p, weights_only=False); s.pop('memo'); w = s['weights']['core.weight_ih']; s['weights']['core.weight_ih'] = w[:, :w.shape[1] - (32 + 1)]
    s['weights'] = {k: v for k, v in s['weights'].items() if not k.startswith('memb.')}; torch.save(s, p + '0')
    net3 = LivingNet5.load_self(p + '0', talk=True); assert float(net3.memo_n.sum()) == 0 and net3.core.weight_ih.shape == net.core.weight_ih.shape
    assert torch.allclose(net3.core.weight_ih[:, :w.shape[1] - 33], w[:, :w.shape[1] - 33]) and float(net3.core.weight_ih[:, -33:].abs().sum()) == 0.0, 'an older self: the memb columns start at zero'
    net3.tick(None, None, None, 12.0, body=body(), own=[0.0] * 8, cell=0)
    print('test_memo10 ok: table filled per place, read in the diary, night report', {k: rep[k] for k in rep if k in ('n', 'cells', 'gainHand', 'gainSound')}, 'save/load and the older self fine')

if __name__ == '__main__': main()
