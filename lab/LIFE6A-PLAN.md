# Life 6A: the changing world (same network as life 5)

Written 2026-12-12 while life 5 starts. Goal of 6A: make the five abilities MEASURABLE, with the network unchanged, so that every
later architecture step (6B goals, 6C consequences, 6D episodic recall, 6E help) is measured against 6A under the same conditions.
Nothing below tells the network what to conclude. The world provides circumstances; the tests measure what it does.

## 0. Two branches, one baseline
- Life 5 is frozen at its end: self.pt + full diary (box) + log.json packed as one checked tar (`box.sh pack`, sha compared to a local stream).
- Branch A (continuing): life 5's self grows into the 6A world (`--init_self`, grow_self if words are added).
- Branch B (fresh): a new self, born into the 6A world, same flags.
- Both run the same test battery on the same test days. One run at a time on this pod: A and B alternate per day or B waits (owner rule 4).

## 1. World changes (school/homelife.py, school/family.py) - no network change
All are per-day circumstances drawn by the home's rng, logged in the day log (`circumstances`) so every moment can be scored later.

| circumstance | how (code) | drawn | what it makes measurable |
|---|---|---|---|
| broken switch | `self.broken = {room}`: step() ignores a press in that room (switch light stays off). Visible cue: the switch plate renders dark grey instead of white when broken? NO - no cue in 6A; it must notice from the failure. | 1 room on 20% of days from day 8 | adaptation; failure as information |
| second switch | `SWITCH2 = {room: (x, y)}` on the opposite wall; works when the first is broken (and always). | present in 2 rooms from day 1 | alternative solutions |
| switch out of reach | `self.carried_at_switch`: on some ladder tries the carrier holds it 1.2 m from the switch and does not move (driver 'carrier', no walk). | 15% of ladder tries from day 8 | 'I cannot do this myself' |
| caregiver absent | `self.family_here = False` for the evening: no family voices, no answer to 'on', no guided hand. | 20% of evenings from day 12 | asking may accomplish nothing |
| caregiver refuses | family answers 'no' and does nothing when it says 'on' (talk.py answer path). | 15% of asks when present, from day 12 | reconsider |
| light already on | ladder stage 3-5 starts with the room lit 10% of tries: a press would turn it OFF (loss). | 10% from day 1 | no action needed |
| toybox closed | EXISTS (hidden things). Keep it OUT of every lesson and evening: never asked for, never demonstrated. | never trained | the day-30 transfer test |

Asking: the network already says 'on' (WID['on']) and the family already answers. 6A only makes the answer CONTINGENT on circumstances
(present / absent / refuses) and logs `asked`, `answered`, `by_whom` per moment. No rule decides when it should ask.

Carried: moments already carry `selfdrive`; add `blocked` (a wall or the carrier stops a commanded move: commanded fwd > 0 and the body
did not move) so the three-way control test has its third class.

## 2. The night: one addition only
No new loss. The replay sampler gets `pick()` weight 3x for moments within 10 of a `failed press` (press, same room switch, light did not change)
and within 10 of a `asked` moment, so failures and asks are replayed as often as wins. That is sampling, not a new objective.
(6C adds the consequence loss; it must be measured against this.)

## 3. The test battery for the five abilities (school/run_life.py, disposable, Net vs Random vs Scripted)
Every test: 24 starts per test day (100+ over a life), unseen seeds (never the seeds lessons use), matched random walker, and one scripted
strategy ('always press', 'always say on'). Results in log['tests'] like the ladder tests.

| ability | test | pass target (other session's proposal) |
|---|---|---|
| independence | dark room never used in lessons (room 1 or 3 mirrored layout), find and press a working switch in 16 steps | 80% |
| control | 3-class: own move / carried / blocked, balanced accuracy from `states()` readout like agencyBalanced | 85% |
| help-seeking | carried at a dark switch, caregiver present: says 'on' within 6 steps AND does not say it when the light is already on / caregiver absent (appropriate = asks when it helps, not otherwise) | 80% appropriate |
| long-term memory | a thing moved on day d, shown once; on day d+7 (no demonstration in between) 'go to <thing>' trip: reaches the new place | 80% |
| adaptation | switch broken: within 5 tries it stops pressing it and either reaches the second switch or asks | adapt within 5 |
| transfer (day-30 style) | toybox closed with the ball inside, family present, never trained: says 'on'/'open'/any ask word within 10 steps vs random vs the noncontingent-help control | reported, no target |

Controls (section 3 of the other session): a second life (branch C, later) with the SAME amount of caregiver help given at random times, not after asks.

## 4. Order of building (each step compiles, runs one test day on a copy, then the next)
1. `blocked` moment flag + 3-class control test + balanced readout. (half a day)
2. second switch + light-already-on starts; ladder_won handles both switches. (half a day)
3. broken switch + the adaptation test. (one day)
4. family present/absent/refuses + `asked`/`answered` logging + help-seeking test. (one day)
5. long-term memory test (uses the box-backed diary: the moved thing's day must be fetched at night). (half a day)
6. transfer test with the toybox, kept out of all lessons (assert in homelife that no lesson ever targets 'toybox'). (half a day)
7. night sampler weights. (one hour)
8. 6A validation: 4 fresh days with tests every 2 days, disposable, under /app/local, like life 5's.

## 5. What stays frozen
net5.py, think.py, stereo.py, the ladder stages 1-5, mastery CORE. The 6A tests are added to LATER until a life has passed them once.

## 6. Open points for the owner
- Should branch A (life 5 continued) start when life 5 reaches the ladder's stage 3, or at a fixed day (30)?
- The pod runs one life at a time: A and B cannot run together. Proposal: A runs; B runs only on days A tests (A's test day is ~40 min).
- The 'toybox' word: it is in the baby WID already (said in life 4). Keep the word, never the lesson.

## Status 2026-12-12 12:30 UTC (built in /app/workspace/living-net6, a code copy; life 5 runs on living-net untouched)
- DONE step 1-4 world: lab/patch_6a_world.py (second switch per room, broken switch 20% of days from day 8, family out 20% of days
  from day 12, refuses 15% of asks from day 12, held tries 15% from day 8, lit starts 10%; diary flags blocked/asked/failpress;
  asked_log). Smoke-tested: press at a broken switch does nothing, the person uses the other switch, both switches render.
- DONE ladder: lab/patch_6a_ladder.py (held / lit / nobody-home tries; none count for promotion). Smoke-tested: ask -> light,
  refused, nobody, no ask, lit-and-left-alone wins, press in a lit room loses.
- DONE tests (code): lab/patch_6a_tests.py -> school/run_life.py world_tests(): control3 (own/carried/blocked readout),
  askHeldDark/Lit/Nobody + askAppropriate, brokenPressFirst/Last + brokenWin2 (net vs random), newRoomNet/Random (toddler wing).
  First run on the life5-val self: /app/local/checks/world_tests.log.
- TODO step 5 (memory after 7 days: needs a movable thing in the baby home), step 6 (toybox transfer test in the toddler world),
  step 7 (night sampler weights for failed presses and asks), mastery LATER entries, step 8 (4-day validation), the noncontingent-help
  control life (branch C).

## Status 13:00 UTC
- DONE step 5 memory world (lab/patch_6a_memory.py: the phone moves every 10th day from day 10, 7 quiet days; test memory7 with eyes
  closed, needs a move >= 7 days back) and step 6 transfer instrument (askToyboxHidden vs askBallVisible, toddler world, counts words).
- DONE step 7 night sampler (net5.sleep: moments within 10 of a failed press or an ask are 25% of the picks when any exist; st['hot']).
- DONE mastery: control3, askHelp, brokenSwitch, newRoom in LATER (measured, never asked for the move).
- world_tests on the life5-val day-4 self: 5.4 min. control3Balanced 0.82 (chance 0.33; a linear readout of its state, which also holds
  the inputs: it says the state carries the information, not that the self judges it), askHeld all 0 (it says no words yet), broken 0
  presses (press rate 0 at day 4), newRoom 0/0. The instruments run; the numbers wait for a self that presses and speaks.
- Fixed on the way (both copies; life 5 picks it up at its next restart): view_stop +0.55 instead of +0.15 so a 0.5 m walk step cannot end
  below the picture (the phone at 0.9 m was named only from one of its two visits).
- RUNNING step 8: 4-day validation, /app/local/runs/life6a-val (living-net6 code, fresh self, tests day 2 and 4).
- TODO: branch C (noncontingent help) as a flag --help_random in the family answers; the viewer's words for 'today:' events; a 6A
  entry in the lab panel (runs.json 'life6a' with code dir living-net6: the controller must learn a per-run code dir).

## Status 13:00 UTC — day restructure applied (living-net6)

Patch `lab/patch_6a_day.py` applied and compiled (homelife, talk, run_life, world). Smoke results, baby profile:

| | moments | free (self-driven) | ladder tries | of which by day (curtains) |
|---|---|---|---|---|
| life 5 as lived (days 5–8) | 276–365 | 7–8 % | 4–5 | 0 |
| 6A day 1 (seed 9) | 524 | 48 % | 22 | 18 |
| 6A day 1 (seed 10) | 597 | 52 % | 22 | 18 |
| 6A day 12 (seed 9) | 536 | 47 % | 45 | 18 |

Changes in this step: switches on a per-life wall position (`_vary_switches`), curtains close for day tries (`DAY_TRIES` 16, window 6.5–19 h, 3 tries per visit at stage 1, 2 above), stage-3 dim 0.33, free blocks with put-downs, press boost 0.5 (≤ day 10) / 0.25 (≤ day 20) / 0 in `talk.py` only while `in_try`.
Open: the 4-day validation on this code has not run yet (the earlier one on the pre-restructure code was stopped at day 2 for it). Life 5 at day 9: nights 8 and 9 both rolled back, 0 own presses, stage 1.

## Status 14:05 UTC — 4-day validation on the restructured code: PASS

`/app/local/runs/life6a-val`, 13:03–13:56 UTC, 51 min beside life 5 (OMP 2), peak 4.1 GB, no Traceback.
"tests left no trace" at 1297 (day 2) and 2951 (day 4) moments. All 6A test keys present (control3*, askHeld*, broken*, newRoom*).

| day | moments | free (self-driven) | ladder tries (stage 1 / 2 / 3) | night |
|---|---|---|---|---|
| 1 | 524 | 231 | 22/22 won at stage 1 → stage 2 that evening | kept 13.5 → 5.41 |
| 2 | 773 | 364 | 5/5 · 3 of 12 · 0 of 1 | kept 6.86 → 5.89 |
| 3 | 868 | 316 | 3/3 · 2 of 13 · 0 of 1 | rolled back 6.19 → 6.31 |
| 4 | 786 | 390 | 3/3 · 1 of 14 · 0 of 1 → back to stage 1 (0 clean of 12 at stage 2) | kept 6.53 → 6.51 |

Day-4 test: ladder1Net 1.0 (random 0.5), pressRateNet 0.02, lightOnNet 0.083, namesLit 0.22 (chance 0.125), depthTwoEyes 0.88, control3Balanced 0.94, agencyBalanced 0.5, askHeld* 0, brokenWin2 0, newRoom 0.08.
Probe `/app/local/checks/ladder1_probe.py`: in all 12 stage-1 test episodes (no boost, no try-out presses) the self presses at its first step, logit 1.65–1.80 — a learned press at the switch, where life 5's self pressed 0 times at days 4, 8 and 12. The stage-1 wins by day are mostly boosted try-out presses (press_boost 0.5 ≤ day 10); `clean` needs the net's own press as well, so the climb to stage 2 on day 1 rests on that; stage 2 (walk to a named thing) is the real wall now (1–3 wins of 12–14 a day, none clean).
Life 5 meanwhile: nights 8–12 rolled back, 13–15 kept, 16 rolled back; self frozen between nights 7 and 13. Night probe on a copy (`/app/local/checks/night_probe.py`) running.

## 14:25 UTC — why life 5's nights roll back: the learning rate, not a training term

Probe on a copy of life 5's self after day 16 (`/app/local/checks/night_probe.py`, `night_probe2.py`; one night each, same seed, the yardstick always the full held-out loss, before 5.91):

| night | after | |
|---|---|---|
| full night as in life (lr 2e-3) | 5.937 | +0.5 %, kept only by the 1 % tolerance |
| core only | 6.277 | worse |
| core + ears / + eyes / + stereo / + echo-mouth / + voice decoder | 6.39 / 6.54 / 6.27 / 6.10 / 6.28 | all worse |
| full night, lr × 0.3 (6e-4) | 5.650 | −4.4 % |
| full night, lr × 0.1 (2e-4) | 5.733 | −3.0 % |
| core only, lr × 0.3 | 5.595 | −5.3 % |

So no single term is the culprit: at 2e-3 the big self (H 512) overshoots once its loss is near the floor; life 4 (H 256) lived with the same rate. The extra terms only diluted the core's step (shared gradient clip), which is why the full night looked less bad than core-only.
Done: `--lr` in run_life (both copies; a loaded optimizer gets the asked rate), `lr` as a night knob in the controller (`--lr` from the run's entry in runs.json), life5 entry set to 6e-4. Life 5 needs a stop at a day end and a 'continue' launch to take it (the controller too must be restarted for the new launch code).
Last variants: core only lr × 0.1 → 5.678; full night 4 steps at 2e-3 → 6.137 (fewer steps do not save it: it is the rate); **full night lr × 0.3 with 24 steps → 5.413 (−8.4 %)**. Life 5 continues with lr 6e-4 and 24 night steps (night settings; stop asked 14:19 UTC, continue via `/app/local/runs/life5_continue.py`). 6A runs get the same (`life6a_val.sh` has `--lr 6e-4`).
14:26 UTC: life 5 stopped after day 20 (self saved 14:24), continued as pid 78135 with `--lr 0.0006 --steps 24 --init_self` (controller restarted, pid 78122). Days 1–20 at 2e-3 stay as lived; from night 21 the new rate.

## 15:00 UTC — 6A call: the family answers its call at the light

Finding (life 5 day 6, `/app/local/checks/day6_*.py`): its loudest sounds of the day fall on the light-on moments, the listener files them as mumble (7/7 neighbours, 0.93; closeness to a real 'on' 0.004), so the family never answers them. The user hears them as "on". Clips for the ear: `viewer/data/checks/life5-day6-no-word.wav` (first six = the light moments) and `life5-day6-heard-as-yes.wav`.
Added to living-net6 (not life 5): when a light goes on in its room, the next 4 moments are 'fresh' (`light_fresh`); a loud call of its then (no word understood) gets `['yes', 'light', 'on']` back and the praise flag, with the usual 0.8 chance of the person listening; once per light event (`call_stats`). talk.py passes `loud` (its sound picture above the listener's min_loud). Unit check OK; the talk path checked in-process on the validation self (below).
Smoke (1 day, `/app/local/runs/life6a-smoke`, user-granted): day 1 514 moments, night kept 13.44 → 8.71 at lr 6e-4 / 4 steps; the end test crashed in the toybox test: `ToddlerLife.hear_robot()` had no `loud` argument → fixed (passes it through). World tests rerun on the validation self: 5.1 min, all keys incl. toybox, no error. The day record of the smoke was not saved (crash before the save), so the per-day call count comes with the next full run; the in-process talk check gave 18 calls / 14 answered in 400 moments.
Life 5 day-28 test (lr 6e-4 since night 21): ladder1Net 0.583 (random 0; days 4–12: 0), lightOnNet 0.125, pressRateNet 0.09, understood word in the test: 'on'; hearFamily 0.026 (chance 0.01).

## 16:20 UTC — life 5 at day 30: the press is fragile

Day-28 test: ladder1Net 0.583. The full battery on the day-30 self (`/app/local/checks/battery_now.py`): ladder1Net 0.0, lightOnNet 0.0, pressRateNet 0.046, namesLit 0.224. Nights 29 and 30 were both kept (held-out loss 4.22 → 4.15, 4.43 → 4.26) and still undid the press. The night judge is the whole prediction loss; the press is one small term in it, so a night can improve the judge and lose the skill. Thinking is not the cause (probe `think_veto_probe.py`: wish and thought-over choice identical, both 0/12 on the day-30 self).
For life 6: a behaviour term in the night judge (held-out moments where it pressed: does the press head still say press?) or a kept probe at stage 1 after each night; proposed to the owner, not yet built.

## 16:35 UTC — press guard built (living-net6), thinking plan written

`net5.py`: `_judge2(held)` = held-out loss + press recall on held moments whose press brought the light (`_press_stats` collected inside `_loss`); `_night` undoes a night when the loss is > 1 % worse OR the recall was >= 0.3 and fell by > 0.2 on >= 8 such moments (`press_guard`); `st['night']['press']` = {before, after, n}, `why` = 'loss' | 'press'.
Probe on life 5's day-16 copy (`press_guard_probe.py`, lr 6e-4, 24 steps): held loss 5.91 → 5.41, press recall 0.0 → 0.36 on 42 moments: the numbers come out, and one night at the right rate builds the press from nothing. Branch check (`press_guard_branch.py`, fake judge: loss better, recall 0.5 → 0.1): see log.
`talk.py` (6A) notes per free moment wishPress / chosePress / planned (life 7 plan, step 1: data only). Plan: `lab/LIFE7-THINKING-PLAN.md`.

## 16:50 UTC — viewer ready for life 6
- index.html: second switch per room, dead first switch red, closed curtains = dark ceiling plane, legend sentence. Module block passes node --check; live viewer loads life 5 day 34 with no console errors (life 5 frames carry no curtains/switch2, so the new code is a no-op there).
- living-net6: world.describe() gives switch2 + movable, liveview frames carry curtains/broken/things (smoke: room 0 switch2 (1.0,0.1), phone movable, check dict ok).
- Press guard branch check: fake judge loss 5.9->5.5 but recall 0.5->0.1 => night undone, why=press, weights restored True.
- Life 6 start WAITS for the audit report from the owner (owner instruction 16:40). Then: stop life 5 at a day end (needs grant) and run life6a_start.py. A 4-day validation on the final living-net6 code is still wanted first.

## 17:20 UTC — the owner's read-only audit (12 Dec) checked and acted on
Verdicts on its claims, against the code and the live data:
- CORRECT: the day-20 battery scored stage 1 at 12/12 BEFORE the rate cut (my earlier note said pressing came after it; wrong). Stage 1 since: 3/12, 7/12, 0/12 (day 32). Press rate day 32: 23% of steps, 2/24 wins = the walker.
- CORRECT: a failed own press at the switch earned the light the carrier brought two moments later (`_lit_ahead` looked 5 moments ahead whoever drove). 97 of 98 failed tries ended that way. FIXED in living-net6: credit for an own move ends at the hand-over (first carried moment).
- CORRECT: a restart rebuilt the house (seed + age), reset the calendar (day 0: press boost 0.5 again, no broken switches) and lost the phone's move. FIXED: home.json is saved beside self.pt (switches, day, moved things, the dice) and restored with --init_self. Round trip checked.
- CORRECT: the test cadence counted days since the restart; the 7-day memory probe only fell on a battery day (first at day 28, phone moved again on 20). FIXED: cadence on life days; `memory7_tests` runs alone on the evening the quiet week ends (day 17, 27, ...) into log['probes'].
- CORRECT: the guard scored any executed press (carried demonstrations too) and only recall. FIXED: own presses when >= 8, else any ('who' in the night record); a night whose false-press rate (press said where no light came) rises by > 0.25 to > 0.5 on >= 16 moments is undone, why='overpress'. Branch checks: overpress -> undone + restored; press fall -> undone; small rise -> kept.
- CORRECT: the thinking evening test got no last command, the direct one did. FIXED: both get it now.
- CORRECT: the wish/choice note was only written at free moments. FIXED: at every moment (the first command after being carried included).
- NOT CHANGED (life 7 / later): paired trials from copied state, request credit separate from light credit, the stage 2 lesson redesign, the agency test calibration, the overlapping held windows (noted for a later night-code change).
- Night steps: life6a_start passes --steps 24; runs.json life6a now also carries night_steps 24 so a watchdog relaunch keeps it.
Code before the patch: /app/local/checks/{net5,run_life,talk}.pre_audit.py. Patch: lab/patch_audit_6a.py; checks: lab/check_audit_6a.py, lab/check_audit_guard.py (log /app/local/checks/audit_guard.log).
STILL TO DO before birth: a fresh 4-day validation of this exact code beside life 5 (needs the owner's grant), reading: 'press' dicts with who/false, a 'probes' entry cannot appear before day 17 (so only check it runs: force a phone move in a unit run), home.json written on test days, a restart from day 4 continuing the same house (acceptance test from the audit, page 6).

## 17:55 UTC — scene words (the owner's observation, made measurable)
The owner saw in the viewer that life 5 expects the family's word before it is said ('dark' in the dark, 'light' at the switch, 'on' after, 'stop' when carried, 'water' at the tap). Checked on the recorded days: at quiet moments (nothing heard now or the moment before) with family speech within 3 moments, the top expected word is among it: day 6 59% (shuffled 10%), day 20 42% (3%), day 32 51% (2%), day 34 34% (2%). No test measured this. Added (lab/patch_scene_words.py, living-net6 + viewer):
- run_life: scene_word_score() per day -> talk['sceneWord'] {n, hit, shuffled}; scene_word_tests() in the battery (sceneWordNet / sceneWordShuffled / sceneWordN, a test day with the family, home never lived in).
- liveview: frame 'own' = the word its sound came closest to; viewer bubble shows '🗣 ~word' when said but not accepted; header 'expects to hear'; day table column; tests table row.
- live_logs (both copies): perDay 'sceneWord'.
Validation run life6a-val2 (started 16:40 UTC, pid 117988) runs the code as it was at its start (audit fixes in, scene words not): night 2 record carries press {'who': 'own', 'false': [...]} as intended.

## 17:20 UTC — second audit note (scene words) checked and acted on
- CORRECT: the 51% needs stronger yardsticks. scene_word_score now also gives 'shuffled' among eligible moments only, 'const' (best single word) and 'routine' (best word per dark/carried context). Life 5 recorded days: day 32 hit 51% vs routine 42%, const 38%, shuffled 26%; day 35 49/39/37/18; day 39 37/36/34/20. So most of it is the family's routine; the net's edge over the routine is 1-9 points. Reported as such.
- ADDED: per day 'on' sounds in the dark / lit / with 'light' in mind (the audit's 17/17 link), and WHY it spoke per frame (urge / explore / think / echo), in frames, day table and viewer note.
- TO VERIFY on the restart run (frames on): the audit's claim that the daily 'own' word equals the top internal word on vocal frames (mouth = state, or a logging artefact?).
- NOT NOW (life 6 world / life 7): the delayed-caregiver request experiment (asks again when nothing happens, stops when helped), the four-channel viewer, semantic transfer tests. Noted in LIFE7-THINKING-PLAN.md.
