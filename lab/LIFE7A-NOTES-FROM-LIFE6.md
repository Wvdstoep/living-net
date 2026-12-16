# What life 6A already tells us for life 7A — notes to think about (12 Dec 2026, 21:30 UTC, life 6A at day 16)

Not decisions. Each point: what life 6 shows, where it comes from in the code (living-net7 has the same lines unless said), what 7A has for it, what is open.

## 1. The "tomorrow" loop: one answered word takes over its whole voice

| day | moments | said | understood | of which "tomorrow" | chosen by the planner |
|---|---|---|---|---|---|
| 10 | 567 | 313 | 10 | 10 | 261 |
| 11 | 501 | 251 | 49 | 49 | 210 |
| 12 | 454 | 361 | 287 | 287 | 327 |
| 13 | 559 | 518 | 500 | 500 | 501 |
| 14 | 644 | 190 | 174 | 174 | 65 |
| 15 | 559 | 231 | 195 | 190 | 157 |

**Mechanism (read in the code, not guessed):**
- homelife.hear_robot line 325: a word that asks for nothing (not stop/go/on) and the family is home → `self.reply = word`: the person says it back, every time, at listening 0.8.
- net5 `_reply` line 552: a word said back is kind `'word'`. In `_talk_loss` (lines 575–591): kind 'word' → say-head target 1.0 with weight 1.0 ("talking works, even if refused") AND the mouth copies the person's clean word with weight 2.0 ("the person said back the word it was trying: copy that").
- So each "tomorrow" that is said back trains two things at once: *speak more* and *shape the mouth towards "tomorrow"*. No 'yes' is needed. The life-7A voice gate (answered = 'yes' AND near a word) does not touch this branch.
- The planner (think.plan, say = vSay > vQuiet + 0.02) chose 501 of the 518 on day 13. Its worth head is trained on `_good` (think.py 56–62): the light came on OR 'yes' after its sound. Why imagined worth is higher after speaking is still to be read out of the diary (the share of said moments followed by 'yes' within 3: calls at the light answered 'yes, light on', the echo game's 'yes').
- Day 14 the planner's share dropped (65) and the urge took over (117); day 15 'on' appears 9 times (5 understood). Watch two more days before calling it a drift.

**What 7A has:** the voice-controls gate (ans AND near a word), decision/execution/consequence records, the family that acknowledges without helping, delays, misreads, refusals; a felt body with D (need) and S (contact).

**Open for 7A (to decide before birth):**
- a. Saying a word back must not be a reward in itself. Options: (i) the 'word' branch copies the clean word (pronunciation) but does NOT raise the say head; (ii) the family's echo habituates: the n-th repeat of the same sound in a row is echoed with falling probability (real parents stop echoing the 50th "tomorrow"); (iii) echo only when the word fits the scene (the thing is in view or the family just used it).
- b. The say head's "talking works" should come from the felt consequence: D or S fell, or the light came, within k moments after the sound (the cons record has reply, lit, lit5, feel). Not from the kind of reply.
- c. The worth target `_good`: add "felt better" (D or P fell by > x, S fell) and keep the light; count 'yes' only when something followed (lit5 or a felt change). Otherwise the planner learns that making people say 'yes' is the good thing, which is the loop one level up.
- d. A babble-loop alarm in the viewer day table: vocal share (said / moments), top-word share (max own / said), planner share of says. Life 6 would have shown 93% / 97% / 97% on day 13.
- e. Measure in 7A from day 1: cries → words shift must be read against this: a word repeated 500 times a day is not the shift we mean. Count distinct understood words per day and words that got something (lit5 or a felt drop).

## 2. What grows in life 6 (keep in 7A)
- Agency: right about whose movement 0.43 → 0.79 → 0.72 (days 4, 8, 12); own felt as own 0.19 → 0.58 → 0.50 with carried 0.17–0.31. The efference copy works; 7A keeps it unchanged.
- Ladder 1 (its press makes the light) 1.0 at every test, random 0.83 → 0.42. Its own presses rise over the days (night record 0.0 → 0.5 of free moments). Steps 2–3 (go to what it sees, the switch at dusk) stay at 0–0.25 at day 12: it does not yet go anywhere on purpose. 7A's goal trace g and the records are built for exactly this step; read ladder 2 as the first thing to move in 7A.
- Scene words 0.29 → 0.25 → 0.52 (shuffled 0.14 → 0.24, routine 0.5 → 0.74): it picks up the family's rhythm by day 12. In 7A the family speaks less by default (acknowledges, delays): check the rhythm still gets through, or it will learn less of it.
- Nights: all kept but day 8; loss 13 → 4.8; memory stable ~3.5 GB with the big model. Same settings for 7A's nights.

## 3. What does not move in 12 days (think about, not necessarily fix in 7A)
- Naming what it sees 0.16–0.18 lit, dark 0.12–0.15 (chance 0.13). Knowing the room lit 0.40–0.46, dark 0.33–0.58, eyes-closed tracking ~0. Hearing a stranger's word 0.13–0.14 (chance 0.11). Mastery gate 0/24, toddler core 0/9.
- Life 4 got names lit to 0.58 with lessons in steps and the echo game; life 6A has the ladder and the changing world instead. A 12-day-old does not name things either; but if 7A is to choose between futures, it must at least tell the ball from the teddy. 7A's world has the rumble and the rolling ball (sound + motion): a new chance for 'which thing' from sound and sight. Read namesLit and thingFromSound at day 8 of 7A against life 6; if still at chance, the eye side needs its own step, not more days.
- Asking for the light (askLightNet) 0 at every test in life 6 and 5. In 7A this is the reply-and-help test (t7A..D); the same 0 at day 4 of the copy run. The first number above 0 there is the first evidence of "choosing between futures".

## 4. Small things seen in the copy run to carry into the birth call
- The ball rolls on by itself after a push: the natural-choice test must read the toy positions at rest, or the ball ends nearer by itself (4/4 in the copy run).
- `lit5` was 0 all four days in the copy: at an age that cannot reach a switch that is expected; make the viewer say "no press yet" instead of 0.
- The copy's understood 0.75 in the talk test at day 3 with the small model: look at what it said and what the listener accepted before trusting it (the same lenient-listener effect as the "tomorrow" loop could be behind it).
