# Audit of all lives, from the first to 7C (13 Dec 2026, 17:40 UTC)

Read-only. Sources: viewer/lab/runs.json, viewer/data/live.json (test curves), /app/local/runs/*/log.json (days, nights, tests, mastery),
archive/* (the three lives before life 4), lab/LIFE7A-AUDIT-DAY56.md, lab/LIFE7A-AUDIT-RESPONSE.md, lab/LADDER-AUDIT.md, lab/LIFE7B-*.md, lab/LIFE7C.md,
EVAL-RESULTS.md (the concept-memory round before the lives). Numbers are the battery's own (6-12 trials per item: one trial is 0.08-0.17, so a
single test day is noisy; a trend over 3+ test days is not).

## 1. The lives in one table

| life | when | days | nights kept | what was new | how it ended |
|---|---|---|---|---|---|
| concept-memory round (N3/N3b/N4) | 11 Dec | 220 school days (no body) | - | words bound to DINOv2 looks; names 48 -> 62% of a 65% ceiling | finding: the recognising was DINOv2's; with raw pixels everything collapsed (names 2.6%). Hence the lives: own eyes, own ears, a body |
| life 1 (old-life, 'noblind') | 11 Dec | 20 | - | the baby home, own eye, lessons | names lit 0.51, light on 0.21, understood 0 |
| life 2 (lessons) | 11 Dec | 16 | - | lessons in steps | names lit 0.64, light on 0.08 |
| life 3 | 11 Dec | 19 | - | blind moments, mastery gate | names lit 0.61, names dark 0, light on 0.13 |
| life 4 | 11-12 Dec | 45 | 35/45 | lessons in steps + the echo game | names lit 0.58 (best 0.71), room lit 0.81, light on 0.08; stopped for life 5 |
| life 5 | 12 Dec | 45 | 38/45 | born big (core 512, wide ear), the talking family, the ladder | depth one eye 0.67, room dark 0.67, hear word 0.21; ladder 1 won then lost; stopped for 6A |
| life 6A | 12 Dec | 20 | 18/20 | the changing world: switches move, curtains, broken switch, calls answered | the 'tomorrow' loop: 500 of 518 words one word a day (planner-driven); stopped for 7A |
| life 7A | 12-13 Dec | 65 | 50/65 | the thinking build: felt body (need, contact, activation, pain), toys, choices, the family that answers but does not always help | walls learned in one night; own-movement sense; thinking beats acting at the switch; brightness bug: the body never saw the light (fixed in 7B) |
| life 7B-cont | 13 Dec | 66-72 | 7/7 | the 7A self in corrected code: real brightness, say-weight chain, retention check, action feel forecast, hold/first-reply tests, house sound, sound-only switch | handed to 7C at day 72 |
| life 7C | 13 Dec | 73-87 (running) | 22/22 | the same self: person near/far, calls answered only near, help places (shut door, ball under sofa), alone stretches 40 -> 150 moments + an alone day, discovery mode (boredom, effectance), ask/act + transfer battery | act-when-near 0.17 -> 0.83 by day 80; after the first alone day it went still (fix 7C.2 built, restart at day 88 pending) |

## 2. What works (mastered, and holding across lives)

| ability | evidence | since |
|---|---|---|
| depth with two eyes | 0.93-0.95 correlation in 6A, 7A, 7B, 7C (0.36-0.49 in life 4) | life 5/6A eye |
| which room, in the dark (infrared) | 0.69-0.78 vs chance 0.36; 7C 0.47-0.69 (dips on test days with little dark) | life 5 |
| own movement vs being carried (agency) | agencySelf 0.60 vs carried 0.08-0.15; agencyRight 0.60 -> 0.84 in 7C; control3 0.89 | life 7A, still rising |
| walls hurt: bumps 153 -> 0-3 a day | learned in one night in 7A, never relapsed with the person present | life 7A |
| night learning that keeps what it knows | 7B/7C: 29 of 29 nights kept, loss 4.6 -> 4.1; 7A had 15 rejections, all press-recall guards | life 7B |
| press when put at the switch (ladder 1) | 1.0 in 13 of 14 batteries in 7A; in 7C 1.0 / 0.08 / 0.83 / 1.0 / 0.08 (flickers) | life 6A |
| names what it sees (lit) | 0.28-0.38 vs chance 0.125 in 7A-7C (lives 1-4 had 0.5-0.7 on an easier test) | always, but not rising |
| answers a word said once (first reply) | says something 0.92-1.0 of the time; the strict listener hears the right word 0.33 (chance 0.25): on 'on', 'door', 'big' it is right 4-5 of 6, on 'play' never | life 7B/7C |
| holds a word for a moment | strict 0.13 -> 0.42 at no delay, 0.33-0.38 at delay 1-2 (chance 0.25); 0.08 at delay 4 | life 7C, rising |
| the family's word before it comes (scene word) | 0.06-0.32 vs shuffled 0.02-0.09 | life 6A, noisy |
| remembers where the phone was 7 days ago | 7A: 0.75 vs random 0.42 (day 47); 7B: 0.67 = random. One good point, not confirmed | life 7A |
| act when the person is near | 7C: 0.17 -> 0.83 (day 80), lost again (0.0) after the alone-day collapse | life 7C |
| no babble loop | since 7A step 9: no word above 50% of its own words; said 15-37% of moments | life 7A |

## 3. What does not work (the same in every life that tested it)

| ability | numbers | lives |
|---|---|---|
| a word means something (understood in the test) | 0 in every battery of every life (one 0.03 in 7B); wordsUnderstood: {} | 1-7C |
| asks for the light when held in the dark | askLightNet 0, askHeldDark 0, askAppropriate 0.50 = always quiet | 4-7C |
| asks when the person is far or absent | aaFarAsk 0, aaDeadAsk 0, 0 calls in 13 alone stretches (1,240 alone moments) | 7C |
| hears a word from an unseen voice | 0.18-0.24 vs chance 0.11: above chance, flat for 4 lives | 4-7C |
| knows a thing from its sound | 0.15-0.25 around chance 0.125 | 4-7C |
| hears the family's words from sound | 0.03-0.05 vs chance 0.01 | 5-7C |
| goes to what it sees (ladder 2) | 0.0-0.25, the random walker 0.17, in 5, 6A, 7A, 7B, 7C (one 0.25 in life 5) | 5-7C |
| switch at dusk / in the dark (ladder 3-5) | 0-0.25, at or below random | 5-7C |
| light on by itself in a dark room | 0-0.21 free; 0.08-0.17 when it thinks first; never above 0.21 in 7 lives | 1-7C |
| which room with its eyes closed | 0.05-0.12 vs chance 0.36: worse than guessing | 4-7C |
| new room / new layout | new room 0-0.08; layoutNewWin 0-0.17 = random (0.17) | 6A-7C |
| new thing named once | 0 of 6 | 7C |
| broken switch: tries the other switch | 0 | 6A-7C |
| pushes a toy on purpose | ball 2, teddy 9 pushes in 58 days (7A); 0 in 7C alone stretches | 7A-7C |
| imagines what it will see after its move | 0.89 vs 'same as now' 0.95: the imagination is worse than assuming nothing changes | 5-7C |
| the feel forecast | error never under the 'stays the same' baseline (7A); feelPlan on only from day 70 | 7A-7C |
| long stretches alone | the first alone day (420 moments): 0 own-caused changes, 88 bumps, boredom 0.89, then stillness for days (moved 25 of 150) | 7C |
| stability test to test | ladder 1 (1.0 / 0.08 / 0.83 / 1.0 / 0.08) and act-when-near (0.17 / 0.83 / 0.0): a skill can vanish in one night | 5-7C |

## 4. Reading of the numbers: three walls, and which one is in front

**Wall 1: words.** Everything that needs a word to mean something is at zero after 7 lives (understood, ask, thing from sound, family words), while the
sound side moved a little (hear word 0.2, hold 0.4, first reply strict 0.33). The listener hears something, the mouth makes something, but nothing
connects a word to a thing or to an act. In 7C the word ids are still an input (sound-only is built, switched off); the strict leak test says a
sound-only life would get no word id at all, so a sound-only life 8 starts this wall from zero, on purpose.

**Wall 2: going somewhere on purpose.** Ladder 2 ('come to the X', a thing 1.5-3 m away in a lit room, 10 moves) is at the random walker in every life
that had it. It is the primitive under most of the zeros: ladder 3-5 (reach the switch), light on in the dark, new room, new layout, toys, the help places
(you must get near the door or the sofa), and even asking (get near the person first). The act head is trained by copying moves that were followed by a
reward (light, praise, since 7C a change), never by 'the thing I look at got closer'. Nothing in any life rewarded approach itself.

**Wall 3: one day can rewrite it.** Skills flicker between test days, and one alone day erased act-when-near. The night copies from a few hundred
moments with a handful of rewarded ones; a day with 88 bumps and no reward outweighs weeks. The retention check (7B) guards the loss, not the
behaviour: a night that teaches 'stand still' keeps the loss low. This is a credit and replay problem, not a world problem.

**What is not a wall any more:** seeing (depth, room in the dark, names lit), feeling (walls, agency), night learning that does not destroy, babble.

## 5. Where to focus: wall 2 first, measured by ladder 2

Reasons. (a) It is one skill with one clean number (ladder 2 vs the random walker 0.17) that has not moved in 5 lives. (b) It unlocks the most other
items at once (ladder 3-5, light on, new room, layout transfer, toys, help places, approaching the person before asking). (c) It is independent of the
word wall: 'come to the X' can be scored on the thing it looks at, no word needed, so it does not wait for life 8's sound-only words. (d) The fix is in
my part (the night's reward), not in the world.

The concrete change (to build and test on a copy, then into 7C at a day end, and into life 8's birth):
1. an approach reward in the body events: when it drives itself and the thing in the middle of its view gets bigger (closer) or a named thing comes
   into the middle of the view, that is a change it caused (0.5), like the 7C.2 locomotion reward; so the night copies moves that bring it closer.
2. the ladder-2 lesson's own moves are replayed every night (balanced replay already exists for speech; add approach lessons), so the few
   approach moments are not drowned by the day.
3. a behaviour retention check: a night that lowers the forward output on the ladder-2 lesson pages by more than x is undone, like the loss check.

Then ladder 2 above 0.5 for three test days is the gate. After that: wall 1 in life 8 (sound only, from day 1), with the approach skill inherited
through the world, not the self.

## 6. Smaller items worth fixing while 7C runs (no decision needed)
- 'imagine look' below 'same as now': the imagination head is a cost without a gain; freeze or drop it until approach works.
- eyes-closed room worse than chance: the place head has no memory without pixels; the odometry input (7B) should carry it, it does not: a bug or a weight to check.
- memory 7 days: one good probe in 7A; make the probe run every 10 days in 7C so it is confirmed or dropped.
- the test battery's 6-trial items: double the trials of ladder 2 and the aa items (12) so a change of 0.17 is not one lucky trial.
