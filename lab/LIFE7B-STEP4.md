# Life 7B step 4 (13 Dec 2026): the approach curriculum

## Why
In three lives it never walked to anything on purpose: ladder 2-5 at or below random in every battery, 'new room' near 0, toys untouched.
The audit found that only 61 of 298 stage-2 cues ('come to the dog') started with the named thing in view: it was asked to go to things it could not see.

## Built (patch_life7b_approach.py, tests/test_ladder7b.py: 5 pass)
Stage 2 now has four levels; every start is checked with visible() so the thing is really in the picture:
| level | name | distance | heading | steps |
|---|---|---|---|---|
| 0 | ahead | 0.8-1.2 m | within 10 deg | 4 |
| 1 | turn | 1.0-1.5 m | 30-60 deg off to one side | 6 |
| 2 | approach | 1.5-2.5 m | within 40 deg | 10 |
| 3 | far | 2.5-3.5 m | within 90 deg | 14 |
Win = within 0.6 m, as before. Promotion: 4 clean wins in the last 6 at the level -> next level; level 3 passed -> stage 3 (dusk switch).
12 tries without a win -> a level down; level 0 without a win -> stage 1. Falling back from stage 3 lands on level 3.
The guided hand on failure (carried to the thing and shown) is unchanged. Stage-2 tries are counted per level ('2.0' .. '2.3') in the day record,
which also carries 'level2'; the house state keeps the level and the ladder history across a restart.
The battery keeps the OLD hard stage-2 test unchanged (ladder2Net) and adds ladder2a (level 0) and ladder2b (level 1) with the same random-walker yardstick.
Viewer: two chart entries.

## Not done (later in step 4 or 7)
- 'stop at the right distance' as its own criterion (today: within 0.6 m wins, whatever it does next).
- Reaching the switch: stage 3 still starts 1-2 m from a visible switch; a 'operate' level with the same in-view check could follow once level 3 is passed.
- Hearing the name while seeing the thing (naming) is still only graded, not practised: the hold register carries the cue word through the try now.

## Baseline: 7A's day-52 self on the four levels (lab/probe_life7a_approach.py, 12 starts each, its own act(), no night yet)
| level | win (within 0.6 m) | metres closer |
|---|---|---|
| 0 ahead, 1 m | 0.17 | 0.08 |
| 1 turn | 0.33 | 0.10 |
| 2 approach | 0.17 | 0.37 |
| 3 far | 0.17 | 0.47 |
With the thing one metre straight ahead and four free steps it closes 8 cm. After the wall lesson of day 2 it drives forward at 0.04 of full speed
on average (day 3 onward), so even the easiest level fails for want of forward drive, not for want of seeing. The curriculum has to teach 'forward
when the thing is ahead' first; the bump cost (net5.bump_cost 0.5) and the praise reward (praise_w 3.0) are the two weights that decide that balance.
