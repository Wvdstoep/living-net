# Life 9 plan: goals that grow from drives, in a world worth wanting things in

Written 14 Dec 2026 (the user's decision on day 23 of life 8B). Life 8B keeps running on its code until its test days are in; life 9 is a
new life with a new purpose. Part A is the purpose and the world; Part B (written earlier the same day) is the fuller body it needs.

## Purpose, said so that data can carry it
Life 8 asked whether the agent can learn to ask for help or act by itself. Life 9 asks whether GOALS can grow in it from drives
alone: does it, with no new drive added, come to spend time on things no drive forces it to, does what it chooses change as it
learns, and does it pursue a thing it chose instead of resting when it is not hungry? In children goals are not given; they grow out
of drives meeting a rich world and people who want things. Life 9 gives it those three and measures what grows. The claim to
test, written before the run: by day 60, with no drive pointing at it, the agent reliably goes to a thing of its own choosing, acts
on it in a way it learned itself, and does so instead of resting when not hungry; a second seed does the same with a thing of its
own. Ties and no-movement are reported, never counted as wins.

## Founding text (14 Dec, kept word for word; binding for the whole build)

The owner asked that this analysis be the measure of life 9: every one of the five items below is built in full, none is cut down to a thinner form. A step counts as done only when its item here is met.

> In a child, goals grow from four things, and we have only the first one in a thin form.
>
> 1. Drives that conflict. We have hunger and dark. A child has hunger, warmth, tiredness, discomfort, fear, and above all a drive to be with people and a drive for novelty. Goals appear when drives conflict and the agent must choose: stay near the parent or go to the interesting thing. One drive at a time produces a reflex. Two drives in conflict produce a decision, and a decision repeated becomes a preference, and a preference is the seed of a goal. Our agent almost never has to choose between two wants.
> 2. Competence pleasure. Children repeat what they just learned to do, for its own sake. We have a small effectance reward from 7C, but it is drowned out by the body signals. The agent should feel good when its prediction of the world gets better and when its actions have effects it predicted. That is the learning progress signal, and it is the best-understood mechanism in the field for goals that come from inside (Oudeyer and Kaplan's intrinsic motivation work, Schmidhuber's curiosity). It is not in our agent in a form strong enough to steer behaviour.
> 3. A world with things to want. Our home has a switch, a fridge, a ball under a sofa, a door. The agent can press, eat, and wait. There is nothing to build, carry, open, stack, break, or hide. Without objects that can be changed in many ways, there is nothing a goal could be about. The learner is not the bottleneck now. The world is.
> 4. People who have goals and show them. A child learns what a goal is by watching others pursue theirs, failing, retrying, and being pleased. Our family talks and feeds. It does not want anything in front of the agent. It never tries to reach a cup, fails, tries again, and smiles. Goals are learned largely by imitation of goal-directed behaviour, and we show none.
>
> "The goal is food and it does that alone already" is true and it is the proof of the mechanism: a drive plus a world that answers it produces a goal. Hunger becomes "go to the fridge". The reason we see only that one is that it is the only drive with a world that answers it richly enough.
>
> Life 9 is the first life whose purpose is self-made goals, judged by one question: does the agent spend time on things no drive forces it to, and does what it chooses change as it learns? The wider action space (backwards, sit, reach, grasp, point) is necessary for this but it is the hands, not the reason.
>
> * Three or four drives that can conflict. Hunger, tiredness, closeness (it feels worse the longer no family member is near), and novelty (it feels worse when nothing changes). Each with its own body signal, each tested on its own first so we know the agent feels it. Then let them conflict on purpose: the interesting thing is in the other room from the parent.
> * Learning progress as a feeling. Not "surprise", which rewards noise, but "my predictions about this thing got better over the last minutes". It should feel good to be learning and boring to be where learning has stopped. This single change is what makes an agent move from toy to toy by itself, and it is well documented in the literature.
> * A world of manipulable things. Ten to twenty objects with real physics in the simulator: things that can be pushed off a table and fall, containers that hold other things, a drawer, a box with a lid, a cup that can be filled, blocks that stack and topple. The agent must be able to change the world in ways that are not pre-scripted. This is the biggest build and the one with the most payoff.
> * A family that wants things. The caregiver should pursue visible goals in front of the agent: look for the keys, carry dishes, fail to open a jar and try again, and show pleasure when done. Later the caregiver should hand things to the agent and wait, hold a thing out of reach and watch what it does, and play give-and-take games. That is where joint attention and the first shared goals come from in children.
> * A ledger of its own wants. The needs ledger from step 5, extended: every stretch where the agent does something no drive forced is recorded, with what it was looking at and whether it repeated it. If those stretches grow over the life and cluster around certain objects, that is a goal forming, and we can show it in a graph no one can argue with.

Acceptance list drawn from it (each ticked off in LIFE9-BUILD.md "Built" with the test that shows it):
- drives: hunger, tiredness, closeness, novelty, each its own body signal, each with a single-drive test, plus a conflict test (interesting thing in the other room from the parent);
- learning progress: a per-thing prediction-gain signal over minutes, not surprise; a test that it moves from toy to toy;
- things: 10 to 20 objects with fall, containment, lid, drawer, fill, stack and topple; unscripted change;
- family: visible goals (search, carry, fail and retry, pleasure), later hand-and-wait, out-of-reach, give-and-take;
- wants ledger: every unforced stretch recorded with gaze target and repeats; growth and clustering plotted per day.

### Note (14 Dec): outside advice checked
A reading from outside the project (forward world models, hierarchical goal conditioning, curiosity-driven credit, motor babbling, a slow memory layer) was checked against what exists: the self already predicts the next moment from its senses and its own action and plans over those predictions (think.py), 7C already runs curiosity and try-out actions, and the night is the slow layer. What it adds is already in this plan: a goal state held across moments (step 4, drives and the wants ledger) and prediction gain per thing (step 6). Nothing to add to the build order.

## Part A1. Where goals come from: the four sources, each as a build item
### 1. Drives that conflict
Now: hunger (energy store) and dark. One drive at a time gives a reflex; two in conflict give a decision; a decision repeated
becomes a preference; a preference is the seed of a goal.
- Four drives, each a felt body signal with its own range, tested alone before they meet: hunger (as now), tiredness (rest refills
  only when still or sitting, and only when nothing is loud), closeness (grows the longer no family member is in sight or hearing;
  falls when one is near, faster when touched or spoken to), novelty (grows when the senses have not changed for a while; falls at
  change: a new room, a moved thing, a new sound).
- Conflicts on purpose: the interesting thing is in the room without the parent; the bottle is in reach but the parent is calling
  from another room; it is tired and something new is rolling past. The world's day plan places at least two such conflicts a day
  and the ledger records which drive won.
- The feel forecast (dfeel) and the worth already take the felt body; nothing new in the network except the longer feel vector
  (padding of old pages as for the body in Part B). The planner's 'good' stays 'a need resolved, once' (8B step 5) for all four.
- Check: with one drive on at a time the agent moves toward its relief within the week (bottle, sitting, the parent, a new
  room); with two on, the chosen relief is recorded and not constant (a constant choice is a reflex, not a decision).

### 2. Competence pleasure (learning progress as a feeling)
Now: a small effectance reward (7C) drowned by the body signals; surprise, which rewards noise.
- Learning progress, not surprise: per thing / place it attends to, the night and the naps keep the recent prediction error of its
  look and sound forecast for that thing; the FEELING is the fall of that error over the last minutes of attention (positive when
  it is getting better at predicting the thing, zero when it has stopped learning or never could). A thing it has learned becomes
  boring; a thing it cannot predict at all (the TV) is not interesting either; a thing it is getting better at is.
- Put it where hunger is: a body signal (good when learning, dull when not), in the feel vector and in the worth, with a weight
  tuned so that it can win over mild hunger and never over strong hunger. Its own actions count double: the error fall of
  'what happens when I push this' beats 'what happens when I watch this'.
- Check (the one that matters most): on a test day with nothing loud and no drive on, does it go from thing to thing, staying
  with each while its error falls and leaving when it flattens? A random walker and a frozen self are the controls; time spent at
  a thing against the fall of its error for that thing is the graph.

### 3. A world with things to want (the richer world)
Now: a switch, a fridge with a bottle, a ball under a sofa, a toybox lid, a door. It can press, eat, wait.
- Ten to twenty things with real, simple physics in the simulator: push a thing and it slides and falls off the table (a thud, it is
  now on the floor), containers that hold things (a box, a cup, a drawer, a bag), a lid that opens and closes, blocks that stack
  and topple, a cup that fills at the tap and empties when tipped, a door that opens with a push and swings shut, a ball that rolls
  and bounces off walls, a light switch per room, curtains that dim a room, a music box that plays when its handle turns, a
  soft toy that squeaks when squeezed. Each thing has state (where, open/closed, full/empty, on/off, held by), each state change
  makes a sound and a look change, and each is written as a settled record in the diary (like the lamp in 8B step 1) so credit is
  honest.
- The agent must be able to change the world in ways not scripted: the physics is small (2D positions, height tiers floor / low /
  table, holding, containment, open/closed) but general, so that putting the ball in the cup, the cup in the box and closing the lid
  is possible without anyone having written that sequence.
- Things move during the day without it: the family uses them (see 4), so the world changes whether or not it acts; novelty has
  a source other than itself.
- Check: a scripted driver can perform every state change; every state change leaves its record; the random walker's rate of
  state changes per hour is the floor the agent must beat.

### 4. People who have goals and show them
Now: the family talks and feeds. It wants nothing in front of the agent.
- The caregiver pursues visible goals in front of it: looks for the keys (opens drawers, finds them, says so), carries the cup to the
  table and drinks, fails to open the jar twice and succeeds the third time with a 'there!', stacks blocks and knocks them down
  and laughs, puts things back where they belong at the end of the day. Every routine is goal, attempts, failure, success, and
  pleasure shown (voice and look), so what a goal looks like from outside is in its diary thousands of times.
- Give-and-take: the caregiver holds a thing out and waits (reach / grasp from Part B); hands it the cup; takes the ball and gives
  it back; later holds a thing out of reach and watches what it does (ask, reach, point). Joint attention: the caregiver looks
  at what it looks at and names it (the 8B step 6 binding then gets speech + object + second view every time), and the agent's
  look at a thing the caregiver then names is the first shared goal.
- Imitation target: the night's act loss already copies the carrier's moves when they led to something; with the routines above
  the imitation target shows reaching, carrying, opening, stacking, sitting, every day.
- Check: the caregiver's routines run and are recorded as settled records with actor = person; the number of state changes by
  person per day is in the day log; the agent's first state changes of each kind come AFTER it has seen the person's (or not: that
  would be a finding too).

### A ledger of its own wants (the measurement, built before the life starts)
The needs ledger (8B step 5) extended with WANTS: every stretch of free driving where no drive is above its threshold is a
stretch of own time; the ledger records what it attended to (thing, place), what it did (state changes by actor = self), whether it
came back to the same thing later the same day and across days, and which drive, if any, was rising meanwhile. Per day: own time
as a share of free time, the things it returned to, the state changes it made in own time, and the drive it gave up for them. If
own time grows over the life and clusters on certain things, that is a goal forming, and the graph shows it without a word of
interpretation. The test days (every 4th, as life 8) add: the free hour (no drive on, family present but busy), the choice hour (a
mild drive on and the chosen thing available), both with random and frozen controls, 48 starts.

## Part A2. Speech and sound: from a wall of noise to a language it can follow
### Where sound is now, and why it sounds amateurish
- A moment is 0.5 s. Single words are the loudest half second of a real recording (97 words, ~150 speakers each). Sentences are
  Piper TTS (en_US libritts, 904 voices) cut into 0.5 s chunks with the words placed by letter count. Family sentences come from 18
  fixed lists (about 110 sentences, one topic each: kettle, fridge, tv, ...). A moment can hold, mixed together: a word from a near
  person, a word from a far person at a random angle, the sentence chunk, the TV (a real voice plus laughing), appliances, its own
  steps, a door, and noise. Nothing waits for anything: words and sentences overlap, every voice is at the same loudness scale,
  speakers change at random every sentence, and the single words are cut from their context.
### What to change
- One speaker at a time, with turns. A speech scheduler in the home: the near person speaks, then pauses (0.5-2 s), then the
  next utterance; two people never start together; a far person speaks softer and only in pauses; the TV is off while someone
  talks to the baby (as parents do). The agent's own babble gets an answer only in a pause after it stopped, which is the
  turn-taking children learn first.
- Whole utterances, not half-second cuts. Words as whole recordings with their natural length (a short word 0.3 s, a long one 0.7 s),
  placed on the moment grid with silence around them; sentences from the TTS with word timing taken from the TTS phoneme
  alignment (Piper gives per-phoneme durations) instead of letter counts, so the heard word labels (the subtitles that still exist
  for the judge and for the tests) are right to the moment.
- A real speaking rate for a baby: slower (length_scale 1.3-1.6), higher pitch variation, short sentences first (one to three words
  for the first weeks: 'ball', 'the ball', 'look, the ball'), growing to five or six words by month two, the way the stock of
  sentences grows in a child's home.
- Two steady voices. Mummy and daddy are two fixed voices for the whole life (they are now, 75% of the time); visitors are rare and
  announced ('hello! auntie is here'). The agent should be able to recognise WHO speaks before it understands what: the ledger
  logs who, and a test asks whether its state differs by speaker.
- Speech about what is happening, generated, not drawn from lists. Sentences built from the settled records as they happen: actor,
  action, thing, place, result ('daddy opens the drawer', 'the cup is full', 'oh! the blocks fell', 'where is the ball? under the
  sofa'), with the baby's own actions narrated the same way ('you pushed the cup!', 'you have the ball'). A small grammar with
  slots over the thing / action / place / state vocabulary gives thousands of distinct sentences from the same words, and every
  sentence is about something in view or just heard. The 97-word vocabulary grows with the things (about 150 words: things,
  actions, states, places, people, a few function words), the judge grows with it, and every new word has real recordings or the
  TTS as its reference.
- Prosody that carries meaning before words do: praise high and warm, warning low and sharp ('hot!', 'no!'), questions rising, the
  name of the baby before a sentence meant for it. The TTS cannot do this on its own; the fix is a small set of pitch and tempo
  transforms applied to the waveform per sentence kind, checked by ear once.
- The ears. The ear (livingnet/ear.py) sees 0.5 s at a time with a 10 ms hop. Keep it, but give the core a longer hearing memory
  through the window (12 moments = 6 s already) and add a 'who' head (speaker) and a 'turn' head (is someone speaking now, has it
  stopped) next to the word head, both self-supervised from the scheduler's truth.
- Its own voice. The mouth stays; what changes is that the family answers babble in pauses, repeats the word it approximates
  ('ba... ball! yes, ball'), and that the echo lesson uses the whole word with its natural length.
### Checks
Audio of a test hour rendered to a file and listened to by the user (the ear is the judge here); the word timing error of the
subtitles against the TTS alignment under 100 ms; never two speakers starting in the same moment; the share of moments with
speech, with silence, with background only, per day in the log; the hearWord test on the same clips as life 8 plus the new words;
a speaker test (mummy vs daddy from sound) with chance 0.5.

## Part A3. How to judge life 9 (fixed before the start)
- The claim above, on two seeds, at day 60, with the four controls (random walker, frozen self, scripted driver, a self with the
  learning-progress feeling off).
- The ledger graphs: own time per day; things returned to; own state changes per kind; drive given up for own time.
- The language graphs: words understood from sound (97 then ~150), speaker recognised, turn-taking (babble answered in pauses).
- What would count as a null result and still be worth reporting: own time does not grow, or grows but stays spread evenly over
  things (novelty seeking without preference), or the learning-progress feeling is needed (the control without it shows nothing).

## Part A4. Honest cautions
- Words will slow down for a while when the world gets rich; attention goes to things. Expect the word count to stall for some weeks
  and do not read it as failure.
- Four drives plus a feeling plus a rich world is a lot of knobs; each is built and tested alone before they meet (the 8B rule: one
  change, its check, then the next). The order below keeps that.
- The pod: the richer world and the longer sound are more compute per moment; measure a day's wall time at each step and keep the
  memory under the ceiling (10 GiB for the pod, run under 8 GB). The night may move to a GPU later; the day stays here.
- Language used in the lab notes stays what the data can carry: drives, feelings, own time, goals forming. The wider meaning of
  the project is the user's and stays out of the notes.

## Part A5. Order of building (after 8B's test days are in and the switch to the dev code has run)
1. Part B body first (signed forward, posture, reach / grasp, settled records): without a hand there is nothing to do with things.
2. The world of things with state, sounds and records; the scripted driver and the random walker as floors.
3. The speech scheduler (turns, whole words, timing from the alignment, two steady voices, slower), with the listening check by the
   user; then the generated sentences from the records; then the vocabulary growth with its judge.
4. The drives, one at a time, each with its one-drive check; then the conflicts; the ledger of wants in parallel (it only reads).
5. The learning-progress feeling, with its graph on a frozen self first (the error fall exists before it is a feeling).
6. The family's goal routines, give-and-take, joint attention.
7. The test days (free hour, choice hour, speaker, turn-taking, the paired-start body tests from Part B), 48 starts, two seeds.
8. Birth: fresh (blind days, sound only, as life 8) or grown from the 8B self with padded pages, decided by 8B's results.

---
# Part B. The fuller body (written earlier on 14 Dec; unchanged)
## Where the act space is now
- The act head (livingnet/net5.py, out_act) has 6 numbers: forward m, sideways m, turn deg, press, gaze x, gaze y. Saying is a
  separate head (out_say) and the mouth. The world (school/homelife.py, Home7.step) only takes forward, turn and press: sideways is
  carried in the vectors but never moves it, forward is clamped to 0..1 (no backing up), there is no posture and no hand.
- The body sense (BODY = 11 + feel) carries what the body did last moment: move 4 (forward, sideways, turn, press) + balance 7 +
  the felt body (need, stress, arousal, energy...). The efference copy (OWN = 5) is its own last command: forward, sideways, turn,
  press, said. The diary stores 'body' and 'own' per moment; the night's act loss copies the next moment's body from the state
  (the carrier's moves, and its own moves only when they led to something), the planner imagines the next moment from the command.

## What to add, and what each one costs
| action | world effect it can sense | why it helps | risk |
|---|---|---|---|
| backwards (forward in -1..1) | the view recedes, the bump ends | gets out of a corner without turning; the bump lesson has an answer | backs into things: a rear contact sense is needed |
| sideways (already in the vector) | the view slides | passes a thing in the way | more random drift while exploring |
| left / right as a signed turn (there already) | - | - | - |
| sit / stand (posture 0..1) | eye height changes the view (lower crop of the panorama), stillness, rest refills faster | tiredness gets an action; a reason to stop moving other than a wall | sits all day if rest is the only reward: sitting costs boredom |
| reach / grasp (hand toward a thing within 0.5 m) | contact sense in the hand, the thing moves with it, weight | the three help places become solvable alone (lid, ball, door), the bottle can be lifted, giving a thing to a person | an extra press-like habit: reaching everywhere; needs the same settled credit as the press |
| point / show (hand toward a far thing) | the person looks and names it | a second way to ask, before words | none if the person only answers when it is held out |
| look (gaze, there already) | - | - | - |

Start with backwards, posture and reach/grasp. Point comes with the words work. Sideways stays as it is.

## What changes in the network
- out_act grows from 6 to 9: forward (-1..1), sideways, turn, press, gaze x, gaze y, posture (sit..stand), reach (0..1), grasp
  (hold / let go). About 1.5 K parameters more; nothing else in the core changes size.
- BODY grows by 4: posture, hand contact, hand load (weight of what it holds), rear contact. OWN grows by 3 (posture, reach,
  grasp). The pack/_pad trick used for new words (_pad_cols) is needed for body and own too: an older self's diary pages get zero
  columns for the senses that did not exist. A life 9 born fresh does not need it, a self grown from 8B does.
- Each new action needs the same four connections the press got in 8B step 1, or it will be a habit: (1) an attempt record from
  the simulator (reach: id, contact, what, lifted; posture: from, to), (2) a settled effect in the diary (held: the thing's id;
  lamp-like change records for lid open, door open, ball out), (3) its OWN effect as the credit (the act loss copies a reach only
  when the record says its hand made contact and the thing moved), (4) a wasted-action cost like press_cost for reaches that touch
  nothing and for sitting while a need is loud.
- The planner's imagination (think.py) rolls lived commands: it takes the longer command vector unchanged. The worth target _good
  gets two more goods: a thing lifted that it reached for, a need resolved by its own hand (the bottle). The feel forecast (dfeel)
  takes the longer own vector unchanged.
- The behaviour set (8B step 2) gets hits and restraint per action: own reach that lifted; own sit when tired that was followed by
  rest; restraint = no reach when nothing is in range.

## What changes in the world (homelife, family, tests)
- Home7.step takes forward in -1..1, a posture and a hand. Eye height: standing 0.35 m, sitting 0.2 m (the panorama crop moves;
  the ir and depth rays start lower). Rear contact: the same wall test as the bump, behind it.
- Things that can be held: the ball, the bottle, a block, the lid handle. A held thing follows the hand; letting go drops it where it
  is. The toybox lid opens when lifted at its handle, the door when pushed (reach + forward) within 0.4 m.
- The carrier must also DO the new actions in front of it, or the imitation target never shows them: the family's routines get
  sit-down moments (dinner, tv), picking up the ball and the bottle, opening the lid. The lessons (school lessons 1-6) get a reach
  lesson with paired starts (left / right of the thing) like the approach lesson of 8B step 3.
- Tests, 48 paired starts each, scored by the settled records: back out of a corner (bump then free within 3 moments), reach the
  bottle when hungry and in range (vs ask when out of range: the act/ask battery with a hand), lid / ball / door solved alone,
  sit when tired and nothing is loud (and NOT sit when hungry with the bottle in range). Controls: a random policy and a frozen
  self, as in life 8.

## How it will likely behave at first
- Every new action starts as noise: more wasted moves, more bumps (now also backwards), reaching at nothing. The wasted-action
  cost and the settled credit keep it from becoming a habit, as the press did in 8B; expect the first week to look worse on the
  movement tests than life 8 before it looks better.
- Posture is the one that can collapse the day (sitting all the time): rest refills only while sitting AND nothing is loud, and
  sitting while hungry gets the same cost as a wasted press.
- Reach is where the biggest change should show: the three help places and the bottle stop being ask-only, so the act/ask items
  get a real 'act' branch and the needs ledger (8B step 5) gets 'self' endings.

## Order of building (after 8B steps 3-8 have run)
1. Body and world: signed forward, posture, hand with contact and load, held things, the settled attempt records (with tests).
2. Diary and network: BODY/OWN growth with padding of old pages, out_act 9, the credits and costs, the behaviour set per action.
3. Family: the carrier's routines show the new actions; the reach lesson with paired starts.
4. Tests: the paired-start tests above, random and frozen controls, in the viewer's day table.
5. Life 9 is born fresh (blind days, sound only, as life 8) OR grown from the 8B self with padded pages: decide by then from 8B's
   results; a grown self keeps its words but brings its habits.
