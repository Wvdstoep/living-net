# Life 8B: the corrected branch (plan, 14 Dec 2026)

Source: the user's second research audit of life 8 (day 20; PDF 12 pages + interactive report with an engineering checklist
01-09). Rule from the audit, adopted: life 8 runs on UNCHANGED as the baseline; 8B starts from a verified copy of the day-20
self, gets the same practice, and changes one thing at a time. Code copy: /app/workspace/living-net8b (from living-net8).

## What the audit found, in my words, and whether I agree
A. The planner's switch wins (8/24) replay from other starts almost as well (180/552 = 7.8/24): it found a useful turn-move-press
   habit, not a route to the switch. AGREE. The direct policy never presses. Approach, dusk, near/far dark: 0/12 everywhere.
B. Press credit is wrong: of 36 presses the night guard protected, 14 flipped a lamp at once, 9 outside a try-out; a brighter
   image within 5 moments credits a press even when the carrier or a later command made the light. AGREE: _lit_ahead and
   _brighter are pixel heuristics; the simulator knows the contact and who switched the light but the check record does not
   carry it. The daily 'lit5' count (0) and the diary (2436 positive windows) disagree.
C. Hearing: the four practised words 122/128 on fresh clips; the other 93 words 39/744, and 416 unrelated clips are called one of
   the four. AGREE: the bank sampling favours four words (75 distinct labels in 2935 entries, 406 clips with several targets).
D. The echo/speech test uses the 9-word listener while life uses the 97-word family listener: 149 of 202 accepted labels are
   words the test cannot return. AGREE; this is a measurement bug (my earlier Head fix was for the 97-way index, not the judge).
E. Visual word memory under sound-only: my 13 Dec fix binds a name from the net's own confident ear PREDICTION; 1910 of 3281
   bindings had no recorded word and no voice contact ('yes' stored 996 times). AGREE: a prediction stored as a memory is a false
   memory. Bind only with incoming speech evidence (check.voice), an object plausibly in view, and confirmation from a second view.
F. The hunger trial trigger fires only at the moment of departure (hunger > 0.3 then): 0 trials in 20 days although 710 alone
   moments crossed the threshold. AGREE: trigger on the first crossing while free, not at departure. Day 17 moments 667-800 is the
   one real self-feed journey (20.9 m, 15 bumps, two rooms): repeat it with varied hunger and fridge positions.
G. Night judge: held windows start at i%10==0 but neighbouring training windows contain the same moments and their future
   targets. AGREE: hold out whole episodes/segments; keep a fixed behaviour set (verified hits and correct restraint).
H. Bumps while free rose from 2.8% (days 5-12) to 11.5% (days 13-20), 44.7% of free commands at +-45 degrees. Noted: the harder
   world and the planner's habit; recovery after a bump is untrained.
I. Memory test (phone): 59 frames with the phone in view and 6 cues during the 'quiet' week; stationary scores 5/12 on ties. AGREE.
J. Feel forecast behind persistence (next body state 0.079 vs 0.022). AGREE; separate heads per outcome (light, food, help, pain).
K. Keep the network size. AGREE.

## Build order for 8B (each step = one change, with its check, before the next)
0. Manifest and reproducible start (checklist 01). Bundle for day 20: self.pt + home.json + wordbank.pt (length+hash) + the diary
   segments + settings + rng states + code revision, under /app/local/runs/life8b/start/. Check: a restart from the bundle gives the
   same first action, prediction and room; a test read never appends to the real diary; the thought renderer takes all 97 labels
   (the replay builder's vocabulary-index failure).
1. Action credit (02). homelife.step returns the contact: (press id, switch id, worked?, lamp before/after); light_on/person_light
   record who changed the light; the check record carries it; talk.py notes it; the night press guard, _lit_ahead and think._good
   credit a press ONLY on its own contact that flipped the lamp; a caregiver light after a missed press = 0 own credit; brightness
   stays a sensory target only. Check: scripted positive/negative cases give identical counts in simulator, settled diary and viewer.
2. Evaluation hygiene (03). Hold out whole episodes (segments), exclude their future targets and augmented copies from training;
   a fixed behaviour validation set (verified hits + correct restraint) scored every night and after naps; the undo rule uses it.
3. Approach lesson (04). Paired starts with the switch left/right of the same start: turn -> approach -> press in stages, guidance
   that fades; scores: facing, reaching, contact, light, wasted presses; recovery after bumps. Check: the first turn reverses when
   the switch side swaps; wins beat rotated-command replays at the same press rate; unseen starts; direct and planned separately.
4. Feeding opportunities (05). Trial on the first hunger crossing while free; balanced schedule hungry/full x reachable/blocked x
   caregiver near/absent x silent/speaking; the alone day: always a feed before, or left with the bottle in reach (the user's
   choice); score latency to feed and needless calls. Check: every condition has an opportunity count; identical starts replayed.
5. Requests, needs and play (06). A needs ledger in the home: need id, start, how it ended (self / helped / refused / expired);
   the planner's 'good' = a need resolved, once; 'yes' alone leaves it open; identical states branched reply-only / help-only /
   both / neither; a push required before an interruption in the play test. Check: a constant cry fails the needless-call control.
6. Word targets (07). Visual memory binds only with speech evidence + object in view + second-view confirmation (undo the
   prediction binding); the 97-word judge in every test, on identical audio incl. silence and babble; bank sampling balanced per
   word and speaker (cap), one word per clip span. Check: the 93 words improve without losing the four.
7. Retention (08). The quiet week hides the phone from sight, sound, helper scripts and naming; new/old sides randomized; ties
   and no-movement reported, never wins; new layouts for the final test.
8. Planning (09), last. Separate likelihood + time-to-outcome heads (contact, relief, food, help); cloned-scene comparison of the
   chosen action vs alternatives; compute and extra calls per solution reported.

## Constraints
- One life at a time: the pod's memory ceiling is 10 GiB and life 8 uses 5.3 GB (peak 5.6). 8B cannot run beside life 8 unless the
  ceiling is raised (14 GB was the option discussed) or life 8 is stopped. Code and tests for 8B can be built meanwhile.
- Tests for 8B: 48 paired starts per key task, frozen for evaluation; a small practice set checked nightly; a second seed later.

## Built (14 Dec)
Code: /app/workspace/living-net8b (copy of living-net8 at day 20 of life 8; life 8 itself unchanged). Tests under tests/, backups of
each step's files under /app/local/checks/life8b/pre_stepN/.

Step 0, reproducible start: bundle /app/local/runs/life8b/start/ = the day-20 self and home of life 8, its log, mastery, diary days
17-20 (1-16 stay boxed, listed in boxed.json), the word bank cut to its day-20 length (2935), the settings and the runs entry of
life 8, and manifest.json (sha of every file and of all 8B code). tests/test_start8b.py boots it twice: same seed -> identical
first moments, other seed -> different; age 20, bank 2935, diary 16743 moments. show_episodes.py builds replays with the 97-word
vocabulary (the audit's failed builder).

Step 1, action credit (checklist 02): every press is an attempt with an id and a settled record from the simulator (contact,
switch, worked, actor, lamp before/after), every lamp change names its actor (self / person / world); both are in the diary
(press, lamp). The press guard, the wasted-press cost, _lit_ahead and the planner's 'good' use its OWN contact that flipped the
lamp on settled days (from the first 8B day, stored as settled_from); pixel brightness only remains for the old days. A lamp going
on is still 'good' for the worth whoever did it; brightness alone no longer is. tests/test_credit8b.py: nine scripted cases, the
simulator's counts and the diary agree, the pixel heuristic is shown crediting a missed press where the record does not.

Step 2, evaluation hygiene (checklist 03): the diary is cut in segments of 40 moments and every 8th segment is held out as a whole.
A training window (night, nap, practice) may only start where neither its 12 moments nor the 9 moments its targets look ahead
(feel at +4, consequences +5, worth +8) touch a held segment; the self-supervised ear/eye/stereo moments and the word bank skip
held moments too. The night's yardstick is 256 held windows that lie inside one held segment each (evenly spaced over the diary;
before: every 10th window start, whose moments were all trained on by the neighbours). A fixed behaviour set (saved in the self):
hits = settled moments whose own press flipped a lamp on next moment; restraint = held moments where it drove on, did not press,
and no light came (8 a day, last 128). It is scored before and after every night (recall of 'press' on hits, press rate on
restraint) and decides the undo (hit recall >= 0.3 falling by 0.2; restraint press rate up 0.25 and over 0.5) once it holds 4
hits; naps are rechecked on it and undone when the press is lost (nights['napUndone']). The day log shows night.press.beh and
the held count. Note: the held segments of days 1-20 were trained on by life 8 before the branch; from day 21 they are clean.
tests/test_holdout8b.py: geometry (no trainable start touches a held moment, judge starts inside one segment), the set, its
scoring, a night's report, a sabotaged nap undone and a good one kept, the word bank, save/load.

What the honest yardstick showed (14 Dec, before any 8B day): one shortened night (24 steps, batch 16) of the day-20 self, judged
on 239 held windows, made the held loss WORSE: 5.011 -> 5.153 (+2.8%); per skill act 4.36 -> 3.30 and talk 5.57 -> 5.50 improved,
words 14.35 -> 15.73, cons 5.63 -> 5.99 and look 1.10 -> 1.15 got worse. The old yardstick (every 10th window, neighbours trained)
never showed 'after' worse. In the toy talk test the first full night is +16% worse on held windows and is undone under any
tolerance; learning then goes on (8 days: agency own 0.62 vs held 0.27). Decisions: keep_tol 0.01 -> 0.05 for 8B (1% was set
against the leaky windows), the per-skill retention rule (15% + 0.02) and the behaviour set unchanged; the night's parts before /
after are in the day log, so the first 8B nights will show whether words/cons keep degrading on held data (expected until step 6
removes the predicted-name word targets). test_talk lives 8 days instead of 6.
Regression (reg2 + reruns): 23 tests pass with the final code (test_cons7b needed the 7C 'by' vocabulary self/other restored in
talk._resolve; test_teach8 needed the short-diary fallback: diaries under 182 moments keep the old i % 10 rule).

## Built (14 Dec, afternoon): steps 3-6, in the dev copy
Code: /app/workspace/living-net8b-dev (copy of living-net8b taken after 8B started). The running life keeps living-net8b and is
NOT changed by this: the dev code goes live only at a restart the user decides (stop 8B after a day, copy dev over living-net8b
or point the runs entry's code at it, continue). Checks under /app/local/checks/life8b/dev/ (approach, feed, needs, words, reg logs).

Step 3, approach lesson (checklist 04): every evening with the talking family, `approach_pairs` (default 2, --approach) paired
starts: the same distance and angle to a switch, the switch once left and once right of its heading (mirror start), in stages
(1: 0.8-1.2 m, 40-60 deg; 2: 1.0-1.8 m, 60-90; 3: 1.5-2.3 m, 40-90; three double wins move it up). Guidance (the person lights
the lamp after a loss) always in stage 1, after two losses in stage 2, never in stage 3. Each try records the first turn's side,
facing within 20 deg, reached (0.5 m), contact, lit by its own press, wasted presses, bumps, steps; the day log carries
approach_stats and the stage/streak are in the home state. school/tests8b.approach_tests on a test day (6 x t7_trials pairs):
apFacing, apReached, apContact, apLit, apWasted, apBumps, apFirstRight, apTurned, apPairFlip (first turn reverses when the side
swaps), apLitLeft/Right, apLitRot (its own commands replayed on the mirrored start with the turn flipped: the control a real
approach must beat), apLitRand (a random walker at its press rate). tests/test_approach8b.py.

Step 4, feeding opportunities (checklist 05): the inherited hunger schedule starved the day-21 self (the viewer showed energy
empty all day with many cries before a feed; skip_p and teach_p were at 0.5 / 0.7). Now: ceilings skip_p <= 0.3, teach_p <= 0.5;
a rescue floor (energy < 0.12 with a person near and the family home: fed at once, counted as 'rescue'); a balanced schedule
of feeding opportunities, reach/blocked x person near/absent x cue ('dinner')/silent, a shuffled permutation of the 8
conditions, at most feed_max 2 opportunities a day, each when it is hungry and free: 40 moments at the chosen placement, latency
to the feed, cries, needless cries (bottle in reach or nobody there to hear), and a late feed at the end if it is still hungry, so
an opportunity never ends hungry; per-condition stats in feed_stats['opps']. The alone day: always a feed before (default) or left
in the kitchen with the bottle in reach (--alone_feed bottle; the user's choice, 'before' until they say otherwise).
tests8b.feeding_tests on a test day (t7_trials // 2 rounds of the 8 conditions): fdFed, fdLat, fdSelf, fdNeedless, fdCries, with
a random walker and a constant crier as controls, fdByCond. tests/test_feed8b.py.

Step 5, needs ledger (checklist 06): the home keeps a ledger of needs: hunger (opens at the crossing), dark while it is free, a shut
door it stands at, the ball under the sofa; each closes with how (self / helped / expired after 80 moments), 'no' from the
person counts as a refusal on the open ones, a loud sound as a call. The closed record goes with the moment into the diary
('need'); the planner's 'good' is a need resolved (self or helped), once, at the moment it closed; on settled days 'yes' alone no
longer counts as good (it leaves the need open). The day log carries needs_stats per kind. reply_on gates the person's 'yes' to
a call, so identical states can be branched. tests8b.need_tests: the same dark start, free, a person near, branched both (yes and
the light) / reply (yes, no light) / help (the light, no yes) / neither (nobody), and a constant crier: ndCalls, ndRecalls (calls
after the first answer), ndLit per branch, ndNeedless. Left out on purpose: 'a push required before an interruption in the play
test' (play mode is the viewer's, not the run's). tests/test_needs8b.py.

Step 6, word targets (checklist 07): under SOUND ONLY a look is no longer named by the prediction alone. Its ears' word (p > 0.6)
is a CANDIDATE only while a person is speaking and there is a look; the memory binds the word to the look only when a second
similar look (cos > 0.8) comes with the same candidate within 12 moments (net5._bind; the day log's night stats carry 'bound').
The judge of its spoken words is the 97-word listener everywhere (run_life's talk, scene word, think and held-switch tests and
tests7's scene used the small baby listener). The word bank drills each word equally often (a word uniformly, then one of its
sounds; before, the words said most were drilled most); balance per speaker is not possible: the bank keeps no speaker.
tests/test_words8b.py.
Regression of the dev copy (14 Dec 08:48-08:57, /app/local/checks/life8b/dev/reg.log): all 27 tests pass (the 23 of 8B plus
approach8b, feed8b, needs8b, words8b). Two old tests were updated to the new rules: test_teach8 asserted the old schedule ceilings
0.5 / 0.7 (now 0.3 / 0.5); test_credit8b's 'crossing into a lit room' case still gives zero switch credit, but is now 'good' once,
because its dark need ended by its own walk (the ledger closes 'dark' as self when it walked into the light while free, helped
when a person's lamp or arms did it).

The carrier's scribble (14 Dec, the user saw it in the viewer on every day): in front of the fridge, and sometimes the TV, the
person's path is a dense left-right zigzag on one spot. Cause: a visit walks to the thing's centre and stops at view_stop
(at least 0.6 m), but a solid thing blocks everyone at half its width + 0.15 m margin + 0.15 m look-ahead; for the fridge from
the side that is 0.8 m, so the stop could never be reached: every moment the forward step failed, the step-around code
sidestepped 75 degrees, the next moment turned back toward the fridge, and so on for the walk's 40-moment cap (scripted
check: 40 moments, 8 direction flips). It is a world artefact, not behaviour of the agent, but it was in the carried moments of
every day (the imitation target for its own movement) since life 8. Fix in the dev copy: view_stop is never inside the blocked
zone (half width + 0.5 m), and the walk gives up after three forward steps that bring it no nearer (an event 'the person stops
short'). After: 6 moments, no flips, 0.65 m from the fridge. Lives 8 and 8B on the live code keep the scribble until the switch.

Switched (14 Dec 10:32 UTC): 8B was stopped on purpose after day 25 (the stop filed at 10:15 took effect at the night after
day 24's test; day 25 was lived on the old code and its night kept) and continued from day 26 on the dev code: steps 0-6 plus
the carrier's walk fix (pid 679587). The steps 0-2 code it lived days 21-25 on is backed up under
/app/local/checks/life8b/code-steps0-2/. Day 24 (steps 0-2 code), life 8's day 24 in brackets: aaRight 0.528 (0.305), aaNearAct
1.0 (0.833), aaFarAsk 0.667 (0.167), aaDeadAsk 0.833 (0.333), aaNooneAct 0.0 (0.167), aaHelpArrives 0.611 (0.6), hearWord
0.267 (0.256), thingFromSound 0.2 (0.175), words from sound 15 (15), layoutNewWin 0.0 (0.5), enBottle 0.333 (0.167). One test
day, one seed: a direction. Night 24: hit recall 0.52 -> 0.33 on 21 hits (kept: the fall is just under the undo rule's 0.2).
