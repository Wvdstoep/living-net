# Seeds plan: the same code born three times

*16 Dec 2026. The question a reviewer asks first: how much of a life's curve is the self, and how much is the dice.*

## What is proposed

Life 10's code, as it is now (round T: the caregiver's light lesson, `press_cost 0`), born again with two other seeds, each lived to day 20 with the same batteries (days 4, 8, 12, 16, 20), the same family schedule and the same world. With life 10 itself that gives three curves; with the two newborn controls of `controls.sh` it gives the floor they are measured against.

One honest caveat, written here so nobody has to find it: life 10 lived days 1 to 20 on the code of rounds R and S (`press_cost 0.5`, no light lesson). The two seed lives are born on round T. Seeds 2 and 3 are therefore a clean pair with each other, and life 10 is a near sibling, not a triplet. If the spread between seeds 2 and 3 is as wide as the gap to life 10, the code rounds did not matter on these rows; if it is much narrower, they did.

## Compute and the one-life rule

| item | value |
|---|---|
| lived day of a seed life | about 20 to 35 min (1000 moments, 3 threads) plus the night (96 steps, about 5 to 10 min) |
| battery (days 4, 8, 12, 16, 20) | 30 to 45 min each, in a child process under a 120 min budget |
| one seed to day 20 | about 10 to 14 h |
| two seeds | about one day of the pod, one after the other |
| memory | a life takes 5 to 7 GB of the pod's 15 GB; the rule is one life at a time |

The rule (one life at a time) means life 10 cannot continue while a seed lives. Three ways to find the slot:

- **A. Pause life 10 at its next battery (day 24).** Stop request in the panel before day 24's battery as for round T; when `LAB STOP after day 24` is in the run.log, `sh lab/science/seeds.sh 2 20`, then `sh lab/science/seeds.sh 3 20` when seed 2 has its day-20 battery; then continue life 10 from its day-24 self. Life 10 loses about a day of wall-clock; its self is untouched. Recommended: the pause is logged like rounds R, S, T (stop, nothing changed, continue).
- **B. Seeds first, life 10 later.** Stop life 10 at the next day boundary and run the seeds now. Same cost, but round T has lived only a few days by then, so its effect stays unmeasured for a day.
- **C. Let life 10 run to day 28 or 32 first.** Round T gets two or three batteries, the seeds start in two days. Science waits, Instagram does not.

Whichever slot: `seeds.sh` refuses to start while a `run_life.py` process lives, and it writes to `/app/local/runs/life10-sN` only (no panel, no viewer entry, no runs.json), so the living life is never touched. The diaries go to the box under `diaries/life10-sN` by the run's own `DIARY_BOX`.

## The decision (16 Dec 09:35 UTC)

The user chose the slot right after the day-20 battery: life 10 is paused at day 20 (its day-20 self untouched), `controls.sh` runs first, then `queue.sh` births seed 2 and seed 3 one after the other to day 20 and writes the summary. Life 10 resumes on round T afterwards, with the user.

## What is measured

The same rows as in `TABLES.md`, per test day, for each seed: `aaRight`, `aaNearAct`, `aaFarAsk`, `aaDeadAsk`, `aaNooneAct`, `hearWord`, `namesLit`, `namesDark`, `roomLit`, `roomDark`, `agencyRight`, and the ledger rows of the lived days (self-driven moments, things held, help asked, words said on purpose, the listener's recognition of its own voice). `seeds_summary.py` reads every `/app/local/runs/life10-s*/log.json` beside life 10's own and writes `lab/science/data/seeds/SEEDS.md`: per row and test day, each seed's value, the mean, and the range (min to max). With n = 3 a range is the honest spread; no standard deviation is printed.

## What would count as a finding

- **The help-asking curve is the self's.** If all three lives sit above 0.5 on `aaRight` by day 8 and stay there, with the per-row pattern (acts near, asks far, never acts with nobody home) shared, the behaviour is in the code and the raising, not in the dice.
- **The curve is luck.** If one seed never leaves 0.5, the day-16 dip of life 10 (0.278) is noise and the mean curve is flat, the claim in the report is withdrawn to "one of three lives".
- **Hearing is the self's.** `hearWord` at 0.2 to 0.3 (chance 0.009) in all three is the one row where chance is far away; it should replicate most cleanly.

## After the seeds

1. `python3 lab/science/seeds_summary.py` (from `living-net-eval`); commit `data/seeds/` and `SEEDS.md` to the repository.
2. Put the seed table in `REPORT.md` section 6 and change section 7 point 1 from "waits for compute" to the numbers.
3. Store each finished seed run on the box: `sh box/box.sh put-run life10-s2` as for the other finished runs, then remove the local copy once checked.
