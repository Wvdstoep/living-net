#!/bin/sh
# birth10.sh (life 10, prepared 15 Dec): the birth of life 10, run ONLY with the user's decision. Usage: sh birth10.sh fresh | grown
# fresh: born from the seed eye and ears; grown: from the 9B self (its last saved self.pt), the new pages padded by net5.load_self.
# It: refuses while a life is living (9B must have been stopped by the user first, panel 'stop'); adds the life10 entry to viewer/lab/runs.json
# (the registry is written only here, at birth); points the panel (settings.json run/target) at life10; asks the controller to start it;
# the hourly check's trigger text is changed after (hourly-check-prompt-10.txt), with the user.
set -eu
MODE="${1:-}"; [ "$MODE" = fresh ] || [ "$MODE" = grown ] || { echo "usage: sh birth10.sh fresh | grown"; exit 2; }
EV=/app/workspace/living-net-eval; OUT=/app/local/runs/life10; HERE=$(cd "$(dirname "$0")" && pwd)
if ps -eo stat=,args= | grep 'school/run_life.py' | grep -v grep | grep -v '^Z' >/dev/null; then echo 'a life is living: not now (one life at a time)'; exit 1; fi
[ -e $OUT/self.pt ] && { echo "$OUT/self.pt exists: life 10 was born already; use continue"; exit 1; }
[ -d /app/local/runs/smoke10 ] && { echo 'the smoke run folder /app/local/runs/smoke10 still exists: remove it first (it is not the life)'; exit 1; }
mkdir -p $OUT
if [ "$MODE" = grown ]; then
  mkdir -p $OUT/start; cp /app/local/runs/life9b/self.pt $OUT/start/self.pt.part && mv $OUT/start/self.pt.part $OUT/start/self.pt
  sha256sum /app/local/runs/life9b/self.pt $OUT/start/self.pt | tee $OUT/start/manifest.txt
fi
python3 - "$MODE" "$HERE" <<'PY'
import json, sys, time, os
mode, here = sys.argv[1], sys.argv[2]; EV = '/app/workspace/living-net-eval'
R = json.load(open(f'{EV}/viewer/lab/runs.json')); e = json.load(open(os.path.join(here, 'life10-entry.json')))['life10']
if 'life10' in R: print('life10 is in runs.json already'); sys.exit(1)
e['init_self'] = '/app/local/runs/life10/start/self.pt' if mode == 'grown' else None
e['parent'] = 'life9b, its last self (bundle /app/local/runs/life10/start, manifest.txt)' if mode == 'grown' else 'none: born fresh (seed eye and ears)'
R['life10'] = e; json.dump(R, open(f'{EV}/viewer/lab/runs.json.tmp', 'w'), indent=1); os.replace(f'{EV}/viewer/lab/runs.json.tmp', f'{EV}/viewer/lab/runs.json')
st = json.load(open(f'{EV}/viewer/lab/settings.json')); st.update({'run': 'life10', 'target': '/app/local/runs/life10', 'stop': False, 'night_steps': 96, 'lr': 0.0006, 'set': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})
json.dump(st, open(f'{EV}/viewer/lab/settings.json', 'w'), indent=1)
req = {'action': 'start', 'run': 'life10', 'until_toddler': False, 'by': f'birth10.sh ({mode}), with the user', 'settings': {k: st[k] for k in ('until_age', 'lessons', 'lesson_steps', 'echo', 'practice', 'linger', 'test_every', 'press_cost') if k in st}}
os.makedirs(f'{EV}/viewer/lab/inbox', exist_ok=True); json.dump(req, open(f'{EV}/viewer/lab/inbox/{int(time.time() * 1000)}-birth10.json', 'w'))
print('life10 registered, the panel points at it, start asked:', req)
PY
echo "now: watch $OUT/run.log and stage.json; then change the hourly check's trigger text (hourly-check-prompt-10.txt) with the user"
