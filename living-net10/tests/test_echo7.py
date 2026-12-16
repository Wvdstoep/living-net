"""life 7A step 9: the family's echo habituates; the say-head weights; the worth target (python3 tests/test_echo7.py)"""
import os, sys, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from school.homelife import Home7

def home(seed=3):
    L = Home7(seed, 'gemini', real='test', ir_width=64, talk=True); L.day = 5; L.circumstances(); L.circ['family_here'] = True; L.listening = 1.0; L.lenient = None; L.own_will = 0.0
    return L

# 1. the same word 30 times in a row, a moment apart: said back at first, then mostly a nod
L = home(); echoed = []
for i in range(30):
    L.reply = None; L.moment((0, 0, 0, 0), []); L.hear_robot('tomorrow'); echoed.append(L.reply == 'tomorrow')
print('echoed per try:', ''.join('x' if e else '.' for e in echoed), L.sayback)
assert echoed[0] and echoed[1], 'the first two are said back'
assert sum(echoed) <= 8, 'then it fades'
assert L.robot_said == 'tomorrow', 'still understood'
# 2. a different word: said back again
L.reply = None; L.moment((0, 0, 0, 0), []); L.hear_robot('dog'); assert L.reply == 'dog', L.reply
# 3. after a quiet stretch the same word is fresh again
L = home(4)
for i in range(10): L.reply = None; L.moment((0, 0, 0, 0), []); L.hear_robot('tomorrow')
for i in range(25): L.moment((0, 0, 0, 0), [])
L.reply = None; L.hear_robot('tomorrow'); assert L.reply == 'tomorrow', 'fresh after 25 quiet moments'
# 4. the scene fit: the family just used the word -> the echo stays likely even on repeats
L = home(5); hits = 0
for i in range(20):
    L.reply = None; L.moment((0, 0, 0, 0), [('tea', 0)]); L.hear_robot('tea'); hits += (L.reply == 'tea')
assert hits >= 12, hits
print('scene-fit echoes', hits, '/ 20')
# 5. the loss weights and the worth target on a tiny self
import torch
from livingnet.net5 import LivingNet5, Home
from livingnet.body_state import Body
from school.run_life import world_words
V = len(world_words('baby7', True)); net = LivingNet5(V, home=Home(0, 0, 4, 2), seed=1, steps=2, window=4, burn=0, batch=4, carry=True, talk=True, mouth=2, think=True)
assert net.echo_say_w == 0.3
assert net._relief({'feel': (0.5, 0, 0, 0, 0)}, {'feel': (0.3, 0, 0, 0, 0)}) and not net._relief({'feel': (0.5, 0, 0, 0, 0)}, {'feel': (0.45, 0, 0, 0, 0)})
assert net._relief({'feel': (0, 0, 0, 0, 0.8)}, {'feel': (0, 0, 0, 0, 0.2)})
from livingnet import think
src = open(think.__file__).read(); assert '_relief' in src and '_lit_ahead(i - 1)' in src
print('test_echo7 ok')
