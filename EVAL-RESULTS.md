# Evaluation round, 2026-12-11: point 2 of the audit, N3b and N4 v0

All runs: the twin's 220 school days (6-60 months), the fixed test of N3 (467 looks at never-shown COCO photos), scored on
the last day. Numbers are % with 95 % intervals over the test looks, or mean (min-max) over 3 seeds. Full table:
`EVAL-TABLE.md`; every run in `results/`.

## 1. N3 reproduced
Rebuilt from scratch on the workspace (DINOv2 features recomputed, the same 343 test photos), seed 1 gives **exactly** the
laptop's `n3.json`: understands 89.7, names 49.3, names in 5 84.6, ceiling 64.7, 1,090 kinds, 22,449 looks.

## 2. Point 2: seeds, baselines, a harder test, a realistic teacher, the eyes

| | understands (1 of 4) | understands, same family | names | names in 5 |
|---|---|---|---|---|
| chance | 25 | 25 | 1/63 heard names | 5/63 |
| always the most often named word | - | - | 12.4 | - |
| **N3, 3 seeds** | **88.5** (87.3-89.7) | **79.5** (79.2-80.0) | **48.4** (47.3-49.3) | **85.2** (84.6-85.7) |
| N3, noisy teacher, 3 seeds | 88.1 (87.6-88.8) | 78.8 (77.3-80.0) | 52.9 (50.7-55.0) | 86.1 (85.2-87.6) |
| N3, weak eyes (raw pixels) | 34.1 | 23.0 | 2.6 | 15.3 |
| N3, a word said once is enough | 89.7 | 79.4 | 15.4 | 42.0 |
| ceiling (every look told its name) | | | 64.7 | |

- **Seeds:** the spread over 3 seeds is about 2 points. N3's numbers are not a lucky run.
- **Harder test:** with the three wrong pictures from the SAME family (cup / bowl / bottle; dog / cat / horse), it still
  understands **79.5 %** (chance 25 %). Understanding is not only telling a giraffe from a spoon.
- **Realistic teacher** (30 % of looks not named, 10 % named wrong, 20 % named late, on the next look): nothing is lost;
  naming even rises on all 3 seeds (+4.5). A teacher who sometimes stays quiet produces fewer chance pairings, the same
  weakness item 3 fixes.
- **The eyes:** with raw pixels everything collapses; even the ceiling falls to 5 %. **The recognising is DINOv2's; the
  design's part is binding words to what is recognised** (49 of a possible 65 with good eyes). The paper should say this
  plainly, and it moves N2a (eyes that improve themselves) up.
- **The rule "said at 3+ looks like it"** is essential: with 1, naming falls from 49 to 15 (your lesson (a), measured).
- **Not done:** real head-camera video (SAYCam / BabyView need an application; worth filing now). The real test on your own
  home comes from the real-data plan (point 3).

## 3. Found on the way: habituation was too strong (the biggest gain of the day)
N3 scores a word by how much MORE it is said at looks like this than anywhere: log p(word | here) - log p(word). That
over-rewards rare words said near a few similar looks (lesson (a) again: "bozo's" over "bowl"). Discounting commonness
only partly, log p(word | here) - **alpha** x log p(word):

| alpha (1 = N3) | names | names in 5 | understands |
|---|---|---|---|
| 1 | 48.4 (47.3-49.3) | 85.2 | 88.5 |
| 0.5 | 59.4 (57.8-60.2) | 84.9 | 88.5 |
| **0.25** | **62.1 (60.8-63.4)** | 83.8 | 88.5 |
| 0 | 61.2 (60.2-61.9) | 80.5 | 88.5 |

At alpha 0.25 naming is **96 % of the ceiling**. One number in `concepts.py`; understanding untouched.
Caveat: alpha was chosen on this test; section 6 confirms the gain on a second split it was not chosen on.

## 4. N3b, the kinds (built: `kinds.py`)
| | kinds (truth 52) | purity | names by kind | names by look | memory (looks) |
|---|---|---|---|---|---|
| N3 | 1,090 | 85.4 | 14.8 | 48.4 | 22,449 |
| N3b v1, 3 seeds | 293 | 74.4 | 26.6 | 48.4 | 7,050 |
| N3b v2c + alpha 0.5 | **189** | 75.6 | **61.9** | 57.8 | 6,645 |

Against the plan's bars: names by kind >= names by look **met** here (61.9 vs 57.8), about level on the second split (58.0 vs 60.3); no loss on understanding or naming **met**;
kinds within 2x of the truth (<= 104) **not yet** (189); memory <= 5,000 **not yet** (6,645: the floor is the ~6,000 named
looks, which are kept on purpose). Next: fold named look-alikes of one kind together at night (counts kept), and split a
kind whose looks carry two different names.

## 5. N4 v0, the context model's first goal (built: `n4.py`) — a negative result
A nightly LSTM word model on replayed speech; each word's sentence frame; a name-likeness probe self-labelled by the kinds.

| | names, N3 scoring | names with N4 |
|---|---|---|
| alpha 1 | 49.3 | 51.4 (beta 1), 50.1 (beta 3) |
| alpha 0.5 | 57.8 | 58.0 |
| alpha 0.25 | 60.8 | 48.4 |

Frames add about 2 points where habituation is wrong, nothing once it is right, and hurt at alpha 0.25. What "which word
is the name" needed was mostly alpha. Plan for N4: drop name-likeness as a separate score; go to the plan's real N4 goals
(two-word understanding; predicting the next active concept), where a word model has something only it can add.

## 6. Check on a second split (round 6)
The same settings on a second held-out split (photo number % 7 == 1: 469 test looks, chosen before any result), seed 1:

| | names | names in 5 | understands |
|---|---|---|---|
| alpha 1 (N3) | 49.5 (44.8-53.9) | 85.3 | 91.6 |
| alpha 0.5 | 60.3 (55.9-64.6) | 85.3 | |
| alpha 0.25 | 62.7 (58.4-66.7) | 84.2 | |
| ceiling | 66.1 | | |
| N3b v2c + alpha 0.5 | 60.3 by look, **58.0 by kind**, 187 kinds, purity 75.8, 6,687 looks | | |

**The alpha gain holds on photos it was not chosen on (+11 to +13 points).** N3b's naming by kind is level with naming by
look on this split (58.0 vs 60.3, inside the interval), not clearly above it as on the first: call that bar "about met".

## What to change in living-net
1. `concepts.py` words_for: `score = log(p) - alpha * log(p0)` with alpha = 0.25 (a parameter, 1 = today). Retire
   "habituation as a full discount" from the paper's description; it is a partial one.
2. Take `kinds.py`'s night (words decide kinds; forgetting) into `ConceptMemory.sleep`, with the same alpha.
3. Keep `run_eval.py` as the standard scorer (seeds, hard quiz, noisy teacher, baselines, intervals, the second split).

## N5 on the twin data (2026-12-11, seed 1, results-net5/seed1)

Twin data, seed 1 (school/run_net5.py; the first N5 version: one core, a GIVEN place, no voices yet): after 220 school days names from the weights alone 40.3 % (N1: 29 %), with memory 63.6 % in first place and 81.6 % in the first five (N3 + alpha 0.25: 62.1 %), understands 89.7 % (memory) / 88.6 % (weights). Then 60 days in the twin's home (14 real kinds with routines): "where is X" from the weights 85.7 %, from memory 96.4 % (always the most-used room: 30.4 %); routine (which things are in a room at an hour) weights 50 %, memory 70 %; surprise at a moved thing (AUC, 0.5 = none) weights 0.65, memory 0.88 (only 13 cases); names from the weights dropped from 43.5 % (home day 20) to 39.6 % (home day 60): some forgetting of the school while the home repeats 14 kinds. The self file reloads with identical answers but is 526 MB (the diary keeps every look): to fix.

Made-up home tests (tests/test_net5.py, tests/test_n5_senses.py): all 11 pass; see living-net/README.md (N5).
