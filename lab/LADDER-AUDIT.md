# Life 5 set-up: what changed on 2026-12-12, for the audit

Nothing is started. Life 4 is stopped (last good save: end of day 44) and not archived yet.
The 2-day test of a new life 5 has finished: `/app/local/runs/life5-test/` (`trial.log`, `log.json`, `mastery.json`).
Life 4's copy: `/app/local/runs/1-life` (identical to `curriculum/1-life`, sha256-checked, 36 files).

## Files changed (a backup of each, from before the change, is in living-net-eval/)
| file | what | backup |
|---|---|---|
| living-net/school/homelife.py | the ladder: `ladder_place`, `ladder_won`, `ladder_lesson`, `ladder_evening`; evening lessons use it with `--ladder`; 'come to it' day games in `between()`; the dark practice trip goes to a thing and names it | homelife-before-ladder.py |
| living-net/livingnet/net5.py | praise heard ('good', speaker 0) within the next 6 moments rewards the moves before it (`_praise_ahead`, `praise_w` 3.0); press loss weight capped at 1.5x (was reward 6 x press 2) | net5-before-ladder.py |
| living-net/school/run_life.py | `--ladder`, `--big` (born with core 512 + wide ear); ladder state in the day log and restored after a restart; stage tests 1-5 in the battery (net vs a random walker pressing as often; stage 1: as often as the net presses AWAY from the switch) | run_life-before-ladder.py, run_life-before-local.py |
| living-net/school/mastery.py | skills ladder1-5 (margin 0.25); baby gate CORE: ladder1-3 instead of lightSwitch; LATER = ladder4, ladder5, lightSwitch (measured, not asked for the move) | mastery-before-ladder.py |
| living-net/livingnet/diskdiary.py | `DIARY_BOX` env: a new life's diary is box-backed from its first save; diary/skip.json (days never replayed; life 4: [41]); `save_to_box` (every 5th day the self to the box, sha-checked) | diskdiary-before-local.py |
| living-net/school/liveview.py | now.json at most once a minute; runs under /app/local/runs keep a 'curriculum_<name>' viewer key; 'life 5' name | liveview-before-local.py, liveview-before-life5.py |
| living-net/school/live_logs.py | reads logs from /app/local/runs/<name>; life 5 added | live_logs-before-local.py, live_logs-before-life5.py |
| living-net-eval/lab/controller.py | BASE + --family --ladder; runs.json 'box' -> DIARY_BOX, 'big' -> --big for a fresh start; status.json only on change or once a minute; refuses a start with < 20 GB free on /app/local; C1 follows life5 | controller-before-local.py, -before-ladder.py, -before-life5.py |
| living-net-eval/lab/watchdog.py | follows life5 (folder from runs.json); hourly task is PAUSED | watchdog-before-local.py, watchdog-before-life5.py |

Patch scripts (each edit asserted to match once): lab/patch_local.py, lab/patch_ladder.py. Checks: /app/local/checks/ladder_check.py, lab/check_day_file.py.

## The ladder (homelife.py)
| stage | start | moves | win | oracle / random walker (40 starts, press 30%) |
|---|---|---|---|---|
| 1 my press makes light | at the switch, facing it, dark | 3 (no driving) | light on | 1.00 / 0.53 |
| 2 go to what I see | thing 1.5-3 m away in a lit room, heading within +-90 deg, "come to the X" | 10 | within 0.6 m | 1.00 / 0.18 |
| 3 switch at dusk | 1-2 m from the switch, hour 19 (light ~0.31), heading +-40 deg | 10 | light on | 1.00 / 0.23 |
| 4 switch in the dark, near | 0.6-1.5 m, heading +-60 deg, hour 21 | 10 | light on | 1.00 / 0.23 |
| 5 switch in the dark, anywhere | anywhere in the room, any heading | 16 | light on | 1.00 / 0.10 |

Rhythm per evening (self.lessons = 6): 4 tries at its stage + 1 review of an earlier stage + 1 peek at the next. Stage 2 is a day game:
0.7 chance after each daytime visit (before 18:00) while at stage 2, else 0.15. Next stage: 4 wins in its last 6 tries at its stage.
Back a stage: 0 wins in 12. A win -> 'good', 'yes' + the name; a miss -> guided hand (carried, its arm pressed) or carried to the thing.

## Test results of the 2-day life 5 test (fresh self, --big --family --ladder, 1 thread)
See the chat summary; raw: /app/local/runs/life5-test/log.json.

## Open points I see myself
1. Stage 1 moved on after day 2 on wins that came from its exploring presses (talk.py press_try), not from its own policy:
   lessons 4/4 on day 1, then 0/4 on day 2, and its stage-1 test is 0.17 vs 0.08. Advancing could require the stage test (no exploring) to beat
   the walker, or count only wins where act() itself wanted to press.
2. Tests take ~12 min per test day on one thread (the stage tests add ~5): fine with test_every 4.
3. Depth with two eyes: 0.44 / 0.53 on days 1-2 (life 4: 0.45 on day 4, then 0.32-0.49). Watch whether it drops again; the planned
   one-eye-teaches-two-eyes fix is NOT built.
4. The press weight cap (1.5x) and praise_w (3.0) are first guesses, not tuned.
5. 'good' also comes in family praise sentences (as a fading subtitle): small extra rewards outside the ladder.
