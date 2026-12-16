#!/bin/sh
# round T switch: only when life 10 has ended (LAB STOP in run.log and no run_life process). Copies the T files from the copy into living-net10, then asks the controller to continue.
cd /app/workspace || exit 1
if pgrep -f "run_life.py.*life10" >/dev/null; then echo "life 10 still runs: no switch"; exit 1; fi
tail -5 /app/local/runs/life10/run.log | grep -q "LAB STOP" || { echo "no LAB STOP at the end of run.log: no switch"; exit 1; }
for f in school/homelife.py school/talk.py school/run_life.py school/ledger10.py livingnet/net5.py livingnet/think.py tests/test_lightgame10.py; do cp living-net10-S/$f living-net10/$f || exit 1; done
diff -rq living-net10 living-net10-S -x __pycache__ -x '*.pyc' && echo "living-net10 == living-net10-S (T)"
printf '{"key": "life10", "action": "continue", "run": "life10"}\n' > living-net-eval/viewer/lab/inbox/continue-life10-T.json
echo "continue requested $(date -u +%H:%M)"
