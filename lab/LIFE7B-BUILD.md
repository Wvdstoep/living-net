# Life 7B build log (started 13 Dec 2026, while life 7A runs on)

Code: /app/workspace/living-net7b (copy of living-net7 at 7A day 52). living-net7 is NOT touched: life 7A runs on it.
Backups of every patched file: /app/local/checks/life7b/pre_*/. Tests: living-net7b/tests/test_signals7b.py, test_preserve7b.py.

## 7B.1 preserve 7A - done
- Day-52 self (age 51, 37 kept / 14 rolled-back nights, diary 30,878 moments), log, home, mastery, stage: /app/local/checks/life7a-keep/day52/ and on the box as living-net/saves/life7a-day52.tar (512 MB). self.pt sha256 cce1fa6a15a29bb7...
- Restore verified: the 7B code loads it (4.8 s, 1.8 GB peak) and lives 6 moments in a Home7 with the kept house (lab/probe_life7a_restore.py -> RESTORE-OK).
- What 7A's own save lacks (audit, confirmed): the net's python/torch/numpy random states, the toys' positions, the toybox, the curtains, the echo-habituation state. 7A's day-52 copy therefore continues with fresh dice and the toys at their birth places. 7B's save_self / home_state keep all of these (patch_life7b_preserve.py); older saves load as before.

## 7B.2 signals - done (patch_life7b_signals.py)
1. lit_of(m): the one brightness (check.lit); a moment without it raises. Used by the body events, the relief check and the light consequence. Before: m.get('lit', 0.0) = always dark.
2. say-weight chain restored: yes/no/word keep their weight; 0.1 only for unanswered and no teacher speech; relief on top.
3. disposable saves and restores the body.
4. 'answered' excludes 'misunderstood'.
5. tests7 _dark(): lamp off AND curtains closed; the interruption really drops below 0.3 (was 0.88).
Regression in the 7B code: test_echo7, test_tests7, test_feel7, test_records7, test_play7, test_family7 all ok.

Still open from the audit, same step: a consequence record with an id, actor and expiry (today: a boolean dark-call flag and a 20-moment light window, HORIZON=20, not 5); the 5-step brightness reward in net5 (_lit_ahead) on raw pixels; retention check beyond press recall.

## Runs registered, NOT launched (lab/life7b_register.py)
- life7b_cont: the kept day-52 self in the corrected code (controller takes init_self for a run whose out/ has no self yet).
- life7b: a fresh birth with the corrected signals.
Order agreed with the other session: validate 7B on the continuation copy first, review, then the fresh birth. One life at a time: 7A must stop (at a day end) before either starts.

## Next steps (the other session's order, accepted)
4. calibrate both listeners on identical audio (clean unfamiliar voices, silence, babble); report accept/miss/confusion per word
5. short-term word hold (delay 0/1/2/4 moments; score intended word separately from the sound)
6. auditory self-correction loop: hear own attempt, compare to the prompt, adjust voice controls, try again; consolidate at night
7. visual targeting + approach curriculum (recognize -> turn -> approach -> stop -> operate -> dim -> dark)
8. night learning: whole-episode validation, balanced replay, smaller shared update after a rejection, retention across move/hear/talk
9. action-conditioned feel forecast (change in D,S,A given a candidate action, 1 and 4 steps)
10. controlled play / interrupt / ask / resume test on a copy; the audio-classification experiment (first reply carries the prompt) goes into the permanent battery.

## Corrections to my 13 Dec notes (from the other session, checked)
- The rest test (22:30) IS dark; only the play/interrupt scenes (15:00) stayed bright. The rest-vs-play comparison was therefore dark-vs-bright.
- lit5 uses a 20-moment horizon (talk.HORIZON), not 5.
- The recalculated need curves are a sensitivity analysis with actions held fixed, not a bound on a corrected living agent.
