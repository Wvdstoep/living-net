#!/bin/sh
# queue.sh (16 Dec 2026, the user's slot decision: life 10 paused at day 20): controls first, then seed 2 to day 20, then seed 3 to day 20,
# then the seeds summary. One heavy job at a time. Log: /app/local/checks/science/queue.out
EV=/app/workspace/living-net-eval; cd $EV
say() { echo "$(date -u +%H:%M) $*"; }
while ps -eo args= | grep 'lab/science/controls.sh' | grep -v grep >/dev/null; do sleep 60; done
say "controls done"; tail -3 /app/local/checks/science/controls.out
for S in 2 3; do
  say "seed $S: start"; sh lab/science/seeds.sh $S 20 || { say "seed $S refused"; exit 1; }
  sleep 120
  while ps -eo stat=,args= | grep 'school/run_life.py' | grep -v grep | grep -v '^Z' >/dev/null; do sleep 120; done
  say "seed $S: ended"; tail -2 /app/local/runs/life10-s$S/run.log | cut -c1-160
done
PYTHONPATH=$EV/pylib python3 lab/science/seeds_summary.py && say "summary written"
say QUEUEDONE
