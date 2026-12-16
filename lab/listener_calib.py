"""7B.3 listener calibration (audit 13 Dec): the two judges of its speech on IDENTICAL audio.
  Lt = the family's strict listener of its life (training speakers)   Lu = a listener built from unseen speakers (test set)
Audio: clean words by the OTHER speaker set (so each listener judges voices it was not built from), silence, white noise, mumble
(blends of 3 words), and life 7A's own recorded voice of one live day (viewer/data/live/curriculum_life7a/day-NNN-voice.wav).
Output: lab/listener_calib.json (small) + a table. Read-only. Run from living-net7b: PYTHONPATH=../living-net-eval/pylib python3 ../living-net-eval/lab/listener_calib.py [day]
"""
import sys, os, json, wave
sys.path.insert(0, '/app/workspace/living-net7b')
import numpy as np
from school.run_life import listener, IRW
from school.homelife import Home7
from school.listener import loudest
day = int(sys.argv[1]) if len(sys.argv) > 1 else 51
Lt, Lu = listener('train', 'baby7', True), listener('test', 'baby7', True)
Ht, Hu = Home7(0, 'gemini', real='train', ir_width=IRW, talk=True, family=True), Home7(0, 'gemini', real='test', ir_width=IRW, talk=True, family=True)
words = [w for w in Ht.spoken if w in Hu.spoken]; rng = np.random.default_rng(0)
to8k = lambda c: (loudest(np.asarray(c, np.float32))[::2] / 32768.0).astype(np.float32)[:4000]
out = {'words': words, 'per_word': {}, 'false': {}, 'life7a_day': day}

def judge(L, x):
    w, c = L.hear(x); return w, getattr(L, 'guess', None), c

print(f'{"word":10s} {"Lt acc":>7s} {"Lt guess":>9s} {"Lu acc":>7s} {"Lu guess":>9s}   confusions (Lt | Lu)')
for w in words:
    rec = {}
    for name, L, H in (('Lt', Lt, Hu), ('Lu', Lu, Ht)):                       # each listener hears the speakers it was NOT built from
        clips = H.spoken[w]; ix = rng.choice(len(clips), min(20, len(clips)), replace=False)
        acc = gs = 0; conf = {}
        for i in ix:
            hw, g, c = judge(L, to8k(clips[i])); acc += hw == w; gs += g == w
            if hw is not None and hw != w: conf[hw] = conf.get(hw, 0) + 1
        rec[name] = {'accept': round(acc / len(ix), 3), 'guess': round(gs / len(ix), 3), 'n': int(len(ix)), 'confusions': conf}
    out['per_word'][w] = rec
    print(f'{w:10s} {rec["Lt"]["accept"]:7.2f} {rec["Lt"]["guess"]:9.2f} {rec["Lu"]["accept"]:7.2f} {rec["Lu"]["guess"]:9.2f}   {rec["Lt"]["confusions"]} | {rec["Lu"]["confusions"]}')
# false accepts
sets = {'silence': [np.zeros(4000, np.float32) for _ in range(20)], 'noise': [(rng.standard_normal(4000) * 0.1).astype(np.float32) for _ in range(20)],
        'mumble': [np.mean([to8k(Ht.spoken[words[j]][rng.integers(len(Ht.spoken[words[j]]))]) for j in rng.choice(len(words), 3, replace=False)], 0).astype(np.float32) for _ in range(40)]}
for k, xs in sets.items():
    out['false'][k] = {name: round(float(np.mean([judge(L, x)[0] is not None for x in xs])), 3) for name, L in (('Lt', Lt), ('Lu', Lu))}
    print(f'false accept {k:8s} Lt {out["false"][k]["Lt"]:.2f}  Lu {out["false"][k]["Lu"]:.2f}')
# life 7A's own voice of one day
p = f'/app/workspace/living-net-eval/viewer/data/live/curriculum_life7a/day-{day:03d}-voice.wav'
if os.path.exists(p):
    with wave.open(p) as f: x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768.0
    pieces = [x[i:i + 4000] for i in range(0, len(x) - 3999, 4000)]; said = [q for q in pieces if np.abs(q).max() > 0.01]
    r = {'moments': len(pieces), 'said': len(said), 'Lt': {}, 'Lu': {}, 'agree': 0, 'bothNone': 0}
    for q in said:
        a, ga, _ = judge(Lt, q); b, gb, _ = judge(Lu, q)
        if a: r['Lt'][a] = r['Lt'].get(a, 0) + 1
        if b: r['Lu'][b] = r['Lu'].get(b, 0) + 1
        r['agree'] += (a == b and a is not None); r['bothNone'] += (a is None and b is None)
    out['life7a_voice'] = r; print('life 7A day', day, 'voice:', r)
else: print('no voice wav for day', day)
json.dump(out, open('/app/workspace/living-net-eval/lab/listener_calib.json', 'w'), indent=1); print('written lab/listener_calib.json')
