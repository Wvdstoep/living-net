"""born_self.py (science package, 16 Dec 2026): a NEWBORN self, built exactly as school/run_life.py builds one at birth with life 10's
arguments (the seeded eye and ear of seed/, --big: core 512 with the wide ear, the seeded voice decoder; sound-only input; the language readout on), saved
without a single lived day. It is the 'untrained' control for the battery: what the test scores look like before any life.
Usage (from living-net10): PYTHONPATH=../living-net-eval/pylib python3 ../living-net-eval/lab/science/born_self.py --out DIR/self.pt [--seed 1]
The arguments mirror life 10's launch line (lab/birth10, BUILDLOG 16 Dec 00:41): --steps 96 --window 10 --burn 2 --blind 0.3 --talk --voice2
--think --lr 0.0006 --sound_only --world baby9 --family."""
import sys, os, argparse
CODE = os.environ.get('LIVING_CODE', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'living-net10')))
sys.path.insert(0, CODE)
ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--voice_seed', default=os.path.join(CODE, '..', 'living-net-eval', 'seed', 'voice.pt')); ap.add_argument('--steps', type=int, default=96)
ap.add_argument('--init_eye', default=os.path.join(CODE, '..', 'living-net-eval', 'seed', 'eye.pt')); ap.add_argument('--init_ear', default=os.path.join(CODE, '..', 'living-net-eval', 'seed', 'ear.pt')); ap.add_argument('--big', type=int, default=1)
ap.add_argument('--window', type=int, default=10); ap.add_argument('--burn', type=int, default=2); ap.add_argument('--blind', type=float, default=0.3); ap.add_argument('--lr', type=float, default=6e-4)
a = ap.parse_args()
import torch, numpy as np
torch.manual_seed(a.seed); np.random.seed(a.seed)
from livingnet.net5 import LivingNet5
from livingnet.eye import Eye
from livingnet.ear import Ear
from livingnet.stereo import StereoDepth
from livingnet.looks import Acuity
from school.run_life import world_words
eye, ear = Eye(), Ear()
e = torch.load(a.init_eye, weights_only=False); eye.load_state_dict(e['eye']); eye.sharpen(min(e['size'], 64))   # the seeded eye (seed_senses.py), as the controller passes --init_eye at a fresh birth
ear.load_state_dict(torch.load(a.init_ear, weights_only=False))                                                   # the seeded ear (--init_ear)
if a.big:                                                                                                          # --big: born at the grown size (core 512, a second wider ear beside the seeded one)
    from livingnet.ear import WideEar; ear = WideEar(ear, Ear(d=128, w=96, ch=256))
net = LivingNet5(len(world_words('baby9', True)), eyes=eye, ears=ear, stereo=StereoDepth(max_disp=24, step=1), steps=a.steps, batch=16, window=a.window, burn=a.burn, blind=a.blind,
                 mouth=2, talk=True, think=True, seed=a.seed, lr=a.lr, **({'H': 512, 'ear_dim': 128} if a.big else {}))
net.word_in = False                                                     # SOUND ONLY: words reach it as sound through its ears only
net.lang_on = True                                                      # the detached next-word readout (scored against baselines)
net.mouth.voc.load_state_dict(torch.load(a.voice_seed, weights_only=False)['voc'])   # the seeded voice decoder, as at birth
net.acuity = Acuity(level=Acuity.LEVELS.index(net.eyes.size) if net.eyes.size in Acuity.LEVELS else 0, window=150, min_steps=300, top=64)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); net.save_self(a.out)
print('newborn self saved:', a.out, 'age', net.age_days, 'days; V', net.V, 'H', net.H, 'seed', a.seed)
