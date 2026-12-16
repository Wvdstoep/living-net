"""
live_logs.py — every 2 minutes, copies the test results of the running life runs into the viewer (viewer/data/live.json),
so the 'Tests over its life' tab shows them while they run. Reads only the runs' log.json files.
Usage: python3 school/live_logs.py  (stops by itself when no run has changed for 3 hours)
"""
import os, sys, json, time, wave, array
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from school import mastery
E = os.path.join(os.path.dirname(__file__), '..', '..', 'living-net-eval')
RUNS = [('life 9B: the rebirth of life 9 with the light by sight (14 Dec 2026)', 'curriculum/life9b'), ('life 9: the body, the world of things, the family that wants things, a learning feeling (days 1-4, the switch feeling; 14 Dec 2026)', 'curriculum/life9'), ('life 8B: the corrected branch from day 20 of life 8 (14 Dec 2026)', 'curriculum/life8b'), ('life 8: sound only, the energy body, the nap (13 Dec 2026)', 'curriculum/life8'), ('life 7C: discovery, alone stretches (ended day 96)', 'curriculum/life7c'), ('life 7A: the thinking build (feelings, toys, choices)', 'curriculum/life7a'), ('life 6A: the changing world', 'curriculum/life6a'), ('life 5: born with the talking family and the ladder', 'curriculum/life5'), ('life 4: baby home, lessons in steps + echo game', 'curriculum/1-life'), ('toddler world', 'curriculum/5-toddler'), ('side-by-side: same, no eyes-closed training', 'curriculum-noblind/1-life'),
        ('curriculum 2: other people\'s days', 'curriculum/2-real'), ('curriculum 3: back home', 'curriculum/3-life'), ('curriculum 4: family days', 'curriculum/4-lab'),
        ('older run: gemini, painted home (v1)', 'results-life/gemini'), ('older run: phone, one eye', 'results-life/phone'), ('older run: gemini-real', 'results-life/gemini-real')]
last_change = time.time(); seen = {}
TALK = {}                                                               # (run, day) -> {'pct', 'longest', 'runs'}: from its day's voice recording (liveview.py)

def babble(x):
    """(life 7A step 9b) the babble alarm: said / moments, the top word's share of what was understood, the planner's share of its says"""
    t = x.get('talk') or {}; said = t.get('said') or 0; und = t.get('understood') or 0; ws = t.get('words') or {}; why = t.get('why') or {}
    if not x.get('moments'): return None
    return {'vocal': round(said / x['moments'], 3), 'top': round(max(ws.values()) / und, 3) if ws and und else None, 'topWord': max(ws, key=ws.get) if ws else None,
            'planner': round(why.get('think', 0) / said, 3) if said else None, 'distinct': len(ws), 'sayback': (x.get('home') or {}).get('sayback')}

def talking(d, day):
    """how much of the day it talked and its longest run of talking moments in a row (one 0.5 s piece per moment, 8 kHz)"""
    p = os.path.join(E, 'viewer', 'data', 'live', d.replace('/', '_'), f'day-{day:03d}-voice.wav')
    if not os.path.exists(p): return None
    k = (p, os.path.getmtime(p))
    if k in TALK: return TALK[k]
    try:
        w = wave.open(p); a = array.array('h'); a.frombytes(w.readframes(w.getnframes())); w.close()
        on = [max(a[i:i + 4000]) > 0 or min(a[i:i + 4000]) < 0 for i in range(0, len(a) - 3999, 4000)]
        runs, r = [], 0
        for v in on:
            if v: r += 1
            elif r: runs.append(r); r = 0
        if r: runs.append(r)
        TALK[k] = {'pct': round(100 * sum(on) / max(1, len(on))), 'longest': max(runs) if runs else 0, 'runs': len(runs)}
    except Exception: TALK[k] = None
    return TALK[k]
def life9(x):
    """(life 9 step 9) one row of the life 9 day table: changes by actor, own time and returns (wants), the family's talk, the progress ledger, the readout"""
    if not any(k in x for k in ('change', 'wants', 'progress9', 'speech')): return None
    c = x.get('change') or {}; w = x.get('wants') or {}; p = x.get('progress9') or {}; sp = x.get('speech') or {}; f9 = x.get('family9') or {}
    n = x.get('night') if isinstance(x.get('night'), dict) else {}; lg = n.get('lang') or {}
    by = c.get('by') or {}
    return {'changes': c.get('total'), 'self': c.get('self'), 'person': sum((by.get('mummy') or {}).values()) + sum((by.get('daddy') or {}).values()) if by else None,
            'selfKinds': sorted((by.get('self') or {}).items(), key=lambda kv: -kv[1])[:4],
            'ownShare': w.get('ownShare'), 'activeShare': w.get('activeShare'), 'stretches': w.get('stretches'), 'returnsToday': w.get('returnsToday'), 'returnsDays': w.get('returnsDays'),
            'conflicts': len(w.get('conflicts') or []), 'ignored': sum((w.get('ignored') or {}).values()) if isinstance(w.get('ignored'), dict) else None,
            'utter': sp.get('utter'), 'answers': sp.get('answers'), 'cancelled': sum((sp.get('cancelled') or {}).values()) if isinstance(sp.get('cancelled'), dict) else sp.get('cancelled'),
            'learning': p.get('learning'), 'mastered': p.get('mastered'), 'learningW': p.get('learningW'), 'attended': len(p.get('things') or {}),
            'joint': f9.get('joint'), 'gave': (f9.get('give') or {}).get('gave'), 'took': (f9.get('give') or {}).get('took'),
            'lang': {'top1': lg.get('top1'), 'beats': lg.get('beats'), 'n': lg.get('n')} if lg else None}


while time.time() - last_change < 3 * 3600:
    out = []
    for name, d in RUNS:
        p = os.path.join(E, d, 'log.json')
        if os.path.exists(os.path.join('/app/local/runs', os.path.basename(d), 'log.json')) and d.startswith('curriculum/'): p = os.path.join('/app/local/runs', os.path.basename(d), 'log.json')   # 2026-12-12
        if not os.path.exists(p): continue
        try: j = json.load(open(p))
        except Exception: continue
        m = os.path.getmtime(p)
        if seen.get(p) != m: seen[p] = m; last_change = time.time()
        try: gate = mastery.judge(j.get('tests', []))                   # the gate to a harder world (school/mastery.py)
        except Exception: gate = None
        out.append({'name': name, 'tests': j.get('tests', []), 'days': len(j.get('days', [])), 'lastDay': (j.get('days') or [{}])[-1], 'mastery': gate,
                    'perDay': [{'day': x.get('day'), 'lessons': x.get('lessons'), 'step': x.get('lessonStep'), 'echo': x.get('echo'), 'night': (x.get('night') or {}).get('kept') if isinstance(x.get('night'), dict) else None,
                                'said': (x.get('talk') or {}).get('said'), 'understood': (x.get('talk') or {}).get('understood'), 'own': (x.get('talk') or {}).get('own'), 'sceneWord': (x.get('talk') or {}).get('sceneWord'), 'onDark': (x.get('talk') or {}).get('onDark'), 'onLit': (x.get('talk') or {}).get('onLit'), 'onWhenLight': (x.get('talk') or {}).get('onWhenLight'), 'why': (x.get('talk') or {}).get('why'), 'words': (x.get('talk') or {}).get('words'), 'mem': (x.get('mem') or {}).get('peak'),
                                'talking': talking(d, x['day']) if isinstance(x.get('day'), int) else None,
                                'feel': (x.get('talk') or {}).get('feel'), 'chains': (x.get('talk') or {}).get('chains'), 'voice': (x.get('talk') or {}).get('voice'), 'play': (x.get('talk') or {}).get('play'),   # (life 7A step 7)
                                'nightFeel': (x.get('night') or {}).get('feel') if isinstance(x.get('night'), dict) else None,
                                'life9': life9(x),   # (life 9 step 9) the day's things, wants, talk, progress and the night's readout
                                'babble': babble(x)} for x in j.get('days', [])]})
    seed = os.path.join(E, 'seed', 'log.json')
    if os.path.exists(seed):
        try: out.append({'name': 'seed (own eye + ears, no labels)', 'seed': json.load(open(seed))})
        except Exception: pass
    tmp = os.path.join(E, 'viewer', 'data', 'live.json.tmp'); json.dump({'updated': time.strftime('%H:%M UTC', time.gmtime()), 'curves': out}, open(tmp, 'w'))
    os.replace(tmp, os.path.join(E, 'viewer', 'data', 'live.json')); time.sleep(120)
