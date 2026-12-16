"""repo_build.py (science package, 16 Dec 2026): assembles the PUBLIC repository tree under /app/workspace/living-net-public (small: 13 MB) from the workspace.
In: the living-net10 code, the lab notes, the science package (report, tables, data, scripts), the viewer's code (not its data), the
caregiver app's code, the seed assets (6 MB), the dataset build script. OUT (private or heavy): viewer/data (frames, sound), viewer/lab/.key
and inbox, box/box.conf, pylib, datasets/speech and voices (built by scripts), panos.npz and viewer/v2/tex (photos of the owner's home: on
request), real/ (probe copies of recordings), every *.log / *.out / *.png, __pycache__. Run: python3 lab/science/repo_build.py"""
import os, shutil, re, sys
EV = '/app/workspace/living-net-eval'; N = '/app/workspace/living-net10'; R = '/app/workspace/living-net-public'
SKIP_NAMES = {'__pycache__', '.key', 'inbox', 'box.conf', 'tex', 'data', 'io', 'pylib', 'real', 'speech', 'voices'}
SKIP_EXT = ('.pyc', '.log', '.out', '.png', '.npz', '.wav', '.part', '.bak')
def ignore(d, names): return [n for n in names if n in SKIP_NAMES or n.endswith(SKIP_EXT)]
if os.path.exists(R): shutil.rmtree(R)
os.makedirs(R)
shutil.copytree(N, f'{R}/living-net10', ignore=ignore)
def lab_ignore(d, names): return [n for n in names if n in SKIP_NAMES or n.endswith(SKIP_EXT) or (os.path.isfile(os.path.join(d, n)) and not n.endswith(('.md', '.py', '.sh', '.txt', '.json', '.cff')) and n not in ('LICENSE', 'gitignore'))]
shutil.copytree(f'{EV}/lab', f'{R}/lab', ignore=lab_ignore)
shutil.copytree(f'{EV}/lab/science/data', f'{R}/lab/science/data', dirs_exist_ok=True)   # the lives' log.json (the generic rule above skips folders named 'data')
os.makedirs(f'{R}/viewer/v2'); os.makedirs(f'{R}/viewer/data/live'); os.makedirs(f'{R}/viewer/lab')
for f in ('index.html', 'server.js'): shutil.copy(f'{EV}/viewer/{f}', f'{R}/viewer/{f}')
shutil.copytree(f'{EV}/viewer/vendor', f'{R}/viewer/vendor'); shutil.copy(f'{EV}/viewer/v2/index.html', f'{R}/viewer/v2/index.html')
shutil.copy(f'{EV}/viewer/data/live/runs.json', f'{R}/viewer/data/live/runs.json'); shutil.copy(f'{EV}/viewer/lab/runs.json', f'{R}/viewer/lab/runs.json'); shutil.copy(f'{EV}/viewer/lab/settings.json', f'{R}/viewer/lab/settings.json')
shutil.copytree(f'{EV}/caregiver', f'{R}/caregiver', ignore=ignore)
os.makedirs(f'{R}/seed'); os.makedirs(f'{R}/datasets'); os.makedirs(f'{R}/box')
for f in ('eye.pt', 'ear.pt', 'voice.pt', 'voice.json', 'log.json'): shutil.copy(f'{EV}/seed/{f}', f'{R}/seed/{f}')
for f in ('fetch.py', 'panos.json'): shutil.copy(f'{EV}/datasets/{f}', f'{R}/datasets/{f}')
for f in ('box.sh', 'BOX.md'): shutil.copy(f'{EV}/box/{f}', f'{R}/box/{f}')
for f in ('EVAL-RESULTS.md', 'EVAL-TABLE.md', 'REAL-DATA-PLAN.md'): shutil.copy(f'{EV}/{f}', f'{R}/{f}')
shutil.copy(f'{EV}/README.md', f'{R}/EVAL-README.md')
for src, dst in (('README.md', 'README.md'), ('LICENSE', 'LICENSE'), ('CITATION.cff', 'CITATION.cff'), ('gitignore', '.gitignore')): shutil.copy(f'{EV}/lab/science/{src}', f'{R}/{dst}')
# nothing private: fail loudly
bad = [p for p in ('viewer/lab/.key', 'box/box.conf', 'datasets/speech', 'datasets/voices', 'viewer/v2/tex', 'real', 'datasets/panos.npz', 'private', 'lab/science/PUBLISH.md', 'lab/science/OSF.md', 'lab/science/ARXIV.md', 'lab/science/RELEASE-v0.1.md', 'lab/science/OUTREACH.md', 'lab/LIFE13-PLAN.md') if os.path.exists(f'{R}/{p}')]   # 16 Dec: the owner's publishing notes stay private (living-net-eval/private/publish)
bad += [os.path.join(d, f) for d, _, fs in os.walk(f'{R}/viewer/data') for f in fs if f.startswith('day-') or f.endswith('.wav')]
if bad: print('PRIVATE IN REPO:', bad); sys.exit(1)
pat = re.compile(r'BEGIN (RSA|OPENSSH) PRIVATE KEY|ssh-rsa AAAA|sk-[A-Za-z0-9]{20}|BOX_PASS|password\s*[:=]\s*\S{6,}')
hits = []
for d, _, fs in os.walk(R):
    for f in fs:
        p = os.path.join(d, f)
        if f.endswith(('.pt', '.json')) and os.path.getsize(p) > 2_000_000: continue
        try: s = open(p, 'rb').read().decode('utf8', 'ignore')
        except Exception: continue
        if pat.search(s) and f not in ('server.js', 'repo_build.py'): hits.append(p)   # server.js names the lab key file; this script holds the pattern
if hits: print('SECRET-LIKE TEXT:', hits); sys.exit(1)
tot = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(R) for f in fs); n = sum(len(fs) for _, _, fs in os.walk(R))
print(f'repo tree built: {tot / 1e6:.1f} MB, {n} files')
for top in sorted(os.listdir(R)):
    p = os.path.join(R, top); sz = os.path.getsize(p) if os.path.isfile(p) else sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs); print(f'  {sz / 1e6:6.1f} MB  {top}')
