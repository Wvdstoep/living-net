# Life 8 plan: act alone, ask for help, carry experience into the new (2026-12-13)

The research question for the next life: can a continuously developing agent learn WHEN to act independently, WHEN to ask
for assistance, and how to transfer what it learned to completely new situations. Sound only (no word ids at the input) is decided.

## What the world already gives it (nothing to rebuild)
- Acting alone: free moments where its own commands move it (driver 'network'), its agency sense (command ~ felt), the press
  cost, try-out presses while young, the light ladder (go to the switch, face it, press) taught by the carrier and tried by day.
- Asking: a loud call in the dark or at a fresh light gets 'yes, light on!' back (call_stats); the first-reply battery item;
  consequence records (every decision keeps what came of it: reply, light, bump, praise, by whom).
- New situations: the phone moves house every 10th day, a dead switch some days, closed curtains, the toddler world after the baby
  home, words it never heard (firstReplyUnseen), eyes-closed walks, new voices in the family.

## What is missing for the question (this is what the new life needs)
1. A real choice between doing and asking, with different costs. Today asking is free and always answered within a few moments.
   - The carrier answers a call only when NEAR (same room or next room) and not busy; far away the call is lost, so a call is a
     bet. The answer takes 2 to 6 moments (it has to come). Pressing yourself costs effort (press_cost) but works at once when the
     switch is close; when the switch is far or dead, asking is the better choice. Then 'when to ask' has an answer the records can
     teach: ask when far from the switch, when the switch is dead, when the carrier is near; act when the switch is next to it.
   - One measure per test day: ask-rate split by situation (switch near / far / dead, carrier near / far), and the share of good
     choices (asked when asking was the better bet, acted when acting was). Chance level reported beside it.
2. Help that is not only the light. The same choice elsewhere: the toybox lid it cannot open alone (ask 'open' or push), the door
   that is sometimes shut (ask 'go' or wait), the ball under the sofa (ask 'ball' or walk round). Three places, one skill.
3. Transfer tests, scored as unseen vs seen:
   - a NEW room layout on test days (same things, moved walls and switches): does it still find the switch and know when to ask?
   - a NEW thing with a new sound and name, taught once by the family, tested the next day;
   - a NEW helper (another voice, other reply words) and a day with NO helper at all (does the ask-rate drop and the own
     pressing rise?).
   - after the baby home: the toddler home on day 1 there, scored before any night in it (zero-shot) and after 4 nights.
4. Learning material for the seed: nothing new to pre-train. The seed keeps the eye and the ear only. The rest is lived.
   The family's sentences should name the choice ('you can do it', 'call me', 'I am far') so the words of the skill exist as sound.

## Tests to add to the battery (test days every 4th day, as now)
- askWhenFar / actWhenNear / askWhenDead: the three situations, 12 trials each, scored right choice, with chance.
- helpArrives: how often a call was answered (by situation) and how long it waited.
- newRoom, newThing, newHelper, noHelper, toddlerZero: the transfer items above, each next to its seen twin.

## Settings for life 8 (viewer/lab/runs.json)
- 'sound_only': true, 'code': the 7B code copy, fresh seed (eye.pt, ear.pt), world baby then toddler, test_every 4, night_steps 24,
  lr 6e-4 from the first night (H 512), blind 0.3.

## Order of building (before the launch)
1. the carrier's distance and delay for calls + press cost by distance (homelife)      2. ask / act situations + battery items (tests7b)
3. the toybox / door / ball asks (homelife, talk)                                       4. the transfer days (world variants, new thing, new helper)
5. tests for each, regression, then the launch with the user.
