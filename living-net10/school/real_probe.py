"""real_probe.py - C1 (owner 2026-12-11): how does the network, on its own, handle REAL data? A frozen copy only looks.

A COPY of a saved self (read only: no night, no learning, nothing saved, a fresh in-memory diary) is shown the phone
recordings of living-lab (read only; the small copies it needs go to living-net-eval/real/). The same copy is also shown
a drawn day of its own home, so real and drawn are measured the same way:
  surprise      how much the moment differs from what it expected (its own prediction error)
  sure          how sure its word guess is (top word)
  places        how many of its own places it uses, how sure; whether they follow living-lab's places (scene clusters)
  sofa          the one thing both worlds share: when living-lab's detector saw a sofa, does it fill in 'sofa'?
What the real frames lack: no infrared (a grey copy of the photo is given to both IR eyes, so no depth from two eyes),
no sound (silence; living-lab kept almost no audio), its body is still (the phone stood).
Usage: python3 school/real_probe.py --self DIR/self.pt [--out ../living-net-eval/real]
"""
import os, sys, json, glob, math, time, argparse, numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from PIL import Image
from livingnet.net5 import LivingNet5
from school.run_life import life_class, world_words, feed
from school.liveview import LiveView

EV = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'living-net-eval'))
LAB = '/app/workspace/living-lab/data'                                   # read only


def real_frames():
    out = []
    for d in ('2026-12-09', '2026-12-10'):
        p = os.path.join(LAB, 'episodes', f'{d}.jsonl')
        if not os.path.exists(p): continue
        for line in open(p):
            x = json.loads(line); j = os.path.join(LAB, 'frames', d, x['id'] + '.jpg')
            if x.get('frame') and os.path.exists(j):
                out.append({'id': x['id'], 'jpg': j, 'hour': x.get('hour', 12), 'ts': x['ts'], 'place': x.get('place'), 'things': sorted({t.get('label') for t in (x.get('things') or []) if t.get('label')})})
    return sorted(out, key=lambda r: r['ts'])


def fit(img, shape, grey=False):
    h, w = shape[:2]; im = img.convert('L' if grey else 'RGB')
    W, H = im.size; t = w / h                                            # crop to its eye's shape, then shrink
    if W / H > t: nw = int(H * t); im = im.crop(((W - nw) // 2, 0, (W - nw) // 2 + nw, H))
    else: nh = int(W / t); im = im.crop((0, (H - nh) // 2, W, (H - nh) // 2 + nh))
    return np.asarray(im.resize((w, h), Image.BILINEAR), np.uint8)


def stats(rows, words):
    s = np.array([r['surprise'] for r in rows]); sure = np.array([r['sure'] for r in rows]); pl = [r['place'] for r in rows]
    top = {}
    for r in rows: top[r['top']] = top.get(r['top'], 0) + 1
    return {'moments': len(rows), 'surprise': round(float(s.mean()), 4), 'surpriseMedian': round(float(np.median(s)), 4), 'wordSure': round(float(sure.mean()), 3),
            'topWords': sorted(((w, round(n / len(rows), 3)) for w, n in top.items()), key=lambda x: -x[1])[:6],
            'placesUsed': len(set(p for p, _ in pl)), 'placeSure': round(float(np.mean([c for _, c in pl])), 4)}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--self', required=True); ap.add_argument('--out', default=os.path.join(EV, 'real')); ap.add_argument('--sim', type=int, default=400); ap.add_argument('--key', default='real-c1'); ap.add_argument('--label', default=''); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); torch.set_grad_enabled(False)
    net = LivingNet5.load_self(a.self, steps=2, batch=16, seed=11, mouth=2, think=True)   # (2026-12-12) the self's own word count
    net.diary = {k: [] for k in net.diary}                               # a fresh diary in memory: the life run's files are never touched
    from school.homelife import ALL_WORDS; W = list(ALL_WORDS)[:net.V]; age = net.age_days; sofa = W.index('sofa')   # (2026-12-12) names for every id the self has
    home = life_class('baby')(9000 + age, 'gemini', real='test', ir_width=192)
    lv = LiveView(os.path.join(EV, a.key), 'baby', True, net)             # its frames for the viewer (key real-c1, real-c1-day20 ...)
    try:                                                                 # its name in the viewer's list
        rp = os.path.join(EV, 'viewer', 'data', 'live', 'runs.json'); rr = json.load(open(rp))
        for x in rr:
            if x['key'] == a.key: x['name'] = a.label or f'C1: real photos through a frozen copy (day {age}, no learning)'
        json.dump(rr, open(rp, 'w'))
    except Exception: pass

    def look(m, tk):
        lw = torch.softmax(tk.hear, 0); k = int(lw.argmax()); pl = torch.softmax(net.out_place(net.h_last), 0); pk = int(pl.argmax())
        return {'surprise': float(tk.surprise), 'top': W[k], 'sure': float(lw[k]), 'sofaP': float(lw[sofa]), 'place': (pk, float(pl[pk]))}

    # 1. a drawn day of its own home (carried), the yardstick
    net.new_day(); sim = []; sim_sofa = []
    for i, m in enumerate(home.live_day()):
        if i >= a.sim: break
        tk = feed(net, m, True); r = look(m, tk); sim.append(r)
        if m['check']['sees'] == 'sofa': sim_sofa.append(r)
    print('drawn day:', stats(sim, W), flush=True)

    # 2. the real recordings, in time order, through the same frozen self
    R = real_frames(); print('real frames:', len(R), flush=True)
    net.new_day(); lv.start_day(1); home.x, home.y, home.h = 5.2, 1.4, math.pi / 2   # where it 'is' in the drawn home does not matter: the eyes get the photo
    base = home.moment((0.0, 0.0, 0.0, 0.0), [])
    shp_c, shp_ir = base['colour'].shape, base['ir'][0].shape
    os.makedirs(os.path.join(a.out, 'small'), exist_ok=True); real = []; rows = []
    for k, f in enumerate(R):
        img = Image.open(f['jpg']); col = fit(img, shp_c); ir = fit(img, shp_ir, grey=True)
        if k % 20 == 0: Image.fromarray(col).save(os.path.join(a.out, 'small', f['id'] + '.png'))
        m = home.moment((0.0, 0.0, 0.0, 0.0), [])                         # the frame's other parts (clock, body still), then the real senses
        m['colour'] = col; m['eyes'] = [col]; m['ir'] = [ir, ir.copy()]; m['ears'] = np.zeros_like(m['ears']); m['words'] = []; m['hour'] = float(f['hour'])
        m['teacher'] = {'depth': np.zeros_like(base['teacher']['depth'])}; m['speech'] = None
        m['check'].update({'sees': ', '.join(f['things']) or None, 'room': 3, 'lit': 1.0, 'events': [f'real photo {f["id"]}' + (f' (living-lab saw: {", ".join(f["things"])})' if f['things'] else '')]})
        tk = feed(net, m, True); r = look(m, tk); r.update(id=f['id'], labPlace=f['place'], sofaSeen='sofa' in f['things']); rows.append(r)
        lv.frame(m, tk, act=net.act(), driver='carried', L=home); lv.frames[-1]['eye'] = lv.SE.png(col)
    lv.end_day({'day': 1})
    S = stats(rows, W); D = stats(sim, W)
    seen = [r for r in rows if r['sofaSeen']]; unseen = [r for r in rows if not r['sofaSeen']]
    # do its own places follow living-lab's places? (purity: for each of its places, the share of the most common lab place)
    by = {}
    for r in rows: by.setdefault(r['place'][0], []).append(r['labPlace'])
    purity = sum(max(v.count(x) for x in set(v)) for v in by.values()) / max(1, len(rows))
    rep = {'self': a.self, 'age_days': age, 'at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'drawn': D, 'real': S,
           'gap': {'surpriseRealOverDrawn': round(S['surprise'] / max(D['surprise'], 1e-6), 2), 'wordSureRealOverDrawn': round(S['wordSure'] / max(D['wordSure'], 1e-6), 2)},
           'sofa': {'realWithSofa': len(seen), 'realSofaTop': round(float(np.mean([r['top'] == 'sofa' for r in seen])), 3) if seen else None,
                    'realSofaP_withSofa': round(float(np.mean([r['sofaP'] for r in seen])), 4) if seen else None, 'realSofaP_without': round(float(np.mean([r['sofaP'] for r in unseen])), 4) if unseen else None,
                    'drawnWithSofa': len(sim_sofa), 'drawnSofaTop': round(float(np.mean([r['top'] == 'sofa' for r in sim_sofa])), 3) if sim_sofa else None,
                    'drawnSofaP': round(float(np.mean([r['sofaP'] for r in sim_sofa])), 4) if sim_sofa else None},
           'places': {'labPlaces': sorted({r['labPlace'] for r in rows if r['labPlace']}), 'itsPlacesOnReal': len(by), 'purity': round(purity, 3)},
           'missing': ['no infrared (grey copy of the photo in both IR eyes: no two-eye depth)', 'no sound (living-lab kept almost no audio)', 'its body is still (the phone stood)'],
           'chance': {'word': round(1 / len(W), 3)}}
    json.dump(rep, open(os.path.join(a.out, 'c1-report.json'), 'w'), indent=1)
    hp = os.path.join(EV, 'real', 'c1-history.json')                     # the curve: one line per age
    try: H = json.load(open(hp))
    except Exception: H = []
    H = [h for h in H if h.get('age_days') != age] + [{'age_days': age, 'at': rep['at'], 'key': a.key, 'surprise': S['surprise'], 'drawnSurprise': D['surprise'], 'wordSure': S['wordSure'], 'drawnWordSure': D['wordSure'],
                                                      'topWords': S['topWords'][:3], 'drawnTopWords': D['topWords'][:3], 'sofa': rep['sofa'], 'places': rep['places']}]
    json.dump(sorted(H, key=lambda h: h['age_days']), open(hp, 'w'), indent=1); json.dump(sorted(H, key=lambda h: h['age_days']), open(os.path.join(EV, 'viewer', 'data', 'c1-history.json'), 'w'))
    print('REPORT', json.dumps(rep), flush=True)
