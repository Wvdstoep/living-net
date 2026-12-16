#!/bin/sh
# seeds.sh (science package, 16 Dec 2026): the SAME life-10 code born again with other seeds, one life at a time, to the day of the last
# battery wanted (default 20: batteries on days 4, 8, 12, 16, 20). Nothing here starts without the user's decision (one life at a time on this
# pod; a seed life takes ~10-12 h to day 20 with its batteries). Usage: sh seeds.sh <seed> [until_day]   e.g. sh seeds.sh 2 20
# The command is life 10's own birth line (lab/controller.py launch(): BASE + the run's flags + --init_eye/--init_ear + --big), with --seed and
# its own out folder; the lab controller and the viewer are not involved (no runs.json entry, no panel), so the living life is not disturbed.
set -eu
SEED="${1:?seed}"; UNTIL="${2:-20}"; EV=/app/workspace/living-net-eval; CODE=/app/workspace/living-net10; OUT=/app/local/runs/life10-s$SEED
if ps -eo stat=,args= | grep 'school/run_life.py' | grep -v grep | grep -v '^Z' >/dev/null; then echo 'a life is living: not now (one life at a time)'; exit 1; fi
[ -e $OUT/self.pt ] && { echo "$OUT/self.pt exists: seed $SEED was born already"; exit 1; }
mkdir -p $OUT; cd $CODE
export PYTHONPATH=$EV/pylib OMP_NUM_THREADS=3 THREADS=3 PYTHONUNBUFFERED=1 DIARY_BOX=diaries/life10-s$SEED
ulimit -v 12000000
nohup python3 -u school/run_life.py --profile gemini --real --acuity --steps 96 --window 10 --burn 2 --blind 0.3 --talk --voice2 \
  --voice_seed $EV/seed/voice.pt --think --think_seed 40 --save_every 1 --family --ladder --world baby9 --until_age $UNTIL --test_every 4 \
  --lessons 6 --press_cost 0.0 --echo 4 --practice 1 --out $OUT --lr 0.0006 --t7_trials 6 --lesson_steps --sound_only --blind_days 3 \
  --photos pano --alone 40 --alone_grow 10 --alone_day 7 --init_eye $EV/seed/eye.pt --init_ear $EV/seed/ear.pt --big --seed $SEED --no_live \
  >> $OUT/run.log 2>&1 &
echo "seed $SEED born: pid $! -> $OUT (run.log, log.json, test-NNN.json); until day $UNTIL"
