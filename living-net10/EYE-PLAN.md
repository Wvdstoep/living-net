# Its own eyes — research, numbers and plan (2026-12-11)

Owner: "can we do it without DINOv2 … because we can't say if it's learning by itself"; "the eyes should be included in the
network"; "raw input"; "use the day and night: as much data per day as possible, max 16 hours at 30 frames a second".

## What the research says

- **Vong, Wang, Orhan & Lake 2024 (Science 383:504)**: one child, 6-25 months, head camera. 61 hours of video with about
  37,500 transcribed utterances paired with frames. A generic network (CVCL) learned word-picture links. Test: pick the right
  picture out of FOUR for 22 words (chance 25 %): 61.6 %. (A classifier given thousands of labelled examples: 81.6 %.)
  Their vision encoder was first trained WITHOUT labels on the same child's video. Code is public (MIT); the data (SAYCam) is
  only for approved researchers via Databrary.
  Compare: our "understands" test is the same kind of test (1 of 4): 89 % with the born eye. Our "names" test (40 %) is
  harder: the right word out of 4,000.
- **Orhan & Lake 2024 (Nature Machine Intelligence 6:271)**: eyes trained without labels on 200 hours of one child's
  head-camera video reach on average 70 % of an eye trained on all of ImageNet; they learn broad categories and where
  objects are. Same result for two other children. Their 70+ models are public (github.com/eminorhan/silicon-menagerie).
  So: learning to see from one child's life works, given HOURS OF VIDEO, not a few thousand photos.
- **Datasets** (what exists, and whether we can use it):

| Data | What | Size | Access |
|---|---|---|---|
| SAYCam (Sullivan et al. 2021) | head cameras of 3 children, 6-32 months, with sound | hundreds of hours | Databrary: institution + ethics approval |
| BabyView (Long et al.) | 31 families, high resolution head camera + motion sensor | 868 hours | Databrary: approved researchers |
| Ego4D | adults' daily life, many countries | 3,670 hours | licence agreement |
| EPIC-KITCHENS-100 | 45 home kitchens, head camera, sound, spoken narration with times ("open fridge") | 100 hours | CC BY-NC 4.0 (research); a commercial licence for small organisations from Bristol; download per person |
| COCO unlabeled 2017 | still photos | 123,000 | free |
| Your lab | real home frames | 434 frames so far | yours |

## A day and a night in numbers

- 16 hours x 3,600 s x 30 frames = **1,728,000 frames a day**.
  Raw at 64 x 64 pixels: about 21 GB a day; at 224 x 224: about 260 GB. As phone video much less, but still gigabytes.
- Most of those frames repeat the one before. A person makes about 3 eye fixations a second: about 170,000 "looks" in
  16 hours. Keeping 2 frames a second (and short clips where something moves) = about 115,000 frames a day.
- **Measured today on the workspace (half a CPU): the network's own eye learns from 38 images a second** (two views each,
  64 x 64 pixels, about 0.8 M parameters in its seeing part). An 8-hour night = **about 1.1 million image steps**: every
  frame of a 2-frames-a-second day about 10 times, or 64 % of a full 30 fps day once.
- The born eye (DINOv2 at 224 x 224) needed about 0.5 s per photo here: 2 photos a second, 15 times too slow for 30 fps.
  A bigger own eye, higher resolution or full 30 fps is a GPU job (the lab's Colab); not measured yet.

## How to tackle "2,000 photos is very little"

1. **Video, not photos.** Time and motion teach for free: the same thing over frames stays the same thing; what moves
   together is one thing; what comes next can be predicted. Photos have none of that.
2. **Sample smart.** Not all 30 frames: keep a frame when something changed or where it looks (the lab already skips
   unchanged frames), and keep short clips for motion.
3. **Use the night fully.** Many views of every kept frame (crops, mirror, light); replay old days too.
4. **Low acuity first, sharper later**, as a baby's eyes: 64 x 64 now; raise it when it has learned (cheaper, and a curriculum).
5. **Borrow life, not labels.** Let its eye learn without labels from home video that exists (EPIC-KITCHENS; BabyView if
   access is granted). It is still learning by itself: no labels, no words, only seeing.
6. **Record more of the real home** (video clips, not 1 frame per 10 s) once the eye can use it.

## The ladder (same network N5, same 220 school days, same test photos, same scoring)

| Rung | Eye | Status |
|---|---|---|
| 0 | raw colours, nothing learned (the floor) | running (N5) |
| 1 | its own eye, learned only from the twin's 2,035 school photos, all at once | running: 150 min learning, then the school |
| 1b | the same, but learned night by night from only the photos it has already seen | next (the real day/night design) |
| 2 | its own eye, learned from ~20,000 unlabelled photos (COCO unlabeled) | next |
| 3 | its own eye, learned from unlabelled home video (an EPIC-KITCHENS sample) | after rung 2 |
| 4 | an eye learned from one child's 200 hours of video (Orhan & Lake, public) | for comparison |
| 5 | the born eye, DINOv2 (the ceiling): names 40.3 % weights / 63.6 % with memory; quick yardstick 63.9 % | done |

The quick yardstick (nearest neighbour naming of 1,472 test looks): DINOv2 63.9 %, raw colours 3.8 %, always the most
common word 8.6 %. Its own eye after 3 short rounds: 4.4 % (it had barely started).

## Update 2026-12-11 (owner): the recorder already records everything; sharpness and looking are automatic; data for ALL senses

**Who does what.** living-lab is the recorder of the family's life, with its tools (Whisper and the rest). It is read only for the
network. living-net is the ONE network that has to become the model. Whisper's text can later act as a *teacher* (like a parent
naming things), but the network's own ears must learn from the raw sound.

**What the recorder already gives (read from living-lab/public/record.js).**
- Frames: on change (at most 1 per 2 s), otherwise 1 per 10 s; up to 1280 px; JPEG.
- Per frame: a depth grid, the AR pose, and IMU (~25 Hz, summarised).
- Microphone: 15 s chunks.
- Possible change for the owner to decide: more looks per second at low resolution, for example 3/s at 320 px. A person makes
  about 3 looks a second.

**Seeing the way a person does (livingnet/looks.py, LookSampler).**
- It never takes 30 frames a second.
- It takes a look only when something changed (more than 1 % of the view clearly different), or after about 1 s of stillness.
- At most 3 looks a second.
- The eyes go to what changed. Otherwise they go to what stands out, never twice in a row to the same spot.
- Each look is a sharp centre (the fovea) plus the whole view small and blurry (the periphery).
- Tested in tests/test_looks.py:
  - 10 s of 30 fps video with something moving: 20–31 looks, not 300.
  - A still scene: about one look a second.
  - Fixes go to the moving thing.

**Sharper by itself (livingnet/looks.py Acuity + Eye.sharpen).**
- The eye starts at 32 px.
- It goes one step sharper (32 → 48 → 64 → 96 → 128) when its learning has stopped improving at the current sharpness:
  less than 1 % better over the last 300 steps.
- Every weight is kept, because the eye pools any input size to the same 8 × 8 grid. The rest of the network never notices.
- Tested: the same grid at every size; it grows only on a plateau; it keeps learning after growing.

**Data to seed and test all senses (living-net-eval/datasets/fetch.py, running in the background).**

| set | senses | size here | licence | use |
|---|---|---|---|---|
| Charades-Ego originals, streamed | sight + raw sound together, in real homes, from the own eyes and from outside | 600 videos ≈ 1.5 GB (looks 64/32 px + 16 kHz sound) | non-commercial research | first sight+sound test: sound strength, focus, what makes which sound |
| NYU Depth v2 (labelled) | colour + depth (metres) + room type, real homes | 1,449 moments, 128 px | research | depth sense; "near the fridge → kitchen" |
| ESC-50 | 2,000 household/world sounds (door knock, kettle, dog, baby crying …) | ~320 MB, 16 kHz | CC BY-NC | ears: which sound is which |
| LibriSpeech dev-clean | speech, 40 speakers | 338 MB | CC BY 4.0 | ears: voices, who is speaking, word-forms |
| COCO unlabeled | many scenes | 20k images, 128 px | CC BY (Flickr) | rung 2: more variety for the eye |
| EPIC-KITCHENS, streamed | home video (kitchens) as looks | 2 videos | CC BY-NC 4.0 | rung 3 |
| Orhan dino_say (MIT), Vong CVCL (MIT) | one child's eye; eye + words | models | MIT | yardsticks only, never part of our network |

**Not reachable without an institutional application:** SAYCam, BabyView (Databrary), Ego4D (licence). Ego4D also has IMU and
sound; it is worth applying for if the family can apply through an institution.

**Order.**
1. The family's own recordings stay the main data.
2. The sets above are only for:
   - seeding: a newborn's eye and ear do not start from nothing either;
   - tests that tell how to structure the one network.
