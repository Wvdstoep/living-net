"""Full audit of life 7A against life 5 and life 6A: every test item and the daily records. Read-only. python3 lab/audit_lives.py"""
import json, numpy as np
R = {k: json.load(open(f'/app/local/runs/{k}/log.json')) for k in ('life5', 'life6a', 'life7a')}

def series(k, key, ref=None):
    T = R[k]['tests']; xs = [(t['day'], t.get(key), t.get(ref) if ref else None) for t in T if key in t]
    return xs

def fmt(xs):
    if not xs: return '-'
    return ' '.join(f"{d}:{v:.2f}" + (f"/{r:.2f}" if r is not None else '') for d, v, r in xs if v is not None)

ITEMS = [  # (label, key, reference key)
    ('names lit', 'namesLit', 'namesChance'), ('names dark', 'namesDark', 'namesChance'), ('thing from sound', 'thingFromSound', 'namesChance'), ('hear word', 'hearWord', 'hearWordChance'),
    ('hear family', 'hearFamily', 'hearFamilyChance'), ('depth 2 eyes', 'depthTwoEyesCorr', None), ('room lit', 'roomLit', 'roomChance'), ('room dark', 'roomDark', 'roomChance'), ('room eyes closed', 'roomEyesClosed', 'roomChance'),
    ('light on (free, dark)', 'lightOnNet', 'lightOnRandom'), ('light on THINK', 'lightOnThink', 'lightOnNet'), ('ladder1', 'ladder1Net', 'ladder1Random'), ('ladder2', 'ladder2Net', 'ladder2Random'), ('ladder3', 'ladder3Net', 'ladder3Random'),
    ('ladder4', 'ladder4Net', 'ladder4Random'), ('ladder5', 'ladder5Net', 'ladder5Random'), ('agency self', 'agencySelf', 'agencyCarried'), ('agency right', 'agencyRight', None), ('control3 balanced', 'control3Balanced', None),
    ('ask held dark', 'askHeldDark', 'askHeldLit'), ('ask appropriate', 'askAppropriate', None), ('broken: press first', 'brokenPressFirstNet', 'brokenPressFirstRandom'), ('broken: win 2nd switch', 'brokenWin2Net', 'brokenWin2Random'),
    ('new room', 'newRoomNet', 'newRoomRandom'), ('memory 7 days', 'memory7Net', 'memory7Random'), ('understood (test)', 'understood', None), ('askLight', 'askLightNet', 'askLightRandom'), ('say free', 'sayFree', 'sayCarried'),
    ('imagine look', 'imagineLook', 'sameAsNow'), ('scene word', 'sceneWordNet', 'sceneWordShuffled'), ('scene routine', 'sceneWordRoutine', None),
    ('t7 rest calls', 't7RestCalls', 't7PlayCalls'), ('t7 rest press', 't7RestPress', 't7PlayPress'), ('t7 A called', 't7ACalled', 't7DCalled'), ('t7 A calls after yes', 't7ACallsAfterYes', 't7DCallsAfterYes'), ('t7 B calls late (yes, no help)', 't7BCallsLate', 't7ACallsLate'),
    ('t7 A pushes after light', 't7APushes', 't7DPushes'), ('t7 natural ball', 't7NaturalBall', None), ('t7 natural first push', 't7NaturalFirstPush', None), ('t7 return engaged', 't7ReturnEngaged', 't7ReturnChance'),
]
for label, key, ref in ITEMS:
    print(f'## {label}  [{key}' + (f' / {ref}]' if ref else ']'))
    for k in ('life5', 'life6a', 'life7a'):
        xs = series(k, key, ref)
        if xs: print(f'  {k:7s} {fmt(xs)}')
print('\n## mastery (life7a)'); M = R['life7a'].get('mastery'); print(json.dumps(M)[:1500] if M else None)
print('\n## daily: per life, mean of first 5 days vs last 5 days')
for k in ('life5', 'life6a', 'life7a'):
    D = R[k]['days']; a, b = D[:5], D[-5:]
    def g(ds, f):
        v = [f(d) for d in ds]; v = [x for x in v if x is not None]; return round(float(np.mean(v)), 3) if v else None
    rows = {
        'moments': lambda d: d['moments'], 'said %': lambda d: 100 * d['talk']['said'] / d['moments'], 'understood (family heard its word)': lambda d: d['talk']['understood'],
        'answered': lambda d: d['talk']['answered'], 'bumps': lambda d: d['talk'].get('feel', {}).get('bumps'), 'highD': lambda d: d['talk'].get('feel', {}).get('highD'),
        'meanD': lambda d: d['talk']['feel']['sumD'] / d['talk']['feel']['n'] if d['talk'].get('feel') else None, 'meanS': lambda d: d['talk']['feel']['sumS'] / d['talk']['feel']['n'] if d['talk'].get('feel') else None,
        'pressed': lambda d: d['talk'].get('chains', {}).get('pressed'), 'plannerSay': lambda d: d['talk'].get('chains', {}).get('plannerSay'), 'lit5': lambda d: d['talk'].get('chains', {}).get('lit5'),
        'onDark': lambda d: d['talk'].get('onDark'), 'onWhenLight': lambda d: d['talk'].get('onWhenLight'), 'sceneWord hit': lambda d: d['talk'].get('sceneWord', {}).get('hit'), 'sceneWord shuffled': lambda d: d['talk'].get('sceneWord', {}).get('shuffled'),
        'night kept': lambda d: float(d['night']['kept']), 'night loss after': lambda d: d['night'].get('after'), 'press recall after': lambda d: d['night'].get('press', {}).get('after'), 'feel mae': lambda d: d['night'].get('feel', {}).get('mae'), 'feel persist': lambda d: d['night'].get('feel', {}).get('persist'),
        'echo praised': lambda d: d.get('echo', {}).get('praised'), 'echo tries': lambda d: d.get('echo', {}).get('tries'), 'ladder stage': lambda d: d.get('ladder', {}).get('stage'), 'family calls': lambda d: d.get('family', {}).get('calls', {}).get('calls'), 'family calls answered': lambda d: d.get('family', {}).get('calls', {}).get('answered'),
        'self pushes ball': lambda d: d['talk'].get('play', {}).get('ball', {}).get('self'), 'self pushes teddy': lambda d: d['talk'].get('play', {}).get('teddy', {}).get('self'),
    }
    print(f'--- {k}: days {len(D)}')
    for name, f in rows.items():
        va, vb = g(a, f), g(b, f)
        if va is not None or vb is not None: print(f'  {name:36s} first5 {va!s:>8}  last5 {vb!s:>8}')
# life7a: pushes over all days, lit5 sum, highD days
D = R['life7a']['days']
print('\nlife7a totals: self pushes ball', sum((d['talk'].get('play', {}).get('ball', {}).get('self') or 0) for d in D), 'teddy', sum((d['talk'].get('play', {}).get('teddy', {}).get('self') or 0) for d in D),
      'lit5 total', sum((d['talk'].get('chains', {}).get('lit5') or 0) for d in D), 'nights kept', sum(d['night']['kept'] for d in D), '/', len(D), 'rolled back days', [d['day'] for d in D if not d['night']['kept']])
print('life7a per-day bumps:', [d['talk']['feel']['bumps'] for d in D])
print('life7a feel mae per night:', [round(d['night']['feel']['mae'], 3) for d in D if d['night'].get('feel')])
print('life7a family calls/answered per day:', [(d.get('family', {}).get('calls', {}).get('calls'), d.get('family', {}).get('calls', {}).get('answered')) for d in D][-15:])
