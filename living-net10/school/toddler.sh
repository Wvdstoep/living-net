#!/bin/sh
# toddler.sh — stage 5: the same self moves into the toddler world (school/world.py TODDLER, school/toddlerlife.py):
# the baby home grown bigger (+ nursery, playroom), things that move and hide (object permanence), a sister, joint attention,
# far more words. Its old words keep their ids; new words are added (LivingNet5.load_self V=). It never starts over.
# The tests stay in the baby home: a toddler must not forget home (mastery.py --kept), the toddler tests come on top.
# It moves when (mastery.py --toddler): the CORE skills are held 3 tests in a row and every other skill is rising (FORCE=1 moves on anyway).
# Usage: OUT=../living-net-eval/curriculum TODDLER_DAYS=20 sh school/toddler.sh
set -e
cd "$(dirname "$0")/.."
OUT=${OUT:-../living-net-eval/curriculum}; PROFILE=${PROFILE:-gemini}; SEED=${SEED:-../living-net-eval/seed}
FROM=${FROM:-$OUT/1-life}; T=$OUT/5-toddler
export PYTHONPATH=../living-net-eval/pylib OMP_NUM_THREADS=${THREADS:-1}
ulimit -v ${MEM_LIMIT_KB:-8000000}
python3 school/mastery.py --toddler --require "$FROM/log.json" || [ -n "$FORCE" ] || { echo "not ready for the toddler world yet (core skills held + the rest rising): it stays home (FORCE=1 moves on anyway)"; exit 0; }
mkdir -p "$T"
if [ -f "$T/self.pt" ]; then SRC="$T/self.pt"; UNTIL=$(python3 -c "import json;print(json.load(open('$T/until')))")       # after a restart: the same toddler lives on
else SRC="$FROM/self.pt"; UNTIL=$(python3 -c "import json;print(json.load(open('$FROM/log.json'))['days'][-1]['day'] + ${TODDLER_DAYS:-20})"); echo $UNTIL > "$T/until"; fi
python3 -u school/snapshots.py "$T" 5-toddler toddler > "$T/snapshots.log" 2>&1 &
python3 school/run_life.py --world toddler --until_age $UNTIL --profile $PROFILE --real --practice 1 --acuity --steps 12 --window 10 --burn 2 --blind 0.3 --talk --voice2 --think --save_every 1 --test_every ${TEST_EVERY:-4} --lessons ${LESSONS:-2} ${EXTRA:-} --init_self "$SRC" --out "$T"
python3 school/show_episodes.py --world toddler --self "$T/self.pt" --name 5-toddler --logs "$FROM" "$T" || true
python3 school/mastery.py --kept "$FROM/log.json" "$T/log.json" || echo "it forgot some of home in the toddler world: more home days in between"
echo "toddler stage done: the self is $T/self.pt"
