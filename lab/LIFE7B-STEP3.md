# Life 7B step 3 (13 Dec 2026): hearing, holding, saying - what was built and what the probes say

## Built (living-net7b; patch_life7b_hold.py; tests/test_hold7b.py all pass)
1. **Hold register** (net5): the last word a person said near it, as a 16-dim embedding that fades (0.85 a moment, gone after 12), one more input block
   to the core, appended LAST so a self saved without it loads with zero columns (the kept 7A day-52 self loads: core input 731, hold columns zero).
   Written to the diary ('hold'); imagination (think.imag_P) carries it. Reset at night.
2. **Delayed echo training**: _echo_loss hears the word, then 0/0/1/2/4 silent moments, THEN the mouth must say it. The hold is trained to carry the word.
3. **Self-correction in the echo game** (homelife): during the three tries the heard word stays the mouth's target (m['speech']); each try is pulled toward
   it at night, and it already hears its own previous try in its ears (talk.py mixes prev_voice into the sound).
4. **Hold battery** (school/tests7b.py, in the test battery after tests7): the person says one of its first words twice, is silent for 0/1/2/4 moments,
   then it must say it with nothing fed in. Scored by the strict family listener, by a listener of unseen voices, by the listener's nearest guess and by
   its own word head. Keys hold{d}Strict/Unseen/Guess/Head, holdChance. Viewer charts added (index.html, 4 entries).
5. **Listener calibration** (lab/listener_calib.py -> lab/listener_calib.json): both judges on identical audio.

## What the probes say
**7A's day-52 self on the hold test** (trials 4, words on/yes/no, chance 0.33):
| delay | word head right | mouth accepted (strict / unseen) |
|---|---|---|
| 0 | 1.00 | 0 / 0 |
| 1 | 0.83 | 0 / 0 |
| 2 | 0.33 | 0 / 0 |
| 4 | 0.17 | 0 / 0 |
It hears the word and holds it for about one moment, then it is gone: the same fade the audit saw in the echo games (87 / 41 / 22%). Its mouth never
makes the word, at any delay. So: hearing works for a moment, holding fails after two, saying fails always.

**Listener calibration** (clean words by speakers the listener was NOT built from, 20 each):
| word | strict family listener accepts | unseen-voice listener accepts |
|---|---|---|
| on | 0.35 | 0.25 |
| off | 0.35 | 0.15 |
| yes | 0.20 | 0.30 |
| no | 0.30 | 0.05 |
| play | 1.00 | 0.95 |
| water, door, big, little, food, in | 0.95-1.00 | 0.70-0.90 |
False accepts: silence 0, noise 0, mumble 0.23 (strict) / 0.07 (unseen). On life 7A's day-51 voice (150 said pieces): strict accepted 11, unseen 6, both agreed on 4, both heard nothing in 137.

**This matters**: the three echo words (on, yes, no) are the words the judge hears WORST, even from real people (a human 'yes' passes 1 time in 5).
The 8/414 echo score and 'yes 0/138' are partly the judge. Short vowels confuse with gone/phone/off, yes with give. And the strict judge takes a mumble
for a word 23% of the time, so praise in the echo game is noisy both ways.

## Decisions to take for 7B (not done, your call)
- Echo words: start with words the judge hears reliably (play, door, big, water, food, little) and bring on/yes/no in later with a per-word threshold,
  or keep on/yes/no and accept that the judge, not the child, caps the score.
- Judge: lower the mumble false-accept (more mumble examples, or a margin over the mumble class) before praise is trusted.
- The hold register is a scaffold the net learns to use at night; the first delayed echo nights on the continuation copy will show whether hold{2,4}Head rises.

## Still open in step 3
- The audio-classification experiment (does the first reply carry the prompt?) as a permanent battery item: needs the echo-game audio kept per battery.
- Mouth self-correction beyond 'the prompt stays the target': a comparison signal (own attempt vs prompt) as input.

## Fixes after the other session's second look (13 Dec, 09:05 UTC)
1. hold_word_tests built its homes without the family vocabulary: words like play/door/big/water would have been skipped silently. Now family=True, and the words to test are a parameter.
2. During the echo tries the praise word could replace the prompt: hear_echo replies 'yes', the next moment's speech_now became that 'yes', and my fallback copied it as the mouth's target. Now the prompt is captured at the cue (echo_cue/echo_prompt) and wins over anything said during the tries.
3. The same 'yes' pushed the held word out of the hold register. A reply word (yes/no) no longer replaces an existing hold.
tests/test_hold7b.py: 6 tests pass (incl. test_praise_does_not_replace_prompt_or_hold).

## Decision 13 Dec 10:00 UTC: first words for 7B = on, play, door, big
Set in living-net7b/school/homelife.py ECHO_WORDS (backup /app/local/checks/life7b/homelife.pre_words.py). yes/no remain in the family's speech, not in the echo game.
Real recordings per word in a family home: on 67, play/door/big 40 (test voices 40 each). The echo bank and the hold battery follow ECHO_WORDS automatically.
tests/test_hold7b.py: test_echo_words_are_spoken_in_a_family_home.
