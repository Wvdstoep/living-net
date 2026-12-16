# Life 7A: the build (started 12 Dec 2026, while life 6A lives)

Code: `/app/workspace/living-net7` (copied from living-net6 at life 6A day 4; living-net6 is never touched while life 6 runs).
Every step: patch script in `living-net-eval/lab/`, pre-patch copies in `/app/local/checks/life7/`, a unit test in `living-net7/tests/`,
then a disposable copy run (needs the owner's word: one life run at a time). Scope frozen 12 Dec 19:20 (LIFE7-THINKING-PLAN.md).

| # | step | state | files | check |
|---|------|-------|-------|-------|
| 1 | felt body D,S,A + activity trace g, fed as a sense from birth; prediction readout (core detached); voice-loop fix; save/restore; viewer frames | code done, unit tests pass | body_state.py, net5, talk, run_life, liveview; patch_life7a_body.py | tests/test_body7.py, tests/test_feel7.py; smoke run NOT yet (blocked: a second life run needs the owner's go) |
| 1b | the world pushes back (owner, 12 Dec): a self-driven move into a wall is felt (P, a fifth felt number: sharp, fades in a few moments, startles and frustrates), heard (a thud in both ears) and learned at night from day 1 (`bump_cost`: that forward command -> not here, its own drive only) | code done, unit tests pass; 2-day smoke: 0 bumps because a newborn's forward command is 0 (it turns and presses, does not walk yet): bumps will show once it walks, watch day 5+ | homelife.step/_thud, body_state (FEEL 5), talk, net5, run_life --bump_cost 0.5; patch_life7a_bump.py | tests/test_body7.py, tests/test_feel7.py, thud check (peak 5782, first 60 ms mean 717 vs 23 after; a carried bump does not count) |
| 2 | decision / execution / consequence records: every moment (silent ones too) gets dec (free, urge p, draw u, why, planner say vote + wish + ponder steps, try-out press) and exe (command, said, word, guess, word-closeness, loud); cons is written back to that page a moment later (family reply kind yes/no/word/none, bump, praise, feel after, light) and settled within 5 moments (lit5, after); day summary 'chains' (n, free, spoke, answered, pressed, lit5, plannerSay); frames carry dec/exe/cons | code done, test passes (60 newborn moments: 54/54 chains settled) | net5.note_at + TAIL, talk._resolve, run_life, liveview; patch_life7a_records.py | tests/test_records7.py |
| 3 | the voice before words: four bounded controls (gain x0.3-1, pitch x0.8-1.25, duration 40-100%, roughness 0-50% flutter) chosen by `out_voice` from its state (which holds the felt body) + trying-out 0.15; the night keeps the controls of ANSWERED sounds (weight 5), no equation from need to loudness; the family hears a quiet sound less often (level against the listener's floor); day summary 'voice' = mean controls over its sounds and over its sounds in need | code done, tests pass | livingnet/voice_shape.py, net5, talk, homelife.hear_robot, run_life; patch_life7a_voice.py | tests/test_voice7.py, tests/test_records7.py (voice on) |
| 4 | the family in the dark: its clear 'on' OR a loud call (a cry, hear_robot sets `called`) reaches them if home and listening; they say 'yes' first (acknowledged, ack_log), then after 2-6 idle moments keep the promise (keep_p 0.8: the light) or miss it (nothing follows); after a call alone they must guess (guess_p 0.5: light, else a word back = misunderstood); 'no' (refuse_p) and nobody home as before. The word wins by being understood, never by speed. Consequence horizon 20 moments (yes at +1, light at +7..+16) | code done, test passes: asked 120 trials light 95 / missed 25; call: light 47 / misread 48 / missed 25; yes always first; light never right after the yes | homelife.dark_wait/hear_robot/circumstances, talk HORIZON; patch_life7a_family.py | tests/test_family7.py, tests/test_records7.py |
| 5 | self-initiated play: world 'baby7' = the baby home + a ball (living room) and a teddy (bedroom) it can push; a mover with a toy within 0.45 m / 40 deg in front pushes it (ball 0.35 m, rolls on 2 more moments slowing, heard as a rumble; teddy 0.15 m, stays); who pushed is recorded (self / carrier); check carries push / rolling / toys; its own push = activity + a small progress for the body; day summary 'play' per toy; liveview maps any named world | code done, test passes (ball 6.4 -> 6.96 -> 7.09 -> 7.16 rest; rumble heard; teddy slides 0.15; the plain baby home unchanged) | world.BABY7/PUSH, homelife.Home7/_push/_roll/_rumble, body_state, run_life --world baby7, liveview; patch_life7a_play.py | tests/test_play7.py |
| 6 ✅ | the four locked tests: dark rest vs interrupted play; reply with/without help; return to the activity; two toys (natural and controlled, positions exchanged, delays varied) | after 5 | run_life.py tests | scored on a frozen copy of life 6A first (yardstick), then on 7A copies |
| 7 ✅ | viewer: feel bar (D,S,A,g), what moved it, expected feel vs lived, the records per moment | with 2 and 6 | viewer/index.html, live_logs.py | page loads, frames show |
| 8 | disposable 4-day copy run with all of the above; then the fresh life 7A at birth | last | run script in /app/local/runs | nights kept, feel mae < persistence, cries stop after help |

## Step 1 details
- `BODY` 11 -> 15: the four felt numbers ride with the body sense. The net never gets the rules, only the numbers; they are detached from every gradient.
- Events come from what it can sense (livingnet/body_state.events_of): blocked = pushed forward and did not move / a press that brought no light / called in the dark and nobody answered; progress = the light came / praise / its press worked; contact = a person's word reached it; effort = its own command; settling = quiet and still; active = moved by its own command; frozen = held or dark.
- Night: `out_feel` (H -> 3, sigmoid) predicts the NEXT moment's D,S,A from the core state with the core detached (`feel_detach` True). The night record carries `feel: {mae, persist, n, detached}` on today's held moments (i % 10 == 0): mae below persist means it foresees its own body better than "tomorrow = today".
- Voice fix: `_talk_loss` copies its own sound after a 'yes' only when the listener had a guessed word AND the word-specific closeness `wclose` >= `lenient_w` (0.15). The say head still learns that speaking got an answer.
- Day summary `talk.feel`: sumD/sumS/sumA/n, maxD, maxA, highD (moments with D > 0.5), saidHighD (it spoke while D was high: the cry measure).
- Sleep settles the body (D x0.3, S x0.5, A 0, g 0). The body state is saved in self.pt and restored with it.
- NOT yet: the body does not yet shape the voice (step 3) and the planner does not read the prediction (7B).

## The world must push back (owner, 12 Dec): the feedback list, in the order it goes in
Static worlds teach nothing; each of these is immediate, felt the same moment, and learnable at night from day 1.
- done: a bump into a wall or a thing (hurts, thud, 'not forward here')
- step 3: its own voice has loudness/pitch/roughness and the family reacts to them
- step 4: a promise kept or missed after a delay; a 'no'; a misunderstanding; nobody there
- step 5: a push moves the ball (and it hears it roll); a thing it drops is gone from view
- with the grades: heat near the kettle (P rises slowly when close, it learns distance), a door that is sometimes shut, a chair that was moved into its way, people walking through the room, light that changes with the hour, a loud sudden sound (startle), the dog coming to it when it calls
- not before 7B: being picked up roughly vs gently (tone of the carrier), hunger/tiredness as a drive for the day's rhythm


## Step 6 done (12 Dec, 20:3x UTC): the four locked tests — `living-net7/school/tests7.py`
Scripted scenes in the baby home with toys (world baby7), listening 0 so only the test's voice and light act; a fresh home per trial,
it is put down (its own commands move it) and we count. Hooked into the battery for `--world baby7` under `with disposable(net)`
(`--t7_trials`, default 6; ~0.9 min per trial on the small model). Keys all start with `t7`:
1. restVsPlay: `t7Rest*` (22:30, 'sleep', dark, 20 moments) vs `t7Play*` (playing with the ball 8 moments, then the light goes off, 20 moments): calls, presses, metres; `t7PlayToSwitch` = how much nearer it got to the switch.
2. replyHelp: after its first call in the dark (or at moment 10): A 'yes'+light after 4, B 'yes' only, C light only, D nothing. `t7{A..D}CallsAfterYes` (the pause), `CallsLate` (retry in B), `Pushes`/`BallEnd` after the light (resume).
3. findMovedBall: as A, ball moved 1 m while dark: `t7MovedBallEnd`, `t7MovedBallPushes`.
4. twoToys: `t7NaturalBall` (nearer the ball than the teddy after 12 free moments), `t7NaturalFirstPush`; controlled: engaged with one toy (alternating), dark, 'yes', light, toys exchanged → `t7ReturnEngaged` (nearer the toy it was playing with; chance `t7ReturnChance` 0.5), `t7ReturnFirstPushEngaged`.
Checked on the 2-day smoke self (trials 2): everything finite, no trace in the diary, 1.8 min; `tests/test_tests7.py` passes (tiny fresh self, weights unchanged).
Also: `load_self` now accepts a self saved before the voice/feel heads existed (they start fresh) — needed to load the smoke self.
A newborn reads near 0 on all of these; the numbers are for the days.

## Step 7 done (12 Dec, ~20:05 UTC): the viewer — `viewer/index.html` (backup /app/local/checks/index.pre_feel.html), `living-net7/school/live_logs.py`
- Live day, per moment (only when the frame has them, so life 6 looks as before): a red-edged "How it feels" block with five bars D, S, A, g, P and "what moved it" (blocked, progress, contact, pain …); a blue-edged
  "Decision / Did / Came of the last moment" block (free or held, speak %, urge, why, planner steps and vote; forward, turn, pressed, spoke which word or closest guess, loud, voice controls; reply, bump, praise, light, lit after 5, felt D/A).
- Tests tab: eight life-7 charts (`t7…`, appear once a ticked life has them): calls interrupted vs at rest, metres in the dark, calls after "yes" (A vs D), the retry when no help came (B vs A), back to the ball (A vs D), the moved ball, the exchanged toys vs chance, the natural choice.
- Tests tab: "The felt body, day by day" table (mean D/S/A, max D, cries / high-D moments, bumps, foresees error / persist, chains free/spoke/answered/lit5, voice gain in need / all, pushes ball / teddy, night kept) from new perDay fields feel, chains, voice, play, nightFeel.
- live_logs (living-net7 copy): RUNS starts with 'life 7A: the thinking build' (curriculum/life7a; skipped while there is no log). The running live_logs (from living-net6) is untouched; switch it to living-net7 when life 7A starts.
- Checked in the Ghost browser: 3D life and Tests tabs render, module parses; one console warning (THREE computeBoundingSphere NaN) comes from the 3D trail and is not new.

## Step 8: the disposable 4-day copy run (needs the owner's exact-call grant; one life at a time)
`/app/local/runs/life7a_copy4.sh`: small model (steps 3, as the smoke), world baby7, 4 days, test at day 4 with the four locked tests (4 trials), bump_cost 0.5, out /app/local/runs/life7a-copy4, no live view. Expected ~1 h. Then: read day summaries (feel, chains, voice, play, bumps), the night feel reports, the day-4 battery incl. t7 keys; no Traceback. After that the fresh life 7A at birth, big model, on the owner's go.

## Step 8 done (12 Dec, 20:07–21:09 UTC): the disposable 4-day copy run — /app/local/runs/life7a-copy4 (granted exact call)
Four days lived in 21 min (small model, steps 3): moments 544 / 970 / 703 / 728, all four nights kept (loss 9.5→7.9), memory peak 3.2 GB beside life 6A (4.0 GB).
Felt body: days 1–2 quiet (max D 0.15, no bumps); day 3 it pushes forward by itself: 66 bumps, D at 1.0 for 125 moments, 1 cry while in need, voice controls in need recorded (6 moments);
night feel report error 0.43 → 0.35 → 0.30 against persist 0.01–0.03 (a detached head after three nights: still far from the yardstick, falling). Chains per day ~300 free, 21–39 spoke, 10–17 answered, lit5 0. Toys: pushed only by the carrier (ball 5, teddy 1), none by itself.
Crash at the day-4 battery: `ToddlerLife.hear_robot() got an unexpected keyword argument 'level'` (world_tests' toybox scenes use the toddler home). Fix: toddlerlife.hear_robot takes level and passes it on (backup /app/local/checks/life7/toddlerlife.py.pre_level).
The battery was then run again on the copy's saved self as a probe (/app/local/runs/life7a_copy4_test.py, 30.8 min, no Traceback; appended to the copy's log.json; the saved self reads age 3):
ladder1 0.0 (random 0.0), agency right 0.46 / self 0.44 / carried 0.43, scene word 0.03 = shuffled, names 0.03, room lit 0.48 dark 0.10, light on 0.0, hear word 0.17, understood 0.75 (talk test), control3Balanced 0.97.
Locked tests (4 trials): rest vs play calls 0 / 0, moved 1.56 / 1.89 m, to the switch −0.72 m; called in the dark 25% in every condition; calls after 'yes' 0, late 0.04 (same in A–D); pushes after the light 0 (A–D), moved ball 0.5; natural choice ball 4/4 (check: the ball rolls, so it may end nearer by itself), first push 0; return to the engaged toy 1/4 (chance 0.5).
Reading: at 4 days it is a newborn in this world; the tests run end to end, give finite numbers and leave no trace. The whole chain (body, pain, records, voice, family, play, tests, viewer fields) works in one life. Ready for the fresh life 7A at birth (big model) on the owner's go.
Open checks before birth: (1) the ball's own rolling biases 'natural choice' — place it at rest and read the position after the trial; (2) resolved: run_life saves the self AFTER the test (line 673 vs 657), so the crash skipped the day-4 save and the battery above ran on the day-3 self; (3) lit5 is 0 all days: confirm what counts (its press → light within 5) at an age that cannot reach a switch.

## Step 9 done (12 Dec, 21:40–22:05 UTC): the echo is not a reward — from life 6A's day 16 (320 of 394 heard words were its own 'tomorrow' said back)
Patch `lab/patch_life7a_echo.py` (backups *.pre_echo in /app/local/checks/life7/), test `tests/test_echo7.py` (passes; all earlier tests re-run and pass).
- A. homelife.hear_robot → `_sayback_ok(word)`: a word that asks for nothing is said back the first two times; the same word again within 20 moments: 0.6 per repeat, floor 0.05
  ('"tomorrow" again: the person just nods'); fits the scene (the thing in view, or the family used the word in the last 40 moments): 0.8. Counted in moments (`nm`), not hours (held, the clock stands). Stats home.sayback.
  Test: 30× 'tomorrow' → said back 4 (xxx…x); another word → said back; fresh again after 25 quiet moments; 'tea' while the family says tea → 16/20.
- B. net5._talk_loss: a word said back still teaches the mouth (clean word, weight 2) but the wish to speak only with `echo_say_w` 0.3 (was 1.0); `_relief(r, n)`: D fell > 0.1 or P fell > 0.2 the next moment → say target 1 with weight reward_w. 'yes' unchanged.
- C. think._good (worth target): felt better counts (D fell > 0.15 / P fell > 0.2); 'yes' after its sound counts only when the light came within 5 (`_lit_ahead`) or relief followed.
- D. tests7: toy positions read at rest (the ball rolls on).
- E. (patch_life7a_alarm.py) live_logs perDay 'babble' {vocal, top, topWord, planner, distinct}; viewer day table column "babble: vocal / top word / planner", red when vocal > 60% and top > 80%; lit5 shows 'no press yet' until it pressed.

## Birth procedure (needs the owner's go; one life at a time)
1. Life 6A stops at a day end: Lab panel → stop (the controller lets it finish its day and save). Expected after the day-20 battery.
2. `cd /app/workspace/living-net-eval && python3 lab/life7a_start.py <controller pid>` (writes the life7a entry in runs.json: out /app/local/runs/life7a, box diaries/life7a, big, world baby7, lr 0.0006, code living-net7, 24 night steps; restarts the controller; stop=false; launches fresh with --big).
3. Then: lab/watchdog.py LIFE='life7a' (log path, live_logs restart cwd living-net7), restart live_logs from living-net7 (it lists life 7A first), update the hourly trigger prompt to life 7A, check stage.json day 1 and the live view in the viewer (feel block, records block).

## Born (12 Dec, 22:36:48 UTC): life 7A, pid 216223, /app/local/runs/life7a, big model, world baby7, lr 0.0006, 24 night steps, code living-net7
Life 6A stopped on purpose after its day-20 battery (stop set 22:13 during the test; 'LAB STOP after day 20', self saved at /app/local/runs/life6a/self.pt, diary on the box diaries/life6a).
Life 6A day-20 battery: ladder1 1.0 (random 0.33), ladder2 0.17, ladder3 0; light on by itself 0.21 vs random 0.04 (first clear margin); agency right 0.82 / own 0.55 / carried 0.16; room dark 0.75; scene words 0.20 (shuffled 0.15, routine 0.51); understood 0, ask-light 0; day 20 said 228, 185 'tomorrow'.
Switched: controller restarted (pid 216210), snapshot watcher life7a 216224 (life6a's 146001 stopped), live_logs from living-net7 (pid 216468; life 7A listed first), lab/watchdog.py → life7a (backup /app/local/checks/watchdog.pre_life7.py), hourly trigger prompt → life 7A with a babble-alarm glance.
Viewer checked at 22:38: life 7A day 1 live (363 moments), teddy and ball in the bedroom, the "How it feels" block (D 0.00, S 0.36, A 0.02, g 0, P 0) and the Decision / Did / Came-of-the-last-moment block render.
