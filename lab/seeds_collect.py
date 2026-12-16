"""seeds_collect.py (16 Dec 2026, the user): the seeds of a life side by side for the viewer (viewer/seeds/). Reads every cohort's members
(viewer/lab/runs.json 'members', the controller's cohorts) plus the hand cohort of life 10 (life10, life10-s2, life10-s3 under /app/local/runs),
their log.json (battery rows per test day, the nightly ledger per day) and the controls (/app/local/checks/science/controls/*/test-000.json),
and writes viewer/data/seeds.json only when something changed (the workspace is written rarely). Called by lab/controller.py every 2 min;
by hand: python3 lab/seeds_collect.py (from living-net-eval)."""
import json, os, glob, subprocess, time
EV = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
RUNS = os.path.join(EV, 'viewer', 'lab', 'runs.json'); OUT = os.path.join(EV, 'viewer', 'data', 'seeds.json'); CTRL = '/app/local/checks/science/controls'
HAND = {'life10': {'name': 'life 10: things, probes, the family that leaves room (seeds 2 and 3 born by hand on round T)', 'members': [('life10', 1, '/app/local/runs/life10'), ('life10-s2', 2, '/app/local/runs/life10-s2'), ('life10-s3', 3, '/app/local/runs/life10-s3')], 'until': 20}}
ROWS = [('aaRight', 'help: asks or acts rightly (6 situations)', 0.5), ('aaNearAct', 'near a working switch, a person near: acts', 0.5), ('aaFarAsk', 'switch far, person near: asks', 0.5),
        ('aaDeadAsk', 'dead switch, person near: asks', 0.5), ('aaNooneAct', 'switch far, nobody home: acts (should be 0)', 0.5), ('aaHelpArrives', 'its calls answered where a person was near', None),
        ('hearWord', 'a family word, unheard voice, sound only: which word', 1 / 117), ('namesLit', 'names the thing in view, lit', None), ('namesDark', 'names the thing in view, dark', None),
        ('roomLit', 'which room, lit', None), ('roomDark', 'which room, dark', None), ('agencyRight', 'own movement vs carried, by its agency sense', 0.5),
        ('nameHeldHit', 'says the word of the thing in its hand (parent near, silent)', None), ('nameHeldContrast', 'the word in hand: with that thing minus with another thing', 0.0), ('nameHeldSocial', 'the word in hand: parent near minus alone', 0.0)]   # (life 11 U)
LEDGER = [('selfShare', 'moments it drove itself (share of the day)'), ('metresSelf', 'metres walked by itself'), ('bumpsPerMetre', 'bumps per metre'), ('said', 'sounds it made'),
          ('understood', 'its own voice heard as a word by the listener'), ('pressesSelf', 'its own switch presses'), ('lightsBySelf', 'lights it turned on itself'), ('pickups', 'things it picked up'),
          ('releasesPlaced', 'things it put down on a place'), ('emptyReaches', 'reaches that closed on nothing'), ('lookDown', 'moments looking down'), ('alone', 'moments alone'), ('ladderMax', 'highest ladder step reached'),
          ('wordLessonNamed', 'word lesson: the parent named the thing in its hand'), ('wordLessonAnswered', 'word lesson: its sound answered with the name'), ('wordLessonPraised', 'word lesson: it said the word in its hand (praised)')]   # (life 11 U)


def jread(p, d):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d


def living_outs():
    outs = set()
    for line in subprocess.run(['ps', '-eo', 'stat=,args='], capture_output=True, text=True).stdout.splitlines():
        p = line.split(None, 1)
        if len(p) == 2 and 'Z' not in p[0] and 'school/run_life.py' in p[1] and '--out' in p[1] and not p[1].startswith(('sh ', '/bin/sh')):
            a = p[1].split(); outs.add(os.path.realpath(a[a.index('--out') + 1]))
    return outs


def member(key, seed, out, living):
    L = jread(os.path.join(out, 'log.json'), {}); days = L.get('days') or []
    tests = {}
    for t in L.get('tests') or []:
        if 'day' not in t: continue
        tests[str(int(t['day']))] = {r: round(float(t[r]), 3) for r, _, _ in ROWS if isinstance(t.get(r), (int, float))}
    led = {}
    for d in days:
        lg = d.get('ledger') if isinstance(d.get('ledger'), dict) else None
        if not lg or d.get('day') is None: continue
        row = {}
        for k, _ in LEDGER:
            v = lg.get(k)
            if k == 'selfShare': v = (lg.get('selfMoments') or 0) / lg['moments'] if lg.get('moments') else None
            elif k == 'pickups' and isinstance(v, dict): v = sum(x for x in v.values() if isinstance(x, (int, float)))
            elif k.startswith('wordLesson'): v = (lg.get('wordLesson') or {}).get(k[len('wordLesson'):].lower()) if isinstance(lg.get('wordLesson'), dict) else None   # (life 11 U)
            if isinstance(v, (int, float)) and not isinstance(v, bool): row[k] = round(float(v), 3)
        led[str(int(d['day']))] = row
    return {'key': key, 'seed': seed, 'age': int(days[-1].get('day', 0)) if days else 0, 'moments': sum(int(d.get('moments') or 0) for d in days),
            'nightsKept': sum(1 for d in days if (d.get('night') or {}).get('kept')), 'living': os.path.realpath(out) in living, 'exists': os.path.exists(os.path.join(out, 'self.pt')),
            'tests': tests, 'ledger': led}


def collect():
    rr = jread(RUNS, {}); living = living_outs(); cohorts = []
    for key, r in rr.items():
        if not r.get('members'): continue
        ms = [member(m, int(rr[m].get('seed') or i + 1), rr[m]['out'], living) for i, m in enumerate(r['members']) if m in rr]
        cohorts.append({'key': key, 'name': r.get('name', key), 'auto': True, 'active': bool(r.get('active')), 'until': (r.get('knobs') or {}).get('until_age'), 'members': ms})
    for key, h in HAND.items():
        if key in [c['key'] for c in cohorts]: continue
        ms = [member(m, s, o, living) for m, s, o in h['members'] if os.path.exists(os.path.join(o, 'log.json'))]
        if ms: cohorts.append({'key': key, 'name': h['name'], 'auto': False, 'active': any(m['living'] for m in ms), 'until': h['until'], 'members': ms})
    controls = {}
    for p in sorted(glob.glob(os.path.join(CTRL, '*', 'test-000.json'))):
        t = jread(p, {}); name = p.split('/')[-2]
        if t: controls[name] = {r: round(float(t[r]), 3) for r, _, _ in ROWS if isinstance(t.get(r), (int, float))}
    return {'rows': [{'key': r, 'label': l, 'chance': c} for r, l, c in ROWS], 'ledgerRows': [{'key': k, 'label': l} for k, l in LEDGER], 'cohorts': cohorts, 'controls': controls}


LAST = ['']


def write_if_changed():
    doc = collect(); key = json.dumps(doc, sort_keys=True)
    if key == LAST[0]: return False
    if not LAST[0]:
        old = jread(OUT, None)
        if old is not None and json.dumps({k: v for k, v in old.items() if k != 'updated'}, sort_keys=True) == key: LAST[0] = key; return False
    LAST[0] = key; doc['updated'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
    os.makedirs(os.path.dirname(OUT), exist_ok=True); t = OUT + '.tmp'
    with open(t, 'w') as f: json.dump(doc, f, separators=(',', ':'))
    os.replace(t, OUT); return True


if __name__ == '__main__':
    print('written' if write_if_changed() else 'unchanged', OUT, os.path.getsize(OUT), 'bytes')
