# Life 7A - my check of the other session's audits (13 Dec 2026, day 52)

Checked against the source in living-net7 and the life 6A copy. Nothing changed, life 7A still running.

## Confirmed in the code

1. **Brightness never reaches the body.** homelife.moment writes `m['check']['lit']`; body_state.events_of, talk.moment (prev_lit) and talk._resolve read `m.get('lit', 0.0)`. So for the body every moment was dark: `frozen` always true (activity trace never decays), every unanswered say counted as a half block, `progress` from the light coming never fired, and the 5-moment light consequence `lit5` could never be true. That is why lit5 is 0 every day. My earlier reading ('no press yet') was wrong.
2. **Say-head weight overwritten with 0.1.** My step 9 patch inserted `if self._relief(...)` as a new `if`; the old `elif r.get('speech') is None: sw_[b] = 0.1` (life 6 line 562, chained to the yes/no branches) now hangs off the relief check. A yes/no/word reply without relief and without teacher speech is trained with weight 0.1 instead of rw / 1.0 / echo_say_w. My bug.
3. **Interrupted play is not dark.** tests7 switches the lamp off at 15:00 with curtains open; Home7.light gives 0.03 + 0.85 = 0.88. The t7 rest/play/A-D/moved/return tests never put the room below the 0.30 dark line. My bug (step 6).
4. **`understood` is the family's recognition of ITS sound**, not the words it understands (run_life 622: `if r['word']`). I read it backwards in my say report. `ts['words']` are its own recognized words.
5. **`answered` counts 'misunderstood' events** (substring match on 'understood', run_life 621). Small.
6. **The test wrapper `disposable` does not save/restore net.body.** tests7 restores it in its finally, the older tests do not; body.new_day at dawn then starts from a test-stepped body.

## Agreed interpretation
- The 'cries when distressed' reading of days 28/48 is not safe until the body gets real brightness.
- 13 of 14 rejected nights were press-recall rejections with better loss: objectives compete; night learning did not stop.
- The echo games show first-reply sounds carry the prompt (63% vs 47% shuffled, 'on' 21/23) while the strict listener accepts 8/414: a mouth/hold problem as much as a listener problem. My 'listener first' conclusion was too narrow.

## Order for 7B (both audits agree, my order)
1. Preserve 7A (self, diary, house, body, rng) and verify a copy resumes.
2. Fix: lit path (one validated field), say-weight chain, test isolation incl. body, t7 darkness (close curtains), 'answered' substring, consequence IDs.
3. Calibrate both listeners on identical audio; short-term word hold; mouth self-correction loop.
4. Approach curriculum (recognize -> turn -> approach -> operate).
5. Action-conditioned feel forecast; fair retention check.
6. Controlled play/interrupt/ask/resume test on a copy.
