# Life 12: a naked birth that learns to speak from its parents (pre-registration, 16 Dec 2026)

Decisions: lab/LIFE12-PLAN.md (naked birth; all knowledge through the parents' speech and its body; a language model as the parent
outside the self is acceptable; goal: speak, ask, answer). This is stage 1: the few hundred words, here, to see how slowly it goes.

## What is new in living-net12 (copy of living-net11 of 16 Dec)
- W2 the language organ (livingnet/language12.py): a small causal transformer (4 layers, width 128, 876 k parameters) inside the self, on
  its own ears: the stream of words it heard (its own ear's candidate word per moment, `tok`) and said (the family's hearing of its
  sound), with its core state at the last position. Two heads: the next word a person will say, and what to say now (a word or silence).
  Trained at night from its own diary only (held-out whole days); praised words are its say targets, warnings teach silence, a person's
  word just heard is imitated at half weight. Scores against the frequency, last-word and life-9 readout baselines.
- W3 the word mouth (livingnet/mouth.py Mouth2 + a word embedding): the mouth makes a CHOSEN word's sound from its state; at night it
  learns every word with recordings (100-150 speakers each, `say_bank`). talk.py: the organ speaks when pSay >= 0.6 and its word has
  pWord >= 0.08, then waits 4 moments (why 'organ').
- W4 the speaking parent (school/parent12.py): names what it looks at, holds or what is near, explains, asks 'where is the X?' and answers
  it, answers the baby's sounds (praise when the word fits what it holds or sees, else words), reads tiny stories; template mode here
  (sentences from the scene) or llm mode (a language model outside the self writes the utterances from the same scene; the
  owner's Featherless token at /app/local/secrets/featherless.token -> DeepSeek-V4.1-Flash with thinking off, or an Anthropic key at
  /app/local/secrets/anthropic.key if one is ever placed; never in the workspace; 16 Dec: the owner keeps only the Featherless key). --parent off|template|llm.
- S2 the open vocabulary (school/vocab12.py; replaces the fixed 287-word list of S1, 16 Dec, the owner's point: a parent who speaks
  freely must not meet an ear that knows a fixed list): no word is fixed in advance. Every word a parent says is a label for the
  moment it is said in (piper gives each word's start and end) and gets an id the first time it is heard, up to 4096 slots the self
  is born with (--open_vocab). The one-second clip of each word, as said, goes into a bank (<out>/clips.npz, a few sayings a word);
  the family's ear grows from those clips every night (base words from recordings, which adults know), the mouth's night lesson
  copies them (say_bank), the self's own ear learns them from its diary (word_bank). The word list is saved in self.pt.
- W5 battery part 'organ' (school/tests12.py): organHeldContrast, organSaidHit, organWhereContrast, organRate.

## Predictions (written before birth)
- P1 organHeldContrast > 0.1 on a test day by day 16 (the organ proposes the held thing's word more when it holds it).
- P2 organSaidHit > 0 by day 32 (it speaks the organ's word and the family hears that word).
- P3 organWhereContrast > 0 by day 32 (asked 'where is the X?' it proposes X more than when another thing is asked).
- P4 the parent speaks 100-400 utterances a day (parent12 'said' in the day log); the self hears 1000+ word tokens a day.
- P5 the next-word organ beats the frequency baseline on held-out days every night from day 5 (organ_hist).
- P6 stage 1 is slow: nameHeldContrast and organHeldContrast stay below 0.3 by day 32; the words it says stay within the things it holds.

## How it runs
Born only on the owner's word, as a cohort of three seeds like life 11 (one life at a time). Timing of one day: lab/BUILDLOG.md.
