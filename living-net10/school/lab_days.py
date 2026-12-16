"""
lab_days.py — stage 4 of the curriculum: the SAME self lives the family's own recorded days (living-lab recorder, read only).
One eye (phone camera), body (IMU steps + balance), clock (real time), AR depth only as a TEACHER at night (never as input).

The light moments the recorder caught (find_light_moments.py -> living-net-eval/light-moments.json) are the test:
  for each moment, the look just BEFORE and just AFTER the light changed
  - word: does 'light' (and 'on' / 'off') belong more to the lit look than to the dark one?   -> right sign?
  - act:  does it want to press more in the dark look than in the lit one?                  -> right sign?
  - surprise: when it saw the dark look, did it expect the lit one less (a real change)?
Tested before living the lab days and after. Days listed in --hold are never lived (kept for testing only); with few
recordings we also test on lived days and say so ('seen': True), since recording more light moments is what fixes that.
Usage: python3 school/lab_days.py --init_self X/self.pt --out DIR [--hold 2026-12-10] [--rounds 2]
"""
import sys, os, json, time, argparse, datetime, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from livingnet.net5 import LivingNet5
from livingnet.devices import LabRecorder, body_vector
from school.homelife import WID

WS = os.path.join(os.path.dirname(__file__), '..', '..')
LAB = os.path.join(WS, 'living-lab'); MOMENTS = os.path.join(WS, 'living-net-eval', 'light-moments.json')

def image_of(lab, day, fid, size=96):
    from PIL import Image
    im = Image.open(os.path.join(lab.d, 'frames', day, fid + '.jpg')).convert('RGB'); im.thumbnail((size, size)); return np.asarray(im)

@torch.no_grad()
def light_test(net, lab, held):
    ms = json.load(open(MOMENTS)) if os.path.exists(MOMENTS) else []; R = {'n': len(ms), 'word': [], 'act': [], 'seen': any(m['day'] not in held for m in ms)}
    look = lambda im: F.normalize(net.eyes.see(im[None]).mean(1), dim=1)
    for m in ms:
        a, b = image_of(lab, m['day'], m['before']), image_of(lab, m['day'], m['after'])
        dark, lit = (a, b) if m['kind'] == 'on' else (b, a)
        sc = net.name_scores(torch.cat([look(dark), look(lit)]))
        R['word'].append(bool(sc[1, WID['light']] > sc[0, WID['light']]))
        acts = []
        for im in (dark, lit):
            net.new_day(); net.tick(image=im, hour=float(m['before'][10:12]) + float(m['before'][12:14]) / 60); acts.append(net.act()['press'])
        R['act'].append(bool(acts[0] > acts[1]))
    for k in ('word', 'act'): R[k + 'Right'] = round(float(np.mean(R[k])), 3) if R[k] else None
    return R

def live(net, lab, day, size=96):
    n = 0; net.new_day()
    for m in lab.moments(day, size=size):
        t = datetime.datetime.fromtimestamp(m['t']); hour = t.hour + t.minute / 60
        body = body_vector(m) if m['balance'] is not None else None
        net.tick(image=m['eyes'][0], hour=hour, body=body, teacher=m['teacher'].get('depth')); n += 1
    return n

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--init_self', required=True); ap.add_argument('--out', required=True); ap.add_argument('--hold', nargs='*', default=[])
    ap.add_argument('--rounds', type=int, default=2, help='how many times it lives the recorded days (few days: a little repetition)'); ap.add_argument('--steps', type=int, default=25); ap.add_argument('--seed', type=int, default=1); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); torch.set_num_threads(int(os.environ.get('THREADS', '1')))
    lab = LabRecorder(LAB); net = LivingNet5.load_self(a.init_self, steps=a.steps, batch=16, seed=a.seed); log = {'from': a.init_self, 'days': [], 'tests': []}; T0 = time.time()
    r = light_test(net, lab, a.hold); r['stage'] = 'before'; r['age'] = r['day'] = net.age_days; log['tests'].append(r); print('TEST', json.dumps(r), flush=True)
    for rd in range(a.rounds):
        for d in lab.days():
            if d in a.hold: continue
            net.mem.day = net.age_days + 1; n = live(net, lab, d); st = net.sleep()
            log['days'].append({'lab_day': d, 'round': rd, 'moments': n, 'night': st.get('night'), 'min': round((time.time() - T0) / 60, 1)}); print(log['days'][-1], flush=True)
            json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1)
    r = light_test(net, lab, a.hold); r['stage'] = 'after'; r['age'] = r['day'] = net.age_days; log['tests'].append(r); print('TEST', json.dumps(r), flush=True)
    json.dump(log, open(os.path.join(a.out, 'log.json'), 'w'), indent=1); net.save_self(os.path.join(a.out, 'self.pt'))
    print('lab days done', round((time.time() - T0) / 60, 1), 'min', flush=True)
