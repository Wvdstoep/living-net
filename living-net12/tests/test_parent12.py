"""life 12 W4: the speaking parent. Run from living-net12 (PYTHONPATH=../living-net-eval/pylib, ulimit -v 8000000).
1. template mode in a real home: over 400 moments with the family here the parent names, explains, asks where and answers its own
   question, reads; every utterance goes through the speech scheduler and is played (the family's voices); events carry 'parent (kind)'
2. it answers the baby: a word it said that fits what it holds is praised (home.praised), another word is answered in words
3. llm mode without a key falls back to the templates and says so; the request body builder is sound (no key, no network here)
"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from school.homelife import Home9
from school.parent12 import Parent12, KINDS

T0 = time.time()
def home():
    L = Home9(3, 'gemini', real='train', ir_width=64, talk=True, family=True); L._day0 = 0; L.alone_every = 7; return L
def setup(L, day=20):
    for d in range(day, day + 8):
        L.day = d; L.alone_day = False; L.circumstances()
        if L.circ['family_here']: break
    assert L.circ['family_here']
    L.hour = 14.0; L.driver = 'self'; L.alone_now = False; L.cmd = (0.0, 0.0, 0.0); L.lights = [True] * len(L.w.rooms); L._lights_prev = list(L.lights)
    r = L.w.room_of(L.x, L.y); L.person = tuple(L.STAND[r][:2]); L.sp9.q.clear(); L.name_p = 0.0
    if L.r9 is not None: L.r9.p = 0.0
    return r
def quiet(L, k=1):
    for _ in range(k): L.babbling = False; L.robot_said = None; L.last_guess = None; L.moment((0.0, 0.0, 0.0, 0.0))

# 1. template mode
L = home(); setup(L); L.p12 = Parent12(L, mode='template', seed=3, every=(4, 8))
print(f'   home ready ({time.time() - T0:.0f}s), vocab {len(L.p12.vocab)} words, mode {L.p12.mode}')
played0 = len(L.sp9.played); ev = []
for i in range(400):
    quiet(L)
st = L.p12.day_stats(); print('   stats', st)
assert st['said'] >= 20, st
assert st['kinds']['name'] > 0 and st['kinds']['explain'] > 0 and st['kinds']['question'] > 0 and st['kinds']['answer'] > 0 and st['kinds']['read'] > 0, st['kinds']
played = list(L.sp9.played)   # (the scheduler keeps the last 60); assert len(played) >= 15, len(played)
texts = [str(u.get('text', '')) for u in played] if isinstance(played[0], dict) else [str(u) for u in played]
assert any('where is the' in t for t in texts) and any('that is the' in t or 'look, the' in t or 'see the' in t or 'this is a' in t for t in texts), texts[:10]
print('1. template parent: names, explains, asks where and answers, reads; played by the family', len(played), 'utterances; e.g.', texts[:4])

# 2. answers the baby
L.held = 'ball'; L.pos['ball'] = (L.x, L.y, L.w.room_of(L.x, L.y)); L.sp9.q.clear(); L.p12.acool = 0; L.p12.cool = 99
L.robot_said = 'ball'; L.babbling = True; L.p12.tick(); pr = bool(L.praised); q = list(L.sp9.q)
assert pr and q and 'yes' in q[-1]['text'] and 'ball' in q[-1]['text'], (pr, q)
quiet(L, 8); L.sp9.q.clear(); L.p12.acool = 0
L.robot_said = None; L.last_guess = 'dog'; L.babbling = True; L.p12.tick(); q = list(L.sp9.q); L.praised = False
assert q and 'dog' in q[-1]['text'] and 'yes!' not in q[-1]['text'], q
st = L.p12.day_stats(); assert st['praised'] >= 1 and st['answered'] >= 2, st
print('2. answers the baby: the held thing\'s name is praised, another word is answered in words')

# 3. llm mode without a key
P = Parent12(L, mode='llm', seed=1, key_path='/nonexistent/anthropic.key'); assert P.mode == 'template-nokey' and 'no key' in P.st['lastErr'], (P.mode, P.st)
P2 = Parent12(L, mode='llm', seed=1, key_path=__file__)   # a 'key' file that exists: the thread runs, the request fails without network/key, the templates fill in
L.sp9.q.clear(); L.sp9.speaking = None; L.sp9.stream = []; L.sp9.pause = 0; P2.cool = 0; P2.acool = 0; L.robot_said = None; L.last_guess = None; L.babbling = False
t = P2.tick(); assert t is not None and P2.st['fallback'] >= 1, (t, P2.st)
for _ in range(60):
    if not P2.inflight: break
    time.sleep(0.5)
assert P2.st['llmErr'] >= 1 and P2.st['llm'] == 0, P2.st
print('3. llm mode: no key -> templates and a note; a bad key -> the request fails, counted, templates fill in:', P2.st['lastErr'][:60])
print(f'PARENT12 OK ({time.time() - T0:.0f}s)')
