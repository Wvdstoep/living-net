#!/bin/sh
# start caregiver.py in the workspace pod (the app container only serves files). Usage: sh start.sh [--beside] [--self PATH] [--moments N]
# One session at a time. Log: /app/local/runs/caregiver/caregiver.log
cd "$(dirname "$0")" || exit 1
APP=$(pwd); EV=$(cd .. && pwd)
if ps -eo pid,args | grep -v grep | grep -q "caregiver/caregiver.py"; then echo "a caregiver session is on already"; exit 1; fi
mkdir -p /app/local/runs/caregiver
PYTHONPATH="$EV/pylib" OMP_NUM_THREADS=${THREADS:-1} THREADS=${THREADS:-1} PYTHONUNBUFFERED=1 \
  nohup sh -c "ulimit -v ${CG_VLIMIT:-9000000}; exec python3 -u $APP/caregiver.py $*" >> /app/local/runs/caregiver/caregiver.log 2>&1 &
echo "caregiver started (pid $!), log /app/local/runs/caregiver/caregiver.log"
