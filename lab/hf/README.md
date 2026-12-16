---
license: mit
library_name: pytorch
tags:
  - developmental-robotics
  - embodied-learning
  - language-acquisition
  - recurrent
  - lifelong-learning
pipeline_tag: reinforcement-learning
---

# living-net: a self that grows up in a home

living-net is a small recurrent network (a GRU core with its own eyes, ears, mouth, hand and body senses) that lives one life, day by
day, in a simulated home with a talking family. It is never trained on a dataset: by day it lives, by night it sleeps and learns from
its own diary. What it knows of rooms, things, light, words and its own body it learned by living. Code, lab notes, the viewer and
the report are on GitHub: https://github.com/Wvdstoep/living-net

This repository holds the **weights of selves** (a self = one network at one age) and the seed parts every life starts from.

## Files

| file | what |
|---|---|
| `selves/life10-day20.pt` | life 10 at day 20 (the self the science package's controls are run on); H 512, sound-only words |
| `selves/life9b-last.pt` | life 9B's last self (the baseline the report compares to) |
| `seed/eye.pt` | the eye every life starts with (a small convolutional eye trained on the home's own pictures) |
| `seed/ear.pt` | the ear (sound pictures to a small vector) |
| `seed/voice.pt` | the voice decoder (sound picture to waveform) a new mouth starts from |
| `load_self.py` | how to load a self with the code from GitHub and run one moment |

A `.pt` file is a plain `torch.save` dictionary: `weights` (state dict), `V` (words), `H`, `d_eye`, `age_days`, `nights`, `diary`
(its last days), the optimizer state, and the language parts (`lang`, `organ`) saved apart. Load it with `LivingNet5.load_self(path)`
from `living-net10/livingnet/net5.py` (life 10 and 11 selves) in the GitHub repository.

## How a self was made

Each day the self is put in the home: it sees (64 px eyes, an infrared eye in the dark), hears (two ears, 16 kHz), feels its body
(posture, hand, hunger, rest), decides what to do (move, press, reach, grasp, say) and is carried, fed and talked to by a family
whose sentences are voiced by many speakers. At night it learns from the day: what it saw next, what it heard next, what its body
felt, which word followed, what its own sound was taken for. Every 4 days a battery of tests (naming, rooms, depth, the light
switch, asking for help, the word in its hand) is run on a copy. The report (`lab/science/REPORT.md` on GitHub) gives the
results of lives 7C to 11 with the controls (random self, untrained self, three seeds).

## What is not here

No photos of the owner's home (the eye pictures in the day frames are rendered from them, so the frames are not published with
their eye arrays), and no raw voice recordings of the owner. The family's voices are synthetic (piper) and Speech Commands
(CC-BY 4.0).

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
