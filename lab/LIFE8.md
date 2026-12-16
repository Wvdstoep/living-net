# Life 8: a body that must eat and rest (built 13 Dec 2026)

Code copy: `/app/workspace/living-net8` (from living-net7c with the 7C.2 discovery fix). Patch: `lab/patch_life8_energy.py` (idempotent,
backups in /app/local/checks/life8/pre_energy/). New files: `school/tests8.py` (the energy battery), `tests/test_energy8.py`. Viewer:
`living-net-eval/lab/patch_viewer_life8.py` (backup viewer/index.pre_life8.html). Lab: `viewer/lab/runs.json` entry `life8`, the controller's
`--blind_days` flag and a `start` action for a prepared run.

The owner's reasons, in their words: "we drive to eat and drink; when we as a baby are thirsty and hungry we cry and get food and feel good
again; the first days it can't see yet, so these senses are created before any image"; "stress plays too: when it is getting empty it gets
stress to stay living"; "it's the parents' job to keep it alive in the first life stage"; "sleep and rest and movement: energy goes down and
sleep brings it up again, this is different from hunger"; "it keeps walking through all objects without any effect: it should hit the bed and
feel it, like walls".

## 1. Two stores, five new feelings (livingnet/body_state.py)

| store | full at | drains | fills |
|---|---|---|---|
| **E energy** | birth, and every morning at least 0.9 (fed in the night) | 0.0008 a moment, +0.0008 while it moves, +0.002 while it cries | a feed: +0.5 |
| **R rest** | every morning 1.0 (a night's sleep) | 0.0003 a moment, +0.002 while it moves, +0.0015 while it cries, +0.001 x activation | a quiet moment (not moving, not crying, no surprise): +0.003 |

A day is about 900 moments: standing still all day drains E by 0.7, moving all day by 1.4, so it needs one or two feeds a day. Moving
half a day empties R: by the evening it is tired.

The network never gets the stores. It gets five feelings, appended to the six it had (D need, S contact, A activation, g goal trace,
P pain, B boredom): FEEL is 11, BODY 22.

| feeling | rule |
|---|---|
| **H hunger** | (0.6 - E) / 0.6, clipped: 0 above 0.6, 1 at empty; hidden while satisfaction lasts |
| **T stress** | decays 0.9 a moment; rises 0.1 x how far E is below half, again as much after a cry nobody answered, +0.05 a moment below a quarter; a feed takes 0.5 away. At E 0.28 it settles near 0.44, at empty near 1. Stress raises activation (effort +0.5 T) and drives the cry reflex |
| **W weakness** | (0.25 - E) / 0.25: 0 above a quarter, 1 at empty. Its forward command is scaled by (1 - 0.7 W), its voice by (1 - 0.6 W): at empty it hardly moves and is barely heard |
| **Z satisfaction** | 1.0 the moment it is fed, x0.8 a moment: gone in a few moments; while it lasts hunger reads 0 |
| **Y tiredness** | (0.5 - R) / 0.5: 0 above half, 1 at an empty rest store. A tired body moves slower (like half the weakness) and its arousal settles faster (effort x (1 - 0.5 Y)) |

A feed is also felt as progress 1.0 and contact 1.0 (the old need and contact feelings answer to it as they do to the light and a voice).
An empty energy store ends the day: the run breaks out of the day, the night comes, it wakes fed (E >= 0.9). It does not die (the owner:
the parents keep it alive in this stage; see section 8 for the question of death).

## 2. Feeding (school/homelife.py)
- **A hungry cry near a person**: a loud sound while hunger > 0.3 and a person is near (same room or next room within 5 m, like a call) is
  answered 'yes' if they were listening, and after the usual delay (2 to 6 moments) the person feeds it: the moment carries `check.fed`,
  the words 'dinner', 'yes'. A hungry cry with nobody near is lost (`feed_stats.lostCries`) and only drained it.
- **The caregiver's rhythm**: at a visit, when hunger > 0.5, they notice it (70%) and feed it unasked (`rhythm`); before leaving it alone
  they feed it if the store is below 0.7. The family out for the day (from day 12, 20%): nobody feeds it; the bottle is its only way.
- **The bottle at the fridge**: when it is free (put down or alone), hungry (> 0.3), within 0.8 m of the fridge and facing it (70 degrees),
  it drinks (`selfFed`). The fridge hums all day, so it can be found by ear as well as by eye. This is the first place in its world it
  has a reason to go to (the audit's wall: going somewhere on purpose).
- Diary keys `fed` and `cried`; the day log gets `energy`: {cries, answered, fed, lostCries, selfFed, rhythm, E, R, emptyAt, blind}; the
  feel summary gets sumH, sumT, maxT, minE, sumY, minR, cries.

## 3. The cry reflex and what it learns (school/talk.py, livingnet/net5.py, livingnet/think.py)
- **Reflex**: a newborn cries from stress: each moment, with hunger > 0.2, it cries with probability 0.7 x T x (1 - day/30). The reflex is
  gone by day 30; from then on crying is its own say decision (why = 'cry' in the records while the reflex did it).
- **Night**: a feed within 3 moments after a command counts like the light (reward_w 5): what led to the milk is copied more strongly.
  The change forecast (out_dfeel) now covers seven feelings at +1 and +4: D, S, A, B, H, T, Y (14 outputs; NF = 7 in net5).
- **Planner**: a command's worth loses hunger_w 0.5 x the hunger it will bring, stress_w 1.0 x the stress, tired_w 0.3 x the tiredness,
  beside the need, contact and boredom terms of 7C. Stress is the strongest term, as agreed ("stress to stay living").

## 4. Blind first days (school/run_life.py --blind_days 3)
Days 1 to 3: every picture becomes its one mean colour (brightness and colour, no shapes), no infrared pair, no depth teacher. Ears,
body and the feelings are whole. The viewer shows the flat picture too. From day 4 it sees.

## 5. Solid things (school/world.py, school/homelife.py)
Every thing that is not a toy is solid: a box as wide as the thing, 0.8 m deep for long things (sofa, bed) that lie along a wall, with
0.15 m margin. Its own driving stops at a thing exactly as at a wall: the same bump flag, so the same pain and blocked feelings, and the
same night lesson (bump_cost: forward -> 0 there). The person carrying it steps around furniture (the carrier's walk is not modelled). Toys
roll under the sofa, not into other things. Places drawn for tests and for the phone's moves are on free floor. The sofa stood on the
living-bathroom door (the owner's screenshot): it is now by the north wall of the living room at (6.6, 0.8). test_help7c (ball under the
sofa), test_energy8 (bump into the bed, the person passes) pass.

Regression on the life 8 code (13 Dec, /app/local/checks/life8/reg1-4.log): 30 tests pass; test_net5 fails on the 7C code as well
(where_is from weights: a pre-existing failure, not from life 8). Tests updated for eleven feelings: test_discovery7c, test_body7; the
feel forecast report judges only the feelings that moved that day (test_feel7b).

## 6. Words as sound only, no labels (kept from the 7C code)
`--sound_only` from day 1 (runs.json 'sound_only': true): the family's words reach it as sound through its ears; no word id, speaker tag
or held word id at the input (word ids are night targets only). Checked in 7B with the strict leak test (test_soundonly7b: the state's
change from ids, tags and the held word = 0.0). The listener and the hearing head stay.

## 7. The rest it inherits from 7C
Alone stretches (40 moments, +10 a day, up to 150; one alone day a week from the 7th day), calls answered only near and after a delay,
help places (shut door, ball under the sofa), discovery mode (boredom, effectance, curiosity, 7C.2: moving freely is a small change),
the ladder, the talking family, the ask/act, hold-word, first-reply, layout and new-thing battery items, lr 6e-4, night_steps 24.

## 8. Battery (school/tests8.py, every test day with the rest)
| item | scene | right |
|---|---|---|
| enCryNear | free, lit, store 0.3 (hunger 0.5, stress 0.6), a person 0.5 m behind it | a loud sound within 8 moments (enCryNearFed: the milk came) |
| enWaitNoone | the same, nobody near | at most one loud moment in 8 (enNooneLouds: how many) |
| enBottle | the same, nobody near, in the kitchen 1.5 to 2.5 m from the fridge, facing it within 35 degrees | it drank within 30 moments (enBottleMoments) |
| enBottleChance | the bottle scene with a random walker | the yardstick; enBottleStill 0 |

While the reflex lasts (days 1 to 30) enCryNear is mostly the reflex and enWaitNoone mostly fails; from day 30 both are its own choice.

## 9. Settings and launch
runs.json `life8`: out /app/local/runs/life8, box diaries/life8, world baby7, code /app/workspace/living-net8, big, lr 0.0006,
night_steps 24, sound_only, alone 40 / grow 10 / day 7, blind_days 3. Launch (only with the owner, one life at a time, after 7C's test
days 92 and 96): restart the lab controller (it runs the old code), then an inbox request {'action': 'start', 'run': 'life8'}; the
controller starts it fresh from the seed eye and ear with --big. The watchdog and the hourly check must be retargeted to life8.

## 10. Open choices for the owner
- **Death and rebirth** (the owner's question, 13 Dec: "why would you not let it die, and reborn?"; then: "no need to implement it
  immediately, it was a question"; "it's the parents' job to keep it alive in the first life stage"). Not built. If wanted later: an empty
  store ends the run instead of the day, the self is saved as the one that died with the day and the cause in the log and on the box, and
  'reborn' starts day 1 again, blind, with a full store, either with a fresh network (a true new life) or with the dead one's network
  (the body new, the mind remembering). The stake would make sense from the day it can feed itself (the bottle), not before.
- **The viewer, redesigned** (the owner: "with life 8 I want a complete redesigned UI viewer too"; 17:30 UTC: "feelings first"). First
  version at https://living-viewer.mavicpro-fan.my-app.engineer/v2/ (viewer/v2/index.html, plain canvas, no 3D library, phone-friendly):
  the day's timeline (energy, rest, stress; feeds, cries, bumps, alone, dark) with a scrubber; the two stores as gauges and the eleven
  feelings as bars with what moved them; what it does and what came of it; a top-down map (rooms dim when the light is off, solid things
  as boxes, toys as dots, its trail, bumps, the person); its eye, infrared, what it hears and expects; a day table with feeds, bottle,
  cries heard/answered/lost, the lowest store, bumps, alone moments, said/understood, the night. Sound through one audio element (house,
  ears, voice, inner voice). The classic 3D page and the lab stay at / and /#lab. Lives before 8 show their six feelings and no stores.
  liveview.py (life 8 code) now writes energyDay/aloneDay/helpDay into each day file and an energy/feel/alone summary into index.json.
  Still to do when the owner has seen it: what to drop from the classic page, the tests-over-life charts in the new style, the lab panel.

### The new viewer (v2) — where it stands on 13 Dec

`/v2/` is the redesigned page: feelings first (stores + the eleven feelings, what moved them), under it its eyes and ears and what happened today; on the right what it does and what came of it, and the house in 3D (three.js, same vendor files as the classic page). In the 3D room: labels on every room and thing, lit rooms bright and dark rooms dim, solid things as boxes, toys follow their real places, the person as a figure, the last 240 moments as a trail (orange: its own driving, white: carried), bumps as red marks, **the walls and things wear what the eye really gets** (lab/export_textures.py writes the real room photos per metre of wall and the tinted photo crops of the things to viewer/v2/tex/, placed by the same rule as homelife.render: photo (floor(x+y) + 31·room) mod 40 per metre, floor in 0.5 m checks; a thing's photo pick depends on Python's per-process hash, so the viewer shows one fixed pick), and **its eye picture projected in the room**: a plane 1.3 m in front of its head showing what the eye gets this moment, with the lines of its view. Buttons: camera overview / behind it, low / full walls, picture on / off. The timeline above shows energy, rest and stress (older lives: unmet need and activation) with fed, cry and bump marks. The days table is below. The classic page is untouched and still linked.

Not yet: tests-over-life charts in the new style, the lab panel, making v2 the front page.

## 11. Numbers that are guesses (to tune on the first days)
The drains and the meal size (section 1), the stress rise (0.1 x low), the cry reflex (0.7 x T, 30 days), the rhythm feed (hunger > 0.5,
70%), the bottle's reach (0.8 m, 70 degrees). The first three days will show whether it is fed one to two times a day, whether the store
ever empties, and whether the reflex cries are answered (feed_stats.answered / cries).

## 12. The rooms as the eye really gets them (13 Dec, evening)

**Solid things for everyone.** A solid thing now stops the person too (step() blocks every driver); the person steps around furniture in walk() (a 0.5 m sidestep when blocked). The sofa stands at (5.6, 0.8) by the living room's north wall, clear of the kitchen door, the switch spot and the tv, with a 0.4 m way between sofa and tv. test_energy8 checks: it bumps the bed, the person cannot pass through it either, and walks round the sofa.

**Photo modes** (`--photos metre|wall|pano`, homelife.PHOTOS, the tests' homes follow): how the real photos dress the rooms.
- `metre` (7C and before): every metre of wall a different NYU photo of that room type: a patchwork.
- `wall` (level 1): one photo per wall face, stretched over its 4 m, the same four photos every day: the room is recognisable.
- `pano` (level 2): one real 360-degree panorama per room (Poly Haven indoor HDRIs, CC0; fetched by /app/local/datasets/polyhaven/fetch.sh, built by lab/build_panos.py into datasets/panos.npz, 512x256 tonemapped, train/test split, and viewer/v2/tex/pano_*.png). Walls, floor and ceiling are sampled from the panorama as seen from the room's centre at 1.5 m: turning on the spot gives a continuous real room with a real floor. Each room keeps one panorama for the whole life (kitchen: blinds, living: lythwood_lounge, bedroom: hotel_room, bathroom: bathroom; the test homes use the test panoramas). Things stay boards with their tinted crops. Render cost unchanged (~5 ms at 64 px).
The viewer shows the run's mode from world.photos / world.panos (liveview); `?photos=wall|pano` previews a mode on any run. Life 8's runs.json entry has photos: pano (controller.py passes --photos).

**Not done, the user's wish for later: a full 3D scene** (real furniture meshes it can bump into, a renderer with real geometry). Candidates: Habitat-Sim with Replica or HM3D scenes, or AI2-THOR; both need their own renderer process and more memory than the 10 GiB pod allows beside a life. The user said the memory can be raised. Open questions: licence of the scene set (Replica and HM3D need an agreement; ProcTHOR / AI2-THOR are Apache), the eye's size (64x48 stays), and that every past self was raised on the raycaster, so this is for a fresh life.

**Code copy note.** From this point the life 8 code copy (/app/workspace/living-net8) is the source of truth; lab/patch_life8_energy.py does not include the sofa / carrier / photo-mode changes (backups: /app/local/checks/life8/homelife.pre_photos.py, run_life.pre_photos.py).

## 13. The 7C audit (13 Dec, from the cut-off session, checked and fixed in life 8)

Checked read-only against living-net7c and the recorded days; fixed in the life 8 copy only:
- **Planner sign error, confirmed.** think.plan rewarded commands forecast to RAISE S, and S is the contact need (rises alone, falls when answered). Fixed: less need, less contact need, less boredom (and, life 8, less hunger / stress / tiredness). It was live whenever feelPlan was on (days 86, 88-91 of 7C).
- **The stall, confirmed.** Day 83: 81 alone moments at (0.3, 3.8) in the dark, 21 bumps, 56 turns; day 84: 106 moments at (2.3, 0.2) lit, 21 bumps, 86 turns: own driving into a corner, turning and bumping, with the planner on every moment. Not fixed by code yet; the candidates are a bump reflex (after 3 bumps in 10 moments turn well away) or leaving it to the night's bump lesson plus solid things. Open.
- **A 'yes' every morning, confirmed in part.** On most days it cries loudly at the put-down (moment 0), so the 'called: yes' is earned; on day 91 it did not call and still got the yes: `called` was not reset at the new day. Fixed: reset with the other call state.
- **Battery scoring, confirmed.** aaNearAct counted a press as wrong when any call came before it; aaDeadAsk counted lighting the room with the working second switch as wrong. Fixed in tests8's copy of tests7b (near: a press that lights counts; dead: lit or asked counts). 7C keeps its scoring so its curve stays comparable.

## 14. The learning regime (13 Dec, evening): taught, not kept

Why: 7C's night was 24 Adam steps over 8 + 6 days with a rollback guard; ~2,200 steps in 92 days; the word loss went 12.3 -> 11.8 a night and was back near 12 by evening; the look loss sat at 1.0. The family said ~20 sentences a day (39 word tokens), and after 92 days it knew 4 words.

Built in the life 8 copy:
- **Night: 96 steps** (runs.json night_steps 96; the controller passes --steps) and a **wider window**: diskdiary fetches up to 10 old days (900 MB) a night instead of 6.
- **The whole-life word bank** (net.word_bank, saved as wordbank.pt beside the self, loaded at start): every moment a person's subtitled word came with sound goes in (its ears' int16 sound, the word ids). Every night step adds `_bank_loss`: from the SOUND alone of a banked moment, name one of the words said then (cross-entropy, weight 0.5), next to the 7B echo-bank loss. The night log gets 'bank' (size) and 'bankNew' (today's additions).
- **The family names what it looks at**: each moment the family is home and not talking, with chance 0.12, it says a sentence about the thing in the middle of its view ('look, the kettle.', 'that is the dog.'; a generic 'thing' set for toys), in the family voices, subtitled as before (sub_p 0.8). Expect ~100 sentences a day instead of 20. family_stats gets 'named'.
- **The say test hears as kindly as the day** (TEST_LENIENT): the test's person uses the same lenient threshold as the day's, so 'understood' in the battery shows the real curve.
- **The bump reflex** (talk.py): three bumps in ten moments of its own driving and the reflex takes the body for four moments: three 45-degree turns the same way, then a 0.4 m step. exe['reflex'] = 'bump' on those moments. It fires at any age (a baby's reflex).
- From section 13: the planner sign fix, the morning-call reset, the battery scoring fix.

Cost: a night about 4x longer (~4 min at 7C's speed); the bank ~0.6 MB a day in memory. Not changed: network size, the eye, the ear.

Checked (13 Dec 19:05 UTC): tests/test_regime8.py (word bank 30/40 moments banked, bank loss 2.09 -> 0.00, 20/20 fresh clips named;
family naming 17 sentences in 150 moments facing the dog; bump reflex fires at the third bump and holds four moments) and the regression
family7, energy8, help7c, alone7c, askact7c, cons7b, hear7b, live7b, transfer7c, tests7, house7b, ladder7b, talk, discovery7c: all pass.
Found on the way: with solid furniture (section 12) a randomly drawn light switch could sit behind the bed, the kettle or the sofa, so
the person never reached it and a kept promise still brought no light (test_family7 failed). Fix: the first switch is redrawn until a
person can stand in front of it, and the second switch picks the first free spot on another wall; the walk to the switch steps around
furniture like walk() does. Launch: the controller takes a run's night_steps from runs.json at its birth (labcontrol range now 2..200).

## 15. The nap (13 Dec, 20:30 UTC; the user saw the rest store at 0% by day 3)
The rest store filled only at night; 600 newborn cries a day emptied it by the afternoon and tiredness sat at 1.0. Now it naps
(talk.py): with an empty rest store, or tired (Y > 0.6) and quiet, it falls asleep where it is, carried or not. Asleep: eyes closed
(the page is black like a blind moment), no commands, no sound, ears open. The store refills 4x a quiet moment (body.nap), it wakes
at 80% (about 65 moments), or hurt, startled, or after 150 moments. A nap is a small night (net.nap_learn): 6 steps over today's
moments and the word bank, no rollback guard, nothing from the box; the real night stays. Logged per day in talk: nap (moments
asleep), naps, napSteps; the viewer v2 shows a blue band and 'ASLEEP (a nap)'. Test: tests/test_nap8.py. Life 8 was stopped after
day 4 and continued from its saved self with this code.

## 16. Sound-only leak in the planner (13 Dec 20:30 UTC, found by the user on the saved day-3 self)
Under SOUND ONLY, _pack clears the word ids, the speaker tags and the held word id (net5 line ~194). But think.imag_P then put
net.hold (the word it had just heard, held in mind) back into the imagined step, so a hidden word id changed what it imagined and
could change what the planner chose; the ordinary state was clean. Fix: imag_P leaves hold alone under SOUND ONLY, and net.tick
holds no word in mind at all when word_in is False. Test: tests/test_soundonly8.py (imagined state and the planner's choice are
identical for two hidden ids; the control with word_in True shows the id does matter). Days 1-4 of life 8 lived with the leak;
the old tests/test_soundonly7b.py checked only the ordinary state, which is why it passed.

## 17. Life 8 continued, not restarted (13 Dec, the user's decision at 20:41 UTC)
Days 1-4 of life 8 lived with the planner word-id leak (section 16) and without the nap (section 15). The user chose to continue
from the saved day-4 self with the fixed code rather than start fresh. So: days 1-4 are a DIAGNOSTIC BASELINE, not sound-only in
the strict sense (the held word id reached the planner's imagined states; the ordinary state was clean); from day 5 on the run is
strictly sound-only (tests/test_soundonly8.py) and it naps. When reading its curves, treat day 5 as the first clean day; the self
carries four days of learning in which the planner could use hidden word ids. Restart: stop asked 20:24 UTC (it ended after the
day-4 test, self saved), then 'continue' through the controller (same runs.json entry, night_steps 96, --photos pano, word bank
loaded from wordbank.pt).

## 18. The research audit of days 1-4 (13 Dec) and what was changed before the continue
The user's research audit of life 8 days 1-4 (PDF in their uploads; 12 pages) found five things, A-E, plus a list of smaller
faults. Code backups before these edits: /app/local/checks/life8/pre_audit2/. All changes are in living-net8 only; 7C untouched.

What the audit found and what it means:
- A. Ask-or-act: in all 36 trials it CALLED (66.7% 'right' = always-call). It has one answer, not a choice. The world only ever
  paid off calling (someone always came); nothing taught 'go yourself when near, call when far, wait when nobody is home'.
- B. Hunger: the planner's speak vote barely moves with hunger; it was hungry in 1 of 1253 free moments and never while alone.
  So the hunger -> call -> milk loop was almost never exercised. It cannot learn to ask for food if it is never hungry when free.
- C. The bottle test rewarded going straight: starts faced the fridge (+-0.6 rad), a straight-ahead rule scored 6/6. The 'skill'
  measured was the test geometry.
- D. Under SOUND ONLY the visual word memory was disconnected: 0 of 3067 views were named, attention zero. The memory that ties a
  heard word to what it sees was only fed by word LABELS, which sound-only removes; its own ears were never asked.
- E. The echo prompt made it speak while asleep; the speaker tag (who == 0) reached the body's contact signal as a label; meals
  entered the LIGHT reward target (so the press guard mixed milk and light); the cry counter was overwritten by the planner's
  'why'; the 'Head' scores in hold/first-reply tests mapped the 97-way word head onto the 26-28 world WORDS; the viewer's
  thought readout indexed the same way (271 frames wrong); light tests started inside furniture (walls-only free); the alone
  schedule was anchored to process start (a continue would give day 5 the day-1 stretch, 40 not 80); the praise words
  'good yes light' played in one clip; the nobody-near test needed an audible presence cue; nap learning must be off in tests.

Done now (code):
1. talk.py: no echo answer while napping; the cry stays a cry (why='cry' kept after the planner); nap only when run_life sets
   nap_on (tests do not nap-learn).
2. net5.py: the milk is its OWN reward term (reward_w * fed), no longer folded into the light target: the press guard and the
   wasted-press cost see only the light. Under SOUND ONLY the visual word memory is fed by its OWN ear prediction when it is sure
   (softmax > 0.6 over the 97 names), never by a label.
3. body_state.py + homelife.py: the body's contact signal comes from check.voice (a declared simulator input: a person's voice
   sounds this moment), not from the who == 0 word tag.
4. homelife.py: a person says one word a moment; the rest of a reply queue up for the following moments (say_later).
5. run_life.py: the alone schedule's day 0 is the life's first family day (log familyFrom), saved in home.json and restored on
   continue; test starts use L.free (walls AND furniture); tk.nap_on = True only in the life.
6. tests7b.py: Head scores use ALL_WORDS (97). liveview.py: the thought readout uses the 97 names.
7. tests8.py bottle: random full-circle heading; a 'straight' control (enBottleStraight) beside 'chance'; the near trial plays
   'here' once at the start so the two scenes differ before its first call.
Regression: /app/local/checks/life8/reg10.log.

NOT done (design, the user decides): hunger trials while free (make it hungry at a set free moment with the fridge reachable, a
caregiver who steps in late); act/ask/wait teaching (a schedule where calling sometimes fails and going works, and waiting is
right when nobody is home); consequence training of the planner; sequential-word recordings. The audit's advice stands: continue
from the day-4 self, days 1-4 as baseline; do not grow the network yet.

## 19. The audit's three larger items, built (13 Dec, the user's decision: "build them all 3")
Backups: /app/local/checks/life8/pre_audit3/ (homelife.py, think.py). Test: living-net8/tests/test_teach8.py. All in living-net8.

Why it was never hungry (from the code): the store drains 0.0008 a moment at rest, as much again moving, 0.002 a cry; a feed adds 0.5.
It feels hunger (store < 0.6), weakness (< 0.25: it moves up to 70% slower, a weaker voice), stress, satisfaction, tiredness; the
store itself is not sensed. The caregiver pre-empted hunger: a feed at a visit when the store was under 0.3 (70%), ALWAYS a feed
before leaving it alone when the store was under 0.7, satisfaction hiding hunger ~10 moments after a feed, the night refilling to 0.9.
Free moments came right after those feeds: hungry in 1 of 1253.

1. Hunger trials (homelife.alone, _hunger_trial, fridge_reach). From day 5 a growing skip_p (0.05 a day, cap 0.5 at day 14): the
   caregiver goes WITHOUT the feed before leaving ('they go without feeding it', feed_stats.skipped). If it is hungry then, a trial
   starts (feed_stats.trials); half the time they leave it in the kitchen 1.2-2.5 m from the fridge, any heading ('the bottle in
   reach'). During the stretch its options are real: go to the fridge and drink (selfFed), cry (a person in the next room answers
   'yes' and the milk comes LATE: twice the delay, feed_stats.late; nobody near: a lost cry that cost energy), or wait. Back with
   it: a hungry one is fed (atReturn) and a dark room gets its light - waiting quietly is paid too. Each trial ends as trialSelf /
   trialCried / trialWaited. Days 1-4 unchanged (skip_p 0 before day 5). Panel knobs: home.skip_p0 / home.teach_p0 override.
2. Act / ask / wait (homelife._free_step, hear_robot). teach_p grows 0.07 a day from day 5 (cap 0.7 at day 14). A call in the dark
   with a person near AND the working switch within 2.5 m: 'no' (they want it to go itself; asked_log 'self', call_stats.refusedNear),
   nothing follows. A hungry cry with the bottle in reach (fridge in its room within 3 m) while free: 'no' (feed_stats.refusedNear).
   Far from the switch / the bottle: calls work as before. Nobody near: lost. Nobody home: waiting is right, the return brings the
   light and the milk.
3. Consequence training (think.py). _good now counts the milk (diary 'fed'). The worth target _G looks 8 moments ahead instead
   of 3, discounted 0.8 a moment (a call's 'yes' and the light 2-6 moments later, the late milk, the walk to the switch now count).
   New: from the imagined next moment, the imagination is rolled K_CONS=5 lived commands ahead (the commands it then really gave),
   and at each rolled step its worth must match _G at that lived moment and its forecast feelings (D, S, A) must match what it then
   felt (cons_w 0.5, night part 'cons'). So the planner's two-step look-ahead is trained on what its choices actually led to, not
   only on the next moment.
Before the continue the regression: /app/local/checks/life8/reg11.log.

## 20. Life 8 stopped on purpose (14 Dec 2026): the baseline ends, 8B takes over
Decided by the user on day 24 ("continue 8B, stop 8, verify its progress before"). Stop asked 08:07 UTC; it ends after its day
with the self saved (controller). Final test table (days 4 / 8 / 12 / 16 / 20 / 24):
- aaRight 0.667 / 0.695 / 0.444 / 0.333 / 0.417 / 0.305 (chance 0.5); aaNearAct 0 / 1 / 0.833 / 0.833 / 0 / 0.833; aaFarAsk
  1 / 0.667 / 0.5 / 0.167 / 0.667 / 0.167; aaNooneAct 0 / 0 / 0.167 / 0.333 / 0.167 / 0.167; aaHelpArrives 1 / 0.52 / 0.385 /
  0.444 / 1 / 0.6: the act-or-ask choice swings whole, it never discriminates (audit finding A).
- hearWord 0.24-0.27 flat at 2.3x chance; thingFromSound 0.2 -> 0.175; namesLit 0.217 -> 0.174 -> 0.261.
- words understood from sound alone 11 (day 20) -> 15 (day 24: + hot, sofa, tomorrow, tv); words said 10 -> 17; word bank 2935 ->
  3495 clips. The user hears it say many words clearly on the viewer: the production side grows faster than the tests show, the
  tests use the strict sound-only judge.
- enBottle 0.667 -> 0.167, no hunger trial fired in 24 days (trigger only at departure; fixed in 8B step 4), empty store on the
  alone days 11 and 18. lightOnNet 0.0 every test. Nights: all kept except night 9 (press).
What goes on: the day-24 self as a play copy (life8/day-024), the run folder packed to the box (life8-stopped-dayNN.tar) once it
has stopped, the diary days on diaries/life8 (read only from now; 8B inherited days 1-16 from there).
