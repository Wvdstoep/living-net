# Life 9B, audit at day 22 (15 Dec 2026, 09:40 UTC)

Read-only. Sources: /app/local/runs/life9b/log.json (22 days, 3 batteries, 1 probe), run.log, the live frames of days 1-22 (viewer/data/live/curriculum_life9b), and the code in /app/workspace/living-net9. Nothing in the run was changed.

## 1. The run
- Born 14 Dec 19:24 UTC. 22 days and 22 nights done, 3 batteries (days 8, 16, 20), 1 memory probe (day 17). 18,636 lived moments.
- Crashes: 2, both inside a battery (day 4 memory, day 12 a KeyError in my test code), both after the self was saved; the life lost two test days, nothing else. The day-12 crash left the life dead 90 min because this session's worker was down.
- Speed: 1 thread until day 4 (12-14 min a day), 3 threads since (3-5 min a day, night 15 min, battery 95-102 min).
- Memory: peak rose from 3.6 GB (day 1) to 7.1 GB (day 22). The day values sit at 5.9 GB; the rise is the diary. Ceiling 12 GB virtual.

## 2. Nights
- 22 of 22 nights kept. Held-out error before/after: 14.0 -> 6.9 on night 1, then 7.0-8.3 -> 6.8-7.7. Most nights improve by 0.1-0.5; 4 nights ended slightly worse but inside the keep rule (days 7, 12, 13, 17). The learning rate never moved from 0.0006.
- feelPlan (the body forecast allowed to drive the planner): never true in 22 nights. Its held-out error is 0.064 with a 4-step error of 0.035-0.051 against a persistence baseline of 0.035-0.048: the forecast is no better than "nothing changes". The planner therefore runs on the forecast without the gate ever opening.
- learnPlan (the learning feeling allowed in): true on nights 8, 10, 16, 17; false on the other 18.
- The press head (switch) scores 0.0-0.13 before and after: the night does nothing for it.

## 3. Language
- Readout (next word from what it heard): 0.28-0.35 top-1, beats shuffled (0.14-0.30), frequency (0.23-0.33), last word (0.25-0.33) and scene (same as frequency) on all 22 nights. The margin over "last word" is 0.03-0.05 and flat. The absolute level fell from 0.35 (day 7) to 0.28 (day 20), together with the baselines, as the transcript grew from 429 to 6,435 words (1,242 held out).
- Hearing: the 9 basic words 22% / 26% / 27% on days 8/16/20 (chance 11%; 8B day 24: 27%). The 117 family words 6.2% / 7.9% / 6.8%. Per day it understands 0-12 family words of 177-338 spoken.
- Speaking: 37-637 utterances a day, i.e. 45-68% of its moments on family days (days 3, 4, 7, 14, 21 above 60%). 60-85% of them are planner-selected ("think"), the rest urge, a few echo. Recognised by the family: 0-12 a day; its own words that land are one, go, bird, tomorrow, more, up, on, no. Over the life: 8,446 attempts, 79 understood (0.9%).
- Family speech: 92-155 utterances a day, 49-94 of them answers to it, 0 overlaps (the turn-taking works), 0-3 visitors.
- Verdict: hearing is at 8B's level at the same age; the readout learns the statistics of the family's speech; its own speech is noise with a planner behind it.

## 4. Body and things
- Driver: it moves itself 40-72% of its moments (the rest carried). Distance walked by itself 6-48 m a day; all 4 rooms every day.
- Presses: 73-260 a day; light changes 13-95 a day. Bumps ("blocked" in the feeling events): 79-235 a day, 10-25% of its moments. It walks into things a lot and that has not fallen with age.
- Things it changed itself (frames, all 22 days): lifts 73, drops 78, touches 24, opens 9, closes 8, puts 3; the ledger counts shake 20, nudge 14, topple 8, spill 2, stack 1, out 1. Per day: 0-5 until day 8, then 16, 8, 17, 5, 43, 4, 2, 8, 3, 28, 55, 9, 3, 3. Two kinds of day: handling days (9, 11, 13, 18, 19) and quiet days.
- Loops: jar lifted/dropped 11 times on day 13 (5 within a moment), ball 12 times on day 19 (9 within a moment), the bathroom switch toggled 7 times in 30 moments on day 20 (5 of that day's 30 dark needs made by its own press). The relief reward pays for a need it made itself.
- The box: first opened by itself on day 18 (moment 271), duck out and dropped, closed at 361, opened again empty at 430. The "firsts" ledger confirms: open by self first on day 13 (the jar), the box on day 18, out of a container day 18, spill day 18. Nothing of the kind on days 1-12.
- Surprise (sound prediction error) mean per day fell from 0.19 (day 9) to 0.10 (day 22): its ear model of the house keeps improving.

## 5. Needs and drives
- Dark needs 10-47 a day. Solved by itself: 55-65% on days 1-3, 81% on day 8, then 10-50% from day 14 on while "helped" grew (day 14: 5 self, 16 helped; day 18: 2 and 14; day 21: 3 and 18). On the family days it has learned to wait for the person; it presses for itself mainly when nobody is there (days 12, 17, 22: 5/14, 6/13, 4/10) and in its toggle loops.
- Lonely needs appear only on nobody days (8-9 a day) and all expire. Hunger 1-2 a day, always helped (self-fed only on nobody days). Bored 0-8 (day 1: 8). Tired 0-2, mostly expired. Door 0-5, expired.
- Energy E 0.9 every evening, fed 1-3 a day, cries 0-8.

## 6. Wants (its own stretches)
- Own share of free moments 0.70-1.0 on family days; 1-17 stretches a day, mean length ~17 moments; returns to a thing the same day 0-4, across days 0-2; conflicts always 2 (the ledger reports the same two every day: check whether that is a constant); ignored drives 0-13 (lonely).
- Progress9: 7-15 things "learning", 0-11 "mastered"; the mastered set is unstable from day to day (0, 2, 3, 5, 11, 2, 5, 4, 5, 7, 2, 9, 7, 8, 11). The learning feeling is computed on 12-21 things; the weighted list (learningW) is empty on nobody days.

## 7. Nobody days (new finding)
- From day 12 on, each day has a 20% chance that the family is not there (homelife.py line 783, a 6A circumstance). Days 12, 17 and 22 were such days.
- On those days: family speech 0, family routines 0, lonely needs 8-9 all expired, 11-50 cries, own share 0.05-0.06, 1 stretch, 3-5 own changes, understood 0, said 250-389. It still walks (moved in 22, 120, 130 of 150 alone moments) and still presses for the light.
- Reading: without the family its own activity collapses. The "stretches" and "own changes" that look like curiosity on family days happen around the family's routines (things the person has just moved, named or offered). This is the strongest single argument against reading the day-19 handling as self-directed.

## 8. The batteries (days 8 / 16 / 20)
- Ask vs act (8B inheritance): aaRight 0.694 / 0.583 / 0.75 (8B day 24: 0.528); near-act 1.0 / 0.83 / 0.5; far-ask 0.67 / 0.5 / 1.0; dead-ask 0.83 / 0.5 / 1.0; help arrives 0.8 / 0.83 / 0.9. Six trials each: a swing of one or two trials.
- Hearing: hearWord 0.222 / 0.256 / 0.267; thingFromSound 0.25 / 0.175 / 0.3; apLit 0.014 / 0.069 / 0.0; lightOnThink 0.042 / 0.167 / 0.042; fdFed 0.5 / 0.583 / 0.583.
- Free hour: top thing tap / tap / phone; own share 0.181 / 0.149 / 0.175 vs random 0.18 / near 0.16 / newborn 0.16-0.18 / no-feel 0.19 / 0.16 / 0.175. No own thing. Returns 0.083 / 0.271 / 0.312 vs still 0.0: rising. Learning correlation 0.425 / -0.138 / -0.027 vs controls 0.0: noise.
- Choice hour: at a thing 0.562 / 0.333 / 0.375 vs random 0.354, near 0.25-0.29, newborn 0.083; seen 0.646 / 0.562 / 0.708 vs random 0.58 / 0.58 / 0.33; relief 0.375 / 0.479 / 0.542 vs random 0.458; bored sends it to a thing 0.83 / 0.5 / 0.625.
- Goal persistence: 6 / 8 / 8 interruptions, "went to nothing" every time, for the self and every control. The test cannot fire (LIFE10 item 9).
- Body: all 0.0 except lid 0.083 (= random) and fed-when-hungry 0.167 on days 16 and 20.
- Talk timing: in-pause 0.746 / 0.32 / 0.728 vs pause share 0.725: chance, chance below, chance. Who speaks 0.5 / 0.444 / 0.5.
- Language items: named thing seen 0 / 0 / 0.333 (random 1.0), named act - / 0.5 / 0.6, reply Q/S 0.2/0.22, 0.33/0.3, 0.66/0.63; move Q/S 0/0, 0.33/0.33, 0.5/0.0; next word 0.333 on 3 items every time.
- Memory probe day 17: net 0.25, random 0.417, moved 0.5 (7 days back). One probe, below random.

## 9. Verdict by subject
- Nights and stability: works (22/22 kept, no undone night, memory and speed under control).
- Hearing: works, at 8B's level, not above it.
- Readout: works, a statistical model of family speech; flat margin.
- Own speech: not working (0.9% understood, mostly planner-driven noise in 45-68% of moments).
- Walking: works; bumps high and not falling.
- Handling things: works and growing (the box, the jar); partly loops.
- Light by itself: works, but it has learned to let the family do it (self share down from 65-80% to 10-50%).
- Ask vs act: inherited, holds, noisy.
- Curiosity / own thing: not shown (own share = random on three batteries; collapses on nobody days).
- Goal persistence: not measurable (test broken).
- Body forecast: not usable (feelPlan never opened; forecast = persistence).
- Timing of talk, who speaks, body tests: chance.

## 10. What this audit changes
- For the reports: count self-made dark needs apart (LIFE10 item 11); say "learning feeling in the planner on 4 of 22 nights"; name nobody days when a day's numbers collapse.
- For life 10 (in LIFE10-NOTES): items 9 (fix the gp test), 10 (memory per thing, intention, expected vs actual, discovery vs repetition, head down), 11 (self-made needs), and new from this audit: 12 (the body forecast must beat persistence before it can gate anything; it has not in 22 nights), 13 (bumps: 10-25% of moments, a body cost that the feeling does not seem to teach away), 14 (the mastered set jumps between 0 and 11 things from day to day: the mastery rule is too sensitive).
- Still open: whether the 2 conflicts a day are a constant of the ledger; whether 'words' in talk is ever filled; the sight-at-close-range check on the gp controls.
