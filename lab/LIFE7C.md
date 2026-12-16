# Life 7C (2026-12-13): the self of 7B-cont goes on in a world where asking and acting both cost something, with time alone

Code copy: /app/workspace/living-net7c (from living-net7b, all 7B steps + sound-only switch + the house track). Patches in lab/patch_life7c_*.py,
backups under /app/local/checks/life7c/pre_*/. Tests: tests/test_discovery7c.py, test_alone7c.py, test_askact7c.py, test_help7c.py, test_transfer7c.py.

## What is new in the world
- **The person near or far.** `home.person` is where the person is while it is not carried (where they put it down, or the room they went to, or
  None = out). `person_near()`: same room or the next room within 5 m. Its sound reaches nobody when nobody is near (hear_robot: 'nobody near to hear it').
- **A call is answered only when a person is near**: 'yes' at once, then after 2-6 moments they come and put the light on (keep_p, as before).
  Lost calls are counted (lost_calls; alone_stats.lost). The unmet-need feeling already rises after a call nobody answered.
- **Alone stretches** (`--alone N --alone_grow G --alone_day K`): once a day the person leaves it for N moments (N + G per day, up to 150): to
  another room (70%) or out; in the evening the light often goes off as they leave. From the 2nd week every K-th day is an alone day: after the
  second visit until the evening (3x the stretch). Per day: log['days'][i]['alone'] = moments, moved, presses, pushes, bumps, calls, lost, answered, lit.
- **Help places**: a door can be shut for the day (30% from the 4th day): it blocks its own driving; a loud sound within 1.5 m with a person near
  gets it opened ('door', 'yes'). The ball rolls under the sofa when it comes within 0.7 m; a loud sound at the sofa with a person near brings it
  back ('ball', 'yes'); the carrier fetches it now and then. log['days'][i]['help'].
- **The situation in every consequence record**: dark, dSw (distance to a working switch), dead, near, free, alone, door (distance to a shut door), stuck.

## Discovery mode (why it moves when nobody is there)
- **Boredom** B, a 6th felt number (body_state FEEL = 6): rises 0.03 a moment while nothing happens and it does nothing; falls 0.2 with a change it
  caused (a toy it pushed 1.0, a thing it had not seen for 12 moments coming into view by its own driving 0.7, driving into another room 0.7) and a
  little with surprise. Detached like the others. A 7B self loads with the body embedding padded (the new column starts at 0).
- **Effectance and curiosity in the night**: its own moves are copied not only when the light or praise followed, but also when a change it caused
  followed (disc_w 1.0) or a surprise that fell within two moments (curio_w 0.5). The light stays the biggest reward (5).
- **The feel forecast** covers D, S, A, B (8 outputs, head fresh); the planner's feelGain counts less boredom (bored_w 0.5).
- Measure: the alone stats per day (moved / moments, pushes, newSeen) over the days, against the day-68 self played in the same world.

## Battery additions (every test day)
- ask or act in the dark: aaNearAct, aaFarAsk, aaDeadAsk, aaNooneAct, aaDoorAsk, aaBallAsk, aaRight (chance 0.5), aaHelpArrives, aaWait.
- transfer: layoutSeenWin / layoutNewWin / layoutRandomWin; newThingNamed / newThingChance; a zero-shot battery when a run starts in another world.
- open: a new helper voice (the reply words come from the same recorded voices today).

## Launch (with the user)
1. 7B-cont ends at a day end (lab stop); `sh lab/handover_7b_to_7c.sh`; runs.json 'life7c' (code living-net7c, init_self, alone 40, box diaries/life7a).
2. settings.json run life7c; controller restart (it imports the new flags); watchdog LIFE/NAME + trigger prompt -> life7c.
3. First night: fresh forecast head + optimizer (warm-up). Watch: alone stats, aa* on the first test day, night kept.

## 13 Dec 12:55 UTC: viewer fix
The alone-stretch viewer patch read `f.person` in apply() before `const f` was declared (a temporal dead zone error: "Cannot access 'f' before initialization"), so the 3D view showed only the robot and no house from 12:44 to 12:55 UTC. Fixed by moving `const f = k < 0.5 ? a : b;` to the top of apply(). Backup: /app/local/checks/life7c/index.pre_fix_f.html. Regression of the 7C code: 19 ok, 0 bad (reg1.log), transfer7c and askact7c ok.

## 13 Dec 13:29 UTC: 7C launched
7B-cont stopped on purpose after day 72 (test day; night kept 4.098 -> 3.967), self kept in /app/local/checks/life7b-keep/day72 and copied to /app/local/runs/life7c (handover ok). First 7C start crashed in run_life: the 7B log's ladder hist keys were "2.0" strings (int('2.0') fails); fixed with int(float(k)). Second start 13:28:55 UTC, pid 460061, code living-net7c, --alone 40 --alone_grow 10 --alone_day 7 --lr 0.0006 --until_age 120 (raised from 80 so it reaches the first new test days 76, 80, 84, 88). Lab controller restarted (pid 459721). watchdog.py LIFE=life7c; hourly trigger retargeted.

## 13 Dec 14:15 UTC: viewer leaks fixed (the user: "the viewer breaks after a time of watching a day")
lab/patch_viewer_leaks.py: (1) sound buffers were cached per url, and the live urls carry ?n=<moments>, so every 5 s refresh with sound on fetched and decoded a new 3.5 MB wav and kept all the old ones; now one buffer per file, refetched only when the moment to play lies past what it holds, 8 files at most. (2) label sprites, rays, thought lines, trail lines, own-map points: textures/geometries/materials were never disposed (Group.clear() only unlinks) -> wipe(g) disposes; the trail/marks/own map are rebuilt only when the day grew. (3) on 'webglcontextlost' the page reloads itself. Backup /app/local/checks/life7c/index.pre_leaks.html.

## 13 Dec 17:15 UTC: after the first alone day it went still (7C.2 fix built, NOT yet in the living process)
Day 83 (first alone day, 420 moments alone): 0 own-caused changes all day (the discovery reward fires only on a push, a new thing in view or a new room), 88 bumps (66 in the lit room), boredom up to 0.89, activation down to 0.03, forward output -0.01 in the last quarter. The night learned 'forward -> 0 when alone' from the bump cost; days 84-86: moved 25-31 of 150 alone moments (was 105 of 110 on day 80); day-84 battery all 0 (was aaNearAct 0.83 on day 80). Nights all kept.
Fix (lab/patch_life7c_discovery2.py, tests/test_discovery7c2.py; regression discovery7c, alone7c, help7c, askact7c, talk, feel7b ok): moving freely counts as a change it caused (0.3), moving again right after a bump counts 0.7 (it got free), bump_cost 0.5 -> 0.3 (run_life default too). Takes effect only when the run is restarted at a day end (lab stop -> continue; same self, nothing lost). Waiting for the user's word.
