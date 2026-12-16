"""one life-5 day: what the family's listener makes of each of its own sounds, and WHERE it made them (dark or lit room, carried or free)"""
import sys, json, wave, numpy as np, collections, torch
sys.path.insert(0, '/app/workspace/living-net'); torch.set_num_threads(2)
from school.run_life import listener
day = int(sys.argv[1]) if len(sys.argv) > 1 else 32
D = f'/app/workspace/living-net-eval/viewer/data/live/curriculum_life5/day-{day:03d}'
fr = json.load(open(D + '.json'))['episodes'][0]['frames']
w = wave.open(D + '-voice.wav'); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
if w.getframerate() != 16000: x = np.interp(np.arange(0, len(x), w.getframerate() / 16000.0), np.arange(len(x)), x)   # the viewer keeps 8 kHz; the listener hears 16 kHz
x = x.astype(np.int16); per = len(x) // len(fr)
L = listener('train', 'baby', True); rows = []
for i, m in enumerate(fr):
    if not m.get('said'): continue
    seg = x[i * per:(i + 1) * per]; word, close = L.hear(seg); g = L.guess
    dark = not m['lights'][m['room']]; rows.append(dict(i=i, hour=m['hour'], understood=word, guess=g, close=round(float(close), 3), dark=dark, driver=m['driver'], head=m['words'][0][0] if m.get('words') else None, peak=int(np.abs(seg).max())))
print('day', day, 'said', len(rows), '| dark moments among them', sum(r['dark'] for r in rows))
print('understood (strict):', collections.Counter(r['understood'] for r in rows).most_common(8))
print('nearest word (its mouth):', collections.Counter(r['guess'] for r in rows).most_common(12))
for wd in ('light', 'on', 'stop', 'dark', 'go', 'yes'):
    rs = [r for r in rows if r['guess'] == wd]
    if not rs: continue
    nd = sum(r['dark'] for r in rs); nc = sum(r['driver'] == 'carried' for r in rs)
    print(f"{wd:6s} n={len(rs):3d}  in the dark {nd/len(rs):.0%}  carried {nc/len(rs):.0%}  closeness {np.mean([r['close'] for r in rs]):.2f}  head-expects-same {sum(r['head']==wd for r in rs)}")
base = sum(r['dark'] for r in rows) / len(rows); print(f'base rate of dark moments when it spoke: {base:.0%}; carried: {sum(r["driver"]=="carried" for r in rows)/len(rows):.0%}')
# the moments it sounded like 'light' in the dark: when, and did a light follow within 5 moments?
lit_after = lambda i: any(fr[j]['lights'][fr[j]['room']] for j in range(i + 1, min(len(fr), i + 6)))
lw = [r for r in rows if r['guess'] == 'light' and r['dark']]; print("'light' in the dark:", len(lw), '| a light came within 5 moments after:', sum(lit_after(r['i']) for r in lw))
json.dump(rows, open(f'/app/local/checks/day{day}_said_where.json', 'w'))
