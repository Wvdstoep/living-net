"""one test night on a box-backed self (not saved): old days are fetched from the box, replayed, removed"""
import sys, os, time, random; sys.path.insert(0, '.')
from livingnet.net5 import LivingNet5
from school.run_life import world_words
p = sys.argv[1]; net = LivingNet5.load_self(p, steps=12, batch=16, seed=0, V=len(world_words('baby')), mouth=2, think=True)
from livingnet.diskdiary import rss_mb
t = time.time(); st = net.sleep(); print('night', st.get('night'), '%.0f s' % (time.time() - t), 'rss MB', rss_mb(), flush=True)
print('_night left behind:', os.path.exists(os.path.join(os.path.dirname(p), 'diary', '_night')))
