#!/bin/sh
# controls.sh (science package, 16 Dec 2026): the battery on control selves, one at a time, beside a living life under the memory guard.
#   born1, born2   a NEWBORN self (born_self.py, seeds 1 and 2): the battery's floor before any life
#   self20-b2      life 10's day-20 self through the battery a second time with battery seed 2: the battery's own noise
# Results: /app/local/checks/science/controls/<name>/test-000.json (the same shape as a life's test-NNN.json); summary by summarize.py.
# Run: nohup sh /app/workspace/living-net-eval/lab/science/controls.sh > /app/local/checks/science/controls.out 2>&1 &
cd /app/workspace/living-net10 || exit 1
export PYTHONPATH=../living-net-eval/pylib OMP_NUM_THREADS=1 THREADS=2
R=/app/local/checks/science/controls; mkdir -p $R
mem() { echo $(( $(cat /sys/fs/cgroup/memory.current) / 1048576 )); }
guard() { while [ "$(mem)" -gt 11000 ]; do echo "wait: pod $(mem) MB"; sleep 60; done; }
battery() { # name selfpath seed
  mkdir -p $R/$1; [ -f $R/$1/log.json ] || echo '{"tests": []}' > $R/$1/log.json
  guard; echo "== $1 $(date -u +%H:%M) pod $(mem) MB"
  (ulimit -v 12000000; timeout 7200 python3 school/test_child.py --out $R/$1 --day 0 --self $2 --world baby9 --profile gemini --t7_trials 6 --ir_width 192 --steps 96 --lr 0.0006 --seed $3 --lean 1 --family 1 --real 1 --voice2 1 --think 1 --sound_only 1) 2>&1 | grep -v "^ *$" | tail -40
  echo "== $1 done $(date -u +%H:%M) exit $?"
}
for s in 1 2; do
  [ -f $R/born$s/self.pt ] || (ulimit -v 8000000; python3 ../living-net-eval/lab/science/born_self.py --out $R/born$s/self.pt --seed $s) 2>&1 | tail -2
  battery born$s $R/born$s/self.pt $s
done
if [ -f $R/self20.pt ]; then battery self20-b2 $R/self20.pt 2; else echo "no $R/self20.pt yet (copy life 10's day-20 self there when it is saved)"; fi
echo CONTROLSDONE $(date -u +%H:%M)
