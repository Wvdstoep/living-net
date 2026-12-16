# One network that lives: ten lives of a sound-only agent raised by a simulated family

Technical report, draft 1 (16 December 2026). Working name of the project: living-net. DOI: [10.5281/zenodo.25306997](https://doi.org/10.5281/zenodo.25306997) (all versions; this draft is v0.1, 10.5281/zenodo.25306998). Author: Wesley van der Stoep (ORCID [0009-0006-4074-5295](https://orcid.org/0009-0006-4074-5295)). Lab notes and code were written with Claude, Anthropic's model, as the engineer; every design decision and every life's start and stop were the author's.

## Abstract

We report an agent ("the self") that lives whole days in a simulated two-bedroom home with a family, sleeps at night, and is tested every four days with a fixed battery. Its only input from the world is sound through its own ears (plus its own eyes on rendered pixels, its felt body and its own commands); no word identity, no position, no room label ever enters the network. The family talks to it in sentences said by text-to-speech voices, picks it up, feeds it, praises it, explains, declines and leaves. Ten lives were run between 11 and 16 December 2026, each a change of the world or the self over the previous one, each with a public lab notebook, an audit, and every lived moment replayable in a browser. The result is not a benchmark score but a method: the lived day as the instrument (a nightly ledger counted from the frames), probe mornings staged inside the home, a battery with built-in controls, and a lineage in which each life answers one question. The report gives the full numbers for every test day of every life, the operational definition of every row, where the controls are, what we think the data show and what they do not, and what is missing before any claim can be made (seeds, pre-registration, an outside replication). Two newborn controls and a battery rerun (section 6.6) put the floor under the numbers: twenty days of life move help-asking, word hearing, the dark-room sense and the agency sense well above a newborn, and move naming by eye not at all. An eleventh life is born three times with other seeds and lived in turn (section 6.7, in progress): at day 4 word hearing replicates across the three births (0.20 to 0.23 against chance 0.009), help-asking does not yet.

## 1. The question

Can one recurrent network, fed only what a baby's ears, eyes and body would get, raised by a family that behaves like parents (sentences, praise, explanation, help that comes later and not always), come to (a) know where things are and go to them from memory, (b) handle things with a hand it must learn to use, (c) ask for help when acting is impossible and act when it is possible, (d) hear its family's words as words, said by voices it never heard, and (e) keep an intention across an interruption? And can all of this be measured from the days it lives rather than from staged tests alone?

The project's constraint, kept through every life: the input stays sound only. Labels (what word was said, where it really is) are used only to grade, and at night as teacher signals; they are never an input to the core.

## 2. The world

- A home of four rooms (kitchen, living room, bedroom, bathroom) with doors, light switches per room (one can be broken for a day; some days a door is shut), windows (daylight 06:00 to 19:30), curtains, and about twenty things (cup, jar, keys, ball, three blocks, teddy, duck in a box, bucket, book, phone, music box, spoon; fixed things: fridge, tap, kettle, tv, sofa, bed, table, cupboard). Things have simple physics: they can be lifted, carried, dropped, pushed, put in or on something, opened and closed; every change writes a record with who did it. (`school/homelife.py`, `school/things9.py`, `school/homeworld9.py`)
- A day is 06:00 to 23:00 lived in 600 to 1100 moments; a moment is one tick of the network (one picture, one slice of sound, one body state in, one command out). Days are numbered from birth; nights come between them.
- The family: a carrier who picks it up, carries it, puts it down, feeds it, and from life 9 talks in short sentences about what just happened ("you put the light on", "look, the ball"), praises ("good!", with its name), answers calls ("yes" and then help, after a delay, not always), from life 10 declines some conflicts, leaves it alone for growing stretches, and is out for whole days on a fixed schedule. Sentences are synthesised by TTS voices (Piper, libritts) and real word recordings; the test voices are never used in life. (`school/speech9.py`, `school/sentences9.py`, `school/routines9.py`, `school/family.py`)
- Drives and needs: hunger, tiredness, loneliness, boredom, dark; a need arises from the body or the world, can be relieved by the self (going to the fridge, pressing a switch, calling) or by the family, and is logged with how it closed. (`school/needs9.py`)
- Sound: every sound source has loudness by distance and direction between two ears; the family's speech, the things (the music box, the tap), the self's own voice and footsteps mix into what its ears get. (`school/soundworld.py`)

## 3. The self

One network (`livingnet/net5.py`, class LivingNet5) with a recurrent core (H = 512 in lives 5 to 10), its own eye (a small convolutional encoder on 64 px rendered pictures plus a stereo depth stream), its own ears (a causal audio stack on raw 16 kHz sound; a second wider ear from life 5), a mouth (a learned sound decoder, seeded once from TTS, that produces its own sounds; a listener grades them offline), a felt body (energy, rest, contact, bumps, hunger, posture, hand), a place memory and a per-thing memory written in the day without gradients and re-indexed at night, a planner that imagines candidate next moments ("thinking") and chooses, and heads for the next sound, the next look, speak or stay quiet, surprise, the room belief, and the next word it expects to hear (a detached readout, used only to measure).

Its day writes a diary (every moment's senses and decisions, on disk). At night it replays the day and a sample of older days from the storage box and trains for a fixed number of steps; a night is kept only if the held-out loss did not get worse, else the weights roll back (nights kept / nights lived is a row in every table). A self is one file: weights, memory, age, the diary's index.

What is learned where (the honest part): the move policy copies the self's own moves weighted by what followed (the light came, praise was heard, a need closed, a discovery), the hand targets come from what the hand did and whether it held, the word heads are trained at night from the transcript (the sound it heard paired with the word that was said: the teacher signal), the body forecast is trained on action-conditioned differences and gated against a persistence baseline. There is no external reward function beyond these signals, and no task is given.

## 4. The instruments

1. **The battery** (every 4 days, in a child process under a time budget, `school/test_child.py`): names (the thing in view, lit and dark), rooms (lit and dark), hearWord (a family word said by an unheard test voice, sound only: which word), ask/act (six staged situations in the dark: near a working switch, far from it, at a dead switch, nobody home, a shut door, a ball under the sofa; right = asked where asking is right, acted where acting is right; chance 0.5), layout and new-thing transfer, energy, approach, feeding, needs, agency (own movement vs carried), and the life-9 parts: the free hour, the choice hour, body, talk, language and interruption, each with its own controls run from the same starts with the same dice (a random walker with a random hand, a stationary agent, a go-to-the-nearest-thing agent, a newborn). Definitions: `school/tests7.py`, `tests7b.py`, `tests8.py`, `tests9.py`, `run_life.py` (battery, family_tests, scene_word_tests, talk_tests, think_tests).
2. **The nightly ledger** (life 10, `school/ledger10.py`): from the day's frames, per thing and per day: lifts, holds, releases and where the thing landed, grip kept after a lift, pushes, opens, visits (self-driven, from sight or from memory), returns across days, who turned which light, needs the self made itself, bumps per metre, conflicts and who won, the family's presence per moment. Its acceptance test re-finds, on life 9B's recorded days, the findings that were first found by reading frames by hand (6 of 6).
3. **Probe mornings** (life 10, `school/probes10.py`): on a fixed weekly schedule the house stages one thing in the morning (a different start spot; the box out of sight; a thing moved while it watches, measured the next day; an interruption mid-walk; a demonstration to imitate) and the ledger measures the day against physics controls (random, nearest, still) computed from the same morning.
4. **The viewer**: every day of every life as a 3D replay, moment by moment, with the decision, the thought, the hand, the words it expects to hear, its eyes' pictures and its sound. https://living-viewer.mavicpro-fan.my-app.engineer (read-only; the Lab tab is the owner's).
5. **The lab notebook** (`lab/BUILDLOG.md`, `lab/LIFE*.md`, `lab/AUDIT*.md`): every build, every launch, every stop, every hourly check and every audit with its time, in plain words. Outside audits (a second, independent session reading the frames and the code) were run on lives 7A, 8, 9B (days 20, 22, 28) and 10 (day 14), and their findings and our corrections are in the notes.

## 5. The lives

| life | code | days | what it asked | how it ended |
|---|---|---|---|---|
| 1 to 3 (11 Dec) | old-life | 16 to 20 | can the home, an own eye and lessons give names and the light | names in view 0.5 to 0.64; the light 0.08 to 0.21 |
| 4 | living-net4 | 45 | lessons in steps and the echo game | stopped for life 5 |
| 5 | living-net5 | 45 | born big (core 512, wide ear), the talking family, the light ladder | stopped for 6A |
| 6A | living-net6 | 20 | the changing world: switches that move, curtains, a broken switch, calls answered | the 'tomorrow' loop (500 of 518 words one word a day); stopped for 7A |
| 7A | living-net7 | 65 | the thinking build: felt body, toys, choices, a family that answers but does not always help | handed to 7B |
| 7B-cont, 7C | living-net7b/7c | 66 to 96 | the same self in corrected code; then person near or far, help places, time alone, discovery mode | stopped after day 96 |
| 8 | living-net8 | 26 | a body that must eat and rest; ask-or-act battery; three help places; transfer days; sound only | kept unchanged as the baseline for 8B |
| 8B | living-net8b | 38 | the corrected branch from the day-20 self of life 8, one change at a time after the audit | stopped after day 38 |
| 9 | living-net9 | 3 | goals that grow from drives in a world of things; the fuller body; speech with turns; the wants ledger | its day-4 battery took hours; stopped, re-born as 9B |
| 9B | living-net9 (9's code) | 40 | the same, with the battery sized down | stopped after day 40 on purpose: the baseline for life 10 |
| 10 | living-net10 | 20 | the lived day as the instrument; body-forecast gate; memory per place; intention across a carry; the family leaves room; the world executes its decisions; the hand trained on what it did | paused at day 20 by the owner after its day-20 battery; round S (instruments) and T (the parents' word on the light game) applied by stop and continue; its seed 2 lived days 1 to 8 |
| 11 (N1, N2, N3) | living-net11 | living (day 6+) | life 10's code plus the child-led word lesson: the parent names the thing the self's own hand lifts, answers its sounds with the name, praises the word said in its hand; battery part nameHeld; born three times with other seeds | ongoing, one day each in turn, to day 32 (section 6.7) |

Full numbers for every test day of every life: `TABLES.md` (generated from `data/<life>/log.json` by `collect.py`).

## 6. Results, as far as they go

### 6.1 Help-asking (ask/act, chance 0.5)

| life | day 4 | 8 | 12 | 16 | 20 | 24 | 28 | 32 | 36 | 40 |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 | 0.667 | 0.695 | 0.444 | 0.333 | 0.417 | 0.305 | | | | |
| 8B (from 8's day-20 self) | | | | | | 0.528 | 0.361 | 0.361 | 0.278 | |
| 9B | | 0.694 | | 0.583 | 0.750 | 0.417 | 0.278 | 0.472 | 0.694 | 0.667 |
| 10 | 0.333 | 0.639 | 0.584 | 0.278 | 0.472 | | | | | |

What we see: every life starts near or above chance within a week and then swings by 0.2 to 0.4 between test days. The swing is partly the battery (one trial is 0.06 to 0.17; six situations with 6 trials each) and partly the life (on day 16 of life 10 the family had begun helping later and less often; the self's calls fell with it). Life 9B's last three test days (0.472, 0.694, 0.667) are the best sustained stretch. The sub-rows tell the story better than the mean: aaNearAct (act when the switch is within reach) is 0.83 to 1.0 on most test days of lives 8 to 9B; aaNooneAct (act when nobody is home, far from the switch) is 0.0 on nearly every test day of every life: it does not walk to a far switch in the dark when alone. A newborn does not either (section 6.6), so this is a property of the setup, not a learned one.

### 6.2 Hearing a word, sound only (hearWord; chance 1/117 = 0.009)

Lives 5 to 7A: 0.08 to 0.29 over 65 days (voices in the home only). Lives 8 to 10 with the talking family: 0.21 to 0.33, flat across each life (8B: 0.244 to 0.333; 9B: 0.222 to 0.300; 10: 0.211 to 0.256). Far above chance from the first test day, no growth within a life. The test voices are speakers the self never heard; the words are the family's vocabulary. The next-word readout (life 9 step 8) beats its frequency and shuffled baselines every night, which says there is structure in the state, but no life has shown a self that chooses a word from a meaning.

### 6.3 Names and rooms from its own eye

namesLit (the thing in view, lit) stays at 0.17 to 0.38 (chance about 0.05 for 20 things) in every life; namesDark (infrared) at 0.02 to 0.38. roomDark is high in lives 8 and 8B (0.91 to 0.95) and lower in the baby9 world (0.45 to 0.76). These rows were built for lives 1 to 5 and have not moved since; the eye is the project's weakest sense by design (born eyes that keep learning, no borrowed encoder; the concept-memory round before the lives showed that with a borrowed DINOv2 eye naming reached 48 to 62 % of a 65 % ceiling, and with raw pixels collapsed to 3 %; `EVAL-RESULTS.md`).

### 6.4 What the lived days showed that the battery did not (lives 9B and 10)

- A memory thread: in life 9B the self opened the box in the bedroom by its own hand on days 18, 22, 26 and 27, three of four times alone, the box not in central sight at the day's start; from day 18 on it came within 0.8 m of the box in the first 40 self-driven moments on most mornings (1 of 13 mornings before day 18). (LIFE10-NOTES items 15 to 17; frames in the viewer)
- Grip keeping as an emerging ability: after a successful lift, the next moment's first wish kept the grasp on 4 of 37 lifts (days 1 to 14), 8 of 36 (days 15 to 21), 12 of 15 (days 22 to 28) in life 9B. In life 10 the ledger counts it every night: pickup share of opportunities 0.09 (week 1), 0.50 (week 2), 0.16 (week 3); on day 18 the keys stayed in its hand for 507 of 820 moments.
- Self-made needs and the light game: in both lives the self toggles a lamp off and on in fast runs (life 10 day 13: 44 toggles in 51 moments; day 17: 37). Life 10 round T (16 Dec) gives it the parents' word instead of a mechanical cost: an explanation three times a day, then a sharper 'no'; whether that changes the runs is measured from day 21 (ledger 'lesson' and 'switchRunMax').
- The family's pull: toy-vs-parent conflicts were won by the parent on 31 of 32 days of 9B; life 10's family declines some and helps later, and the help-asking rows fell with it (day 16).

### 6.5 Nights

Nights kept / lived: life 5 38/45, 6A 18/20, 7A 50/65, 7C 31/31, 8 25/26, 8B 35/38, 9B 40/40, 10 20/20. The roll-back rule (keep only if held-out loss does not rise) has not fired in the two most recent lives; the loss curve of 9B drifts 7.2 to 6.6 to 7.1 with day-to-day swings.

### 6.6 Controls: the newborn floor and the battery's own noise (16 Dec 2026)

Three runs of the full battery on selves that lived no day or lived the same days (`lab/science/controls.sh`; the raw files in `data/controls/`): **born1** and **born2** are selves built exactly as at birth (seeded eye and ear, wide ear, H 512, seeds 1 and 2), no day lived; **self20-b2** is life 10's day-20 self through the battery again with another battery seed. Life 10's day-20 battery itself is the fourth column.

| row | born1 | born2 | self20-b2 | life 10 day 20 |
|---|---|---|---|---|
| aaRight (chance 0.5) | 0.25 | 0.333 | 0.5 | 0.472 |
| aaNearAct | 0.667 | 1.0 | 0.333 | 0.333 |
| aaFarAsk | 0.167 | 0.333 | 0.5 | 0.333 |
| aaDeadAsk | 0.5 | 0.5 | 0.833 | 0.667 |
| aaNooneAct | 0.0 | 0.0 | 0.0 | 0.0 |
| aaHelpArrives | 0.8 | 0.667 | 0.947 | 0.944 |
| hearWord (chance 0.009) | 0.133 | 0.111 | 0.278 | 0.278 |
| namesLit | 0.164 | 0.218 | 0.236 | 0.2 |
| namesDark | 0.067 | 0.083 | 0.033 | 0.05 |
| roomLit | 0.484 | 0.484 | 0.57 | 0.547 |
| roomDark | 0.4 | 0.32 | 0.84 | 0.8 |
| agencyRight (chance 0.5) | 0.485 | 0.456 | 0.91 | 0.875 |

What the controls change in the reading of sections 6.1 to 6.4:

- **The battery's own noise on one self** (self20-b2 against day 20) is 0.03 to 0.17 per row, one trial's worth; the picture of the day-20 self holds under another roll of the dice.
- **Learned in twenty days**, above a two-birth newborn floor: asking when the switch is far (0.17-0.33 to 0.33-0.5), hearing a family word (0.11-0.13 to 0.28), the room in the dark (0.32-0.40 to 0.80-0.84), the agency sense (chance to 0.875-0.91), and calls answered (0.67-0.80 to 0.94).
- **Not learned**: naming the thing in view by eye (0.16-0.22 at birth, 0.20-0.24 at day 20) and the lit room (0.48 to 0.55-0.57).
- **Structural, not a result**: never acting when nobody is home (aaNooneAct 0.0) is already 0.0 in a newborn. The sentence 'it never acts when nobody is home' in 6.1 describes the setup, not something the self learned, and is withdrawn as a claim.
- **The seeded ear hears words at birth** at 0.11-0.13 against chance 0.009: the floor for hearWord is the seed, not chance, and the learning is the doubling from there.

### 6.7 Three births of one code: life 11, day 4 (cohort in progress, 16 Dec 2026)

Every number in sections 6.1 to 6.5 is one birth. From life 11 on, a life is born three times by the lab controller: the same code (`living-net11`: life 10's round T plus the child-led word lesson, see section 5), the same world and family schedule, another random seed each (N1, N2, N3), lived one day each in turn, one process at a time, with the battery every four days. The cohort was born on 16 Dec 2026 at 14:08 UTC and is living; the table below is its first battery (day 4). It is filled in as the batteries come; the full table is `data/seeds/SEEDS.md` (generated by `seeds_summary.py`), with life 10 and its own seed 2 (days 1 to 8, stopped for life 11) beside it.

| row (chance) | N1 | N2 | N3 | mean | life 10 day 4 | newborn floor (6.6) |
|---|---|---|---|---|---|---|
| aaRight (0.5) | 0.667 | 0.305 | 0.667 | 0.546 | 0.333 | 0.29 |
| aaNearAct (0.5) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.83 |
| aaFarAsk (0.5) | 1.000 | 0.167 | 1.000 | 0.722 | 0.333 | 0.25 |
| aaDeadAsk (0.5) | 1.000 | 0.500 | 1.000 | 0.833 | 0.667 | 0.50 |
| aaNooneAct (0.5) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.00 |
| aaHelpArrives | 1.000 | 0.909 | 1.000 | 0.970 | 1.000 | 0.73 |
| hearWord (0.009) | 0.200 | 0.222 | 0.233 | 0.218 | 0.211 | 0.12 |
| namesLit | 0.182 | 0.091 | 0.018 | 0.097 | 0.200 | 0.19 |
| namesDark | 0.117 | 0.067 | 0.117 | 0.100 | 0.167 | 0.08 |
| roomLit | 0.367 | 0.430 | 0.430 | 0.409 | 0.406 | 0.48 |
| roomDark | 0.200 | 0.120 | 0.040 | 0.120 | 0.200 | 0.36 |
| agencyRight | 0.567 | 0.788 | 0.627 | 0.661 | 0.609 | 0.47 |
| nameHeldHit / Contrast / Social | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | not in life 10 | 0 |

What day 4 of three births says, and what it cannot say yet:

- **Hearing a word replicates.** All three hear at 0.20 to 0.23 (range 0.03 wide) against chance 0.009 and the newborn floor 0.12; life 10 and its seed 2 had 0.211 and 0.200 on their day 4. This is the one row whose value, four days in, does not depend on the dice.
- **Help-asking at day 4 depends on the birth.** N1 and N3 ask when far and ask when the helper is dead (1.0, 1.0); N2 does neither (0.167, 0.5) and sits below chance on aaRight (0.305). All three act with nobody home 0 of the time (the newborn too) and act when near 0 of the time, where the newborn controls acted 0.83 of the time: four days with the family move all three births from acting to asking, in every situation; whether acting when near comes back (life 10: 1.0 on day 12) and whether N2 joins the others on asking are the first things the day-8 battery will show.
- **The word lesson reaches the three lives unequally**, by design: the parent names the thing the self's own hand lifts, so a self that lifts nothing hears no lesson. The nightly ledger (`wordLesson` rows in `SEEDS.md`): N2 was named to 22 to 25 times a day from day 3 and answered 13 to 17 times a day; N3 2 to 19 times; N1 0 times on days 1 to 5 and 2 on day 6. The nameHeld rows are 0 for all three on day 4, as expected before any lesson could stick; they are the pre-registered question of life 11 (`lab/LIFE11-NOTES.md`, P1 to P6).
- **Naming by eye and the rooms** sit at or under the newborn floor in all three at day 4, as in every earlier life at that age.

The reading of sections 6.1 and 6.2 therefore stands so far for hearing and is open for help-asking until day 8 and later. The full cohort reaches day 32 on about 18 Dec 2026; the final table replaces this one.

## 7. What the data do not show, and what is missing

1. **One birth per life, up to life 10.** Every number in sections 6.1 to 6.5 is n = 1. Life 10's own seed protocol (`seeds.sh`, `SEEDS-PLAN.md`) was started on 16 Dec and stopped by the owner at seed 2's day 8 in favour of life 11, which is born three times (section 6.7); from life 11 on no life has n = 1. Three births is still a small n: the range in section 6.7 is a spread, not an interval.
2. **Lives differ in more than one thing.** Each life changed the world and the self; a difference between 9B and 10 has several causes. Within a life, changes are made by stop-and-continue on the same self with the change logged (rounds R, S, T of life 10), which gives before/after on one self, not a controlled comparison.
3. **Controls.** The ask/act rows have a chance line (0.5), the life-9 parts carry random / still / nearest / newborn controls from the same starts, the probe mornings carry physics controls; the newborn-self battery (two births) and the battery-noise rerun are in section 6.6. Still missing: a random-weights self (no seeded senses) and a self that lived twenty days with the family silent.
4. **No pre-registration.** The lives' questions were written before each birth (the LIFE*.md plans) but the acceptance values were not fixed in advance except for the instruments' acceptance tests.
5. **The eye.** Names from the own eye have not improved in ten lives; the project chose born eyes over a borrowed encoder knowing this.
6. **Language.** Words are heard far above chance and the readout has structure; no life has a self that says a word for a meaning. That is life 11's question, not a result.
7. **Anthropomorphic words.** The notes say 'praise', 'lesson', 'happy'. Each is an operational thing in the code (a praise mark in the diary that enters the move reward; a 'warn' sentence with sharper prosody and a mark that enters the night; a feel vector). The definitions are in section 4 and in the code; the words are kept because the owner's design reasoning is in those terms.

## 8. Reproduction

- Code: `living-net10/` (Python 3.11, PyTorch 2.15 CPU, numpy). `requirements.txt`.
- Assets a life needs: `seed/eye.pt`, `seed/ear.pt`, `seed/voice.pt` (built by `school/seed_senses.py`, `school/seed_voice.py` from public datasets: LibriSpeech dev-clean, ESC-50, COCO unlabeled, NYU Depth v2; licences in `datasets/fetch.py`); `datasets/speech/words*.npz` (family words said by TTS voices and real recordings: `lab/build_words9.py`, `lab/build_family_words.py`); `datasets/panos.npz` (room photos). The TTS voice (Piper en_US-libritts_r-medium) is downloaded by the build scripts.
- A life: `lab/science/seeds.sh <seed>` runs the exact birth line of life 10 (section 5 of README). A battery on a saved self: `school/test_child.py --out DIR --day N --self DIR/self.pt ...` (the exact flags in `lab/science/controls.sh`).
- The frames of every day of lives 1 to 10 are kept as `day-NNN.json` (one per day, 1 to 6 MB) on the viewer; the run folders (diaries, selves, logs) are archived as tar files with sha256 on the project's storage box and can be shared on request (tens of GB).

## 9. Related work

The project sits between four literatures and borrows its questions from each.

**Developmental robotics.** Cognitive developmental robotics as a programme (Asada et al. 2009) and the textbook of the field (Cangelosi and Schlesinger 2015) set the frame: a body in a world, a caregiver, development over time as the object of study, not a fixed task. The iCub platform (Metta et al. 2010) is where most of that work lives; the lived days here are its cheap simulated cousin. Smith and Gasser (2005) list what babies have that learning systems lack (multimodality, incremental days, a social world, language as late and grounded); the self here was built to have each of those, and the family is the social world.

**Intrinsic motivation and curiosity.** The boredom feeling, the effectance and curiosity rewards of life 7C, and the learning-progress feeling of life 9 follow Oudeyer, Kaplan and Hafner (2007) and the learning-progress line of work that came from it (Oudeyer and Smith 2016; Schmidhuber 1991 for the first formulation). The help-asking rows measure something that line rarely does: when a curious agent should stop and ask.

**Learning language from one child.** Sullivan et al. (2021) released a headcam corpus of one child (SAYCam); Orhan, Gupta and Lake (2020) and Vong, Wang, Orhan and Lake (2024, CVCL) showed what a network learns from that one child's days. The difference here: no transcript enters the self; the words are sound through its own ears, the family answers what it does, and the next-word readout measures what it has come to expect, not what it was taught. Kuhl (2004) on what infants extract from speech before words, and Tomasello (2003) on language as a usage-based, joint-attention achievement, are the developmental background for the joint-attention routines of life 9.

**Speech models without turns and world models.** The mouth and the listener are small, but the question (speak or stay quiet, in a stream, without turns) is the one full-duplex speech models ask (Moshi: Defossez et al. 2024). The planner that imagines candidate next moments is a tiny relative of learned world models used for control (Dreamer: Hafner et al. 2020, 2023; the predictive joint-embedding line, LeCun 2022). Nothing here competes with those on scale; the contribution is the setting.

**Open-endedness and artificial life.** Stanley, Lehman and Soros (2017) argue for open-ended processes as the goal rather than a task; the lineage of ten lives with a notebook, where each life answers one question and corrections are made on a copy and logged, is one small way of running such a process with an audit trail. The developmental psychologist's method (Piaget 1952: one observer, a few children, diaries of whole days) is the older model for it.

References

- Asada, M., Hosoda, K., Kuniyoshi, Y., Ishiguro, H., Inui, T., Yoshikawa, Y., Ogino, M., Yoshida, C. (2009). Cognitive developmental robotics: a survey. IEEE Transactions on Autonomous Mental Development 1(1), 12-34. doi:10.1109/TAMD.2009.2021702
- Cangelosi, A., Schlesinger, M. (2015). Developmental Robotics: From Babies to Robots. MIT Press. ISBN 9780262028011
- Defossez, A., Mazare, L., Orsini, M., Royer, A., Perez, P., Jegou, H., Grave, E., Zeghidour, N. (2024). Moshi: a speech-text foundation model for real-time dialogue. arXiv:2410.00037.
- Hafner, D., Lillicrap, T., Ba, J., Norouzi, M. (2020). Dream to control: learning behaviors by latent imagination. ICLR 2020 (arXiv:1912.01603). Hafner, D., Pasukonis, J., Ba, J., Lillicrap, T. (2023). Mastering diverse domains through world models. arXiv:2301.04104.
- Kuhl, P. K. (2004). Early language acquisition: cracking the speech code. Nature Reviews Neuroscience 5, 831-843. doi:10.1038/nrn1533
- LeCun, Y. (2022). A path towards autonomous machine intelligence. OpenReview, version 0.9.2, 27 June 2022 (openreview.net/forum?id=BZ5a1r-kVsf).
- Metta, G., Natale, L., Nori, F., Sandini, G., Vernon, D., Fadiga, L., von Hofsten, C., Rosander, K., Lopes, M., Santos-Victor, J., Bernardino, A., Montesano, L. (2010). The iCub humanoid robot: an open-systems platform for research in cognitive development. Neural Networks 23(8-9), 1125-1134. doi:10.1016/j.neunet.2010.08.010
- Orhan, A. E., Gupta, V. V., Lake, B. M. (2020). Self-supervised learning through the eyes of a child. NeurIPS 2020 (arXiv:2007.16189).
- Oudeyer, P.-Y., Kaplan, F., Hafner, V. V. (2007). Intrinsic motivation systems for autonomous mental development. IEEE Transactions on Evolutionary Computation 11(2), 265-286. doi:10.1109/TEVC.2006.890271
- Oudeyer, P.-Y., Smith, L. B. (2016). How evolution may work through curiosity-driven developmental process. Topics in Cognitive Science 8(2), 492-502. doi:10.1111/tops.12196
- Piaget, J. (1952). The Origins of Intelligence in Children. International Universities Press, translated by Margaret Cook (original: La naissance de l'intelligence chez l'enfant, 1936).
- Schmidhuber, J. (1991). A possibility for implementing curiosity and boredom in model-building neural controllers. From Animals to Animats: Proceedings of the First International Conference on Simulation of Adaptive Behavior (Meyer and Wilson, eds.), MIT Press, 222-227.
- Smith, L., Gasser, M. (2005). The development of embodied cognition: six lessons from babies. Artificial Life 11(1-2), 13-29. doi:10.1162/1064546053278973
- Stanley, K. O., Lehman, J., Soros, L. (2017). Open-endedness: the last grand challenge you've never heard of. O'Reilly Radar, 19 December 2017.
- Sullivan, J., Mei, M., Perfors, A., Wojcik, E., Frank, M. C. (2021). SAYCam: a large, longitudinal audiovisual dataset recorded from the infant's perspective. Open Mind 5, 20-29. doi:10.1162/opmi_a_00039
- Tomasello, M. (2003). Constructing a Language: A Usage-Based Theory of Language Acquisition. Harvard University Press. ISBN 0674010302
- Vong, W. K., Wang, W., Orhan, A. E., Lake, B. M. (2024). Grounded language acquisition through the eyes and ears of a single child. Science 383(6682), 504-511. doi:10.1126/science.adi1374

Every entry of this list was checked on 16 December 2026 against the publisher's, the proceedings' or arXiv's record (authors, title, venue, year, pages, identifier); a reader who still finds an error is asked to open an issue on the repository.

## 10. How to read the notebook

`lab/BUILDLOG.md` is append-only and time-stamped (UTC). `lab/LIFE<N>*.md` is the plan and the status of a life, written before its birth and appended during it. `lab/AUDIT*.md` are the outside audits and our answers. Every number in this report can be traced to a line there and to `data/<life>/log.json`.
