"""1. scene_word_score on the recorded life-5 day frames (must match the hand check: day 32 ~51% vs ~2%); 2. scene_word_tests on the 6A validation self"""
import sys, json, time, torch; sys.path.insert(0, '/app/workspace/living-net6'); torch.set_num_threads(2)
import school.run_life as RL
for day in (6, 32, 34):
    fr = json.load(open(f'/app/workspace/living-net-eval/viewer/data/live/curriculum_life5/day-{day:03d}.json'))['episodes'][0]['frames']
    rows = [(f['words'][0][0] if f.get('words') else None, [w for w in (f.get('heard') or []) if isinstance(w, str)]) for f in fr]
    print('day', day, RL.scene_word_score(rows), flush=True)
if len(sys.argv) > 1:
    from livingnet.net5 import LivingNet5
    net = LivingNet5.load_self(sys.argv[1], steps=2, batch=8, seed=1, V=len(RL.world_words('baby', True)), mouth=2, think=True); net.eval()
    t0 = time.time(); print('scene_word_tests:', RL.scene_word_tests(net, None, 'gemini'), round((time.time() - t0) / 60, 1), 'min', flush=True)
