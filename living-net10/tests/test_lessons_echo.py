"""test_lessons_echo.py — the new lessons and the echo game (2026-12-11), light: the home, the listener and a tiny network.
  A  lessons in steps: step 1 (at the switch, press) -> after 3 wins step 2 (turned away: turn, press) -> step 3 (further away)
  C  its own wasted presses are learned as 'not here': the press wish drops where pressing brought no light
  D  the echo game: the person says a word 2-3 times, waits; a try at least about as close as its best is praised ('yes')
  E  the kind listener: an almost-word ('on', close enough) counts as the word
  F  echo practice on real recordings: its mouth gets closer to the words it hears
  listener.closeness: a real 'on' sounds more like 'on' than like 'yes'
Run: PYTHONPATH=../living-net-eval/pylib python3 tests/test_lessons_echo.py"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np, torch
from school.homelife import HomeLife, WID

# A. lessons in steps, with a body that turns toward the switch and presses
H = HomeLife(3, 'gemini', talk=True, lessons=2); H.lesson_steps = True; H.hour = 21.8
def toward(H):
    r = H.w.room_of(H.x, H.y); sx, sy = H.w.SWITCH[r]; a = math.degrees((math.atan2(sy - H.y, sx - H.x) - H.h + math.pi) % (2 * math.pi) - math.pi)
    return (0.0, max(-45, min(45, a)), abs(a) < 30)
steps_seen = []
for k in range(7):
    g = H.switch_lesson(); steps_seen.append(H.lesson_step)
    for _ in g: H.cmd = toward(H)
assert steps_seen[:3] == [1, 1, 1] and steps_seen[3] == 2 and H.lesson_step == 3, (steps_seen, H.lesson_step)
assert H.lesson_stats['wins'] == 7, H.lesson_stats             # 3 + 3 steps won, and the first step-3 lesson (0.5 m) too
H2 = HomeLife(3, 'gemini', talk=True); H2.lesson_steps = True
for _ in range(3):
    for _ in H2.switch_lesson(): H2.cmd = (0.0, 0.0, False)              # never presses: stays at step 1, guided hand each time
assert H2.lesson_step == 1 and H2.lesson_stats['wins'] == 0

# D + E. the echo game and the kind listener (real spoken words)
H = HomeLife(4, 'gemini', real='train', talk=True); H.echo = 8
said, waits = [], 0
for mv, voices, p in H.echo_game():
    if H.echo_target is None: said += [w for w, who in voices]
    else: waits += 1; target = H.echo_target
assert 2 <= len(said) <= 3 and len(set(said)) == 1 and said[0] in H.ECHO_WORDS and waits == 3
H.echo_target = 'on'; H.reply = None; H.hear_echo(0.30); assert H.reply == 'yes'          # first try: praised
H.reply = None; H.hear_echo(0.20); assert H.reply is None                                     # worse than its best: no praise
H.reply = None; H.hear_echo(0.295); assert H.reply == 'yes'                                   # about as close as its best: praised
H.reply = None; H.hear_echo(0.40); assert H.reply == 'yes' and H.echo_best['on'] == 0.40      # closer: praised, the bar rises
H.echo_target = None
H.lenient, H.listening = 0.42, 1.0; H.hear_robot(None, 'on', 0.45); assert H.robot_said == 'on'
H.hear_robot(None, 'on', 0.30); assert H.robot_said is None
H.lenient = None; H.hear_robot(None, 'on', 0.45); assert H.robot_said is None                 # off: as before

# listener.closeness on real words it never trained on ('test' speakers)
from school.listener import Listener
lis = Listener(H.spoken); T = HomeLife(0, 'phone', real='test').spoken
c_on = np.mean([lis.closeness(T['on'][i][::2].astype(np.float32) / 32768, 'on') for i in range(20)])
c_yes = np.mean([lis.closeness(T['on'][i][::2].astype(np.float32) / 32768, 'yes') for i in range(20)])
print('a real "on": like on %.3f, like yes %.3f' % (c_on, c_yes)); assert c_on > c_yes

# C + F on a tiny network
from livingnet.net5 import LivingNet5
torch.manual_seed(0); n = LivingNet5(len(WID), d_eye=64, H=64, steps=2, batch=2, talk=True, mouth=2)
n.echo_bank = {WID[w]: H.spoken[w][:60] for w in H.ECHO_WORDS}; n.echo_len = int(H.sec * 16000)
opt = torch.optim.Adam(n.mouth.parameters(), 3e-3)
l0 = float(n._echo_loss(16))
for _ in range(40): opt.zero_grad(); l = n._echo_loss(8); l.backward(); opt.step()
l1 = float(np.mean([float(n._echo_loss(16)) for _ in range(3)])); print('echo loss %.3f -> %.3f' % (l0, l1)); assert l1 < l0
print('test_lessons_echo: all ok')
