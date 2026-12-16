# Life 7: training the thinking (plan, 2026-12-12)

What thinking is now (livingnet/think.py): the same core runs steps on IMAGINED input (own command + 'imagined' flag); its heads read out what it
would see / hear / feel; a worth head says whether something good follows within moments; a halt head says when to stop pondering (PonderNet); by day
the plan tries candidate commands two steps ahead in its head and does the best imagined worth, if it beats the first wish by a margin.
Trained at night: imagined next moment vs lived next moment (every sense); worth on lived and imagined moments; halt where more steps help.

Why it was quiet in life 5: worth is learned from lived rewards, and life 5 had almost none (own light a few times a day, calls never answered).
A flat worth makes every imagined candidate equal, so the plan returns the first wish. Probe (think_veto_probe.py, day 30): wish and thought-over
choice identical in all 36 steps.

## The order (each step measured before the next)

1. Rewards before planning (life 6A does this: curtain tries, answered calls, praise, about 10x the own-caused events a day).
   Measure in life 6: how often the planned choice differs from the wish; does the difference win more (light / praise within 5 moments)?
   Data: talk.py notes per free moment wishPress / chosePress / planned (6A, from today); no training change yet.

2. Score its own decisions (first training change, life 7): the diary holds wish, choice and what followed. At night the worth head learns the
   outcome of the CHOSEN command on lived moments (it does already); in addition a planned choice that lost (the light came within 5 moments of
   a wish-press it vetoed, or praise followed the wish elsewhere) is a negative example for the plan's margin, and the imagined worth of the
   candidate it took is pulled toward the lived outcome (consistency between imagination and life).
   Instrument: plannedWinRate vs wishWinRate per test day; the margin and the halt cost are night settings.

3. Imagine as far as it pays: the horizon (now 2) grows while the imagined worth still changes between steps, under the per-step cost; stop at 6.
   Instrument: ladder stages 3-5 (switch out of view) are the test of a longer horizon.

4. Inner speech as rehearsal: with the family answering calls (6A), an imagined 'on' should imagine 'yes, light on' back; saying becomes planned
   like moving (try a sound inside, imagine the answer, say what is expected to be answered). Instrument: askHeld* (held in the dark, only a word helps).

5. Memory the thinking can use: the stored place / thing map (6A memory instruments) as an input to the imagined step, so a plan can aim at a
   thing not in view (the moved phone). Instrument: memory7*, askToyboxHidden.

Rules: one step per life, measured against the life before; every step is a night / code change tried on a copy first (as the rate and the press
guard were).

## Note from the audit (12 Dec)
- A vetoed wish is NOT a mistake just because a light came later: the outcome belongs to the command that reached the world. The alternative is unknown unless tried from the same state (paired trials: copy the state, sound history, pose, world and random stream; run direct and planned branches; same continuation policy after the first divergence).
- Step 1 (causes and costs) must separate: own contact, accepted help, external rescue, no change, light lost. Goal completion apart from attention/praise.
- Claim rule: predeclare the gain (e.g. 10 points) on a fixed budget across balanced unseen situations, paired 95% interval above zero, no rise in false requests, no loss of earlier skills.

## From the second audit note (scene words, 12 Dec): the communication experiment
Carried in the dark; it says 'on'; the caregiver waits; it asks again; 'yes'; it stops; the light stays off; it notices and asks again. Vary rooms, caregivers, delays, working/broken switches. Scores: appropriate requests, unnecessary calls, stopping after acknowledgment, retries after silence. Needs: a 'delayed yes' circumstance in homelife, per-episode opportunity scoring. Candidate for life 6B or life 7 step 1.

## Emotions (owner, 12 Dec): felt from day one, the currency of thinking
A baby that cannot say what it wants cries. The agent babbles already; it has no feelings yet. Proposal for life 7 (or a 6B pilot):
- A small body-state s (2-4 numbers, e.g. comfort, arousal), not labels: simple homeostatic rules from what happens to it. Comfort falls when a want stays unmet (dark and still, held when it wants to move, a press that does nothing, a call nobody answers); rises with relief (light comes, put down, praise, a soothing voice). Arousal rises with surprise and effort, falls when calm.
- s is a SENSE: fed to the core like balance, and the night loss predicts tomorrow's s from today (so it learns what makes it feel better). That prediction IS the value the planner uses in life 7: imagine an action, read the expected comfort. Emotions and thinking become one system.
- s shapes the VOICE before words: its sound's loudness, pitch and roughness follow s (crying = loud, rough, long when comfort is low and nothing works). The family hears it: a cry brings the caregiver (picks it up, the light), later than a clear word does, so words win over crying as they come, the way they do in a child.
- s shapes LEARNING: moments with high arousal are replayed more at night (the diary's 'hot' sampling already exists for failed presses and asks).
- The family's tone is an input too: soothing vs sharp 'no' (voices in family.py carry it).
- Measures from day one: cry rate when a want is unmet vs met; cry stops after help (relief); the switch from cries to words over the weeks; comfort predicted vs lived.

## 12 Dec 18:30 UTC: the other session's Life 7 plan (Life7-Implementation-Plan.pdf, Life7-Engineering-Handoff.md) checked against this plan

Taken over from it (it corrects this plan):
- Three bounded body signals from birth instead of one comfort value: unmet need D (blocked progress on the current goal), contact need S, activation A, each with its own decay; plus a goal trace g (what it was doing). Comfort alone would let a soothing "yes" look like a solved problem; D must stay up while the room is dark.
- Drop the rule "family answers words faster than cries". Instead the family needs to find out WHAT is wanted (light, toy, put down); a word says which, a cry does not. Words pay off through their own experience, not through a scripted latency.
- Positive sounds too (play, excitement, showing a found thing), not only distress; keep playful babble as a possible success.
- Three linked records per moment (decision / execution / consequence) and paired trials from one saved state; one outcome per opportunity.
- Keep the 512 core and the direct controller; prediction heads first, choice second; let life 6 pick lr, replay and depth.

Checked and corrected:
- "A nearby yes trains the mouth to repeat a sound that only attracted attention": not true of the current code. Praise rewards only the MOVES before it (net5 act loss, praise_w on the movement reward); the voice is never trained on praise, and the echo game's "yes" is given for closeness to the target word. It is a valid warning for life 7 if a social reward is ever put on the voice, not an existing fault.
- Its scale (3 builds, 7 locked tests, separate random streams, bit-exact branching, several training seeds) is a programme of months on one machine with one life at a time. Life 7A should be the cut: body signals + goal trace + voice controls + a family that can acknowledge without helping + the three records, measured with three locked tests (dark rest vs interrupted play; reply with/without help; return to play). Prediction heads, counterfactual branching and longer thinking come after, only if 7A data ask for them. Claims will be per life (one seed) and say so.
- Scenario-matched trials with a fixed seed per trial are enough; bit-exact replay of a living moment is not needed for that.

## 12 Dec 19:00 UTC: the other session's counter-argument, checked

- It is RIGHT about the voice loop, and my note above was wrong. net5 `_talk_loss` (living-net6 lines ~554-574): where it made a sound and a family 'yes' comes in the next moment (`_reply`), the say head's target is 1.0 at weight reward_w=5.0 AND the mouth's target is its own sound picture (vpic) at weight 5.0. In 6A the family says "yes, light, on" to any LOUD unformed sound while the light has just come on (homelife.hear_robot, the call feature I added on 12 Dec), so an answered babble becomes a weight-5 imitation target of itself. Life 6A so far: day 1 calls 3/3 answered, day 2 5/5, day 3 14/8; said 33 -> 113 -> 391 of ~570-780 moments, no recognised words yet. Not proof of the loop (the planner label took over on day 3), but it is the thing to watch: vocal fraction per day vs listener guesses, and the share of 'yes' replies that followed an unformed sound.
- NOT to be changed in the running life 6. Candidate fix for 6B/7 (small): on an answered call keep the say-head reward (speaking worked) but take the own sound as mouth target only when the listener found it close to a word (closeness >= lenient); otherwise weight 1.0 like ordinary speech. Separates "attention" from "understood" with ~3 lines.
- Prediction readout from birth: agreed. Three numbers (next D, S, A) from the 512 core, linear, ~1.5k parameters, trained at night on executed moments, NOT wired into choice until the readout beats a persistence baseline on held days. Cheap, and it gives the viewer "what it expects to feel".
- Self-initiated play: agreed. In toddlerlife the world rolls the ball and it only watches; for the return-to-activity test the agent must be able to approach, push, follow and lose the ball itself, or "returning" is just following the family's routine.
- Fourth locked test, two toys (ball and teddy): it chooses one, plays, light off, call, reply, light on, both toys moved, which one does it go back to. Repeated over positions and delays. Added to the 7A battery.

## 12 Dec 19:20 UTC: Life 7A scope FROZEN (agreed by both sessions)

Correction to the voice fix (theirs, checked in talk.py): the frame field `close` is the listener's similarity to the nearest word from `hear()` when there is NO guess (can be ~0.95 for babble) and only becomes the word-specific closeness when a guess exists (line 74). So a threshold on `close` alone would pass almost every answered babble. The fix must require BOTH a guessed word (guess is not None) AND listener.closeness(wav, guess) >= lenient before the own sound becomes a mouth target. Social acknowledgment keeps rewarding the say head.

Life 7A = three bounded body signals (D unmet need, S contact need, A activation) + goal trace from birth; voice controls (loudness, pitch, duration, rhythm, pauses) with playful and distress sounds; family that can acknowledge without helping, help, refuse, misunderstand, be away; decision / execution / consequence records; linear prediction readout of next D,S,A from the core, trained at night with the core DETACHED (no gradient into the core) during the first evaluation, enabled later as a measured change; self-initiated play (approach, push, follow, lose, search the ball); 512 core kept; four locked tests: (1) dark rest vs interrupted play, (2) reply with/without real help, (3) return to the activity, (4) two toys: natural choice AND controlled trials engaged with either toy, interruptions of different lengths, toy positions exchanged, so preference is told apart from remembering. Longer imagination and counterfactual branching: 7B, only on evidence. Claims: one life, one seed, said so.
Life 6 continues unchanged and supplies lr, replay, depth and the babble-loop evidence (vocal share per day vs guesses: 5.8 / 15.2 / 50.1 / 17.7 % on days 1-4, answered calls 3/5/8/11, no recognised words yet).
