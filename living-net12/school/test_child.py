"""(life 10 step C, 15 Dec 2026) the test battery as a CHILD PROCESS of run_life: it loads the self that run_life saved a moment ago, runs
the parts one after the other, writes the result after every part (<out>/test-NNN.json.part, atomically) and the whole at the end
(<out>/test-NNN.json), with a progress line and the clock per part. run_life stops it when the budget is spent and takes the parts done.
Its memory goes back to the system when it ends (9B's virtual size grew by every battery). Nothing here touches the self on disk."""
import sys, os, json, time, argparse, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True); ap.add_argument('--day', type=int, required=True); ap.add_argument('--self', default='', help='the self (default <out>/self.pt)')
ap.add_argument('--world', default='baby9'); ap.add_argument('--profile', default='gemini'); ap.add_argument('--t7_trials', type=int, default=6); ap.add_argument('--ir_width', type=int, default=192)
ap.add_argument('--steps', type=int, default=12); ap.add_argument('--lr', type=float, default=6e-4); ap.add_argument('--seed', type=int, default=0)
ap.add_argument('--lean', type=int, default=1, help='1: the lean life-10 battery (no free hour, choice hour, interruption: the ledger and the probes measure those in the lived days)')
ap.add_argument('--family', type=int, default=1); ap.add_argument('--real', type=int, default=1); ap.add_argument('--voice2', type=int, default=1); ap.add_argument('--think', type=int, default=1); ap.add_argument('--sound_only', type=int, default=0)
ap.add_argument('--only', default='', help='comma-separated part names to run (a dry run), e.g. battery,family')
a = ap.parse_args()
import torch, numpy as np
torch.set_num_threads(int(os.environ.get('THREADS', '1'))); torch.manual_seed(a.seed)
from school import run_life as RL; RL.IRW = a.ir_width
from livingnet.net5 import LivingNet5
gemini = a.profile == 'gemini'; T0 = time.time(); clock = lambda: time.strftime('%H:%M:%S UTC', time.gmtime())
out = os.path.join(a.out, f'test-{a.day:03d}.json'); part_p = out + '.part'
log = json.load(open(os.path.join(a.out, 'log.json'))) if os.path.exists(os.path.join(a.out, 'log.json')) else {'tests': []}
sp = a.self or os.path.join(a.out, 'self.pt')
net = LivingNet5.load_self(sp, steps=a.steps, batch=16, seed=a.seed, lr=a.lr, V=len(RL.world_words(a.world, bool(a.family))), **({'mouth': 2} if a.voice2 else {}), **({'think': True} if a.think else {}))
if a.sound_only: net.word_in = False
if a.world == 'baby9' and not getattr(net, 'lang_on', False): net.lang_on = True
try:
    hs = json.load(open(os.path.join(a.out, 'home.json')))
    if 'phone' in (hs.get('pos') or {}): mo = (hs.get('moved_on') or {}).get('phone'); net._world = {'phone': tuple(hs['pos']['phone'][:2]), 'moved': (mo[0], tuple(mo[1])) if mo else None, 'day': a.day}
except Exception as e: print('test child: no house state', repr(e), flush=True)
print(f'TEST CHILD: self loaded (day {net.age_days}) at {clock()} after {time.time() - T0:.0f} s; lean {a.lean}', flush=True)
R = {'parts': [], 'partErrors': {}, 'lean': bool(a.lean)}
def write(p, obj):
    with open(p + '.tmp', 'w') as f: json.dump(obj, f)
    os.replace(p + '.tmp', p)
def part(name, fn):
    if a.only and name not in a.only.split(','): return
    t = time.time()
    try: R.update(fn())
    except Exception as e: R['partErrors'][name] = repr(e); traceback.print_exc()
    R['parts'].append(name); write(part_p, R)
    print(f'TEST PART {name} done at {clock()} ({time.time() - t:.0f} s; {(time.time() - T0) / 60:.1f} min so far)', flush=True)
part('battery', lambda: RL.battery(net, gemini, a.profile, real=bool(a.real)))
if a.family:
    part('family', lambda: RL.family_tests(net, a.world)); part('sceneWords', lambda: RL.scene_word_tests(net, gemini, a.profile))
if a.world in ('baby7', 'baby9'):
    from school.tests7 import tests7; from school.tests7b import hold_word_tests, first_reply_tests, ask_act_tests, layout_tests, new_thing_tests
    from school.tests8 import energy_tests; from school.tests8b import approach_tests, feeding_tests, need_tests
    part('tests7', lambda: tests7(net, gemini, a.profile, trials=a.t7_trials))
    part('holdWord', lambda: hold_word_tests(net, gemini, a.profile, trials=a.t7_trials))
    part('firstReply', lambda: first_reply_tests(net, gemini, a.profile, trials=a.t7_trials))
    part('askAct', lambda: ask_act_tests(net, gemini, a.profile, trials=a.t7_trials))
    if a.world == 'baby9':
        from school.tests11 import name_held_tests
        part('nameHeld', lambda: name_held_tests(net, gemini, a.profile, trials=a.t7_trials, world=a.world))   # (life 11 U) the word for the thing in its hand
        if getattr(net, 'organ', None) is not None:
            from school.tests12 import organ_tests
            part('organ', lambda: organ_tests(net, gemini, a.profile, trials=a.t7_trials, world=a.world))   # (life 12 W5) what its language organ proposes
    part('layout', lambda: layout_tests(net, gemini, a.profile, trials=a.t7_trials)); part('newThing', lambda: new_thing_tests(net, gemini, a.profile, trials=a.t7_trials))
    part('energy', lambda: energy_tests(net, gemini, a.profile, trials=a.t7_trials))
    part('approach', lambda: approach_tests(net, gemini, a.profile, trials=a.t7_trials * 6))
    part('feeding', lambda: feeding_tests(net, gemini, a.profile, trials=max(1, a.t7_trials // 2)))
    part('needs', lambda: need_tests(net, gemini, a.profile, trials=a.t7_trials))
if a.world == 'baby9':
    from school.tests9 import tests9, judge9, LEAN_PARTS, ALL_PARTS
    chosen = judge9(log['tests'])['chosen'] if a.day >= 49 and log.get('tests') else None
    part('tests9', lambda: tests9(net, gemini, a.profile, trials=a.t7_trials, world=a.world, chosen=chosen, parts=LEAN_PARTS if a.lean else ALL_PARTS))
R['childMin'] = round((time.time() - T0) / 60, 1); write(out, R)
print(f'TEST CHILD done: {len(R["parts"])} parts in {R["childMin"]} min, errors {list(R["partErrors"])}', flush=True)
