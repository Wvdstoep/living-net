"""memory7_tests alone on the 6A validation self, with a forced phone move 7 days ago"""
import sys, time, torch; sys.path.insert(0, '/app/workspace/living-net6'); torch.set_num_threads(2)
from livingnet.net5 import LivingNet5
import school.run_life as RL
from school.homelife import HomeLife
from school import homelife as HL
net = LivingNet5.load_self(sys.argv[1], steps=2, batch=8, seed=1, V=len(RL.world_words('baby', True)), mouth=2, think=True); net.eval()
h = HomeLife(5, 'gemini', ir_width=64); HL.LAYOUT.update(h.layout); h.day = 10; h.circumstances()
net._world = {'phone': tuple(h.pos['phone'][:2]), 'moved': h.moved_on['phone'], 'day': 17}
t0 = time.time(); r = RL.memory7_tests(net, None, 'gemini', 'test'); print('memory7_tests:', r, round(time.time() - t0, 1), 's', flush=True)
