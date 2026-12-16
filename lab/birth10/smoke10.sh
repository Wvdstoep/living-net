#!/bin/sh
# smoke10.sh (15 Dec): one whole day of the life-10 code end to end, as the controller would start it (same flags as the 9B entry, night 24 steps
# instead of 96 to be quick), into /app/local/runs/smoke10 (NOT a registered run: no runs.json, no panel, no controller, no box). Used once before
# birth beside the living 9B (a fresh --big self: ~2-3 GB); remove /app/local/runs/smoke10 and viewer/data/live/curriculum_smoke10 after reading it.
set -eu
EV=/app/workspace/living-net-eval; OUT=/app/local/runs/smoke10; CODE=/app/workspace/living-net10
mkdir -p $OUT
cd $CODE
export PYTHONPATH=$EV/pylib OMP_NUM_THREADS=2 THREADS=2 PYTHONUNBUFFERED=1
ulimit -v 12000000
exec python3 -u school/run_life.py --profile gemini --real --acuity --steps 24 --window 10 --burn 2 --blind 0.3 --talk --voice2 --voice_seed $EV/seed/voice.pt --think --think_seed 40 --save_every 1 --family --ladder \
  --world baby9 --until_age 1 --test_every 4 --lessons 6 --press_cost 0.5 --echo 4 --practice 1 --out $OUT --lr 0.0006 --t7_trials 3 --lesson_steps --sound_only --blind_days 3 --photos pano \
  --alone 40 --alone_grow 10 --alone_day 7 --init_eye $EV/seed/eye.pt --init_ear $EV/seed/ear.pt --big >> $OUT/run.log 2>&1
