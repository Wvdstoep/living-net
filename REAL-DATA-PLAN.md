# The Living Lab's real life: diagnosis and a 4-week plan (2026-12-11)

## What the lab has actually lived
Measured in the lab's own data on 2026-12-11:

| | 9 Dec | 10 Dec | total |
|---|---|---|---|
| minutes recorded | 14 (19:29-19:42) | 22 (07:16-07:37) | **36** |
| frames | 210 | 224 | 434 |
| utterances kept | 1 ("so here it is") | 10 | **11** |

- The ears work: Silero VAD, whisper and the speaker label all ran. Nothing is broken in the pipeline.
- Almost all speech was a **one-word answer to its "hm?"** ("backpack", "sweater", "windows"). There was **no ambient
  talk** at all. One answer was misheard as Polish ("dawak"), and "blood and hope" is probably a mishearing too.
- The recorder has been paused since 10 Dec 08:17.

For comparison, **one twin school day** is 40 pictures, 28 namings and 80 other sentences (average over the 59 days
played). N3 needed 220 such days to reach 49 % naming. The real lab has had the equivalent of about **0.4 school days of
speech** (11 utterances against 108 a school day) spread over 11 twin days' worth of pictures.

What this means: pictures are cheap (one hour at a frame every 10 s is 360 frames = 9 school days of pictures); **talk
is the bottleneck**. One hour of normal talk around the phone (say 200-400 utterances) is 2-4 school days of speech.
Reaching N3's 220 school days of speech takes roughly **60-120 hours of talking life**: about 2 hours a day for 1-2 months.

## The 4-week plan

### Before day 1 (one evening)
1. **One teaching language for the first month: English.** Enrol your voice as the teacher (Settings, voice enrol), so
   whisper is told "en" for your voice and stops making Polish words out of English ones. Polish and Dutch come later as
   their own experiment (the IPA-CHILDES Polish and Dutch sets exist for a matching school).
2. **A fixed spot**: the phone on its stand and charger, in the room where most talking happens (kitchen or living room),
   Stand mode, Wake Lock on. The heartbeat alert stays on, so a sleeping browser is noticed.
3. **Tell the household.** The camera and microphone hear everyone. Ask them, and keep the TV off during teach sessions
   (the lab drops TV voices, but a quiet room gives cleaner words).

### Every day (target: 2 hours, of which 20 minutes teaching)
| Session | When | How long | What you do |
|---|---|---|---|
| Live | breakfast, cooking, evening | 2 x 45-60 min | Ordinary life near the phone. **Talk out loud** about what you do and handle ("I'm making coffee, where's my cup, the cup is on the table"). This is the ambient speech N3 and N4 need. |
| Teach | once a day | 10 min | Hold things into view one by one and name them **in a sentence** ("look, this is my cup", "the cup"), 2-3 times each over the session. Answer its "hm?". |
| Walk | from week 2 | 10 min | Carry the phone through the home on the same route, naming the places ("now we're in the hall"). Home only: outside, strangers are recorded. |

### The real test set (the "harder test" on real data)
- Days 3, 10, 17 and 24 are **test days**. Their frames are never learned from (the lab's held-out-by-date rule, as the
  night's eye layer already does).
- On each test day, label 50 frames: for the focused outline, type the thing's name (one word, the word you use).
  That makes 200 labelled frames of YOUR home by week 4.
- Scored weekly with the same two questions as the school: eyes closed, hear a word and pick the right 1 of 4 crops
  (chance 25 %); look at a crop and say the word.

### The weekly scorecard
| Measure | now | end of week 1 | end of week 4 |
|---|---|---|---|
| hours recorded | 0.6 | 10 | 50 |
| utterances kept | 11 | 1,500 | 8,000 |
| namings (thing in focus + its word) | ~10 | 150 | 800 |
| things with a bound word | 0 | 15 | 50 |
| understands on your test (1 of 4) | - | first score | >= 60 % |
| names on your test | - | first score | >= 25 % |

### Decision after week 4
- **Continue** if understanding on your own test is clearly above chance (>= 45 %) and rising week on week.
- **Stop and fix** if hours were met but things with a word stay under 20: then the problem is the lab's binding on real
  frames (focus, regions, ears), not data, and N-R shows where.
- **Stop and rethink the amount** if the targets for hours were not met: the design cannot be judged without the life.

## Changes in the lab that would make this easier (not made; the lab's code is yours to change)
1. A **Teach** button on the recorder: starts a 10-minute teach session, tags it, shows a timer.
2. A **test-labelling card** on test days: shows the frame with its outline, one text box, next.
3. The **daily scorecard** on /net (hours, utterances, namings, bound words, test score).
4. **N-R exporter**: real days in the school's format, so living-net learns from your life with the same code and scoring.
5. **npm test** one file at a time (`node --test --test-concurrency=1`), or time budgets replaced by step budgets: in the
   audit 6 of 310 tests failed only because the machine was busy; all passed alone.
