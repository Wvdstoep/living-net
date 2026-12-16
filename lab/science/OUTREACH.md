# Outreach kit (16 Dec 2026)

Texts the owner sends; nothing here is sent by the lab. Replace <repo> with the repository URL and <viewer> with https://living-viewer.mavicpro-fan.my-app.engineer.

## The claim in one paragraph

We raised one recurrent network through ten simulated lives in a four-room home with a family that talks, carries, feeds, praises, explains and leaves. Its only input is sound through its own ears, pictures through its own eyes and its felt body; no labels enter it. Every lived moment of every day is replayable in a browser; every night a ledger counts from the frames what it did with every thing; every four days a fixed battery with built-in controls runs. The code, the append-only notebook, the outside audits and every test day's numbers are public. We make no capability claim: n = 1 per life, and the report lists what is missing (seeds, controls, pre-registration). We are looking for people who run developmental agents and would replicate, criticise, or point us at what to measure.

## arXiv

- Category: cs.AI (cross-list cs.RO, cs.NE). Title as in REPORT.md. Abstract: REPORT.md 'Abstract' (under 1920 characters).
- Build the PDF: `pandoc lab/science/REPORT.md -o report.pdf --pdf-engine=xelatex -V geometry:margin=2.5cm` (or submit the Markdown rendered through any editor). arXiv asks for an endorsement for a first submission in cs.AI; a person from one of the groups below can give it after reading the report.
- Section 9 (related work, 17 references) is written and every reference was checked against its record on 16 Dec 2026; the controls are in section 6.6. Before submitting: add the three-seed results of life 10 (SEEDS.md, expected 17 Dec) to section 6 and the abstract, and re-render the PDF.

## A DOI without waiting for arXiv (Zenodo)

Zenodo gives a citable DOI to a GitHub release in minutes and needs no endorsement: sign in to zenodo.org with the GitHub account, switch the `living-net` repository on under GitHub in the Zenodo settings, then make a release on GitHub (tag `v0.1`, title "living-net: report draft 1 and ten lives"). Zenodo archives the release and mints a DOI; put it in `CITATION.cff` (`doi:`) and in the README. The report on arXiv can cite that DOI for the code and data, and each later release gets its own version DOI under the same concept DOI.

## Who to write to (groups, not individuals; check their current pages)

1. Developmental robotics: the IEEE ICDL conference community (International Conference on Development and Learning), the Developmental Robotics groups (Cangelosi, Manchester; Oudeyer's Flowers team, Inria Bordeaux; Nagai, Tokyo). Ask: would one of their students run `seeds.sh` on their cluster and compare.
2. The baby-model line: Lake's lab (NYU; CVCL) and Orhan: they built the yardstick for word learning from a child's input; ask whether the hearWord rows and the readout baselines are the comparison they would want.
3. Artificial life: the ALIFE conference community and the open-endedness groups (Stanley, Clune, Lehman): a lineage of lives with a notebook is their kind of object.
4. Cognitive architectures and the developmental psychology side: the Piaget-inspired modelling groups and anyone who runs infant studies with the A-not-B, object permanence and help-seeking paradigms: the probe mornings (the moved thing, the hidden box, the interruption) map onto their tasks.

## A mail (short)

Subject: a sound-only agent raised through ten simulated lives, fully replayable; looking for replication and criticism

Dear <name>,

I run a small independent project: one recurrent network that lives days in a simulated home with a family and sleeps at night, with sound through its own ears as its only input from the world. Ten lives so far; the eleventh is living. Every moment of every day can be replayed here: <viewer>. The code, the notebook and every test day's numbers are at <repo>, and a short technical report with what the data show and what is missing (one birth per life; the seed protocol is written but needs compute) is at <repo>/lab/science/REPORT.md.

I am not claiming a result. I would value a reading from your group: whether the instruments (a nightly ledger from the frames, probe mornings in the home, a battery with controls) measure what you would want measured, and whether anyone would run the seed protocol on their machines. I can share the run archives.

With thanks, <name>

## A post (X / Mastodon / Bluesky)

One network, ten lives, a simulated family, sound as its only input. Every moment of every day replayable in the browser; the lab notebook and every test number public. No claim yet (n = 1 per life): the seed protocol and controls are in the repo for anyone with CPUs. Looking for critics and replicators. <viewer> <repo>

## A 60-second replay video (script)

1. (0-10 s) The viewer, day 18 of life 10, moment 15: the self lifts the keys. Caption: "its own hand, learned from what it did".
2. (10-25 s) It walks three rooms with the keys; the white bubble 'keys 29 %'. Caption: "the word it expects to hear next, from its family's habit of saying 'keys' when it holds them".
3. (25-40 s) Day 13, the light game: 44 toggles in 51 moments. Caption: "discovery, counted by the nightly ledger; from day 21 the parents explain, then say no".
4. (40-55 s) The Tests tab: aaRight across lives 8, 8B, 9B, 10 with the chance line. Caption: "the battery, every four days, with its controls".
5. (55-60 s) The notebook and the repo link.

## Instagram (the daily post can stay as it is)

The daily posts show the life; add once a week one line with the viewer link and the sentence "the numbers and the notebook are public" and the repo link. Researchers do not come from Instagram; the posts are for the people who follow the life.
