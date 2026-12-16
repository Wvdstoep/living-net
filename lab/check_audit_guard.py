"""(audit fixes) 1. real _judge2 on the day-16 copy: (loss, (recall, n, false, nf, who)); 2. fake judge: loss better, false-press 0.2 -> 0.7 -> night undone, why=overpress; 3. fake judge: recall fell -> why=press"""
import sys, random, torch, time; sys.path.insert(0, '/app/workspace/living-net6'); torch.set_num_threads(2)
from livingnet.net5 import LivingNet5
from school.run_life import world_words
net = LivingNet5.load_self(sys.argv[1], steps=2, batch=8, seed=1, V=len(world_words('baby', True)), mouth=2, think=True)
d = net.diary; N = len(d['day']); held = [i for i in range(0, N, 10)][-60:]
t0 = time.time(); print('judge2 real:', net._judge2(held), round(time.time() - t0, 1), 's', flush=True)
from livingnet.diskdiary import night_begin, night_end
for name, seq in (('overpress', [(5.9, (0.5, 40, 0.2, 60, 'own')), (5.5, (0.5, 40, 0.7, 60, 'own'))]), ('press', [(5.9, (0.5, 40, 0.2, 60, 'any')), (5.5, (0.1, 40, 0.2, 60, 'any'))]), ('keep', [(5.9, (0.5, 40, 0.2, 60, 'own')), (5.5, (0.5, 40, 0.3, 60, 'own'))])):
    q = list(seq); net._judge2 = lambda held: q.pop(0); net.rng = random.Random(1)
    avail = night_begin(d, net.rng, log=lambda *a: None); ok = [i for i in range(N) if d['day'][i] in avail] if avail is not None else None
    pick = (lambda: ok[net.rng.randrange(len(ok))]) if ok else (lambda: net.rng.randrange(N))
    w0 = {k: v.clone() for k, v in net.state_dict().items()}
    try: st = net._night({}, net.mem, d, N, pick)
    finally: night_end(d)
    same = all(torch.equal(w0[k], v) for k, v in net.state_dict().items())
    print(name, '->', st['night'], '| weights restored:', same, flush=True)
