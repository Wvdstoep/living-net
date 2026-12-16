"""The lab panel: settings the person changes in the viewer, read by a living run at the start of each day.

The viewer (living-net-eval/viewer, Lab tab) writes viewer/lab/settings.json. A run started with --control FILE
(run_life.py; default: that file) reads it before each day and takes the knobs below. A settings file names the
run it is for ('target', the run's out folder); a run that is not the target ignores it, so trials and tests are
never touched. Every change is written into the day's log ('lab').
"""
import json, os

DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'living-net-eval', 'viewer', 'lab', 'settings.json')

# knob: (type, low, high, what it is)
KNOBS = {
    'until_age':    (int, 1, 400, 'live until this age in days (more or fewer days)'),
    'lessons':      (int, 0, 20, 'switch lessons each evening'),
    'lesson_steps': (bool, 0, 1, 'switch lessons in steps (A)'),
    'press_cost':   (float, 0.0, 2.0, 'cost of its own wasted presses (C)'),
    'echo':         (int, 0, 16, 'echo games a day (D-F)'),
    'practice':     (int, 0, 8, 'extra dark evenings a day'),
    'linger':       (int, 0, 12, 'extra moments at each thing it visits (a longer day)'),
    'test_every':   (int, 1, 20, 'test every N days'),
    'night_steps':  (int, 2, 200, 'learning steps each night'),   # (life 8: 96 a night)
    'stop':         (bool, 0, 1, 'stop after this day (the self is saved first)'),
}


def read(path):
    try:
        with open(path) as f: c = json.load(f)
        return c if isinstance(c, dict) else {}
    except Exception:
        return {}


def clean(c):
    """only known knobs, inside their range"""
    out = {}
    for k, (t, lo, hi, _) in KNOBS.items():
        if k not in c or c[k] is None or c[k] == '': continue
        try:
            v = bool(c[k]) if t is bool else t(c[k])
        except (TypeError, ValueError):
            continue
        if t is not bool: v = max(lo, min(hi, v))
        out[k] = v
    return out


def same_place(a, b):
    return os.path.realpath(a) == os.path.realpath(b)


def apply(path, a, net, home, born, echo_on):
    """read the panel and set the knobs on this run; returns what changed ({} when nothing / not for this run)"""
    if not path: return {}
    c = read(path)
    if not c.get('target') or not same_place(c['target'], a.out): return {}
    k = clean(c); now = {}
    if 'until_age' in k: now['until_age'] = k['until_age']
    if 'lessons' in k: now['lessons'] = k['lessons']
    if 'lesson_steps' in k: now['lesson_steps'] = k['lesson_steps']
    if 'press_cost' in k: now['press_cost'] = k['press_cost']
    if 'echo' in k: now['echo'] = k['echo'] if net.talk else 0
    if 'practice' in k: now['practice'] = k['practice']
    if 'linger' in k: now['linger'] = k['linger']
    if 'test_every' in k: now['test_every'] = k['test_every']
    if 'night_steps' in k: now['night_steps'] = k['night_steps']
    if 'stop' in k: now['stop'] = k['stop']
    was = {'until_age': born + a.days, 'lessons': home.lessons, 'lesson_steps': bool(getattr(home, 'lesson_steps', False)), 'press_cost': float(getattr(net, 'press_cost', 0.0)),
           'echo': home.echo, 'practice': home.practice, 'linger': getattr(home, 'linger', 0), 'test_every': a.test_every, 'night_steps': net.steps, 'stop': bool(getattr(a, 'lab_stop', False))}
    changed = {k2: v for k2, v in now.items() if was.get(k2) != v}
    if not changed: return {}
    if 'until_age' in changed: a.days = max(0, changed['until_age'] - born)
    if 'lessons' in changed: home.lessons = changed['lessons']
    if 'lesson_steps' in changed: home.lesson_steps = changed['lesson_steps']
    if 'press_cost' in changed: net.press_cost = changed['press_cost']
    if 'echo' in changed:
        home.echo = changed['echo']
        if home.echo and getattr(home, 'lenient', None) is None: home.lenient = getattr(a, 'lenient', 0.15)
        if home.echo: echo_on()
    if 'practice' in changed: home.practice = changed['practice']
    if 'linger' in changed: home.linger = changed['linger']
    if 'test_every' in changed: a.test_every = changed['test_every']
    if 'night_steps' in changed: net.steps = changed['night_steps']
    if 'stop' in changed: a.lab_stop = changed['stop']
    return changed


def current(a, net, home, born):
    """the knobs as this run has them now (written to the run's log, so the panel can show them)"""
    return {'until_age': born + a.days, 'lessons': home.lessons, 'lesson_steps': bool(getattr(home, 'lesson_steps', False)), 'press_cost': float(getattr(net, 'press_cost', 0.0)),
            'echo': home.echo, 'practice': home.practice, 'linger': getattr(home, 'linger', 0), 'test_every': a.test_every, 'night_steps': net.steps}
