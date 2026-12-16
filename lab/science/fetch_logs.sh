#!/bin/sh
# science package: the log.json (days, nights, batteries) of every finished life, out of the run tars on the box
cd /app/workspace/living-net-eval || exit 1
for L in life7c life8 life8b life9 life9b life7b_cont life7a life6a life5; do
  mkdir -p /app/local/checks/science/logs/$L
  sh box/box.sh extract runs/$L-run ./log.json /app/local/checks/science/logs/$L/log.json 2>&1 | tail -1
done
echo LOGSDONE $(date -u +%H:%M)
