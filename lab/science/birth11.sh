#!/bin/sh
# birth11.sh (16 Dec 2026, the user: "birth life 11 when seed 3 is done"): waits for the end of the life-10 seeds queue (QUEUEDONE in
# queue.out), then asks the lab controller to START life11 (runs.json entry with seeds 3 -> the controller births life11-s1..s3 and lives
# their days in turn, until day 32). Refuses if a run still lives. Log: /app/local/checks/science/birth11.out
EV=/app/workspace/living-net-eval; Q=/app/local/checks/science/queue.out
say() { echo "$(date -u +%H:%M) $*"; }
say "waiting for QUEUEDONE in $Q"
while ! grep -q QUEUEDONE $Q 2>/dev/null; do sleep 120; done
say "queue done"; sleep 30
if ps -eo stat=,args= | grep 'school/run_life.py' | grep -v grep | grep -v '^Z' >/dev/null; then say 'a life still lives: not starting life 11'; exit 1; fi
printf '{"action":"start","run":"life11","settings":{"until_age":32,"test_every":4},"at":"%s","by":"birth11.sh (the user, 16 Dec)"}\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > $EV/viewer/lab/inbox/start-life11.json
say "start request for life 11 dropped in the lab inbox"; sleep 60; tail -3 $EV/lab/controller.log
