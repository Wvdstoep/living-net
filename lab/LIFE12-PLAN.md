# Life 12: the language organ, a naked birth, a parent that really talks (decisions of 16 Dec 2026; the build comes after the science package)

## The user's decisions (16 Dec)

1. **Naked birth.** Nothing is pre-trained into the self. No text corpus before birth: a newborn hears the melody of its mother's voice
   through the womb wall, not words or word order, so training the organ on transcribed sentences would be playing false. The organ
   starts from random weights. (A sound-only womb period, the family's voices low-pass filtered through its own ears with no targets, is a
   declared variant for later, not for the first cohort.)
2. **The rule of knowledge.** All knowledge enters through its life: through its ears from what the parents say, read aloud and answer, and
   through its body from what it does. "Knowledge we put into it" means knowledge we put into the PARENTS' speech, never into the self.
3. **A language model as the parent is acceptable.** The parent's sentences are written by a language model outside the self that sees
   the world state and plays the caregiver (naming, explaining, questions to the baby, answers to its sounds, reading aloud), spoken through
   synthesized voices. The self hears only sound. That model never touches the self, its weights or its night.
4. **The goal.** A self that speaks, asks questions and answers questions, from what it was told and what it lived; the organ grows with
   the life toward tens to hundreds of millions of parameters once the days and the compute allow it.

## Stages

- **Stage 1 (life 12, after the science package):** the speaking caregiver with an open but small vocabulary (a few hundred words), the
  naked organ on the self's own ears (livingnet/language12.py, written 16 Dec, unapplied), the mouth that can say a chosen word, the
  ear that grows with the vocabulary, tests: says the word of the thing in hand, two words, answers "where is the X". Three seeds, day by
  day in turn, battery every 4 days. Pre-registration before birth.
- **Stage 2:** scaling: many more moments a day, hundreds of days, a vocabulary of thousands, the organ at LLM size, the nights on a GPU
  (the Colab connection of this workspace is one route) while the days run here. Questions and answers within the lived world and the
  knowledge the parents told it (reading-aloud sessions as the way knowledge is poured in).

## State of the code (16 Dec, 14:00 UTC)

/app/workspace/living-net12 is a copy of living-net11 (round T + the word lesson). Written but NOT applied and NOT tested:
livingnet/language12.py (the organ: a 4-layer causal transformer, width 128, on the self's own-ear tokens plus the core state, next-word
and say heads, night training with held-out whole days, save/restore apart from the weights), tests/test_organ12.py,
lab/patches/w2_organ_patch.py (diary column 'tok', night hook, save/load, run_life organ_on, talk.py proposal record). Steps W3 (the
mouth that says a chosen word), W4 (the speaking caregiver), W5 (tests) are not written. Nothing of this runs anywhere.
