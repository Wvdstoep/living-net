# Life 7B steps 5-7, the battery item, the records, the live sound; the viewer's play copies (2026-12-13)

All in `/app/workspace/living-net7b` (the 7B code copy; life 7A runs the old code untouched). Every patch script is idempotent and keeps
a backup under `/app/local/checks/life7b/pre_<step>/`. Tests are scripts: `PYTHONPATH=../living-net-eval/pylib python3 tests/<file>.py`.

## 7B.5 night learning that keeps what it knows (patch_life7b_night.py, tests/test_night7b.py)
- the held-out loss is also read per skill: place, words, act, talk, feel, look, dfeel (`parts` in the night record, before/after)
- retention: a night that makes place, words, act or talk more than 15% AND 0.02 worse is undone (the absolute floor came from the regression: a word loss 0.00005 -> 0.0001 undid healthy nights) (`why: retain:<parts>`), whatever the total says
- a smaller shared update after a rejection: the learning rate halves (floor 0.25 x base), kept nights grow it back x1.25 (`lr` in the record)
- balanced replay: moments with speech near it (15%) and moments it spoke (10%) get their share of the replay windows (`replay` counts)
- NOT done: whole-episode validation. The held windows are still every 10th start (12 moments each); an echo game or a lesson is not held out whole.

## 7B.6 the action-conditioned feel forecast (patch_life7b_dfeel.py, tests/test_feel7b.py)
- `out_dfeel`: state + a command -> how D,S,A will CHANGE at +1 and +4 moments (tanh, targets x5 because the changes are 0.01-0.1)
- trained each night from the diary (the command decided at i is the `own` of moment i+1); detached from the core like the feel head
- feel_report adds dmae1/dper1, dmae4/dper4 (its error vs 'no change'); `feel_plan` turns on at a night where it beats 'no change' at both
  horizons, off again when it does not; saved with the self
- the planner (think.plan) adds feel_plan_w x gain to a candidate's worth: less need is good, a little contact too (`feelGain` per candidate)
- toy check: with a rule 'forward raises need', the forecast beat 'no change' after 7 nights and forward candidates lost worth against waiting

## the first-reply battery item (patch_life7b_firstreply.py, tests/test_firstreply7b.py)
- a word said ONCE, nothing asked; its first sound within 6 moments scored by the strict family listener, the unseen-speaker listener and
  its own word head; `firstReplyRate` = how often it says anything at all; `firstReplyConf` prompt -> heard; chance 1/words
- runs in every battery after the hold tests; viewer METRICS: firstReplyStrict (dashed chance), firstReplyRate (dashed: by its word head)

## consequence records with ids (patch_life7b_cons.py, tests/test_cons7b.py)
- each decision opens chain `id` (per day) with `actor` (self / carrier) and `expires` (index + 20); the next moment adds reply, bump, praise,
  feel, lit; when settled: lit5, after, and `by` = who brought the light (self or carrier pressed; other = nobody near pressed)

## the nightly word-recognition replay (patch_life7b_hear.py, tests/test_hear7b.py)
- `_hear_loss`: many speakers say a first word; from the sound alone (no word beside it) the word head must name it; hear_w 0.3 each night
- toy check: two made-up words, 60 steps: fresh clips named 20/20

## 7B.7 the odometer (patch_life7b_odo.py, tests/test_odo7b.py)
- eyes closed: tick(closed=True) adds up the body's movement (forward, sideways, turn) and the moments since the eyes closed; one more
  core input (16 + on-flag, appended last, zero for an older self); reset at the first open-eyed moment
- at night the blind stretches carry the same odometer from the diary's body sense, and the place is always hidden there: the room must
  be filled in from the path (the loss that asks for a map). Life 7A ran --blind 0.3 but had no odometer and no forced place loss there.

## the live view (patch_life7b_livesound.py, tests/test_live7b.py) - the user's request
- live days now carry its inner sound (its mouth from its state, every moment; `mindLoud` per frame) and its thinking (the plan it kept,
  read out in words by school/thoughts.py as `think.line`, and the inner voice it heard while it thought; `thought.wav`, `think.heard`)
- run_life sets Talk.explain when the live view is on and gives the live view the family's listener
- the viewer's live refresh carries mind/thought; the sound note says these come with the 7B code. Days life 7A already lived cannot get
  them afterwards: the states of those moments were not kept.

## the viewer: play with any kept day; C1 gone (patch_viewer_play.py, lab/play_selves.py)
- a self is saved once a day and overwritten, so only kept copies can be played with: from now on the self of every TEST day is kept at
  `<out>/selves/day-NNN/self.pt` (the 7B code copies it itself; for the running 7A the hourly watchdog copies it via lab/play_selves.py)
- each kept copy is a play-only entry `<run>/day-NNN` in viewer/lab/runs.json (the controller's play action takes any run key with a
  self.pt; no controller restart needed); `viewer/data/play/selves.json` lists them for the viewer
- viewer: a game mark behind such days in the day list, a 'play with this day' button in the day line, and a picker of all kept selves in
  the play card (was: one button, the newest self of life 4). Kept now: the newest self of life 5, 6A, 7A, and 7A day 52.
- C1 (real photos through a frozen copy, every 10 days) is out of the viewer; the controller's c1_due still exists in code but only fires
  for life 5, which is not living.

## open
- the pre-existing failure of tests/test_lessons_echo.py (lesson step counter) is from the 7A ladder rework, not 7B
- whole-episode validation (7B.5); lit views in the night replay; a reward for the think step (only if asking for light stays at zero)

## regression (2026-12-13)
run in the 7B code: test_signals7b, preserve7b, hold7b, ladder7b (19 ok), night7b, live7b, feel7b, cons7b, firstreply7b, hear7b, odo7b, feel7, records7, play7, family7, echo7, tests7, think, talk: all ok after the retention floor fix.

## 2026-12-13 viewer + sound additions (after the 7B-cont launch)
- 3D view: a stacked label above the robot's head (purple = its thought in words from think.line, yellow = what it spoke, grey "stayed quiet"). lab/patch_viewer_mindtag.py.
- The legend in the 3D view collapses to a small pill (bottom right, remembered in the browser). Backup /app/local/checks/life7b/index.pre_legend.html.
- "Sound: the HOUSE from outside": homelife builds `self.house` (mono, every source at one level, no distance / wall / head: things, the family's words, bumps, the rolling ball) next to the ears mix; liveview adds its own voice and writes base-house.wav -> ep['house']; run_life hands the home to the live view. lab/patch_life7b_house.py, tests/test_house7b.py. The running life (pid 425744) keeps the old code: the track appears from its next (re)start on.
- SOUND ONLY (decided by the user for the next life): net.word_in False cuts word ids, speaker tags and the held word id at the core's input; ids stay night targets. run_life --sound_only (saved in the self's shape), lab runs.json 'sound_only': true. lab/patch_life7b_soundonly.py, tests/test_soundonly7b.py (strict leak check: the state does not change with ids / tags / hold, only with the sound). Regression after it: soundonly7b, hear7b, night7b, firstreply7b, live7b, hold7b, signals7b, preserve7b all ok. The plan for life 8 is lab/LIFE8-PLAN.md.
