# LivingNet — one network that lives (working name)

**The main goal (owner 2026-12-10).** Today the Living Lab is about a dozen separate parts, some borrowed (the eyes, Whisper, the depth network), some its own, and much of what it knows sits in tables. The goal is **one trainable network** with the same design: several senses in, a memory it reads and writes, a day phase (live, weights frozen) and a night phase (replay and training), its own ears instead of Whisper. Others can then download it and raise it on their own life data. It must **not be turn-based**: no prompt, no answer; it runs, and speaks when it has something to say.

**Order.** The twin's school in the Living Lab must first prove that the design learns. The same days and the same scoring then train and test this network. This project is separate so the lab is never at risk.

## What v0 proves (tests/test_core.py, toy life)

1. **Ticks, not turns.** An output on every tick, also when no sense delivered anything; born silent; it speaks by itself only when sure and nobody else is speaking.
2. **Day is memory, night is weights.** A thing named once is known the same day with no weight changed; the night replays the day into the weights; afterwards the name survives with the memory emptied. A night that does not improve held-back moments is rolled back.
3. **A self is one file**: weights + memory + age.

## The design

| Part | Role | v0 | Target |
|---|---|---|---|
| Senses | each stream becomes a latent per tick; a silent sense is allowed | vectors in | eye: image patches to object slots; ear: a causal audio stack on the raw sound (replaces Whisper); body: motion sensor; clock: time of day |
| Core | the running state, one step per tick, constant cost for ever | a GRU cell | a state-space or recurrent-transformer core with a rolling working memory |
| Memory | fast store written in the day without gradients, read by likeness | look to heard sound | keyed by learned latents, re-indexed at night; places, things, moments (the lab's world) |
| Heads | every tick: expected sound, expected next look, speak or stay silent, surprise | yes | plus focus, feeling, action; speech as sound units |
| Night | replay, train, accept or roll back | yes | prioritised replay (surprise, feeling, naming), memory pruned into weights |

Closest existing work, and the difference: full-duplex speech models (Moshi) run without turns but have no life memory or nights; world models (Dreamer, V-JEPA) predict but do not name or converse; complementary-learning-systems theory (fast hippocampus, slow cortex, replay in sleep) is the blueprint and is rarely built as one deployable network.

## What a standard framework lacks, and what we add on top of PyTorch

PyTorch trains on batches of independent samples. This needs: a **stream runtime** (a tick loop with a persistent state, senses arriving at their own rates, real-time deadlines), **online memory writes** outside the gradient, a **day/night scheduler** with accept-or-roll-back, and a checkpoint that is a **self** (weights + memory + age). These are a thin runtime layer here, not a fork of the framework.

## Roadmap

- [x] N0 the core mechanics on a toy life (this version).
- [x] N1 (2026-12-10) the twin's school days as its data (livingnet/net1.py, school/prepare.py, school/run_school.py): the same real photos (each named object through frozen born eyes: DINOv2 ViT-S/14, learned without words) and the same real parent sentences as word units, tick by tick. Nothing tells it which word of "is that your airplane" belongs to the thing: its name guess is the word it expects there MORE than anywhere (habituation to common words). First run, 60 days (ages 6-20 months), about 3 s a day on a laptop CPU: on 1,164 looks at photos it had never seen, right word first among 2,591: 29 % from its weights alone (41 % in its first five), 58 % in the first five with memory; in school 22 % of its guesses right on things whose word it had heard (the twin, the lab's own way, on the same days: about 10 %). 19 of 60 nights were rolled back. Not yet: several seeds, the later ages, a test of forgetting.
- [ ] N2 real senses: an image encoder to object slots; its own ears on raw sound (self-supervised, no transcripts).
- [ ] N3 memory keyed by its own latents, re-indexed at night; prioritised replay.
- [ ] N4 the mouth as sound units; full-duplex (listening while speaking).
- [~] N5 started (2026-12-11, livingnet/net5.py, tests/test_net5.py + tests/test_n5_senses.py, school/run_net5.py, school/homeworld.py). ONE core (a recurrent state) takes every sense each tick: look, voices, body movement, clock, an optional given place (for comparison only: a human has no GPS) and an empty slot for its own ears. At night it replays windows of its diary with some senses hidden and must fill them in from the rest, so every sense learns from every other. Day memory = N3 + N3b kinds with habituation alpha 0.25.
  - VOICES: every sound stream comes with who, LOUDNESS (falls with distance) and DIRECTION (left/right, front/back, as two ears give). FOCUS over the voices is learned: the voice whose words fit what it sees. The focused words go fully into the state and the memory; the rest only faintly. What it focused on comes back by itself (gist); what it half heard comes back only when cued (recall).
  - Made-up home tests (all pass): names from the weights alone 100 % (chance 20 %), "where is it" from the weights 100 % with a given place, routines, a thing that changes rooms at noon placed by the hour, surprise higher where a thing does not belong, a bad night rolled back, the self file reloads with identical answers, an empty sense changes nothing. Senses: by the TV with the room's talk LOUDER than the TV, focus on the TV went from 0.51 (day 1) to 0.98 (last days); it expects the TV picture when the TV sound is ahead (0.77) and not behind (-0.35); its state knows the room in the dark 74 % (chance 50 %, the look alone 50 %), with no position given, but just as well without its body sense, so it places itself by SOUND, not yet by its own steps (path integration is still open); "tomorrow zoo" said beside the TV while it watched: focused 0 %, not in its gist, back at once when cued by "tomorrow".
  - Twin data, seed 1 (school/run_net5.py; the first N5 version: one core, a GIVEN place, no voices yet): after 220 school days names from the weights alone 40.3 % (N1: 29 %), with memory 63.6 % in first place and 81.6 % in the first five (N3 + alpha 0.25: 62.1 %), understands 89.7 % (memory) / 88.6 % (weights). Then 60 days in the twin's home (14 real kinds with routines): "where is X" from the weights 85.7 %, from memory 96.4 % (always the most-used room: 30.4 %); routine (which things are in a room at an hour) weights 50 %, memory 70 %; surprise at a moved thing (AUC, 0.5 = none) weights 0.65, memory 0.88 (only 13 cases); names from the weights dropped from 43.5 % (home day 20) to 39.6 % (home day 60): some forgetting of the school while the home repeats 14 kinds. The self file reloads with identical answers but is 526 MB (the diary keeps every look): to fix.
  - Still open: path integration from its own steps; eyes and ears INSIDE the network on raw pixels and raw sound (owner 2026-12-11: born eyes and ears that keep learning, not borrowed ones); learning goals ("get better at this subject") that steer focus, replay and what it seeks; tools (maps, a language model, the web) as teachers whose answers become its own knowledge.
- [ ] N5 the lab's world inside the network (owner 2026-12-10: "space and time and events and things"):
  - THINGS: the memory holds single things (this mug) and, by likeness, kinds (a mug); the night moves kinds into the weights and keeps the single things that matter.
  - SPACE: where it is becomes a sense (position and heading per tick, from the phone's tracking or the Pi's two eyes and inner ear); every memory is written WITH its place, so recall can be asked "what is here?" and "where is my X?"; places that are not recognised stay their own, and join when recognised.
  - TIME: a clock sense (time of day, day of week, its own age) on every tick; routines are what it expects at a place and hour; surprise is its expectation failing (a thing not where it usually is).
  - EVENTS: the stream is cut where place, people or its surprise change; an event is a stretch of ticks with its feeling; the night replays the important ones more (and lets dull old ones fade), as the lab does.
  - FEELING: surprise, startle and warmth as signals on every tick that steer what is written, replayed and attended to.
- [ ] N6 release: a model card, `load_self`, `live()`, `sleep()`, and the school as an open benchmark.

Run the tests: `python tests/test_core.py` (PyTorch, CPU).

## N5 senses: ears, depth, body, actions, devices (2026-12-11)

One network, human senses; a device only fills them in (livingnet/devices.py). The phone recorder (living-lab, read only)
is the first device; a Gemini 2 (two eyes) with a stereo microphone (two ears) is next. AR is never an input: the AR
depth is only a night teacher, the AR pose only a check in tests (no GPS, no AR map).

| sense / part | file | how it learns | toy / data result |
|---|---|---|---|
| ears on raw sound (1 or 2 ears) | livingnet/ear.py | its own filterbank from nothing (VICReg, no labels) + the core's night losses flow into it; level/left-right are born cues | in N5, from sound alone: names the thing 96.7%, its look 85.8% (chance 16.7%); re-run on the final code 100% / 100%; ESC-50, 50 kinds, chance 2%: untrained 17% -> 41% after 1,600 steps, fixed spectrum 39% |
| distance by loudness | ear.py cues | born (inner ear) | 6 dB per doubling of distance; left/right by level and timing (tests) |
| two eyes -> depth | livingnet/stereo.py | born comparison of the two eyes at each shift + a learned clean-up, from rebuilding one eye's image from the other (no labels) | unseen toy scenes: born 0.74 corr -> 0.83 after 300 steps, error 4.2 -> 1.8 px |
| one eye -> depth | net5 out_depth | the device's depth is a night teacher only | toy rooms: depth from the look alone corr 0.997, 5% error |
| body | net5 body (10) | its own movement (legs/wheels/steps) + inner ear (IMU) | lab recorder: 224 moments on 2026-12-10, 50 with IMU |
| actions | net5 act(), livingnet/bodies.py | first: what its body did next (the person carrying it) and where it looked next | toy: right move + gaze in 3/3 rooms; wheels, omni wheels, legs, pan-tilt head adapters tested |
| looking like a person | livingnet/looks.py | ~3 looks/s at most, on change, foveated; acuity grows on a plateau | tests/test_looks.py |

Lessons for the structure (what the tests told us):
- Learning from nothing gets stuck when the first guess is uninformative (stereo collapsed to one depth everywhere): give the
  born wiring a person has (comparing the eyes; the ear's level cues) and let learning correct it, starting at zero.
- Learning WITH the other senses is stronger than alone: the toy ear alone stayed below a fixed spectrum (70% vs 75%),
  inside the network it learned to name sounds 96.7%.
- Datasets in living-net-eval/datasets (fetch.py): Charades-Ego (sight+sound, homes), NYU Depth v2, ESC-50, LibriSpeech,
  COCO, EPIC-KITCHENS, and the baby models (Orhan dino_say, Vong CVCL) as yardsticks only.

## The whole package and its seed (2026-12-11)

**Principle (owner):** the network is built the way a person learns. Born wiring (comparing the two eyes, the inner ear's
loudness and direction cues) plus corrections that come from experience: each sense checks the others, and what doesn't
fit is the teaching signal. In the network this is the night: a sense is hidden and must be filled in from the rest (the
word from the look and the sound, the depth from the look and the movement, the infrared from the colour), and the eye, ears
and two eyes keep learning by themselves too.

**The dark, the human way + a superpower:**
- light is in the raw pixels: a dark room is still the same room;
- the carrier walks to the switch by the door and presses it (says 'light'): the network learns where the switch is and,
  with its own act(), goes there and presses (hand: bodies.Hand);
- infrared eyes (Gemini 2) see in the dark with their own light: it learns that its colour eye goes black and its infrared
  eyes do not.

**One seed for everything at once (school/homelife.py, school/run_life.py):** a home where every sense arrives together,
consistent with each other, every moment: its own eye on raw pixels, two infrared eyes, two ears on raw sound, words, body
(move + press + inner ear), clock, the device depth as a teacher. Unlimited days; the truth (place, room, lights) only grades.
The whole package is tested in one battery every 10 days: names (lit / dark), thing from sound, depth (one eye taught / two
eyes own), room from its state (lit / dark, no GPS), and in the dark with nobody carrying it: does it put the light on.

**Growing the seed toward a real life (next):**
1. Real pieces inside the simulated life, so they still arrive together: NYU real rooms as the walls and things, ESC-50 real
   sounds for the things, LibriSpeech real voices for the people (their words: the ears' route to speech).
2. Real multi-sense recordings: Charades-Ego (people's own view of their homes, sight + sound), EPIC-KITCHENS.
3. Then the family's own life from the recorder, and later the Gemini 2 + stereo microphone.

### Real pieces in the seed + what the first whole-life runs told (2026-12-11)
- Real pieces (school/seed_assets.py; homelife real='train' / 'test'): real NYU photos of each room type on its walls and
  things, real ESC-50 recordings for what the things do (pouring, dripping, a toilet flush, an alarm, a dog, its own footsteps,
  snoring, a knock, laughing), three real LibriSpeech voices as the family member who carries it, another one, and the TV.
  The tests use held-back photos, recordings and voices it never lived with.
- Infrared is a superpower that works: at day 10, names in the dark 87.5% with infrared vs 33% with one colour eye (few cases).
- Two-eye depth needs sharp eyes: at 64 px wide, 5 cm apart, a thing 1 m away moves ~2 px between the eyes; the born
  comparison stepped in 2 px. Infrared eyes now 192 px wide with 1 px steps (born 0.41 -> 0.50), and the born part is fixed
  (learning had unlearned it: -0.05 after learning).
- A hidden sense needs a fill-in task: hiding the body at night without one cost the place test (0.79 -> 0.74); with
  'how did I move, from what I saw change' it is 0.81 / 0.75 in the dark. Its weight matters (at full weight it pulled focus
  away: the half-heard talk was focused on 44%; at 0.2: 0%).
- Not learned yet: putting the light on by itself (= random at day 10-20), thing from sound in the mixed home (~chance at day
  10-20; 100% in the clean toy), and finding its way in the dark from its own movement (equal without the body sense).

## One self, never restarted — the curriculum (school/curriculum.sh)
Every stage starts from the `self.pt` the stage before saved (weights, memory, diary, age, eye sharpness). Nothing starts from 0.
1. **Seed senses** — `seed_senses.py`: its own eye (COCO, NYU, EPIC, Charades-Ego looks) and own ears (ESC-50, Charades sound,
   LibriSpeech voices, Speech Commands words) learn by themselves, no labels; the eye grows sharper on its own (Acuity).
2. **Home life** — `run_life.py --real --init_eye seed/eye.pt --init_ear seed/ear.pt --practice 1 --acuity`: all senses at once,
   real photos/sounds/spoken words, dark evenings + practice at the switch; reward = the room got brighter after its own press.
3. **Other people's real days** — `real_days.py --init_self`: Charades-Ego/EPIC moments (look + sound); test: sight<->sound pairing on
   54 held-out videos, plus the home battery (did it keep what it knew?).
4. Back home a few days (`run_life.py --init_self`), so it does not forget.
5. **The family's days** — `lab_days.py --init_self`: the living-lab recorder (read only), AR depth only as night teacher.
   The recorded light moments are the test (does 'light' belong to the lit look, does it want to press in the dark look),
   before and after living them. More recorded light moments = more test AND more learning; days in `--hold` stay test-only.
Battery now also has **hearWord** (a real spoken word from a speaker it never heard -> which word).
Fixes: the eye takes images of any size mixed in one night (home 48x64, phone, Charades 64x64); a self file keeps stereo step + acuity.

### Whole-package results, 40 days (2026-12-11 check)
| day 40                 | gemini v1 (IR + 2 eyes, painted) | phone (1 eye, painted) | gemini-real (day 10, real pieces, stereo fix) |
|------------------------|------|------|------|
| names lit / dark       | .608 / .625 (n=8) | .622 / .333 (n=3) | .456 / .000 (n=3) |
| thing from sound       | .229 | .250 | .000 (real ESC test clips) |
| depth one eye / two    | .521 / −.153 | .704 / – | .218 / **.507** |
| room lit / dark (chance .36) | .793 / .425 | .713 / .375 | .653 / .350 |
| light on: net / random | .125 / .062 (day 30: .25) | .062 / .062 | .000 / .062 |
What the numbers say about the structure:
- **Infrared works as the superpower:** gemini names things in the dark (.63–.88); the phone eye cannot (.33, n=3).
- **The place sense lives in the core:** the room is known from the state alone, with no GPS, well above chance in the light. In the dark it is only a little above chance: path integration is not learned yet.
- **The stereo fix holds:** v1 (learnable beta) lost two-eye depth (−.15); with the fixed born comparison and IR 192 px it is .51 by day 10.
- **Light switch:** the painted gemini self found the switch 2–4/16 times vs 1/16 random. It is the first sign of the act, but not stable. Practice evenings and the brighter-reward were added after these runs started, so they are not in these numbers.
- **Sound → thing is at chance with real clips:** the ears need the seed (seed_senses.py) before life. That is the next curriculum run.
Regression: all old tests pass with BODY 11 / act 6 / eyes / IR / stereo (regress-life.log, regress-net5-final.log).

### Keeping track of its own steps (path integration) — added 2026-12-11
Before: in the life runs the core's state started from zero at every moment of the day (window 3, carry off), so it could
not add up its own steps at all; "room in the dark" was only what one moment's senses gave.
Now (`run_life.py --window 10 --burn 2 --blind 0.3`):
- the state runs on through the whole day (carry), detached, so the day only lives and the night learns;
- **eyes-closed stretches** at night: in 30 % of the replayed windows a run of 3-8 moments has ALL seeing hidden (eye, infrared, depth),
  by day and by dark alike; the core must fill in what it would see from its body (steps, turns, balance), ears and memory —
  path integration is learned the way a child walks on with eyes closed and still knows where it is;
- new tests: **roomEyesClosed** (walks on with eyes shut for 12 moments; room from its state) and **roomEyesClosedMoved**
  (only the moments where it walked into another room since closing its eyes).
- the eye never grows sharper than its camera's pixels (Acuity top=64 for home/Charades/phone pictures).

### 3D viewer (living-net-eval/viewer) — seeing it work, not only the %
`school/show_episodes.py --self X/self.pt --name NAME` loads a saved self and RECORDS what it does in the home:
- 6 dark evenings where the network drives the body itself (its act(): forward, turn, press) and tries to put the light on;
- one carried day with eyes-closed stretches (12 of every 40 moments).
Per moment: position (grading only), its own eye and infrared pictures, the words it fills in, its room belief (probe on its
state), its two-eye depth (8 rays), act outputs, press/pressed, lights. `viewer/index.html` (three.js, no CDN) plays it in 3D:
the robot is its body, the orange trail is where IT drove, the floor glow is where it THINKS it is, the bubble is what it names;
the "Tests over its life" tab draws every battery number per day for every run (dashed = chance / random moves).
curriculum.sh records a snapshot after every stage (0-baby-day2, 1-home-life, 2-real-days, 3-back-home, 4-family-days).
Serve locally: `python3 -m http.server 8080 -d ../living-net-eval/viewer`. No lab pictures are put in the viewer data.

## Talking: whose movement, when to speak, words that make things happen (2026-12-11)

Asked by the owner: *"when the robot gets carried it gets movements not from itself, while it knows it can't move it can talk to
express itself"* and *"is everything in the network connected, especially the idea that words can make things happen"*.
Switch: `run_life.py --talk` (the curriculum's stage 1 uses it; stages 2-4 keep it because it is saved in the self).

| link | where | what it does |
|---|---|---|
| hears itself | `school/talk.py` | its voice of the moment before is mixed into its own ears (close, both sides) |
| efference copy | `net5.py` `own` input (`OWN=5`) | the core gets what it told its body and voice to do the moment before: forward, sideways, turn, press, said |
| whose movement | `out_agency` | at night it compares its command with what its body felt (no label): same = mine, different = done to me |
| when to speak | `out_say` (born mostly quiet) | learns to speak where people near it speak, and much more (×reward) where its own sound was answered |
| copy words, not noise | `mouth.py` + `_talk_loss` | the mouth copies the CLEAN word a person near it said; repeats its own sound where that was understood; else stays quiet |
| someone who listens | `school/listener.py` | the person understands a sound as a word only if it is close to how 150 real speakers say it (k-nearest sound pictures); blends of words (mumble) and noise are no word |
| words make things happen | `homelife.py` (`talk=True`) | 'stop' while carried → put down (its own commands move it); 'go' while put down → picked up; 'on' in a dark room → the person says 'yes' and puts the light on (without it they wait, and only sometimes do it themselves) |

Not being understood is not an error state (owner: *"it needs to know it can express itself… the carrier may not be listening
and put its own will, and the network itself needs to adjust"*): the person does not always listen (80%), may say 'no' to
'stop'/'go' and keep their own way (25%), and when its sound is ALMOST a word says that word back ("did you say go?"). At night:
'yes' = it asked and it happened (×5); 'no' or a word said back = it was understood, talking works (wish to speak up, and the
mouth copies the word the person said back); nothing = only a little less wish to speak there (weight 0.1), so it keeps trying.
The main run went on from its day-10 self with these rules (days 1-10 were without them).

When it is held, its commands still go out but its wheels are in the air: the body does what the person does. That mismatch is
how it can learn that it is being carried, and its voice is the one thing that still works.

Tests (in the battery, real test homes and speakers): `agencyCarried`, `agencySelf`, `agencyRight` (whose movement);
`sayCarried` vs `sayFree`; `understood` (of what it said, how much was heard as a word) and `wordsUnderstood`; `askLightNet`
(held in a dark room, the person waits 6 moments and acts only on a word) vs `askLightRandom` (its own sounds at random times,
same rate) → `askLightSkill`.
The listener is strict: real held-out speakers are understood 35% (3% wrong), the unformed mouth's blur 0/30.
Toy check `tests/test_talk.py`: agency own 0.64 vs held 0.33; wants to speak where it is answered 0.63 vs 0.02.
Viewer: 🗣 bubble when it speaks with the word the person understood, "this movement is mine %", its voice out loud as sound.

## Voice 2: a finer mouth with its own learned decoder (2026-12-11)

`livingnet/mouth.py` `Mouth2` (`run_life.py --voice2 --voice_seed seed/voice.pt`):
- the full sound picture: all 129 pitch bins x 33 time steps (8 kHz, 0.5 s), nothing blurred (voice 1: 48 x 32 interpolated)
- its own decoder (`Vocoder`): from the loudness picture it predicts how the waves line up (phase), then 100 polish rounds;
  seeded on real sounds (`school/seed_voice.py`: Speech Commands training speakers + the home's sounds, multi-resolution
  spectral loss), and trained further every night on what it heard
- it hears itself through the decoder at night: the decoded sound's picture must match the target too, so the mouth learns
  sounds it can really make
A self that had voice 1 keeps everything else and gets the new mouth (`load_self(mouth=2)`).

Held-out speakers' real words, turned into a picture and back into sound (spectral distance to the real word, lower = closer):

| way back to sound | distance | person understands |
|---|---|---|
| real word (no decoding) | 0 | 34% |
| voice 1 picture + 40 rounds | 1.43 | 34% |
| voice 1 picture + 100 rounds (the "cheap step") | 1.43 | 34% |
| full picture + 100 rounds | 0.75 | 33% |
| full picture + learned decoder (after 15 min seed) + 8 rounds | 0.85 | 32% |
| full picture + learned decoder + 100 rounds (used) | 0.71 | – |

Honest notes: the cheap step (more rounds) changes nothing measurable; the finer picture halves the distance. The person's ears
(listener.py) work on a coarse picture, so they understand real words equally well after any of these: a cleaner decoder makes it
sound more like a voice, but did not by itself make words easier to understand.
The runs went on from their day-10 selves with voice 2 (a workspace memory restart at 16:57 lost days 11-20 of the talk run).

## The gate to a harder world (school/mastery.py)

It moves on only when it knows this world. Four rules, read from the tests a run already writes:
1. **Beat the yardstick by a clear margin.** Each skill is compared with its own yardstick: chance, the random walker that presses as often, or being carried.
2. **Hold it.** The skill must pass on 3 tests in a row; one lucky day does not count.
3. **On unseen things.** The battery uses photos, sounds and speakers kept out of its life.
4. **No forgetting.** After a stage away, every mastered skill must still pass at home (`--kept`).

There is also one warning: **stuck**. A skill that does not pass and has not improved for 10 days (and at least 3 tests) gets this mark. More days will not fix it; the lessons or the network must change.

- `run_life.py` prints the gate after every test and writes `mastery.json`. `--until_mastered` ends the stage when the gate opens.
- `curriculum.sh` tests every 4 days in stage 1 and only goes to stage 2 when the gate is open (`FORCE=1` overrides).
- The viewer's "Tests over its life" tab shows the gate per run.
- `tests/test_mastery.py` checks the rules on made-up days.

First reading (day 20, no-blind run): 0/13 skills mastered. The older 40-day runs hold 3/7, and are stuck on the room in the dark, sound → thing, and the light switch.

## Its thinking, for people (school/thoughts.py, viewer)

The network thinks in its senses: imagined steps of its core, without words. The viewer reads each moment of thinking out through the network's **own** parts:
- **what it expects** — its word head on the imagined state;
- **where** — its room sense;
- **how good** — its worth head;
- **what its inner voice sounds like** — its own mouth, heard by the same listener the person uses.

That gives the purple **thought line**, for example: *"thinks 2 extra steps first · changes its mind: go sharp left instead of press → expects 'light' in the living room, worth 0.79 vs 0.74"*.

**"Sound: its THINKING"** plays the inner voice it hears in its head, but only at moments it really thinks: it pondered extra steps, its inner voice changed what it expected from speaking, or it spoke after thinking. Purple marks under the time slider show those moments, and "💭 next" jumps to the next one. Nothing here changes training.

## The toddler stage: the same home, grown bigger

`school/world.py` holds the worlds it lives in, each with its own 3D home in the viewer. `BABY` is exactly the first home
(tested: the same walls, rooms and moments). `TODDLER` is that home grown bigger: 12×8 m, with a **nursery** and a **playroom**
behind doors in the old east wall. It has more things (toybox, teddy, ball, blocks, book, shoes, cup) and 33 more words.
`school/toddlerlife.py` (ToddlerLife) is a toddler's day. It keeps everything from the baby home (the routine, the dark,
the switch lessons, talking) and adds play between the visits:

- **hide and find**: the teddy goes into the toybox ("teddy gone"), then "where teddy?", then it comes out again ("teddy here! wow"). A thing still exists when nobody sees it (object permanence).
- **ball play** ("ball, more, again"); a **sister** who counts blocks ("one two three…") and carries the ball to another room, so they search for it together.
- **a book** whose pictures are named: cat, bird, tree, happy.
- **cup trips and shoes**: things are carried and put down in other rooms.
- **up and down**, said when the person picks it up or puts it down (it can say them too). **Left and right** are said on turns.

Words are real recordings where we have them (`words.npz` + `words-toddler.npz`, see `school/fetch_words.py`).
**Its old words keep their ids.** `LivingNet5.load_self(path, V=…)` adds the new words: old weights stay exactly as they were,
and a new word starts unknown (never said yet). The tests stay in the baby home, so we see that it does not forget home.

    OUT=../living-net-eval/curriculum TODDLER_DAYS=20 sh school/toddler.sh    # only after the baby gate is open (FORCE=1 anyway)
    python3 school/show_episodes.py --world toddler --self <self.pt> --name 5-toddler   # 3D: things move and hide, the sister walks
    PYTHONPATH=../living-net-eval/pylib python3 tests/test_world.py
