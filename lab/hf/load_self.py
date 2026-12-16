"""load a living-net self and run one quiet moment. Needs the code: git clone https://github.com/Wvdstoep/living-net; run from living-net10/
  python3 load_self.py selves/life10-day20.pt
"""
import sys, torch
from livingnet.net5 import LivingNet5
p = sys.argv[1] if len(sys.argv) > 1 else 'selves/life10-day20.pt'
net = LivingNet5.load_self(p, steps=2, batch=4)
print('a self of', net.age_days, 'days,', net.nights, 'nights; H', net.H, 'words', net.V, 'parameters', sum(x.numel() for x in net.parameters()))
net.new_day(); net.tick(look=None, words=None, hour=12.0, voices=[], cell=0)
print('one moment lived; its urge to speak now', round(net.say_p(), 3) if hasattr(net, 'say_p') else '-')
