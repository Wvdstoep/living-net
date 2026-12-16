# living-net: one network that lives

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25306997.svg)](https://doi.org/10.5281/zenodo.25306997)

Repository: https://github.com/Wvdstoep/living-net. Viewer (every day of every life, replayable): https://living-viewer.mavicpro-fan.my-app.engineer.

Ten lives of a sound-only agent raised by a simulated family, with every lived moment replayable, a nightly ledger as the instrument, a fixed test battery every four days, and an append-only lab notebook. Code, notes, run data and the report are here; the frames of every day are on the viewer.

- **Report (start here):** [`lab/science/REPORT.md`](lab/science/REPORT.md)
- **Every test day of every life in numbers:** [`lab/science/TABLES.md`](lab/science/TABLES.md), raw in [`lab/science/data/<life>/log.json`](lab/science/data/)
- **The viewer (3D replay of every day):** https://living-viewer.mavicpro-fan.my-app.engineer
- **The lab notebook:** [`lab/BUILDLOG.md`](lab/BUILDLOG.md) (append-only, UTC), the plan and status of each life in `lab/LIFE*.md`, the outside audits in `lab/AUDIT*.md`
- **The code of the living life:** [`living-net10/`](living-net10/)

## What it is, in one paragraph

One recurrent network ("the self") lives days in a four-room home with about twenty things and a family. Its inputs are its own ears (raw 16 kHz sound: the family's sentences said by TTS voices, the things, its own voice), its own eyes (64 px rendered pictures with stereo depth), its felt body and its own commands. No word identity, no position and no room label ever enter the network; those are used only to grade, and at night as teacher signals. Each day it is picked up, carried, fed, talked to, praised, explained to, left alone; it walks, presses switches, lifts and carries things, calls, babbles. Each night it replays the day and trains; a night is kept only if the held-out loss did not rise. Every four days a battery of staged tests runs on a copy; every night a ledger counts from the day's frames what it did with every thing; some mornings the house stages a probe. Ten lives were run from 11 to 16 December 2026, each changing the world or the self over the previous one and asking one question; life 10 is living.

## What is here

| path | what |
|---|---|
| `living-net10/livingnet/` | the network: `net5.py` (the self: core, senses in, heads out, memory, night), `eye.py`, `ear.py`, `stereo.py`, `mouth*.py` / `voice_shape.py` (its voice), `think.py` (the planner and what counts as 'good'), `body_state.py`, `language9.py` (the next-word readout, measurement only), `diskdiary.py` (the day's senses on disk), `progress9.py` (learning progress as a feeling) |
| `living-net10/school/` | the world and the days: `homelife.py` (the home, the day, the carrier, the ladder, needs, the lesson), `things9.py` / `homeworld9.py` (things and physics), `speech9.py` / `sentences9.py` / `family.py` / `routines9.py` (the talking family), `needs9.py` (drives), `soundworld.py` (sound by distance and direction), `run_life.py` (a life: days, nights, batteries), `test_child.py` (the battery in a child process), `tests7.py` / `tests7b.py` / `tests8.py` / `tests9.py` (the battery items and their controls), `ledger10.py` (the nightly ledger), `probes10.py` (probe mornings), `labcontrol.py` (the owner's panel), `liveview.py` / `live_logs.py` (the frames for the viewer) |
| `living-net10/tests/` | unit tests per step (`python3 tests/test_<name>.py`); `lab/patches/*_regress*.sh` runs the set |
| `lab/` | the notebook (`BUILDLOG.md`), the plans and audits (`LIFE*.md`, `AUDIT*.md`), the patches by round (`patches/`), the birth bundle of life 10 (`birth10/`), the controller and watchdog (`controller.py`, `watchdog.py`), the word-building scripts (`build_words9.py`, `build_family_words.py`) |
| `lab/science/` | this package: `REPORT.md`, `TABLES.md`, `data/` (every life's log.json), `collect.py` (builds the tables), `born_self.py` + `controls.sh` (the newborn control and the battery-noise rerun), `seeds.sh` + `SEEDS-PLAN.md` + `seeds_summary.py` (the same code born again with another seed: the plan, the queue script, the summary), `fetch_logs.sh`, `repo_build.py`, `OUTREACH.md` |
| `viewer/` | the 3D viewer (`index.html`, `server.js`, three.js in `vendor/`); its data (frames, sound) is not in the repository |
| `caregiver/` | the caregiver app: a person is the carrier of a saved self, with a microphone |
| `seed/` | the seed eye, ear and voice decoder a fresh life is born with (`school/seed_senses.py`, `school/seed_voice.py`) |
| `datasets/fetch.py` | the public datasets the seeds and the words were built from, with licences |
| `EVAL-RESULTS.md`, `EVAL-TABLE.md` | the concept-memory round before the lives (words bound to a borrowed DINOv2 eye; seeds, baselines, ablations) |


## Life 11: the word lesson (born as three seeds)

Life 11 is life 10's code (round T) plus one change, the **word lesson** (`lab/patches/u1_wordlesson_patch.py`): the parent names the
thing the self's own hand lifts, answers its sounds with the name, and praises the word said with the thing in hand. It adds a battery part
`nameHeld` (`living-net11/school/tests11.py`: the contrast P(says X | holds X) − P(says X | holds another thing), and near-a-parent minus alone).
`living-net11/` holds only the files that differ from `living-net10/` (`school/homelife.py`, `school/ledger10.py`, `school/test_child.py`,
`school/tests11.py`, `school/run_life.py`, `tests/test_wordlesson11.py`); apply the patch to a copy of `living-net10` to rebuild it. The pre-registration, with the
predictions written before birth, is `lab/LIFE11-NOTES.md`. Life 11 is lived as a cohort of three seeds, one day each in turn, by the lab
controller (`lab/controller.py`); the viewer's Seeds page shows them side by side.

## Life 12: a naked birth that learns to speak from its parents (prepared, not born)

Life 12 is life 11's code plus four patches (`lab/patches/w2_organ_patch.py`, `w3_mouth_patch.py`, `w4_parent_patch.py`, `s2_openvocab_patch.py`):
a **language organ** inside the self (`living-net12/livingnet/language12.py`: a small causal transformer on the words it hears and says, trained
at night from its own diary only; heads for the next word a person will say and for what to say now), a **mouth that says a chosen word**
(`livingnet/mouth.py`: a word embedding into the voice; at night it learns every word it has recordings of), a **speaking parent**
(`school/parent12.py`: names what it looks at or holds, explains, asks "where is the X?" and answers, answers the baby's sounds, reads tiny
stories; `--parent template` builds the sentences from the scene, `--parent llm` lets a language model outside the self write them from the
same scene, with its key in a file outside the repository), an **open vocabulary** (`school/vocab12.py`, flag `--open_vocab`: the word table
grows with every new word a parent says, up to 4096 slots; the self keeps a bank of one-second clips of the words it heard, the ear is retrained
on those clips at night, so any word the parent uses can be heard and said later; no fixed word list) and a battery part `organ`
(`school/tests12.py`). Nothing is pre-trained on text: a naked birth, every word enters through the parents' speech and its body. `living-net12/`
holds only the files that differ from `living-net11/`. Decisions: `lab/LIFE12-PLAN.md`; pre-registration: `lab/LIFE12-NOTES.md`.
Tests: `living-net12/tests/test_organ12.py`, `test_mouth12.py`, `test_parent12.py`, `test_vocab12.py`, `test_tests12.py`.

Weights of the selves (too large for GitHub) are published on Hugging Face as `Pietje/living-net`, and every life's days (moment by moment, without the eye pictures and without sound) as the dataset `Pietje/living-net-data` (built by `lab/build_hf_dataset.py`, card `lab/hf/README-data.md`); `lab/hf/` holds the model card and loader,
`lab/hf_upload.py` the uploader (plain HTTP, no git-lfs needed).

## How a life is run

Requirements: Python 3.11, PyTorch 2.x (CPU is enough: a day takes 15 to 30 minutes on 3 cores, a night 5 to 7 minutes, a battery 20 to 100 minutes), numpy. `pip install -r living-net10/requirements.txt`.

Assets: `seed/eye.pt`, `seed/ear.pt`, `seed/voice.pt` are in the repository. The family's words (`datasets/speech/words.npz`, `words-9.npz`, `words-family.npz`: 240 MB) are built by `lab/build_words9.py` and `lab/build_family_words.py` from LibriSpeech word cuts and Piper TTS voices (`en_US-libritts_r-medium`, downloaded by the scripts). The room photos (`datasets/panos.npz`, 5 MB; `viewer/v2/tex/`) are photos of the owner's home and are shared on request; a life runs without them with `--photos metre`.

The exact birth line of life 10 (what `lab/controller.py launch()` runs, and what `lab/science/seeds.sh` repeats with another seed):

```bash
cd living-net10 && PYTHONPATH=../living-net-eval/pylib THREADS=3 python3 -u school/run_life.py \
  --profile gemini --real --acuity --steps 96 --window 10 --burn 2 --blind 0.3 --talk --voice2 \
  --voice_seed ../living-net-eval/seed/voice.pt --think --think_seed 40 --save_every 1 --family --ladder \
  --world baby9 --until_age 80 --test_every 4 --lessons 6 --press_cost 0.0 --echo 4 --practice 1 \
  --out /path/to/runs/life10 --lr 0.0006 --t7_trials 6 --lesson_steps --sound_only --blind_days 3 \
  --photos pano --alone 40 --alone_grow 10 --alone_day 7 \
  --init_eye ../living-net-eval/seed/eye.pt --init_ear ../living-net-eval/seed/ear.pt --big --seed 1
```

What the flags mean: `--sound_only` no word ids at the input; `--big` core 512 with the wide ear; `--steps 96` night steps; `--lr 0.0006` the night's learning rate; `--test_every 4` a battery every four days; `--t7_trials 6` trials per battery item; `--family --ladder --talk --voice2 --think` the talking family, the light ladder lessons, its own voice and the planner; `--alone 40 --alone_grow 10 --alone_day 7` alone stretches that grow and one alone day a week; `--blind_days 3` the first days with eyes shut; `--press_cost 0.0` no switch-side cost for a wasted press (life 10 ran with 0.5 until day 20, see BUILDLOG 16 Dec). Continue a life from its saved self with `--init_self /path/to/runs/life10/self.pt` (the same house goes on). The run writes `log.json` (days, nights, tests, the ledger), `test-NNN.json` per battery, `self.pt`, `run.log`, and the frames for the viewer.

A battery on any saved self, outside a life:

```bash
cd living-net10 && PYTHONPATH=../living-net-eval/pylib THREADS=2 python3 school/test_child.py --out DIR --day N --self DIR/self.pt \
  --world baby9 --profile gemini --t7_trials 6 --ir_width 192 --steps 96 --lr 0.0006 --seed 1 --lean 1 --family 1 --real 1 --voice2 1 --think 1 --sound_only 1
```

The newborn control (a self built exactly as at birth, no day lived): `python3 lab/science/born_self.py --out DIR/self.pt --seed 1`, then the battery above (`lab/science/controls.sh` does both).

## How the numbers are made

- `log.json['days'][k]`: the day (moments, said, understood, the night: kept, loss before/after, the parts; the ledger of the day from life 10; the feel and alone counters).
- `log.json['tests'][k]`: the battery of day k (the rows named in `TABLES.md`; every item's own controls under the same name with the suffix `Rand`, `Fresh`, `Still`, `Near`, `Random`, or as `aaChance`).
- `lab/science/collect.py` reads those files and writes `TABLES.md` and `data/lives.json`. Nothing is computed by hand.
- The frames: one `day-NNN.json` per day on the viewer (`viewer/data/live/curriculum_<life>/`), a list of moments with the position, the room, the lights, what it sees and hears, its decision (`dec`), the executed hand (`exe`), the things' positions, the events. `school/ledger10.py ledger_day(doc)` turns one such file into the day's ledger; `tests/test_ledger10.py` shows the fields.

## What is not here, and why

- The frames and the sound of the days (2 to 6 MB a day, 40 lives-days to 100 per life): on the viewer, and on request as tar files.
- The run folders (diaries, nightly selves, 0.3 to 4 GB per life): archived with sha256 on the project's storage box; on request.
- Raw voice recordings from the owner's home: private, never published.
- `pylib/` (numpy, torch): install them.

## The lineage, in one table

See `REPORT.md` section 5 and `lab/AUDIT-LIVES-1-7C.md` section 1 (lives 1 to 7C), `lab/LIFE8.md`, `lab/LIFE8B.md`, `lab/LIFE9.md`, `lab/LIFE10-NOTES.md`.

## Known limitations (read before quoting a number)

One birth per life (n = 1); lives differ in more than one thing; batteries of 6 trials per item move by 0.06 to 0.17 per trial; the eye's naming rows have not improved in ten lives; no self has yet chosen a word for a meaning. The seed protocol (`lab/science/seeds.sh`) and the controls (`lab/science/controls.sh`) exist to address the first and third; the rest are open. `REPORT.md` section 7.

## Licence and citation

Author: Wesley van der Stoep, ORCID [0009-0006-4074-5295](https://orcid.org/0009-0006-4074-5295). Code: MIT. Notes, report, tables and run data: CC BY 4.0, which means any reuse must credit the author. Seed assets: built from public datasets under their own licences (`datasets/fetch.py`). See `LICENSE` and `CITATION.cff`.

Please cite:

> Wesley van der Stoep (2026). *One network that lives: ten lives of a sound-only agent raised by a simulated family*. Technical report, draft 1. Zenodo. https://doi.org/10.5281/zenodo.25306997

```bibtex
@techreport{vanderstoep2026livingnet,
  author      = {van der Stoep, Wesley},
  note        = {ORCID 0009-0006-4074-5295},
  title       = {One network that lives: ten lives of a sound-only agent raised by a simulated family},
  institution = {living-net},
  type        = {Technical report, draft 1},
  year        = {2026},
  month       = dec,
  doi         = {10.5281/zenodo.25306997},
  url         = {https://doi.org/10.5281/zenodo.25306997}
}
```

## Rules the project keeps

The self's input stays sound only (plus its own eyes and body); labels only grade and teach at night. One life at a time. A life is started and stopped only by the owner's decision; code changes to a living life go through a copy, a test, a regression, a stop and a continue, all logged. Finished lives are never continued; their last self is the baseline. Everything a run writes often goes to local disk, the small results to the workspace, the archives to the box with a checksum.

From life 11 on, `--test_every 0` (the panel's battery field at 0) runs a life with no battery at all: about 10 minutes a day, only the nightly ledger is measured.
