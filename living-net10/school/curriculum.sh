#!/bin/sh
# curriculum.sh — ONE self, never restarted: every stage starts from the self.pt the stage before saved.
#   1. seed senses   (seed_senses.py: its own eye on COCO/NYU/EPIC/Charades looks, its own ears on ESC/Charades/voices/words)
#   2. sim life      (run_life.py --real: the home with real photos, real sounds, real spoken words, dark evenings + practice)
#   3. real days     (real_days.py: Charades-Ego + EPIC first-person days of other people; sight<->sound)
#   4. family days   (lab_days.py: the living-lab recorder's days; the light moments are the test)
#   back to 2 now and then, so it does not forget the home (2 -> 3 -> 2 -> 4 ...).
# Each stage runs its tests before/after; results land in $OUT/<stage>/log.json.
# The mastery gate (school/mastery.py) decides when it may leave home: every skill beats its yardstick by a margin, 3 tests in a row,
# on things it never lived with; after time away, it must not have forgotten home.
# Usage: OUT=../living-net-eval/curriculum PROFILE=gemini sh school/curriculum.sh
set -e
cd "$(dirname "$0")/.."
OUT=${OUT:-../living-net-eval/curriculum}; PROFILE=${PROFILE:-gemini}; SEED=${SEED:-../living-net-eval/seed}
export PYTHONPATH=../living-net-eval/pylib OMP_NUM_THREADS=${THREADS:-1}
ulimit -v ${MEM_LIMIT_KB:-8000000}                                 # a memory stop ends the run (MemoryError), never the workspace (ceiling 10 GB)
mkdir -p "$OUT"
show() { [ -f "$1/self.pt" ] && python3 school/show_episodes.py --self "$1/self.pt" --name "$2" --logs "$OUT/1-life" "$OUT/2-real" "$OUT/3-life" "$OUT/4-lab" ../living-net-eval/curriculum-noblind/1-life || true; }   # a 3D snapshot of what it does now (viewer)
[ -f "$SEED/eye.pt" ] || python3 school/seed_senses.py --out "$SEED"
LIFE="--until_age ${LIFE_DAYS:-40} --profile $PROFILE --real --practice 1 --acuity --steps 12 --window 10 --burn 2 --blind 0.3 --talk --voice2 --voice_seed $SEED/voice.pt --think --think_seed 40 --save_every 1 --test_every ${TEST_EVERY:-4} --until_mastered --lessons ${LESSONS:-2} --out $OUT/1-life"
if [ ! -f "$OUT/1-life/self.pt" ]; then python3 school/run_life.py $LIFE --init_eye "$SEED/eye.pt" --init_ear "$SEED/ear.pt"                       # day 1: a newborn self from the seeds
else python3 school/mastery.py --require "$OUT/1-life/log.json" > /dev/null || python3 school/run_life.py $LIFE --init_self "$OUT/1-life/self.pt"; fi   # after a restart: the same self lives on
show "$OUT/1-life" 1-home-life
gate() { python3 school/mastery.py --require "$1/log.json" || [ -n "$FORCE" ] || { echo "the gate is closed: it does not know this world yet, so it stays (FORCE=1 moves on anyway)"; exit 0; }; }   # school/mastery.py
gate "$OUT/1-life"
[ -f "$OUT/2-real/self.pt" ] || python3 school/real_days.py --steps 12 --init_self "$OUT/1-life/self.pt" --days ${REAL_DAYS:-10} --battery --profile $PROFILE --out "$OUT/2-real"
show "$OUT/2-real" 2-real-days
[ -f "$OUT/3-life/self.pt" ] || python3 school/run_life.py --profile $PROFILE --real --days ${LIFE2_DAYS:-10} --practice 1 --acuity --steps 12 --init_self "$OUT/2-real/self.pt" --out "$OUT/3-life"
show "$OUT/3-life" 3-back-home
python3 school/mastery.py --kept "$OUT/1-life/log.json" "$OUT/3-life/log.json" || [ -n "$FORCE" ] || { echo "it forgot home while away: more home first"; exit 0; }
[ -f "$OUT/4-lab/self.pt" ] || python3 school/lab_days.py --steps 12 --init_self "$OUT/3-life/self.pt" --out "$OUT/4-lab"
show "$OUT/4-lab" 4-family-days
echo "curriculum done: the self is $OUT/4-lab/self.pt"
