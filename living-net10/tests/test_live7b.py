"""test_live7b.py (2026-12-13): the live view keeps its inner sound and its thinking on live days.
  A small self with a mouth and thinking lives 12 moments in the family home through Talk (explain on, as run_life sets it when the
  live view is on); the live view (built without touching the viewer folder) gets every frame: each frame has mindLoud, frames with
  a plan have think.line; sound() writes the mind track (and the thought track when it really thought) beside ears and voice.
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_live7b.py"""
import sys, os, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, torch
from livingnet.net5 import LivingNet5, Home
from livingnet.body_state import Body
from school.run_life import world_words, listener
from school.homelife import Home7, ALL_WORDS
from school.talk import Talk
from school.liveview import LiveView
from school import show_episodes as SE
from school.world import WORLDS

V = len(world_words('baby7', True)); torch.manual_seed(0)
net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True); net.body = Body(); net.trained = True
L = Home7(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L.day = 5; L.circumstances(); L.driver = 'carrier'; L.hour = 12.0
tk = Talk(net, L, False, listener('train', 'baby7', True), seed=3); tk.explain = True
lv = LiveView.__new__(LiveView); SE.WORLD = WORLDS['baby7']
lv.SE, lv.W_, lv.NAMES, lv.net, lv.gemini, lv.W = SE, SE.WORLD, ALL_WORDS, net, False, None
lv.dir, lv.key, lv.frames, lv.X, lv.Y, lv.ears, lv.voice, lv.mind, lv.thought, lv.listener, lv.t_write, lv.day = tempfile.mkdtemp(), 'test', [], [], [], [], [], [], [], tk.listener, time.time() + 3600, 5
net.new_day()
for i in range(12):
    m = L.moment((0.0, 0.0, 0.0, 0.0), [('on', 0)] if i == 2 else []); r = tk.moment(m)
    lv.frame(m, r['tick'], act=r['act'], talk=r, driver='carried', L=L)
fr = lv.frames; assert len(fr) == 12 and len(lv.mind) == 12 and len(lv.thought) == 12
assert all('mindLoud' in f for f in fr), [list(f) for f in fr[:2]]
with_plan = [f for f in fr if f.get('think')]
assert with_plan and all('line' in f['think'] and 'err' not in f['think'] for f in with_plan), [f.get('think') for f in fr[:3]]
assert not any(k.startswith('_') for f in with_plan for k in f['think'])      # nothing private (tensors) reaches the viewer
out = lv.sound('t'); print('tracks:', sorted(out), '| thought heard at', [i for i, f in enumerate(fr) if f.get('think', {}).get('heard')], '| line:', with_plan[0]['think']['line'][:120])
assert 'audio' in out and 'mind' in out and os.path.getsize(os.path.join(lv.dir, 't-mind.wav')) > 12 * 4000, out
import json; json.dumps(fr)                                                      # the frames are plain JSON
print('live7b ok')
