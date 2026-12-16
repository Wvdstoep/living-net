# Life 7A at day 56 against life 5 (day 44) and life 6A (day 20): every item, not just the words
Source: lab/audit_lives.py over the three log.json files (13 Dec 2026, 09:50 UTC). Life 7A: 14 batteries, 58 days, 44 nights kept.

## Breakthroughs (better than any earlier life, and holding)
| item | life 5 | life 6A | life 7A | note |
|---|---|---|---|---|
| walls: bumps a day | - | - | 153 (day 2) -> 0-3 every day since | learned in one night, never relapsed |
| own vs carried movement (agencySelf / carried) | 0.28 / 0.16 | 0.55 / 0.15 | 0.60-0.91 / 0.09-0.25 | held 3 batteries; 'mine' and 'mineVsCarried' rising in mastery |
| room in the dark | 0.67 | 0.75 | 0.69-0.78 (chance 0.36) | mastered |
| depth with two eyes | 0.76 | 0.94 | 0.94 | 6A's eye, kept |
| press when put at the switch (ladder1) | 0-1.0, lost again | 1.0 | 1.0 in 13 of 14 | mastered |
| light on when it THINKS first | never above acting at once | 0.04 vs 0.21 | 0.12-0.17 in 7 of the last 8 batteries, vs 0.00-0.08 acting at once | the first life where thinking beats acting; 'thinkSwitch' rising |
| memory: the phone moved 7 days ago | - | - | 0.33 -> 0.75 (random 0.42) | one data point up |
| night learning | all kept | all kept | 44 of 58 kept, loss 5.5 -> 3.9, press recall 0.24 -> 0.54 | the rejections were press-recall guards, not failures |
| echo loop | - | 'tomorrow' 320/394 by day 16 | no word above 20% of its own words on any day | step 9 held |

## Moved a little (above chance, no clear trend)
| item | life 5 | life 6A | life 7A |
|---|---|---|---|
| hears a word (unseen voices, 9 words) | 0.10 -> 0.21 | 0.16 | 0.08 -> 0.18-0.29 (chance 0.11); 'hearWord' rising |
| hears the family's words from sound | 0.05 | 0.04 | 0.03-0.06 (chance 0.01) |
| room in the light | 0.51 | 0.44 | 0.43-0.56 (chance 0.36) |
| names things in the light | 0.21 | 0.20 | 0.16-0.32 (chance 0.12) |
| expects the next family word (scene word) | - | 0.20 vs 0.15 | 0.10-0.42 vs 0.03-0.28 shuffled |
| broken switch: presses first | - | 0.42 at day 20 | 0, 0.42, 0.92, 0.33, 0, 0.08: comes and goes |
| family's calls answered (daily) | - | 10 of 13 | 3-15 of 9-38 |

## Not moving (same as life 5 and 6)
| item | all three lives |
|---|---|
| understood word in the test | 0 in every battery (one 0.10 in life 5) |
| asks for the light (held in the dark, says 'on') | 0 in every battery |
| ladder 2-5 (walk to the switch, find it in the dark) | at or below random |
| eyes closed: which room | 0.01-0.10 against chance 0.36: worse than guessing, in all lives |
| thing from sound | 0.03-0.20 around chance 0.12 |
| broken switch: uses the second switch | 0 |
| new room | 0-0.25, mostly 0.08 |
| pushes a toy itself (whole life) | ball 2, teddy 9 in 58 days |
| goes back to its toy after the light returns | 0.17-0.67 around chance 0.5 |
| 'ask appropriate' | 0.50 = always quiet |

## What the daily records add (first 5 days vs last 5 days of 7A)
- said 19% -> 35% of moments; planner says 37 -> 165 a day. Not one word, but the planner is talking more and more. Watch.
- family heard its word 0.6 -> 6.2 times a day; answered 1.4 -> 11.
- 'the light came within 20 moments of a press or call' (lit5): 0 every day. Known cause: the brightness bug (fixed in 7B).
- need (D) rose 0.20 -> 0.29 and high-need moments 96 -> 131 a day: also the brightness bug, not a measurement.
- feel forecast error 0.13 -> 0.09, never under the 'stays the same' baseline 0.02.
- echo game: praised 2.0 -> 0.4 a day. It got worse at the echo game.
- ladder stage 1.0 -> 1.2: it is still on step 1 after 58 days.

## Verdict
Breakthroughs, yes: a body that learned pain in one night, a clear sense of its own movement, the first life where thinking first beats
acting at once, and a night that keeps what it learned. Not yet: everything that needs a word to mean something (understood, ask, scene
word), everything that needs it to go somewhere on purpose (ladder 2+, new room, toys), and seeing with its eyes closed.
The three walls are the same ones the audit named: the word path (judge + hold + mouth), visual targeting, and a feel forecast that
foresees. 7B.2 and 7B.3 address the first; the approach curriculum (7B.4) the second.
