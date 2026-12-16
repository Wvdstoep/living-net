---
license: mit
pretty_name: living-net lives
tags:
- developmental-robotics
- embodied-learning
- language-acquisition
- lifelong-learning
- simulation
size_categories:
- 100K<n<1M
---

# living-net: the lives, moment by moment

The day logs of every life of **living-net**, a small recurrent network that is born naked in a simulated home and
learns from its own days and nights only: no dataset, no pre-training, no labels. Code and the lab notes are at
https://github.com/Wvdstoep/living-net; the weights of the selves are at https://huggingface.co/Pietje/living-net;
the public viewer that plays these same files in 3D is https://living-viewer.mavicpro-fan.my-app.engineer.

## What is here

```
lives/<life>/day-NNN.json.gz    one file per lived day: the day's episode with one record per moment (0.5 s of life each)
lives/<life>/index.json         the days of that life as the viewer lists them
lives/<life>/ledger.json        (from life 10 on) the nightly ledger: what it did with every thing, counted from the frames
lives/<life>/run/log.json       (only for runs still on the machine: life 10, life 11) the run's own log: days, nights, tests
lives/<life>/run/test-NNN.json  the test battery of a test day
tests-curves.json, seeds.json   the test curves the viewer draws (life 4; the three seeds of life 11)
manifest.json                   lives, days and moments per life, build time
```

| life | days | what it is |
|---|---|---|
| 1-life, life5, life6a, life7a, life7b_cont | 40, 45, 20, 65, 7 | the early lives: the eye, the ear, the light switch, the first words |
| life7c | 24 | discovery mode: boredom, curiosity, alone stretches |
| life8, life8b | 26, 18 | the world that needs asking: help places, calls, a person who comes when near |
| life9, life9b | 4, 40 | the body: posture, hand, things that move, a family that wants things, drives that conflict |
| life10 | 20 | the ledger, probe mornings, the hand's training, place memory, intentions that survive a carry (paused at day 20) |
| life11-s1, -s2, -s3 | in progress | the same code born three times with different seeds (the seeds protocol), snapshot of 16 Dec 2026 |

## One moment (a frame)

Every record is what the network put out and what the world was at that moment. The main fields (not every life has every field):

- place and body: `x`, `y`, `h` (metres, heading), `room` (the true room, used only for grading), `lit`, `lights`, `curtains`, `closed` (eyes shut), `hand` (posture, held, reach, grasp, contact), `energy`, `rest`
- what it senses: `sees` (the thing in view), `sounding` (things making sound), `heard` (words a person says), `loud`, `near` (its own depth rays), `surprise`
- what it believes and expects: `roomBelief` (its room sense over the rooms), `words` (the words it expects to hear, with probabilities), `place`
- what it decides and does: `driver` (network / self / carried / random), `act` (forward, turn, press, posture, reach, grasp), `dec` (the decision: free, speak probability, urge, why, plan), `exe` (what was executed), `cons` (what came of the last moment), `events`, `pressed`
- its voice and its thinking: `said`, `understood` (the word the person understood), `own` (the closest word), `sayP`, `why`, `mindLoud`, `thoughtLoud`, `think` (steps, candidates it imagined, its inner line of words)
- how it feels: `feel` (need D, contact S, activation A, goal trace g, pain P, boredom B, hunger H, stress T, weakness W, satisfaction Z, tiredness Y, learning L), `feelEv` (what moved them), `agency`, `close`
- the world: `things` (where every thing is, hidden or not), `person`, `sib`, `shut` (doors), `broken`, `hour`; from life 9 on `life9` (attention and learning progress, who speaks, drives and wants, changes, the family's routine)

The day file also carries the night (`night`: losses, what it learned), the lessons and games of the day, and on test days the battery.

## What is NOT here, on purpose

- The pictures its eyes got (`eye`, `ir`): they are rendered from photographs of the owner's home and stay private. The viewer shows them live; they are not distributed.
- Any sound: no recordings of the family's voices, no inner sound, no house sound.
- The smoke tests and the owner's own recorded days.

## How to read it

```python
import gzip, json
d = json.load(gzip.open('lives/life9b/day-040.json.gz', 'rt'))
ep = d['episodes'][0]
for f in ep['frames'][:5]:
    print(f['hour'], f['room'], f['roomBelief'], f['words'][0], f['said'], f['feel'][:5])
```

Loading everything with the `datasets` library is not the point of these files: each day is one nested JSON document; read them as such.

## Citation

Author: Wesley van der Stoep, ORCID [0009-0006-4074-5295](https://orcid.org/0009-0006-4074-5295). Please cite:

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
