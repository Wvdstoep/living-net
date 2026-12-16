import torch, numpy as np, sys, os
sys.path.insert(0, '..')
from livingnet.net5 import LivingNet5, voice, pool_depth
n = LivingNet5(5, d_eye=16, steps=3, batch=8, window=2)
for d in range(2):
    n.new_day(); n.mem.day = d
    for t in range(12): n.tick(torch.randn(16), voices=[voice([t % 5])], hour=9 + t * .3, body=[0.5, 0, 0.1, 0, 0, 9.8, 0, 0, 1, 0], depth=np.random.rand(64), teacher=np.random.rand(48, 60) * 3, gaze=[0.1, -0.2])
    print(n.sleep(), flush=True)
print(n.act(), n.depth_from_look(torch.randn(2, 16)).shape, pool_depth(np.random.rand(48, 60)).shape)
