# Life 11: the word lesson (pre-registration, 16 Dec 2026)

Written before birth. Life 11 is born by `lab/science/birth11.sh` when the life-10 seeds queue ends (seed 3 of life 10 at day 20,
expected ~03:00 UTC 17 Dec). It is a cohort of three seeds (life11-s1, -s2, -s3) that the lab controller lives one day each in turn
(s1 day 1, s2 day 1, s3 day 1, s1 day 2, ...), until day 32, with the battery every 4 days. The user's decisions: "birth life 11 when
seed 3 is done" and "implement everything needed for life 11 to start as a new life with the improvements you think we should implement".

## The one question

Life 10 showed that the self learns to ask for help where asking is right (aaFarAsk), to hear a family word from an unheard voice
(hearWord), to know the room in the dark and to know its own movement from being carried, and that it does NOT learn to name the thing in
view (namesLit stays at the newborn level). The light lesson (round T) gave it the parent's WORD on one of its own acts. The question of
life 11: **does a child get the word for a thing from the way a parent names it in its hand?**

With humans this is the ordinary route: the child holds the keys, the parent says "keys. the keys"; the child makes a sound with the keys
in hand and the parent answers "keys"; the child says something like "keys" and the parent says "yes! keys!". Life 10's family named
what the self LOOKED at (joint attention) and narrated its self-made changes half of the time among other sentences. It never answered its
sounds with the name of what it held, and never praised the word in its hand.

## What changes (round U; `lab/patches/u1_wordlesson_patch.py` on the copy `/app/workspace/living-net11`)

1. **Child-led naming.** The moment its own hand lifts a thing with a parent within reach, the parent names it plainly, every time:
   "keys.", "keys. the keys.", "the keys, baby.", "look, keys." (short sentences within the day's word budget; priority 3, so it is said
   before other family talk). Before: a self-made change was narrated with p 0.5 among lamp and need sentences.
2. **Answering its voice.** When it makes a sound while holding the thing and a parent is near, the parent answers with the name
   ("keys. the keys."), at most once per 6 moments.
3. **Praise for the word in its hand.** When the sound it made IS the thing's word (the strict family listener understood it), the parent says
   "yes! keys!" in the praise tone and the moment is marked `praised`, exactly as the night already reads praise for a lit light. The plain
   say-back ("keys") is replaced by the praise that moment.
4. **Nothing else.** Carried, nobody near, the family out, an empty hand: no lesson. At most 40 lessons a day. The body, the self, the night,
   the schedule of alone days and nobody days, the light lesson, the press cost (0.0 as at life 10's continue) are life 10 round T.

New measurements:

- ledger per day: `wordLesson.named / answered / praised` (how often each happened), and the row "word lesson: named in its hand N, answered
  its sound N, praised the word N" in the BUILDLOG lines.
- battery part `nameHeld` (school/tests11.py): a lit room, the self put down with a thing in its hand, a parent near and SILENT, 30 free
  moments, 6 trials x 3 things (keys, ball, duck) x 3 conditions. `nameHeldHit` = P(it says the word at least once | it holds that thing),
  `nameHeldOther` = P(it says the word | it holds another thing), **`nameHeldContrast` = Hit - Other** (chance 0), `nameHeldAlone` and
  **`nameHeldSocial` = Hit - Alone** (does the word come for someone?). The Seeds page shows Hit, Contrast and Social per seed.

## The control for the new measure

The contrast of a self that never had the lesson: `name_held_tests` run on life 10's day-20 self (`/app/local/checks/science/controls/self20.pt`)
and on a newborn self. These numbers are the baseline against which the life-11 seeds are read. They are run after life 11's first battery
(day 4), in the same slot discipline (one heavy job at a time).

## Predictions (written before birth)

P1. **The word comes with the thing.** `nameHeldContrast` > 0.15 in at least 2 of the 3 seeds on one of the test days 12, 16 or 20; the
    newborn control and life 10's day-20 self stay within +/- 0.1 of 0.
P2. **The word comes for someone.** `nameHeldSocial` > 0 in at least 2 of 3 seeds by day 20.
P3. **The lesson is lived.** `wordLesson.praised` > 0 in every seed by day 8 (it says a held thing's word at least once, by chance or not),
    and praised per day rises from week 1 to week 3 in at least 2 seeds.
P4. **No cost to the rest.** aaRight, aaFarAsk, roomDark, agencyRight and hearWord of the life-11 seeds lie within the spread of life 10's
    three seeds at the same age (the battery noise on one self is 0.03-0.17 per row; the between-seed spread of life 10 is the yardstick).
P5. **Sight stays separate, or does not.** namesLit (the thing in VIEW, no hand) did not move in life 10. If the word learned in the hand
    transfers to sight, namesLit rises above the newborn level (0.16-0.22) by day 20; the pre-registered expectation is that it does NOT
    (the hand's word is a state association, not a picture's), and either outcome is reported.
P6. **Seeds agree.** The between-seed range at day 20 is <= 0.35 on every battery row.

What counts as a failure of the lesson: `nameHeldContrast` <= 0.05 in all three seeds at days 20 and 32. Then the lesson as built does not
give the word in context, and the next things to try are, in order: the parent's voice placed at the thing (pointing as sound), a longer life,
and only then the self (a word-in-hand head). What counts as a success: P1 and P2 in two seeds; P3 says whether the lesson happened at all.

## How it runs

- runs.json entry `life11` (code living-net11, out /app/local/runs/life11, seeds 3, press_cost 0.0, night_steps 96, lr 0.0006, big, sound
  only, blind_days 3, alone 40/10/7, t7_trials 6, threads 3, born fresh). `birth11.sh` drops `{"action": "start", "run": "life11",
  "settings": {"until_age": 32, "test_every": 4}}` in the lab inbox; the controller makes the cohort life11-s1..s3 and lives it day by day.
- Each member's run writes /app/local/runs/life11-sN (run.log, log.json, test-NNN.json, self.pt); diaries go to the box under diaries/life11-sN.
- The viewer's Seeds page reads the cohort; the hourly watch reports test days and faults; nothing is stopped or restarted without the user.
- Unit test: `tests/test_wordlesson11.py` (6 parts, passed 16 Dec 13:0x UTC). Regression: `lab/patches/u_regress.sh` on living-net11
  (log /app/local/checks/life11/regress.log).

## Running fast, without batteries (16 Dec, the user)

From life 11 on, the panel's "Every this many days it takes the test battery" accepts 0: no battery at all, not even on the last day
(-1 the same). A one-day step of a cohort member is never a "last day" any more (before, a cohort member would have taken the battery
every day). Without batteries a day is about 10 minutes (the day ~6 min, the night 96 steps ~3-4 min), so 100 days are about 17 hours for
one seed and about 50 hours for a cohort of three. What is still measured every day: the nightly ledger (said, understood, word lesson,
lifts, metres, presses, lights) in log.json and on the Seeds page.
