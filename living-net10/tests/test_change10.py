"""(life 10 D7) the hand's consequence forecast: targets from the diary's change records (its own only, carried moments skipped), the
night trains the head (a 'change' part), the report beats the hand rule on a world where reach+grasp lifts and reach+press opens, the gate
opens after two winning nights, a self saved and loaded keeps the gate, an older self without the head loads with it fresh.
Run: ulimit -v 4000000; PYTHONPATH=../living-net-eval/pylib python3 tests/test_change10.py"""
import sys, os, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home, BODY, change_class, hand_rule, CHANGE_K

def main():
    torch.manual_seed(0); random.seed(0); r = random.Random(2)
    assert change_class([{'by': 'person', 'kind': 'lift'}, {'by': 'self', 'kind': 'stack'}]) == 2 and change_class(None) == 0 and change_class([{'by': 'self', 'kind': 'open'}]) == 3
    assert hand_rule([0, 0, 0, 0, 0, 1, 0.9, 0.9]) == 1 and hand_rule([0, 0, 0, 1, 0, 1, 0.9, 0.1]) == 0 and hand_rule([0.0] * 5) == 0
    net = LivingNet5(8, home=Home(0, 0, 4, 2), seed=1, steps=40, window=6, burn=1, batch=8, carry=True, talk=True, think=False); net.trained = True
    def body(): b = [0.0] * BODY; b[11] = 1.0; return b
    def live(days, start_day):
        for day in range(days):
            prev_cmd = None
            for i in range(400):
                carried = r.random() < 0.15
                reach, grasp, press = (r.random() > 0.5), (r.random() > 0.5), (r.random() > 0.7)
                own = [0.0, 0.0, 0.0, float(press), 0.0, 1.0, 0.9 if reach else 0.1, 0.9 if grasp else 0.1]
                if carried: rec = None
                elif reach and grasp: rec = [{'by': 'self', 'kind': 'lift', 'thing': 'ball'}] if r.random() < 0.9 else None
                elif reach and press: rec = [{'by': 'self', 'kind': 'open', 'thing': 'box'}] if r.random() < 0.9 else None
                elif r.random() < 0.03: rec = [{'by': 'person', 'kind': 'lift', 'thing': 'duck'}]
                else: rec = None
                net.tick(None, None, None, 12.0, body=body(), own=None if carried else own, cell=r.choice([0, 1]))
                net.note(said=False, selfdrive=not carried, change=rec)
            net.new_day()
    live(2, 1)
    # 1. the targets
    d = net.diary; n_t = 0; cls = {}
    for i in range(len(d['day']) - 1):
        t = net._change_target(i)
        if t is None: assert d['own'][i + 1] is None or d['day'][i + 1] != d['day'][i], i; continue
        n_t += 1; cls[t[0]] = cls.get(t[0], 0) + 1; assert len(t[1]) == 8
    print('targets', n_t, {CHANGE_K[k]: v for k, v in cls.items()})
    assert n_t > 500 and cls.get(1, 0) > 50 and cls.get(3, 0) > 20 and cls.get(0, 0) > 200, cls
    # 2. learnable: the head alone, fit on the diary's rows (the state walked once), tells lift and open from the command
    import torch.nn.functional as F
    h = torch.zeros(1, net.H); rows = []
    with torch.no_grad():
        for i in range(len(d['day'])):
            rr = net._rec(i); rr['look'] = None; h, _ = net._step(h, net._pack([rr])); t = net._change_target(i)
            if t is not None: rows.append((h[0].clone(), torch.tensor(t[1]), t[0]))
    Hs = torch.stack([a for a, _, _ in rows]); O = torch.stack([b for _, b, _ in rows]); Y = torch.tensor([c for _, _, c in rows]); opt = torch.optim.Adam(net.out_change.parameters(), 2e-3)
    for step in range(300):
        opt.zero_grad(); lg = net.out_change(torch.cat([Hs, O], 1)); w = 1 + 4 * (Y > 0).float(); loss = (w * F.cross_entropy(lg, Y, reduction='none')).sum() / w.sum(); loss.backward(); opt.step()
    with torch.no_grad(): acc = float((net.out_change(torch.cat([Hs, O], 1)).argmax(1) == Y).float().mean())
    print('head alone: acc', round(acc, 3), 'on', len(rows), 'rows'); assert acc > 0.9, acc
    # 3. the nights: the part is trained, the report (held segments) beats the hand rule, the gate opens after two winning nights and holds
    gates = []
    for night in range(3):
        st = net.sleep(); ng = st.get('night') or {}; parts = ng.get('parts') or {}; cr = ng.get('change'); gates.append(dict(ng.get('changeGate') or {}))
        print('night', night, 'kept', ng.get('kept'), ng.get('why'), 'change part', parts.get('change'), 'report', cr, 'gate', ng.get('changeGate'))
        assert 'change' in parts, parts.keys()
        assert cr and 'error' not in cr and cr['changes'] >= 5 and cr['held'], cr
        assert cr['f1'] > cr['ruleF1'] and cr['acc'] > cr['majority'], ('the fitted head should beat the hand rule and the majority on held segments', cr)
        live(1, 3 + night)
    assert [g.get('open') for g in gates] == [False, True, True] and gates[-1]['streak'] == 3, gates
    assert net.change_plan is True
    # 4. save and load keep the gate; an older self without the head loads with it fresh
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 'self.pt'); net.save_self(p); net2 = LivingNet5.load_self(p)
        assert net2.change_gate.get('open') and net2.change_plan, net2.change_gate
        s = torch.load(p, weights_only=False); sd = s['weights']
        for k in [k for k in sd if k.startswith('out_change.')]: del sd[k]
        s.pop('change', None); p2 = os.path.join(td, 'old.pt'); torch.save(s, p2); net3 = LivingNet5.load_self(p2)
        assert hasattr(net3, 'out_change') and not net3.change_gate.get('open') and net3.change_plan is False, net3.change_gate
    print('test_change10 PASS')

if __name__ == '__main__': main()
