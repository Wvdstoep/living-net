"""7B.1 check: the preserved day-52 self of life 7A loads in the 7B code and lives a few moments in a Home7. Read-only on the kept copy.
ulimit -v 6000000. Run from living-net7b with PYTHONPATH=../living-net-eval/pylib."""
import sys, os, json, time, resource
sys.path.insert(0, '/app/workspace/living-net7b')
import torch
from livingnet.net5 import LivingNet5
from livingnet.body_state import Body
from school.homelife import Home7
from school.talk import Talk
from school.run_life import listener, IRW, home_restore, world_words
KEEP = '/app/local/checks/life7a-keep/day52'
t = time.time(); net = LivingNet5.load_self(os.path.join(KEEP, 'self.pt')); net.eval()
print('loaded: age', net.age_days, 'nights', net.nights, 'H', net.H, 'V', net.V, 'diary', len(net.diary['day']), 'rng in save:', 'yes' if hasattr(net, 'rng') else '?', round(time.time() - t, 1), 's', flush=True)
print('body', net.body.feel() if getattr(net, 'body', None) else None)
L = Home7(52, 'gemini', real='test', ir_width=IRW, talk=True); home_restore(L, json.load(open(os.path.join(KEEP, 'home.json')))); L.circumstances(); L.driver = 'self'; L.hour = 10.0
print('house day', L.day, 'toys', {k: L.pos[k] for k in L.w.movable}, flush=True)
tk = Talk(net, L, True, listener('train', 'baby7', True), seed=1)
with torch.no_grad():
    for i in range(6):
        fwd, turn, press = L.cmd; mv, p = L.step(fwd, turn, press); m = L.moment((mv, 0.0, turn, 1.0 if press else 0.0), [('play', 0)] if i == 2 else []); r = tk.moment(m)
        print(i, 'lit', round(m['lit'], 2), 'cmd', r['exe']['cmd'], 'said', r['said'], 'feel', [round(v, 2) for v in r['feel'][:3]], 'ev', {k: v for k, v in r['feelEv'].items() if v}, flush=True)
print('maxrss MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, 'RESTORE-OK')
