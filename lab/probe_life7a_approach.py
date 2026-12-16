"""the kept life 7A self (day 52) on the approach levels 0-3 of stage 2 (7B curriculum), its own act(): a baseline before any 7B night.
ulimit -v 6000000; run from living-net7b with PYTHONPATH=../living-net-eval/pylib"""
import sys, os, json, time, resource, math
sys.path.insert(0, '/app/workspace/living-net7b')
import numpy as np, torch
from livingnet.net5 import LivingNet5
from livingnet.body_state import Body
from school.homelife import Home7
from school.talk import Talk
from school.run_life import listener, IRW
KEEP = '/app/local/checks/life7a-keep/day52'
net = LivingNet5.load_self(os.path.join(KEEP, 'self.pt')); net.eval(); print('loaded', flush=True)
R = {}
with torch.no_grad():
    for lv in (0, 1, 2, 3):
        wins = closer = 0; n = 12; rng = np.random.default_rng(700 + lv)
        for e in range(n):
            L = Home7(3000 + 31 * lv + e, 'gemini', real='test', ir_width=IRW, talk=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.listening = 0.0; L.lenient = None
            L.family = False; P = L.ladder_place(2, rng=rng, level=lv)
            if P is None: continue
            L.hour = P['hour']; L.lights = [True] * len(L.w.rooms); L.x, L.y, L.h = P['x'], P['y'], P['h']; L.driver = 'self'
            net.body = Body(); net.new_day(); tk = Talk(net, L, True, listener('train', 'baby7', True), explore=0.0, seed=e); tk.voice_explore = 0.0
            tx, ty = P['target'][1:]; d0 = math.hypot(tx - L.x, ty - L.y); mv = (0.0, 0.0, 0.0, 0.0); said = list(P['words']); won = False
            for t in range(P['steps']):
                m = L.moment(mv, said); said = []; r = tk.moment(m); fwd, turn, press = L.cmd
                moved, p = L.step(fwd, turn, False); mv = (moved, 0.0, turn, 0.0)
                if L.ladder_won(2, P): won = True; break
            wins += won; closer += d0 - math.hypot(tx - L.x, ty - L.y)
        R[f'level{lv}'] = {'win': round(wins / n, 3), 'closer_m': round(closer / n, 2)}
        print(lv, L.L2_NAME[lv], R[f'level{lv}'], flush=True)
print(json.dumps(R)); print('maxrss MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, 'APPROACH-PROBE-OK')
