"""play_selves.py (the user, 2026-12-13): a play copy behind each TEST DAY of each life.
A self is saved once a day and overwritten, so a day can only be played with if a copy of its self was kept. This script (run by the
hourly watchdog, and harmless to run by hand) does three things:
  1. for every run in viewer/lab/runs.json whose self.pt is from the end of a test day (log.json's last day is a test day and the
     next day has started), copies self.pt to <out>/selves/day-NNN/self.pt (under /app/local, never the workspace)
  2. registers each kept copy as a play-only entry '<run>/day-NNN' in runs.json (the controller's play action takes any run key with
     a self.pt in its folder; the viewer hides these entries from the Lab's run list), the kept day-52 self of life 7A included
  3. writes viewer/data/play/selves.json: [{key, run, day, name, world}] for the viewer's play icons and the play picker
Run from living-net-eval: python3 lab/play_selves.py"""
import os, json, shutil, time
EV = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RUNS = os.path.join(EV, 'viewer', 'lab', 'runs.json'); OUT = os.path.join(EV, 'viewer', 'data', 'play', 'selves.json')
KEEP = {('life7a', 52): '/app/local/checks/life7a-keep/day52'}                      # copies kept elsewhere before this script existed

def jread(p, d):
    try: return json.load(open(p))
    except Exception: return d

def main():
    rr = jread(RUNS, {}); say = []; selves = []
    for key, r in list(rr.items()):
        if r.get('play_only') or '/day-' in key: continue
        out = r.get('out');
        if not out or not os.path.isdir(out): continue
        log = jread(os.path.join(out, 'log.json'), {}); days = log.get('days') or []; last = days[-1].get('day', 0) if days else 0
        every = (log.get('lab') or {}).get('test_every') or 4; sp = os.path.join(out, 'self.pt')
        if os.path.exists(sp): selves.append({'key': key, 'run': key, 'day': last, 'name': r['name'].split(':')[0] + f' (newest self, day {last})', 'world': r.get('world', 'baby'), 'newest': True})
        # 1. keep the self of a finished test day (the next day has started, so self.pt is the end of that day)
        st = jread(os.path.join(out, 'stage.json'), {}); dst = os.path.join(out, 'selves', f'day-{last:03d}')
        if last and last % every == 0 and os.path.exists(sp) and st.get('day', 0) > last and not os.path.exists(os.path.join(dst, 'self.pt')):
            os.makedirs(dst, exist_ok=True); shutil.copyfile(sp, os.path.join(dst, 'self.pt.part')); os.replace(os.path.join(dst, 'self.pt.part'), os.path.join(dst, 'self.pt'))
            for f in ('home.json', 'mastery.json'):
                if os.path.exists(os.path.join(out, f)): shutil.copyfile(os.path.join(out, f), os.path.join(dst, f))
            say.append(f'{key}: kept the self of day {last} for play')
        # 2. register every kept copy
        found = {}
        sd = os.path.join(out, 'selves')
        if os.path.isdir(sd):
            for d in sorted(os.listdir(sd)):
                if d.startswith('day-') and os.path.exists(os.path.join(sd, d, 'self.pt')): found[int(d[4:])] = os.path.join(sd, d)
        for (k2, day), p in KEEP.items():
            if k2 == key and os.path.exists(os.path.join(p, 'self.pt')): found.setdefault(day, p)
        for day, p in sorted(found.items()):
            pk = f'{key}/day-{day:03d}'
            if pk not in rr:
                rr[pk] = {'name': r['name'].split(':')[0] + f' day {day}: a play copy of that day', 'out': p, 'world': r.get('world', 'baby'), 'by': 'play', 'play_only': True, 'started': None}; say.append(f'registered {pk}')
            selves.append({'key': pk, 'run': key, 'day': day, 'name': r['name'].split(':')[0] + f' day {day}', 'world': r.get('world', 'baby'), 'newest': False})
    if say:
        tmp = RUNS + '.part'; json.dump(rr, open(tmp, 'w'), indent=1); os.replace(tmp, RUNS)
    def last(k):
        try: return os.path.getmtime(os.path.join(rr[k]['out'], 'log.json'))
        except Exception: return 0
    order = {k: i for i, k in enumerate(sorted(rr, key=last, reverse=True))}   # the run that lived most recently first
    selves.sort(key=lambda x: (order.get(x['run'], 999), not x['newest'], -x['day']))
    os.makedirs(os.path.dirname(OUT), exist_ok=True); tmp = OUT + '.part'; json.dump({'updated': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'selves': selves}, open(tmp, 'w')); os.replace(tmp, OUT)
    return say

if __name__ == '__main__':
    print('; '.join(main()) or 'nothing new', '|', len(jread(OUT, {}).get('selves', [])), 'selves listed')
