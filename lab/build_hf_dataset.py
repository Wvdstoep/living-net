# builds the Hugging Face dataset folder (16 Dec): every life's days as the viewer holds them, WITHOUT the eye pictures
# (rendered from photos of the owner's home) and without any sound; plus log.json / test-NNN.json of the runs still on the pod,
# and the test curves the public viewer shows. Output: /app/local/hf/living-net-data (not backed up: rebuildable).
import json, gzip, os, glob, shutil, sys, time
VIEW = '/app/workspace/living-net-eval/viewer/data'; RUNS = '/app/local/runs'; OUT = '/app/local/hf/living-net-data'
SKIP = ('smoke', 'real')                       # smoke tests and the owner's real recordings are not part of the dataset
DROP = ('eye', 'ir', 'voice')                  # per-frame fields that are pictures or sound
os.makedirs(OUT + '/lives', exist_ok=True)
stats = {}
for key in sorted(os.listdir(VIEW + '/live')):
    if not key.startswith('curriculum_') or any(s in key for s in SKIP): continue
    name = key[len('curriculum_'):]; src = f'{VIEW}/live/{key}'; dst = f'{OUT}/lives/{name}'; os.makedirs(dst, exist_ok=True)
    days = sorted(glob.glob(f'{src}/day-*.json')); n = 0; frames = 0
    for f in days:
        d = json.load(open(f))
        for ep in d.get('episodes', []):
            for fr in ep.get('frames', []):
                for k in DROP: fr.pop(k, None)
                frames += 1
            for k in ('audio', 'house', 'voice', 'mind', 'thought'): ep.pop(k, None)   # paths to sound files that are not here
        d.pop('world_tex', None)
        with gzip.open(f'{dst}/{os.path.basename(f)}.gz', 'wt') as g: json.dump(d, g, separators=(',', ':'))
        n += 1
    for extra in ('index.json', 'ledger.json'):
        if os.path.exists(f'{src}/{extra}'): shutil.copy(f'{src}/{extra}', f'{dst}/{extra}')
    run = f'{RUNS}/{name}'
    if os.path.isdir(run):
        os.makedirs(f'{dst}/run', exist_ok=True)
        for f in [f'{run}/log.json'] + sorted(glob.glob(f'{run}/test-*.json')):
            if os.path.exists(f): shutil.copy(f, f'{dst}/run/' + os.path.basename(f))
    stats[name] = {'days': n, 'frames': frames, 'run_files': len(glob.glob(f'{dst}/run/*.json'))}
    print(name, stats[name], flush=True)
shutil.copy(f'{VIEW}/live.json', f'{OUT}/tests-curves.json')
if os.path.exists(f'{VIEW}/seeds.json'): shutil.copy(f'{VIEW}/seeds.json', f'{OUT}/seeds.json')
json.dump({'built': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'lives': stats}, open(f'{OUT}/manifest.json', 'w'), indent=1)
print('done', sum(s['days'] for s in stats.values()), 'days')
