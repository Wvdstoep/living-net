# living-net-eval — point 2 of the audit, and the next N steps (2026-12-11)

A separate folder so `living-net` (yours, root-owned) is not touched. It imports `living-net/livingnet/concepts.py` as is.

| file | what |
|---|---|
| `prep_eyes.py` | the born eyes: DINOv2 grids exactly as `school/prepare2.py` (same 343 test photos), plus a WEAK eye (raw 8 x 8 colours per region) |
| `fastmem.py` | N3's ConceptMemory with identical numbers, tables grown in place (a 220-day run: ~3 min on half a CPU core); `alpha` = how much a word's commonness is discounted (1 = N3) |
| `run_eval.py` | the school loop of `run_concepts.py` + seeds, the noisy teacher, the weak eye, ablations, the hard quiz, baselines, 95 % intervals; `--memory n3 / kinds / n4` |
| `kinds.py` | **N3b**: kinds decided by likeness AND words, forgetting of redundant unnamed looks |
| `n4.py` | **N4 v0**: a nightly word model (LSTM) on replayed speech; name-likeness learned from sentence frames, self-labelled by the kinds |
| `run_queue*.sh` | the six rounds, one run after another |
| `summarize.py` -> `EVAL-TABLE.md` | every run's last day; seeds averaged (min-max) |
| `results/` | every run: `.json` (each 10th day scored) and `.log` |
| `prep-val/` | the second held-out split (photo number % 7 == 1) |

Reproduce one run: `PYTHONPATH=./pylib python3 run_eval.py ../living-lab/school/days ./prep results/x.json --memory kinds --alpha 0.5`.
Checks done: the fast memory gives identical scores to the original (`check-slow` vs `check-fast`), and N3 seed 1
reproduces the laptop's `results/n3.json` exactly (89.7 / 49.3 / 84.6 / 64.7, 1,090 kinds, 22,449 looks).

See `EVAL-RESULTS.md` for what the numbers say, `REAL-DATA-PLAN.md` for point 3.
