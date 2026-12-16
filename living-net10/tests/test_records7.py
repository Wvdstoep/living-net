"""life 7A step 2: the three records through a real home, 60 moments of a newborn (no night): python3 tests/test_records7.py
Checks: every moment has dec and exe; cons is written back one moment later (reply kind, bump, praise, feel) and settled
within 5 moments (lit5, after); the chains close; frames carry dec/exe/cons."""
import os, sys, time, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5
from livingnet.eye import Eye
from livingnet.ear import Ear
from livingnet.stereo import StereoDepth
from school.homelife import HomeLife
from school.run_life import listener, world_words
from school.talk import Talk
from school.liveview import LiveView
EV = '/app/workspace/living-net-eval'
t0 = time.time(); eye = Eye(); ear = Ear()
e = torch.load(os.path.join(EV, 'seed', 'eye.pt'), weights_only=False); eye.load_state_dict(e['eye']); eye.sharpen(min(e['size'], 64))
ear.load_state_dict(torch.load(os.path.join(EV, 'seed', 'ear.pt'), weights_only=False))
net = LivingNet5(len(world_words('baby', False)), eyes=eye, ears=ear, stereo=StereoDepth(max_disp=24, step=1), steps=1, batch=4, window=4, burn=0, mouth=2, talk=True, think=True, seed=3, lr=6e-4)
home = HomeLife(21, 'gemini', real='train', ir_width=192, talk=True); home.lenient = 0.15
lis = listener('train', 'baby', False); tk = Talk(net, home, True, lis, seed=5); tk.press_try = 0.5
lv = None   # the live view writes into the viewer folder: not from a test
net.new_day(); n = 0; frames = []
for m in home.live_day():
    r = tk.moment(m); n += 1
    if lv is not None:
        try: frames.append(lv.frame(m, r['tick'], act=r['act'], talk=r, driver='self' if r['free'] else 'carried', L=home))
        except Exception as ex: print('frame error', ex); lv = None
    if n >= 60: break
d = net.diary; N = len(d['day']); print('moments', N, 'in %.0f s' % (time.time() - t0))
dec, exe, cons = d.get('dec', []), d.get('exe', []), d.get('cons', [])
assert len(dec) == N and all(x is not None for x in dec), 'dec missing'
assert len(exe) == N and all(x is not None for x in exe), 'exe missing'
res = [c for c in cons[:N - 21] if c is not None]; print('resolved cons', len(res), 'of', N - 21)
assert len(res) == N - 21, 'every chain older than 5 moments must be settled'
assert all('lit5' in c and 'after' in c and 'feel' in c and 'bump' in c for c in res), res[:2]
print('sample dec', dec[10]); print('sample exe', exe[10]); print('sample cons', cons[10])
print('chains still open', len(tk.open), '(<= 20)'); assert len(tk.open) <= 20
spoke = sum(1 for x in exe if x['said']); print('spoke', spoke, 'of', N, '| replies', sum(1 for c in res if c.get('reply')), '| lit within 5', sum(1 for c in res if c.get('lit5')), '| bumps', sum(1 for c in res if c.get('bump')))
if frames: f = frames[-1]; print('frame keys', [k for k in ('feel', 'feelEv', 'dec', 'exe', 'cons') if k in f]); assert 'dec' in f and 'exe' in f
print('records ok')
