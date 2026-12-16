#!/bin/sh
# (round S) run only once life 10 has stopped on purpose (settings stop true, no run_life process): put the S files into living-net10,
# relabel the log's per-day ledgers from the frames, then ask the controller to continue the life from its saved self.
set -e
if ps aux | grep -q '[s]chool/run_life.py'; then echo 'a life is still running: not switching'; exit 1; fi
test -f /app/local/runs/life10/self.pt || { echo 'no self.pt'; exit 1; }
S=/app/workspace/living-net10-S; N=/app/workspace/living-net10
for f in school/ledger10.py school/homelife.py school/probes10.py tests/test_ledger10.py; do cp "$S/$f" "$N/$f"; done
diff -rq "$S" "$N" | grep -v __pycache__ || echo 'living-net10 == living-net10-S'
cd "$N" && PYTHONPATH=../living-net-eval/pylib OMP_NUM_THREADS=1 python3 ../living-net-eval/lab/patches/s_relabel_log.py /app/local/runs/life10 ../living-net-eval/viewer/data/live/curriculum_life10 | cut -c1-600
TS=$(date -u +%Y%m%d-%H%M%S)
printf '{"key": "life10", "action": "continue", "run": "life10"}\n' > "/app/workspace/living-net-eval/viewer/lab/inbox/continue-life10-$TS.json"
echo "continue asked at $TS UTC"
