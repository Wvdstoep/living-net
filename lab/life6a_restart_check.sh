# (audit acceptance) the validation self goes on for 1 day from its saved self + home.json: the same house, day 5, frames on (own / why / words per moment)
set -e
S=/app/local/runs/life6a-val2; T=/app/local/runs/life6a-val2-restart
mkdir -p $T; cp $S/self.pt $S/home.json $S/log.json $T/
cd /app/workspace/living-net6
export PYTHONPATH=../living-net-eval/pylib DIARY_NO_OFFLOAD=1 DIARY_BOX=diaries/life6a-val2-restart OMP_NUM_THREADS=2
EV=/app/workspace/living-net-eval
ulimit -v 8000000
exec python3 -u school/run_life.py --profile gemini --real --acuity --steps 24 --window 10 --burn 2 --blind 0.3 --talk --voice2 \
  --voice_seed $EV/seed/voice.pt --think --think_seed 40 --save_every 1 --world baby --days 1 --test_every 2 --lessons 6 --press_cost 0.5 \
  --echo 4 --practice 1 --out $T --control $T/no-control.json --init_self $T/self.pt --family --ladder --big --lr 6e-4
