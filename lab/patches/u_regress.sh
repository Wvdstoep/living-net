#!/bin/bash
# (life 10 R) the regression after the correction round; waits while the pod is above 13.3 GB before each test (9B first)
cd /app/workspace/living-net11
ulimit -v 8000000
mem() { echo $(( $(cat /sys/fs/cgroup/memory.current) / 1048576 )); }
for t in test_wordlesson11 test_lightgame10 test_drives9 test_needs8b test_family10 test_world10 test_things9 test_alone7c test_ledger10 test_place10 test_probes10 test_change10 test_language9 test_language10 test_progress9 test_feel7b test_memo10 test_imitate10 test_body9 test_migrate9 test_energy8 test_hand10 test_gaze10 test_plan9 test_world10 test_intent10 test_things9 test_restart9 test_diskdiary test_family10; do
  while [ "$(mem)" -gt 13300 ]; do echo "wait: pod $(mem) MB"; sleep 30; done
  echo "== $t $(date -u +%H:%M) pod $(mem) MB"; PYTHONPATH=../living-net-eval/pylib OMP_NUM_THREADS=1 timeout 1500 python3 tests/$t.py 2>&1 | tail -2 | cut -c1-250; echo "exit ${PIPESTATUS[0]:-?}"
done
echo ALLDONE $(date -u +%H:%M)
