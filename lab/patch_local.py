"""one-off (2026-12-12): runs write to /app/local, the workspace only gets small files, rarely. Each edit is checked."""
import os, json
NET = '/app/workspace/living-net'; EV = '/app/workspace/living-net-eval'

def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:60], s.count(old))
        s = s.replace(old, new)
    open(path + '.tmp', 'w').write(s); os.replace(path + '.tmp', path); print('patched', path)

# 1. live view: same viewer key for a run under /app/local/runs; now.json at most once a minute
patch(f'{NET}/school/liveview.py', [
    ("def slug(out, ev):\n    return os.path.relpath(",
     "def slug(out, ev):\n    if os.path.realpath(out).startswith('/app/local/runs/'): return 'curriculum_' + os.path.basename(os.path.realpath(out))   # runs live on local disk (2026-12-12), the viewer keeps its key\n    return os.path.relpath("),
    ("if len(self.frames) % 10 == 0 or time.time() - self.t_write > 15: self.write_now()",
     "if time.time() - self.t_write > 60: self.write_now()             # at most once a minute: the workspace is a network volume (2026-12-12)"),
])

# 2. diary: days marked not trustworthy (diary/skip.json, a list of day numbers) are never replayed at night
patch(f'{NET}/livingnet/diskdiary.py', [
    ("    log(f'diary: night replays the {len(here)} days here and {len(got)} old days from the box {got} ({used:.0f} MB)')\n    return set(here) | set(got)",
     "    skip = set(_skip(folder)); here = [d for d in here if d not in skip]\n    log(f'diary: night replays the {len(here)} days here and {len(got)} old days from the box {got} ({used:.0f} MB)' + (f', never days {sorted(skip)}' if skip else ''))\n    return (set(here) | set(got)) - skip"),
    ("    on_box = sorted({int(seg[1:]) for k in m for seg in m[k]});",
     "    on_box = sorted({int(seg[1:]) for k in m for seg in m[k]} - set(_skip(folder)));"),
    ("def night_end(diary):",
     "def _skip(folder):\n    \"\"\"days not to trust (diary/skip.json): e.g. day 41 of life 4 after the volume's write errors of 2026-12-12\"\"\"\n    try: return [int(x) for x in json.load(open(os.path.join(folder, 'skip.json')))]\n    except Exception: return []\n\n\ndef save_to_box(self_path, day, every=5, log=print):\n    \"\"\"every 5th day a copy of the self goes to the box (saves/<life>/self-dayNNN.pt), checked; /app/local has no backup\"\"\"\n    if day % every or os.environ.get('DIARY_NO_OFFLOAD'): return\n    folder = folder_of(self_path); L = None\n    try: L = json.load(open(os.path.join(folder, 'boxed.json'))) and True\n    except Exception: pass\n    name = os.path.basename(os.path.dirname(os.path.realpath(self_path)))\n    life = {'1-life': 'life4'}.get(name, name); tmp = os.path.join(os.path.dirname(self_path), f'self-day{day:03d}.pt')\n    shutil.copyfile(self_path, tmp)\n    try:\n        h = sha256(tmp); _box('mkdir', f'saves/{life}'); _box('put', tmp, f'saves/{life}', timeout=900)\n        if _box('sha', f'saves/{life}/self-day{day:03d}.pt') != h: raise OSError('box copy differs')\n        log(f'self of day {day} stored on the box (saves/{life}) and checked')\n    finally: os.remove(tmp)\n\n\ndef night_end(diary):"),
])

# 3. run_life: after the offload, every 5th day the self also goes to the box
patch(f'{NET}/school/run_life.py', [
    ("            except Exception as ex: print('diary: box not reached, older days stay here for now:', ex, flush=True)\n",
     "            except Exception as ex: print('diary: box not reached, older days stay here for now:', ex, flush=True)\n            try:\n                from livingnet.diskdiary import save_to_box; save_to_box(sp, day, log=lambda t: print(t, flush=True))\n            except Exception as ex: print('self not stored on the box this time:', ex, flush=True)\n"),
])

# 4. live_logs: life 4's log now lives on local disk
patch(f'{NET}/school/live_logs.py', [
    ("        p = os.path.join(E, d, 'log.json')\n",
     "        p = os.path.join(E, d, 'log.json')\n        if os.path.exists(os.path.join('/app/local/runs', os.path.basename(d), 'log.json')) and d == 'curriculum/1-life': p = os.path.join('/app/local/runs', '1-life', 'log.json')   # 2026-12-12\n"),
])

# 5. controller: talking family on; status.json only when something changed (or once a minute); local disk must have room
patch(f'{EV}/lab/controller.py', [
    ("'--think', '--think_seed', '40', '--save_every', '1']",
     "'--think', '--think_seed', '40', '--save_every', '1', '--family']   # --family: the talking family (2026-12-12)"),
    ("    jwrite(STATUS, {'updated':",
     "    doc = {'updated':"),
    ("'canStart': ok, 'why': why, 'notes': notes[-15:]})\n",
     "'canStart': ok, 'why': why, 'notes': notes[-15:]}\n    same = {k: v for k, v in doc.items() if k not in ('updated', 'freeMB')}; key = json.dumps(same, sort_keys=True, default=str)\n    if key != LAST_STATUS[0] or time.time() - LAST_STATUS[1] > 60:   # the workspace is a network volume: write rarely (2026-12-12)\n        LAST_STATUS[0], LAST_STATUS[1] = key, time.time(); jwrite(STATUS, doc)\n\n\nLAST_STATUS = ['', 0.0]\n"),
    ("    if d > DISK_MAX_GB: return False, f'workspace uses {d} GB (keep under {DISK_MAX_GB})'\n",
     "    if d > DISK_MAX_GB: return False, f'workspace uses {d} GB (keep under {DISK_MAX_GB})'\n    if os.path.isdir('/app/local') and shutil.disk_usage('/app/local').free < 20e9: return False, 'local disk has less than 20 GB free'\n"),
])

# 6. watchdog: life 4's log on local disk
patch(f'{EV}/lab/watchdog.py', [
    ("log = jread(os.path.join(EV, 'curriculum', '1-life', 'log.json'), {})",
     "log = jread('/app/local/runs/1-life/log.json', {}) or jread(os.path.join(EV, 'curriculum', '1-life', 'log.json'), {})   # 2026-12-12: runs on local disk"),
])
print('all patched')
