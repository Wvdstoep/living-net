#!/bin/sh
# runs in the workspace pod: starts a caregiver session when the app drops io/start.json (the Start button). sh watch.sh &
cd "$(dirname "$0")" || exit 1
while true; do
  if [ -f io/start.json ]; then
    R=$(cat io/start.json); rm -f io/start.json
    A=""
    case "$R" in *'"night":true'*) A="$A --night 1";; *) A="$A --night 0";; esac
    case "$R" in *'"beside":true'*) A="$A --beside";; esac
    case "$R" in *'"fresh":true'*) A="$A --fresh";; esac
    M=$(echo "$R" | sed -n 's/.*"moments":\([0-9]*\).*/\1/p'); [ -n "$M" ] && A="$A --moments $M"
    echo "$(date -u +%H:%M:%S) start asked: $A" >> /app/local/runs/caregiver/watch.log
    sh start.sh $A --autoplay >> /app/local/runs/caregiver/watch.log 2>&1
  fi
  sleep 4
done
